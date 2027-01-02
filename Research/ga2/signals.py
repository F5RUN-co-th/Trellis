"""signals.py : signals and fills of the cells of GA-2 that need gold minute bars only (C1 C2 A1 A2 B1-B6 G2 G3 G4). The rules are in cells.py; nothing is decided here.
t = server minutes since 1970, a bar named t closes at t + 1 = the minute of decision · P = mid open high low close (4 x n) · only bars closed before the minute of decision are read"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [os.path.join(ROOT, "Research/need_accuracy/r29"), os.path.join(ROOT, "Scripts")]
from market import DAY, PRICE, distance, enter, vol
EPS, FULL = 1e-9, 300                                       # FULL: a trading day has more bars than this (sig_more.events)


def days(t): u, f = np.unique(t // DAY, return_index=True); return u, f, np.r_[f[1:], len(t)]


def box(t, P):
    """per server day with bars before and after 08:00 -> (first bar, first bar from 08:00, end, high, low of 00:00-08:00)"""
    for a, b in zip(*days(t)[1:]):
        n = a + int(np.searchsorted(t[a:b] % DAY, 480))
        if a < n < b: yield a, n, b, P[1, a:n].max(), P[2, a:n].min()


def breaks(t, P):
    """first close beyond the box, per side and day, from 08:00 -> [(bar, side, level, half of the box, first bar of the day, first bar from 08:00, end of the day)]"""
    out = []
    for a, n, b, hi, lo in box(t, P):
        for s, lv, z in ((1, hi, P[3, n:b] > hi), (-1, lo, P[3, n:b] < lo)):
            if z.any(): out.append((n + int(z.argmax()), s, lv, (hi - lo) / 2, a, n, b))
    return sorted(out)


class Wave:
    """waves of closes: turned down when close <= top - d, up when close >= bottom + d; no direction until the first move of d"""
    def __init__(self, d): self.d, self.mode, self.hi, self.lo, self.at, self.n, self.up, self.dn, self.since, self.turns = d - EPS, 0, -np.inf, np.inf, np.nan, 0, 0, 0, 0, []
    def add(self, c):
        self.hi, self.lo = max(self.hi, c), min(self.lo, c); new = 0
        if self.mode != 1 and c >= self.lo + self.d: new = 1
        elif self.mode != -1 and c <= self.hi - self.d: new = -1
        if new: self.turns.append((-new, self.lo if new > 0 else self.hi)); self.mode, self.at, self.since = new, c, self.n; self.hi = self.lo = c
        self.n += 1; self.up += self.mode > 0; self.dn += self.mode < 0


def run(closes, d):
    w = Wave(d)
    for c in closes: w.add(c)
    return w


def structure(t, P, hours=range(8, 22), back=DAY):
    """C1 -> [(minute, +1 both higher / -1 both lower)]"""
    out = []; C = P[3].tolist()
    for a, n, b, hi, lo in box(t, P):
        if hi <= lo: continue
        for h in hours:
            q = int(t[a] // DAY * DAY + h * 60); k = int(np.searchsorted(t, q))
            if k < back: continue
            z = run(C[k - back:k], (hi - lo) / 2).turns; top, low = [p for s, p in z if s > 0][-2:], [p for s, p in z if s < 0][-2:]
            if len(top) == len(low) == 2:
                s = (top[1] > top[0] and low[1] > low[0]) - (top[1] < top[0] and low[1] < low[0])
                if s: out.append((q, int(s)))
    return out


def shape(w, c, last):
    """direction, distance past the turn in units of d, bars of this wave / (all bars - 1)"""
    return (w.mode, (c - w.at) / (w.d + EPS), w.mode * (last - w.since) / max(w.n - 1, 1)) if w.mode else (0, 0., 0.)


def waves(t, P, hours=range(8, 22), scales=(.1, .25, .5)):
    """C2 -> minutes, eight values"""
    q, X = [], []
    for a, n, b, hi, lo in box(t, P):
        if hi <= lo: continue
        m0 = t[a] // DAY * DAY; a1 = a + int(np.searchsorted(t[a:b], m0 + 60)); W = [Wave(f * (hi - lo)) for f in scales]; k = a1
        for h in hours:
            e = a + int(np.searchsorted(t[a:b], m0 + h * 60))
            for c in P[3, k:e].tolist():
                for w in W: w.add(c)
            k = max(k, e)
            if not W[0].n: continue
            c = P[3, k - 1]; S = [shape(w, c, w.n - 1) for w in W]; q.append(int(m0 + h * 60)); X.append([s[0] for s in S] + [s[1] for s in S] + [(W[0].up - W[0].dn) / W[0].n, S[1][2]])
    return np.array(q, int), np.array(X, float).reshape(len(q), 8)


def before(x, n):
    """median of the n values before each one · nan until there are n"""
    out = np.full(len(x), np.nan)
    if len(x) > n: out[n:] = np.median(np.lib.stride_tricks.sliding_window_view(x, n)[:-1], 1)
    return out


def yesterday(t, P):
    """of every trading day: day, root of the sum of squared minute returns inside the day, high - low"""
    u, f, e = days(t); k = e - f > FULL; u, f, e = u[k], f[k], e[k]; p = np.log(P[3]); return u, np.array([np.sqrt(np.sum(np.diff(p[a:b]) ** 2)) for a, b in zip(f, e)]), np.array([P[1, a:b].max() - P[2, a:b].min() for a, b in zip(f, e)])


def gaps(t, P):
    """B3: of every server day, the longest pause between two bars inside 22:00-02:00 -> {day: |open after / close before - 1| / (volatility per minute before x root 60)}"""
    v = vol(P); out = {}
    for d in np.unique(t // DAY).tolist():
        i, j = np.searchsorted(t, (d * DAY - 120, d * DAY + 120)); z = np.diff(t[i:j]) - 1
        if len(z) and z.max() >= 30 and t[i] < d * DAY:                                 # no bar the evening before = after a weekend or a holiday
            k = i + int(z.argmax()) + 1
            if v[k] > 0: out[d] = abs(P[0, k] / P[3, k - 1] - 1) / (v[k] * 60 ** .5)
    return out


def split(t, P, B=None):
    """B1-B5 -> {cell: [(minute, side of the break, in the first group?)]}; a break without the value is left out"""
    B = breaks(t, P) if B is None else B; u, rv, rg = yesterday(t, P); m1, m2 = before(rv, 250), before(rg, 20); g = gaps(t, P); gd = np.array(sorted(g), int); gv = np.array([g[d] for d in gd.tolist()]); m3 = dict(zip(gd.tolist(), before(gv, 60).tolist())); out = {f"B{k}": [] for k in range(1, 6)}
    for i, s, lv, half, a, n, b in B:
        q, d = int(t[i]) + 1, int(t[i] // DAY); add = lambda c, x: out[c].append((q, s, bool(x))); k = int(np.searchsorted(u, d)) - 1
        if k >= 0 and m1[k] == m1[k]: add("B1", rv[k] > m1[k])
        if k >= 0 and m2[k] == m2[k]: add("B2", rg[k] < m2[k])
        if m3.get(d, np.nan) == m3.get(d, np.nan): add("B3", g[d] > m3[d])
        if t[i] % DAY >= 540: x = slice(int(np.searchsorted(t, t[i] - 60)), i); add("B4", (s * ((P[1] if s > 0 else P[2])[x] - lv) > 0).any())
        if half > 0: w = run(P[3, a + int(np.searchsorted(t[a:b] % DAY, 60)):i + 1].tolist(), half); add("B5", w.mode == s and s * (P[3, i] - w.at) >= half - EPS)
    return out


def back(t, P, B=None):
    """B6 -> [(minute, side against the break)]"""
    out = []
    for i, s, lv, half, a, n, b in breaks(t, P) if B is None else B:
        if half <= 0: continue
        far = np.maximum.accumulate(s * (P[1] if s > 0 else P[2])[i:b]); k = i + 1 + np.flatnonzero((far[:-1] >= s * lv + half - EPS) & (s * P[3, i + 1:b] <= far[:-1] - half + EPS))
        if len(k) and t[k[0]] % DAY + 1 < 1380: out.append((int(t[k[0]]) + 1, -s))
    return sorted(out)


# ---- fills · desk = trades.Desk · half cost in price units = desk.path.hf
def held(desk, at, px, j, stop, slip, side):
    """a trade that got mid price px inside or at the open of bar `at`, out at the open of bar j or at the stop price · slip in price units -> before cost, at $0.39, at $0.28, bar out, stopped"""
    O, hf = desk.P[0], desk.path.hf; k = desk.path.hit(at, j, stop, side); st = k < j; x = np.where(st, k, j); gap = st & (k > at) & (side * (O[x] - stop) <= hf[x]); d = side * (px - stop)
    g = np.where(st & ~gap, -np.maximum(d - hf[x], 0) - slip, side * (O[x] - px)) / px * PRICE; return g, g - (hf[at] / O[at] + hf[x] / O[x]) * PRICE, g - desk.low[at] - desk.low[x], x, st


def retest(desk, dec, side, level, end, life=60, delay=0):
    """A1, all breaks of one side: entry at once against a limit at the level with the same stop price. Entered late: the level, the end of the order and the planned exit do not move
    -> kept, at once (3 results), limit (3, zero without a fill), bar of the fill or -1, stop distance of both in the price of that year (x PRICE / price for dollars), bar out and stopped of the limit"""
    i, j, why = desk.open(dec, end, delay); ok = why == 0; i, j, dec, level, end = i[ok], j[ok], dec[ok], level[ok], end[ok]; O = desk.P[0]; H = end - desk.t[i]; d = distance(desk.v[i], H) * O[i]; stop = O[i] - side * d; now = np.array(desk.both(i, j, plan=H)[side][:3])
    at, px, _, _ = desk.limit(dec + delay, level, 10 ** 7, dec + life - 1, end, side); at = np.where((side * (level - stop) > 0) & (at < j), at, -1); k = np.flatnonzero(at >= 0); late = np.zeros_like(now); x, st = np.full(len(i), -1), np.zeros(len(i), bool)
    if len(k): *z, x[k], st[k] = held(desk, at[k], px[k], j[k], stop[k], desk.slide(i[k], H[k]) * O[i[k]], side); late[:, k] = z
    return ok, now, late, at, d, np.where(at >= 0, side * (px - stop), np.nan), x, st


def target(desk, dec, side, end, ratio=1.5, delay=0):
    """A2: out at 1.5 x the stop distance against out at the end -> kept, to the end (3 results), target (3), bar in, bar out and stopped or reached of the target"""
    i, j, why = desk.open(dec, end, delay); ok = why == 0; i, j = i[ok], j[ok]; H = end[ok] - desk.t[i]; R = desk.both(i, j, target=ratio * distance(desk.v[i], H), plan=H)[side]; return ok, np.array(desk.both(i, j, plan=H)[side][:3]), np.array(R[:3]), i, R[3], R[4] > 0


def opens(t):
    """G2 -> minutes of 09:00 Tokyo, 08:00 London, 08:20 New York of every weekday"""
    import datetime as D, clock as C
    return np.array(sorted(C.server(z, d, h) for k in range(int(t[0] // DAY), int(t[-1] // DAY) + 1) for d in [C.E0 + D.timedelta(k)] if d.weekday() < 5 for z, h in (("Asia/Tokyo", "09:00"), ("Europe/London", "08:00"), ("America/New_York", "08:20"))))


def levels(t, P, dec, width=.5): i, ok = enter(t, dec); x = width * vol(P)[i] * 60 ** .5; return i, ok & (x > 0), P[0, i] * (1 + x), P[0, i] * (1 - x)


def touch(desk, i, ok, dec, up, lo, life=60, delay=0):
    """two stop orders, one cancels the other; sent late they keep their levels and their end -> first bar that touches (or -1), mid price of the buy and of the sell before slip (nan = not touched)"""
    O, hf = desk.P[0], desk.path.hf; n = len(i); at, buy, sell = np.full(n, -1), np.full(n, np.nan), np.full(n, np.nan)
    for w in range(life):
        k = np.minimum(i + w, len(desk.t) - 1); q = ok & (at < 0) & (i + w < len(desk.t)) & (desk.t[k] < dec + life) & (desk.t[k] >= dec + delay)
        for s, lv, px in ((1, up, buy), (-1, lo, sell)):
            far = (desk.P[1] if s > 0 else desk.P[2])[k]; o = s * (O[k] - lv) + hf[k] >= -EPS; m = s * (far - lv) + hf[k] >= -EPS; z = q & (o | m); px[z] = np.where(o, O[k], lv - s * hf[k])[z]
        at = np.where(q & (np.isfinite(buy) | np.isfinite(sell)), k, at)
    return at, buy, sell


def straddle(desk, dec, hold=60, delay=0):
    """G2 results: with the side touched first (the worse one when one bar touches both), and against it from the next bar. Late: the orders are sent late; against it, the touch is found as if nothing were late and only the entry waits -> (event, 3 results, bar in, bar out, stopped) twice"""
    i, go, up, lo = levels(desk.t, desk.P, dec); at, buy, sell = touch(desk, i, go, dec, up, lo, delay=delay); e = np.flatnonzero(at >= 0); a = at[e]; j = np.searchsorted(desk.t, desk.t[a] + hold); ok = (j < len(desk.t)) & (desk.v[a] > 0); e, a, j = e[ok], a[ok], j[ok]; best = None
    for s, px in ((1, buy[e]), (-1, sell[e])):
        slip = desk.slide(a, np.full(len(a), 3)) * desk.P[0][a]; p = np.where(np.isfinite(px), px + s * slip, desk.P[0][a]); d = distance(desk.v[a], hold) * p; r = [np.where(np.isfinite(px), x, np.inf if k < 3 else 0) for k, x in enumerate(held(desk, a, p, j, p - s * d, desk.slide(a, np.full(len(a), hold)) * p, s))]
        best = r if best is None else [np.where(r[1] < best[1], y, x) for x, y in zip(best, r)]
    at, buy, sell = touch(desk, i, go, dec, up, lo) if delay else (at, buy, sell); f = np.flatnonzero((at >= 0) & (np.isfinite(buy) != np.isfinite(sell))); way = np.where(np.isfinite(buy[f]), -1, 1); q = desk.t[at[f]] + 1; i2, j2, why = desk.open(q, q + hold, delay); k = why == 0; R = desk.both(i2[k], j2[k], plan=(q + hold - desk.t[i2])[k]); w = way[k]; fade = [np.where(w > 0, R[1][m], R[-1][m]) for m in range(5)]
    return (e, np.array(best[:3]), a, best[3].astype(int), best[4].astype(bool)), (f[k], np.array(fade[:3]), i2[k], fade[3].astype(int), fade[4].astype(bool))


def waiting(desk, dec, side, life=14):
    """G4: price paid by a limit at the near side, at the market once it has run out, minus the price paid at the market at once, dollars per 0.01 lot at PRICE -> kept, difference, filled?"""
    O, hf = desk.P[0], desk.path.hf; i, ok = enter(desk.t, dec); k, ok2 = enter(desk.t, dec + life); ok &= ok2; i, k, q = i[ok], k[ok], dec[ok]; at, px, _, _ = desk.limit(q, O[i] - side * hf[i], 0, q + life - 1, q + 10 ** 7, side); got = at >= 0; a = np.maximum(at, 0)
    paid = np.where(got, px + side * hf[a], O[k] + side * hf[k]); return ok, side * (paid - O[i] - side * hf[i]) / O[i] * PRICE, got


# ---- G3
def votes(t, P, spans=(20, 60, 250)):
    """18:05 New York of every day -> [(minute, sign of the majority)], from the closes at 17:00 of the trading days that are over"""
    import datetime as D, clock as C
    NY = "America/New_York"; c, dec = [], []; out = []
    for k in range(int(t[0] // DAY) - 1, int(t[-1] // DAY) + 2):
        d = C.E0 + D.timedelta(k); a, b, q = C.server(NY, d - D.timedelta(1), "18:00"), C.server(NY, d, "17:00"), C.server(NY, d, "18:05"); i, j = np.searchsorted(t, (a, b))
        if j - i > FULL: c.append(P[3, j - 1])
        if len(c) > max(spans):
            s = int(np.sign(sum(np.sign(c[-1] - c[-1 - n]) for n in spans)))
            if s and enter(t, np.array([q]))[1][0]: out.append((q, s))
    return out


def follow(desk, V, cap, delay=0):
    """one position: with the majority until it turns; stopped = wait for the turn; the last one is closed at the last bar -> [(bar in, bar out, side, 3 results, stopped)] · cap(minutes) = next 16:50 New York, used for the stop distance only · late: in later, out at the same turn · against the majority = V with the signs turned"""
    out = []; turn = [k for k in range(len(V)) if not k or V[k][1] != V[k - 1][1]]; O = desk.P[0]; n = len(desk.t)
    for k, z in zip(turn, turn[1:] + [None]):
        q, s = V[k]; i, e = (int(x[0]) for x in enter(desk.t, np.array([q + delay]))); j = n - 1 if z is None else int(enter(desk.t, np.array([V[z][0]]))[0][0])
        if not e or j <= i or not desk.v[i] > 0: continue
        plan = np.array([cap(np.array([q]))[0] - desk.t[i]]); r = desk.both(np.array([i]), np.array([j]), plan=plan)[s]; out.append((i, int(r[3][0]), s, (float(r[0][0]), float(r[1][0]), float(r[2][0])), bool(r[4][0])))
    return out
