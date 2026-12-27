#!/usr/bin/env python3
"""capital_all — ทุนที่ต้องมีจึงรอด (0.01 lot · โอกาสล้างใน 5 ปีไม่เกิน 2%) ของผลเก่าทุกช่องที่มีเลขพอ สรุปต่อเรื่อง · ไม่เปิดราคา อ่านเฉพาะผลที่บันทึกแล้ว
เป้า $100 ไม่เปลี่ยน · ตารางนี้ตอบว่าผลที่เห็นต้องใช้ทุนเท่าไร ไม่ใช่หลักฐานว่ามีกำไร
สมมติ: ราคาทอง $4,132 · กำไรและความแกว่งโตตามราคา (2.95 เท่าของปี 2012–2020) · ไม้ไม่ขึ้นต่อกัน · ฝั่งที่เลือกหลังเห็นผล (*) ทำให้ดีเกินจริง
ความกว้าง: 0040–0042 และ 0047–0049 = ขอบ 95% พร้อมกันทุกช่องของใบ · เรื่องอื่น = ขอบรายช่อง
โชคล้วน: ให้ผลจริงเป็นศูนย์ สุ่มตามความคลาดเคลื่อนของแต่ละช่อง 200 ครั้ง · 0038 เก็บเลขไว้ 10 จาก 968 ช่อง จึงเทียบโชคไม่ได้ · ถือว่าช่องไม่ขึ้นต่อกัน จึงเป็นตัวเทียบคร่าวๆ
usage: python -X utf8 Research/need_accuracy/capital_all.py Research/need_accuracy/in1_test.out"""
import csv, math, re, statistics as st, sys
import numpy as np
from r3_lib import CELLS, F, PICK, W, lines
from r10_capital_fn import PRICE, capital
UP, C, TRIED = PRICE / 1400, {}, {"0038": 968}; R1 = .318 / .0185 * UP; DAY = .0114 * PRICE          # R1 = 1R ที่ราคา $4,132 (de1_step0_e6af5d1.out:11) · DAY = ความแกว่งวันละ 1.14% (สมมติ)


def add(k, m, se, half, s, n, pick, net=0.): C.setdefault(k, []).append((abs(m) if pick else m, se, half, s, n, pick, net))   # ดอลลาร์ต่อไม้ก่อนต้นทุน · net = ต้นทุนที่หักไปแล้ว


NAME = {"0024": "0024 ตัวแปรราคาทีละตัว*", "0025": "0025 คู่ของตัวแปรราคา*", "0029": "0029 คู่ แยกช่วงวัน*", "0033": "0033 ค่าเงิน ถือถึงสิ้นวัน*", "0036": "0036 สภาพตลาด*", "0038": "0038 สามเงื่อนไข (10 จาก 968 ช่องที่มีเลข)*", "0039": "0039 เงิน ถือถึงสิ้นวัน*", "0040": "0040 เงินนำทอง 15–60 นาที*", "0041": "0041 ค่าเงินนำทอง 15–60 นาที*", "0042": "0042 ค่าเงินและเงิน ช่วงโตเกียว*"}
for k, v in CELLS.items():
    for r in v: q = W[r["w"]]; s = q["s"] * UP; add(NAME[k], r["c"] * PICK[.1] * s, r["se"] * PICK[.1] * s, 1.96 * r["se"] * PICK[.1] * s, s, q["n"] * .1 / 9, True)
n = 0
for fn, k in (("fl1_test_result_8ff6353.txt", "0041"), ("lg1_test_result_3744abe.txt", "0040"), ("tk1_test_result_6498f67.txt", "0042")):
    L = lines(F + fn); crit = float(re.search(r"เกณฑ์ ([\d.]+)", L[0])[1])                                 # ค่าวิกฤตพร้อมกันของ corr ในใบนั้น ใช้แปลงขอบเป็น se (ประมาณ)
    for l in L:
        m = re.search(r"10% แรงสุด (\d+): ([+-][\d.]+) ± ([\d.]+) R", l)
        if m: n += 1; N, x, y = int(m[1]), float(m[2]) * R1, float(m[3]) * R1; add(NAME[k], x, y / crit, y, y / crit * math.sqrt(N), N / 9, True)
assert n == 66, n
GRP = {"ก": "0047 ลำดับแท่งขึ้นลง 1–6 แท่ง", "ข": "0047 ถ่วงน้ำหนัก 64 แท่ง"}; n = 0
for l in open(sys.argv[1], encoding="utf-8"):
    m = re.match(r"([กขค]) (.*?) · (\d+) ไม้ · แกว่ง ([\d.]+) bp .*?จับได้ ([\d.]+) · g (\S+) \[(\S+), (\S+)\] p", l)
    if m:
        n += 1; g, lo, hi = map(float, m.group(6, 7, 8)); s = float(m[4]) * PRICE / 1e4; half = (hi - lo) / 2; se = (float(m[5]) - half) / .8416; a = m[1] == "ค"
        add(GRP.get(m[1]) or ("0047 รูปแท่งเทียน*" if m[2].startswith("C ") else "0047 อินดิเคเตอร์ทีละตัว*"), g * s, max(se, half / 5) * s, half * s, s, int(m[3]) / (9 if a else 8), a)
assert n == 2867, n; n = 0
for fn, k in (("in2_test.out", "0048 อินดิเคเตอร์รวมด้วยต้นไม้หรือเส้นตรง"), ("ma1_test.out", "0049 ราคาวิ่งมาอย่างไร")):                                                      # ขอบพร้อมกันทุกช่องของใบเหมือน 0047 · ทิศมาจากแบบที่เรียนจากปีก่อนหน้า (8 ปี) = ไม่กลับฝั่ง · "ค" ของ 0049 กลับฝั่งได้ (9 ปี)
    for l in open("Research/need_accuracy/" + fn, encoding="utf-8"):
        m = re.match(r"(.*?) · (\d+) ไม้ · แกว่ง ([\d.]+) bp .*?จับได้ ([\d.]+) · g (\S+) \[(\S+), (\S+)\] p", l)
        if m: n += 1; g, lo, hi = map(float, m.group(5, 6, 7)); s = float(m[3]) * PRICE / 1e4; half = (hi - lo) / 2; a = m[1].startswith("ค "); add(k + (" (กติกาเดี่ยว)*" if a else " (แบบที่เรียนจากปีก่อน)" if "0049" in k else ""), g * s, max((float(m[4]) - half) / .8416, half / 5) * s, half * s, s, int(m[2]) / (9 if a else 8), a)
assert n == 120, n
p = [float(x["pnl"]) for x in csv.DictReader(l for l in open("Research/h0/h0_day_facts_2012_2020.csv", encoding="utf-8-sig") if l[0] != "#") if x["traded"] == "1" and x["pnl"]]
N, s = len(p), st.pstdev(p) * UP; assert "แก้ stop +477.5 · 1487 ไม้" in open("Research/find/askstop_ruin.out", encoding="utf-8").read() and N == 1487                                                                        # v4 หลังแก้ stop · ต้นทุนเดิม: spread สองเท่าลดกำไร 477.5 → −22.4 (askstop_v4.out:8) = $0.336 ต่อไม้ ยังไม่รวม slippage จึงใช้ $0.34 และ $0.39
for c in (.34, .39): add(f"v4 หลังแก้ stop (ต้นทุนเดิมราว ${c})‡", (477.5 / N + c) * UP, s / math.sqrt(N), 1.96 * s / math.sqrt(N), s, N / 9, False)
for m, tv, k in ((.0037, 3.54, "0026 สวนหลังยืนยันการกลับตัว"), (.0178, 2.25, "0027 เลขกลม ถือ 2 ชั่วโมง"), (.0183, 1.44, "0027 เลขกลม ถือถึงสิ้นวัน")):   # LEDGER observed
    n = 2528 if "0027" in k else 40000; e = m / tv * R1; add(k, m * R1, e, 1.96 * e, e * math.sqrt(n), n / 9, False)                                              # 0026 จำนวนไม้ไม่กระทบ เพราะสุทธิติดลบ
n = 0
for l in lines(F + "bd1_test_result_1af37e3.txt"):
    m = re.match(r"(.*?) ถือ (\d) วัน: (\d+) วันแรง · t (\S+) .*? · (\S+) · (\S+) ถึง (\S+)", l)
    if m: n += 1; x, k = float(m[5]) * DAY, int(m[3]); e = abs(x / float(m[4])); add("0045 หลังวันแรง ถือ 1–5 วัน*†", x, e, (float(m[7]) - float(m[6])) / 2 * DAY, e * math.sqrt(k), k / (30 if "น้ำมัน" in m[1] else 37), True)
assert n == 10, n; n = 0
for l in open("Research/need_accuracy/db1_judge.out", encoding="utf-8"):
    m = re.match(r"(.+?): เข้า (\d+) จาก \d+ · กำไร/ความแกว่ง (\S+) \(พร้อมกัน 95% (\S+) ถึง (\S+)\) · เส้น \S+ \(แกว่ง \$(\S+) ต้นทุน", l)
    if m: n += 1; w = float(m[6]); half = (float(m[5]) - float(m[4])) / 2; add("0046 สวนหลังทองวิ่งแรง", float(m[3]) * w, w / math.sqrt(int(m[2])), half * w, w, int(m[2]) / 9, False)
assert n == 9, n


def caps(v, x, cost): return [(capital(m - cost, c[3], c[4]), (m - cost) * c[4], c[4]) for m, c in zip(x, v) if m > cost]


usd = lambda x: "ไม่มีทุนใดพอ" if x == math.inf else f"${x:,.0f}"; rng = np.random.default_rng(1); B = 200
band = lambda z: f"{usd(sorted(z)[B // 20])}–{usd(sorted(z)[B - 1 - B // 20])}"; mean = lambda q: st.mean(z[0] for z in q) if q else math.inf; low = lambda q: min(q)[0] if q else math.inf
print("""ตารางนี้บอกว่า "ถ้าผลที่เห็นเป็นจริง ต้องมีทุนเท่าไรจึงไม่ล้างใน 5 ปี" (โอกาสล้างไม่เกิน 2% · 0.01 lot · ราคาทอง $4,132) ไม่ได้บอกว่ามีกำไร
ยังไม่มีเรื่องใดพิสูจน์ได้ว่ามีกำไรจริง การเติมทุนไม่เปลี่ยนระบบที่ขาดทุนให้เป็นกำไร · เป้า $100 ไม่เปลี่ยน
ทุนเฉลี่ยและทุนกลางคิดเฉพาะช่องที่ค่ากลางบวกหลังต้นทุน · ทุนต่ำอาจเกิดจากเทรดน้อยครั้ง ให้ดูกำไรต่อปีและคอลัมน์โชคคู่กัน · ถ้าอยู่ในช่วงของโชค = ตารางนี้แยกจากโชคไม่ได้ · ตารางไม่แทนผลทดสอบของแต่ละใบ
* เลือกฝั่งหลังเห็นผล ตัวเลขดีเกินจริง · † ถือข้ามคืน ความแกว่งวันละ 1.14% เป็นค่าสมมติ · ยังไม่รวมราคาทะลุ stop · 0024–0039 ใช้สูตรเส้นตรง ไม่ได้วัดกลุ่ม 10% แรงสุดโดยตรง
‡ v4: กฎเลือกบนข้อมูลชุดเดียวกัน (CLAIM-0009) · กำไรทั้งหมดมาจากฝั่งขาย ไม่รวมปี 2013 และ 2020 เหลือ +$21.5 จาก +$477.5 จึงยังไม่ใช่หลักฐานว่ามีกำไร
ขอบ 95%: 0040–0042, 0045–0049 = พร้อมกันทุกช่องของใบ · เรื่องอื่น = รายช่อง
""")
print("| เรื่อง | ช่องที่บวก/มีเลข | **ทุนเฉลี่ย** | ทุนกลาง | ทุนเฉลี่ยถ้าเป็นโชคล้วน (5–95%) | ทุนต่ำสุด (ไม้ต่อปี · กำไรต่อปี) | ทุนต่ำสุดถ้าเป็นโชคล้วน (5–95%) | ทุนเฉลี่ยที่ต้นทุน $0.28 | ช่องที่ขอบล่าง 95% บวก: เห็น / คาดจากโชค | ทุนต่ำสุดถ้าผลจริงอยู่ที่ขอบบน |\n|---|---|---|---|---|---|---|---|---|---|")
for k, v in sorted(C.items()):
    x = [c[0] for c in v]; q = caps(v, x, .39); lo = sum(c[0] - c[2] > .39 for c in v); n = TRIED.get(k[:4], len(v)); e = np.array([c[1] for c in v]); Z = []
    for _ in range(B): d = rng.standard_normal(len(v)) * e; d = [abs(i) if c[5] else i for i, c in zip(d, v)]; y = caps(v, d, .39); Z.append((mean(y), low(y), sum(i - c[2] > .39 for i, c in zip(d, v))))
    a = min(q) if q else None; one = len(v) == 1
    print(f"| {k} | {len(q)}/{len(v)}{f' (ลอง {n})' if n > len(v) else ''} | **{usd(mean(q))}** | {usd(st.median(z[0] for z in q)) if q else '–'} | {'–' if one else 'เทียบไม่ได้ · ใบเอง p 0.156 = ไม่พบ' if n > len(v) else band([z[0] for z in Z])} | " + (f"{usd(a[0])} ({a[2]:.0f} · ${a[1]:,.0f})" if a else "–") + f" | {'–' if one or n > len(v) else band([z[1] for z in Z])} | {usd(mean(caps(v, x, .28)))} | {lo} / {'–' if n > len(v) else format(np.mean([z[2] for z in Z]), '.1f')} | {usd(low(caps(v, [c[0] + c[2] for c in v], .39)))} |")
print("""
**คิดไม่ได้หรือไม่ใส่:** 0003 stop ผิดฝั่งและนับเป้าผิด ต้องแก้ก่อน · 0005 ติดลบก่อนคิดทุน (−0.093R) · 0028 ไม่ใช่คำถามกำไร · 0035, 0037, 0043, 0044 ขาดกำไรและความแกว่งต่อไม้เป็นดอลลาร์
**0030–0032 (ถือทุกวันข้ามคืน ข้อมูลตั้งแต่ 1979 ไม่เทียบกับไม้ในวัน):** """ + " · ".join(f"{k} ราว {usd(capital(r / math.sqrt(252) * DAY, DAY, 252))}" for k, r in (("0030 แนวโน้มทอง", .08), ("0031 แนวโน้มดอลลาร์", .26))) + " ที่กำไรต่อความเสี่ยงหลังต้นทุนสมมติ 0.03% · 0032 ไม่พบผล จึงไม่คิด")
