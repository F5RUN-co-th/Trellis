# -*- coding: utf-8 -*-
"""lr — LG-1 DRAFT 2 / FL-1 DRAFT 0 checks. Real outcomes only as sums of squares or after whole-day flips; worlds use sign-randomised minutes.
usage: lr.py real|world|fx <Scripts dir> <seed> <worlds> <ag.npz> <fx.npz> <M1 csv ...>"""
import sys, os, numpy as np
sys.stdout.reconfigure(encoding="utf-8"); mode, sd_, seed, nw, ag, fx, files = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6], sys.argv[7:]
sys.path.insert(0, sd_); import lg1_lead as V; D = V.D; rg = np.random.default_rng(seed); I5 = [V.GOLD.index(k) for k in ("1", "5", "15", "60", "ตั้งแต่ 01:00")]
def fxfile(s): z = np.load(fx); q = f"tmp_{mode}_{s}.npz"; np.savez(q, XAGUSD_t=z[s + "_t"], XAGUSD_p=z[s + "_p"]); return q
ts = lambda A, Y: D.tstat(V.parts(A, Y)[0])
if mode == "real":
    d, A, B, Y, Z, cost = V.prepare(ag, files); F, X, E = V.feats(d["G"], d["S"]); A5 = V.residual(F, X[..., I5]); T, N = V.parts(A, Y); c = np.quantile(D.null(T, rg, 200000), .95); print("days", len(Y), "events", int((A != 0).any(2).sum()), "| cut", round(c, 3), "| se of corr", np.round((np.sqrt((T ** 2).sum(0)) / N).min(), 4), np.round((np.sqrt((T ** 2).sum(0)) / N).max(), 4))
    for k in range(2): m = (A[..., k] != 0) & (A5[..., k] != 0); print("k", V.KS[k], "corr of residual after 9 with residual after 5:", round(float(np.corrcoef(A[..., k][m], A5[..., k][m])[0, 1]), 4), "| size ratio", round(float(A[..., k][m].std() / A5[..., k][m].std()), 4))
    r = []
    for j, q in enumerate(V.GOLD + V.EXTRA): f = np.mean(np.concatenate([np.abs(t).max(1) > c for t in V.shifted(T, V.inject(np.repeat(Z[..., j:j + 1], 2, 2), A, Y, .05), rg, 100000)])); r.append(f"{q}: {f:.4f}")
    print("leak:", " · ".join(r)); allT, pw = [T], [V.inject(A, A, Y, .03)]
    for s in ("EURUSD", "USDJPY"): d2, A2, _b, Y2, _z, _c = V.prepare(fxfile(s), files); allT.append(V.parts(A2, Y2)[0]); pw.append(V.inject(A2, A2, Y2, .03))
    for lab, a, b in (("silver 18", 0, 1), ("fx 36", 1, 3), ("all 54", 0, 3)): W, P = np.hstack(allT[a:b]), np.hstack(pw[a:b]); c = np.quantile(D.null(W, rg, 40000), .95); q = np.mean(np.concatenate([np.abs(t) > c for t in V.shifted(W, P, rg, 4000)]), 0); print(f"{lab}: cut {c:.3f} · power at 0.03 min {q.min():.3f} mean {q.mean():.3f}")
elif mode == "world":                                                 # a true lead: gold takes a share of silver's own part over the next 1-10 minutes
    d = V.load(ag, files); g0, u, b = V.base(d); res = {}
    for i in range(nw):
        s = lambda v: v * (rg.integers(0, 2, v.shape) * 2 - 1); dg, uu = s(g0), s(u)
        for lag in (5, 20):
            for lam in (0., .04):
                L = sum(np.c_[np.zeros((len(uu), k)), uu[:, :-k]] for k in range(1, lag + 1)) * lam / lag * 5; dG = dg + L; z = np.zeros((len(dG), 1)); G = np.where(np.isfinite(d["G"]), np.c_[z, np.cumsum(dG, 1)], np.nan); S = np.where(np.isfinite(d["S"]), np.c_[z, np.cumsum(b * dG + uu, 1)], np.nan); F, X, _e = V.feats(G, S); Y = V.outcome(G, d["R"]); res.setdefault((lag, lam), []).append((ts(V.residual(F, X[..., I5]), Y), ts(V.residual(F, X), Y)))
    for k, v in res.items(): v = np.array(v); print("lead spread over", k[0], "min, strength", k[1], "| mean t k5 m15 cells: remove 5 →", np.round(v[:, 0, :3].mean(), 2), "remove 9 →", np.round(v[:, 1, :3].mean(), 2), "| k15 m15:", np.round(v[:, 0, 9:12].mean(), 2), np.round(v[:, 1, 9:12].mean(), 2), "| mean max|t|", np.round(np.abs(v).max(2).mean(0), 2))
else:
    for s in ("silver", "EURUSD", "USDJPY"):
        d = V.load(ag if s == "silver" else fxfile(s), files); g0, u, b = V.base(d); print(s, "same-minute corr", round(float((g0 * (u + b * g0)).sum() / np.sqrt((g0 ** 2).sum() * ((u + b * g0) ** 2).sum())), 3)); res = {}
        for i in range(nw):
            for q, gap, extra in ((.3, 0, 0), (1., 0, 0), (1., 1, 0), (1., 1, .3)):
                G, S = V.fake(d, [q], np.random.default_rng([seed, i]), (g0, u, b))[0]
                if extra: w = rg.random(G.shape) < extra; G = np.where(w & np.isfinite(G), np.c_[G[:, :1], V.ff(G)[:, :-1]], G)
                F, X, _e = V.feats(G, S); res.setdefault((q, gap, extra), []).append(ts(V.residual(F, X), V.outcome(G, d["R"], gap)))
        for k, v in res.items(): v = np.array(v); print(f"  gold one minute late {k[0]:.0%}, extra random stale {k[2]:.0%}, gap {k[1]}: mean t k5 m15 {v[:, :3].mean():+.2f} · worlds with max|t| > 2.90 {np.mean(np.abs(v).max(1) > 2.90):.2f}, > 3.11 {np.mean(np.abs(v).max(1) > 3.11):.2f} (n {len(v)})")
