"""Second, independent calculator for r29, written from r29_plan.md and r29_rules.md only.
usage: blind.py <in.pkl> <out.pkl>    (slip.csv next to this file, or env SLIP)
env ALT="name=value,..." switches one unclear reading (see OPT); default = the reading in the report."""
import os, sys, math, pickle, time, bisect
import datetime as dt
from zoneinfo import ZoneInfo
import numpy as np
from scipy import stats

PRICE, WAIT, DAY, EPS = 4132.477, 5, 1440, 1e-9              # EPS in dollars; a touch of the target inside a bar: share of the entry price
VOLN = 1440
SHARE = {"I": 0.02, "O": 0.016}                             # plan: rows 235/236 2%, every other row 1.6%
COUNT_I = 5442 + 2867                                        # plan: channels of rows 235/236, now and opened before
OWN_ROWS = ("283", "295", "301")                             # rules 2: rows with their own fixed target and stop
CAPS = np.array([5, 15, 30, 60, 120, 300])
OPT = dict(sysc=0,        # 1 = also walk system C: the rules of B with a cost of zero in the decision; the gains still pay the real cost
           limitwait=0,   # waiting order whose first bar comes more than 5 minutes after the decision: 0 = still alive, until signal + 13 (rule), 1 = cancelled like the other kinds
           latepick=0,    # late entry: 0 = one trade at a time chosen again, old decision minutes against the late trades' own free minutes; 1 = the trades of the on-time run, entered late
           sub=0,         # R made a correlation matrix: 0 = for the set being fused, 1 = again for every layer, 2 = once for all channels
           rawhold=0,     # 1 = sqrt(expected hold) in the swing uses the unrounded hold
           avggroup=0,    # 1 = time group of a voice from the average hold, not from the expected hold
           barhour=0,     # 1 = cost at decision uses the hour of the last closed bar
           ownroom=0,     # stop size in the swing after the stop, rows 283 295 301: 0 = from the expected hold ("other kinds"), 1 = their own fixed stop
           farbar=0)      # flip and trail, same place: time to 16:50 New York counted from 0 = the signal minute, 1 = the first bar from it
for kv in filter(None, os.environ.get("ALT", "").split(",")):
    k, v = kv.split("=")
    assert k in OPT, k
    OPT[k] = int(v)

T0 = time.time()


def say(*a):
    print(f"[{time.time()-T0:7.1f}s]", *a, flush=True)


def ymin(y):
    return (dt.date(y, 1, 1) - dt.date(1970, 1, 1)).days * DAY


def ny_marks(t0, t1):
    """server minutes of every 16:50 New York"""
    ny, sv, base = ZoneInfo("America/New_York"), ZoneInfo("Europe/Helsinki"), dt.datetime(1970, 1, 1)
    d, end, out = dt.date(1970, 1, 1) + dt.timedelta(int(t0 // DAY) - 3), int(t1 // DAY) + 10, []
    while (d - dt.date(1970, 1, 1)).days <= end:
        u = dt.datetime(d.year, d.month, d.day, 16, 50, tzinfo=ny).astimezone(dt.timezone.utc).astimezone(sv)
        out.append(int((u.replace(tzinfo=None) - base).total_seconds() // 60))
        d += dt.timedelta(1)
    return np.array(out, np.int64)


class Market:
    def __init__(s, t, P, sp, hours, slip):
        s.t = np.asarray(t, np.int64)
        s.n = len(s.t)
        assert (np.diff(s.t) > 0).all(), "t must increase"
        s.O, s.H, s.L, s.C = (np.asarray(a, float) for a in P)
        if isinstance(hours, dict):
            hours = [hours[h] for h in range(24)]
        s.hours = np.asarray(hours, float)
        assert s.hours.shape == (24,)
        s.mult = s.multiples(np.asarray(sp, float))
        s.h39 = np.fmax(0.39, s.hours[(s.t // 60) % 24]) / 2 * s.mult
        s.h28 = 0.28 / 2 * s.mult
        s.hm = s.h39 * s.O / PRICE
        r2 = np.zeros(s.n)
        r2[1:] = np.log(s.C[1:] / s.C[:-1]) ** 2
        cs = np.concatenate([[0.], np.cumsum(r2)])
        s.vol = np.full(s.n, np.nan)
        i = np.arange(VOLN + 1, s.n)
        s.vol[i] = np.sqrt(np.maximum(cs[i] - cs[i - VOLN], 0) / VOLN)
        s.ny = ny_marks(s.t[0], s.t[-1])
        s.slip_h, s.slip = slip
        s.tabs = {}
        s.first = np.zeros(s.n, bool)                       # first hour after a break of a day or more
        for a in np.r_[0, np.flatnonzero(np.diff(s.t) >= DAY) + 1]:
            s.first[a:np.searchsorted(s.t, s.t[a] + 60)] = True

    def multiples(s, sp):
        ok = np.isfinite(sp) & (sp > 0)
        ix = np.maximum.accumulate(np.where(ok, np.arange(s.n), -1))
        sp = np.where(ix >= 0, sp[ix], np.nan)
        m = np.ones(s.n)
        clock = s.t % DAY
        order = np.lexsort((s.t, clock))
        cut = np.flatnonzero(np.diff(clock[order])) + 1
        for g in np.split(order, cut):
            if len(g) < 21:
                continue
            med = np.median(np.lib.stride_tricks.sliding_window_view(sp[g], 20)[:-1], axis=1)
            with np.errstate(all="ignore"):
                q = np.where((s.t[g[20:]] - s.t[g[:-20]] <= 40 * DAY) & (med > 0), sp[g[20:]] / med, 1.)
            m[g[20:]] = np.where(np.isfinite(q), np.maximum(q, 1.), 1.)
        return m

    def next_ny(s, m):
        return s.ny[np.searchsorted(s.ny, m, side="right")]

    def through(s, e, span):
        """extra loss beyond the stop, as a share of the entry price"""
        u = ((s.t[e] * 2654435761) % (1 << 32)) / (1 << 32)      # below 2**63 for these dates
        c = np.minimum(np.searchsorted(s.slip_h, span), len(s.slip_h) - 1)
        q = u * 1000
        k = np.minimum(q.astype(int), 999)
        f = q - k
        return (s.slip[k, c] * (1 - f) + s.slip[k + 1, c] * f) / 1e4

    def series(s, name):
        """w = falls to the stop, b = falls to the target, for side +1 or -1"""
        return {("w", 1): lambda: s.L - s.hm, ("w", -1): lambda: -(s.H + s.hm),
                ("b", 1): lambda: -(s.H - s.hm), ("b", -1): lambda: s.L + s.hm}[name]()

    def first_le(s, name, start, level, span):
        """first bar >= start whose series <= level; an answer beyond start+span means none"""
        if not len(start):
            return start.copy()
        T = s.tabs.setdefault(name, [s.series(name)])
        K = int(span.max()).bit_length()
        while len(T) <= K:
            a, w = T[-1], 1 << (len(T) - 1)
            b = np.full(s.n, -np.inf)                       # windows past the data are never skipped whole
            if s.n > w:
                b[:s.n - w] = np.minimum(a[:s.n - w], a[w:])
            T.append(b)
        p = start.copy()
        for k in range(K, -1, -1):
            ok = p < s.n
            p = np.where(ok & (T[k][np.where(ok, p, 0)] > level), p + (1 << k), p)
        return p


def own_distances(C):
    """{channel: (stop, target)} as shares of the entry price, for channels whose stop has its own fixed distance.
    nan = the rules say it is fixed but the input does not give it: that channel gets no trades"""
    fix, a276 = {}, [i for i, c in enumerate(C) if str(c["row"]) == "276" and c["kind"] == "target"]
    if a276:
        fix[a276[0]] = (0.01, 0.005)
    say("row 276 target channels", [C[i]["id"] for i in a276], "1% stop:", [C[i]["id"] for i in a276[:1]])
    for i, c in enumerate(C):
        if i in fix:
            continue
        a, b = c.get("stop"), c.get("goal")
        if a is None and b is None and not (str(c["row"]) in OWN_ROWS and c["kind"] == "target"):
            continue
        fix[i] = (np.nan if a is None or (b is None and c["kind"] == "target") else float(a), np.nan if b is None else float(b))
        if not np.isfinite(fix[i][0]):
            say("WARNING no 'stop'/'goal' in the input for", c["id"], "row", c["row"], "-> no trades computed for it")
    return fix


def simulate(M, kind, own, side, now, sig, out, hold):
    """each order alone. side = true direction, now = decision minute, sig = signal minute,
    own = None or (stop, target) fixed as shares of the entry price"""
    side, now, sig, out = (np.asarray(a, np.int64) for a in (side, now, sig, out))
    N, t, n = len(now), M.t, M.n
    e0 = np.searchsorted(t, now)
    ok = e0 < n
    e0 = np.where(ok, e0, 0)
    if kind != "limit" or OPT["limitwait"]:                  # a waiting order lies at the broker, also when there is no price
        ok &= t[e0] - now <= WAIT
    e, E, close = e0.copy(), M.O[e0].copy(), out.copy()
    if kind == "limit":
        hold = np.broadcast_to(np.asarray(hold, float), (N,))
        es = np.searchsorted(t, sig)                         # bars closed before the signal minute
        ok &= es >= 60
        w = np.maximum(es[:, None] + np.arange(-60, 0), 0)
        lim = np.where(side > 0, M.L[w].min(1), M.H[w].max(1))
        last = sig + 13
        got = np.zeros(N, bool)
        for j in range(20):
            i = e0 + j
            a = ok & ~got & (i < n)
            i = np.where(a, i, 0)
            a &= t[i] <= last
            if not a.any():
                break
            op = side * M.O[i] + M.hm[i] <= side * lim + EPS
            ex = np.where(side > 0, M.L[i], -M.H[i]) + M.hm[i] <= side * lim + EPS
            f = a & (op | ex)
            E = np.where(f, np.where(op, M.O[i], lim - side * M.hm[i]), E)
            e = np.where(f, i, e)
            got |= f
        ok &= got
        close = np.minimum(t[e] + np.floor(hold).astype(np.int64), M.next_ny(sig))
    x = np.searchsorted(t, close)
    ok &= (x < n) & (x > e)
    x = np.where(ok, x, 0)
    vol = M.vol[e]
    ok &= np.isfinite(vol)
    # minutes known at entry: the planned exit minute, never the bar that turned out to be the exit
    T = M.next_ny(sig) - t[e] if kind == "flip" else hold if kind == "limit" else close - t[e]
    d = np.minimum(2 * vol * np.sqrt(np.maximum(T, 0)), 15 / PRICE)
    span = np.broadcast_to(np.asarray(T, float), (N,))       # column of the table: the same time as the stop distance
    if own:
        d = np.full(N, float(own[0]))
        ok &= np.isfinite(d)
        with np.errstate(all="ignore"):
            span = (d / (2 * vol)) ** 2                      # the hold at which the ordinary stop has this distance
    res = dict(ok=ok, e=e, x=x.copy(), why=np.zeros(N, int), gross=np.zeros(N), n39=np.zeros(N),
               n28=np.zeros(N), free=np.zeros(N, np.int64))
    J = np.flatnonzero(ok)
    if not len(J):
        return res
    s, ee, xx, EE = side[J], e[J], x[J], E[J]
    D = d[J] * EE
    gross, why, xo = s * (M.O[xx] - EE), np.zeros(len(J), int), xx.copy()
    more = M.through(ee, span[J]) * EE
    if kind == "trail":
        best, act, i = s * EE, np.arange(len(J)), ee.copy()
        while True:
            act = act[i[act] < xx[act]]
            if not len(act):
                break
            b, sa = i[act], s[act]
            S = best[act] - D[act]
            gap = (b > ee[act]) & (sa * M.O[b] - M.hm[b] <= S + EPS)
            done = gap | (np.where(sa > 0, M.L[b], -M.H[b]) - M.hm[b] <= S + EPS)
            g = np.where(gap, sa * (M.O[b] - EE[act]),
                         best[act] - sa * EE[act] - (D[act] - M.hm[b]) - more[act])      # no floor at zero here: r29_rules.md, moving stop
            k = act[done]
            gross[k], why[k], xo[k] = g[done], 1, b[done]
            best[act] = np.maximum(best[act], np.where(sa > 0, M.H[b], -M.L[b]))
            i[act] += 1
            act = act[~done]
    else:
        ps, pt = np.full(len(J), n), np.full(len(J), n)
        G = own[1] * EE if own and kind == "target" else D
        for v in (1, -1):
            k = np.flatnonzero(s == v)
            ps[k] = M.first_le(("w", v), ee[k], v * EE[k] - D[k] + EPS, xx[k] - ee[k])
            if kind == "target":
                pt[k] = M.first_le(("b", v), ee[k], -(v * EE[k] + G[k] - EPS * EE[k]), xx[k] - ee[k])
        ps, pt = np.where(ps < xx, ps, n), np.where(pt < xx, pt, n)
        q = np.minimum(pt, n - 1)
        topen = (pt < n) & (pt > ee) & (s * M.O[q] - M.hm[q] >= s * EE + G - EPS)
        tw = (pt < ps) | ((pt == ps) & topen)               # the target comes first
        k = np.flatnonzero(tw & (pt < n))
        b = pt[k]
        gross[k] = np.where(topen[k], s[k] * (M.O[b] - EE[k]), G[k] + M.hm[b])
        why[k], xo[k] = 2, b
        k = np.flatnonzero(~tw & (ps < n))
        b = ps[k]
        gap = (b > ee[k]) & (s[k] * M.O[b] - M.hm[b] <= s[k] * EE[k] - D[k] + EPS)
        gross[k] = np.where(gap, s[k] * (M.O[b] - EE[k]), -np.maximum(D[k] - M.hm[b], 0) - more[k])
        why[k], xo[k] = 1, b
    gross = gross / EE * PRICE
    res["x"][J], res["why"][J], res["gross"][J] = xo, why, gross
    res["n39"][J] = gross - M.h39[ee] - M.h39[xo]
    res["n28"][J] = gross - M.h28[ee] - M.h28[xo]
    res["free"][J] = np.where(why > 0, t[xo] + 1, np.minimum(t[xo], close[J]))
    return res


def one_at_a_time(dec, free, use):
    """indices of the signals taken, by decision minute (ties keep the given order)"""
    k = np.flatnonzero(use)
    k = k[np.argsort(dec[k], kind="stable")]
    D, F = dec[k].tolist(), free[k].tolist()
    out, i = [], 0
    while i < len(D):
        out.append(i)
        f = F[i]
        i += 1
        if i < len(D) and D[i] < f:
            i = bisect.bisect_left(D, f, i)
    return k[np.array(out, int)]


def alone(M, c, own, v, late=0):
    """every signal of channel c on side v (1 with, -1 against) as if alone, entered late minutes after the decision;
    planned exit, price and end of a waiting order stay those of the signal"""
    dec, s, out = (np.asarray(c[k], np.int64) for k in ("dec", "s", "out"))
    return simulate(M, c["kind"], own, s * v, dec + late, dec, out, c.get("hold", 0) if c["kind"] == "limit" else 0)


def as_list(r, k):
    return list(zip(k.tolist(), *(r[a][k].tolist() for a in ("e", "x", "gross", "n39", "n28", "why"))))


def late_trades(M, c, own, v, late, ontime):
    """ontime = signals taken without delay"""
    r, dec = alone(M, c, own, v, late), np.asarray(c["dec"], np.int64)
    return as_list(r, ontime[r["ok"][ontime]] if OPT["latepick"] else one_at_a_time(dec, r["free"], r["ok"]))


def in_system(c):
    """rules 8: the key system decides; when it is not set, report-only channels stay out"""
    return not c.get("report") if c.get("system") is None else bool(c["system"])


def spread_err(g, day):
    """number of days, standard error of the mean with whole days kept together"""
    n = len(g)
    if not n:
        return 0, np.nan
    inv = np.unique(day, return_inverse=True)[1].ravel()
    D = int(inv.max()) + 1
    if D < 30:
        return D, np.nan
    s = np.bincount(inv, g - g.mean())
    return D, math.sqrt((s ** 2).sum() * D / (D - 1)) / n


def summary(M, e, g, a39, a28, share):
    n = len(g)
    r = dict(n=n, days=0, **{k: np.nan for k in "gross net low se sd crit lo39 hi28".split()})
    if not n:
        return r
    D, se = spread_err(g, M.t[e] // DAY)
    r.update(days=D, gross=g.mean(), net=a39.mean(), low=a28.mean(), sd=g.std(), se=se)
    if np.isfinite(se):
        c = stats.t.isf(share / 2, D - 1)
        lo, f = r["net"] - c * se, M.first[e]
        if f.any():
            _, s2 = spread_err(g[~f], M.t[e[~f]] // DAY)
            lo = min(lo, a39[~f].mean() - c * s2) if np.isfinite(s2) else -np.inf
        r.update(crit=c, lo39=lo, hi28=r["low"] + c * se)
    return {k: (int(v) if k in ("n", "days") else float(v)) for k, v in r.items()}


def shrink(m, se):
    z, best = m / se, None
    for p in (.001, .003, .01, .03, .1, .3):
        for tau in (1, 2, 3, 5, 8):
            v = 1 + tau * tau
            l0 = math.log(1 - p) - z * z / 2
            l1 = math.log(p) - .5 * math.log(v) - z * z / (2 * v)
            tot = float(np.logaddexp(l0, l1).sum())
            if best is None or tot > best[0]:
                best = (tot, l0, l1, tau * tau / v)
    _, l0, l1, k = best
    return np.maximum(np.exp(l1 - np.logaddexp(l0, l1)) * z * k * se, 0)


def weights(M, C, own, Y):
    N = len(C)
    mean, err, hold = (np.full((N, 2), np.nan) for _ in range(3))
    for c in range(N):
        for v in (0, 1):
            tr = own[c][v]
            tx = M.t[tr["x"]]
            k = (tx >= ymin(2012)) & (tx < ymin(Y))
            if not k.any():
                continue
            g = tr["gross"][k]
            mean[c, v] = g.mean()
            hold[c, v] = (tx[k] - M.t[tr["e"][k]]).mean()
            err[c, v] = spread_err(g, tx[k] // DAY)[1]
    exp, grp = np.zeros((N, 2)), np.searchsorted(CAPS, hold)
    use = np.isfinite(err) & (err > 0)
    use &= np.array([in_system(c) for c in C])[:, None]
    pool = np.array([c["pool"] for c in C])
    for v in (0, 1):
        for p in ("I", "O"):
            for b in range(7):
                k = np.flatnonzero(use[:, v] & (pool == p) & (grp[:, v] == b))
                if len(k):
                    exp[k, v] = shrink(mean[k, v], err[k, v])
    return exp, hold


def to_corr(R):
    w, V = np.linalg.eigh((R + R.T) / 2)
    R = (V * np.maximum(w, 0)) @ V.T
    d = np.sqrt(np.maximum(np.diag(R), 1e-300))
    R = np.clip(R / d / d[:, None], 0, 1)
    np.fill_diagonal(R, 1.)
    return R


def overlap(M, own, pick, Y):
    """sameness of holding between channels, chosen side, trades out before year Y"""
    N, end = len(own), int(np.searchsorted(M.t, ymin(Y)))
    pos = np.zeros((N, end + 1), np.int8)
    for c in range(N):
        tr = own[c][pick[c]]
        k = M.t[tr["x"]] < ymin(Y)
        for a, b, s, w in zip(*(tr[q][k].tolist() for q in ("e", "x", "side", "why"))):
            pos[c, a:b + (w > 0)] = s                        # bar of a stop or target still counts as held
    S = np.zeros((N, N))
    for a in range(0, end + 1, 65536):
        q = pos[:, a:a + 65536].astype(np.float32)
        S += (q @ q.T).astype(float)
    d = np.sqrt(np.diag(S))
    q = np.outer(d, d)
    R = np.where(q > 0, np.maximum(S, 0) / np.where(q > 0, q, 1), 0.)
    np.fill_diagonal(R, 1.)
    return R


def independent(R):
    """max of 2*sum(x) - x'Rx over x >= 0"""
    k = len(R)
    if k == 1:
        return 1.
    try:
        x = np.linalg.solve(R, np.ones(k))
        if (x >= 0).all() and np.abs(R @ x - 1).max() < 1e-9 and np.linalg.eigvalsh(R)[0] > 1e-10:
            return float(x.sum())
    except np.linalg.LinAlgError:
        pass
    x = np.zeros(k)
    for it in range(20000):
        big = 0.
        for i in range(k):
            y = max(0., x[i] + 1 - R[i] @ x)
            big = max(big, abs(y - x[i]))
            x[i] = y
        if big < 1e-12:
            break
        if it % 50 == 49:                                    # finish exactly on the current support
            q = np.flatnonzero(x > 1e-9)
            y = np.zeros(k)
            y[q] = np.linalg.lstsq(R[np.ix_(q, q)], np.ones(len(q)), rcond=None)[0]
            if (y >= 0).all() and (R @ y >= 1 - 1e-9).all() and np.abs(R[q] @ y - 1).max() < 1e-9:
                x = y
                break
    return float(2 * x.sum() - x @ R @ x)


class Fuse:
    def __init__(s, R):
        s.raw, s.mem, s.fixed = R, {}, {}
        s.R = to_corr(R) if OPT["sub"] == 2 else None

    def matrix(s, full):
        if full not in s.fixed:
            q = np.ix_(full, full)
            s.fixed[full] = s.R[q] if OPT["sub"] == 2 else to_corr(s.raw[q])
        return s.fixed[full]

    def count(s, ch, full):
        ch = tuple(sorted(ch))
        key = (ch, ch if OPT["sub"] else full)
        if key not in s.mem:
            q = [key[1].index(c) for c in ch]
            s.mem[key] = independent(s.matrix(key[1])[np.ix_(q, q)])
        return s.mem[key]

    def __call__(s, votes):
        """votes = [(value, channel)], one per family"""
        v, tot = sorted((a for a in votes if a[0] > 0), key=lambda a: (-a[0], a[1])), 0.
        full = tuple(sorted(c for _, c in v))
        for i, (a, _) in enumerate(v):
            step = a - (v[i + 1][0] if i + 1 < len(v) else 0.)
            if step > 0:
                tot += step * s.count([c for _, c in v[:i + 1]], full)
        return tot


class Swing:
    """expected move in dollars at PRICE; nan = the channel cannot be used now"""
    def __init__(s, M, news):
        s.M, s.news = M, [np.sort(np.asarray(a, np.int64)) for a in news]
        s.lt, s.mem = np.log(M.O), {}

    def moves(s, a, h, until):
        t, n, b = s.M.t, s.M.n, a + h
        i, j = np.searchsorted(t, a), np.searchsorted(t, b)
        i2, j2 = np.minimum(i, n - 1), np.minimum(j, n - 1)
        ok = (i < n) & (j < n) & (t[i2] - a <= WAIT) & (t[j2] - b <= WAIT) & (t[j2] <= until)
        return (s.lt[j2] - s.lt[i2])[ok]

    def __call__(s, sig, hold):
        key = (sig, hold)
        if key not in s.mem:
            s.mem[key] = s.calc(sig, hold)
        return s.mem[key]

    def calc(s, sig, hold):
        M, h = s.M, int(math.floor(hold))
        i = int(np.searchsorted(M.t, sig))
        if i >= M.n or not np.isfinite(M.vol[i]):
            return np.nan
        r = s.moves(sig - DAY * np.arange(1, 30), h, sig)[:20]
        top = M.vol[i] * math.sqrt(hold if OPT["rawhold"] else h)
        if len(r) >= 10:
            top = max(top, math.sqrt((r ** 2).mean()))
        for ev in s.news:
            for k in range(int(np.searchsorted(ev, sig - 60)), int(np.searchsorted(ev, sig + h))):
                a = ev[:k] + (sig - ev[k])                   # same distance from each release before this one
                a = a[a + h <= sig][-12:]                    # the latest 12 whose window has ended by the signal
                if len(a) < 12:
                    return np.nan
                r = s.moves(a, h, sig)
                if len(r) < 10:
                    return np.nan
                top = max(top, math.sqrt((r ** 2).mean()))
        return float(top * PRICE)


def hold_of(q, k):
    return float(np.broadcast_to(q["hold"], (len(q["dec"]),))[k])


def cut_by_stop(sd, d):
    """spread of a driftless walk of size sd at the horizon once it is absorbed at -d (d, sd in dollars):
    variance = expected time alive share of sd^2 = integral over u in 0..1 of P(not yet at -d by u)"""
    from scipy.integrate import quad
    from scipy.special import erf
    if not (np.isfinite(sd) and sd > 0):
        return sd
    if not np.isfinite(d):
        return np.nan
    return sd * math.sqrt(quad(lambda u: 2 * u * erf(d / (sd * u * math.sqrt(2))), 0, 1, epsabs=1e-13, epsrel=1e-12, limit=200)[0])


def run_system(M, C, W, hold, fuse, swing, fix, risk, Y=2015, tell="", nocost=False):
    N = len(C)
    pick = np.where(W[:, 1] > W[:, 0], 1, 0)
    w = W[np.arange(N), pick]
    live = [c for c in range(N) if w[c] > 0 and in_system(C[c])
            and (C[c]["kind"] == "plain" or np.isfinite(hold[c, pick[c]]))]
    ev = [np.zeros((0, 3), np.int64)]
    for c in live:
        dec = np.asarray(C[c]["dec"], np.int64)
        k = np.flatnonzero((dec >= ymin(Y) - 5) & (dec < ymin(Y + 1)))
        ev.append(np.c_[dec[k], np.full(len(k), c), k])
    ev = np.concatenate(ev)
    ev = ev[np.lexsort((ev[:, 2], ev[:, 1], ev[:, 0]))]
    say(tell, "signals", len(ev), "channels", len(live))
    blocks = np.split(ev, np.flatnonzero(np.diff(ev[:, 0])) + 1) if len(ev) else []
    new, free, out = {}, -1, []
    for seen, blk in enumerate(blocks, 1):
        m = int(blk[0, 0])
        for _, c, k in blk.tolist():
            new[c] = (m, k)
        for c in [c for c, a in new.items() if m - a[0] > 5]:
            del new[c]
        if seen % 50000 == 0:
            say(tell, "minute", seen, "of", len(blocks), "trades", len(out))
        if m < free or m < ymin(Y):
            continue
        box = {}
        for c in sorted(new):
            (sg, k), q = new[c], C[c]
            age = m - sg
            H = max(1., float(q["out"][k] - sg) if q["kind"] == "plain" else float(hold[c, pick[c]]))
            if age > min(5, math.floor(H / 10)):
                continue
            val = w[c] * (1 - age / H)
            sw = swing(sg, H)
            if np.isfinite(sw):
                at = int(M.t[min(int(np.searchsorted(M.t, sg)), M.n - 1)]) if OPT["farbar"] else sg
                far = M.next_ny(np.array([sg]))[0] - at if q["kind"] in ("flip", "trail") else hold_of(q, k) if q["kind"] == "limit" else H
                vol = M.vol[min(int(np.searchsorted(M.t, sg)), M.n - 1)]
                room = fix[c][0] * PRICE if c in fix and (str(q["row"]) == "276" or OPT["ownroom"]) else min(2 * vol * math.sqrt(max(far, 1)) * PRICE, 15.) if np.isfinite(vol) else np.nan
                sw = cut_by_stop(sw, room)
            if not val > 0 or not np.isfinite(sw):
                continue
            b = int(np.searchsorted(CAPS, hold[c, pick[c]] if OPT["avggroup"] else H))
            d = int(q["s"][k]) * (1 if pick[c] == 0 else -1)
            fam, r = box.setdefault((b, d), {}), str(q["row"])
            if r not in fam or val > fam[r][0]:              # c rises, so a tie keeps the lower channel
                fam[r] = (val, c, sg, k, sw)
        last = int(np.searchsorted(M.t, m)) - 1
        if not box or last < 0:
            continue
        hr = (int(M.t[last]) if OPT["barhour"] else m) // 60 % 24
        cost, top = 0. if nocost else max(.39, M.hours[hr]) * M.mult[last], None
        for b in sorted({b for b, _ in box}):
            f = {d: fuse([(a[0], a[1]) for a in box.get((b, d), {}).values()]) for d in (1, -1)}
            net = f[1] - f[-1]
            if net == 0:
                continue
            d = 1 if net > 0 else -1
            lead = min(box[b, d].values(), key=lambda a: (-a[0], a[1]))
            over = abs(net) - cost - (0.01956 * lead[4] ** 2 if risk else 0)
            if over >= 0 and (top is None or over > top[0]):
                top = (over, d, lead)
        if top is None:
            continue
        _, d, (_, c, sg, k, _) = top
        q = C[c]
        lim = q["kind"] == "limit"
        h = np.broadcast_to(q["hold"], (len(q["dec"]),))[k] if lim else 0
        r = simulate(M, q["kind"], fix.get(c), [d], [m], [sg], [q["out"][k]], [h])
        if r["ok"][0]:
            free = int(r["free"][0])
            out.append((int(r["e"][0]), int(r["x"][0]), d, *(float(r[a][0]) for a in ("gross", "n39", "n28")), c))
        elif lim:
            free = sg + 15
    say(tell, "minutes", len(blocks), "trades", len(out))
    return out


def learned(al, dec):
    """al = every signal alone, [with, against]; each year takes the side that was better before that year"""
    use = np.zeros((2, len(dec)), bool)
    for Y in range(2013, 2021):
        past = [r["gross"][r["ok"] & (r["te"] >= ymin(2012)) & (r["tx"] < ymin(Y))] for r in al]
        if not (len(past[0]) and len(past[1])):              # nothing to learn from: no trade that year
            continue
        j = 1 if past[1].mean() > past[0].mean() else 0
        use[j] |= al[j]["ok"] & (al[j]["te"] >= ymin(Y)) & (al[j]["te"] < ymin(Y + 1))
    use[1] &= ~use[0]
    mix = {a: np.where(use[1], al[1][a], al[0][a]) for a in ("e", "gross", "n39", "n28", "free")}
    return mix, one_at_a_time(dec, mix["free"], use[0] | use[1])


def load_slip(path):
    with open(path) as f:
        h = [float(a) for a in f.readline().strip().split(",")[1:]]
    a = np.loadtxt(path, delimiter=",", skiprows=1)
    assert a.shape == (1001, len(h) + 1)
    return np.array(h), a[:, 1:]


def main(src, dst):
    with open(src, "rb") as f:
        Z = pickle.load(f)
    here = os.path.dirname(os.path.abspath(__file__))
    M = Market(Z["t"], Z["P"], Z["sp"], Z["hours"], load_slip(os.environ.get("SLIP", os.path.join(here, "slip.csv"))))
    C, N = Z["C"], len(Z["C"])
    say("bars", M.n, "channels", N, "options", OPT)
    assert len({c["id"] for c in C}) == N
    odd = {c["kind"] for c in C} - {"plain", "flip", "trail", "target", "limit"}
    assert not odd, odd
    fix = own_distances(C)
    say("channel counts", dict(Z["count"]), "| plan, rows 235/236:", COUNT_I, "" if Z["count"].get("I") == COUNT_I else "WARNING differs")
    trades, late, table, own, y1 = {}, {}, {}, [], ymin(2021)
    for i, c in enumerate(C):
        dec, s = (np.asarray(c[k], np.int64) for k in ("dec", "s"))
        share, al, mine = SHARE[c["pool"]] / Z["count"][c["pool"]], [], []
        for v in (1, -1):
            r = alone(M, c, fix.get(i), v)
            r["te"], r["tx"] = M.t[r["e"]], M.t[r["x"]]
            al.append(r)
            k = one_at_a_time(dec, r["free"], r["ok"])
            mine.append(dict(side=s[k] * v, **{a: r[a][k] for a in ("e", "x", "why", "gross")}))
            trades[c["id"], v] = as_list(r, k)
            for d in (1, 2) if c["pool"] == "O" else (1,):
                late[d, c["id"], v] = late_trades(M, c, fix.get(i), v, d, k)
            k = one_at_a_time(dec, r["free"], r["ok"] & (r["te"] >= ymin(int(c["first"]))) & (r["te"] < y1))
            table[c["id"], "ตาม" if v > 0 else "สวน"] = summary(M, *(r[a][k] for a in ("e", "gross", "n39", "n28")), share)
        own.append(mine)
        if c.get("learn"):
            mix, k = learned(al, dec)
            table[c["id"], "ทิศเรียนปีก่อนหน้า"] = summary(M, *(mix[a][k] for a in ("e", "gross", "n39", "n28")), share)
        if i % 25 == 24:
            say("channels done", i + 1)
    W, H = weights(M, C, own, 2015)
    say("weights 2015, positive", int((W > 0).sum()), "of", W.size)
    rnd = np.asarray(Z["rnd"], float)
    assert rnd.shape == W.shape, rnd.shape
    swing, system = Swing(M, Z["news"]), {}
    for name, w in (("จริง", W), ("สุ่ม", rnd)):
        R = overlap(M, own, np.where(w[:, 1] > w[:, 0], 1, 0), 2015)
        say(name, "overlap ready, lowest eigenvalue", float(np.linalg.eigvalsh(R)[0]))
        fuse = Fuse(R)
        for ab in "AB":
            system[name, ab] = run_system(M, C, w, H, fuse, swing, fix, ab == "A", tell=name + ab)
        if OPT["sysc"]:
            system[name, "C"] = run_system(M, C, w, H, fuse, swing, fix, False, tell=name + "C", nocost=True)
    with open(dst, "wb") as f:
        pickle.dump(dict(trades=trades, late=late, table=table, W={2015: (W, H)}, system=system), f)
    say("written", dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
