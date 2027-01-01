"""The moving stop of the two programs on made-up prices whose spread is often wider than the stop (MB-414; such bars are too rare in the other made-up worlds).
usage (in r29): python ../r29_second/wide_cmp.py [folder of the second program]     exit 0 = every trade the same and the case was met often"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [sys.argv[1] if len(sys.argv) > 1 else HERE, os.getcwd()]
import blind as B, market, trades as T
B.PRICE = market.PRICE; same = n = wide = hit = 0
for seed in range(4):
    g = np.random.default_rng(seed); N = 45000; t = np.arange(N, dtype=np.int64) + B.ymin(2015) + 14 * 1440; c = 1500 * np.exp(np.cumsum(g.normal(0, 1e-4, N))); o = np.r_[1500., c[:-1]] * np.exp(g.normal(0, 5e-5, N)); w = np.abs(g.normal(0, 1e-4, (2, N)))
    P = np.stack([o, np.maximum(o, c) * (1 + w[0]), np.minimum(o, c) * (1 - w[1]), c]); sp = np.where(g.random(N) < .2, g.uniform(5, 30, N), 1.) * 10; h = np.full(24, .36); D = T.Desk(t, P, sp, h); M = B.Market(t, P, sp, h, B.load_slip("slip.csv"))
    sig = np.sort(g.choice(np.arange(32000, N - 300), 800, replace=False)); hold = g.choice([3, 5, 15, 60], 800); i, j, why = D.open(t[sig], t[sig] + hold); assert (why == 0).all(); d = T.distance(D.v[i], hold)
    for s in (1, -1):
        r = B.simulate(M, "trail", None, np.full(800, s), t[sig], t[sig], t[sig] + hold, hold); gross, net, low, x, st = D.both(i, j, "trail", True, None, None, hold)[s]
        ok = r["ok"] & (r["x"] == x) & ((r["why"] > 0) == (np.asarray(st) > 0)) & (np.abs(r["gross"] - gross) < 1e-6) & (np.abs(r["n39"] - net) < 1e-6); q = (D.hf[x] / market.PRICE > d) & (np.asarray(st) > 0) & (np.abs(gross) > 0); same += ok.sum(); n += len(ok); wide += (D.hf[i] / market.PRICE > d).sum(); hit += q.sum()
print("trades", n, "the same", same, "| half spread at entry wider than the stop", wide, "| stopped out in such a bar", hit, "|", "WIDE PASS" if same == n and hit > 100 else "WIDE FAIL"); sys.exit(not (same == n and hit > 100))
