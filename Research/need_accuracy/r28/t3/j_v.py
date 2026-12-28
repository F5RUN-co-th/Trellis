#!/usr/bin/env python3
"""t3 j_v.py - the printed-output statistic V again, with independent draws. In j_fit.py whole-day sign flips leave V unchanged, so its no-signal spread came from one value per world. Here every decision row gets its own random sign.
WRITTEN BEFORE THE RUN. Question: can V alone exclude r >= 0.09? Cut-off = the 2.5% point of V at r = 0.09, lowest over worlds 1-4 and H = 2, 10, 60. Usable if a no-J world falls below that cut-off in >= 90% of draws in every world.
Also reported at r = 0.05, 0.07, 0.12. V is the mean over eight cells of N x se^2 rebuilt from the 3-decimal interval. Gold is not read."""
import numpy as np, j_sim as S, sys
Z, Q, M = S.Z, S.Q, S.M; DAY = 1440; ND = 2313; NDR = 150; out = {}
for w in (1, 2, 3, 4):
    for seed in range(301, 306):
        g = np.random.default_rng([31, w, seed]); t, P = S.world(g, w); G = M.signals(t, P); dec, sig, (X, way, vol) = G; a, zc, r = Q.fills(t, P[0], dec, 15); u = vol*15**.5; k = np.maximum(np.searchsorted(t, dec)-1, 9000); p = np.log(P[3])
        ok = np.isfinite(r) & np.isfinite(u) & (u > 0) & (np.searchsorted(t, dec) > 27800); z = np.where(ok, (p[k]-p[k-60])/(vol*60**.5), 0.); z = np.clip(z/z[ok].std(), -4, 4); e = np.where(ok, z*u*(r[ok]/u[ok]).std(), 0.); y = np.where(ok, r, 0.)
        ud = np.unique(t//DAY); keep = np.sort(g.permutation(ud)[:ND]); ok &= np.isin(dec//DAY, keep); di = np.searchsorted(keep, dec//DAY).clip(0, ND-1); C = [n for n in sig if n.endswith("หน้าต่าง 60") and n[2] in "ABCF" and "20%" in n]; assert len(C) == 8; I = [np.flatnonzero(ok & (sig[n] != 0)) for n in C]
        for h, rr in [(0, 0.)]+[(h, x) for h in (2, 10, 60) for x in (.05, .07, .09, .12)]:
            for _ in range(NDR if h == 0 else 40):
                v = y*(g.integers(0, 2, len(y))*2-1)
                if h: st = np.where(np.cumsum(g.random(ND) < np.log(2)/h) % 2, 1., -1.); v = v+rr*st[di]*e
                q = []
                for n, i in zip(C, I): x = sig[n][i]*v[i]; N = len(i); s = np.sqrt((v[i]**2).mean()); m = x.mean()/s; b = 3.45*np.sqrt((np.bincount(di[i], x, ND)**2).sum())/N/s; q.append(N*((np.round(m+b, 3)-np.round(m-b, 3))/2/3.45)**2)
                out.setdefault((w, h, rr), []).append(np.mean(q))
        print(f"world {w} seed {seed} real-sign V", flush=True) if 0 else None
cut = min(np.quantile(out[w, h, .09], .025) for w in (1, 2, 3, 4) for h in (2, 10, 60)); print(f"cut-off that excludes r >= 0.09: V below {cut:.3f}")
for w in (1, 2, 3, 4):
    x = np.array(out[w, 0, 0.]); print(f"world {w} no J: mean {x.mean():.4f} sd {x.std():.4f} 95% point {np.quantile(x, .95):.3f} | falls below cut-off {np.mean(x < cut):.3f}")
    for h in (2, 10, 60): print(f"   H {h}: "+" | ".join(f"r {rr:.2f} mean {np.mean(out[w, h, rr]):.3f} 2.5% point {np.quantile(out[w, h, rr], .025):.3f} below cut-off {np.mean(np.array(out[w, h, rr]) < cut):.3f}" for rr in (.05, .07, .09, .12)))
