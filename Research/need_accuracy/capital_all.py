#!/usr/bin/env python3
"""capital_all — ทุนที่ต้องมีจึงรอด (0.01 lot · โอกาสล้างใน 5 ปีไม่เกิน 2%) ของผลเก่าทุกช่องที่มีเลขพอ สรุปต่อเรื่อง · ไม่เปิดราคา อ่านเฉพาะผลที่บันทึกแล้ว
เป้า $100 ไม่เปลี่ยน · ตารางนี้ตอบว่าผลที่เห็นต้องใช้ทุนเท่าไร ไม่ใช่หลักฐานว่ามีกำไร
สมมติ: ราคาทอง $4,132 · กำไรและความแกว่งโตตามราคา (2.95 เท่าของปี 2012–2020) · ไม้ไม่ขึ้นต่อกัน · ฝั่งที่เลือกหลังเห็นผล (*) ทำให้ดีเกินจริง
ความกว้าง: 0040–0042 และ 0047 = ขอบ 95% พร้อมกันทุกช่องของใบ · เรื่องอื่น = ขอบรายช่อง
โชคล้วน: ให้ผลจริงเป็นศูนย์ สุ่มตามความคลาดเคลื่อนของแต่ละช่อง 200 ครั้ง (ช่องไม่ขึ้นต่อกัน = ค่าประมาณ)
usage: python -X utf8 Research/need_accuracy/capital_all.py Research/need_accuracy/in1_test.out"""
import csv, math, re, statistics as st, sys
import numpy as np
from r3_lib import CELLS, F, PICK, W, lines
from r10_capital_fn import PRICE, capital
UP, R1, CRIT, C = PRICE / 1400, 47., 3.1, {}                                # R1 = 1R เป็นดอลลาร์ที่ราคา $4,132 (SE) · CRIT = ค่าวิกฤตพร้อมกันโดยประมาณ ใช้แปลงขอบเป็น se เท่านั้น


def add(k, m, se, half, s, n, pick, net=0.): C.setdefault(k, []).append((abs(m) if pick else m, se, half, s, n, pick, net))   # ดอลลาร์ต่อไม้ก่อนต้นทุน · net = ต้นทุนที่หักไปแล้ว


NAME = {"0024": "0024 ตัวแปรราคาทีละตัว*", "0025": "0025 คู่ของตัวแปรราคา*", "0029": "0029 คู่ แยกช่วงวัน*", "0033": "0033 ค่าเงิน ถือถึงสิ้นวัน*", "0036": "0036 สภาพตลาด*", "0038": "0038 สามเงื่อนไข (10 จาก 968 ช่องที่มีเลข)*", "0039": "0039 เงิน ถือถึงสิ้นวัน*", "0040": "0040 เงินนำทอง 15–60 นาที*", "0041": "0041 ค่าเงินนำทอง 15–60 นาที*", "0042": "0042 ค่าเงินและเงิน ช่วงโตเกียว*"}
for k, v in CELLS.items():
    for r in v: q = W[r["w"]]; s = q["s"] * UP; add(NAME[k], r["c"] * PICK[.1] * s, r["se"] * PICK[.1] * s, 1.96 * r["se"] * PICK[.1] * s, s, q["n"] * .1 / 9, True)
n = 0
for fn, k in (("fl1_test_result_8ff6353.txt", "0041"), ("lg1_test_result_3744abe.txt", "0040"), ("tk1_test_result_6498f67.txt", "0042")):
    for l in lines(F + fn):
        m = re.search(r"10% แรงสุด (\d+): ([+-][\d.]+) ± ([\d.]+) R", l)
        if m: n += 1; N, x, y = int(m[1]), float(m[2]) * R1, float(m[3]) * R1; add(NAME[k], x, y / CRIT, y, y / CRIT * math.sqrt(N), N / 9, True)
assert n == 66, n
GRP = {"ก": "0047 ลำดับแท่งขึ้นลง 1–6 แท่ง", "ข": "0047 ถ่วงน้ำหนัก 64 แท่ง"}; n = 0
for l in open(sys.argv[1], encoding="utf-8"):
    m = re.match(r"([กขค]) (.*?) · (\d+) ไม้ · แกว่ง ([\d.]+) bp .*?จับได้ ([\d.]+) · g (\S+) \[(\S+), (\S+)\] p", l)
    if m:
        n += 1; g, lo, hi = map(float, m.group(6, 7, 8)); s = float(m[4]) * PRICE / 1e4; half = (hi - lo) / 2; se = (float(m[5]) - half) / .8416; a = m[1] == "ค"
        add(GRP.get(m[1]) or ("0047 รูปแท่งเทียน*" if m[2].startswith("C ") else "0047 อินดิเคเตอร์ทีละตัว*"), g * s, max(se, half / 5) * s, half * s, s, int(m[3]) / (9 if a else 8), a)
assert n == 2867, n
p = [float(x["pnl"]) for x in csv.DictReader(l for l in open("Research/h0/h0_day_facts_2012_2020.csv", encoding="utf-8-sig") if l[0] != "#") if x["traded"] == "1" and x["pnl"]]
s = st.pstdev(p) * UP; e = s / math.sqrt(len(p)); add("v4 (หลังต้นทุนเดิมแล้ว)", st.mean(p) * UP, e, 1.96 * e, s, len(p) / 9, False, 9.)


def best(v, x, cost):                                                       # → (ทุน, กำไรต่อปี) ของช่องที่ใช้ทุนน้อยสุด, จำนวนช่องที่บวก
    q = [(capital(m - (0 if c[6] else cost), c[3], c[4]), (m - (0 if c[6] else cost)) * c[4]) for m, c in zip(x, v)]; q = sorted(z for z in q if z[1] > 0); return (q[0] if q else (math.inf, 0.)), len(q)


usd = lambda x: "ไม่มีทุนใดพอ" if x == math.inf else f"${x:,.0f}"; rng = np.random.default_rng(1)
print("| เรื่อง | ช่อง | ช่องที่บวกหลังต้นทุน $0.39 | ทุนต่ำสุดที่รอด (ผลที่เห็น) | กำไรต่อปีของช่องนั้น | ถ้าเป็นโชคล้วน: ทุนต่ำสุด | ช่องที่ขอบล่างยังบวก | ต้นทุน $0.28: ทุนต่ำสุด | ถ้าผลจริงอยู่ที่ขอบบน |\n|---|---|---|---|---|---|---|---|---|")
for k, v in sorted(C.items()):
    x = [c[0] for c in v]; (a, y), pos = best(v, x, .39); lo = sum(c[0] - c[2] - (0 if c[6] else .39) > 0 for c in v); z = []
    for _ in range(200): d = rng.standard_normal(len(v)) * [c[1] for c in v]; z.append(best(v, [abs(i) if c[5] else i for i, c in zip(d, v)], .39)[0][0])
    print(f"| {k} | {len(v)} | {pos} | {usd(a)} | {'–' if a == math.inf else f'${y:,.0f}'} | {usd(sorted(z)[100])} | {lo} | {usd(best(v, x, .28)[0][0])} | {usd(best(v, [c[0] + c[2] for c in v], .39)[0][0])} |")
