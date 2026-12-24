# -*- coding: utf-8 -*-
"""sd1_size_check — Claude ตรวจว่า p ของ SD-1 ในโลกที่ไม่มีอะไรให้ทำนายเอียงไหม · โลกจำลองเท่านั้น seed ใหม่ · สลับ 50 ครั้งต่อโลก จึงคาด p เฉลี่ย 26/51 และโอกาส p ≤ 0.05 = 2/51 ถ้าไม่เอียง · usage: sd1_size_check.py <Scripts> <out.npz> <seed> <worlds> | sum <npz…>"""
import sys, numpy as np
if sys.argv[1] == "sum":
    p = np.concatenate([np.load(f)["p"] for f in sys.argv[2:]]); n = len(p); a = (p <= .05).mean(); print(f"{n} โลก · p เฉลี่ย {p.mean():.4f} (คาด {26/51:.4f} se {p.std()/n**.5:.4f}) · p ≤ 0.05 พบ {a:.4f} (คาด {2/51:.4f} se {(2/51*49/51/n)**.5:.4f}) · p ≤ 0.10 พบ {(p <= .10).mean():.4f} (คาด {5/51:.4f})"); sys.exit()
sys.path.insert(0, sys.argv[1]); import sd1_short_daily as S
M, T = S.M, S.T; o = []
for w in range(int(sys.argv[4])): g = np.random.default_rng([int(sys.argv[3]), w]); A, s = M.fake(g, 9500, True); o.append(T.pval(M.null(A, s, g, 50), np.abs(M.observed(A, s)).max()))
np.savez(sys.argv[2], p=np.array(o))
