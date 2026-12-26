#!/usr/bin/env python3
"""r10_capital — (1) ถือสั้น 15/30 นาทีโดยใช้ผลทุกเวลาถือของสัญญาณเดียวกันร่วมกัน (2) ทุนที่แต่ละแนวทางต้องใช้จึงรอด
ทุนที่ต้องใช้ = ทุนน้อยสุดที่ 0.01 lot ที่โอกาสล้างพอร์ตไม่เกิน 2% ใน 5 ปี ถ้ากำไรต่อไม้เท่าค่ากลางที่วัด · ค่ากลางของช่องที่เลือกหลังเห็นผลสูงเกินจริง
อ่าน in1_test.out และ db1_judge.out เท่านั้น ไม่เปิดราคา · usage: r10_capital.py <in1_test.out> <db1_judge.out>"""
import math, re, sys
from collections import defaultdict
from statistics import NormalDist, median
sys.stdout.reconfigure(encoding="utf-8"); Z = NormalDist(); PRICE, YEAR, COST = 4132.477, 132.5, .39


def ruin(m, s, n, C): a = s * math.sqrt(n); return Z.cdf((-C - m * n) / a) + math.exp(max(-700., -2 * C * m / s ** 2)) * Z.cdf((-C + m * n) / a)


def capital(m, s, per):
    """ทุนที่ต้องใช้ · กำไรสุทธิไม่เป็นบวก = ไม่มีทุนใดพอ (ทุนมากแค่ยืดเวลาแพ้)"""
    if m <= 0: return math.inf
    a, b = 0., 1e6
    for _ in range(60): c = (a + b) / 2; a, b = (c, b) if ruin(m, s, 5 * per, c) > .02 else (a, c)
    return b


def line(s, per):
    a, b = 0., 3.
    for _ in range(40): c = (a + b) / 2; a, b = (a, c) if ruin(c * s, s, 5 * per, 100) < .02 else (c, b)
    return max(b + COST / s, YEAR / per / s)


assert abs(capital(1.27, 8, 250) - 97) < 8 and capital(0, 1, 9) == math.inf and abs(ruin(.703, 6, 1250, 100) - .02) < .002
R, G = [], defaultdict(dict)
for l in open(sys.argv[1], encoding="utf-8"):
    m = re.match(r"(.+?) M(\d+) ถือ (\d+)(.*?) · (\d+) ไม้ · แกว่ง ([\d.]+) bp · .*? · g (\S+) \[(\S+), (\S+)\] p (\S+)", l)
    if m: g, lo, hi = map(float, m.group(7, 8, 9)); r = dict(k=l.split(" · ")[0], c=m[1][0], h=int(m[3]), n=int(m[5]) / (9 if m[1][0] == "ค" else 8), s=float(m[6]) * PRICE / 1e4, g=g, d=(hi - lo) / 2, p=float(m[10])); R.append(r); G[m[1], m[2], m[4]][r["h"]] = r
assert len(R) == 2867
print("== 1. ต3 แบบใช้ทุกเวลาถือร่วมกัน: ความได้เปรียบทั้งหมดอยู่ใน F นาทีแรก จำนวนไม้เพิ่มได้ 60/F เท่า ต้นทุน $0.39")
for F in (15, 30):
    o = []
    for k, H in G.items():
        if 60 not in H: continue
        b = H[60]; s = b["s"] * math.sqrt(F / 60); L = line(s, b["n"] * 60 / F) * s
        for side in ((1, -1) if b["c"] == "ค" else (1,)): o.append((side * b["g"] * b["s"] / L, min((side * r["g"] + r["d"]) * r["s"] for r in H.values()) / L, " ".join(k), side, b["n"], side * b["g"] * b["s"], L))
    o.sort(reverse=True); u = [x for x in o if x[1] >= 1]; print(f"F {F}: สัญญาณ×ฝั่ง {len(o)} · ค่ากลางถึงเส้น {sum(x[0] >= 1 for x in o)} · ขอบบนถึงเส้น {len(u)}" + (f" (ค่ากลางของไม้ต่อปี {median(x[4] for x in u):.0f} · มากกว่า 1,000 ไม้ต่อปี {sum(x[4] > 1000 for x in u)})" if u else ""))
    for x in o[:3]: print(f"   {x[2]} ฝั่ง {'ตำรา' if x[3] > 0 else 'สวน'} · {x[4]:.0f} ไม้/ปี · ก่อนต้นทุน ${x[5]:.2f} ต้องได้ ${x[6]:.2f} = {x[0]:.2f} เท่า ขอบบน {x[1]:.2f}")
print("\n== 2. ทุนที่ต้องใช้ ต้นทุน $0.39 ต่อไม้ ราคาทอง $4,132")
T = []
for r in R:
    e = abs(r["g"]) if r["c"] == "ค" else r["g"]; m = e * r["s"] - COST; T.append((capital(m, r["s"], r["n"]), m * r["n"], r, (e - r["d"]) * r["s"] - COST))
P = sorted((x for x in T if x[1] > 0), key=lambda x: x[0]); C = [x[0] for x in P]
print(f"IN-1: ค่ากลางกำไรหลังต้นทุนเป็นบวก {len(P)} จาก {len(T)} ช่อง · ทุนที่ต้องใช้ น้อยสุด ${C[0]:.0f} · ค่ากลาง ${median(C):.0f} · เฉลี่ย ${sum(C) / len(C):.0f} · ไม่เกิน $500: {sum(c <= 500 for c in C)} · ไม่เกิน $1,000: {sum(c <= 1000 for c in C)} · ขอบล่างหลังต้นทุนเป็นบวก {sum(x[3] > 0 for x in T)} ช่อง · p ไม่เกิน .05 ในกลุ่มนี้ {sum(x[2]['p'] <= .05 for x in P)}")
luck = sum((2 if r["c"] == "ค" else 1) * (1 - Z.cdf(COST / r["s"] / (r["d"] / 4.17))) for r in R); print(f"  ถ้าทุกช่องไม่มีความได้เปรียบเลย คาดว่าโชคให้ค่ากลางเป็นบวก {luck:.0f} ช่อง (ค่าวิกฤต 4.17 ของ IN-1)")
for name, q in (("ทุนน้อยสุด", P[:6]), ("กำไรต่อปีมากสุด", sorted(P, key=lambda x: -x[1])[:6])):
    print(" ", name)
    for c, y, r, lo in q: print(f"   {r['k']} · {'สวน' if r['g'] < 0 else 'ตาม'} · {r['n']:.0f} ไม้/ปี · สุทธิ ${y / r['n']:.2f}/ไม้ ${y:.0f}/ปี · ทุน ${c:.0f} · ต่อปี {y / c:.0%} · p {r['p']:.2f}")
print("  DB-1 สวนหลังทองวิ่งแรง")
for l in open(sys.argv[2], encoding="utf-8"):
    m = re.match(r"(.+?): เข้า (\d+) จาก \d+ · กำไร/ความแกว่ง (\S+) \(พร้อมกัน 95% (\S+) ถึง (\S+)\) · เส้น \S+ \(แกว่ง \$(\S+) ต้นทุน \$(\S+)\)", l)
    if m: s, k = float(m[6]), float(m[7]); n = int(m[2]) / 9; e = float(m[3]) * s - k; c = capital(e, s, n); print(f"   {m[1]} · {n:.0f} ไม้/ปี · สุทธิ ${e:.2f}/ไม้ ${e * n:.0f}/ปี · ทุน " + (f"${c:.0f} · ต่อปี {e * n / c:.0%}" if c < 1e6 else "ไม่มีทุนใดพอ"))
print("  v4 (LEDGER CLAIM-0009 · ask แล้ว +477.5 ใน 1,487 ไม้ 2012–2020 · แกว่ง $7.7 ต่อไม้ · หักต้นทุนแล้ว)")
for k, w in ((1, "ราคาปี 2012–2020"), (2.5, "ราคา 2.5 เท่า กำไรและความแกว่งโตตามราคา")):
    m, s, n = 477.5 / 1487 * k, 7.7 * k, 1487 / 9; c = capital(m, s, n); print(f"   {w} · {n:.0f} ไม้/ปี · สุทธิ ${m:.2f}/ไม้ ${m * n:.0f}/ปี · ทุน ${c:.0f} · ต่อปี {m * n / c:.0%} · โอกาสที่กำไรจริงไม่เป็นบวก 4.9% (askstop_v4.out)")
