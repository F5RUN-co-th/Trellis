"""How often could a moving stop (row 235) be narrower than half the spread? Every possible decision minute of 2011-2020, both programs' case of reviewer item MB-414. Uses spread and volatility only; prints counts, no price, no profit.
usage (in r29, R29_PRICE set): python ../r29_second/wide_count.py <folder or file of the M1 bars>   1 Jan 2027: 0 of 695,622 at all three prices, widest 0.553 of the stop at entry and 0.576 in any minute held (the first version divided by the gold price of the minute and not by PRICE: 6, 3, 22)"""
import os, sys
import numpy as np
sys.path[:0] = [os.getcwd(), os.path.join(os.getcwd(), "..", "..", "..", "Scripts")]
import sig_in1, sig_bars, trades as T, market, real
t, P, V, sp = real.K.load(sys.argv[1]); del V; hours = np.array([float(r.split(",")[1]) for r in open("../db1_cost.csv").read().split()[1:]]); keep = T.Paths; T.Paths = lambda t, P, hf: None; D = T.Desk(t, P, sp, hours); w = type("W", (), dict(t=t, cap=sig_bars.Cap(t))); print("bars", len(w.t), "price", market.PRICE, "frames", sig_in1.Q.TFS, flush=True)
g = np.unique(np.concatenate([np.unique((w.t // m + 1) * m) for m in sig_in1.Q.TFS])); g = g[w.cap.open(g)]; z = w.cap.next(g); i, j, why = D.open(g, z); k = why == 0; i, j, z = i[k], j[k], z[k]; d = T.distance(D.v[i], z - D.t[i]); r = D.hf / market.PRICE
e = r[i]; top = np.full(len(i), 0.); M = [r]
while 2 << (len(M) - 1) < 2000: a = M[-1]; h = 1 << (len(M) - 1); M.append(np.maximum(a, np.r_[a[h:], np.zeros(h)]))
n = j - i; q = np.floor(np.log2(np.maximum(n, 1))).astype(int); top = np.array([0.] * len(i))
for b in np.unique(q): s = q == b; top[s] = np.maximum(M[b][i[s]], M[b][j[s] - (1 << b)])
y = (D.t[i] // 1440 / 365.25 + 1970).astype(int)
print("possible entries", len(i)); print("half spread at entry >= stop distance:", int((e >= d).sum()), "| widest half spread / stop distance at entry:", round(float((e / d).max()), 3))
print("half spread of any minute held >= first stop distance:", int((top >= d).sum()), "| widest:", round(float((top / d).max()), 3)); print("by year, entry:", {int(v): int(((e >= d) & (y == v)).sum()) for v in np.unique(y)}); print("minutes from entry to planned exit of those:", np.percentile((z - D.t[i])[e >= d], [0, 50, 100]).tolist() if (e >= d).any() else "-")
