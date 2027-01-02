"""gold_cost.py <M1 folder> <features.npz> <out.json> | --selftest : cost and time held of a trade in gold of 2012-2020 for the cells of GA-2 that learn (C2 C3 C4 E1), measured before the freeze without a direction
Used only to choose the column of cost and of r beside 'not found' (ga2_plan.md, C4). It works out no profit and no side: for every minute of decision both sides are opened, each leaves at its stop or at the planned end, and only the average of the two is kept
cost = (half the cost of the entry bar + half the cost of the exit bar + what is lost past the stop when it is hit, as market.Paths.result takes it off the profit) / (volatility x sqrt(planned minutes)), as shares of the price, so in units of risk; the cost is that of Desk ($0.39 or more by the hour, wider when the spread of the minute is wider). r = minutes held / minutes planned
Read from 2013 on, the years that have trades; 2012 is only taught and stands apart. Held to the close gold takes the first trade of the day, so the first decision of every day and every hour are printed too: the averages are of all decisions, not of those a model takes. On the day gold is opened the runner measures both numbers on the trades it took, and the higher cost and the lower r of the two are read: the words can only get weaker (P-03). A low r means stops are hit early, it tells no side and no profit. Not to be used to choose a cell, an hour, a year or a holding time"""
import json, os, sys, tempfile
import numpy as np
import taught as T
import learn as L, market as K
from sig_bars import Cap
from trades import Desk
from worlds_c4 import HELD
from worlds_tick import COSTS, HOLDS
import signals as S
CELLS = {"C2": HOLDS["C3"], "C3": HOLDS["C3"], "C4": ("close",), "E1": HOLDS["E1"]}


def leave(D, i, j, d, side):
    """-> the bar where each trade leaves (its stop or the planned end), and whether what lies past the stop is paid: hit, and not opened past it, as in market.Paths.result"""
    O, hf = D.P[0], D.path.hf; lv = O[i] * (1 - side * d); x = np.minimum(D.path.hit(i, j, lv, side), j); hit = x < j; return x, hit & ~((x > i) & (side * (O[x] - lv) <= hf[x]))


def measure(D, cap, q, hold):
    """-> for every decision that can be traded: the minute, half costs, loss past the stop, r"""
    q = np.asarray(q, np.int64); out = cap.next(q) if hold == "close" else q + hold; ok = cap.open(q) & (out <= cap.next(q)); q, out = q[ok], out[ok]; i, j, why = D.open(q, out); k = why == 0; i, j, q, out = i[k], j[k], q[k], out[k]
    stay = out - D.t[i]; d = K.distance(D.v[i], stay); slip = D.slide(i, stay); h = D.path.hf / D.P[0]; X = [leave(D, i, j, d, s) for s in (1, -1)]; unit = D.v[i] * np.sqrt(out - q)
    return q, np.mean([h[i] + h[x] for x, _ in X], 0) / unit, np.mean([slip * p for _, p in X], 0) / unit, np.mean([np.minimum((D.t[x] - D.t[i]) / (out - q), 1) for x, _ in X], 0)


def column(cell, cost, r):
    """the column to read: smallest listed cost not below the measured, largest listed r not above it; None = cannot be ruled out"""
    c = [x for x in COSTS["E1" if cell == "E1" else "C3"] if x >= cost]; h = [x for x in HELD if x <= r]; return min(c) if c else None, max(h) if h else None


def table(D, cap, Q):
    out = {}
    for cell, holds in CELLS.items():
        for hold in holds:
            q, half, past, r = measure(D, cap, Q[cell], hold); y = L.year(q - 1); f = lambda k: [int(k.sum()), *(round(float(x[k].mean()), 4) for x in (half, past, r))]; use = y >= 2013; a, b = float((half + past)[use].mean()), float(r[use].mean())
            o = out[f"{cell} {hold}"] = dict(decisions=int(use.sum()), half=float(half[use].mean()), past=float(past[use].mean()), cost=a, r=b, column=column(cell, a, b), years={int(v): f(y == v) for v in np.unique(y)})
            if hold == "close": first = np.r_[True, np.diff((q - 1) // 1440) > 0] & use; o.update(first=f(first), first_column=column(cell, sum(f(first)[1:3]), f(first)[3]), hours={int(h): f(use & (q % 1440 // 60 == h)) for h in np.unique(q % 1440 // 60)})
            print(cell, hold, json.dumps(o))
    return out


class Bars:
    """what learn.base54 asks of the bars"""
    def __init__(self, t, P, cap): self.t, self.P, self.cap, self.v = t, P, cap, L.vol24(P)
    vol = L.Data.vol


def minutes(t, P, cap, path):
    z = np.load(path)
    if not np.array_equal(z["t"], t): raise SystemExit("the features were made on other bars")
    return dict(C2=S.waves(t, P)[0], C3=z["c3_q"], E1=z["e1_q"], C4=L.base54(Bars(t, P, cap))[0])


def main(m1, features, out):
    t, P, V, sp = K.load(m1); k = (t >= 15340 * 1440) & (t < 18628 * 1440); assert t[-1] < 18628 * 1440
    hours = np.array([float(r.split(",")[1]) for r in open(os.path.join(os.path.dirname(K.__file__), "..", "db1_cost.csv")).read().split()[1:]]); D = Desk(t, P, sp, hours); cap = Cap(t); Q = minutes(t[k], P[:, k], cap, features); print("PRICE", K.PRICE, "bars", int(k.sum())); json.dump(dict(price=K.PRICE, cells=table(D, cap, Q)), open(out, "w"), indent=1)


def selftest():
    from sig_bars import fake
    bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n), None if c else bad.append(n)); t, P, V, _ = fake(seed=61, first=15340, n=120); hours = np.linspace(.3, .9, 24); g = np.random.default_rng(6); k = ~np.isin(t // 20, g.choice(np.unique(t // 20), 400, replace=False)); t, P = t[k], P[:, k]; sp = .3 * (1 + (g.random(len(t)) < .05) * g.exponential(4, len(t))); D = Desk(t, P, sp, hours); cap = Cap(t); q = np.sort(g.choice(np.arange(t[3000] // 15 + 1, t[-1] // 15) * 15, 700, replace=False))      # any quarter of an hour, also when the market is shut or 20 minutes are missing
    for hold in (15, 60, "close"):
        m_, c, l, r = measure(D, cap, q, hold); mine = []
        for m in q.tolist():
            stop = int(cap.next(np.array([m]))[0]); end = stop if hold == "close" else m + hold; i = int(np.searchsorted(t, m)); j = int(np.searchsorted(t, end))
            if not cap.open(np.array([m]))[0] or end > stop or i >= len(t) or t[i] - m > 5 or j <= i or j >= len(t) or not D.v[i] > 0: continue
            stay = int(end - t[i]); w = min(2 * D.v[i] * stay ** .5, 15 / K.PRICE); hf = D.path.hf; slip = float(D.slide(np.array([i]), np.array([stay]))[0]); a, e, z = [], [], []
            for s in (1, -1):
                x, lost, lv = j, 0., P[0][i] * (1 - s * w)
                for b in range(i, j):
                    if b > i and (P[0][b] - hf[b] <= lv if s == 1 else P[0][b] + hf[b] >= lv): x = b; break
                    if P[2][b] - hf[b] <= lv if s == 1 else P[1][b] + hf[b] >= lv: x, lost = b, slip; break
                a.append(hf[i] / P[0][i] + hf[x] / P[0][x]); e.append(lost); z.append(min((t[x] - t[i]) / (end - m), 1))
            unit = D.v[i] * (end - m) ** .5; mine.append((m, sum(a) / 2 / unit, sum(e) / 2 / unit, sum(z) / 2))
        mine = np.array(mine); ok(f"{hold}: bar by bar, {len(mine)} decisions", len(mine) == len(c) > 300 and np.allclose(mine, np.c_[m_, c, l, r], rtol=1e-9)); ok(f"{hold}: some leave at the stop, some do not", .2 < r.mean() < .999 and l.max() > 0 and l.min() == 0)
        i, j, why = D.open(q, cap.next(q) if hold == "close" else q + hold); k = (why == 0) & cap.open(q) & ((cap.next(q) if hold == "close" else q + hold) <= cap.next(q)); i, j = i[k], j[k]; stay = (cap.next(q) if hold == "close" else q + hold)[k] - t[i]; B = D.both(i, j, plan=stay); d = K.distance(D.v[i], stay)
        ok(f"{hold}: leaves with the desk", all(np.array_equal(B[s][3], leave(D, i, j, d, s)[0]) for s in (1, -1)))
    F = Desk(t, P, np.full(len(t), .3), np.full(24, .39)); ok("the cost of one trade of $0.39 at PRICE", abs((F.path.hf / P[0])[5000] * 2 * K.PRICE - .39) < 1e-9); M = P.copy(); M[[0, 1, 2, 3]] = 1500 ** 2 / P[[0, 2, 1, 3]]; a, b = (measure(Desk(t, p, np.full(len(t), .3), np.full(24, .39)), cap, q, 60) for p in (P, M)); ok("prices turned round give the same averages: no direction is in them", abs(a[1].mean() / b[1].mean() - 1) < .002 and abs(a[2].mean() - b[2].mean()) < .001 and abs(a[3].mean() - b[3].mean()) < .01)
    ok("columns by hand", [column("C2", .0401, .95), column("C2", .121, .39), column("E1", .121, 1.), column("E1", .2, .4), column("C2", 0., .6999)] == [(.05, .9), (None, None), (.16, 1.), (.20, .4), (0., .6)])
    t, P, V, _ = fake(seed=62, first=15640, n=90); cap = Cap(t); D = Desk(t, P, np.full(len(t), .3), hours); path = os.path.join(tempfile.mkdtemp(), "f.npz"); w = np.unique(t // 60 * 60 + 60)[200:]; np.savez(path, t=t, c3_q=w, e1_q=w); Q = minutes(t, P, cap, path); o = table(D, cap, Q); json.dumps(o)      # the way used on gold, over the end of 2012
    ok("every cell and holding time, from the minutes to the file", list(o) == ["C2 60", "C2 close", "C3 60", "C3 close", "C4 close", "E1 15", "E1 60"] and all(x["decisions"] > 200 and 0 < x["r"] <= 1 for x in o.values())); ok("the minutes of C4 are those of its model", np.array_equal(Q["C4"], L.base54(L.Data(t, P, V))[0]))
    q_, h_, l_, r_ = measure(D, cap, Q["C4"], "close"); y = L.year(q_ - 1); day = {}
    for n, x in enumerate(q_.tolist()): day.setdefault((x - 1) // 1440, n)
    f = [n for n in day.values() if y[n] >= 2013]; x = o["C4 close"]; ok("2012 stands apart, first of the day, hours", x["decisions"] == (y > 2012).sum() and abs(x["cost"] - (h_ + l_)[y > 2012].mean()) < 1e-12 and x["first"][0] == len(f) and abs(x["first"][3] - r_[f].mean()) < 1e-4 and sum(v[0] for v in x["hours"].values()) == x["decisions"] and x["years"][2012][0] > 0)
    try: np.savez(path, t=t[1:], c3_q=w, e1_q=w); minutes(t, P, cap, path); ok("features of other bars stop the program", False)
    except SystemExit: ok("features of other bars stop the program", True)
    print("GOLD COST", "PASS" if not bad else "FAIL " + str(bad)); return int(bool(bad))


if __name__ == "__main__": sys.exit(selftest() if sys.argv[1] == "--selftest" else main(*sys.argv[1:]))
