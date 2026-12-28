#!/usr/bin/env python3
"""t3 j_need.py - flip.py again, but on the synthetic price worlds 1 2 3 (volatility clusters, day profile) instead of equal-size steps. What r is needed for the line?
Written before the run. The filter KNOWS r and H, learns the sign from past outcomes only; ranking A = |state guess x z| (as flip.py), B = the same x unit / last-hour volatility (strongest per unit of risk).
Lines for hold 15 min: g 0.193 at $0.39 and 0.171 at $0.28 (lines.py). r needed = where the mean g of the 5% strongest rows crosses the line. r = 0 must give about 0."""
import numpy as np, j_sim as S
DAY = 1440; HS = (2, 5, 10, 20, 40, 60); RS = (0., .03, .05, .07, .09, .12, .15, .20); G = {}
for w in (1, 2, 3):
    for seed in range(6):
        g0 = np.random.default_rng([30, w, seed]); t, P = S.world(g0, w); p = np.log(P[3]); o = np.log(P[0]); r1 = np.diff(p, prepend=p[0]); s2 = np.cumsum(np.r_[0., r1*r1]); d = t//DAY; i = np.flatnonzero((t % 15 == 14) & (np.arange(len(t)) > 3000)); i = i[i+16 < len(t)]; i = i[d[i+16] == d[i]]
        u = np.sqrt((s2[i+1]-s2[i+1-DAY])/DAY*15); q = np.sqrt((s2[i+1]-s2[i-59])/60*15); z = (p[i]-p[i-60])/u; z = np.clip(z/z.std(), -4, 4); y = o[i+16]-o[i+1]; sd = (y/u).std(); _, di = np.unique(d[i], return_inverse=True); n = di.max()+1; f = np.searchsorted(di, np.arange(n+1))
        for h in HS:
            k = min(np.log(2)/h, .5) if h > 2 else .5*np.log(2)
            for r in RS:
                st = np.where(np.cumsum(g0.random(n) < k) % 2, 1., -1.); v = y+r*st[di]*z*u*sd; inc = 2*max(r, .03)*np.clip(z*v/(q*sd), -9, 9); L = 0.; T = np.zeros(len(y))
                for j in range(n):
                    a, b = f[j], f[j+1]; m = 1/(1+np.exp(-L)); m = m*(1-k)+(1-m)*k; L = np.log(m/(1-m)); c = np.cumsum(inc[a:b]); T[a:b] = np.tanh((L+np.r_[0., c[:-1]])/2); L += c[-1]
                    L = np.clip(L, -30, 30)
                for nm, x in (("A", T*z), ("B", T*z*u/q)): e = np.abs(x) >= np.quantile(np.abs(x), .95); b = np.sign(x[e])*v[e]; G.setdefault((nm, h, r), []).append((w, b.mean()/np.sqrt((b*b).mean())))
print("ranking | half life | mean g at r =", RS, "| r needed for 0.193 / 0.171 | lowest world - highest world at r 0.09")
for nm in "AB":
    for h in HS:
        m = [np.mean([x for _, x in G[nm, h, r]]) for r in RS]; q = [np.mean([x for a, x in G[nm, h, .09] if a == w]) for w in (1, 2, 3)]; need = [f"{np.interp(l, m, RS):.3f}" if m[-1] > l else ">0.20" for l in (.193, .171)]; print(f"{nm} | {h} | " + " ".join(f"{x:+.3f}" for x in m) + f" | {need[0]} / {need[1]} | {min(q):.3f} - {max(q):.3f}")
