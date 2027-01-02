"""GA-2, cells that need no model: D5 D6 (ways out), D4 (alarm), D7 (selection), D9 D10 (two groups of trades), G5 (open interest), G6 (gold token at the weekend). Rules: cells.py
Pure functions of arrays; reading of files and the run over gold are elsewhere. Times = server minutes of bar starts; a bar is known one minute after its start"""
import numpy as np
from signals import DAY, EPS, PRICE
from market import distance


def early(desk, i, j, side, plan, wait=30):
    """D5 -> results of both (3 each), bar out and stopped of the new one. Out at the open of the first bar from minute `wait` after the entry bar when the last close before it is worse than the entry; stop distance of the planned time in both"""
    k = np.minimum(np.searchsorted(desk.t, desk.t[i] + wait), len(desk.t) - 1); bad = (side * (desk.P[3][k - 1] - desk.P[0][i]) < 0) & (k < j); a, b = desk.both(i, j, plan=plan), desk.both(i, np.where(bad, k, j), plan=plan); z = [np.where(side > 0, x, y) for x, y in zip(a[1], a[-1])]; n = [np.where(side > 0, x, y) for x, y in zip(b[1], b[-1])]; return np.array(z[:3]), np.array(n[:3]), n[3].astype(int), n[4] > 0


def breakeven(desk, i, j, side, plan, cost=.39):
    """D6 -> the same. Once the best mid of a finished bar is one stop distance away from the entry, the stop lies at the entry plus the cost of the round from the next bar on"""
    t, (O, H, L, _), hf = desk.t, desk.P, desk.path.hf; e = O[i]; d = distance(desk.v[i], plan); slip = desk.slide(i, plan) * e; a = desk.both(i, j, plan=plan); z = [np.where(side > 0, x, y) for x, y in zip(a[1], a[-1])]; g, x, st = z[0].copy(), z[3].astype(int), z[4] > 0; m = np.full(len(i), -1); last = np.where(st, x, j)
    for w in range(int((last - i).max(initial=0))):
        k = np.minimum(i + w, len(t) - 1); m = np.where((m < 0) & (i + w < last) & (side * (np.where(side > 0, H[k], L[k]) - e) >= d * e - EPS), k, m)
    for s in (1, -1):
        q = np.flatnonzero((m >= 0) & (side == s))
        if not len(q): continue
        b = m[q] + 1; lv = e[q] * (1 + s * cost / PRICE); k = np.minimum(desk.path.hit(b, j[q], lv, s), j[q]); hit = k < j[q]; jump = hit & (s * (O[k] - lv) - hf[k] <= EPS); g[q] = np.where(hit & ~jump, s * (lv - e[q]) + hf[k] - slip[q], s * (O[k] - e[q])) / e[q] * PRICE; x[q], st[q] = k, hit
    return np.array(z[:3]), np.array([g, g - (hf[i] / e + hf[x] / O[x]) * PRICE, g - desk.low[i] - desk.low[x]]), x, st


def cusum(x, mean, sd, slack=.5, limit=5.):
    """D4 -> place of the first alarm in x (daily results of the days with trades), or -1: the sum of max(0, before + (mean - x) / sd - slack) passes the limit"""
    s = 0.
    for k, v in enumerate(x):
        s = max(0., s + (mean - v) / sd - slack)
        if s > limit: return k
    return -1


def retrain(day, x, year_starts, guard):
    """D4 -> [(day from which a model is used, why)] : every year start and the day after an alarm. guard(d) -> mean and sd of the daily results of the 60 days before d of the model that starts on d. x = daily results, one column per model is not needed: x(d, e) gives days and results of the model started on d, before day e"""
    out = [(int(year_starts[0]), "year")]; ys = [int(y) for y in year_starts[1:]] + [int(day[-1]) + 1]
    for y in ys:
        while True:
            d = out[-1][0]; u, r = x(d, y); mean, sd = guard(d); k = cusum(r, mean, sd) if sd > 0 else -1
            if k < 0 or int(u[k]) + 1 >= y: break
            out.append((int(u[k]) + 1, "alarm"))
        if y <= day[-1]: out.append((y, "year"))
    return out


def chosen(G, N, z=1.645):
    """D7 -> mask of cells whose lower bound is above zero. G, N: days x cells, daily sums at $0.39 and numbers of trades up to the year before; the error is that of run29.weights"""
    tot, dn = N.sum(0), (N > 0).sum(0); m = G.sum(0) / np.maximum(tot, 1); se = np.sqrt(((G - N * m) ** 2).sum(0) * dn / np.maximum(dn - 1, 1)) / np.maximum(tot, 1); return (dn > 1) & (tot > 0) & (m - z * se > EPS)


def two(day, g, one):
    """D9 D10 -> mean of the trades in group one minus the mean of the others, its error from daily sums of both groups together, n of both"""
    a, b = one, ~one; na, nb = int(a.sum()), int(b.sum())
    if min(na, nb) < 2: return np.nan, np.nan, na, nb
    ma, mb = g[a].mean(), g[b].mean(); u, f = np.unique(day, return_inverse=True); s = np.bincount(f, np.where(a, (g - ma) / na, -(g - mb) / nb)); c = len(u); return ma - mb, float(np.sqrt((s * s).sum() * c / max(c - 1, 1))), na, nb


def over_news(t_in, t_out, news):
    """D10 -> does a release minute lie in [entry, planned exit]? both are known at the entry"""
    return np.searchsorted(news, t_out, "right") > np.searchsorted(news, t_in, "left")


def interest(reports, t, P, usable):
    """G5 · reports = [(minute of Tuesday 17:00 New York, minute of Friday 15:31, open interest)] in order; usable = the weeks row 308 keeps -> [(minute, sign of the move of gold from Tuesday to Tuesday)], only when open interest rose"""
    out = []
    for (a, _, x), (b, q, y), ok in zip(reports, reports[1:], usable[1:]):
        i, j = np.searchsorted(t, [a, b]) - 1
        if ok and y > x and i >= 0 and a - t[i] - 1 <= 5 and b - t[j] - 1 <= 5: s = int(np.sign(P[3, j] - P[3, i])); out += [(int(q), s)] * (s != 0)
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
