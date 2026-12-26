#!/usr/bin/env python3
"""r10_exit — เปลี่ยนวิธีออก เวลาถือ หรือถือสั้นลง ทำให้ช่องของ IN-1 ถึงเส้นรอดได้ไหม · อ่าน in1_test.out เท่านั้น ไม่เปิดราคา
usage: r10_exit.py <in1_test.out>"""
import math, re, sys
from statistics import NormalDist, median
sys.stdout.reconfigure(encoding="utf-8"); Z = NormalDist(); PRICE, YEAR, YRS = 4132.477, 132.5, 9.0


def ruin(m, s, n): a = s * math.sqrt(n); return Z.cdf((-100 - m * n) / a) + math.exp(max(-700., -200 * m / s ** 2)) * Z.cdf((-100 + m * n) / a)


def line(s, per, cost):
    a, b = 0., 3.
    for _ in range(40): c = (a + b) / 2; a, b = (a, c) if ruin(c * s, s, 5 * per) < .02 else (c, b)
    return max(b + cost / s, YEAR / per / s)


R = []
for l in open(sys.argv[1], encoding="utf-8"):
    m = re.match(r"(.+?) M(\d+) ถือ (\d+)(.*?) · (\d+) ไม้ · แกว่ง ([\d.]+) bp · เส้น ([\d.]+) .*? · g (\S+) \[(\S+), (\S+)\]", l)
    if m: g, lo, hi = map(float, m.group(8, 9, 10)); h = (hi - lo) / 2; e = abs(g) if m[1][0] == "ค" else g; R.append((l.split(" · ")[0], int(m[3]), int(m[5]) / (YRS if m[1][0] == "ค" else YRS - 1), float(m[6]) * PRICE / 1e4, e, max(e + h, 0), float(m[7])))
print("ช่อง", len(R)); assert len(R) == 2867
bad = max(abs(line(s, n, .39) - L) for _, _, n, s, _, _, L in R[::97]); print("ตรวจ: เส้นที่คิดเองต่างจาก in1_test.out มากสุด", round(bad, 3))
M = (.25, .5, 1, 1.5, 2, 3, 5, 10, 20)
for name, f in (("ต1 ความได้เปรียบต่อนาทีคงที่ ยืดหด 0.25–20 เท่า", None), ("ต3 ความได้เปรียบทั้งหมดอยู่ใน 15 นาทีแรก", 15), ("ต3 ความได้เปรียบทั้งหมดอยู่ใน 30 นาทีแรก", 30)):
    for cost in (.39, 0.):
        o = []
        for c, h, n, s, e, up, L in R:   # เส้นแปลงกลับเป็น g ของช่องเดิม
            q = min((line(s * math.sqrt(k), n, cost) / math.sqrt(k), k) for k in M) if f is None else (line(s * math.sqrt(f / h), n, cost) * math.sqrt(f / h), f / h)
            o.append((e / q[0], up / q[0], c, q[1], n, e, up, q[0]))
        o.sort(reverse=True); u = [x for x in o if x[1] >= 1]
        print(f"\n== {name} · ต้นทุน ${cost} · ค่ากลางถึงเส้น {sum(x[0] >= 1 for x in o)} · ขอบบนถึงเส้น {len(u)} จาก {len(o)}" + (f" (ไม้ต่อปีค่ากลาง {median(x[4] for x in u):.0f})" if u else ""))
        for x in o[:4]: print(f"   ใกล้สุดตามค่ากลาง {x[0]:.2f} เท่า ขอบบน {x[1]:.2f} · {x[2]} · ยืด {x[3]:.2f} · {x[4]:.0f} ไม้/ปี · g {x[5]:.3f} [{x[6]:.3f}] เส้น {x[7]:.3f}")
        v = [x for x in o if x[2][0] == "ข"]; print(f"   ต4 ส่วน ข: ค่ากลางถึง {sum(x[0] >= 1 for x in v)} · ขอบบนถึง {sum(x[1] >= 1 for x in v)} จาก {len(v)} · ขอบบนมากสุด {max(x[1] for x in v):.2f} เท่า")
s60 = median(s for _, h, _, s, *_ in R if h == 60)
print(f"\n== ต2 แกว่ง 60 นาที ${s60:.1f} (ค่ากลางของช่องถือ 60)")
for h in (300, 600, 1380, 2760, 6900):
    s = s60 * math.sqrt(h / 60); n = min(250, 250 * 1380 / h); g = line(s, n, .39); print(f"   ถือ {h / 60:.0f} ชม. แกว่ง ${s:.0f} · {n:.0f} ไม้/ปี · ต้องได้ g {g:.2f} = กำไรต่อความเสี่ยงต่อปี {g * math.sqrt(n):.1f}")
