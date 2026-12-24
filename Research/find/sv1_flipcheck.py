# -*- coding: utf-8 -*-
"""sv1_flipcheck — อัตราพบผิดของเส้นทาง test() ของ SV-1 (parts → tstat → null → pval) บนผลที่สลับเครื่องหมายทั้งวัน · ไม่พิมพ์ค่าใดของผลจริง
เหตุ: ซ้อมครั้งเดียว seed 99111 ได้ p 0.020 · เกณฑ์ตั้งก่อนรัน: พบ ≤ 5% + สอง se จาก 1,000 ครั้ง (0.0638) รวมสองชุด seed · เกิน = หยุด ไม่ freeze
usage: sv1_flipcheck.py <โฟลเดอร์ Scripts> <seed> <ครั้ง> <ag.npz> <de1 npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, sv1_silver as V
M = V.M; D, N2 = M.D, M.N2; seed, n = int(sys.argv[2]), int(sys.argv[3]); X, A, Y = M.prepare(sys.argv[4], sys.argv[5:]); g = np.random.default_rng(seed); p = []
for _ in range(n):
    s = g.integers(0, 2, len(Y)) * 2. - 1; T, _n = N2.parts(A, Y * s.reshape((-1,) + (1,) * (Y.ndim - 1))); p.append(D.pval(D.null(T, g, 4000), D.tstat(T)).min())
p = np.array(p); print(f"seed {seed} · {n} ครั้ง · p ≤ 0.05: {(p <= .05).sum()} ({(p <= .05).mean():.4f}) · p ≤ 0.02: {(p <= .02).mean():.4f} · p เฉลี่ย {p.mean():.3f}")
