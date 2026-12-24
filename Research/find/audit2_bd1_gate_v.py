# independent null draws with another seed; sign-flipped data only
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, bd1_big_day as X
M = X.M; _y, R, st, _k = M.load(sys.argv[2])
def boom(*a): raise SystemExit("blocked")
M.observed = X.test = boom
z = np.load(sys.argv[3]); cut = np.quantile(z["A"], .95); L = M.null(R, st, np.random.default_rng(24122491), 30000)
print(f"saved gate draws: cut {cut:.5f} hits {(z['B'] > cut).sum()} of 10000 | own 30000: q95 {np.quantile(L, .95):.4f} size at gate cut {(L > cut).mean():.5f} (se {(.05*.95/30000)**.5:.5f})")
P = z["L"]; r = np.random.default_rng(24122492)
for n in (10000, 100000):
    m = 20000 if n == 10000 else 100000; top = .05 + 2 * np.sqrt(.05 * .95 * (1 / n + 1 / m)); print(f"cut from {m}, rate from {n}: ceiling {top:.5f}, chance to fail with nothing wrong {np.mean([(r.choice(P, n) > np.quantile(r.choice(P, m), .95)).mean() > top for _ in range(2000)]):.4f}")
