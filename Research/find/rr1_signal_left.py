"""checks for G1/G2, real trends with flipped data only; never prints the real statistic"""
import sys; sys.path.insert(0, "repo4/Scripts"); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, rr1_real_era as A
M, T = A.M, A.T; yr, R, _k, low = A.load("data"); E, m = A.center(R); vol = T.vols(E[0]); i = T.days(R.shape[1]); g = np.random.default_rng(99)
x = low[i]; Z, y = A.parts(R, vol); F = M.flip(E, m, g, 100); ZF, yF = A.parts(F, vol)
for k in (1, 8): u = A.clear(Z, x, y, k=k)[0]; uf = A.clear(ZF, x, yF, k=k)[0]; print(f"K={k}: residual variance share real trends {(u**2).mean()/x.var():.3f} flipped {(uf**2).mean()/x.var():.3f}")
s = (x - x.mean()) / x.std(); cut = np.quantile(A.null(R, low, g, 6000), .95)
for r in (.4, .5, .6):
    h = []
    for _ in range(20): B = M.flip(E, m, g, 50); B[:, 0, i + 1] += r / A.q252 * vol[i - T.V] * s; h.append((A.stat(B, vol, low) > cut).mean())
    print(f"effect on the signal itself {r}: found {np.mean(h):.3f}")
