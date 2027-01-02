"""gold_cost.py <M1 folder> <features.npz> <out.json> | --selftest : cost and time held of a trade in gold of 2012-2020 for the cells of GA-2 that learn (C2 C3 C4 E1), measured before the freeze without a direction
Used only to choose the column of cost and of r beside 'not found' (ga2_plan.md, C4). It works out no profit and no side: for every minute of decision both sides are opened, each leaves at its stop or at the planned end, and only the average of the two is kept
cost = (half the cost of the entry bar + half the cost of the exit bar) / (volatility x sqrt(planned minutes)), as shares of the price, so in units of risk; the cost is that of Desk ($0.39 or more by the hour, wider when the spread of the minute is wider). r = minutes held / minutes planned"""
import json, os, sys, types
import numpy as np
import taught as T
import learn as L, market as K
from sig_bars import Cap
from trades import Desk
from worlds_c4 import HELD
from worlds_tick import COSTS, HOLDS
import signals as S
CELLS = {"C2": HOLDS["C3"], "C3": HOLDS["C3"], "C4": ("close",), "E1": HOLDS["E1"]}


def ends(D, i, j, d, side):
    """the bar where each trade leaves: its stop or the planned end"""
    return np.minimum(D.path.hit(i, j, D.P[0][i] * (1 - side * d), side), j)


def measure(D, cap, q, hold):
    """-> cost and r of every decision that can be traded, and its year"""
    q = np.asarray(q, np.int64); out = cap.next(q) if hold == "close" else q + hold; ok = cap.open(q) & (out <= cap.next(q)); q, out = q[ok], out[ok]; i, j, why = D.open(q, out); k = why == 0; i, j, q, out = i[k], j[k], q[k], out[k]; plan = out - q
    d = K.distance(D.v[i], plan); h = D.path.hf / D.P[0]; X = [ends(D, i, j, d, s) for s in (1, -1)]; cost = np.mean([h[i] + h[x] for x in X], 0) / (D.v[i] * np.sqrt(plan)); return cost, np.mean([np.minimum((D.t[x] - D.t[i]) / plan, 1) for x in X], 0), L.year(q - 1)


def column(cell, cost, r):
    """the column to read: smallest listed cost not below the measured, largest listed r not above it; None = cannot be ruled out"""
    c = [x for x in COSTS["E1" if cell == "E1" else "C3"] if x >= cost]; h = [x for x in HELD if x <= r]; return min(c) if c else None, max(h) if h else None


def table(D, cap, Q):
    out = {}
    for cell, holds in CELLS.items():
        for hold in holds:
            c, r, y = measure(D, cap, Q[cell], hold); by = {int(v): [int((y == v).sum()), round(float(c[y == v].mean()), 4), round(float(r[y == v].mean()), 3)] for v in np.unique(y)}; a, b = float(c.mean()), float(r.mean()); out[f"{cell} {hold}"] = dict(decisions=len(c), cost=a, r=b, column=column(cell, a, b), years=by)
            print(cell, hold, "decisions", len(c), f"cost {a:.4f} r {b:.3f} column", column(cell, a, b), "· by year: decisions, cost, r", by)
    return out


def minutes(t, P, D, cap, path):
    z = np.load(path); return dict(C2=S.waves(t, P)[0], C3=z["c3_q"], E1=z["e1_q"], C4=L.base54(types.SimpleNamespace(t=t, P=P, v=L.vol24(P), cap=cap))[0])


def main(m1, features, out):
    t, P, V, sp = K.load(m1); k = (t >= 15340 * 1440) & (t < 18628 * 1440); assert t[-1] < 18628 * 1440
    hours = np.array([float(r.split(",")[1]) for r in open(os.path.join(os.path.dirname(K.__file__), "..", "db1_cost.csv")).read().split()[1:]]); D = Desk(t, P, sp, hours); cap = Cap(t); Q = minutes(t[k], P[:, k], D, cap, features); print("PRICE", K.PRICE, "bars", int(k.sum())); json.dump(dict(price=K.PRICE, cells=table(D, cap, Q)), open(out, "w"), indent=1)


def selftest():
    from sig_bars import fake
    bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n), None if c else bad.append(n)); t, P, V, _ = fake(seed=61, first=15340, n=120); hours = np.linspace(.3, .9, 24); g = np.random.default_rng(6); k = ~np.isin(t // 20, g.choice(np.unique(t // 20), 400, replace=False)); t, P = t[k], P[:, k]; sp = .3 * (1 + (g.random(len(t)) < .05) * g.exponential(4, len(t))); D = Desk(t, P, sp, hours); cap = Cap(t); q = np.sort(g.choice(np.arange(t[3000] // 15 + 1, t[-1] // 15) * 15, 700, replace=False))      # any quarter of an hour, also when the market is shut or 20 minutes are missing
    for hold in (15, 60, "close"):
        c, r, y = measure(D, cap, q, hold); mine = []; n = 0
        for m in q.tolist():
            stop = int(cap.next(np.array([m]))[0]); end = stop if hold == "close" else m + hold; i = int(np.searchsorted(t, m)); j = int(np.searchsorted(t, end))
            if not cap.open(np.array([m]))[0] or end > stop or i >= len(t) or t[i] - m > 5 or j <= i or j >= len(t) or not D.v[i] > 0: continue
            plan = end - m; w = min(2 * D.v[i] * plan ** .5, 15 / K.PRICE); a = []; z = []
            for s in (1, -1):
                x = j
                for b in range(i, j):
                    if (P[2][b] - D.path.hf[b] <= P[0][i] * (1 - w)) if s == 1 else (P[1][b] + D.path.hf[b] >= P[0][i] * (1 + w)): x = b; break
                a.append(D.path.hf[i] / P[0][i] + D.path.hf[x] / P[0][x]); z.append(min((t[x] - t[i]) / plan, 1))
            mine.append((sum(a) / 2 / D.v[i] / plan ** .5, sum(z) / 2)); n += 1
        mine = np.array(mine); ok(f"{hold}: bar by bar, {n} decisions", n == len(c) > 300 and np.allclose(mine[:, 0], c, rtol=1e-9) and np.allclose(mine[:, 1], r)); ok(f"{hold}: some leave at the stop, some do not", .2 < r.mean() < .999)
    F = Desk(t, P, np.full(len(t), .3), np.full(24, .39)); ok("the cost of one trade of $0.39 at PRICE", abs((F.path.hf / P[0])[5000] * 2 * K.PRICE - .39) < 1e-9); M = P.copy(); M[[0, 1, 2, 3]] = 1500 ** 2 / P[[0, 2, 1, 3]]; a, b = (measure(Desk(t, p, np.full(len(t), .3), np.full(24, .39)), cap, q, 60) for p in (P, M)); ok("prices turned round give the same averages: no direction is in them", abs(a[0].mean() / b[0].mean() - 1) < .002 and abs(a[1].mean() - b[1].mean()) < .01)
    ok("columns by hand", [column("C2", .0401, .95), column("C2", .121, .39), column("E1", .121, 1.), column("E1", .2, .4), column("C2", 0., .6999)] == [(.05, .9), (None, None), (.16, 1.), (.20, .4), (0., .6)])
    print("GOLD COST", "PASS" if not bad else "FAIL " + str(bad)); return int(bool(bad))


if __name__ == "__main__": sys.exit(selftest() if sys.argv[1] == "--selftest" else main(*sys.argv[1:]))
