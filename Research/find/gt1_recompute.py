# GT-1 execution review: independent recomputation from the frozen npz (does not import gt1_triples / jt1_joint / nl1_pairs / de1_*)
# usage: gx.py main|group <seed> <gt1_cells.npz> <s0> <s1> <s2>
import os, sys, time
for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"): os.environ[k] = "1"
sys.stdout.reconfigure(encoding="utf-8")
from itertools import combinations
import numpy as np
from scipy.stats import norm
t0 = time.time(); mode, seed = sys.argv[1], int(sys.argv[2]); O = np.load(sys.argv[3]); Z = [np.load(f) for f in sys.argv[4:]]; K = {k: np.concatenate([z[k] for z in Z]) for k in ("X", "P", "R", "yr", "dts")}; o = np.argsort(K["dts"]); K = {k: v[o] for k, v in K.items()}
X, P, R, yr = K["X"], K["P"][:, 4:], K["R"], K["yr"]; assert yr.min() == 2012 and yr.max() == 2020 and len(set(K["dts"])) == len(yr)
NM = "ret5 ret15 ret60 ret240 posrange dist_pdh dist_pdl vol30 slope60 trigpress ntrig30 clv clv5 upwick dnwick body pos_x_slope".split(); PR = 4; n, H, F = X.shape
y = (P[..., 0] - P[..., 1]) / R[:, None]; has = np.isfinite(X).all(2) & np.isfinite(y); S = np.zeros_like(X)
for h in range(H):                                                  # trailing normal score per hour over the previous 250 days
    for d in range(60, n):
        if not np.isfinite(X[d, h]).all(): continue
        w = X[max(0, d - 250):d, h]; w = w[np.isfinite(w).all(1)]
        if len(w) >= 60: S[d, h] = norm.ppf(((w < X[d, h]).sum(0) + .5 * (w == X[d, h]).sum(0) + .5) / (len(w) + 1))
use = has & (S != 0).any(2) & (np.where(np.isfinite(y), y, 0) != 0); dd, hh = np.nonzero(use); s = S[use]; e = y[use]; p = s[:, PR]; N = len(e)
b = np.searchsorted(norm.ppf(np.arange(1, 20) / 20), p, side="right"); one = np.delete(s, PR, 1); two = np.stack([s[:, i] * s[:, j] if i != j else abs(s[:, i]) for i in range(F) for j in range(i, F) if (i, j) != (PR, PR)], 1)
q = np.linalg.svd(np.c_[(b[:, None] == np.arange(20)).astype(float), p, p ** 3, one, two], full_matrices=False)[0]
cell = {}; kind = []
for i, j, k in combinations(range(F), 3): cell["×".join((NM[i], NM[j], NM[k]))] = s[:, i] * s[:, j] * s[:, k]; kind.append("three")
for i in range(F):
    for j in range(F):
        if (i, j) != (PR, PR): cell[f"|{NM[i]}|×{NM[j]}"] = abs(s[:, i]) * s[:, j]; kind.append("one" if i == j else "two")
name = np.array(list(cell)); kind = np.array(kind); W = np.stack(list(cell.values()), 1); W -= q @ (q.T @ W); W /= np.sqrt((W ** 2).mean(0)); C = np.zeros((n, W.shape[1]))
for i in range(N): C[dd[i]] += W[i] * e[i]
s0 = np.sqrt((e ** 2).mean()); Q = np.sqrt((C ** 2).sum(0)); t = C.sum(0) / Q; r = C.sum(0) / (N * s0); se = Q / (N * s0); on = [str(x) for x in O["cell"]]; m = np.array([on.index(x) for x in name])
print(f"days {n} with events {len(set(dd))} · events {N} · cells {len(name)} · max diff from the saved npz: t {abs(t - O['t'][m]).max():.1e} corr {abs(r - O['r'][m]).max():.1e} se {abs(se - O['se'][m]).max():.1e}", flush=True)
g = np.random.default_rng(seed); w = C / Q
if mode == "main":
    M = np.concatenate([abs((g.integers(0, 2, (1000, n)) * 2. - 1) @ w).max(1) for _ in range(200)]); cut = np.quantile(M, .95); pv = (1 + (M >= abs(t).max() - 1e-9).sum()) / (len(M) + 1); top = np.argsort(-abs(t)); print(f"flips {len(M)} seed {seed}: max|t| {abs(t).max():.4f} {name[top[0]]} · cut {cut:.4f} · p {pv:.5f} (se {np.sqrt(pv * (1 - pv) / len(M)):.5f})")
    for i in top[:12]: print(f"  {kind[i]} {name[i]} t {t[i]:+.3f} corr {r[i]:+.4f} se {se[i]:.4f}")
    for c in (.03, .04, .05):
        for lab, z in (("cell", 1.96), ("all", cut)): keep = ~(abs(r) + z * se < c); print(f"corr {c} {lab}: excluded " + " ".join(f"{k} {(~keep & (kind == k)).sum()}/{(kind == k).sum()}" for k in ("one", "two", "three")) + f" total {(~keep).sum()}/968" + (f" · not excluded: {sorted(name[keep])}" if keep.sum() <= 40 else ""))
    print("upper bound |r|+1.96se: quantiles 50/90/99/100%", np.quantile(abs(r) + 1.96 * se, [.5, .9, .99, 1]).round(4), "· all-cells", np.quantile(abs(r) + cut * se, [.5, .9, .99, 1]).round(4))
    print("max excluded value with cut: top cell", (abs(r) + cut * se)[top[0]].round(4))
if mode == "group":                                                 # the trend cells: one thing or many, and how often would noise give such a cluster
    T = ["|pos_x_slope|×ret60", "|slope60|×pos_x_slope", "ret60×slope60×pos_x_slope", "|pos_x_slope|×slope60", "|ret60|×pos_x_slope", "|pos_x_slope|×pos_x_slope", "|slope60|×ret60", "|ret60|×slope60", "|ret60|×ret60", "|slope60|×slope60"]
    I = [int(np.flatnonzero(name == x)[0]) for x in T]; print("t:", {x: float(t[i].round(2)) for x, i in zip(T, I)}); print("corr between event scores (first row):", np.corrcoef(W[:, I].T)[0].round(2), "· lowest pair", np.corrcoef(W[:, I].T).min().round(2)); D = w[:, I].T @ w[:, I]; print("corr between daily sums: min/median off-diagonal", D[np.triu_indices(len(I), 1)].min().round(2), np.median(D[np.triu_indices(len(I), 1)]).round(2)); ev = np.linalg.eigvalsh(D)[::-1]; print("share of variance, first components", (ev / ev.sum()).round(2)[:4])
    top = np.argsort(-abs(t))[:10]; k0 = (abs(D := w.T @ w)[top[0]][top] > .5).sum(); a = []; c3 = []
    for _ in range(4000): z = (g.integers(0, 2, n) * 2. - 1) @ w; u = np.argsort(-abs(z))[:10]; a.append((abs(D[u[0]][u]) > .5).sum()); c3.append((abs(z) >= 3).sum())
    a, c3 = np.array(a), np.array(c3); print(f"top-10 cells with |corr|>.5 to the best cell: observed {k0} · under flips mean {a.mean():.1f} share>=observed {(a >= k0).mean():.3f} · cells with |t|>=3: observed {(abs(t) >= 3).sum()} · flips mean {c3.mean():.1f} share>=observed {(c3 >= (abs(t) >= 3).sum()).mean():.3f}")
    lam = np.linalg.eigvalsh(D); print("effective number of cells from cut (Bonferroni two-sided):", (.05 / (2 * norm.sf(np.quantile([abs((g.integers(0, 2, n) * 2. - 1) @ w).max() for _ in range(4000)], .95)))).round())
    one_ = [i for i in I if name[i] == "|pos_x_slope|×ret60"][0]; rk = np.corrcoef(s[:, [2, 8, 16, 4]].T).round(2); print("corr of single scores ret60/slope60/pos_x_slope/posrange:", rk.tolist())
print(f"sec {time.time() - t0:.0f}")
