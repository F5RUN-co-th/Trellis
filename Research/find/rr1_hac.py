# -*- coding: utf-8 -*-
"""rr1_hac — ตรวจความทนทานของ CLAIM-0035 (RR-1) เมื่อตัวหารของ t รวมสหสัมพันธ์ของคะแนน 5 วัน (Bartlett) ทั้งค่าจริงและ null · post-hoc ไม่เปลี่ยนคำตัดสินที่ลงทะเบียน
usage: rr1_hac.py <Scripts> <ข้อมูล RR-1> <seed> <จำนวน>"""
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, rr1_real_era as X
M, T = X.M, X.T; _y, R, _k, low = X.load(sys.argv[2]); g = np.random.default_rng(int(sys.argv[3])); n = int(sys.argv[4]); E, m = X.center(R); vol = T.vols(E[0]); K = 5
def two(A):
    Z, y = X.parts(A, vol); u, e = X.clear(Z, low[T.days(A.shape[-1])], y); q = u * e; v = (q ** 2).sum(-1); h = v + 2 * sum((1 - k / (K + 1)) * (q[..., k:] * q[..., :-k]).sum(-1) for k in range(1, K + 1)); return np.stack([q.sum(-1) / np.sqrt(v), q.sum(-1) / np.sqrt(h)])
t = two(R); N = np.concatenate([two(M.flip(E, m, g, 50)) for _ in range(n // 50)], -1); print(f"RR-1 ด้านเดียว: t เดิม {float(t[0]):+.3f} p {T.pval(N[0], t[0]):.4f} · t รวมสหสัมพันธ์ {float(t[1]):+.3f} p {T.pval(N[1], t[1]):.4f} · สลับ {N.shape[-1]} ครั้ง seed {sys.argv[3]}")
