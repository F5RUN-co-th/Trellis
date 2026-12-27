#!/usr/bin/env python3
"""r19_life — สัญญาณที่วัดได้จริงอยู่ได้นานแค่ไหน คิดจาก g ที่บันทึกใน in2_test.out (2012–2020) ไม่เปิดราคา
ถ้าแรงต่อ 15 นาที r15 มีครึ่งชีวิต h แล้วถือ n ช่อง ต้องได้ r = r15 × (1−φ^n)/(1−φ) ÷ √n · เทียบกับขอบบน 95% ที่วัดได้ (g ÷ 2.34 ที่ 5% แรงสุด)
ข้อจำกัด: แต่ละเวลาถือเป็นคนละโมเดล และ r15 เองมีความไม่แน่นอน จึงแสดงทั้งค่ากลางและขอบล่าง · แรงที่รวมเยนเทียบไม่ได้ เพราะที่วัดไว้เป็นทองอย่างเดียว"""
import re
from pathlib import Path
from statistics import NormalDist
N = NormalDist(); top = N.pdf(N.inv_cdf(.975)) * 2 / .05; R = {}
for x in (Path(__file__).parent / "in2_test.out").read_text(encoding="utf-8").splitlines():
    m = re.match(r"(ต้นไม้|เส้นตรง) ถือ (\d+) แรงสุด 5% .*? g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]", x)
    if m: R[m[1], int(m[2])] = [float(v) / top for v in m.groups()[2:]]
assert len(R) == 6, R
for k, v in R.items(): print(f"{k[0]} ถือ {k[1]}: r {v[0]:+.4f} [{v[1]:+.4f}, {v[2]:+.4f}]")
for kind in ("ต้นไม้", "เส้นตรง"):
    for name, r in (("ค่ากลาง", R[kind, 15][0]), ("ขอบล่าง", R[kind, 15][1])):
        if r <= 0: print(f"{kind} {name}: r15 {r:+.4f} ไม่บวก คิดต่อไม่ได้"); continue
        for h in (15, 30, 60, 120, 240):
            f = .5 ** (15 / h); out = [(n * 15, r * (1 - f ** n) / (1 - f) / n ** .5) for n in (4, 20)]
            print(f"{kind} {name} r15 {r:.4f} ครึ่งชีวิต {h}: " + " · ".join(f"ถือ {t} ต้องได้ {v:.4f} ({'ขัดกับที่วัด' if v > R[kind, t][2] else 'เข้ากันได้'})" for t, v in out))
