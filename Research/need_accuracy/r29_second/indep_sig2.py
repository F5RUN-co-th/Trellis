#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Second, independent signal program for r29, written from the text of defs.py and EXACT.md (the first program was not read).
usage: indep_sig2.py <in.pkl> <out.pkl> [row ...]   |   --selftest   |   --keys <defs.py>
in : t, P(4 x n mid o h l c), V, mult, other{name: (minute known, log price)}
out: {(row, var, leave): (dec, side, out)}
All minutes = server wall clock (Europe/Helsinki) since 1970."""
import pickle
import sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

NY, LN, SV = "America/New_York", "Europe/London", "Europe/Helsinki"
DAY = 1440
MONTH = 27600                                 # bars, EXACT.md rows 57 and 299
EPS = 1e-9                                    # r29_rules.md: an exact touch counts as reached
END = ("clock", NY, "16:50")
HOLD = lambda *m: [("hold", x) for x in m]
EV = HOLD(15, 60, 120) + [END]
ROWS = [35, 36, 45, 47, 48, 50, 57, 58, 60, 61, 62, 63, 64, 65, 70, 72, 74, 75, 78, 81, 82, 83, 172, 174, 297, 299, 305, 313, 323, 324, 326]
MARKETS = {"ทอง": None, "เงิน": "silver", "EURUSD": "eurusd", "USDJPY": "usdjpy", "หุ้น": "spx", "น้ำมัน": "wti"}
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


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    n = h + l - 7 * m + 114
    return date(y, n // 31, n % 31 + 1)


def nth_monday(y, m, n):
    d = date(y, m, 1)
    return d + timedelta(days=(0 - d.weekday()) % 7 + 7 * (n - 1))


def last_monday(y, m):
    d = date(y, m, 31)
    return d - timedelta(days=d.weekday())


def us_holidays(y):
    """full US market holidays by rule, Good Friday included"""
    def near(d):                              # Saturday -> Friday, Sunday -> Monday
        return d + timedelta(days={5: -1, 6: 1}.get(d.weekday(), 0))
    new = date(y, 1, 1)
    out = {new + timedelta(days=1) if new.weekday() == 6 else new, nth_monday(y, 1, 3), nth_monday(y, 2, 3), easter(y) - timedelta(days=2),
           last_monday(y, 5), near(date(y, 7, 4)), nth_monday(y, 9, 1), near(date(y, 12, 25))}
    n1 = date(y, 11, 1)
    out.add(n1 + timedelta(days=(3 - n1.weekday()) % 7 + 21))
    return out


def london_holidays(y):
    """305: Easter Monday, early May, late May, late August, with the moved and special days of 2012 and 2020"""
    return ({easter(y) + timedelta(days=1), date(2020, 5, 8) if y == 2020 else nth_monday(y, 5, 1), last_monday(y, 8)}
            | ({date(2012, 6, 4), date(2012, 6, 5)} if y == 2012 else {last_monday(y, 5)}))


def business_days(y, m):
    d, out, off = date(y, m, 1), [], us_holidays(y)
    while d.month == m:
        if d.weekday() < 5 and d not in off:
            out.append(d)
        d += timedelta(days=1)
    return out


def turn_of_month_days(y, m):
    """last business day of the month before, and business days 1-3 of the month"""
    p = date(y, m, 1) - timedelta(days=1)
    return [business_days(p.year, p.month)[-1]] + business_days(y, m)[:3]


# ------------------------------------------------------------------ market data
class Market:
    def __init__(s, t, P, V=None, mult=None, other=None):
        s.t = np.asarray(t, np.int64)
        s.o, s.h, s.l, s.c = (np.asarray(x, float) for x in P)
        n = s.n = len(s.t)
        assert n and (np.diff(s.t) > 0).all(), "bars must be sorted without duplicates"
        s.V = np.ones(n) if V is None else np.asarray(V, float)
        s.mult = np.ones(n) if mult is None else np.asarray(mult, float)
        s.L = np.log(s.c)
        s.r = np.r_[0., np.diff(s.L)]                                   # 1-minute log close change of each bar
        s.cum = np.cumsum(s.r ** 2)
        s.day = s.t // DAY
        s.U, s.a = np.unique(s.day, return_index=True)                  # server days that have bars; first bar
        s.b = np.r_[s.a[1:], n]                                         # one past the last bar
        s.other = {}
        for k, (m, p) in (other or {}).items():
            m, p = np.asarray(m, np.int64), np.asarray(p, float)
            g = np.isfinite(p)
            m, p = m[g], p[g]
            z = np.argsort(m, kind="stable")
            s.other[k] = (m[z], p[z])
        # completed gold trading days: Monday-Friday whose last bar is at most 300 minutes stale at 24:00
        good = (weekday(s.U) < 5) & (s.t[s.b - 1] >= (s.U + 1) * DAY - 1 - 300)
        s.T = s.U[good]
        a, b = s.a[good], s.b[good]
        s.TC = s.L[b - 1]
        s.TCraw = s.c[b - 1]
        s.TH = np.array([s.h[i:j].max() for i, j in zip(a, b)])
        s.TL = np.array([s.l[i:j].min() for i, j in zip(a, b)])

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
        q = np.arange(-(-int(s.t[0]) // k) * k, int(s.t[-1]) + 2, k, dtype=np.int64)
        q = q[s.fresh(q)]
        if first is not None:
            q = q[(q % DAY >= first) & (q % DAY <= last)]
        return q

    def since_open(s, q):
        """log price now minus log open of the first bar of the server day"""
        a = np.searchsorted(s.t, dayof(q) * DAY, "left")
        i = s.before(q)
        return np.where(a <= i, s.price(q) - np.log(s.o[np.minimum(a, s.n - 1)]), np.nan)

    def osince_open(s, name, q):
        """78/81: other market now minus its price at 01:05 server of the day of q (at most 60 minutes old)"""
        return s.oprice(name, q) - s.oprice(name, dayof(q) * DAY + 65, 60)

    def day_shape(s, q):
        """in the server day so far: position of the last close in the range (0..1), (time of first high - time of first low)
        / (start of last bar - start of first bar), number of bars"""
        pos, order, bars = np.full(len(q), np.nan), np.full(len(q), np.nan), np.zeros(len(q), int)
        for k, x in enumerate(q.tolist()):
            a, b = np.searchsorted(s.t, [(x - 1) // DAY * DAY, x], "left")
            bars[k] = b - a
            if b <= a:
                continue
            h, l = s.h[a:b], s.l[a:b]
            ih, il = int(h.argmax()), int(l.argmin())
            hi, lo = h[ih], l[il]
            if hi > lo:
                pos[k] = (s.c[b - 1] - lo) / (hi - lo)
            if b - a >= 2:
                order[k] = (s.t[a + ih] - s.t[a + il]) / (s.t[b - 1] - s.t[a])
        return pos, order, bars


def dayof(q):
    return (np.asarray(q, np.int64) - 1) // DAY


def tday(q):
    """trading day number: 16:50 to 16:50 New York; 16:50 itself opens the next one"""
    return (wall(NY, q) - 1010) // DAY


# ------------------------------------------------------------------ statistics that only use earlier days
def by_day(q, ok):
    """[(day, row indices)] of rows with ok, in day order"""
    i = np.flatnonzero(ok)
    d = dayof(q)[i]
    u, f = np.unique(d, return_index=True)
    return u, np.split(i, f[1:]) if len(i) else []


def strongest(q, v, p):
    """True where |v| >= (1-p) quantile of |v| on the 60 previous days that have values"""
    out = np.zeros(len(q), bool)
    u, g = by_day(q, np.isfinite(v))
    A = [np.abs(v[i]) for i in g]
    for j in range(60, len(u)):
        thr = np.quantile(np.concatenate(A[j - 60:j]), 1 - p)
        out[g[j]] = (A[j] >= thr) & (v[g[j]] != 0)
    return out


def pair_sums(q, x, y, W, least):
    """per decision: n, sum x, sum y, sum xy, sum xx, sum yy over the W previous days that have pairs; nan below `least` pairs"""
    out = np.full((len(q), 6), np.nan)
    u, g = by_day(q, np.isfinite(x) & np.isfinite(y))
    S = np.array([[len(i), x[i].sum(), y[i].sum(), (x[i] * y[i]).sum(), (x[i] ** 2).sum(), (y[i] ** 2).sum()] for i in g]).reshape(-1, 6)
    D = dayof(q)
    for d in np.unique(D).tolist():
        k = int(np.searchsorted(u, d, "left"))
        z = S[max(0, k - W):k].sum(0)
        if z[0] >= least:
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


def hour_rank(q, v, W=250, least=200):
    """(number below - number above) / number, among the values at the W previous points of the same hour (all W must exist)"""
    out = np.full(len(q), np.nan)
    m = q % DAY
    for h in np.unique(m).tolist():
        i = np.flatnonzero(m == h)
        x = v[i]
        for k in range(W, len(i)):
            p = x[k - W:k]
            p = p[np.isfinite(p)]
            if np.isfinite(x[k]) and len(p) >= least:
                out[i[k]] = ((p < x[k]).sum() - (p > x[k]).sum()) / len(p)
    return out


def halves(v, W=100, least=50):
    """+1 above / -1 not above the median of the usable values among the W previous events, 0 = cannot be judged"""
    v, out = np.asarray(v, float), np.zeros(len(v), int)
    for k in range(len(v)):
        p = v[max(0, k - W):k]
        p = p[np.isfinite(p)]
        if np.isfinite(v[k]) and len(p) >= least:
            out[k] = 1 if v[k] > np.median(p) else -1
    return out


# ------------------------------------------------------------------ price events (plain loops per server day)
def night_range(M, j):
    """(first bar from 08:00, end, high, low) of day j's 00:00-08:00 server range, or None"""
    a, b = M.a[j], M.b[j]
    k = a + int(np.searchsorted(M.t[a:b], M.U[j] * DAY + 480, "left"))
    return None if k == a or k == b else (k, b, M.h[a:k].max(), M.l[a:k].min())


def m5(M):
    """M5 bars: (start minute, high, low, close, has its last minute, server day)"""
    B, f = np.unique(M.t // 5, return_index=True)
    e = np.r_[f[1:], M.n]
    return B * 5, np.maximum.reduceat(M.h, f), np.minimum.reduceat(M.l, f), M.c[e - 1], M.t[e - 1] % 5 == 4, B * 5 // DAY


def ev_breakout(M):
    """35/36: first M1 close from 08:00 beyond the 00:00-08:00 range, once per side per day"""
    out = []
    for j in range(len(M.U)):
        z = night_range(M, j)
        if z is None:
            continue
        k, b, hi, lo = z
        for side, hit in ((1, M.c[k:b] > hi + EPS), (-1, M.c[k:b] < lo - EPS)):
            w = np.flatnonzero(hit)
            if len(w):
                out.append((int(M.t[k + w[0]]) + 1, side))
    return sorted(out)


def ev_round(M, step=10.):
    """58: M1 close crosses a multiple of $10, first time per server day per level per direction"""
    out = []
    for a, b in zip(M.a.tolist(), M.b.tolist()):
        c = M.c[a:b]
        up0, up1 = np.floor(c[:-1] / step + EPS), np.floor(c[1:] / step + EPS)        # highest level reached from below
        dn0, dn1 = np.ceil(c[:-1] / step - EPS), np.ceil(c[1:] / step - EPS)          # lowest level reached from above
        seen = set()
        for i in np.flatnonzero((up1 > up0) | (dn1 < dn0)).tolist():
            if up1[i] > up0[i]:
                side, lv = 1, range(int(up0[i]) + 1, int(up1[i]) + 1)
            else:
                side, lv = -1, range(int(dn1[i]), int(dn0[i]))
            new = [x for x in lv if (x, side) not in seen]
            seen.update((x, side) for x in lv)
            if new:
                out.append((int(M.t[a + i + 1]) + 1, side))
    return out


def ev_reversal(M):
    """60: directional-change confirmation at half the 00:00-08:00 range; state runs from the first bar of the day,
    only confirmations on bars from 08:00 are events; returned direction = direction of the reversal"""
    out = []
    for j in range(len(M.U)):
        z = night_range(M, j)
        if z is None or not z[2] > z[3]:
            continue
        k, b, hi_, lo_ = z
        delta, a = .5 * (hi_ - lo_) - EPS, M.a[j]
        mode, hi, lo = 0, M.c[a], M.c[a]
        for i, x in enumerate(M.c[a:b].tolist(), a):
            if mode >= 0:
                hi = max(hi, x)
            if mode <= 0:
                lo = min(lo, x)
            turn = 0
            if mode <= 0 and x >= lo + delta:
                turn, mode, hi = 1, 1, x
            elif mode >= 0 and x <= hi - delta:
                turn, mode, lo = -1, -1, x
            if turn and i >= k:
                out.append((int(M.t[i]) + 1, turn))
    return out


def ev_false_break(M, kind):
    """61: see EXACT.md; returned direction = back into the range"""
    T5, H5, L5, C5, full, D5 = m5(M)
    size, out = M.b - M.a, []
    for j, d in enumerate(M.U.tolist()):
        x, y = np.searchsorted(D5, [d, d + 1], "left")
        if kind == "day":
            p = np.flatnonzero(size[:j] > 300)
            if not len(p):
                continue
            a, b = M.a[p[-1]], M.b[p[-1]]
            hi, lo = M.h[a:b].max(), M.l[a:b].min()
        else:
            z = night_range(M, j)
            if z is None:
                continue
            hi, lo = z[2], z[3]
            x = int(np.searchsorted(T5, d * DAY + 480, "left"))
        found = []
        for side, level, X in ((1, hi, H5), (-1, lo, L5)):
            w = np.flatnonzero(side * (X[x:y] - level) > EPS)
            if not len(w):
                continue
            k = x + int(w[0])
            for i in range(k, min(k + 3, y)):
                if side * (C5[i] - level) < -EPS:
                    if full[i]:
                        found.append((int(T5[i]) + 5, -side))
                    break
        if len(found) == 2 and found[0][0] == found[1][0]:
            found = []                                                   # both directions in the same minute
        out += found
    return sorted(out)


def ev_spike(M, times=4.):
    """62: |M5 close - previous M5 close of the day| in dollars against the same hour of the 20 previous server days"""
    T5, H5, L5, C5, full, D5 = m5(M)
    k = np.flatnonzero(D5[1:] == D5[:-1]) + 1
    v, j, h = C5[k] - C5[k - 1], np.searchsorted(M.U, D5[k]), T5[k] % DAY // 60
    n = len(M.U)
    S = np.bincount(j * 24 + h, np.abs(v), n * 24).reshape(n, 24)
    N = np.bincount(j * 24 + h, minlength=n * 24).reshape(n, 24)
    out, used = [], set()
    for x, (i, jj, hh) in enumerate(zip(k.tolist(), j.tolist(), h.tolist())):
        if (jj, hh) in used or not full[i] or v[x] == 0:
            continue
        a = max(0, jj - 20)
        c = N[a:jj, hh].sum()
        if c >= 120 and abs(v[x]) >= times * S[a:jj, hh].sum() / c:
            used.add((jj, hh))
            out.append((int(T5[i]) + 5, int(np.sign(v[x]))))
    return sorted(out)


def tick_ratio(M, dec):
    """35: mean ticks of the last 15 bars (the breaking bar included) / ticks per bar of the breaking bar's server hour
    in the 20 previous server days (at least 120 bars)"""
    hr, j = M.t % DAY // 60, np.searchsorted(M.U, M.day)
    S = np.bincount(j * 24 + hr, M.V, len(M.U) * 24).reshape(-1, 24)
    N = np.bincount(j * 24 + hr, minlength=len(M.U) * 24).reshape(-1, 24)
    out = np.full(len(dec), np.nan)
    for k, q in enumerate(dec):
        i = int(M.before(q))
        a, b, h = max(0, j[i] - 20), j[i], hr[i]
        n, s = N[a:b, h].sum(), S[a:b, h].sum()
        if i >= 14 and n >= 120 and s > 0:
            out[k] = M.V[i - 14:i + 1].mean() / (s / n)
    return out


def spread_ratio(M, dec):
    """36: mean spread multiple of the last 15 bars, the breaking bar included"""
    out = np.full(len(dec), np.nan)
    for k, q in enumerate(dec):
        i = int(M.before(q))
        if i >= 14:
            out[k] = M.mult[i - 14:i + 1].mean()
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
    k = (q > M.t[0]) & (q <= M.t[-1] + 1) & (q >= START) & M.fresh(q)
    return q[k], np.array(D, np.int64)[k]


def daily_closes(M):
    """(server minute of 17:00 New York, {market: log price known then}) Monday-Friday, at most 300 minutes old;
    dates without a gold price are dropped for every market, a date without another market's price stays as nan"""
    D = [d for d in range(int(M.U[0]) - 1, int(M.U[-1]) + 2) if weekday(d) < 5]
    q = np.array([to_server(NY, d, 1020) for d in D], np.int64)
    q = q[q <= M.t[-1] + 1]
    q = q[np.isfinite(M.price(q, 300))]
    return q, {m: M.price(q, 300) if n is None else M.oprice(n, q, 300) for m, n in MARKETS.items()}


# ------------------------------------------------------------------ rows
def do_35_36(M, B, rows):
    E = ev_breakout(M)
    dec, side = np.array([x[0] for x in E], np.int64), np.array([x[1] for x in E], float)
    for row, f, more, less in ((35, tick_ratio, "tick มาก", "tick น้อย"), (36, spread_ratio, "spread กว้าง", "spread แคบ")):
        if row in rows:
            g = halves(f(M, dec.tolist()))
            B.many(row, more, EV, dec[g == 1], side[g == 1])
            B.many(row, less, EV, dec[g == -1], side[g == -1])


def do_45(M, B):
    q = M.grid(60, 360, 1260)
    sd = M.vol(q)
    pos, _, bars = M.day_shape(q)
    y = (M.price(next_clock(NY, "16:50", q), 300) - M.price(q)) / sd
    T = tday(q)
    u, f = np.unique(T, return_index=True)                               # trading days that have decision points
    f = np.r_[f, len(q)]
    for name, x in (("การวิ่ง 60 นาที", M.ret(q, 60) / (sd * np.sqrt(60))), ("ตำแหน่งในกรอบ", np.where(bars >= 61, pos - .5, np.nan))):
        x = np.clip(x, -4, 4)
        top = strongest(q, x, .10)
        z = np.where(np.isfinite(x * y), x * y, 0)
        S = np.array([z[a:b].sum() for a, b in zip(f[:-1], f[1:])])
        for w in (5, 20, 60, 250):
            s = np.zeros(len(q))
            for k in range(w, len(u)):
                s[f[k]:f[k + 1]] = np.sign(S[k - w:k].sum())
            B.many(45, f"{name} {w} วัน", HOLD(60) + [END], q[top], (s * np.sign(x))[top])


def do_47(M, B):
    q = M.grid(60, 720, 960)
    pos = M.day_shape(q)[0]
    B.many(47, "ปลายกรอบ", HOLD(60) + [END], q, np.where(pos >= .9 - EPS, 1, np.where(pos <= .1 + EPS, -1, 0)))
    v = hour_rank(q, pos)
    k = strongest(q, v, .10)
    B.many(47, "อันดับ แรงสุด 10%", HOLD(60) + [END], q[k], v[k])


def do_48(M, B):
    q = M.grid(60, 360, 1260)
    for n in (5, 15, 60, 240):
        v = M.ret(q, n)
        k = strongest(q, v, .10)
        B.many(48, f"{n} นาที", [END], q[k], v[k])


def do_50(M, B):
    q = M.U * DAY + 120
    q = q[(q <= M.t[-1] + 1) & M.fresh(q)]
    k = np.searchsorted(M.T, q // DAY, "left") - 1                       # last completed trading day before today
    for n in (1, 5, 20):
        g = k >= n
        B.many(50, f"ผลตอบแทน {n} วันก่อน", [END], q[g], M.TC[k[g]] - M.TC[k[g] - n])
    g = k >= 0
    w = M.TH[k[g]] - M.TL[k[g]]
    pos = np.where(w > 0, (M.TCraw[k[g]] - M.TL[k[g]]) / np.where(w > 0, w, 1), .5)
    B.many(50, "จุดปิดในกรอบวันก่อน", [END], q[g], np.where(pos >= .8 - EPS, 1, np.where(pos <= .2 + EPS, -1, 0)))


def slope60(M, q):
    """57: sum of log close x (order - 29.5) over the last 60 bars, order 0..59; none when the 60-minute move is missing"""
    out = np.full(len(q), np.nan)
    i, w = M.before(q), np.arange(60) - 29.5
    for k in np.flatnonzero(np.isfinite(M.ret(q, 60)) & (i >= 59)).tolist():
        L = M.L[i[k] - 59:i[k] + 1]
        out[k] = (w * (L - L[-1])).sum()                                 # the weights add up to zero, so the shift changes nothing
    return out


def day_median(q, v, W=250, least=1000):
    """median of the values at all points of the W previous days that have values (at least `least` points)"""
    out, D = np.full(len(q), np.nan), dayof(q)
    u, g = by_day(q, np.isfinite(v))
    A = [v[i] for i in g]
    for d in np.unique(D).tolist():
        k = int(np.searchsorted(u, d, "left"))
        p = np.concatenate(A[max(0, k - W):k]) if k else []
        if len(p) >= least:
            out[slice(*np.searchsorted(D, [d, d + 1]))] = np.median(p)
    return out


def do_57(M, B):
    q = M.grid(60, 360, 1260)
    parts = [hour_rank(q, x) for x in (M.ret(q, 5), M.ret(q, 15), M.ret(q, 60), M.ret(q, 240), slope60(M, q))]
    v = np.sum(parts, axis=0)                                            # nan when any of the five is missing
    top = strongest(q, v, .10)                                           # before splitting by market state
    i, sd = M.before(q), M.rv(q, MONTH)
    sd = np.where(sd > 0, sd, np.nan)
    trend = np.where(i >= MONTH, np.abs(M.L[i] - M.L[np.maximum(i - MONTH, 0)]), np.nan) / (sd * np.sqrt(MONTH))
    for name, x in (("ผันผวน", sd), ("แรงแนวโน้ม", trend)):
        mid = day_median(q, x)
        for word, m in (("ต่ำกว่า", top & (x < mid)), ("สูงกว่า", top & (x > mid))):
            B.many(57, f"{name} 20 วัน{word}ค่ากลาง 250 วัน", HOLD(60) + [END], q[m], v[m])


def events(M, B, row, var, E, flip=1):
    B.many(row, var, EV, [x[0] for x in E], [flip * x[1] for x in E])


def do_61(M, B):
    events(M, B, 61, "กรอบวันก่อน", ev_false_break(M, "day"))
    events(M, B, 61, "กรอบเอเชีย", ev_false_break(M, "asia"))


def do_63(M, B):
    q = M.grid(60, 360, 1260)
    _, v, bars = M.day_shape(q)
    v = np.where(bars >= 61, v, np.nan)
    k = strongest(q, v, .10)
    B.many(63, "", HOLD(60) + [END], q[k], v[k])


def do_64_65(M, B, row):
    q = at_times(M, *((LN, "15:00") if row == 64 else (NY, "13:30")))[0]
    B.many(row, "", HOLD(60, 120), q, M.ret(q, 60))


def do_daily(M, B, row):
    """70, 72, 74: closes known at 17:00 New York on gold's list of days; entry 18:05 New York"""
    q = at_times(M, NY, "18:05", (6, 0, 1, 2, 3))[0]
    days, P = daily_closes(M)
    k = np.searchsorted(days, q, "right") - 1                            # latest listed 17:00 not after q
    for m, p in P.items():
        if row in (70, 72):
            if row == 70 and m == "เงิน":
                continue
            for n in ((20, 60, 250) if row == 70 else (1, 5)):
                w = k >= n
                B.many(row, f"{m} {n} วัน", [END], q[w], p[k[w]] - p[k[w] - n])
        else:
            r, side = np.r_[np.nan, np.diff(p)], np.zeros(len(q))
            for i in np.flatnonzero(k >= 251).tolist():
                past = np.abs(r[k[i] - 250:k[i]])
                past = past[np.isfinite(past)]
                if len(past) > 200 and np.isfinite(r[k[i]]) and abs(r[k[i]]) >= np.quantile(past, .90):
                    side[i] = np.sign(r[k[i]])
            B.many(74, m, [END], q, side)


def do_75(M, B):
    q, D = at_times(M, NY, "18:05", (6, 0, 1, 2, 3))
    y0, y1 = (EPOCH + timedelta(days=int(M.U[0]) - 40)).year, (EPOCH + timedelta(days=int(M.U[-1]) + 40)).year
    good = {dnum(d) for y in range(y0, y1 + 1) for m in range(1, 13) for d in turn_of_month_days(y, m)}
    k = np.array([d + 1 in good for d in D.tolist()], bool)              # session date = date of the 16:50 exit
    B.many(75, "", [END], q[k], np.ones(k.sum()))


def linked(M, B, row, var, q, name, x, leaves):
    """78/81/83: strongest 10% of |x| (days without a sign count too), then x times the sign of the 60-minute correlation"""
    k = strongest(q, x, .10)
    B.many(row, var, leaves, q[k], (corr_sign(q, M.oret(name, q, 60), M.ret(q, 60)) * x)[k])


def do_78_81(M, B, row):
    q = M.grid(60, 360, 1260)
    for m in (("EURUSD", "USDJPY") if row == 78 else ("เงิน",)):
        linked(M, B, row, f"{m} 60 นาที", q, MARKETS[m], M.oret(MARKETS[m], q, 60), [END])
        linked(M, B, row, f"{m} ตั้งแต่เปิดวัน", q, MARKETS[m], M.osince_open(MARKETS[m], q), [END])


def do_82_297(M, B, row):
    q = M.grid(15)
    name = "silver" if row == 82 else "usdjpy"
    for n in (5, 15):
        x, g = M.oret(name, q, n), M.ret(q, n)
        v = beta(q, x, g) * x - g
        if row == 82:
            k = strongest(q, v, .05)
            B.many(82, f"{n} นาที", HOLD(15, 30, 60), q[k], v[k])
        else:
            for pc in (5, 1):
                k = strongest(q, v, pc / 100)
                B.many(297, f"{n} นาที แรงสุด {pc}%", HOLD(15, 60), q[k], v[k])


def do_83(M, B):
    q = M.grid(15, 135, 345)
    for m in ("EURUSD", "USDJPY", "เงิน"):
        for n in (15, 60):
            linked(M, B, 83, f"{m} {n} นาที", q, MARKETS[m], M.oret(MARKETS[m], q, n), HOLD(60, 240))


def do_172(M, B):
    q = M.grid(60)
    v = M.ret(q, 240)
    k = strongest(q, v, .10)
    B.many(172, "", HOLD(60, 240) + [END], q[k], v[k])


def do_174(M, B):
    q = M.grid(60, 120, 300)
    v = M.since_open(q)
    k = strongest(q, v, .10)
    B.many(174, "", HOLD(60, 120, 240) + [END], q[k], -v[k])


def do_299(M, B):
    leave = ("rule", "ครบเท่าหน้าต่าง ไม่เกิน 16:50 นิวยอร์ก")
    q = M.grid(15)
    end, i, unit = next_clock(NY, "16:50", q), M.before(q), M.rv(q, MONTH)
    unit = np.where(unit > 0, unit, np.nan)
    for w in (15, 60):
        x = M.ret(q, w) / unit
        m = strongest(q, x, .05)
        B.add(299, f"นาฬิกา {w}", leave, q[m], -x[m], np.minimum(q[m] + w, end[m]))
        need = np.where(np.isfinite(unit), w * unit ** 2, np.inf)
        j = np.searchsorted(M.cum, M.cum[i] - need, "right") - 1          # shortest run of bars whose squared moves reach `need`
        x = np.where(j >= 0, M.L[i] - M.L[np.maximum(j, 0)], np.nan) / unit
        m = strongest(q, x, .05)
        e = np.searchsorted(M.cum, M.cum[i] + need, "left")               # first later bar at which the same amount has passed
        out = np.where(e < M.n, M.t[np.minimum(e, M.n - 1)] + 1, end)
        B.add(299, f"ความแกว่ง {w}", leave, q[m], -x[m], np.minimum(out, end)[m])


def do_305(M, B):
    q, D = at_times(M, NY, "09:00")
    y0, y1 = (EPOCH + timedelta(days=int(M.U[0]) - 2)).year, (EPOCH + timedelta(days=int(M.U[-1]) + 2)).year
    good = {dnum(d) for y in range(y0, y1 + 1) for d in business_days(y, 1)[5:10]}
    k = np.array([d in good for d in D.tolist()], bool)
    B.many(305, "", [("clock", NY, "13:30")], q[k], -np.ones(k.sum()))
    q, D = at_times(M, LN, "10:30")
    good = {dnum(d) for y in range(y0, y1 + 1) for d in london_holidays(y)}
    k = np.array([d in good for d in D.tolist()], bool)
    B.many(305, "", HOLD(60, 240), q[k], np.ones(k.sum()))


def do_313(M, B):
    q = M.grid(15)
    x = M.ret(q, 60) / (M.vol(q) * np.sqrt(60))
    k = strongest(q, x, .05)
    q, s = q[k], np.sign(x[k])
    for m in (15, 30, 60):
        move = (M.price(q + m) - M.price(q)) / (M.vol(q) * np.sqrt(m))
        for word, side in (("ไปต่อ", s), ("ย้อน", -s)):
            g = side * move >= .5                                        # nan compares False
            for leave, hold in ((("rule", "เท่าเวลาที่รอ"), m), (("rule", "สี่เท่าเวลาที่รอ"), 4 * m)):
                B.add(313, f"{word} รอ {m}", leave, q[g] + m, side[g], q[g] + m + hold)


def order_score(L):
    """323: rows of K + 1 log prices at the piece edges -> move x (later - earlier excess squared moves) / (m^1.5 K)"""
    R = np.diff(L, axis=1)
    m = (R ** 2).mean(1, keepdims=True)
    e = R ** 2 - m
    c = np.cumsum(e, axis=1)
    m = np.where(m[:, 0] > 0, m[:, 0], np.nan)
    return (R * ((c[:, -1:] - c) - (c - e))).sum(1) / (m ** 1.5 * R.shape[1])


def order_value(M, q, w, pieces):
    """323: order_score of the last w bars; none when they span more than 1.2 w minutes, counted between the starts of
    the bar just before the window and the last bar"""
    i = M.before(q)
    v, j = np.full(len(q), np.nan), np.maximum(i - w, 0)
    g = (i >= w) & (5 * (M.t[i] - M.t[j]) <= 6 * w)
    v[g] = order_score(M.L[j[g][:, None] + np.arange(pieces + 1) * (w // pieces)])
    return v


def do_323(M, B):
    q = M.grid(15)
    for w, pieces in ((15, 15), (60, 12), (240, 12)):
        v = order_value(M, q, w, pieces)
        k = strongest(q, v, .05)
        B.many(323, f"{w}", HOLD(15, 60), q[k], v[k])


def do_324(M, B):
    q = M.grid(15)
    v = M.ret(q, 15) * M.ret(q - 15, 15) * M.ret(q - 30, 15) / M.vol(q) ** 3
    k = strongest(q, v, .05)
    B.many(324, "", HOLD(15, 60), q[k], v[k])


def do_326(M, B):
    q = M.grid(15)
    sd, end, T = M.vol(q), next_clock(NY, "16:50", q), tday(q)
    z = np.clip(M.ret(q, 60) / (sd * np.sqrt(60)), -4, 4)
    w = wall(NY, q) % DAY
    may = ~((w >= 1010) & (w < 1080))                                    # a trade may be opened at q
    for h in (15, 60):
        y = np.clip((M.price(q + h) - M.price(q)) / (sd * np.sqrt(h)), -5, 5)
        i = np.flatnonzero(may & (q + h <= end) & np.isfinite(z * y))
        u, f = np.unique(T[i], return_index=True)                        # trading days that have pairs
        S = np.array([x.sum() for x in np.split((z * y)[i], f[1:])]) if len(i) else np.zeros(0)
        N = np.diff(np.r_[f, len(i)]).astype(float)
        for life in (2, 10, 60):
            slope = np.full(len(q), np.nan)
            for d in np.unique(T).tolist():
                k = int(np.searchsorted(u, d, "left"))                   # trading days that ended at or before q
                if k:
                    g = .5 ** (np.arange(k - 1, -1, -1) / life)
                    slope[slice(*np.searchsorted(T, [d, d + 1]))] = (g * S[:k]).sum() / (g * N[:k]).sum()
            x = slope * z
            m = strongest(q, x, .05)
            B.add(326, f"ครึ่งชีวิต {life} วัน", ("hold", h), q[m], x[m])


def run(M, rows):
    B = Book(M)
    if 35 in rows or 36 in rows:
        do_35_36(M, B, rows)
    todo = {45: do_45, 47: do_47, 48: do_48, 50: do_50, 57: do_57,
            58: lambda M, B: events(M, B, 58, "", ev_round(M)),
            60: lambda M, B: events(M, B, 60, "", ev_reversal(M), -1),    # fade
            61: do_61, 62: lambda M, B: events(M, B, 62, "", ev_spike(M)), 63: do_63,
            64: lambda M, B: do_64_65(M, B, 64), 65: lambda M, B: do_64_65(M, B, 65),
            70: lambda M, B: do_daily(M, B, 70), 72: lambda M, B: do_daily(M, B, 72), 74: lambda M, B: do_daily(M, B, 74),
            75: do_75, 78: lambda M, B: do_78_81(M, B, 78), 81: lambda M, B: do_78_81(M, B, 81),
            82: lambda M, B: do_82_297(M, B, 82), 83: do_83, 172: do_172, 174: do_174, 297: lambda M, B: do_82_297(M, B, 297),
            299: do_299, 305: do_305, 313: do_313, 323: do_323, 324: do_324, 326: do_326}
    assert set(todo) | {35, 36} == set(ROWS)
    for r, f in todo.items():
        if r in rows:
            f(M, B)
            print("row", r, "done", flush=True)
    return B.out


# ------------------------------------------------------------------ checks
def toy(days, path):
    """bars 01:00-23:59 server on the given day numbers; path(day index, minute of day) = close; open = previous close"""
    t, c = [], []
    for j, d in enumerate(days):
        for m in range(60, DAY):
            t.append(d * DAY + m)
            c.append(path(j, m))
    c = np.array(c, float)
    o = np.r_[c[0], c[:-1]]
    return Market(t, (o, np.maximum(o, c), np.minimum(o, c), c))


def selftest():
    bad = []

    def eq(name, got, want):
        ok = got == want
        print("ok  " if ok else "FAIL", name, "" if ok else f"got {got} want {want}")
        if not ok:
            bad.append(name)
    d = dnum(date(2015, 1, 13))                                          # Tuesday, winter time
    z = d * DAY
    night = {300: 1201., 310: 1199.}                                     # 00:00-08:00 range 1199-1201

    def one(more, base=1200.):
        p = {**night, **more}
        return toy([d], lambda j, m: p.get(m, base))
    # clocks
    eq("16:50 NY winter", next_clock(NY, "16:50", np.array([z + 600])).tolist(), [z + 1430])
    e = dnum(date(2015, 3, 10)) * DAY
    eq("16:50 NY in the weeks when only the US has summer time", next_clock(NY, "16:50", np.array([e + 600])).tolist(), [e + 1370])
    eq("next is strictly after", next_clock(NY, "16:50", np.array([z + 1430])).tolist(), [z + DAY + 1430])
    eq("15:00 London", to_server(LN, d, 900), z + 1020)
    # 35/36
    E = ev_breakout(one({500: 1201., 540: 1201.5, 600: 1202., 700: 1198.}))
    eq("35 first close beyond each side, equal is not a break", E, [(z + 541, 1), (z + 701, -1)])
    eq("35 a break before 08:00 is part of the range", ev_breakout(one({400: 1205., 600: 1204.})), [])
    eq("35 split at the median of the previous 100", halves(list(range(100)) + [49.5, 60, 10]).tolist()[48:], [0, 0] + [1] * 50 + [-1, 1, -1])
    eq("35 the 100 events include unusable ones, 50 usable needed", [halves([np.nan] * 60 + list(range(n)) + [999.])[-1] for n in (49, 50)], [0, 1])
    M = toy(range(d - 25, d + 1), lambda j, m: 1200.)
    M.V[:] = 10
    M.V[M.t >= z + 585] = 30
    eq("35 tick ratio", np.round(tick_ratio(M, [z + 600, z + 592]), 6).tolist(), [3.0, round((8 * 10 + 7 * 30) / 150, 6)])
    M.mult[M.t >= z + 585] = 2
    eq("36 spread multiple of 15 bars", spread_ratio(M, [z + 600, z + 585]).tolist(), [2.0, 1.0])
    # 58
    p = lambda j, m: 1195. if m < 500 else 1201. if m < 510 else 1199. if m < 520 else 1201. if m < 530 else 1221.
    eq("58 first per level and direction, two levels in one bar = one signal", ev_round(toy([d], p)), [(z + 501, 1), (z + 511, -1), (z + 531, 1)])
    eq("58 mirror", ev_round(toy([d], lambda j, m: 2400 - p(j, m))), [(z + 501, -1), (z + 511, 1), (z + 531, -1)])
    eq("58 exact touch counts once", ev_round(toy([d], lambda j, m: 1205. if m < 500 else 1200. if m < 510 else 1198.)), [(z + 501, -1)])
    # 60: half range = 1
    eq("60 confirmations from 08:00", ev_reversal(one({500: 1199.})), [(z + 501, -1), (z + 502, 1)])
    eq("60 too small a reversal", ev_reversal(one({500: 1199.2})), [])
    B = Book(one({500: 1199.}))
    events(B.M, B, 60, "", ev_reversal(B.M), -1)
    eq("60 is a fade", B.out[60, "", END][1].tolist(), [1, -1])
    # 61
    f = {**{m: 1201.5 for m in range(500, 505)}, **{m: 1200.5 for m in range(505, 510)}, **{m: 1198. for m in range(600, 620)}}
    eq("61 back inside on the second bar; four bars outside = no signal", ev_false_break(one(f), "asia"), [(z + 510, -1)])
    eq("61 only the first break of the day counts", ev_false_break(one({**{m: 1202. for m in range(500, 520)}, 700: 1202.}), "asia"), [])
    M = toy([d - 1, d], lambda j, m: {300: 1201., 310: 1199.}.get(m, 1200.) if j == 0 else (1198.5 if 90 <= m < 95 else 1200.))
    eq("61 previous day's range", ev_false_break(M, "day"), [(z + 100, 1)])
    M = one(f)
    k = M.t != z + 509
    eq("61 the M5 bar that comes back must have its last minute", ev_false_break(Market(M.t[k], (M.o[k], M.h[k], M.l[k], M.c[k])), "asia"), [])
    eq("61 both directions in one minute", ev_false_break(one({500: 1202., 501: 1198.}), "asia"), [])
    # 62
    g = lambda j, m: 1200 + .1 * (m // 5 % 2) + (.8 if j == 20 and 600 <= m < 620 else 0)
    eq("62 first spike of the hour only", ev_spike(toy(range(d - 20, d + 1), g)), [(z + 605, 1)])
    eq("62 needs 120 earlier moves of the hour", [ev_spike(toy(range(d - n, d + 1), lambda j, m: g(j + 20 - n, m))) for n in (9, 10)], [[], [(z + 605, 1)]])
    # 63, 323, trading day
    pos, order, bars = one({}).day_shape(np.array([z + 360]))
    eq("63 low 10 minutes after the high, 299 minutes from first to last bar", (round(float(order[0]) * 299, 9), int(bars[0])), (-10.0, 300))
    x = np.array([[0., 1., 1., 3.], [0., -1., -1., -3.]])
    eq("323 moves 1 0 2 and the mirror", np.round(order_score(x) * (5 / 3) ** 1.5 * 3, 9).tolist(), [5.333333333, -5.333333333])
    M = toy([d - 1, d], lambda j, m: 1200 + .1 * (m % 2))
    eq("323 no value across the night break", np.isfinite(order_value(M, np.array([z + 75, z + 76]), 15, 15)).tolist(), [False, True])

    def cut(n):                                                          # n bars missing from 10:05 on
        k = (M.t < z + 605) | (M.t >= z + 605 + n)
        return Market(M.t[k], (M.o[k], M.h[k], M.l[k], M.c[k]))
    eq("323 span of 18 minutes allowed, 19 not", [bool(np.isfinite(order_value(cut(n), np.array([z + 615]), 15, 15))[0]) for n in (3, 4)], [True, False])
    # 47/57
    q = np.arange(1, 253) * DAY + 720
    r = [hour_rank(q, np.r_[[np.nan] * n, np.arange(252. - n)]) for n in (0, 50, 51)]
    eq("47 starts with 250 earlier points, 200 of them usable", [np.isfinite(x[249:]).tolist() for x in r],
       [[False, True, True], [False, True, True], [False, False, True]])
    eq("47 highest of all = 1", float(r[0][250]), 1.0)
    eq("16:50 New York opens the next trading day", np.diff(tday(np.array([z + 1429, z + 1430, z + DAY + 1429]))).tolist(), [1, 0])
    # calendars
    eq("305 business days 6-10 of January 2015", [x.day for x in business_days(2015, 1)[5:10]], [9, 12, 13, 14, 15])
    eq("305 London holidays 2015", sorted(x.isoformat()[5:] for x in london_holidays(2015)), ["04-06", "05-04", "05-25", "08-31"])
    eq("305 London holidays 2012 and 2020", [sorted(x.isoformat()[5:] for x in london_holidays(y)) for y in (2012, 2020)],
       [["04-09", "05-07", "06-04", "06-05", "08-27"], ["04-13", "05-08", "05-25", "08-31"]])
    eq("75 turn of month", [x.isoformat()[5:] for x in turn_of_month_days(2015, 2)], ["01-30", "02-02", "02-03", "02-04"])
    B = Book(toy(range(d - 6, d + 1), lambda j, m: 1200.))
    do_305(B.M, B)
    eq("305 sells at 09:00 New York", [x.tolist() for x in B.out[305, "", ("clock", NY, "13:30")]],
       [[(d - 4) * DAY + 960, (d - 1) * DAY + 960, z + 960], [-1, -1, -1], [(d - 4) * DAY + 1230, (d - 1) * DAY + 1230, z + 1230]])
    # shared rules
    B = Book(one({}))
    B.add(0, "", ("hold", 60), [z + 1370, z + 1371, z + 1430], [1, 1, 1])
    eq("exit at 16:50 allowed, later or a dead-hour entry not", B.out[0, "", ("hold", 60)][0].tolist(), [z + 1370])
    q = (np.arange(62) + 1) * DAY
    v = np.r_[np.arange(1., 61.), -100., 1.]
    eq("strongest needs 60 earlier days and keeps the sign out of the size", np.flatnonzero(strongest(q, v, .05)).tolist(), [60])
    eq("a decision at 00:00 belongs to the day before", dayof(np.array([DAY, DAY + 1])).tolist(), [0, 1])
    print("SELFTEST", "FAIL " + ", ".join(bad) if bad else "PASS")
    return 1 if bad else 0


def expected_keys(path):
    import runpy
    n = runpy.run_path(path)
    return {(r["rows"][0], v, x) for r in n["A"] if r["rows"][0] in ROWS for v in r["var"] for x in r["leave"]}


def main(a):
    if a[:1] == ["--selftest"]:
        return selftest()
    if a[:1] == ["--keys"]:                                              # compare the key strings with defs.py, on toy bars
        d = dnum(date(2015, 1, 13))
        M = toy(range(d - 1, d + 1), lambda j, m: 1200.)
        M.other = {k: (M.t + 1, M.L) for k in ("silver", "eurusd", "usdjpy", "spx", "wti")}
        got, want = set(run(M, ROWS)), expected_keys(a[1])
        print("missing", sorted(want - got, key=str), "\nextra", sorted(got - want, key=str), "\nKEYS", "PASS" if got == want else "FAIL", len(want))
        return int(got != want)
    with open(a[0], "rb") as f:
        x = pickle.load(f)
    M = Market(x["t"], x["P"], x["V"], x["mult"], x["other"])
    out = run(M, [int(r) for r in a[2:]] or ROWS)
    with open(a[1], "wb") as f:
        pickle.dump(out, f, protocol=4)
    print(len(out), "cells", sum(len(v[0]) for v in out.values()), "signals")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
