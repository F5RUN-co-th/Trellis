#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""r9_ceiling — เพดานบนกระดาษของ ฉ1 จาก in1_test.out เท่านั้น (ไม่เปิดราคา) และตรวจตาราง r9_need ด้วย code แยก · usage: r9_ceiling.py IN1_TEST.out"""
import math, re, sys
from statistics import NormalDist as ND, mean, median
Z = ND(); PRICE, COST, YEAR, CRIT, YRS = 4132.477, .39, 132.5, 4.17, 9.0
def ruin(m, s, n): a = s * math.sqrt(n); return Z.cdf((-100 - m * n) / a) + math.exp(max(-700, -200 * m / s ** 2)) * Z.cdf((-100 + m * n) / a)
def live(s, n, bad=.02):
    a, b = 0., 2.
    for _ in range(70): c = (a + b) / 2; a, b = (a, c) if ruin(c * s, s, n) < bad else (c, b)
    return b + COST / s
def line(s, per): return max(live(s, 5 * per), YEAR / per / s)
def top(q): z = Z.inv_cdf(1 - q / 2); return 2 * Z.pdf(z) / q                     # E|z| เมื่อเลือกแรงสุด q
print("== 1. ตาราง r9_need คิดใหม่ · รอดอย่างเดียว / เส้น / กำไรสุทธิต่อปีที่เส้น $")
for s in (3, 4.5, 6, 8, 12, 18): print(f"{s:5}", *[f"{n}: {live(s, 5 * n):.3f}/{line(s, n):.3f}/${(line(s, n) * s - COST) * n:.0f}" for n in (50, 100, 250, 500, 1000, 5000)], sep="  ")
print("ถ้าไม้เกาะกลุ่ม (ความแปรปรวนรวมคูณ v) แกว่ง $6 250 ไม้: เส้นรอด", *[f"v{v} {live(6 * math.sqrt(v), 1250) * math.sqrt(v) - COST / 6 + COST / 6 if v == 1 else (live(6 * math.sqrt(v), 1250) - COST / 6 / math.sqrt(v)) * math.sqrt(v) + COST / 6:.3f}" for v in (1, 1.5, 2, 3)])
print("g เท่ากัน 0.205 แกว่ง $6: กำไรสุทธิต่อปี", *[f"{n} ไม้ ${(.205 * 6 - COST) * n:.0f}" for n in (100, 250, 1000)])
R = []
for l in open(sys.argv[1], encoding="utf-8"):
    m = re.match(r"(.+?) · (\d+) ไม้ · แกว่ง ([\d.]+) bp · เส้น ([\d.]+) · จับได้ [\d.]+ · g (\S+) \[(\S+), (\S+)\]", l)
    if m: tf, h = map(int, re.search(r"M(\d+) ถือ (\d+)", m[1]).groups()); R.append(dict(n=m[1], tf=tf, h=h, N=int(m[2]), s=float(m[3]) * PRICE / 1e4, g=float(m[5]), se=(float(m[7]) - float(m[6])) / 2 / CRIT))
C = (0, .05, .1, .2, .3, .5, .8); QS = (.05, .03, .01)
print("\n== 2. คะแนนเสียงเท่ากันของอินดิเคเตอร์แบบสถานะ (ฉ1) · g ที่กลุ่มแรงสุด = R × E|z| ภายใต้เส้นตรง · c = ความสัมพันธ์เฉลี่ยระหว่างสัญญาณ")
print("R = |ค่ากลาง g ตามตำรา| × √(K/(1+(K−1)c)) · ขอบบน = +2.87 se (12 กลุ่มเวลา) · คะแนนรวมหนึ่งชุดต่อกลุ่ม")
best = []
for tf in (5, 15, 60, 240):
    for h in (60, 120, 300):
        S = [r for r in R if r["tf"] == tf and r["h"] == h and r["n"].startswith("ค ") and "สถานะ" in r["n"] and r["N"] > .6 * max(x["N"] for x in R if x["tf"] == tf and x["h"] == h)]
        K = len(S); gb = mean(r["g"] for r in S); se = median(r["se"] for r in S); s = median(r["s"] for r in S); per = median(r["N"] for r in S) / YRS; t2 = mean((r["g"] / r["se"]) ** 2 for r in S); tau = math.sqrt(max(0, mean(r["g"] ** 2 for r in S) - mean(r["se"] ** 2 for r in S))); mx = max(S, key=lambda r: abs(r["g"]))
        print(f"M{tf} ถือ {h} · K {K} · ไม้/ปี {per:.0f} · g เฉลี่ยมีเครื่องหมาย {gb:+.4f} · se {se:.4f} · เฉลี่ย t² {t2:.2f} · ขนาดจริงหลังหักสัญญาณรบกวน {tau:.4f} · เด่นสุด {mx['g']:+.3f} {mx['n'][2:]}")
        for q in QS:
            L = line(s, per * q); f = top(q); out = []
            for c in C:
                k = math.sqrt(K / (1 + (K - 1) * c)); mid = abs(gb) * k * f; up = (abs(gb) * k + 2.87 * se) * f; eb = tau * k * f; raw = mean(sorted((abs(r["g"]) for r in S), reverse=True)[:10]) * math.sqrt(10 / (1 + 9 * c)) * f; alls = mean(abs(r["g"]) + CRIT * r["se"] for r in S) * k * f
                out.append(f"c{c}: {mid:.3f}/{up:.3f}/{eb:.3f}/{raw:.3f}/{alls:.2f}"); best.append((c, q, per * q, tf, h, L, mid, up, eb, raw, alls))
            print(f"   {q:.0%} = {per * q:.0f} ไม้/ปี เส้น {L:.3f} | " + " | ".join(out))
print("(กลาง / ขอบบนของคะแนนเสียงรวม / รู้ฝั่งแต่ละตัวถูกหมด หลังหักสัญญาณรบกวน / เลือก 10 ตัวเด่นหลังเห็นผลไม่หัก / ทุกตัวอยู่ขอบบนพร้อมกันและรู้ฝั่งถูกหมด)")
print("\n== 3. จำนวนกลุ่ม (12 เวลา × 3 สัดส่วน = 36) ที่ถึงเส้น · วงเล็บ = เฉพาะกลุ่มที่ได้ 50–500 ไม้ต่อปี")
for c in C: B = [b for b in best if b[0] == c]; print(f"c {c}: ", " · ".join(f"{w} {sum(b[i] >= b[5] for b in B)} ({sum(b[i] >= b[5] and 50 <= b[2] <= 500 for b in B)}/{sum(50 <= b[2] <= 500 for b in B)}) สูงสุด {max(b[i] / b[5] for b in B):.2f} เท่า" for i, w in ((6, "กลาง"), (7, "ขอบบน"), (8, "หักแล้ว"), (9, "เด่นไม่หัก"), (10, "ทุกตัวขอบบน"))))
print("\n== 4. ส่วน ข (เรียนน้ำหนักเอง 10% แรงสุด · ไม่ต้องรู้ความซ้ำ) ต่อเป็น 5/3/1% แบบเส้นตรง: กลาง และขอบบนพร้อมกัน เทียบเส้น")
for r in [r for r in R if r["n"][0] == "ข" and "แรงสุด" in r["n"]]:
    per = 10 * r["N"] / 8 ; o = []
    for q in QS: L = line(r["s"], per * q); f = top(q) / top(.1); o.append(f"{q:.0%} {r['g'] * f:+.3f}/{(r['g'] + CRIT * r['se']) * f:.3f} เส้น {L:.3f}{' ถึง' if (r['g'] + CRIT * r['se']) * f >= L else ''}")
    print(f"M{r['tf']} ถือ {r['h']}: " + " · ".join(o))
print("\n== 5. ถ้าความได้เปรียบมีเฉพาะตอนเห็นตรงกันสุด (ไม่เป็นเส้นตรง) และที่เหลือเป็นศูนย์")
for q in QS:
    L = .205; n9 = 5445 * 9 * q; print(f"กลุ่ม {q:.0%} ได้พอดีเส้น {L}: g ของทุกแท่งเหลือ {L * q:.4f} เทียบครึ่งช่วงของ IN-1 ราว 0.02 · ทดสอบกลุ่มนี้ตรงๆ H1 ถือ 60 ได้ {n9:.0f} ไม้ se {1 / math.sqrt(n9):.3f} = เส้นอยู่ที่ {L * math.sqrt(n9):.1f} se")
print("\n== 6. กลุ่มที่แรงอยู่แล้วใน IN-1 (ไม้น้อยกว่า 20% ของช่องเต็ม) จำนวนช่อง และ g ต่อเส้น มากสุด:", end=" ")
F = {(tf, h): max(x["N"] for x in R if x["tf"] == tf and x["h"] == h) for tf in (5, 15, 60, 240) for h in (60, 120, 300)}; E = [r for r in R if r["n"][0] == "ค" and r["N"] < .2 * F[r["tf"], r["h"]]]; print(len(E), f"{max(abs(r['g']) / line(r['s'], r['N'] / YRS) for r in E):.2f}", "· เฉลี่ย t²", f"{mean((r['g'] / r['se']) ** 2 for r in E):.2f}")
