# JT-1 execution review: independent recomputation from the frozen npz (does not import jt1_joint / nl1_pairs / de1_*)
# usage: x1.py main|ref|bound <s0> <s1> <s2>
import os, sys, time
for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"): os.environ[k] = "1"
import numpy as np
from scipy.stats import norm
t0 = time.time(); mode = sys.argv[1]; Z = [np.load(f) for f in sys.argv[2:]]; K = {k: np.concatenate([z[k] for z in Z]) for k in ("X", "P", "R", "yr", "dts")}; o = np.argsort(K["dts"]); K = {k: v[o] for k, v in K.items()}
X, P, R, yr = K["X"], K["P"][:, 4:], K["R"], K["yr"]; assert yr.min() == 2012 and yr.max() == 2020 and len(set(K["dts"])) == len(yr)
NAMES = "ret5 ret15 ret60 ret240 posrange dist_pdh dist_pdl vol30 slope60 trigpress ntrig30 clv clv5 upwick dnwick body pos_x_slope".split(); PR = 4; n, H, F = X.shape
y = (P[..., 0] - P[..., 1]) / R[:, None]; has = np.isfinite(X).all(2) & np.isfinite(y)
S = np.zeros_like(X)                                                # trailing normal score, one hour at a time over the previous 250 days
for h in range(H):
    for d in range(60, n):
        if not np.isfinite(X[d, h]).all(): continue
        w = X[max(0, d - 250):d, h]; w = w[np.isfinite(w).all(1)]
        if len(w) >= 60: r = (w < X[d, h]).sum(0) + .5 * (w == X[d, h]).sum(0) + .5; S[d, h] = norm.ppf(r / (len(w) + 1))
use = has & (S != 0).any(2) & (np.where(np.isfinite(y), y, 0) != 0); dd, hh = np.nonzero(use); s = S[use]; e = y[use]; p = s[:, PR]
def resid(W, A): q, _, _ = np.linalg.svd(A, full_matrices=False); return W - q @ (q.T @ W)      # projection instead of least squares
bins = np.searchsorted(norm.ppf(np.arange(1, 20) / 20), p, side="right"); B = np.c_[(bins[:, None] == np.arange(20)).astype(float), p, p ** 3]; one = np.delete(s, PR, 1)
cols = [(i, j) for i in range(F) for j in range(i, F) if (i, j) != (PR, PR)]; pq = np.stack([s[:, i] * s[:, j] if i != j else abs(s[:, i]) for i, j in cols], 1)
U = [resid(one, B), resid(pq, np.c_[B, one])]
def daily(M, v): out = np.zeros((n, M.shape[1])); np.add.at(out, dd, M * v[:, None]); return out
C = [daily(M, e) for M in U]; Q = [np.linalg.qr(c)[0] for c in C]; T = np.array([(q.sum(0) ** 2).sum() for q in Q])   # z'(C'C)^-1 z = |Q'1|^2
print(f"days {n} with events {len(set(dd))} events {len(e)} scores {[c.shape[1] for c in C]} rank {[int(np.linalg.matrix_rank(c)) for c in C]} stat {T.round(4)}", flush=True)
g = np.random.default_rng(990301); flip = lambda b: g.integers(0, 2, (b, n)) * 2. - 1; st = lambda f: np.stack([((f @ q) ** 2).sum(1) for q in Q], 1)
if mode == "main":
    N = np.concatenate([st(flip(2000)) for _ in range(100)]); m = len(N); pv = (1 + (N >= T - 1e-9).sum(0)) / (m + 1); rk = np.stack([(m - np.argsort(np.argsort(N[:, i]))) / m for i in (0, 1)], 1).min(1); adj = (1 + (rk <= pv.min()).sum()) / (m + 1); print(f"flips {m}: p single {pv[0]:.5f} pair {pv[1]:.5f} adjusted {adj:.5f} (se {np.sqrt(adj * (1 - adj) / m):.5f}) critical 5% {np.quantile(N, .95, 0).round(2)}")
if mode in ("main", "ref"):
    ys = np.unique(yr)
    def loyo(c, f):                                                 # f (b, days) -> t of leave-one-year-out weights, years positive
        a = f[:, :, None] * c[None] if False else None; z = np.stack([f[:, yr == q] @ c[yr == q] for q in ys], 1); G = [np.linalg.inv(c[yr != q].T @ c[yr != q]) for q in ys]; tot = z.sum(1); v = np.zeros_like(f)
        for i, q in enumerate(ys): w = (tot - z[:, i]) @ G[i]; v[:, yr == q] = f[:, yr == q] * (w @ c[yr == q].T)
        return v.sum(1) / np.sqrt((v ** 2).sum(1)), np.stack([v[:, yr == q].sum(1) > 0 for q in ys], 1).sum(1)
    def trim(c, k): w = np.linalg.solve(c.T @ c, c.sum(0)); keep = np.argsort(-(c @ w))[k:]; q = np.linalg.qr(c[keep])[0]; return (q.sum(0) ** 2).sum()
    for i, nm in enumerate(("single", "pair")):
        t, k = loyo(C[i], np.ones((1, n))); print(f"{nm} leave-year t {t[0]:+.3f} years {k[0]}/9 trim5 {trim(C[i], 5):.2f} trim20 {trim(C[i], 20):.2f}", flush=True)
        if mode == "ref":
            t1, k1 = loyo(C[i], flip(2000)); print(f"  flips: leave-year t mean {t1.mean():+.2f} sd {t1.std():.2f} share >= observed {(t1 >= t[0]).mean():.3f} · years>=obs {(k1 >= k[0]).mean():.3f}", flush=True); f = flip(150)
            for q in (5, 20): v = np.array([trim(C[i] * a[:, None], q) for a in f]); print(f"  flips: trim{q} mean {v.mean():.1f} share >= observed {(v >= trim(C[i], q)).mean():.3f}", flush=True)
if mode == "bound":                                                 # chance of a statistic no larger than observed if a spread signal of corr r were there (flipped payoffs + known signal)
    s0 = np.sqrt((e ** 2).mean())
    for i, nm in enumerate(("single", "pair")):
        L, V = np.linalg.eigh(U[i].T @ U[i] / len(e)); W = V / np.sqrt(L); o = {r: [] for r in (0, .02, .025, .03, .035, .04, .045, .05)}
        for _ in range(500 if i == 0 else 250):
            q = g.normal(size=W.shape[1]); a = daily(U[i], U[i] @ (W @ (q / np.linalg.norm(q))) * s0); f = flip(1)[0][:, None] * C[i]
            for r in o: c = f + r * a; z = c.sum(0); o[r].append(z @ np.linalg.solve(c.T @ c, z))
        print(nm, "observed", T[i].round(1), "P(stat <= observed | corr r): " + " ".join(f"{r}:{np.mean(np.array(v) <= T[i]):.3f}" for r, v in o.items()), flush=True)
print(f"sec {time.time() - t0:.0f}")
