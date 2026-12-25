import sys, numpy as np
sys.path.insert(0, "Scripts"); sys.stdout.reconfigure(encoding="utf-8"); import td1_daily_trend as A
yr, lp = A.load("../fix.csv"); r = np.diff(lp); m = r.mean(); e = r - m; g = np.random.default_rng(A.SEED); M = A.null(r, g, 4000); cut = np.quantile(M, .95)
f = g.integers(0, 2, (600, len(e))) * 2. - 1; R, vol = A.inject(e * f, m, 0.); s = A.stat(*A.parts(R, vol)); print("same draw: found", (s > cut).sum(), "of 600", "cut", cut.round(4))
d = A.stat(*A.parts(e * f + m, A.vols(e))); print("inject(0) equals the null path on the same flips:", np.abs(s - d).max())
B = A.null(r, np.random.default_rng(99), 20000); print("20,000 fresh null draws above cut:", (B > cut).mean().round(4), "true cut", np.quantile(B, .95).round(4), "sd", B.std().round(3), "| binomial P(>=42 of 600 | rate)", np.mean(np.random.default_rng(1).binomial(600, (B > cut).mean(), 200000) >= 42).round(3))
