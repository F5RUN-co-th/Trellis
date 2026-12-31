"""DIAGNOSTIC COPY of sig_a.py: the conditions of section 9 (last line) of r29_rules.md that sig_a.py reads differently are written in here.
Written after both programs were compared, so it shows that the main code follows the completed rules, not that the rules fit the question."""
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Second, independent signal program for r29, part 2 (25 rows), written from defs.py, r29_plan.md, r29_rules.md and
r29_math.md; the first program was not read. Rows named in r29_rules.md section 9 follow that section. Helpers are copied from indep_sig2.py (same author).
usage: sig_a.py <in.pkl> <out.pkl> [row ...]   |   --selftest
out: {(row, var, leave): (decision minute, side, planned exit minute)}; exit code 3 = row 331 could not be computed (TA-Lib)
All minutes = server wall clock (Europe/Helsinki) since 1970."""
import pickle
import sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

NY, LN, TK, SV = "America/New_York", "Europe/London", "Asia/Tokyo", "Europe/Helsinki"
DAY = 1440
MONTH = 27600                                 # bars, as in EXACT row 57
EPS = 1e-9                                    # an exact touch counts as reached
END = ("clock", NY, "16:50")
HOLD = lambda *m: [("hold", x) for x in m]
ROWS = [59, 77, 84, 86, 90, 181, 189, 202, 208, 213, 220, 259, 281, 282, 285, 289, 307, 308, 317, 318, 319, 328, 329, 331, 332]
REPO = "D:/workspace/Doc/T.me/R&D/Trellis"
EPOCH = datetime(1970, 1, 1)
START = (date(2012, 1, 1) - date(1970, 1, 1)).days * DAY                # clock and calendar rows start here


# ------------------------------------------------------------------ clocks
def to_server(zone, d, minute):
    """server minute of wall-clock `minute` on day number d (days since 1970) in `zone`"""
    w = (EPOCH + timedelta(days=int(d), minutes=int(minute))).replace(tzinfo=ZoneInfo(zone))
    s = w.astimezone(ZoneInfo(SV)).replace(tzinfo=None)
    return int((s - EPOCH).total_seconds() // 60)


_shift = {}


def wall(zone, q):
    """wall-clock minutes in `zone` for server minutes q"""
    q = np.asarray(q, np.int64)
    hours, inv = np.unique(q // 60, return_inverse=True)
    off = np.empty(len(hours), np.int64)
    for i, h in enumerate(hours.tolist()):
        if (zone, h) not in _shift:
            s = EPOCH + timedelta(hours=h)
            z = s.replace(tzinfo=ZoneInfo(SV)).astimezone(timezone.utc).astimezone(ZoneInfo(zone)).replace(tzinfo=None)
            _shift[zone, h] = int((z - s).total_seconds() // 60)
        off[i] = _shift[zone, h]
    return q + off[inv.reshape(q.shape)]


def next_clock(zone, hhmm, q):
    """the next hh:mm in `zone` strictly after q, as server minute"""
    q = np.asarray(q, np.int64)
    m = int(hhmm[:2]) * 60 + int(hhmm[3:])
    w = wall(zone, q)
    target = w // DAY * DAY + m
    target = np.where(target <= w, target + DAY, target)
    return q + (target - w)                   # no clock change happens between a tradable minute and the next 16:50


def weekday(d):
    return (np.asarray(d) + 3) % 7            # Monday = 0 (1970-01-01 was a Thursday)


def dnum(d):
    return (d - date(1970, 1, 1)).days


# ------------------------------------------------------------------ market data
class Market:
    def __init__(s, t, P, V=None, mult=None, other=None):
        s.t = np.asarray(t, np.int64)
        s.o, s.h, s.l, s.c = (np.asarray(x, float) for x in P)
        n = s.n = len(s.t)
        assert n and (np.diff(s.t) > 0).all(), "bars must be sorted without duplicates"
        s.V = np.ones(n) if V is None else np.asarray(V, float)
        s.L = np.log(s.c)
        s.r = np.r_[0., np.diff(s.L)]                                   # log close change of each bar
        s.cum = np.cumsum(s.r ** 2)
        s.day = s.t // DAY
        s.U, s.a = np.unique(s.day, return_index=True)                  # server days that have bars; first bar
        s.b = np.r_[s.a[1:], n]                                         # one past the last bar
        s.other = {}
        for k, a in (other or {}).items():
            a = [np.asarray(x) for x in a]
            z = np.argsort(a[0], kind="stable")
            if k in ("silver", "eurusd", "usdjpy", "spx", "wti", "brent", "cot"):
                z = z[np.isfinite(a[1][z].astype(float))]
            s.other[k] = tuple(x[z] for x in a)

    def before(s, x):
        """index of the last bar that started before x (-1 = none)"""
        return np.searchsorted(s.t, np.asarray(x, np.int64), "left") - 1

    def fresh(s, q):
        i = s.before(q)
        return (i >= 0) & (s.t[np.maximum(i, 0)] >= np.asarray(q) - 6)

    def rv(s, q, n):
        """root mean square of the latest n one-bar changes (bars are counted, not minutes)"""
        i = s.before(q)
        return np.where(i >= n, np.sqrt(np.maximum(s.cum[i] - s.cum[np.maximum(i - n, 0)], 0) / n), np.nan)

    def vol(s, q):
        v = s.rv(q, DAY)
        return np.where(v > 0, v, np.nan)

    def price(s, x, stale=5):
        """gold log price at minute x, nan when more than `stale` minutes old"""
        x = np.asarray(x, np.int64)
        i = s.before(x)
        j = np.maximum(i, 0)
        return np.where((i >= 0) & (x - s.t[j] - 1 <= stale), s.L[j], np.nan)

    def ret(s, q, m):
        return s.price(q) - s.price(np.asarray(q) - m)

    def oprice(s, name, x, stale=6):
        m, p = s.other[name]
        x = np.asarray(x, np.int64)
        i = np.searchsorted(m, x, "right") - 1
        j = np.maximum(i, 0)
        return np.where((i >= 0) & (x - m[j] <= stale), p[j], np.nan)

    def oret(s, name, q, m):
        return s.oprice(name, q) - s.oprice(name, np.asarray(q) - m)

    def grid(s, k, first=None, last=None):
        """decision minutes divisible by k with a fresh last bar; first/last = inclusive minute of the server day"""
        q = np.arange(-(-int(s.t[0]) // k) * k, int(s.t[-1]) + 7, k, dtype=np.int64)
        q = q[s.fresh(q)]; q = q[np.isin(q, (s.t // k + 1) * k)]
        if first is not None:
            q = q[(q % DAY >= first) & (q % DAY <= last)]
        return q


def dayof(q):
    return (np.asarray(q, np.int64) - 1) // DAY


def tday(q):
    """trading day number: 16:50 to 16:50 New York; 16:50 itself opens the next one"""
    return (wall(NY, q) - 1010) // DAY


def open_time(q):
    """a trade may be opened at q"""
    w = wall(NY, q) % DAY
    return ~((w >= 1010) & (w < 1080))


def positive(x):
    return np.where(x > 0, x, np.nan)


# ------------------------------------------------------------------ statistics that only use earlier days
def by_day(q, ok):
    """[(day, row indices)] of rows with ok, in day order"""
    i = np.flatnonzero(ok)
    d = dayof(q)[i]
    u, f = np.unique(d, return_index=True)
    return u, np.split(i, f[1:]) if len(i) else []


def pick(q, v, p, side="abs", W=60):
    """the strongest p: |v| (abs), v (high) at or above the 1 - p quantile, or v (low) at or below the p quantile, of all points
    of the W previous days that have values"""
    out = np.zeros(len(q), bool)
    u, g = by_day(q, np.isfinite(v))
    A = [np.abs(v[i]) if side == "abs" else v[i] for i in g]
    for j in range(W, len(u)):
        x = np.concatenate(A[j - W:j])
        if side == "low":
            out[g[j]] = A[j] <= np.quantile(x, p)
        else:
            out[g[j]] = A[j] >= np.quantile(x, 1 - p)
    return out


def past_mean(q, v, W=60):
    """mean of all points of the W previous days that have values"""
    out = np.full(len(q), np.nan)
    u, g = by_day(q, np.isfinite(v))
    S, N = np.array([v[i].sum() for i in g]), np.array([len(i) for i in g])
    for j in range(W, len(u)):
        out[g[j]] = S[j - W:j].sum() / N[j - W:j].sum()
    return out


def pair_sums(q, x, y, W, least):
    """per decision: n, sum x, sum y, sum xy, sum xx, sum yy over the W previous days that have pairs; nan before W such days or below `least` pairs"""
    out = np.full((len(q), 6), np.nan)
    u, g = by_day(q, np.isfinite(x) & np.isfinite(y))
    S = np.array([[len(i), x[i].sum(), y[i].sum(), (x[i] * y[i]).sum(), (x[i] ** 2).sum(), (y[i] ** 2).sum()] for i in g]).reshape(-1, 6)
    D = dayof(q)
    for d in np.unique(D).tolist():
        k = int(np.searchsorted(u, d, "left"))
        z = S[max(0, k - W):k].sum(0)
        if k >= W and z[0] >= least:
            out[slice(*np.searchsorted(D, [d, d + 1]))] = z
    return out.T


def corr_sign(q, x, y):
    """78/81/83: sign of the Pearson correlation, 60 previous days, at least 500 pairs (nan = none)"""
    n, sx, sy, sxy, sxx, syy = pair_sums(q, x, y, 60, 500)
    s = np.sign(sxy / n - sx / n * sy / n)
    return np.where(s == 0, np.nan, s)


def beta(q, x, y):
    """82/297: sum(y x) / sum(x^2), no means removed, 20 previous days, at least 500 pairs"""
    n, sx, sy, sxy, sxx, syy = pair_sums(q, x, y, 20, 500)
    return np.where(sxx > 0, sxy / np.where(sxx > 0, sxx, 1), np.nan)


def lines(q, v, ps, W, least):
    """317-319 only: quantile lines ps of the values of the W previous server days that have decision points q (rules, section 9); nan = value not used.
    Needs W such days and at least `least` values"""
    out = np.full((len(ps), len(q)), np.nan)
    u, f = np.unique(dayof(q), return_index=True)
    e = np.r_[f[1:], len(q)]
    for j in range(W, len(u)):
        x = v[f[j - W]:f[j]]
        x = x[np.isfinite(x)]
        if len(x) >= least:
            out[:, f[j]:e[j]] = np.quantile(x, ps)[:, None]
    return out


# ------------------------------------------------------------------ output
class Book:
    def __init__(s, M):
        s.M, s.out = M, {}

    def add(s, row, var, leave, dec, side, out=None):
        dec, side = np.asarray(dec, np.int64).reshape(-1), np.asarray(side, float).reshape(-1)
        end = next_clock(NY, "16:50", dec)
        if out is None:
            out = dec + leave[1] if leave[0] == "hold" else next_clock(leave[1], leave[2], dec)
        out = np.asarray(out, np.int64).reshape(-1)
        w = wall(NY, dec) % DAY
        ok = np.isfinite(side) & (side != 0) & ~((w >= 1010) & (w < 1080)) & (out <= end) & (out > dec) & s.M.fresh(dec)
        dec, side, out = dec[ok], np.sign(side[ok]).astype(np.int64), out[ok]
        i = np.lexsort((side, dec))
        assert (row, var, leave) not in s.out, (row, var, leave)
        s.out[row, var, leave] = (dec[i], side[i], out[i])

    def many(s, row, var, leaves, dec, side):
        for x in leaves:
            s.add(row, var, x, dec, side)


def at_times(M, zone, hhmm, days=(0, 1, 2, 3, 4)):
    """server minutes of hh:mm on the given weekdays of `zone` from 1 January 2012, with day numbers of that zone"""
    m = int(hhmm[:2]) * 60 + int(hhmm[3:])
    D = [d for d in range(int(M.U[0]) - 1, int(M.U[-1]) + 2) if weekday(d) in days]
    q = np.array([to_server(zone, d, m) for d in D], np.int64)
    k = (q > M.t[0]) & (q <= M.t[-1] + 6) & (q >= START) & M.fresh(q)
    return q[k], np.array(D, np.int64)[k]


def daily_closes(M, names):
    """(server minute of 17:00 New York, {label: log price known then}) Monday-Friday, at most 300 minutes old;
    dates without a gold price are dropped, a date without another market's price stays as nan (EXACT row 70)"""
    D = [d for d in range(int(M.U[0]) - 1, int(M.U[-1]) + 2) if weekday(d) < 5]
    q = np.array([to_server(NY, d, 1020) for d in D], np.int64)
    q = q[q <= M.t[-1] + 1]
    q = q[np.isfinite(M.price(q, 300))]
    return q, {m: M.price(q, 300) if n is None else M.oprice(n, q, 300) for m, n in names.items()}

# ------------------------------------------------------------------ rows
def usual_ticks(M):
    """mean ticks of the 20 bars before at the same server minute of the day; nan when the oldest is more than 40 days back"""
    minute, out = M.t % DAY, np.full(M.n, np.nan)
    z = np.argsort(minute, kind="stable")
    c = np.r_[0., np.cumsum(M.V[z])]
    k = np.arange(20, M.n)
    k = k[(minute[z[k]] == minute[z[k - 20]]) & (M.day[z[k]] - M.day[z[k - 20]] <= 40)]
    out[z[k]] = (c[k] - c[k - 20]) / 20
    return out


def run_state(M, q, w, usual):
    """317-319: (signed run, |run| / (v sqrt(w)), tick, shake, late) of the w closed bars before q; nan = none"""
    i = M.before(q)
    ok = i - w - DAY >= 0
    j = np.where(ok, i, w + DAY)
    ok &= M.t[j] - M.t[j - w] <= 1.2 * w                         # first bar's start to last bar's end
    v = np.sqrt(np.maximum(M.cum[j - w] - M.cum[j - w - DAY], 0) / DAY)
    ok &= v > 0
    v = np.where(ok, v, np.nan)
    run = np.where(ok, M.L[j] - M.L[j - w], np.nan)
    has = np.isfinite(usual)
    n, a, b = (np.r_[0., np.cumsum(x)] for x in (has, np.where(has, M.V, 0), np.where(has, usual, 0)))
    n, a, b = (x[j + 1] - x[j + 1 - w] for x in (n, a, b))
    good = ok & (n >= .9 * w - EPS) & (a > 0) & (b > 0)
    tick = np.where(good, np.log(np.where(good, a, 1) / np.where(good, b, 1)), np.nan)
    shake = np.log(positive(np.sqrt(np.maximum(M.cum[j] - M.cum[j - w], 0) / w)) / v)
    path = np.cumsum(np.abs(M.r))
    late = np.sign(run) * (M.L[j] - M.L[j - w // 3]) / positive(path[j] - path[j - w])
    return run, np.abs(run) / (v * np.sqrt(w)), tick, shake, late


def do_317_319(M, B, rows):
    q, usual = M.grid(5), usual_ticks(M)
    for w in (15, 60):
        run, size, tick, shake, late = run_state(M, q, w, usual)
        far = size >= lines(q, size, [.5], 60, 500)[0]                   # it did run; nan compares False
        level = lambda x: lines(q, np.where(far, x, np.nan), [.2, .8], 60, 500)
        lo, hi = level(late)
        fast, slow, side = far & (late >= hi), far & (late <= lo), np.sign(run)
        for name, x in (("tick", tick), ("ผันผวน", shake)):
            lo, hi = level(x)
            low, high = far & (x <= lo), far & (x >= hi)
            for row, m, s in ((317, low, -side), (318, low & fast, -side), (319, high & slow, side)):
                if row in rows:
                    B.many(row, f"{w} {name}", HOLD(3, 5, 15, 60), q[m], s[m])
        if 317 in rows:
            B.many(317, f"{w} เร่งท้าย", HOLD(3, 5, 15, 60), q[fast], -side[fast])


def ev_reject(M, step=10.):
    """59: the levels of a bar are the next $10 level above and below the close of the bar before it (across the break too). First touch
    of that level in the server day, either side; the bar closes back on the side it came from. Direction = away from the level"""
    out, seen, day = [], set(), None
    up = np.floor(M.c[:-1] / step + EPS) + 1
    dn = np.ceil(M.c[:-1] / step - EPS) - 1
    a, b = M.h[1:] >= up * step - EPS, M.l[1:] <= dn * step + EPS
    for i in np.flatnonzero(a | b).tolist():
        if M.day[i + 1] != day:
            day, seen = M.day[i + 1], set()
        sides = set()
        for hit, k, s in ((a[i], up[i], -1), (b[i], dn[i], 1)):
            if hit and k not in seen:
                seen.add(k)
                if s * (M.c[i + 1] - k * step) > EPS:
                    sides.add(s)
        if len(sides) == 1:
            out.append((int(M.t[i + 1]) + 1, sides.pop()))
    return out


def do_59(M, B):
    E = ev_reject(M)
    B.many(59, "", HOLD(15, 60), [x[0] for x in E], [x[1] for x in E])


def night(M):
    return at_times(M, NY, "18:05", (6, 0, 1, 2, 3))[0]


def do_77(M, B):
    q = night(M)
    m, v = M.other["cot"]
    k = np.searchsorted(m, q, "right") - 1                               # newest report known at q
    level = np.array([np.sign((v[i - 51:i] < v[i]).sum() - (v[i - 51:i] > v[i]).sum()) if i >= 51 else np.nan for i in k.tolist()])
    change = np.array([v[i] - v[i - 4] if i >= 4 else np.nan for i in k.tolist()])
    B.many(77, "ระดับ", [END], q, level)
    B.many(77, "การเปลี่ยน", [END], q, change)


def do_84(M, B):
    q = night(M)
    days, P = daily_closes(M, {"silver": "silver"})
    k = np.searchsorted(days, q, "right") - 1
    g = k >= 20
    B.many(84, "", [END], q[g], P["silver"][k[g]] - P["silver"][k[g] - 20])


def do_90(M, B):
    q = night(M)
    days, P = daily_closes(M, {"gold": None, "EURUSD": "eurusd", "USDJPY": "usdjpy"})
    k = np.searchsorted(days, q, "right") - 1
    g = np.diff(P["gold"], prepend=np.nan)
    for m in ("EURUSD", "USDJPY"):
        f, side = np.diff(P[m], prepend=np.nan), np.full(len(q), np.nan)
        for i in np.flatnonzero(k >= 251).tolist():
            a, b = f[k[i] - 249:k[i] + 1], g[k[i] - 249:k[i] + 1]        # the latest 250 daily returns
            ok = np.isfinite(a) & np.isfinite(b)
            if ok.sum() > 200:
                a, b = a[ok] - a[ok].mean(), b[ok] - b[ok].mean()
                side[i] = np.sign((a * b).sum()) * (P[m][k[i]] - P[m][k[i] - 20])
        B.many(90, m, [END], q, side)


def gap_side(gap):
    """sign of a weekend gap that is larger than the median size of the 52 weekend gaps before it"""
    side = np.zeros(len(gap))
    for k in range(52, len(gap)):
        if abs(gap[k]) > np.median(np.abs(gap[k - 52:k])):
            side[k] = np.sign(gap[k])
    return side


def do_86(M, B):
    week = (M.day + 4) // 7                                              # weeks start on Sunday 00:00 server
    f = np.flatnonzero(np.diff(week)) + 1                                # first bar after each weekend
    gap = np.log(M.o[f]) - M.L[f - 1]
    B.many(86, "", HOLD(60, 240), M.t[f] + 5, gap_side(gap))


def do_181(M, B):
    q = M.grid(15)
    g = M.ret(q, 60)
    for m in ("SPX", "WTI", "Brent"):
        sign = corr_sign(q, M.oret(m.lower(), q, 60), g)
        for w in (15, 60):
            x = M.oret(m.lower(), q, w)
            k = pick(q, x, .05)
            B.many(181, f"{m} {w}", HOLD(15, 60), q[k], (sign * x)[k])


def usd_size(M, name, q):
    """189: |move of the 5 minutes that ended at q| / usual; usual = root mean square of the 5-minute moves (00-05, 05-10 ...) in the
    same server hour of the 20 previous days that have data, at least 120 of them; prices at most 2 minutes old"""
    m = M.other[name][0].astype(np.int64)
    move = lambda x: M.oprice(name, x, 2) - M.oprice(name, x - 5, 2)
    e = np.arange(-(-int(m[0]) // 5) * 5, int(m[-1]) + 3, 5, dtype=np.int64)
    r = move(e)
    e, r = e[np.isfinite(r)], r[np.isfinite(r)]
    u, d = np.unique(e // DAY, return_inverse=True)
    S, N = np.zeros((len(u) + 1, 24)), np.zeros((len(u) + 1, 24))
    np.add.at(S, (d + 1, e % DAY // 60), r ** 2)
    np.add.at(N, (d + 1, e % DAY // 60), 1)
    S, N = S.cumsum(0), N.cumsum(0)
    k, h = np.searchsorted(u, q // DAY, "left"), q % DAY // 60
    j = np.maximum(k - 20, 0)
    s, n = S[k, h] - S[j, h], N[k, h] - N[j, h]
    ok = (k >= 20) & (n >= 120) & (s > 0)
    return np.abs(move(q)) / np.where(ok, np.sqrt(np.where(ok, s, 1) / np.maximum(n, 1)), np.nan)


def do_189(M, B):
    q, d = (np.asarray(x) for x in M.other["burst"])                     # d = the trade direction (already against the burst)
    q = q.astype(np.int64)
    size = np.maximum(usd_size(M, "eurusd", q), usd_size(M, "usdjpy", q))        # nan when either has none
    for var, k in (("ดอลลาร์ขยับน้อยกว่า 0.5 ความแกว่ง", size < .5), ("ดอลลาร์ขยับ 0.5 ความแกว่งขึ้นไป", size >= .5)):
        B.many(189, var, HOLD(15, 30), q[k], d[k])


def beta_days(q, x, y):
    out = np.full(len(q), np.nan); u, g = by_day(q, np.ones(len(q), bool))
    for j in range(20, len(u)):
        i = np.concatenate(g[j - 20:j]); i = i[np.isfinite(x[i]) & np.isfinite(y[i])]
        if len(i) >= 500: out[g[j]] = (x[i] * y[i]).sum() / (x[i] ** 2).sum()
    return out


def rest_202(M, q, name):
    """(residual, its own standard deviation over the 20 previous days that have residuals, at least 300 values)"""
    rest = M.ret(q, 240) - beta_days(q, M.oret(name, q, 15), M.ret(q, 15)) * M.oret(name, q, 240)
    sd = np.full(len(q), np.nan)
    u, g = by_day(q, np.ones(len(q), bool))
    for j in range(20, len(u)):
        x = rest[np.concatenate(g[j - 20:j])]; x = x[np.isfinite(x)]
        if len(x) >= 300:
            sd[g[j]] = x.std()
    return rest, sd


def do_202(M, B):
    q = M.grid(15)
    for var, name in (("เงิน", "silver"), ("EURUSD", "eurusd")):
        rest, sd = rest_202(M, q, name)
        k = np.abs(rest) > 2 * sd                                        # nan compares False
        B.many(202, var, HOLD(60, 240), q[k], -rest[k])


def do_208(M, B):
    q, d = M.other["wide"]                                               # d = the direction the price moved
    B.many(208, "", HOLD(5, 15, 30), q, -np.asarray(d, float))


def do_213_220(M, B, rows):
    q = M.grid(5)
    w = wall(NY, q)
    q = q[(w % DAY >= 585) & (w % DAY <= 945) & (weekday(w // DAY) < 5)]
    x = M.oret("spx", q, 15)
    k = pick(q, x, .01)
    leaves = HOLD(15, 60, 240)
    if 213 in rows:
        for var, m, side in (("หุ้นลง ซื้อทอง", k & (x < 0), 1), ("หุ้นขึ้น ขายทอง", k & (x > 0), -1)):
            B.many(213, var, leaves, q[m], np.full(m.sum(), side))
    if 220 in rows:
        B.many(220, "", leaves, q[k], M.ret(q, 15)[k])


def do_259(M, B):
    q = M.grid(15)
    names = ["คำสั่งรอ: ซื้อที่ low หรือขายที่ high ของ 60 นาที เลือกฝั่งตามปีก่อนหน้า อายุ 14 นาที (หมดก่อนตัดสินใจรอบถัดไป) ถือนับจากได้ไม้",
             "ตลาดทุก 15 นาที เป้าเท่า stop ทิศตามการวิ่ง 60 นาที", "ความเบ้ 60 แท่งแรงสุด 5%"]
    r60 = M.ret(q, 60)
    k = np.isfinite(r60) & np.isfinite(M.vol(q))
    B.many(259, names[0], HOLD(15, 60), q[k], np.ones(k.sum()))          # +1 = the buy order at the low; -1 would be the sell order at the high
    B.many(259, names[1], HOLD(15, 60), q[k], r60[k])
    c1, c2, c3 = (np.r_[0., np.cumsum(M.r ** p)] for p in (1, 2, 3))
    i = M.before(q) + 1
    v = np.full(len(q), np.nan)
    g = (i > 60) & k
    m1, m2, m3 = ((c[i[g]] - c[i[g] - 60]) / 60 for c in (c1, c2, c3))
    s2 = m2 - m1 ** 2
    v[g] = np.where(s2 > 1e-16, (m3 - 3 * m1 * m2 + 2 * m1 ** 3) / np.where(s2 > 1e-16, s2, 1) ** 1.5, np.nan)
    k = pick(q, v, .05)
    B.many(259, names[2], HOLD(15, 60), q[k], v[k])


def do_281_282(M, B, rows):
    t, a, b, c = (np.asarray(x) for x in M.other["lead"])
    t = t.astype(np.int64)
    for row, var, x in ((281, "", a), (282, "", b), (282, "psi", c)):
        if row in rows:
            k = pick(t, x.astype(float), .05)
            B.many(row, var, HOLD(3, 15), t[k], x[k])


def do_285(M, B):
    B.many(285, "", HOLD(1, 5, 15, 60), *M.other["early"])


SESSIONS = {"โตเกียว 09–15": (TK, 540, 900), "ลอนดอน 08–12": (LN, 480, 720), "นิวยอร์ก 08–16": (NY, 480, 960)}


def do_289(M, B):
    """slope as in EXACT row 326, half-life 5 trading days, kept apart per session (start <= q < end)"""
    allq = M.grid(15)
    for var, (zone, a, b) in SESSIONS.items():
        w = wall(zone, allq) % DAY
        q = allq[(w >= a) & (w < b)]
        sd, end, T = M.vol(q), next_clock(NY, "16:50", q), tday(q)
        z = np.clip(M.ret(q, 60) / (sd * np.sqrt(60)), -4, 4)
        may = open_time(q)
        for h in (15, 60):
            y = np.clip((M.price(q + h) - M.price(q)) / (sd * np.sqrt(h)), -5, 5)
            i = np.flatnonzero(may & (q + h <= end) & np.isfinite(z * y))
            u, f = np.unique(T[i], return_index=True)
            S = np.add.reduceat((z * y)[i], f) if len(i) else np.zeros(0)
            N = np.diff(np.r_[f, len(i)]).astype(float)
            slope = np.full(len(q), np.nan)
            for d in np.unique(T).tolist():
                k = int(np.searchsorted(u, d, "left"))                   # trading days that ended at or before q
                if k:
                    g = .5 ** (np.arange(k - 1, -1, -1) / 5)
                    slope[slice(*np.searchsorted(T, [d, d + 1]))] = (g * S[:k]).sum() / (g * N[:k]).sum()
            x = slope * z
            m = pick(q, x, .05)
            B.add(289, var, ("hold", h), q[m], x[m])


def paxg_flow(M, q):
    """307: signed volume of 60 minutes / usual volume per 60 minutes; no trade in the 60 minutes = no value"""
    m, s, v = M.other["paxg"]
    S, V, N = (np.r_[0., np.cumsum(x)] for x in (s, v, np.asarray(v) > 0))
    at = lambda x: np.searchsorted(m, x, "right")
    a, b, c = at(q - 60 - 60 * DAY), at(q - 60), at(q)
    usual = (V[b] - V[a]) / DAY                                          # 60 days that end 60 minutes before q, / (60 x 24)
    first = m[np.flatnonzero(np.asarray(v) > 0)[0]]
    ok = (q >= first + 61 * DAY) & (usual > 0) & (N[c] > N[b])
    return np.where(ok, (S[c] - S[b]) / np.where(usual > 0, usual, 1), np.nan)


def do_307(M, B):
    q = M.grid(15)
    x = paxg_flow(M, q)
    k = pick(q, x, .20)
    B.many(307, "", HOLD(15, 60), q[k], x[k])


def do_308(M, B):
    m, x, usable = (np.asarray(z) for z in M.other["cot1"])
    m, x, usable = m.astype(np.int64), x.astype(float), usable.astype(bool)
    g = np.isfinite(x)
    m, x, usable = m[g], x[g], usable[g]
    w = wall(NY, m)
    on = usable & (m >= START) & (w % DAY == 931) & (weekday(w // DAY) == 4)
    if (usable & ~on & (m >= START)).any():
        print("308: usable reports not at Friday 15:31 New York, left out:", int((usable & ~on & (m >= START)).sum()))
    top = np.array([k >= 52 and abs(x[k]) >= np.quantile(np.abs(x[k - 52:k]), .8) for k in range(len(x))], bool)
    B.many(308, "ทุกสัปดาห์", HOLD(15, 60), m[on], x[on])
    B.many(308, "แรงสุด 20%", HOLD(15, 60), m[on & top], x[on & top])


def year_start(q):
    y = np.asarray(q, np.int64).astype("datetime64[m]").astype("datetime64[Y]")
    return y.astype("datetime64[m]").astype(np.int64)


def do_328(M, B):
    q = M.grid(15)
    names = ["log(ผันผวน 15/60)", "sin(2π × ราคา/10)", "วัน × ชั่วโมง ค่าเฉลี่ยจากปีก่อนหน้า", "ผลตอบแทน 15 นาทีเวลาเดิมเมื่อวาน", "เทรนด์ 20 วัน × log(ผันผวน 240/6900)"]
    ln = lambda n, m: np.log(positive(M.rv(q, n)) / positive(M.rv(q, m)))
    i = M.before(q)
    trend = np.where(i >= MONTH, M.L[i] - M.L[np.maximum(i - MONTH, 0)], np.nan) / M.vol(q)
    back = np.where(weekday(q // DAY) == 0, 3 * DAY, DAY)                # Monday looks at Friday
    x = ln(15, 60)
    V = {names[0]: x - past_mean(q, x), names[1]: np.sin(2 * np.pi * M.c[i] / 10),
         names[3]: (M.price(q - back + 15) - M.price(q - back)) / M.vol(q), names[4]: trend * ln(240, 6900)}
    for n, v in V.items():
        k = pick(q, v, .05)
        B.many(328, n, HOLD(15, 60), q[k], v[k])
    cell = weekday(q // DAY) * 24 + q % DAY // 60
    Y, end, may = year_start(q), next_clock(NY, "16:50", q), open_time(q)
    for h in (15, 60):
        y = M.price(q + h) - M.price(q)
        ok = np.isfinite(y)
        k5, v = np.zeros(len(q), bool), np.full(len(q), np.nan)
        for s in np.unique(Y).tolist():
            k = ok & (q >= START) & (q + h <= s)                         # results from 1 January 2012, known when the year starts
            n = np.bincount(cell[k], minlength=168)
            mean = np.where(n >= 100, np.bincount(cell[k], y[k], 168) / np.maximum(n, 1), np.nan)
            i = np.flatnonzero((q >= s - 200 * DAY) & (q < s + 367 * DAY))       # enough for 60 days before the year
            now = Y[i] == s
            x = mean[cell[i]]                                            # this year's table, also for the points of last year
            k5[i[now]], v[i[now]] = pick(q[i], x, .05)[now], x[now]
        B.add(328, names[2], ("hold", h), q[k5], v[k5])


def do_329(M, B):
    q = at_times(M, SV, "01:05")[0]
    days, P = daily_closes(M, {"gold": None}); last = P["gold"]          # day = 17:00 to 17:00 New York
    z = np.r_[0., np.cumsum(M.r ** 2)][np.searchsorted(M.t, days)]; shake = np.r_[np.nan, np.sqrt(np.diff(z))]
    k = np.searchsorted(days, q, "right") - 1
    side = np.full(len(q), np.nan)
    for i in np.flatnonzero(k >= 251).tolist():                          # day 0 has no full first change
        d = k[i]
        if shake[d] >= np.nanquantile(shake[d - 250:d], .9):
            side[i] = -np.sign(last[d] - last[d - 20])
    B.many(329, "", [("hold", 240), END], q, side)


def load_in1():
    """row 331 is defined by Scripts/in1_ind.py, so that file is used as it is (needs its own TA-Lib build)"""
    import importlib.util
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.environ.get("IN1_IND", ""), os.path.join(here, "in1_ind.py"), os.path.join("Scripts", "in1_ind.py"), REPO + "/Scripts/in1_ind.py"):
        if p and os.path.exists(p):
            s = importlib.util.spec_from_file_location("in1_ind", p)
            m = importlib.util.module_from_spec(s)
            s.loader.exec_module(m)
            return m.signals
    raise FileNotFoundError("in1_ind.py not found; set IN1_IND to its path")


def bars_of(M, size):
    f = np.flatnonzero(np.diff(M.t // size, prepend=-1))
    e = np.r_[f[1:], M.n]
    end = (M.t[f] // size + 1) * size
    k = end <= M.t[-1] + 6                                               # the last bar must be over
    return [x[k] for x in (M.o[f], np.maximum.reduceat(M.h, f), np.minimum.reduceat(M.l, f), M.c[e - 1], np.add.reduceat(M.V, f), end)]


def votes(S):
    """one vote per indicator: its state now, or its event for the ones that only have events; the "flip" copy is not a second vote"""
    use = [x for n, x in S.items() if n.startswith("T") and not n.endswith("พลิก")]
    return np.sum([np.sign(x.astype(float)) for x in use], axis=0)


def turns(v):
    """sign at the bars where the majority changes side; a tie keeps the last side; the first majority is no change"""
    out, side = np.zeros(len(v)), 0
    for i, x in enumerate(np.sign(v).tolist()):
        if x and x != side:
            out[i] = x if side else 0
            side = x
    return out


def do_331(M, B, signals=None):
    signals = signals or load_in1()
    for var, size in (("H1", 60), ("H4", 240)):
        X = bars_of(M, size)
        s = turns(votes(signals(*X)))
        k = s != 0
        B.many(331, var, [("hold", 300), END], X[5][k], s[k])


def past(x, w):                                                          # sum of the w bars before i
    s, o = np.r_[0., np.cumsum(x)], np.full(len(x), np.nan)
    o[w:] = s[w:-1] - s[:-w - 1]
    return o


def pmax(x, w):                                                          # highest of the w bars before i
    o = np.full(len(x), np.nan)
    if len(x) > w:
        o[w:] = np.lib.stride_tricks.sliding_window_view(x, w).max(1)[:-1]
    return o


def ev_stopmap(M, side):
    """332: (bar, density S) of touches of the 60-bar high + 0.1 mean bar range, following r26_stopmap.side(unit=1).
    Only bars before the touch are used (rules, section 9): the two conditions on later bars and the one on the 15-bar move are left out"""
    med, sd, half, W = 2., .5, 240., 1440
    H, L, C = (M.h, M.l, M.c) if side > 0 else (-M.l, -M.h, -M.c)
    t, n = M.t, M.V
    r = np.abs(np.diff(C, prepend=C[0]))
    size = past(H - L, 60) / 60
    x = pmax(H, 60) + .1 * size
    A = np.maximum(size, 1e-6)
    p60, n60 = past(r, 60), past(n, 60)
    out, last = [], -99
    for i in np.flatnonzero(H >= x).tolist():
        if i < W + 60 or i - last < 15 or t[i] - t[i - 60] > 75 or p60[i] <= 0:
            continue
        h = np.flatnonzero(H[i - W:i] >= x[i])
        u = np.arange(i - W + (h[-1] + 1 if len(h) else 0), i)           # entries whose stop was not hit yet
        if len(u) < 5:
            continue
        last = i
        z = np.maximum((x[i] - C[u]) / A[u], 1e-9)
        g = 2. ** (-(t[i] - t[u]) / half)
        f = np.exp(-.5 * (np.log(z / med) / sd) ** 2) / (z * sd * np.sqrt(2 * np.pi)) / A[u]
        S = (n[u] * g * f).sum() / (n60[i] / p60[i])
        if S > 0:
            out.append((i, S))
    return out


def do_332(M, B):
    E = sorted([(i, s, 1) for i, s in ev_stopmap(M, 1)] + [(i, s, -1) for i, s in ev_stopmap(M, -1)])
    i = np.array([e[0] for e in E], np.int64)
    s, side = np.array([e[1] for e in E], float), np.array([e[2] for e in E], float)
    q = M.t[i] + 1
    one = np.ones(len(i), bool)
    d = np.flatnonzero(np.diff(i) == 0)
    one[d] = one[d + 1] = False                                          # both sides touched in one minute: no direction
    for pc in (5, 1):
        k = pick(q, np.where(one, s, np.nan), pc / 100, "high") & one
        B.many(332, f"หนาแน่น {pc}%", HOLD(5, 15), q[k], side[k])


def run(M, rows, signals=None):
    B = Book(M)
    if {317, 318, 319} & set(rows):
        do_317_319(M, B, rows)
    if {213, 220} & set(rows):
        do_213_220(M, B, rows)
    if {281, 282} & set(rows):
        do_281_282(M, B, rows)
    for r, f in ((59, do_59), (77, do_77), (84, do_84), (86, do_86), (90, do_90), (181, do_181), (189, do_189), (202, do_202), (208, do_208),
                 (259, do_259), (285, do_285), (289, do_289), (307, do_307), (308, do_308), (328, do_328), (329, do_329), (332, do_332)):
        if r in rows:
            f(M, B)
    if 331 in rows:
        do_331(M, B, signals)
    return B.out


# ------------------------------------------------------------------ checks
def fake_signals(O, H, L, C, V, end):
    """stand-in for in1_ind.signals: only tests the voting around it"""
    z = lambda x, n: np.sign(np.r_[np.zeros(n), x[n:] - x[:-n]]).astype(np.int8)
    a = z(C, 5)
    return {"T01 a สถานะ": a, "T01 a พลิก": a, "T02 b สถานะ": z(C, 9), "T03 c เหตุการณ์": z(C, 13), "O01 d สถานะ": -a}


def made_up(seed=29, first=date(2014, 5, 1), last=date(2015, 9, 30)):
    """small market with every channel; volatility and ticks change slowly, other markets partly share gold's moves"""
    g = np.random.default_rng(seed)
    days = [d for d in range(dnum(first), dnum(last) + 1) if weekday(d) < 5]
    t = (np.array(days)[:, None] * DAY + np.arange(60, DAY)).ravel()
    t = t[(g.random(len(t)) > .002) & ~((t % DAY > 1429) & (t // DAY % 11 == 0))]
    n = len(t)
    lv = np.repeat(np.cumsum(g.normal(0, .15, n // 60 + 1)), 60)[:n]
    lv = .5 * np.sin(lv) + .3 * np.sin(t % DAY / DAY * 6.28)
    new = np.r_[True, np.diff(t) > 600]
    r = g.normal(0, 2.5e-4, n) * np.exp(lv) * np.where(new, 8, 1)
    c = np.round(1500 * np.exp(np.cumsum(r) - 1e-6 * np.arange(n) * 0), 2)
    o = np.round(np.r_[1500., c[:-1]] * np.exp(np.where(new, .7 * r, 0)), 2)
    w = np.abs(g.normal(0, 1e-4, (2, n))) * np.exp(lv)
    P = np.array([o, np.round(np.maximum(o, c) * (1 + w[0]), 2), np.round(np.minimum(o, c) * (1 - w[1]), 2), c])
    V = np.round(60 * np.exp(lv + g.normal(0, .3, n))) + 1
    other = {}
    for name, b, five in (("silver", .8, 0), ("eurusd", .3, 0), ("usdjpy", -.3, 0), ("spx", -.2, 1), ("wti", .2, 1), ("brent", .2, 1)):
        p = np.cumsum(b * r + g.normal(0, 2e-4, n))
        k = (t + 1) % 5 == 0 if five else np.ones(n, bool)
        other[name] = (t[k] + 1, p[k])
    fri = [d for d in range(days[0], days[-1] + 1) if weekday(d) == 4]
    known = np.array([to_server(NY, d, 930) for d in fri])
    lev = np.cumsum(g.normal(0, 1, len(fri)))
    other["cot"] = (known, lev)
    other["cot1"] = (known + 1, np.diff(lev, prepend=np.nan), g.random(len(fri)) > .1)
    m = np.arange(days[0] * DAY + 1, (days[-1] + 1) * DAY, 7)
    v = g.exponential(1, len(m)) * (g.random(len(m)) > .5) * (m // 60 % 9 > 0)
    other["paxg"] = (m, v * g.choice([-1, 1], len(m)), v)
    ev = lambda k: np.sort(g.choice(t[5000:-300], k, replace=False)) + 1
    for name, k in (("early", 4000), ("burst", 600), ("wide", 200)):
        other[name] = (ev(k), g.choice([-1, 1], k))
    m = t[(t + 1) % 5 == 0] + 1
    psi = g.normal(size=len(m))
    psi[::7] = np.nan
    other["lead"] = (m, np.round(g.normal(0, 5, len(m))), g.normal(size=len(m)), psi)
    return dict(t=t, P=P, V=V, mult=np.ones(n), other=other)


def market(x):
    return Market(x["t"], x["P"], x["V"], x["mult"], x["other"])


def cut_at(x, q):
    """everything known at q and nothing later"""
    k = x["t"] < q
    oth = {}
    for n, a in x["other"].items():
        z = np.asarray(a[0]) <= q
        oth[n] = tuple(np.asarray(v)[z] for v in a)
    return dict(t=x["t"][k], P=x["P"][:, k], V=x["V"][k], mult=x["mult"][k], other=oth)


def poisoned(x, q):
    """same length, but every value after q is replaced by nonsense"""
    g = np.random.default_rng(1)
    y = dict(x, P=x["P"].copy(), V=x["V"].copy(), other={})
    k = x["t"] >= q
    y["P"][:, k] = x["P"][:, k][:, ::-1] * 1.3
    y["V"][k] = x["V"][k][::-1] * 3
    for n, a in x["other"].items():
        z = np.asarray(a[0]) > q
        y["other"][n] = (a[0],) + tuple(np.where(z, g.permutation(np.asarray(v)), v) for v in a[1:])
    return y


def mirror(x, how):
    o, h, l, c = x["P"]
    f = (lambda p: 3000 - p) if how == "dollar" else (lambda p: 1500. ** 2 / p)
    return dict(x, P=np.array([f(o), f(l), f(h), f(c)]))


# what gold alone turns around. "log" = log price mirrored, "dollar" = price mirrored around $1,500
FLIP = {59: "dollar", 86: "log", 90: "log", 181: "log", 202: "log", 220: "log", 289: None, 317: "log", 318: "log", 319: "log", 329: "log", 331: "dollar", 332: "dollar"}
SAME = (77, 84, 189, 208, 213, 281, 282, 285, 307, 308)                  # direction comes from the other channel, gold only gates the entry


def flips(row, var):
    if row == 259:
        return "same" if var.startswith("คำสั่งรอ") else "log"
    if row == 328:
        return "same" if var.startswith("log(") else "dollar" if var.startswith("sin(") else "log"
    if row == 289:
        return "log"
    return "same" if row in SAME else FLIP[row]


def toy(days, path):
    """bars 01:00-23:59 server; path(day index, minute) = close; open = previous close"""
    t = np.array([d * DAY + m for d in days for m in range(60, DAY)])
    c = np.array([path(j, m) for j in range(len(days)) for m in range(60, DAY)], float)
    o = np.r_[c[0], c[:-1]]
    return Market(t, (o, np.maximum(o, c), np.minimum(o, c), c))


def slow_check(M, eq, n=60):
    """the values of 317-319, 189, 202 and 307 against plain loops written from the text"""
    g, close = np.random.default_rng(3), lambda a, b: bool(np.isclose(a, b, rtol=1e-7, atol=1e-12, equal_nan=True))
    T = {int(t): i for i, t in enumerate(M.t)}
    usual, bad, seen = usual_ticks(M), [], 0
    q = M.grid(5)
    for w in (15, 60):
        got = run_state(M, q, w, usual)
        for k in np.r_[g.integers(0, len(q), n), g.integers(0, 6000, 10)].tolist():
            i = int(np.flatnonzero(M.t < q[k])[-1])
            want = [np.nan] * 5
            if i - w - DAY >= 0 and M.t[i] + 1 - M.t[i - w + 1] <= 1.2 * w:
                r = [np.log(M.c[j] / M.c[j - 1]) for j in range(i - w - DAY + 1, i + 1)]
                v, r = np.sqrt(np.mean(np.square(r[:DAY]))), np.array(r[DAY:])
                a = b = c = 0
                for j in range(i - w + 1, i + 1):
                    old = []
                    for back in range(1, 41):
                        if int(M.t[j]) - back * DAY in T and len(old) < 20:
                            old.append(M.V[T[int(M.t[j]) - back * DAY]])
                    if len(old) == 20:
                        a, b, c = a + M.V[j], b + np.mean(old), c + 1
                want = [r.sum(), abs(r.sum()) / v / np.sqrt(w), np.log(a / b) if c >= .9 * w else np.nan, np.log(np.sqrt(np.mean(r ** 2)) / v),
                        np.sign(r.sum()) * r[-(w // 3):].sum() / np.abs(r).sum()]
            seen += int(np.isfinite(want).all())
            bad += [(w, int(q[k]), m) for m in range(5) if not close(got[m][k], want[m])]
    eq(f"317-319 values against plain loops ({seen} full cases)", (bad, seen > 50), ([], True))
    bad, seen = [], 0
    ev = M.other["burst"][0].astype(np.int64)
    for name in ("eurusd", "usdjpy"):
        P = dict(zip(M.other[name][0].tolist(), M.other[name][1].tolist()))
        at = lambda x: next((P[x - j] for j in range(3) if x - j in P), np.nan)
        got, days = usd_size(M, name, ev), sorted({(m - 1) // DAY for m in P})
        for k in range(0, len(ev), 12):
            x = int(ev[k])
            old = [y for y in days if y < (x - 1) // DAY][-20:]
            h = (x - 1) % DAY // 60 * 60
            mv = np.array([at(y * DAY + h + e) - at(y * DAY + h + e - 5) for y in old for e in range(5, 61, 5)])
            mv = mv[np.isfinite(mv)]
            want = abs(at(x) - at(x - 5)) / np.sqrt(np.mean(mv ** 2)) if len(old) == 20 and len(mv) >= 120 else np.nan
            seen += int(np.isfinite(want))
            if not close(got[k], want):
                bad.append((name, x, got[k], want))
    eq(f"189 dollar size against plain loops ({seen} cases)", (bad, seen > 50), ([], True))
    q, bad, seen = M.grid(15), [], 0
    D = dayof(q)
    x15, y15, x240, y240 = M.oret("silver", q, 15), M.ret(q, 15), M.oret("silver", q, 240), M.ret(q, 240)
    rest, sd = rest_202(M, q, "silver")
    U = np.unique(D)
    for d in g.choice(U[45:], 6, replace=False).tolist():
        r = []
        for e in U[(U <= d)][-21:].tolist():
            k = np.isin(D, U[U < e][-20:]) & np.isfinite(x15 * y15)
            r.append((y240 - (x15[k] @ y15[k]) / (x15[k] @ x15[k]) * x240)[D == e])
        a = np.concatenate(r[:-1])
        a = a[np.isfinite(a)]
        seen += 1
        if not np.allclose(rest[D == d], r[-1], equal_nan=True) or not np.allclose(sd[(D == d) & np.isfinite(rest)], np.sqrt(np.mean((a - a.mean()) ** 2))):
            bad.append(d)
    eq(f"202 residual and its spread against plain loops ({seen} days)", bad, [])
    m, s, v = M.other["paxg"]
    got, bad, seen = paxg_flow(M, q), [], 0
    for k in np.linspace(0, len(q) - 1, 80).astype(int).tolist():
        x = q[k]
        now, old = (m > x - 60) & (m <= x), (m > x - 60 - 60 * DAY) & (m <= x - 60)
        want = s[now].sum() / (v[old].sum() / 1440) if v[now].sum() > 0 and x >= m[0] + 61 * DAY else np.nan
        seen += int(np.isfinite(want))
        if not close(got[k], want):
            bad.append((int(x), got[k], want))
    eq(f"307 values against plain loops ({seen} cases)", (bad, seen > 40), ([], True))


def selftest():
    import time
    bad, t0 = [], time.time()

    def eq(name, got, want=True):
        ok = got == want
        print("ok  " if ok else "FAIL", name, "" if ok else f"got {got} want {want}", flush=True)
        if not ok:
            bad.append(name)
    # hand-made cases
    d = dnum(date(2015, 1, 13))
    z = d * DAY
    f = {500: 1199.5, 520: 1195., 700: 1203., 701: 1204., 800: 1206., 900: 1212.}

    def level(j, m, up=1):
        k = [x for x in f if x <= m]
        v = f[max(k)] if k else 1196.
        return v if up else 2400 - v
    M = toy([d], level)
    M.h[M.t == z + 510] = 1200.                                          # exact touch from below, closes at 1199.5
    M.h[M.t == z + 515] = 1201.                                          # second touch of 1200
    M.h[M.t == z + 800] = 1210.5                                         # 1210 touched from below, closes at 1206
    M.l[M.t == z + 900] = 1199.                                          # 1200 again; 1210 crossed later on
    eq("59 first touch per level, closes back", ev_reject(M), [(z + 511, -1), (z + 801, -1)])
    M2 = toy([d], lambda j, m: level(j, m, 0))
    for a, b in ((510, 1200.), (515, 1199.), (800, 1189.5)):
        M2.l[M2.t == z + a] = b
    eq("59 mirror", ev_reject(M2), [(z + 511, 1), (z + 801, 1)])
    M = toy([d, d + 1], lambda j, m: (1206. if m < 500 else 1216. if m < 700 else 1199.) if j == 0 else 1199.5)
    M.h[M.t == z + 500] = 1221.                                          # passes 1210 and 1220: only 1210 counts
    M.h[M.t == z + 600] = 1220.                                          # so this is the first touch of 1220
    M.o[M.t == z + DAY + 60] = M.h[M.t == z + DAY + 60] = 1205.          # opens above 1200, but came from 1199 before the break
    eq("59 several levels in one bar, origin before the break", ev_reject(M), [(z + 601, -1), (z + DAY + 61, -1)])
    eq("331 turns", turns(np.array([0, 2, 1, 0, -1, 0, 3, -2, -2])).tolist(), [0, 0, 0, 0, -1, 0, 1, -1, 0])
    S = {"T1 สถานะ": np.array([1, 1]), "T1 พลิก": np.array([1, 0]), "T2 เหตุการณ์": np.array([0, -1]), "O1 สถานะ": np.array([1, 1])}
    eq("331 one vote per indicator", votes(S).tolist(), [1, 0])
    q = (np.arange(61) + 1) * DAY
    v = np.r_[np.arange(1., 61.), -100.]
    eq("choice: size, high side, low side", [bool(pick(q, v, .05, m)[60]) for m in ("abs", "high", "low")], [True, False, True])
    eq("year start", year_start([z]).tolist(), [dnum(date(2015, 1, 1)) * DAY])
    gap = np.r_[np.arange(1., 53.) * np.tile([1, -1], 26), -26.6, 100., 26.6, 100.]
    eq("86 median of the 52 weeks before only", gap_side(gap)[52:].tolist(), [-1, 1, 0, 1])
    # made-up market
    x = made_up()
    print("bars", len(x["t"]), flush=True)
    signals, rows = fake_signals, ROWS
    out = run(market(x), rows, signals)
    print(f"full run {time.time() - t0:.0f} s", flush=True)
    for k, a in out.items():
        print("   ", k[0], k[1][:40], k[2], len(a[0]), "buy", int((a[1] > 0).sum()))
    eq("every channel has signals", [k for k, a in out.items() if not len(a[0])], [])
    import os
    p = REPO + "/Research/need_accuracy/r29/defs.py"
    if os.path.exists(p):
        want = expected_keys(p)
        eq(f"channels = defs.py ({len(want)})", (sorted(map(str, want - set(out))), sorted(map(str, set(out) - want))), ([], []))
    else:
        print("NOT TESTED: channel names, defs.py not found")
    eq("sorted, one direction per minute, exits after entry and by 16:50 New York",
       all((np.diff(a[0]) > 0).all() and (a[2] > a[0]).all() and (a[2] <= next_clock(NY, "16:50", a[0])).all() and set(a[1].tolist()) <= {-1, 1} for a in out.values()))
    for frac, change in ((.80, cut_at), (.93, cut_at), (.93, poisoned)):
        q = int(x["t"][int(len(x["t"]) * frac)] // 15 * 15)
        part = run(market(change(x, q)), rows, signals)
        diff = [k for k in out if not all(np.array_equal(u[out[k][0] <= q], w[part[k][0] <= q]) for u, w in zip(out[k], part[k]))]
        n = sum(int((a[0] <= q).sum()) for a in out.values())
        eq(f"no later data ({change.__name__} at {frac:.0%}, {n} signals compared)", diff, [])
    late = []
    for r in rows:                                                       # cut exactly at decision minutes of each row
        mine = {k: a for k, a in out.items() if k[0] == r}
        mins = np.unique(np.concatenate([a[0] for a in mine.values()]))
        for q in mins[np.linspace(len(mins) * .6, len(mins) - 1, 4).astype(int)].tolist():
            part = run(market(cut_at(x, q)), [r], signals)
            late += [(k, q) for k, a in mine.items() if not all(np.array_equal(u[a[0] <= q], w[part[k][0] <= q]) for u, w in zip(a, part[k]))]
    eq("no later data, four cuts per row at its own decision minutes", late, [])
    full, odd = market(x), []
    for side in (1, -1):
        E = ev_stopmap(full, side)
        for i, v in E[-1:len(E) // 2:-(len(E) // 40)]:
            c = ev_stopmap(market(cut_at(x, int(full.t[i]) + 1)), side)[-1]
            if c[0] != i or abs(c[1] / v - 1) > 1e-9:
                odd.append((side, i, v, c))
    eq("332 density of a touch is the same number without the bars after it", odd, [])
    slow_check(full, eq)
    turned = {h: run(market(mirror(x, h)), rows, signals) for h in ("log", "dollar")}
    wrong, low = [], [1., 1.]
    for k, (a, s, e) in out.items():
        how = flips(k[0], k[1])
        a2, s2, _ = turned["log" if how == "same" else how][k]
        both, i, j = np.intersect1d(a, a2, return_indices=True)
        share = len(both) / max(len(a), len(a2), 1)
        right = float((s[i] == (s2[j] if how == "same" else -s2[j])).mean()) if len(both) else 0.
        low = [min(low[0], share), min(low[1], right)]
        if share < .97 or right < .999:
            wrong.append((k[0], k[1][:25], k[2], how, round(share, 3), round(right, 4)))
    eq("upside-down gold: same minutes (97%) and turned direction, or unchanged where gold gives no direction", wrong, [])
    print("lowest share of same minutes %.4f, of right directions %.4f" % tuple(low))
    note = ""
    try:
        real = load_in1()
        X = bars_of(market(x), 60)
        a, b = votes(real(*X)), votes(real(*(y[:4000] for y in X)))
        eq("331 real indicators, cut", bool((a[:4000] == b).all()))
        print("331 indicators voting:", sum(n.startswith("T") and not n.endswith("พลิก") for n in real(*X)))
    except ImportError as e:
        note = " (331 only with stand-in indicators)"
        print("NOT TESTED: 331 with the real indicators:", e)
    print(f"{time.time() - t0:.0f} s")
    print("SELFTEST", "FAIL " + ", ".join(bad) if bad else "PASS" + note)
    return 1 if bad else 0


def expected_keys(path):
    import runpy
    n = runpy.run_path(path)
    return {(r["rows"][0], v, x) for r in n["A"] if r["rows"][0] in ROWS for v in r["var"] for x in r["leave"]}


def main(a):
    if a[:1] == ["--selftest"]:
        return selftest()
    if len(a) < 2:
        print(__doc__)
        return 2
    with open(a[0], "rb") as f:
        x = pickle.load(f)
    rows, code = [int(r) for r in a[2:]] or ROWS, 0
    unknown = set(rows) - set(ROWS)
    if unknown:
        print("rows not in this program:", sorted(unknown))
        return 2
    M = Market(x["t"], x["P"], x["V"], x["mult"], x["other"])
    out = run(M, [r for r in rows if r != 331])
    if 331 in rows:
        try:
            out.update(run(M, [331]))
        except (ImportError, FileNotFoundError) as e:
            print("ROW 331 NOT WRITTEN:", e)
            code = 3
    with open(a[1], "wb") as f:
        pickle.dump(out, f, protocol=4)
    print(len(out), "cells", sum(len(v[0]) for v in out.values()), "signals")
    return code


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
