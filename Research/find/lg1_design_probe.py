# -*- coding: utf-8 -*-
"""lp — LG-1 design probe, SIM-SEARCH 2012-2020. Never prints a relation between real silver and the real sign of gold's future move:
outcome y is used only through |y|, sums of squares (invariant to whole-day flips) or after random whole-day flips. usage: lp.py main|stale <seed> <worlds> <ag.npz> <M1 csv ...>"""
import sys, numpy as np
from scipy.special import ndtri
sys.stdout.reconfigure(encoding="utf-8"); mode, seed, nw = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); rg = np.random.default_rng(seed)
a = np.load(sys.argv[4]); ts, ps = a["XAGUSD_t"].astype(np.int64), a["XAGUSD_p"].astype(float); T, C, H, L, S = [], [], [], [], []
for f in sys.argv[5:]:
    assert 2012 <= int(f[-8:-4]) <= 2020
    for r in open(f, encoding="utf-8"):
        p = r.rstrip("\n").split("\t"); T.append(p[0].replace(".", "-") + "T" + p[1][:5]); H.append(float(p[3])); L.append(float(p[4])); C.append(float(p[5])); S.append(float(p[-1]) * .01)
T = np.array(T, "M8[m]").astype(np.int64); C, H, L, S = map(np.array, (C, H, L, S)); d0 = T[0] // 1440; nd = int(T[-1] // 1440 - d0 + 1)
def dense(t, v): M = np.full((nd, 1440), np.nan); q = t - d0 * 1440; k = (q >= 0) & (q < nd * 1440); M.reshape(-1)[q[k]] = v[k]; return M
G, SI, SP = dense(T, np.log(C)), dense(ts, ps), dense(T, S); u, f = np.unique(T // 1440, return_index=True); rng_ = np.log(np.maximum.reduceat(H, f) / np.minimum.reduceat(L, f)); cnt = np.diff(np.r_[f, len(T)])
di = u - d0; wk = (np.isfinite(G[di][:, 360:1320]).sum(1) > 300); R = np.array([np.median(rng_[max(0, i - 14):i]) if i >= 14 else np.nan for i in range(len(u))]); G, SI, SP, R = G[di][wk], SI[di][wk], SP[di][wk], R[wk]; n = len(G); px = np.exp(np.nanmean(G, 1)); yr = (u[wk]).astype("M8[D]").astype("M8[Y]").astype(int) + 1970
grid = np.arange(360, 1246, 15); W = [("06-11", (grid < 720)), ("12-16", (grid >= 720) & (grid < 1020)), ("17-21", grid >= 1020)]; KS, MS = (5, 15), (15, 30, 60)
def ff(M):                                                            # last close, at most 5 minutes old
    O = M.copy()
    for k in range(1, 6): O[:, k:] = np.where(np.isfinite(O[:, k:]), O[:, k:], M[:, :-k])
    return O
def trail(V):
    O = np.zeros(V.shape)
    for d in range(60, len(V)):
        w = V[max(0, d - 250):d]; k = np.isfinite(w).sum(0)
        with np.errstate(invalid="ignore"): q = ((w < V[d]).sum(0) + .5 * (w == V[d]).sum(0) + .5) / (k + 1)
        ok = np.isfinite(V[d]) & (k >= 60); O[d][ok] = ndtri(q[ok])
    return O
def rest(Q, Z, use):
    A = np.concatenate([np.ones(Z.shape[:2] + (1,)), np.where(use[..., None], Z, 0)], 2) * use[..., None]; q = np.where(use[..., None], Q, 0); XX = np.einsum("dsi,dsj->dij", A, A); XY = np.einsum("dsi,dsk->dik", A, q); O = np.full(Q.shape, np.nan)
    for d in range(60, len(Q)):
        g = XX[max(0, d - 250):d].sum(0); b = np.linalg.solve(g + 1e-9 * np.trace(g) / len(g) * np.eye(len(g)) + 1e-300 * np.eye(len(g)), XY[max(0, d - 250):d].sum(0)); O[d] = np.where(use[d][:, None], q[d] - A[d] @ b, np.nan)
    return O
def feats(g, s, gap):
    gf, sf = ff(g), ff(s); now = grid - 1; first = lambda M: np.take_along_axis(M, np.isfinite(M[:, 60:126]).argmax(1)[:, None] + 60, 1); r = lambda M, k: M[:, now] - M[:, now - k]
    gx = np.stack([r(gf, k) for k in (1, 5, 15, 60)] + [gf[:, now] - first(g)], 2); sx = np.stack([r(sf, k) for k in KS], 2); ext = np.stack([r(gf, 3), r(gf, 10), r(gf, 30), r(gf, 120), np.abs(r(gf, 5))], 2)
    y = np.stack([g[:, now + gap + m] - g[:, now + gap] for m in MS], 2) / R[:, None, None]; ok = np.isfinite(g[:, now]) & np.isfinite(s[:, now]) & np.isfinite(gx).all(2) & np.isfinite(sx).all(2) & np.isfinite(ext).all(2) & np.isfinite(R)[:, None]; return gx, sx, ext, y, ok
def score(gx, sx, ok, order):
    Q = np.zeros(sx.shape)
    if order == "raw":                                                # remove in returns, then score
        for _, w in W: Q[:, w] = rest(sx[:, w], gx[:, w], ok[:, w])
        return trail(Q * np.where(ok, 1, np.nan)[..., None])
    nan = np.where(ok, 1, np.nan)[..., None]; Zg, Zs = trail(gx * nan), trail(sx * nan); use = ok & (Zs != 0).any(2)
    for _, w in W: Q[:, w] = rest(Zs[:, w], Zg[:, w], use[:, w])
    return np.nan_to_num(Q)
corr = lambda p, q: (p * q).sum() / np.sqrt((p ** 2).sum() * (q ** 2).sum())
def cells(z, y):
    o = []
    for k in range(2):
        for m in range(3):
            for _, w in W: o.append((np.where(np.isfinite(y[:, w, m]), z[:, w, k], 0), np.nan_to_num(y[:, w, m])))
    return o
NM = [f"k{k} m{m} {w[0]}" for k in KS for m in MS for w in W]
if mode == "main":
    gx, sx, ext, y, ok = feats(G, SI, 1); print("days", n, "events per slot-day", round(ok[60:].mean(), 3)); fl = rg.integers(0, 2, (4000, n)) * 2. - 1; ext2 = np.concatenate([ext, gx], 2); xn = ["ret3", "ret10", "ret30", "ret120", "|ret5|", "ret1", "ret5", "ret15", "ret60", "since01"]
    for order in ("raw", "score"):
        z = score(gx, sx, ok, order); E = cells(z, y); T0 = np.stack([(p * q).sum(1) for p, q in E], 1); N = np.array([np.sqrt((p ** 2).sum() * (q[p != 0] ** 2).sum()) for p, q in E]); se = np.sqrt((T0 ** 2).sum(0)) / N; nul = np.abs(fl @ (T0 / np.sqrt((T0 ** 2).sum(0)))); cut = np.quantile(nul.max(1), .95)
        print(f"\n== order {order}: cut max|t| 18 cells {cut:.3f}"); print("se of corr:", {c: round(float(v), 4) for c, v in zip(NM, se)}); print("simultaneous 95%% half-width: min %.4f max %.4f" % (cut * se.min(), cut * se.max()))
        for rho in (.01, .015, .02, .03, .04, .06):
            G0 = np.stack([rho * np.sqrt((q[p != 0] ** 2).mean() / (p[p != 0] ** 2).mean()) * (p ** 2).sum(1) for p, q in E], 1); pw = [(np.abs((fl @ T0[:, i] + G0[:, i].sum()) / np.sqrt(((fl * T0[:, i] + G0[:, i]) ** 2).sum(1))) > cut).mean() for i in range(18)]; print(f"power at corr {rho}: min {min(pw):.3f} max {max(pw):.3f}")
        nan = np.where(ok, 1, np.nan)[..., None]; V = trail(ext2 * nan)
        print("residual corr of e with gold variables (k5 | k15; three windows):"); 
        for j, nme in enumerate(xn): print("  ", nme, [[round(float(corr(z[60:][:, w, k], V[60:][:, w, j])), 3) for _, w in W] for k in range(2)])
        print("false finds when that gold variable alone predicts y at corr 0.05 (y flipped by day, 4000 flips):")
        for j, nme in enumerate(xn):
            G0 = []; 
            for i, (p, q) in enumerate(E): v = np.where(p != 0, V[:, W[i % 3][1], j], 0); G0.append(.05 * np.sqrt((q[p != 0] ** 2).mean() / max((v[p != 0] ** 2).mean(), 1e-12)) * (p * v).sum(1))
            G0 = np.stack(G0, 1); t = np.stack([(fl @ T0[:, i] + G0[:, i].sum()) / np.sqrt(((fl * T0[:, i] + G0[:, i]) ** 2).sum(1)) for i in range(18)], 1); print(f"   {nme}: {(np.abs(t).max(1) > cut).mean():.4f} · largest mean |t| shift {np.abs(t.mean(0)).max():.2f}")
        if order == "raw":
            print("\ncost at the entry minute, in units of the 14-day median range; need = mean cost / sd(y): required mean move in sd units"); cst = (SP[:, grid] + .02) / px[:, None] / R[:, None]
            for k in range(2):
                for m in range(3):
                    for wn, w in W:
                        q, p, c = y[60:][:, w, m], z[60:][:, w, k], cst[60:][:, w]; g0 = np.isfinite(q) & (p != 0) & np.isfinite(c); sd = np.sqrt((q[g0] ** 2).mean()); o = []
                        for lab, th in (("all", 0), ("10%", 1.645), ("1%", 2.576)):
                            g1 = g0 & (np.abs(p) >= th); day = np.where(g1, np.sign(p) * np.nan_to_num(q), 0).sum(1); se1 = np.sqrt((day ** 2).sum()) / g1.sum(); need = c[g1].mean(); o.append(f"{lab}: n {g1.sum()} cost {need/sd:.3f} (median {np.median(c[g1])/sd:.3f}) breakeven corr {need/sd/np.abs(p[g1]).mean()*np.sqrt((p[g0]**2).mean()):.3f} se(mean) {se1/sd:.4f} cost/se {need/se1:.1f}")
                        print(f"k{KS[k]} m{MS[m]} {wn} | " + " | ".join(o))
    print("\nspread $ by minute after the grid time, mean / median:", [(j, round(np.nanmean(SP[:, grid - 1 + j]), 3), round(np.nanmedian(SP[:, grid - 1 + j]), 3)) for j in (0, 1, 2, 16)], "on the hour", round(np.nanmean(SP[:, np.arange(360, 1260, 60)]), 3))
else:
    gd, sd_ = np.diff(ff(G), axis=1), np.diff(ff(SI), axis=1); gd, sd_ = np.nan_to_num(gd), np.nan_to_num(sd_); b = (gd * sd_).sum() / (gd ** 2).sum(); u_ = sd_ - b * gd; print("same-minute beta", round(b, 3)); res = {}
    for i in range(nw):
        g = np.c_[np.zeros(n), np.cumsum(gd * (rg.integers(0, 2, gd.shape) * 2 - 1), 1)]; s = np.c_[np.zeros(n), np.cumsum(b * np.diff(g, axis=1) + u_ * (rg.integers(0, 2, u_.shape) * 2 - 1), 1)]          # no lead of any kind
        for q in (0., .1, .3):
            st = rg.random(g.shape) < q; st[:, 0] = False; o = np.where(st, np.c_[g[:, :1], g[:, :-1]], g)
            for gap in (0, 1):
                gx, sx, ext, y, ok = feats(o, s, gap); z = score(gx, sx, ok, "raw"); T0 = np.stack([(p * v).sum(1) for p, v in cells(z, y)], 1); t = T0.sum(0) / np.sqrt((T0 ** 2).sum(0)); fl = (rg.integers(0, 2, n) * 2. - 1); tf = (fl @ T0) / np.sqrt((T0 ** 2).sum(0)); res.setdefault((q, gap), []).append((t[0:3].mean(), np.abs(t).max(), np.abs(tf).max()))
    for k, v in res.items(): v = np.array(v); print(f"stale share {k[0]} gap {k[1]} min: mean t of k5 m15 cells {v[:,0].mean():+.2f} · mean max|t| {v[:,1].mean():.2f} · worlds over 2.95: {(v[:,1] > 2.95).mean():.3f} · same worlds after a whole-day flip of y: mean max|t| {v[:,2].mean():.2f}, over 2.95 {(v[:,2] > 2.95).mean():.3f} (n {len(v)})")
