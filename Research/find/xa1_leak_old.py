# -*- coding: utf-8 -*-
"""xa1_leak_old — ด่านการรั่วของ XA-1 จับวิธีหักทองแบบเดิม (ประวัติทั้งหมด) ได้ไหม · ผลสลับทั้งวันทุกครั้ง ไม่แตะผลจริง
usage: xa1_leak_old.py <โฟลเดอร์ Scripts> <fx.npz> <de1 npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); import numpy as np, xa1_fx as M
sys.stdout.reconfigure(encoding="utf-8"); D, N2 = M.D, M.N2; new = M.rest
for name, f in (("ประวัติทั้งหมด (เดิม)", M.N1.rest), ("250 วัน (ใหม่)", new)):
    M.rest = f; X, A, Y = M.prepare(sys.argv[2], sys.argv[3:]); g = np.random.default_rng(4); c = np.quantile(D.null(N2.parts(A, Y)[0], g, 20000), .95); print(f"{name}: พบผิด {M.leak(A, D.trail(X['X']), Y, c, g, 1500):.4f} จาก 1500 ครั้ง (เพดานของด่าน 0.0569)", flush=True)
