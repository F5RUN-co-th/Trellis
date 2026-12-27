#!/usr/bin/env python3
"""r19_fast — กำไรของสัญญาณเกิดเร็วแค่ไหน และถ้าออกเร็วขึ้น ต้นทุนสูงสุดที่ทุน $100 รับได้เป็นเท่าไร · ใช้เลขที่บันทึกแล้วของ IN-2 (2012–2020) ไม่เปิดราคา
แทน r19_life ซึ่งเทียบคนละโมเดล · เลขเข้าช้าเป็นสัญญาณชุดเดียวกัน ออกเวลาเดิม (in2_combo.py:118-124)
แรงลดครึ่งทุก h นาที: ส่วนที่เหลือเมื่อช้า d = (2^(−d/h) − 2^(−15/h)) ÷ (1 − 2^(−15/h)) · กำไรเมื่อถือ T = ทั้งหมด × (1 − 2^(−T/h)) · ความแกว่ง² โตตามเวลา
ต้นทุนที่รับได้: รอด = กำไร − 0.01956·σ² · กำไรถึงเป้า = กำไร − 132.5 ÷ ไม้ต่อปี · ต้องผ่านทั้งสอง
ข้อจำกัด: เลขเข้าช้าเลือกดูหลังเห็นผล ไม่มีช่วงความคลาดของ h · ขอบบนเปลี่ยนเฉพาะ g · ไม่มี stop · ถือว่าไม้ไม่ขึ้นต่อกัน"""
import re
from pathlib import Path
PRICE, K, LATE4 = 4132.477, 1.956 / 100, {"5": .16, "1": .20}      # LATE4 bp จาก CLAIM-0048 ใน LEDGER
rows = (Path(__file__).parent / "in2_test.out").read_text(encoding="utf-8").splitlines()
keep = lambda d, h: (.5 ** (d / h) - .5 ** (15 / h)) / (1 - .5 ** (15 / h))
for q in ("5", "1"):
    a = next(x for x in rows if x.startswith(f"ต้นไม้ ถือ 15 แรงสุด {q}%") and "แกว่ง" in x); b = next(x for x in rows if x.startswith(f"ต้นไม้ ถือ 15 แรงสุด {q}%") and "เข้าช้า" in x)
    n = int(re.search(r"· (\d+) ไม้", a)[1]) / 8; sd = float(re.search(r"แกว่ง ([\d.]+) bp", a)[1]); g, lo, hi = map(float, re.search(r" g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]", a).groups())
    l1, l2 = map(float, re.search(r"เข้าช้า 1 นาที g ([+-][\d.]+) 2 นาที ([+-][\d.]+)", b).groups()); obs = {1: l1 / g, 2: l2 / g, 4: LATE4[q] / (g * sd)}
    h = min((i / 20 for i in range(10, 1200)), key=lambda h: sum((keep(d, h) - v) ** 2 for d, v in obs.items()))
    print(f"แรงสุด {q}% · {n:.0f} ไม้ต่อปี · เหลือเมื่อช้า 1/2/4 นาที " + "/".join(f"{v:.2f}" for v in obs.values()) + f" · ครึ่งชีวิตที่เข้ากันที่สุด {h:.1f} นาที (ให้ " + "/".join(f"{keep(d, h):.2f}" for d in obs) + ")")
    for name, gg in (("ค่ากลาง", g), ("ขอบบน 95%", hi)):
        def cap(T): m = gg * sd * PRICE / 1e4 * (1 - .5 ** (T / h)) / (1 - .5 ** (15 / h)); s2 = (sd * PRICE / 1e4) ** 2 * T / 15; return m - K * s2, m - 132.5 / n, m, s2 ** .5
        T = max(range(1, 31), key=lambda T: cap(T)[0]); B = max(range(1, 31), key=lambda T: min(cap(T)[:2]))
        for tag, t in (("ถือ 15", 15), (f"รอดดีสุด ถือ {T}", T), (f"สองเกณฑ์ดีสุด ถือ {B}", B)): c = cap(t); print(f"  {name} · {tag}: กำไรก่อนต้นทุน ${c[2]:.2f} แกว่ง ${c[3]:.1f} · ต้นทุนรับได้ รอด ${c[0]:.2f} กำไรถึงเป้า ${c[1]:.2f} → สองเกณฑ์ ${min(c[:2]):.2f} (จริง $0.39)")
