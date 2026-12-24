# -*- coding: utf-8 -*-
"""sx — SV-1 recomputation, separate code (imports nothing from Scripts/).
usage: sx.py <seed> <flips> <ag.npz> <s0.npz> <s1.npz> <s2.npz>"""
import sys, numpy as np
from scipy.special import ndtri
sys.stdout.reconfigure(encoding="utf-8")
seed, nf, ag = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
z = [np.load(f, allow_pickle=False) for f in sys.argv[4:]]
day = np.concatenate([q["dts"] for q in z]); o = np.argsort(day, kind="stable")
get = lambda k: np.concatenate([q[k] for q in z])[o]
day, yr, X, P, R = day[o], get("yr"), get("X"), get("P"), get("R")
print("shapes", X.shape, P.shape, R.shape, day.dtype, day[:1], day[-1:], "years", yr.min(), yr.max(), "dup days", len(day) - len(np.unique(day)))
np.save  # no output files are written
if day.dtype.kind in "US": dn = np.array(day, "datetime64[D]").astype(np.int64)
elif day.dtype.kind == "M": dn = day.astype("datetime64[D]").astype(np.int64)
else:
    dn = day.astype(np.int64)
    if dn.max() > 10**7: dn = np.array([np.datetime64(f"{v//10000:04d}-{v//100%100:02d}-{v%100:02d}") for v in dn]).astype(np.int64)
print("first/last date", np.datetime64(int(dn[0]), "D"), np.datetime64(int(dn[-1]), "D"))
a = np.load(ag); t, p = a["XAGUSD_t"].astype(np.int64), a["XAGUSD_p"].astype(float)
assert (np.diff(t) > 0).all()
nh = X.shape[1]; print("hours in npz", nh); H = np.arange(6, 22)
X = X[:, -16:, :]; Y = (P[:, -16:, 0] - P[:, -16:, 1]) if P.ndim == 3 else None
Rr = R[:, -16:] if R.ndim == 2 else R[:, None]
Y = Y / Rr
def price(q):
    i = np.searchsorted(t, q - 1, side="right") - 1
    return p[i] if i >= 0 and q - 1 - t[i] <= 5 else np.nan
F = np.full((len(dn), 16, 2), np.nan)
for d in range(len(dn)):
    m0 = int(dn[d]) * 1440; j = np.searchsorted(t, m0 + 60)
    base = p[j] if j < len(t) and m0 + 60 <= t[j] <= m0 + 125 else np.nan
    for h in range(16):
        q = m0 + int(H[h]) * 60; c = price(q)
        F[d, h] = c - price(q - 60), c - base
bad = ~(np.isfinite(X).all(2) & np.isfinite(F).all(2)); F[bad] = np.nan
print("coverage", round(1 - bad.mean(), 4))
def score(V):
    S = np.zeros_like(V, float)
    for d in range(60, len(V)):
        w, v = V[max(0, d - 250):d], V[d]; k = np.isfinite(w).sum(0)
        with np.errstate(invalid="ignore"): r = ((w < v).sum(0) + .5 * (w == v).sum(0) + .5) / (k + 1)
        ok = np.isfinite(v) & (k >= 60); S[d][ok] = ndtri(np.clip(r[ok], 1e-9, 1 - 1e-9))
    return S
G, Q = score(X.astype(float)), score(F)
win = [("06-11", slice(0, 6)), ("12-16", slice(6, 11)), ("17-21", slice(11, 16))]
y0 = np.where(np.isfinite(Y), Y, 0.); T = []; N = []; cells = []
for wn, s in win:
    g, f, y = G[:, s], Q[:, s], y0[:, s]; use = (f != 0).any(2); O = np.zeros_like(f)
    for d in range(len(f)):
        lo = max(0, d - 250); u = use[lo:d]
        if u.any(1).sum() < 60: continue
        A = np.column_stack([np.ones(u.sum()), g[lo:d][u]]); b = np.linalg.lstsq(A, f[lo:d][u], rcond=None)[0]
        O[d] = np.where(f[d] != 0, f[d] - np.column_stack([np.ones(g.shape[1]), g[d]]) @ b, 0.)
    for k, nm in enumerate(("60min", "since01")):
        T.append((O[..., k] * y).sum(1)); N.append(np.sqrt((O[..., k] ** 2).sum() * (y[O[..., k] != 0] ** 2).sum())); cells.append((wn, nm))
T, N = np.array(T).T, np.array(N); se0 = np.sqrt((T ** 2).sum(0)); tt = T.sum(0) / se0; r = T.sum(0) / N; se = se0 / N
rg = np.random.default_rng(seed); mx = np.empty(nf); B = 5000
for i in range(0, nf, B):
    n = min(B, nf - i); mx[i:i + n] = np.abs((rg.integers(0, 2, (n, len(T))) * 2. - 1) @ T / se0).max(1)
cut = np.quantile(mx, .95); m = np.abs(tt).max()
print(f"seed {seed} flips {nf} | max|t| {m:.4f} p {(1 + (mx >= m - 1e-12).sum()) / (nf + 1):.5f} | 95% cut of max|t| {cut:.4f}")
be, lo = [.039, .048, .088], [.029, .040, .082]
print("cell | corr t adj_p years | se | 95% CI per cell | upper|r| 1.96 | upper|r| simultaneous | breakeven lower")
for i, (w, n) in enumerate(cells):
    ys = sum(np.sign(T[yr == q, i].sum()) == np.sign(T[:, i].sum()) for q in np.unique(yr)); b, l = be[i // 2], lo[i // 2]; u1, u2 = abs(r[i]) + 1.96 * se[i], abs(r[i]) + cut * se[i]
    f = lambda u: f"{u:.4f} (<be {u < b}, <lo {u < l})"
    print(f"{w} {n}: {r[i]:+.4f} {tt[i]:+.3f} {(1 + (mx >= abs(tt[i]) - 1e-12).sum()) / (nf + 1):.4f} {ys}/{len(np.unique(yr))} | {se[i]:.5f} | [{r[i]-1.96*se[i]:+.4f},{r[i]+1.96*se[i]:+.4f}] | {f(u1)} | {f(u2)} | {b} {l}")
