#!/usr/bin/env python3
"""r10_exit_sim — ราคาสุ่มที่ฝังความได้เปรียบตามสถานะของอินดิเคเตอร์: วิธีออกเปลี่ยน กำไร ÷ ความแปรปรวน ต่อนาทีไหม · ไม่เปิดราคาทอง
หน่วย: ความแกว่งต่อก้าว = 1 · ฝังกำไร MU ต่อก้าวเมื่อถือตามสถานะ · ค่าที่คาด = MU ทุกวิธีออก · ชุด "ออกแล้วสถานะไม่กลับ" ใช้สถานะที่คงอยู่ตลอดไม้"""
import sys
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); MU, N, T = .02, 40000, 1200; rng = np.random.default_rng(20261226)
flip = rng.random((N, T)) < 1 / 200; st = np.where(np.cumsum(flip, 1) % 2 == 0, 1., -1.)          # สถานะกลับทิศเฉลี่ยทุก 200 ก้าว
x = np.cumsum(MU * st + rng.normal(size=(N, T)), 1); top = np.maximum.accumulate(np.maximum(x, 0), 1)


def first(c): return np.where(c.any(1), c.argmax(1), T - 1)


gone = np.c_[flip[:, 1:], np.zeros((N, 1), bool)]                                              # สถานะก้าวถัดไปกลับ = ออกตอนจบก้าวนี้
E = {"ครบ 60 ก้าว": np.full(N, 59), "ครบ 300 ก้าว": np.full(N, 299), "สถานะกลับ": first(gone), "trail 15": first(top - x >= 15), "stop 15 เป้า 30": first((x <= -15) | (x >= 30)),
     "stop 15 ปล่อยวิ่งจนสถานะกลับ": first(gone | (x <= -15)), "trail 15 หรือสถานะกลับ": first(gone | (top - x >= 15))}
live = first(gone); ok = True
for k, j in E.items():
    j = np.minimum(j, live); g = x[np.arange(N), j]; n = j + 1; r = g.sum() / n.sum(); se = np.std(g - MU * n) * np.sqrt(N) / n.sum(); z = (r - MU) / se; v = np.mean((g - MU * n) ** 2) / n.mean(); ok &= abs(z) <= 3
    print(f"{k}: ถือเฉลี่ย {n.mean():.0f} · กำไรต่อไม้ {g.mean():+.2f} · กำไรต่อก้าว {r:.4f} (คาด {MU}) z {z:+.1f} · ความแปรปรวนต่อก้าว {v:.3f}")
print("ผ่าน" if ok else "ไม่ผ่าน"); sys.exit(not ok)
