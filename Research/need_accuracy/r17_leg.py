#!/usr/bin/env python3
"""r17_leg — ใช้ขาเดียวหรือสองขา ทองถึงเส้นของทุน $100 ไหม ที่จำนวนไม้ของงานและจำนวนไม้ที่นิยามนั้นเข้าจริง · อ่าน r17_link.out เท่านั้น ไม่เปิดราคา"""
import os, re
from r17_yen import lines
HERE = os.path.dirname(os.path.abspath(__file__)); T = open(os.path.join(HERE, "r17_link.out"), encoding="utf-8").read(); BEST = dict(re.findall(r"ขา (.) (\d\.\d+)", T.splitlines()[0])); PAPER = {"ก": 65, "ข": 113}; R = {}
for k, a, b, l, r, lo, s, n in re.findall(r"^(\S+) (\d+)–(\d+) ขา (.): ρ (\S+) \[(\S+), \S+\].*?\$(\S+) · (\d+) วัน", T, re.M): R.setdefault((k, int(a), int(b)), {})[l] = (abs(float(r)), abs(float(lo)), float(s), int(n))
assert len(R) == 6 and all(len(v) == 2 for v in R.values())
for legs in ("ก", "ข", "กข"):
    for (k, a, b), L in R.items():
        for name, n in (("ไม้ตามงาน", {l: PAPER[l] / 3 for l in legs}), ("ไม้จริง", {l: L[l][3] / (b - a + 1) for l in legs})):
            N = sum(n.values()); s = (sum(n[l] * L[l][2] ** 2 for l in legs) / N) ** .5; g = [sum(n[l] * float(BEST[l]) * L[l][i] * L[l][2] for l in legs) / N / s for i in (0, 1)]; x, y = lines(s, N); w = "ค่ากลางถึงเส้น" if g[0] >= max(x, y) else "อย่างมากถึงเส้น" if g[1] >= max(x, y) else "ต่ำกว่าเส้น"
            print(f"ขา {legs} · {k} {a}–{b} · {name} {N:.1f}/ปี: ค่ากลาง {g[0]:.3f} อย่างมาก {g[1]:.3f} · เส้นรอด {x:.3f} เส้นกำไร {y:.3f} · {w}")
