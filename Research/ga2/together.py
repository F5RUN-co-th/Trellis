"""together.py --selftest : D8 (row 257). How many equally strong signals have to be in one trade to reach the line, with the correlation really measured
n signals of strength g (mean / spread) and mean correlation c together have g * sqrt(n / (1 + (n - 1) c)). At c = 0 this is the formula of r15_paths.py: n = (line / g)^2; at c >= (g / line)^2 no number is enough"""
import math, sys
import numpy as np


def side(a, b):
    """of the two sides of one row (results before costs) the one with the higher mean. Chosen on the same data: for measuring likeness only, never as proof of a profit"""
    m = [np.nanmean(x) if np.isfinite(x).any() else -np.inf for x in (a, b)]; return a if m[0] >= m[1] else b


def matrix(Z, on, w):
    """correlation of every pair over the decisions where both trade, weighted by w; nan = a side never moves"""
    O = on.astype(float); W = w[:, None] * O; n = O.T @ W; a = Z.T @ W; q = (Z * Z).T @ W
    with np.errstate(all="ignore"): m = a / n; v = q / n - m * m; c = ((w[:, None] * Z).T @ Z / n - m * m.T) / np.sqrt(v * v.T); return np.where((v > 1e-12) & (v.T > 1e-12), c, np.nan)


def alike(D, day, block, least=30, draws=200, seed=1):
    """D = decisions x rows, results before costs of trades of ONE holding time, nan = no trade; day = day of every decision, block = its half-year (signals keep their side for days or weeks: with single days the limits held the truth in 25-90% of random worlds, with months 59-94%, with half-years 86-92%). A pair counts by the decisions at which both trade, on at least `least` days
    -> mean correlation, 2.5% and 97.5% of it when the half-years are drawn again, pairs used, pairs left out"""
    on = np.isfinite(D); Z = np.where(on, D, 0.); u, f = np.unique(day, return_inverse=True); days = np.zeros((D.shape[1],) * 2, int)
    for k in range(len(u)): x = on[f == k].astype(float); days += (x.T @ x > 0)
    low = np.tril(np.ones_like(days, bool), -1); use = low & (days >= least); c = matrix(Z, on, np.ones(len(D))); use &= np.isfinite(c)
    if not use.any(): return np.nan, np.nan, np.nan, 0, int(low.sum())
    v, f = np.unique(block, return_inverse=True); g = np.random.default_rng(seed); b = [np.nanmean(matrix(Z, on, np.bincount(g.integers(0, len(v), len(v)), minlength=len(v))[f].astype(float))[use]) for _ in range(draws)]; return float(c[use].mean()), *(float(x) for x in np.quantile(b, [.025, .975])), int(use.sum()), int(low.sum() - use.sum())


def needed(g, line, c):
    """signals needed, math.inf = never, nan = unknown. A mean below zero is used as zero: n signals cannot all be opposed"""
    if not (g > 0 and line > 0 and np.isfinite(c)): return math.nan
    c = max(c, 0.); q = (g / line) ** 2
    if q >= 1: return 1
    return math.inf if c >= q else math.ceil((1 - c) / (q - c) - 1e-9)


def selftest():
    ok = []; add = lambda n, v: (ok.append(bool(v)), None if v else print("  FAIL", n)); g = np.random.default_rng(1)
    old = [(.031, .180, 34), (.028, .175, 40), (.027, .193, 52), (.025, .177, 51), (.038, .179, 23), (.024, .183, 59), (.044, .246, 32)]; add("no correlation: the numbers of r15_paths.out", [needed(a, b, 0.) for a, b, _ in old] == [n for *_, n in old])
    for a, b, c in ((.1, .18, .1), (.1, .18, .25), (.05, .1, .2), (.15, .2, .5)):
        n = needed(a, b, c); s = lambda n: a * (n / (1 + (n - 1) * c)) ** .5; add(f"smallest number {a} {b} {c}", s(n) >= b - 1e-12 and s(n - 1) < b)
        x = math.sqrt(c) * g.normal(size=(400000, 1)) + math.sqrt(1 - c) * g.normal(size=(400000, n)) + a; y = x.mean(1); add(f"drawn trades {a} {b} {c}", abs(y.mean() / y.std() - s(n)) < .006)
    add("limits", needed(.1, .2, .25) == math.inf and needed(.1, .2, .2499) > 1000 and needed(.2, .2, .9) == 1 and math.isnan(needed(-.1, .2, .1)) and math.isnan(needed(.1, .2, math.nan)) and needed(.1, .2, -.3) == 4)
    day = np.repeat(np.arange(100), 6); D = g.normal(size=(600, 4)); D[:, 1] += D[:, 0]; D[:, 2] -= .5 * D[:, 0]; D[g.random(D.shape) < .3] = np.nan; D[day >= 29, 3] = np.nan; D[:6] = np.nan; D[6:12] = 1.; r = []
    for i in range(3):
        for j in range(i): p = [(u, v) for u, v in zip(D[:, i].tolist(), D[:, j].tolist()) if u == u and v == v]; n = len(p); a, b = sum(u for u, _ in p) / n, sum(v for _, v in p) / n; r.append(sum((u - a) * (v - b) for u, v in p) / math.sqrt(sum((u - a) ** 2 for u, _ in p) * sum((v - b) ** 2 for _, v in p)))
    m = alike(D, day, day); add("mean of the pairs, a row with 28 days left out", abs(m[0] - sum(r) / 3) < 1e-12 and m[3:] == (3, 3) and m[1] < m[0] < m[2]); E = np.c_[D[:, :3], np.full(600, np.nan), np.full(600, 0.1)]; e = alike(E, day, day); add("rows without trades or without any move are left out and counted", abs(e[0] - m[0]) < 1e-12 and e[3:] == (3, 7)); add("nothing to measure", math.isnan(alike(np.full((5, 2), np.nan), np.arange(5), np.arange(5))[0]) and alike(np.full((5, 2), np.nan), np.arange(5), np.arange(5))[3:] == (0, 1))
    z = g.normal(size=(40000, 1)) * .3 ** .5 + g.normal(size=(40000, 2)) * .7 ** .5; z[g.random(z.shape) > .2] = np.nan; x = alike(z, np.arange(40000) // 10, np.arange(40000) // 210); add("signals that seldom trade are as alike as they are", abs(x[0] - .3) < .07 and x[1] < .3 < x[2])
    means = [alike(np.random.default_rng(s).normal(size=(3000, 2)), np.arange(3000) // 10, np.arange(3000) // 50, draws=100)[:3] for s in range(60)]; add("the limits hold zero in about 95% of the worlds", 52 <= sum(a < 0 < b for _, a, b in means) <= 60)
    blk = [alike(np.repeat(np.random.default_rng(s).normal(size=(200, 2)), 10, 0), np.arange(2000) // 10, np.arange(2000) // 50, draws=100)[:3] for s in range(60)]; add("days are drawn whole", 50 <= sum(a < 0 < b for _, a, b in blk) <= 60)
    def slow(s, by, n=2100, k=4):
        g = np.random.default_rng(s); w = [np.sign(np.cumprod(np.where(g.random(n) < 1 / 80, -1, 1))) for _ in "ab"]; x = np.repeat(g.normal(size=n), k) + .3 * g.normal(size=n * k); return alike(np.stack([np.repeat(v, k) * x for v in w], 1), np.arange(n * k) // k, np.arange(n * k) // k // by, draws=100)[:3]
    hit = {by: sum(a < 0 < b for _, a, b in (slow(s, by) for s in range(60))) for by in (1, 126)}; print("   signals whose agreement fades over about 20 days: limits hold zero, days drawn", hit[1], "half-years drawn", hit[126], "of 60"); add("half-years hold zero where days do not", hit[126] >= 48 and hit[1] <= 40)
    a = np.array([1., np.nan, 2.]); b = np.array([-1., 5., np.nan]); add("side", side(a, b) is b and side(b, a) is b and side(a, np.full(3, np.nan)) is a)
    print("TOGETHER", "PASS" if all(ok) else "FAIL", sum(ok), "of", len(ok)); return int(not all(ok))


if __name__ == "__main__": sys.exit(selftest())
