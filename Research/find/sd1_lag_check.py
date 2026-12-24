# -*- coding: utf-8 -*-
"""sd1_lag_check — Claude วัดอัตราพบผิดของ SD-1 เมื่อทองสัมพันธ์กับวันก่อน +0.1 / -0.1 · ผลสลับเครื่องหมายเท่านั้น · usage: sd1_lag_check.py <Scripts> <ข้อมูล MX-1> <seed> <out.npz>   แล้ว   sd1_lag_check.py sum <npz…>"""
import sys
if sys.argv[1] == "sum":
    import numpy as np
    z = [np.load(f) for f in sys.argv[2:]]; A, P, Q = [np.concatenate([x[k] for x in z]) for k in "apq"]; c = np.quantile(A, .95); print(len(A), "cut", round(c, 3), "+0.1", (P > c).mean().round(4), "-0.1", (Q > c).mean().round(4), "se", round((.055 * .945 * 2 / len(A)) ** .5, 4)); sys.exit()
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, sd1_short_daily as S
M, T = S.M, S.T; _y, R, st, _k = M.load(sys.argv[2]); E, m = M.center(R, st); vol = T.vols(E[0]); g = np.random.default_rng(int(sys.argv[3])); n = 4000
def run(r): return np.concatenate([np.abs(S.stats(S.lag1(B, m, r) if r else B, vol, st)).max(-1) for B in (M.flip(E, m, g, 50) for _ in range(n // 50))])
np.savez(sys.argv[4], a=run(0.), p=run(.1), q=run(-.1))
