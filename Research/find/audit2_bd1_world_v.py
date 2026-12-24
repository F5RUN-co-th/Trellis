# does the simulated-world gate notice a look-ahead statistic? synthetic prices only
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, bd1_big_day as X
M = X.M; right = X.stats
def wrong(Q, vol, start):
    i = X.days(Q.shape[-1]); s0 = X.S.first(start); c = X.F.level(Q[..., 0, :]); o = []
    for j, H in X.CELL: y = (c[..., i + H] - c[..., i - 1]) / vol[i - X.T.V]; q = X.events(Q, j, s0[j]) * (y - y.mean(-1, keepdims=True)); o.append(q.sum(-1) / np.sqrt(X.var(q, H)))
    return np.stack(o, -1)
P = {"right": [], "wrong": []}; t = []
for w in range(int(sys.argv[2])):
    for n, f in (("right", right), ("wrong", wrong)):
        M.stats = f; g = np.random.default_rng([24122493, w]); R, s = M.fake(g, 9500, True); m = np.abs(M.observed(R, s)).max(); P[n].append(X.T.pval(M.null(R, s, g, 200), m))
        if n == "wrong": t.append(m)
for n, p in P.items(): p = np.array(p); print(f"{n}: worlds {len(p)} found {(p <= .05).mean():.3f} mean p {p.mean():.3f}")
print(f"look-ahead statistic, max|t| in worlds with nothing to predict: median {np.median(t):.1f}")
