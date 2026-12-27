#!/usr/bin/env python3
"""r14_compare — เทียบ r และค่ากลาง r8 ของตัวหลักกับตัวคำนวณซ้ำ ตามกติกา r14_plan.md §4 (อ่านไฟล์ผลที่เปิดแล้วอย่างเดียว ไม่วัดใหม่)
usage: r14_compare.py <โฟลเดอร์ผลจริง>"""
import os, sys
import numpy as np
import r14_curve as M, r14_recheck as K

folder = sys.argv[1]; N = np.load(os.path.join(folder, "curve15.npz"))
S = M.stats({(a, b, float(c), int(d)): N[k] for k in N.files for a, b, c, d in [k.split("|")]})
z = np.load(os.path.join(folder, "rows15.npz")); Z = {k: z[k] for k in z.files}; top = max(int(Z[n + "|week"].max()) for n in K.PAIR) + 1; bad = 0
for s in M.SIZE:
    r, pool = K.measure(Z, s, np.ones(top, int)); d = [abs(r[i] - S[s]["r"][p][0]) for i, (p, _) in enumerate(K.PARTS)] + [abs(pool - S[s]["pool"][0])]; e = abs(K.fit8(r) - S[s]["far"][0])
    ok = max(d) <= 1e-6 and e <= 6e-4; bad += not ok; print(f"{'PASS' if ok else 'FAIL'} {s}: r ห้าจุดต่างสูงสุด {max(d):.1e} (เกณฑ์ 1e-06) · ค่ากลาง r8 ต่าง {e:.1e} (เกณฑ์ 6e-04)")
sys.exit(bool(bad))
