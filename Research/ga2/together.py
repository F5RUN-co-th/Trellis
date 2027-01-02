"""together.py --selftest : D8 (row 257). How many equally strong signals have to be in one trade to reach the line, with the correlation really measured
n signals of strength g (mean / spread) and mean correlation c together have g * sqrt(n / (1 + (n - 1) c)). At c = 0 this is the formula of r15_paths.py: n = (line / g)^2; at c >= (g / line)^2 no number is enough"""
import math, sys
import numpy as np


def alike(D):
    """D = days x rows, daily results, nan = no trade. Every pair: days on which neither traded are left out, one without a trade = 0 -> mean correlation, pairs used, pairs without one (a side never moves)"""
    Z = np.nan_to_num(D); on = np.isfinite(D); c, lost = [], 0
    for i in range(D.shape[1]):
        for j in range(i):
            k = on[:, i] | on[:, j]; a, b = Z[k, i], Z[k, j]
            if k.sum() < 3 or a.std() < 1e-12 or b.std() < 1e-12: lost += 1
            else: c.append(float(np.corrcoef(a, b)[0, 1]))
    return (float(np.mean(c)) if c else np.nan), len(c), lost


def needed(g, line, c):
    """signals needed, math.inf = never, nan = unknown. A mean below zero is used as zero: n signals cannot all be opposed"""
    if not (g > 0 and line > 0 and np.isfinite(c)): return math.nan
    c = max(c, 0.); q = (g / line) ** 2
    if q >= 1: return 1
    return math.inf if c >= q else math.ceil((1 - c) / (q - c) - 1e-9)


def selftest():
    ok = []; add = lambda n, v: (ok.append(bool(v)), None if v else print("  FAIL", n)); g = np.random.default_rng(1)
    old = [(.031, .180, 34), (.028, .175, 40), (.027, .193, 52), (.025, .177, 51), (.038, .179, 23), (.024, .183, 59)]; add("no correlation: the numbers of r15_paths.out", [needed(a, b, 0.) for a, b, _ in old] == [n for *_, n in old])
    for a, b, c in ((.1, .18, .1), (.1, .18, .25), (.05, .1, .2), (.15, .2, .5)):
        n = needed(a, b, c); s = lambda n: a * (n / (1 + (n - 1) * c)) ** .5; add(f"smallest number {a} {b} {c}", s(n) >= b - 1e-12 and s(n - 1) < b)
        x = math.sqrt(c) * g.normal(size=(400000, 1)) + math.sqrt(1 - c) * g.normal(size=(400000, n)) + a; y = x.mean(1); add(f"drawn trades {a} {b} {c}", abs(y.mean() / y.std() - s(n)) < .006)
    add("limits", needed(.1, .2, .25) == math.inf and needed(.1, .2, .2499) > 1000 and needed(.2, .2, .9) == 1 and math.isnan(needed(-.1, .2, .1)) and math.isnan(needed(.1, .2, math.nan)) and needed(.1, .2, -.3) == 4)
    D = g.normal(size=(300, 4)); D[:, 1] += D[:, 0]; D[g.random(D.shape) < .3] = np.nan; D[:40] = np.nan; r = []
    for i in range(4):
        for j in range(i):
            p = [(0. if u != u else u, 0. if v != v else v) for u, v in zip(D[:, i].tolist(), D[:, j].tolist()) if u == u or v == v]; n = len(p); a, b = sum(u for u, _ in p) / n, sum(v for _, v in p) / n; r.append(sum((u - a) * (v - b) for u, v in p) / math.sqrt(sum((u - a) ** 2 for u, _ in p) * sum((v - b) ** 2 for _, v in p)))
    m = alike(D); add("mean of the pairs", abs(m[0] - sum(r) / 6) < 1e-12 and m[1:] == (6, 0)); E = np.c_[D, np.full(300, np.nan)]; add("a row without trades is left out and counted", alike(E) == (m[0], 6, 4)); add("nothing to measure", math.isnan(alike(np.full((5, 2), np.nan))[0]))
    print("TOGETHER", "PASS" if all(ok) else "FAIL", sum(ok), "of", len(ok)); return int(not all(ok))


if __name__ == "__main__": sys.exit(selftest())
