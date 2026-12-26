#!/usr/bin/env python3
"""r11_math — คณิตศาสตร์ของกำไรจากทางเดินราคา: เอกลักษณ์ + ความสัมพันธ์ที่ต้องมี + ที่ข้อมูล 2012–2020 จับได้ · เลขสุ่มและเลขที่บันทึกแล้วเท่านั้น ไม่เปิดราคา
สมมติความสัมพันธ์เส้นตรงและการกระจายปกติ · เส้นรอดจาก hold_lines.out (ราคาเดิม ต้นทุน $0.39 · 780 ไม้ใน 3 ปี)"""
import math
from statistics import NormalDist
import numpy as np
Z = NormalDist(); pick = lambda f: math.sqrt(2 / math.pi) if f == 1 else Z.pdf(Z.inv_cdf(1 - f / 2)) / (f / 2)
r = np.random.default_rng(1).standard_t(3, (2000, 1000)); S = r.cumsum(1); pre = np.c_[np.zeros(2000), S[:, :-1]]
print("เอกลักษณ์ กำไรตามเทรนด์ = (ระยะสุทธิ² − ผลรวมก้าว²)/2 · ต่างกันมากสุดใน 2,000 ทางเดิน:", f"{abs((pre * r).sum(1) - (S[:, -1] ** 2 - (r ** 2).sum(1)) / 2).max():.1e}")
a = np.random.default_rng(2).standard_normal((200000, 121)); x = a.copy()
for i in range(1, 121): x[:, i] = .02 * x[:, i - 1] + a[:, i]
p, q = x[:, 1:61].sum(1), x[:, 61:].sum(1); print("ตรวจสูตร corr(60 ก่อน, 60 ถัดไป) = VR(2q)/VR(q) − 1:", f"{np.corrcoef(p, q)[0, 1]:.4f} เทียบ {(p + q).var() / (2 * p.var()) - 1:.4f}")
D = 2317
for h, g in ((15, .191), (30, .183), (60, .214), (120, .271), (240, .360)):
    n = D * 16 * 60 // h; print(f"ถือ {h} นาที เส้นรอด g {g}: corr ที่ต้องมี เข้าทุกครั้ง {g / pick(1):.2f} · 10% แรงสุด {g / pick(.1):.3f} · 5% {g / pick(.05):.3f}", *(f"| แบ่ง {k} สภาพ จับได้ {(Z.inv_cdf(1 - .025 / k) + Z.inv_cdf(.8)) / math.sqrt(n / k):.3f}" for k in (1, 8, 24)))
for cap in (100, 250, 500, 1000):
    s = math.sqrt(.39 * cap / 1.956); print(f"ทุน ${cap}: แกว่งต่อไม้ที่ดีที่สุด ${s:.2f} · ความได้เปรียบต่ำสุดที่ต้องมี {2 * math.sqrt(1.956 * .39 / cap):.3f} (สูตร goal_system §4: 1.956·s/ทุน + ต้นทุน/s)")
