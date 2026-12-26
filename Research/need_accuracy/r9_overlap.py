#!/usr/bin/env python3
"""r9_overlap — อินดิเคเตอร์แบบสถานะซ้ำกันแค่ไหน วัดบนราคาสุ่มเท่านั้น ไม่เปิดราคาทอง · usage: r9_overlap.py <โฟลเดอร์ Scripts ที่มี in1_path.py>
c = ค่าเฉลี่ยความสัมพันธ์ทุกคู่ ฝั่งตามตำรา คงเครื่องหมาย (ใช้ตัดสิน) · |c| และ c หลังกลับฝั่งให้เข้ากันมากสุด = รายงาน"""
import sys
import numpy as np
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import in1_path as Q
from in1_ind import signals
for seed in (1, 2):
    t, P = Q.world(np.random.default_rng(9000 + seed), 900)
    for m in Q.TFS:
        end, o, h, l, c, v = Q.bars(t, P, m); s = signals(o, h, l, c, v, end); X = np.array([x[1500 if m < 240 else 400:] for n, x in s.items() if n.endswith("สถานะ")], float)
        X = X[(X != 0).mean(1) > .6]; R = np.corrcoef(X); k = len(R); u = np.triu_indices(k, 1); g = np.sign(np.linalg.eigh(R)[1][:, -1]); A = R * np.outer(g, g)
        print(f"โลก {seed} M{m} · กติกา {k} · แท่ง {X.shape[1]} · c {R[u].mean():+.3f} · |c| {np.abs(R[u]).mean():.3f} · กลับฝั่งให้เข้ากัน {A[u].mean():+.3f} · กติกาที่กลับ {int(min((g > 0).sum(), (g < 0).sum()))}", flush=True)
