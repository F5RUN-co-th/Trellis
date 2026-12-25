# -*- coding: utf-8 -*-
"""bd1_gate_scale — แปลงด่านความไวของ BD-1 (เท่าของความผันผวนรายวันต่อครั้ง) เป็นกำไรต่อความเสี่ยงต่อปีโดยประมาณ
อ่านจำนวนวันแรงจากผลดิบของ BD-1 เท่านั้น ไม่อ่านราคา ไม่คำนวณผลใหม่ · สูตร = ด่าน / sqrt(H) * sqrt(วันแรงต่อปี)
ข้อสมมติ: ไม่คิดการถือซ้อน · ความผันผวนวันที่ถือ = 1 เท่า · 252 วันต่อปี · usage: bd1_gate_scale.py <bd1_test_result_1af37e3.txt>"""
import math, re, sys
sys.stdout.reconfigure(encoding="utf-8")
DAYS, OIL0, GATE = 9350, 1770, {1: .15, 5: .35}          # DAYS = วันตัดสิน (bd1_gates_draft3.out) · OIL0 = วันตัดสินที่น้ำมันยังไม่มีข้อมูล (start ของ mx1_macro_trend.load)
rows = re.findall(r"^(\S+) ถือ (\d) วัน: (\d+) วันแรง", open(sys.argv[1], encoding="utf-8").read(), re.M); assert len(rows) == 10, len(rows)
out = []
for m, h, n in rows:
    H, n = int(h), int(n); y = (DAYS - (OIL0 if m == "น้ำมัน" else 0)) / 252; s = GATE[H] / math.sqrt(H) * math.sqrt(n / y); out.append(s)
    print(f"{m} ถือ {H} วัน: {n} วันแรง · {n / y:.1f} ครั้งต่อปี · ด่าน {GATE[H]} เท่าต่อครั้ง = ราว {s:.2f} ต่อปี")
print(f"ช่วง {min(out):.2f} ถึง {max(out):.2f} ต่อปี (ประมาณ)")
