"""Answers for a whole system from its list of trades. Written from judge_rules.md only (section 11 = main rules).
usage: judge_s.py <in.pkl> <out.pkl>      out = {run name: answers}
env ALT="name=value,..." switches a sentence that can be read in more than one way (see OPT); the value in OPT = the reading used"""
import os, sys, math, pickle, time
import datetime as dt
import numpy as np
from scipy import stats

OPT = dict(short=0,       # bounds with fewer than 30 days: 0 = endless (rule, also for one single trade), 1 = no value
           soloday=0,     # number of days of a single rule: 0 = days of the entry bar (section 4), 1 = days of the exit bar
           lowmargin=0,   # lowest money "with the stop allowed for": 0 = same sum as for running out (worst + price/2000), 1 = worst only
           brokefull=1,   # broke: 1 = the whole list, also after the money has run out (rule), 0 = only until then
           entcount=0,    # opportunities entered: 0 = every opportunity that has a trade, 1 = different trades
           trysingle=0,   # with / against tries: 0 = every opportunity, 1 = one trade at a time
           fullall=0,     # money, states, steady and pays for "all goals": 0 = at the base price, 1 = at all three prices
           rawnone=0,     # not_seen, no list of raw signals given and no reason written: 0 = as an empty list (no signal), 1 = the reason is unknown (None)
           why=1)         # reasons of final: 1 = all (rule), 0 = only of the first answer that fails (cannot be chosen, else not all goals)
ALT = [kv.split("=") for kv in filter(None, os.environ.get("ALT", "").split(","))]
for k, v in ALT:
    if k in OPT:
        OPT[k] = int(v)
os.environ["ALT"] = ",".join(f"{k}={v}" for k, v in ALT if k not in OPT)
import blind as B

DAY, SHARE, POWER, START, LEVER, EPS = 1440, 0.01 / 6, 0.84, 100., 2000., 1e-9
REAL, LOSS, UNKNOWN, SAME, NONE = "มีกำไรจริง", "ไม่มีกำไร", "บอกไม่ได้", "ใช้ยืนยันไม่ได้", "ไม่มีระบบรวม"
PASS, FAIL, NOTRADE, UNCHECKED = "ผ่าน", "ไม่ผ่าน", "ไม่มีไม้", "ยังไม่ได้ตรวจ"
STEADY, UNSTEADY, HALF = "สม่ำเสมอ", "ไม่สม่ำเสมอ", "ก้ำกึ่ง"
PAYS, PAYSNOT, PAYSUNKNOWN = "คุ้ม", "ไม่คุ้ม", "ยังบอกไม่ได้ว่าคุ้ม"
NOTYET, LOSES, NEGATIVE, POSITIVE = "ยังไม่รู้", "ขาดทุนในสภาวะนี้", "เฉลี่ยติดลบ", "กำไรเฉลี่ยเป็นบวก"
NOSIGNAL, NOPROOF = "ไม่มีสัญญาณ", "มีสัญญาณแต่ไม่มีหลักฐานกำไรจากปีก่อน"
GROUPS = ("vol_low", "vol_mid", "vol_high", "down", "side", "up")


def minute(y, m=1):
    y, m = y + (m - 1) // 12, (m - 1) % 12 + 1
    return (dt.date(y, m, 1) - dt.date(1970, 1, 1)).days * DAY


def month(m):
    d = dt.date(1970, 1, 1) + dt.timedelta(int(m) // DAY)
    return f"{d.year}-{d.month:02d}"


def year_of(m):
    return (np.asarray(m, np.int64) * 60).astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970


def table(rows, width):
    a = np.asarray(rows if rows is not None and len(rows) else np.zeros((0, width)), float)
    assert a.ndim == 2 and a.shape[1] == width, a.shape
    return a[np.lexsort((a[:, 1], a[:, 0]))]


class Data:
    """what depends on the bars only"""
    def __init__(s, Z):
        s.Z, s.t, s.P, s.price = Z, np.asarray(Z["t"], np.int64), np.asarray(Z["P"], float), float(Z["price"])
        s.years, s.market = tuple(int(y) for y in Z["years"]), None
        t, C = s.t, s.P[3]
        n = len(t)
        s.breaks = t[np.r_[0, np.flatnonzero(np.diff(t) >= DAY) + 1]]
        r2 = np.r_[0., np.log(C[1:] / C[:-1]) ** 2]
        cs = np.r_[0., np.cumsum(r2)]
        s.vol = np.full(n, np.nan)
        i = np.arange(DAY + 1, n)
        s.vol[i] = np.sqrt(np.maximum(cs[i] - cs[i - DAY], 0) / DAY)
        v = s.vol[(t >= minute(2012)) & (t < minute(2015))]
        v = v[np.isfinite(v)]
        s.cuts = np.quantile(v, [1 / 3, 2 / 3]) if len(v) else np.array([np.nan, np.nan])
        last = np.r_[np.flatnonzero(np.diff(t // DAY)), n - 1]
        s.days, c = t[last] // DAY, np.log(C[last])
        s.trend = np.full(len(last) + 1, np.nan)             # for an entry on day number i (or after the last day)
        if len(c) >= 61:
            d = np.lib.stride_tricks.sliding_window_view(np.diff(c), 60)
            sd = d.std(axis=1, ddof=1)
            with np.errstate(all="ignore"):
                s.trend[61:] = np.where(sd > 0, (c[60:] - c[:-60]) / (sd * math.sqrt(60)), np.nan)

    def first_hour(s, e):
        return e - s.breaks[np.maximum(np.searchsorted(s.breaks, e, side="right") - 1, 0)] < 60

    def bar(s, e):
        i = np.searchsorted(s.t, e)
        assert (i < len(s.t)).all() and (s.t[i] == e).all(), "an entry minute is not the start of a bar"
        return i

    def blind(s):
        if s.market is None:
            B.PRICE = s.price                                # costs and the 15 dollars are in dollars at this price
            here = os.path.dirname(os.path.abspath(__file__))
            s.market = B.Market(s.t, s.P, s.Z["sp"], s.Z["hours"], B.load_slip(os.environ.get("SLIP", os.path.join(here, "slip.csv"))))
        return s.market


def error(g, day):
    """days, error of the mean with whole days kept together"""
    if not len(g):
        return 0, math.nan
    inv = np.unique(day, return_inverse=True)[1].ravel()
    D = int(inv.max()) + 1
    if D < 30:
        return D, math.nan
    a = np.bincount(inv, g - g.mean())
    return D, math.sqrt((a ** 2).sum() * D / (D - 1)) / len(g)


def bounds(g, a39, a28, day, share, cut=None):
    """mean gains, error, lower bound at .39, upper bound at .28, smallest gain found; cut = trades to leave out for the second lower bound"""
    n = len(g)
    D, se = error(g, day)
    r = dict(n=n, days=D, gross=math.nan, net=math.nan, low=math.nan, se=se, lo39=math.nan, hi28=math.nan, find=math.nan)
    if not n:
        return r
    r.update(gross=float(g.mean()), net=float(a39.mean()), low=float(a28.mean()))
    if D < 30:
        if not OPT["short"]:
            r.update(lo39=-math.inf, hi28=math.inf, find=math.inf)
        return r
    c = float(stats.t.isf(share / 2, D - 1))
    lo = r["net"] - c * se
    if cut is not None and cut.any():
        k = ~cut
        D2, s2 = error(g[k], day[k])
        lo = min(lo, float(a39[k].mean()) - c * s2) if D2 >= 30 else -math.inf
    r.update(lo39=lo, hi28=r["low"] + c * se, find=(c + POWER) * se)
    return r


# ---- a. real gain
def part_real(D, tr, late, same, solo):
    e, x, g, a39, a28 = tr[:, 0].astype(np.int64), tr[:, 1].astype(np.int64), tr[:, 3], tr[:, 4], tr[:, 5]
    day = (e if solo and not OPT["soloday"] else x) // DAY
    r = bounds(g, a39, a28, day, SHARE, D.first_hour(e))
    if solo:
        r.update(lo39=float(solo["lo39"]), hi28=float(solo["hi28"]), find=math.nan, real=solo["real"])
        return r
    if not len(tr):
        r.update(lo39=0., hi28=0., real=NONE)
        return r
    if len(tr) == 1:
        r.update({k: math.nan for k in ("gross", "net", "low")}, real=UNKNOWN)      # the bounds are endless as for any other list below 30 days
        return r
    if r["days"] < 30:
        r["real"] = UNKNOWN
    elif r["lo39"] > 0 and late is not None and late > 0:
        r["real"] = SAME if same else REAL
    else:
        r["real"] = LOSS if r["hi28"] <= 0 else UNKNOWN
    return r


# ---- b. 100 dollars
def walk(e, x, pnl, hold, slim):
    """unique minutes, closed money, money with the held trades at their worst"""
    m = np.unique(np.r_[e, x])
    i, j = np.searchsorted(m, e), np.searchsorted(m, x)
    closed = START + np.cumsum(np.bincount(j, pnl, len(m)))
    f = lambda h: np.round(closed - np.cumsum(np.bincount(i, h, len(m)) - np.bincount(j, h, len(m))), 9)
    return m, np.round(closed, 9), f(hold), f(slim)


def part_money(f, first, end):
    e, x, pnl, worst = f[:, 0].astype(np.int64), leave(f), f[:, 3], f[:, 4]
    hold = worst + f[:, 7] / LEVER * (f[:, 8] / .01)
    r = dict(y1=[0, 0], y5=[0, 0], starts=0, short=0, broke=0, other=[], low_closed=START, low_stop=START)
    for k in range((end - first) * 12):
        y, mo = first + k // 12, k % 12 + 1
        t0, q = minute(y, mo), int(np.searchsorted(e, minute(y, mo)))
        r["starts"] += 1
        m, closed, free, slim = walk(e[q:], x[q:], pnl[q:], hold[q:], worst[q:]) if q < len(e) else (np.zeros(0, np.int64), *[np.zeros(0)] * 3)
        out = np.flatnonzero(free <= 0)
        gone, stop = (int(m[out[0]]), int(out[0]) + 1) if len(out) else (None, len(m))
        counted = False
        for name, years in (("y1", 1), ("y5", 5)):
            full = minute(y + years, mo)
            if full <= minute(end):
                r[name][1] += 1
                if gone is not None and gone < full:
                    r[name][0] += 1
                    counted = True
        if gone is not None:
            r["short"] += 1
            if not counted:
                r["other"].append((month(t0), month(gone)))
        if stop:
            r["low_closed"] = min(r["low_closed"], float(closed[:stop].min()))
            r["low_stop"] = min(r["low_stop"], float((slim if OPT["lowmargin"] else free)[:stop].min()))
        r["broke"] += bool((closed if OPT["brokefull"] else closed[:stop]).min(initial=START) <= 0)
    return r


def leave(f):
    """exit minute, at least one minute after the entry"""
    return np.maximum(f[:, 1], f[:, 0] + 1).astype(np.int64)


# ---- c. years, d. income
def part_years(f, first, end):
    y = year_of(leave(f)) if len(f) else np.zeros(0, int)
    years = {int(k): float(f[y == k, 3].sum()) for k in sorted(set(range(first, end)) | set(y.tolist()))}
    full = end - first
    good = sum(bool((y == k).any()) and round(years[k], 9) > 0 for k in range(first, end))
    rest = round(sum(years.values()) - max(years.values()), 9)
    if good * 5 >= full * 4 and rest > 0:
        steady = STEADY
    else:
        steady = UNSTEADY if good * 3 < full * 2 or rest <= 0 else HALF
    return dict(years=years, full=full, good=good, rest=rest, steady=steady)


def worth_it(n, income, cost):
    """cost = dollars per month"""
    if not n or income[2] <= cost * 12:
        return PAYSNOT
    return PAYS if income[0] > cost * 12 else PAYSUNKNOWN


def part_income(f, a, years):
    n = len(f)
    each = float(f[:, 3].mean()) if n else 0.
    income = [v * n / years if n else 0. for v in (a["lo39"], each, a["hi28"])]
    return dict(income=income, each=each, pays=worth_it(n, income, 15))


# ---- states of the market
def tags(D, e):
    v, (a, b) = D.vol[D.bar(e)], D.cuts
    vol = np.where(np.isfinite(v) & np.isfinite(a), np.where(v <= a, 0, np.where(v <= b, 1, 2)), -1)
    w = D.trend[np.searchsorted(D.days, e // DAY)]
    return vol, np.where(np.isfinite(w), np.where(w < -.5, 0, np.where(w > .5, 2, 1)), -1)


def part_states(D, tr):
    e, day = tr[:, 0].astype(np.int64), tr[:, 1].astype(np.int64) // DAY
    vol, trend = tags(D, e)
    out = {}
    for i, name in enumerate(GROUPS):
        k = (vol if i < 3 else trend) == i % 3
        r = bounds(tr[k, 3], tr[k, 4], tr[k, 5], day[k], .05)
        said = NOTYET if r["days"] < 30 else LOSES if r["hi28"] <= 0 else NEGATIVE if r["net"] <= 0 else POSITIVE
        out[name] = dict(n=r["n"], days=r["days"], net=r["net"], lo=r["lo39"], hi=r["hi28"], said=said)
    return dict(group=out, untagged=int(((vol < 0) | (trend < 0)).sum()))


# ---- e. trades in the opportunities
def in_opportunity(f, opp):
    """trade number of each opportunity, -1 = none"""
    e, x, a, z = f[:, 0], leave(f), opp[:, 0], opp[:, 1]
    if not len(e):
        return np.full(len(a), -1)
    k = np.searchsorted(e, a, side="right")
    held = (k > 0) & (x[np.maximum(k - 1, 0)] > a)
    later = (k < len(e)) & (e[np.minimum(k, len(e) - 1)] < z)
    return np.where(held, k - 1, np.where(later, k, -1))


def week_of(m):
    return (np.asarray(m, np.int64) // DAY + 3) // 7         # day 0 is a Thursday


def weekly(f, used, first, end):
    w0, w1 = int(week_of(minute(first))), int(week_of(minute(end) - 1))
    w = week_of(leave(f)[used]) - w0
    far = (w < 0) | (w > w1 - w0)
    if far.any():
        print("WARNING", int(far.sum()), "trades close outside the weeks of the test; put into the nearest week", flush=True)
    return np.bincount(np.clip(w, 0, w1 - w0), f[used, 3], w1 - w0 + 1)


DRAWS = {}


def rule_draw(n):
    """week numbers of the 1,000 rounds of each block length, as the rule fixes them"""
    if n not in DRAWS:
        rng = np.random.default_rng(11)
        DRAWS.clear()
        DRAWS[n] = [((rng.integers(0, n, (1000, -(-n // b)))[:, :, None] + np.arange(b)) % n).reshape(1000, -1)[:, :n] for b in (1, 4, 26)]
    return DRAWS[n]


def rule_range(w):
    q = [np.quantile(w[i].mean(axis=1), [.05, .95]) for i in rule_draw(len(w))]
    return float(min(a[0] for a in q)), float(max(a[1] for a in q))


def own_range(w, rounds=20000):
    """the same idea with other random numbers and sums taken from running totals"""
    n, rng, q = len(w), np.random.default_rng(20261231), []
    for b in (1, 4, 26):
        cs, k, rest = np.r_[0., np.cumsum(np.r_[w, w])], n // b, n % b
        i = rng.integers(0, n, (rounds, k + (rest > 0)))
        s = (cs[i[:, :k] + b] - cs[i[:, :k]]).sum(axis=1)
        if rest:
            s = s + cs[i[:, k] + rest] - cs[i[:, k]]
        q.append(np.quantile(s / n, [.05, .95]))
    return float(min(a[0] for a in q)), float(max(a[1] for a in q))


def part_chance(f39, f28, opp, first, end, own=True):
    out, says = dict(opportunities=len(opp)), []
    for name, f in (("39", f39), ("28", f28)):
        k = in_opportunity(f, opp)
        used = np.unique(k[k >= 0])
        w = weekly(f, used, first, end)
        entered = len(used) if OPT["entcount"] else int((k >= 0).sum())
        unsaid = int(((k < 0) & (opp[:, 2] == 0)).sum())
        lo, hi = rule_range(w)
        if unsaid or entered and hi <= 0:
            say = FAIL
        else:
            say = PASS if entered >= 30 and len(w) >= 52 and lo > 0 else UNKNOWN
        says.append(say)
        out[name] = dict(entered=entered, unsaid=unsaid, trades=len(used), weeks=len(w), week=w, lo=lo, hi=hi, own=own_range(w) if own else None, said=say)
    out["said"] = NOTRADE if not len(f39) else PASS if says[0] == PASS else FAIL if says == [FAIL, FAIL] else UNKNOWN
    return out


# ---- trades that were passed over
def passed_over(tr, sh):
    """trades of C entered while the system held nothing; a trade of the system entered in the same bar = not passed over, even when stopped in that bar"""
    if not len(tr) or not len(sh):
        return np.ones(len(sh), bool)
    k = np.searchsorted(tr[:, 0], sh[:, 0], side="right") - 1
    last = tr[np.maximum(k, 0)]
    return (k < 0) | (last[:, 0] < sh[:, 0]) & (last[:, 1] <= sh[:, 0])


def not_seen(tr, opp, why, raw=None):
    """opportunities [a, z) neither entered nor held at a, in order of time
    tr = trades (entry, exit, ...); why = {minute: reason written then}; raw = sorted minutes with a raw signal, or None
    gives (minutes a of the ones the system did not see, [(a, z, reason) of every one not entered])"""
    q = np.array(sorted((int(o[0]), int(o[1])) for o in opp), np.int64).reshape(-1, 2)
    tr = np.array(sorted((int(r[0]), int(r[1])) for r in tr), np.int64).reshape(-1, 2)
    empty = [m for m, s in why.items() if not isinstance(s, str) or not s]
    if empty:
        raise ValueError(f"reason without a text at {empty[:5]}")
    said = np.array(sorted(why), np.int64)
    sig = np.asarray([] if raw is None else raw, np.int64)
    if (np.diff(sig) < 0).any():
        raise ValueError("raw signals are not in order")
    a, z = q[:, 0], q[:, 1]
    inside = lambda m: np.searchsorted(m, z, side="left") > np.searchsorted(m, a, side="left")      # any of m in [a, z)
    before = np.searchsorted(tr[:, 0], a, side="left")
    latest = np.r_[np.iinfo(np.int64).min, np.maximum.accumulate(tr[:, 1])]                         # last exit of the trades entered before a
    out = ~(inside(tr[:, 0]) | (latest[before] > a))
    first, spoken, signal = np.searchsorted(said, a, side="left"), inside(said), inside(sig)
    silent = None if raw is None and OPT["rawnone"] else NOSIGNAL
    rows = [(int(a[i]), int(z[i]), why[int(said[first[i]])] if spoken[i] else NOPROOF if signal[i] else silent) for i in np.flatnonzero(out)]
    return [r[0] for r in rows if r[2] in (NOSIGNAL, NOPROOF, None)], rows


def tries(D, unseen):
    """with and against the 5-minute bar of every opportunity the system did not see, held 60 minutes"""
    a = np.sort(np.asarray(unseen, np.int64))
    M = D.blind()
    j = np.searchsorted(D.t, a) - 1
    a, j = a[j >= 0], j[j >= 0]
    k = a + 60 <= M.next_ny(a)
    a, j = a[k], j[k]
    if len(a) < 30:
        return dict(n=len(a), with_=None, against=None)
    i = np.searchsorted(D.t, D.t[j] - 4)
    up = np.where(D.P[3][j] >= D.P[0][i], 1, -1)
    out = dict(n=len(a))
    for name, v in (("with_", 1), ("against", -1)):
        r = B.simulate(M, "plain", None, up * v, a, a, a + 60, 0)
        q = B.one_at_a_time(a, r["free"], r["ok"]) if OPT["trysingle"] else np.flatnonzero(r["ok"])
        out[name] = bounds(r["gross"][q], r["n39"][q], r["n28"][q], D.t[r["x"][q]] // DAY, SHARE)
    M.tabs.clear()
    return out


def part_skip(D, tr, shadow, unseen, solo):
    if solo and shadow is None and unseen is None:
        return dict(n=None, lo=math.nan, hi=math.nan, find=math.nan, with_=None, against=None, said=UNCHECKED)
    if not len(tr):
        return dict(n=None, lo=math.nan, hi=math.nan, find=math.nan, with_=None, against=None, said=NOTRADE)
    assert shadow is not None, "shadow (trades of system C) is missing"
    sh = table(shadow, 6)
    sh = sh[passed_over(tr, sh)]
    r = bounds(sh[:, 3], sh[:, 4], sh[:, 5], sh[:, 1].astype(np.int64) // DAY, SHARE)
    y = tries(D, unseen) if unseen is not None else dict(n=0, with_=None, against=None)
    more = any(q is not None and q["lo39"] > 0 for q in (r, y["with_"], y["against"]))
    say = FAIL if more else PASS if not r["n"] or r["hi28"] <= 0 else UNKNOWN
    return dict(n=r["n"], days=r["days"], net=r["net"], lo=r["lo39"], hi=r["hi28"], find=r["find"], tried=y["n"], with_=y["with_"], against=y["against"], said=say)


def judge(D, run, own=True):
    solo = run.get("solo")
    first, end = int(solo["first"]) if solo else D.years[0], D.years[1]
    tr, f39, f28 = table(run["tr"], 6), table(run["file39"], 9), table(run["file28"], 9)
    assert len(tr) == len(f39) == len(f28), "tr, file39 and file28 have different lengths"
    late = run.get("late")
    r = part_real(D, tr, late, run.get("same"), solo)
    r.update(late=late, price=D.price, same=run.get("same"))
    r.update(part_money(f39, first, end))
    r.update(part_years(f39, first, end))
    r.update(part_income(f39, r, end - first))
    r.update(part_states(D, tr))
    r["chance"] = part_chance(f39, f28, table(run["opp"], 3), first, end, own)
    r["skip"] = part_skip(D, tr, run.get("shadow"), run.get("unseen"), solo)
    return r


# ---- the two last answers
def final(base, others, cost=None):
    """answers at the base price and at the two other prices ({name: answers} or a list in the order -25, +25);
    cost = real cost of the machine in dollars per month, when given. returns can be chosen, all goals reached, {(price, what failed)}"""
    if not isinstance(others, dict):
        assert len(others) == 2
        others = dict(zip(("-25", "+25"), others))
    if base["real"] != REAL:
        return False, False, {("base", {SAME: "same", NONE: "no_trades"}.get(base["real"], "real"))}
    prices, choose, full = {"base": base, **others}, set(), set()
    miss = [(p, k) for p, r in prices.items() for k in ("n", "days") if r.get(k) is None]
    if miss:
        raise ValueError(f"missing: {miss}")
    read = {}
    for p, r in prices.items():
        if r["days"] < 30:
            choose.add((p, "no_trades" if not r["n"] else "days"))
        else:
            read[p] = dict(net=r.get("net"), late=r.get("late"), real=r.get("real"), chance=(r.get("chance") or {}).get("said"), skip=(r.get("skip") or {}).get("said"))
    empty = [(p, k) for p, r in read.items() for k, v in r.items() if v is None or v == "" or isinstance(v, float) and math.isnan(v)]
    if empty:
        raise ValueError(f"no value: {empty}")
    for p, r in read.items():
        if r["real"] == SAME:
            choose.add((p, "same"))
        elif r["real"] == NONE:
            choose.add((p, "no_trades"))
        elif r["real"] == LOSS:
            choose.add((p, "real"))
        if r["chance"] == FAIL or p == "base" and r["chance"] != PASS:
            choose.add((p, "chance"))
        if r["skip"] == FAIL:
            choose.add((p, "skip"))
        if p != "base":
            choose |= {(p, k) for k in ("net", "late") if not r[k] > 0}
        full |= {(p, k) for k, good in (("real", REAL), ("chance", PASS), ("skip", PASS)) if r[k] != good and not (k == "real" and {(p, "same"), (p, "no_trades")} & choose)}
    if cost is not None and worth_it(base["n"], base["income"], cost) == PAYSNOT:
        choose.add(("base", "pays"))
    for p, r in prices.items() if OPT["fullall"] else [("base", base)]:
        if p not in read:
            continue
        full |= {(p, k) for k, bad in (("money", r["short"] > 0), ("steady", r["steady"] != STEADY), ("untagged", r["untagged"] > 0),
                                       ("pays", worth_it(r["n"], r["income"], 15 if cost is None else cost) != PAYS)) if bad}
        full |= {(p, g) for g in GROUPS if r["group"][g]["said"] != POSITIVE}
    why = choose | full if OPT["why"] else choose or full
    return not choose, not choose and not full, why


# ---- helpers for tests at the borders
def shift(run, d):
    """every gain of the run moved by d dollars; worst = the larger of the old one and the new loss"""
    out = dict(run)
    a = np.array(table(run["tr"], 6)); a[:, 3:6] += d; out["tr"] = a
    for k in ("file39", "file28"):
        a = np.array(table(run[k], 9)); a[:, 3] += d; a[:, 4] = np.maximum(a[:, 4], -a[:, 3]); out[k] = a
    return out


def edges(D, run, eps=1e-6):
    """{border: (d just below it, d just above it)}: the shifts at which one answer changes"""
    r, out = judge(D, run, own=False), {}
    n, Y = r["n"], r["full"]
    if not n:
        return out
    put = lambda name, d: out.__setitem__(name, (d - eps, d + eps)) if math.isfinite(d) else None
    if not run.get("solo"):                                  # the bounds of a single rule are given, a shift does not move them
        put("lo39", -r["lo39"]); put("hi28", -r["hi28"])
        put("income_lo", 180 * Y / n - r["lo39"]); put("income_hi", 180 * Y / n - r["hi28"])
    f39, f28 = table(run["file39"], 9), table(run["file28"], 9)
    y = year_of(leave(f39))
    for k in range(int(y.min()), int(y.max()) + 1):
        if (y == k).any():
            put(f"year_{k}", -r["years"][k] / int((y == k).sum()))
    for g, q in r["group"].items():
        if q["days"] >= 30:
            put(f"{g}_net", -q["net"]); put(f"{g}_hi", -q["hi"])
    opp = table(run["opp"], 3)
    for name, f in (("39", f39), ("28", f28)):
        k = in_opportunity(f, opp)
        used = np.unique(k[k >= 0])
        if not len(used):
            continue
        w = r["chance"][name]["week"]
        one = np.array(f); one[:, 3] = 1.
        c = weekly(one, used, r_first(D, run), D.years[1])
        for side in (0, 1):                                  # the bound grows with d, because no week has fewer than 0 trades
            a, b = -1., 1.
            while rule_range(w + a * c)[side] > 0 and a > -1e6: a *= 4
            while rule_range(w + b * c)[side] <= 0 and b < 1e6: b *= 4
            if a <= -1e6 or b >= 1e6:
                continue
            while b - a > eps / 100:
                m = (a + b) / 2
                a, b = (a, m) if rule_range(w + m * c)[side] > 0 else (m, b)
            put(f"chance_{('lo', 'hi')[side]}_{name}", b)
    return out


def r_first(D, run):
    return int(run["solo"]["first"]) if run.get("solo") else D.years[0]


def main(src, dst):
    with open(src, "rb") as f:
        Z = pickle.load(f)
    T, D, out = time.time(), Data(Z), {}
    print("bars", len(D.t), "price", D.price, "years", D.years, "cuts", D.cuts.tolist(), "options", OPT, f"{time.time()-T:.1f}s", flush=True)
    for run in Z["runs"]:
        T = time.time()
        assert run["name"] not in out, run["name"]
        r = out[run["name"]] = judge(D, run)
        print(run["name"], "trades", r["n"], "days", r["days"], "| y1", r["y1"], "y5", r["y5"], "short", r["short"], "of", r["starts"], f"| {time.time()-T:.1f}s", flush=True)
    with open(dst, "wb") as f:
        pickle.dump(out, f)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
