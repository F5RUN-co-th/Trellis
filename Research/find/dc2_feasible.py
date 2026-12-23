# -*- coding: utf-8 -*-
"""D/2ชม ของ EV-1 บนข้อมูลใหม่: ต้องมีกี่วันจึงไวพอ และ spread ตอนเข้าแบบค่าเฉลี่ยของแท่งเลื่อน t เท่าไร
ผลสลับเครื่องหมายทั้งวันเสมอ แล้วใส่ขนาดที่รู้ค่า · ขนาดที่เห็นบน SEARCH 0.0037 R/ไม้ มาจาก CLAIM-0026 · usage: dc2_feasible.py <ev1 npz>"""
import sys
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
A = dict(np.load(sys.argv[1])); m = A["kind"] == 4; n = len(A["date"]); j, w, R = A["j"][m], A["w"][m], A["R"][m]; P = A["two"][m]; T = np.bincount(j, w * (P[:, 0] - P[:, 1]) / R, n); N = np.bincount(j, minlength=n); g = np.random.default_rng(20270303)
yr = np.array([str(np.datetime64(int(d), "D"))[:4] for d in A["date"]]); print("เหตุการณ์ต่อวันรายปี: " + " · ".join(f"{y} {N[yr == y].mean():.1f}" for y in np.unique(yr)), "· วันที่มีเหตุการณ์", (N > 0).mean().round(3))
print("วัน | ขนาด R/ไม้ | พบด้านเดียว 5% | 2.5%")
for L in (1000, 1150, 1300, 1500, 1700, 1900):
    for mu in (0, .0018, .0028, .0037):
        h = np.zeros(2)
        for _ in range(20): s = g.integers(0, n - L + 1); a = T[s:s + L]; S = (g.integers(0, 2, (1000, L)) * 2. - 1) * a - 2 * mu * N[s:s + L]; t = S.sum(1) / np.sqrt((S ** 2).sum(1)); h += [(t < -1.645).mean() / 20, (t < -1.96).mean() / 20]
        print(L, mu, f"{h[0]:.3f} {h[1]:.3f}")
d = 2 * w * 0; sp, avg = A["sp"][m], A["avg"][m]; q = np.bincount(j, w * (avg - sp) * .01 / R, n); print(f"spread ตอนเข้า: tick แรก {sp.mean():.2f} เฉลี่ยของแท่ง {avg.mean():.2f} (point) · ใช้ค่าเฉลี่ยแทนเลื่อน t ราว {-q.sum() / np.sqrt((T ** 2).sum()):+.3f}")
