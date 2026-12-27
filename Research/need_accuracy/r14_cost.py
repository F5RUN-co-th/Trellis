# -*- coding: utf-8 -*-
"""r14_cost — คิดบนกระดาษ: ถ้าต้นทุนลดลง สัญญาณที่พบแล้วพอสำหรับทุน $100 ไหม · ไม่อ่านราคา ใช้เลขที่พิมพ์แล้วใน ma1_test.out
โอกาสล้างใน 5 ปี ไม่เกิน 2% ของไม้ขนาดคงที่ ไม่มี stop ไม้ไม่ขึ้นต่อกัน (สูตรเดียวกับเส้นรอดของใบ) · python r14_cost.py <ma1_test.out>"""
import math, re, sys
from statistics import NormalDist
PRICE, COST, CAP = 4132.477, .39, 100.; cdf = NormalDist().cdf
def ruin(m, s, k, c=CAP): return cdf((-c - m * k) / (s * k ** .5)) + math.exp(min(700, max(-700, -2 * c * m / s ** 2))) * cdf((-c + m * k) / (s * k ** .5))
def need(s, k, cost):                                              # g ก่อนต้นทุนที่ต้องได้ · ต้องเหลือกำไรด้วย ไม่ใช่แค่ไม่ล้าง
    a, b = 0., 2.
    for _ in range(60): q = (a + b) / 2; a, b = (q, b) if q * s <= cost or ruin(q * s - cost, s, k) > .02 else (a, q)
    return b
X = []
for l in open(sys.argv[1], encoding="utf-8"):
    m = re.match(r"(.*?) · (\d+) ไม้ · แกว่ง (\S+) bp · เส้นรอด (\S+) · จับได้ \S+ · g (\S+) \[(\S+), (\S+)\] p (\S+) ·", l)
    if m: X.append((m[1], int(m[2]), *map(float, m.groups()[2:])))
assert len(X) == 108
yr = lambda n: 7 if n.startswith("วิธี ค") else 8 if n.startswith(("วิธี", "ต้นไม้")) else 8.76
w = max(abs(need(x[2] * 1e-4 * PRICE, 5 * x[1] / yr(x[0]), COST) - x[3]) for x in X); print("เทียบเส้นของใบ 108 ช่อง ต่างสูงสุด %.4f" % w)
F = (1, .5, .25, 0); print("ต้นทุนต่อไม้:", " ".join(f"${COST*f:.2f}" for f in F))
hit = {f: [0, 0] for f in F}; T = []
for x in X:
    s, k = x[2] * 1e-4 * PRICE, 5 * x[1] / yr(x[0]); N = [need(s, k, COST * f) for f in F]; rule = x[0].startswith("ค "); g, up = (abs(x[4]), max(x[6], -x[5])) if rule else (x[4], x[6])
    for f, v in zip(F, N): hit[f][0] += g >= v; hit[f][1] += up >= v
    if x[7] <= .05: T.append([v / g for v in N])
    if x[7] <= .05: print(f"{x[0]} · แกว่ง ${s:.2f} · g {g:.3f} ขอบบน {up:.3f} · ต้องการ " + " ".join(f"{v:.3f}" for v in N))
print(f"แรงต้องเพิ่มกี่เท่า ({len(T)} ช่องที่ p ไม่เกิน .05):", " ".join("$%.2f → %.1f–%.1f" % (COST * f, min(c), max(c)) for f, c in zip(F, zip(*T))))
print("ช่องที่ค่ากลางถึง / ขอบบนถึง:", {f"${COST*f:.2f}": tuple(v) for f, v in hit.items()})
print("เส้นต่ำสุดเมื่อเลือกความแกว่งได้เอง (10,000 ไม้ใน 5 ปี):", " ".join("$%.2f → %.3f ที่แกว่ง $%.1f" % (COST * f, *min((need(s / 10, 10000, COST * f), s / 10) for s in range(10, 300))) for f in F[:3]))
