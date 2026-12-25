# -*- coding: utf-8 -*-
"""sd1_scale — หลังเห็นผล: ใส่ผล 0.6 และ 0.8 ต่อปีบนผลสลับเครื่องหมาย แล้ววัดว่าออกมาเท่าไรในหน่วยของช่วง 95% ที่ `test` ของ SD-1 พิมพ์ (หลังหักตัวควบคุม)
usage: sd1_scale.py <Scripts> <ข้อมูล MX-1> <seed> <จำนวน>   · ไม่คำนวณค่าของข้อมูลจริง"""
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, sd1_short_daily as S
_y, R, start, _k = S.M.load(sys.argv[2]); E, m = S.M.center(R, start); vol = S.T.vols(E[0]); g = np.random.default_rng(int(sys.argv[3])); n = int(sys.argv[4]) // 50
def unit(q): return q.sum(-1) / np.sqrt((q ** 2).sum(-1)) * S.q252 / np.sqrt(q.shape[-1])
for a, nm in enumerate(S.NAME):
    o = []
    for s in S.SR: x = np.concatenate([unit(S.scores(S.inject(S.M.flip(E, m, g, 50), vol, start, a, s / S.q252), vol, start)[a]) for _ in range(n)]); o.append(f"ใส่ {s} ได้เฉลี่ย {x.mean():.3f} (se {x.std() / len(x) ** .5:.3f})")
    print(f"{nm}: " + " · ".join(o), flush=True)
