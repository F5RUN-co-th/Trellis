"""GA-2, cells that need no model: D5 D6 (ways out), D4 (alarm), D7 (selection), D9 D10 (two groups of trades), G5 (open interest), G6 (gold token at the weekend). Rules: cells.py
Pure functions of arrays; reading of files and the run over gold are elsewhere. Times = server minutes of bar starts; a bar is known one minute after its start"""
import numpy as np
from signals import DAY, EPS, PRICE
from market import distance


def early(desk, i, j, side, plan, wait=30, dist=None):
    """D5 -> results of both (3 each), bar out and stopped of the new one. Out at the open of the first bar from minute `wait` after the entry bar when the last close before it is worse than the entry; stop distance of the planned time in both"""
    k = np.minimum(np.searchsorted(desk.t, desk.t[i] + wait), len(desk.t) - 1); bad = (side * (desk.P[3][k - 1] - desk.P[0][i]) < 0) & (k < j); a, b = desk.both(i, j, plan=plan, dist=dist), desk.both(i, np.where(bad, k, j), plan=plan, dist=dist); z = [np.where(side > 0, x, y) for x, y in zip(a[1], a[-1])]; n = [np.where(side > 0, x, y) for x, y in zip(b[1], b[-1])]; return np.array(z[:3]), np.array(n[:3]), n[3].astype(int), n[4] > 0


def breakeven(desk, i, j, side, plan, cost=.39, dist=None):
    """D6 -> the same. Once the best mid of a finished bar is one stop distance away from the entry, the stop lies at the entry plus the cost of the round from the next bar on"""
    t, (O, H, L, _), hf = desk.t, desk.P, desk.path.hf; e = O[i]; d = distance(desk.v[i], plan) if dist is None else dist; slip = desk.slide(i, plan if dist is None else desk.like(i, dist)) * e; a = desk.both(i, j, plan=plan, dist=dist); z = [np.where(side > 0, x, y) for x, y in zip(a[1], a[-1])]; g, x, st = z[0].copy(), z[3].astype(int), z[4] > 0; m = np.full(len(i), -1); last = np.where(st, x, j)
    for w in range(int((last - i).max(initial=0))):
        k = np.minimum(i + w, len(t) - 1); m = np.where((m < 0) & (i + w < last) & (side * (np.where(side > 0, H[k], L[k]) - e) >= d * e - EPS), k, m)
    for s in (1, -1):
        q = np.flatnonzero((m >= 0) & (side == s))
        if not len(q): continue
        b = m[q] + 1; lv = e[q] * (1 + s * cost / PRICE); k = np.minimum(desk.path.hit(b, j[q], lv, s), j[q]); hit = k < j[q]; jump = hit & (s * (O[k] - lv) - hf[k] <= EPS); g[q] = np.where(hit & ~jump, s * (lv - e[q]) + hf[k] - slip[q], s * (O[k] - e[q])) / e[q] * PRICE; x[q], st[q] = k, hit
    return np.array(z[:3]), np.array([g, g - (hf[i] / e + hf[x] / O[x]) * PRICE, g - desk.low[i] - desk.low[x]]), x, st


# ---- D1-D4: which days teach a model, and when. Days = trading days in order; the 60 before the day of training are kept apart
def teach(days, train, last=None, guard=60):
    """-> the days whose results teach a model used from day `train` on, or None: all before the guard, or the `last` ones (fewer than that = no model)"""
    u = np.asarray(days); u = u[u < train][:-guard]; return None if not len(u) or last and len(u) < last else u[-last:] if last else u


def since(days, train, alarm, least=250, guard=60):
    """D4 -> how many of the newest days before the guard teach a model used from day `train` on: those after the last alarm, at least `least`, never more than there are; None = no alarm yet, all of them"""
    if alarm is None: return None
    u = np.asarray(days); u = u[u < train][:-guard]; return min(max(least, int((u > alarm).sum())), len(u))


def decay(days, train, half=250, guard=60):
    """D2 -> weight of every day: one for the newest day that teaches, half of it every `half` trading days back, zero from the guard on"""
    u = np.asarray(days); n = int((u < train).sum()) - guard; k = np.arange(len(u)); return np.where(k < n, .5 ** ((n - 1 - k) / half), 0.)


def quarters(days, first, last):
    """D3 -> first trading day of every calendar quarter in [first, last]; the model is used from that day on"""
    u = np.asarray(days); m = u.astype("M8[D]").astype("M8[M]").astype(int) // 3; k = np.r_[True, m[1:] != m[:-1]]; k[0] = u[0] == (m[0] * 3).astype("M8[M]").astype("M8[D]").astype(int); return u[k & (u >= first) & (u <= last)]


def cusum(x, mean, sd, slack=.5, limit=5.):
    """D4 -> place of the first alarm in x (nan = no trade that day, left out), or -1: the sum of max(0, before + (mean - x) / sd - slack) passes the limit"""
    s = 0.
    for k, v in enumerate(x):
        if np.isfinite(v): s = max(0., s + (mean - v) / sd - slack)
        if s > limit + EPS: return k
    return -1


def watch(n, years, model, alarms=None):
    """D4 · n days 0..n-1, years = places of the yearly trainings after day 0. model(k, d) -> daily results of the guard days of the k-th model, which is used from day d, and its daily results from day d on -> places of the alarms, places of the trainings after day 0
    fewer than 20 guard days with a trade, or no spread of their results = no alarm until the next year. `alarms` = a list of the caller, which grows while model() is asked"""
    alarms, trains, d, k = [] if alarms is None else alarms, [], 0, 0
    for end in [*years, n]:
        while True:
            g, x = (np.array([np.nan if v is None else v for v in y], float) for y in model(k, d)); g = g[np.isfinite(g)]; a = cusum(x[:end - d], g.mean(), g.std()) if len(g) >= 20 and g.std() > 0 else -1
            if a < 0: break
            alarms.append(d + a)
            if d + a + 1 >= end: break
            d += a + 1; k += 1; trains.append(d)
        if end < n: d = end; k += 1; trains.append(d)
    return alarms, trains


def seen(first, within=250):
    """D4 -> share of the runs with the alarm within so many days with a trade · first = on which day with a trade (from 1), None = no alarm"""
    if any(f is not None and f < 1 for f in first): raise ValueError("no alarm is None, the first day is 1 (cusum gives -1 and counts from 0)")
    return float(np.mean([f is not None and f <= within for f in first]))


def smallest(rate, need=.8):
    """D4 -> the smallest drop from which on every larger one is seen often enough, or None"""
    out = None
    for d in sorted(rate, reverse=True):
        if rate[d] < need - EPS: break
        out = d
    return out


# ---- differences
def paired(points):
    """A, D1-D6 · points = (day, base, new) at $0.39; "skip" = not chosen = 0, "nomodel" or "noprice" on either side = both left out -> {day: new - base}"""
    out = {}
    for d, a, b in points:
        if {a, b} & {"nomodel", "noprice"}: continue
        out[d] = out.get(d, 0.) + (0. if b == "skip" else b) - (0. if a == "skip" else a)
    return out


def bound(mean, se, z=1.645):
    """D7 -> is the lower bound above zero? no error (fewer than 30 days with a trade) = no"""
    return np.isfinite(se) & (np.asarray(mean) - z * np.nan_to_num(se) > EPS)


def chosen(G, NET, N):
    """D7 -> mean at $0.39, error, mask. G, NET, N: days x cells, daily sums before costs (error, as in run29.weights), at $0.39 (mean) and numbers of trades, up to the year before"""
    tot, dn = N.sum(0), (N > 0).sum(0); m, b = (x.sum(0) / np.maximum(tot, 1) for x in (NET, G)); se = np.where(dn >= 30, np.sqrt(((G - N * b) ** 2).sum(0) * dn / np.maximum(dn - 1, 1)) / np.maximum(tot, 1), np.nan); return m, se, bound(m, se)


def two(day, g, one):
    """D9 D10 -> mean of the trades in group one minus the mean of the others, its error from daily sums of both groups together; nan = a group is empty"""
    a, b = one, ~one; na, nb = int(a.sum()), int(b.sum())
    if not na or not nb: return np.nan, np.nan
    u, f = np.unique(day, return_inverse=True); s = np.bincount(f, np.where(a, (g - g[a].mean()) / na, -(g - g[b].mean()) / nb)); c = len(u); return g[a].mean() - g[b].mean(), float(np.sqrt((s * s).sum() * c / (c - 1))) if c > 1 else np.nan


def over_news(t_in, t_out, news):
    """D10 -> does a release minute lie in [entry, planned exit]? both are known at the entry"""
    return np.searchsorted(news, t_out, "right") > np.searchsorted(news, t_in, "left")


def may_skip(spread, spread0, jumped, jumped0):
    """D10 -> standing aside is allowed only when the spread and the share of stops passed at the open are both higher; the loss is not a reason"""
    return spread > spread0 and jumped > jumped0


def interest(reports, t, P, usable):
    """G5 · reports = [(minute of Tuesday 17:00 New York, minute of Friday 15:31, open interest)] in order; usable = the weeks row 308 keeps -> [(minute, sign of the move of gold from Tuesday to Tuesday)], only when open interest rose"""
    out = []
    for (a, _, x), (b, q, y), ok in zip(reports, reports[1:], usable[1:]):
        i, j = np.searchsorted(t, [a, b]) - 1
        if ok and y > x and i >= 0 and a - t[i] - 1 <= 5 and b - t[j] - 1 <= 5: s = int(np.sign(P[3, j] - P[3, i])); out += [(int(q), s)] * (s != 0)
    return out


def sundays(t):
    """G6 -> [(end of the last bar before the weekend, 18:05, 19:05 New York of Sunday)] of the weeks whose last bar lies on the Friday"""
    import datetime as D, clock as C
    out = []
    for k in range(int(t[0] // DAY), int(t[-1] // DAY) + 2):
        d = C.E0 + D.timedelta(k)
        if d.weekday() == 6:
            a, b = (C.server("America/New_York", d, h) for h in ("18:05", "19:05")); i = np.searchsorted(t, a - DAY) - 1
            if i >= 0 and a - t[i] - 1 < 60 * 60: out.append((int(t[i]) + 1, a, b))
    return out


def weekend(t, P, pt, px, sundays, old=360):
    """G6 · pt, px = time and price of every token trade; sundays = [(minute gold closed on Friday, 18:05, 19:05 New York)] -> {"18:05": [(minute, sign of the token's move minus the gap of gold)], "19:05": ...}
    18:05: the price of gold is the open of the week, later the last close. No trade of the token within `old` minutes at either end, or gold not open that Sunday = left out"""
    out = {"18:05": [], "19:05": []}
    for fri, *qs in sundays:
        i = np.searchsorted(t, fri) - 1
        for name, q in zip(out, qs):
            j = np.searchsorted(t, q) - 1; a, b = np.searchsorted(pt, [fri, q]) - 1
            if i < 0 or j <= i or a < 0 or fri - pt[a] > old or q - pt[b] > old or b <= a: continue
            gold = P[0, i + 1] if name == "18:05" else P[3, j]; s = int(np.sign(np.log(px[b] / px[a]) - np.log(gold / P[3, i]))); out[name] += [(int(q), s)] * (s != 0)
    return out


# ---- H: size of moves, no direction. Returns are logs, from the open of the first bar at the minute to the open of the first bar 60 minutes later
def days_of(t, full=300): u, n = np.unique(t // DAY, return_counts=True); return u[n > full]


def span(t, P, day, a=60, b=DAY):
    """log(high / low) of [a, b) of that server day, nan = no bar"""
    i, j = np.searchsorted(t, (day * DAY + a, day * DAY + b)); return float(np.log(P[1, i:j].max() / P[2, i:j].min())) if j > i else np.nan


def h1(t, P, day, days, memo=None):
    """H1 -> [yesterday, means of 5, 20, 60 days] of the span, from the trading days before `day`; None = fewer than 60"""
    u = days[days < day][-60:]; memo = {} if memo is None else memo
    if len(u) < 60: return None
    x = np.array([memo[d] if d in memo else memo.setdefault(d, span(t, P, d)) for d in u.tolist()]); return [float(x[-n:].mean()) for n in (1, 5, 20, 60)]


def flags(days, news, kinds):
    """H1 -> one flag per kind and server day, scheduled releases only · news = (minute, kind, scheduled)"""
    have = {(q // DAY, k) for q, k, s in news if s}; return [[int((d, k) in have) for k in kinds] for d in days]


def moved(t, P, q, n=60):
    """|log return| from the open at q to the open at q + n, nan = no bar within five minutes at either end"""
    from market import enter
    i, a = enter(t, np.asarray(q)); j, b = enter(t, np.asarray(q) + n); return np.where(a & b, np.abs(np.log(P[0][j] / P[0][i])), np.nan)


def rough(P, i, n):
    """volatility per minute of the n bars before bar i"""
    c = np.log(P[3, i - n - 1:i]); return float(np.sqrt((np.diff(c) ** 2).mean()))


def same_hour(t, P, q, n=20, back=90):
    """H3 -> mean |move| at the same hour of the last n days before the day of q that have one and ended before q; None = fewer"""
    w = q - DAY * np.arange(1, back); x = moved(t, P, w); x = x[np.isfinite(x)][:n]; return float(x.mean()) if len(x) == n else None


def news_ahead(q, news, n=60):
    """H3 -> is a scheduled release inside [q, q + n)?"""
    w = np.array(sorted(m for m, _, s in news if s)); q = np.asarray(q); return (np.searchsorted(w, q + n, "left") > np.searchsorted(w, q, "left")).astype(int)


def ridge(X, y, Z):
    """features in units of their own spread in the training rows; penalty once the mean diagonal (as learn.ridge1); the constant is not penalised -> predictions of Z"""
    m, s = X.mean(0), X.std(0) + 1e-9; A = (X - m) / s; S = A.T @ A; return y.mean() + (Z - m) / s @ np.linalg.solve(S + max(np.trace(S) / len(S), 1e-12) * np.eye(len(S)), A.T @ (y - y.mean()))


def yearly(day, X, y, first=2013, key=None, tied=()):
    """H1-H3 -> predictions, every year from all years before it (from 2012), nan = no model
    key = hour (H3): the target and the columns `tied` to the hour are taken as shares of the mean target of that hour in the teaching years, so that one line serves hours of different size"""
    Y = np.asarray(day).astype("M8[D]").astype("M8[Y]").astype(int) + 1970; out = np.full(len(y), np.nan); ok = np.isfinite(X).all(1)
    for v in np.unique(Y[Y >= first]):
        tr = ok & np.isfinite(y) & (Y >= 2012) & (Y < v); te = ok & (Y == v)
        if tr.sum() <= X.shape[1] + 1 or not te.any(): continue
        L = np.ones(len(y)); Z = np.array(X, float)
        if key is not None:
            L[:] = np.nan
            for k in np.unique(key[tr]): L[key == k] = y[tr & (key == k)].mean()
            Z[:, list(tied)] /= L[:, None]; te = te & np.isfinite(L)
        out[te] = ridge(Z[tr], y[tr] / L[tr], Z[te]) * L[te]
    return out


def past(day, y, key=0):
    """H1-H3 -> mean of the target over all years before the year of the row (from 2012), rows of the same key (H3: hour) only, nan = none"""
    Y = np.asarray(day).astype("M8[D]").astype("M8[Y]").astype(int) + 1970; key = np.broadcast_to(key, len(y)); out = np.full(len(y), np.nan); ok = np.isfinite(y) & (Y >= 2012)
    for v in np.unique(Y):
        for k in np.unique(key):
            tr = ok & (Y < v) & (key == k)
            if tr.any(): out[(Y == v) & (key == k)] = y[tr].mean()
    return out


def score(y, model, *means):
    """mean squared error of the model minus that of each thing it is compared with -> the largest of them, all below zero? Against the 20-day mean alone a constant wins when nothing can be known: that mean carries the noise of 20 values"""
    d = max(float(np.mean((np.asarray(model) - y) ** 2 - (np.asarray(m) - y) ** 2)) for m in means); return d, d < -1e-15


def better(day, y, model, *means):
    """-> (difference, error from daily sums) against each of them, over the rows where all are known; the cell passes only if every one is below zero beyond the line"""
    y, model, *means = (np.asarray(v, float) for v in (y, model, *means)); ok = np.isfinite(y + model + sum(means)); u, f = np.unique(np.asarray(day)[ok], return_inverse=True); n = np.bincount(f); out = []
    for m in means: d = (model[ok] - y[ok]) ** 2 - (m[ok] - y[ok]) ** 2; a = d.mean(); out.append((float(a), float(np.sqrt(((np.bincount(f, d) - n * a) ** 2).sum() * len(u) / (len(u) - 1)) / len(d))))
    return out


def hedge(gold, eur, day, n=250):
    """H4 · gold, eur = {day: 60-minute returns, None = no price} -> beta from the n days before `day`, returns of gold that day, what is left of them after beta x EURUSD; None = fewer days, or EURUSD did not move"""
    def pair(d): return np.array([(a, b) for a, b in zip(gold[d], eur[d]) if a is not None and b is not None], float).reshape(-1, 2)
    u = [d for d in sorted(gold) if d < day and d in eur][-n:]
    if len(u) < n: return None
    x = np.concatenate([pair(d) for d in u]); z = x - x.mean(0); v = (z[:, 1] ** 2).sum()
    if not v > 1e-18: return None
    b = float((z[:, 0] * z[:, 1]).sum() / v); w = pair(day); return b, w[:, 0], w[:, 0] - b * w[:, 1]


def saved(parts):
    """H4 · parts = [(returns of gold, what is left)] of the days of one year -> share of the SD of all hours together that the pair takes away, negative = it adds"""
    g, r = (np.concatenate([p[k] for p in parts]) for k in (0, 1)); return float(1 - r.std() / g.std())


HOURS = range(6, 22)
