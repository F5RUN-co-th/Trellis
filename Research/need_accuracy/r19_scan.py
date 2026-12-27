#!/usr/bin/env python3
"""r19_scan — ช่องทองที่เคยเปิดแล้ว มีช่องใดกำไรก่อนต้นทุนต่อไม้มากพอ ถ้าออกได้ทันทีที่กำไรเกิดครบโดยไม่แบกความแกว่งเลย · ใช้ผลที่บันทึกแล้ว 2012–2020 ไม่เปิดราคา
เงื่อนไขที่จำนวนไม้เท่าเดิม: |g| × แกว่ง × ราคา ต้องเกิน ต้นทุน $0.39 + 132.5 ÷ ไม้ต่อปี · ถ้าออกเร็วแล้วเข้าได้บ่อยขึ้น เส้นลดลงเข้าใกล้ $0.39 จึงพิมพ์จำนวนไม้ที่ต้องได้และเส้นรอดที่เวลาถือเดิมคู่กัน (ฑ6.201 N1)
ไม่ครอบ: กำไรที่เกิดแล้วคืนก่อนเวลาออกเดิม (กำไรที่วัดได้จะน้อยกว่าที่ออกทัน) · ช่องผ่านที่ไม่มีนัยสำคัญ (p เกิน .05 หลังแก้การลองทุกช่องในใบ) ไม่ใช่สัญญาณ ห้ามใช้เป็นเหตุเปิดซ้ำ"""
import re
from pathlib import Path
D = Path(__file__).parent; PAT = re.compile(r"^(.*?) · (\d+) ไม้ · แกว่ง ([\d.]+) bp .*? g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\] p ([\d.]+)")
for f, yr in (("in1_test.out", 9), ("in2_test.out", 8), ("ma1_test.out", 9)):      # วิธี ข วัด 8 ปี วิธี ค สูตร 7 ปี แก้ในวงใน
    L = [m.groups() for m in map(PAT.match, (D / f).read_text(encoding="utf-8").splitlines()) if m]; hit = []
    for name, n, sd, g, lo, hi, p in L:
        n, sd, g, p, top = int(n) / (8 if name.startswith("วิธี ข") else 7 if name.startswith("วิธี ค") else yr), float(sd) * .4132477, abs(float(g)), float(p), max(abs(float(lo)), abs(float(hi))); need = .39 + 132.5 / n
        hit.append((p <= .05, g * sd >= need, top * sd >= need, p, name, n, g * sd, top * sd, need, .39 + .01956 * sd * sd))
    sig = [h for h in hit if h[0]]
    print(f"{f}: {len(hit)} ช่อง · มีนัยสำคัญ {len(sig)} · ค่ากลางถึง: มีนัยสำคัญ {sum(h[1] for h in sig)} ไม่มีนัยสำคัญ {sum(h[1] for h in hit) - sum(h[1] for h in sig)} · ขอบบนถึงในช่องที่มีนัยสำคัญ {sum(h[2] for h in sig)}")
    for h in sorted(sig, key=lambda h: h[8] - h[6])[:6]: print(f"  {h[4][:60]} · p {h[3]:.4f} · {h[5]:.0f} ไม้/ปี · กำไรก่อนต้นทุน ${h[6]:.2f} ขอบบน ${h[7]:.2f} ต้องได้ ${h[8]:.2f}" + (f" · ผ่านเส้นกำไรถ้าไม้เกิน {132.5 / (h[6] - .39):.0f} ต่อปี" if h[6] > .395 else "") + f" · เส้นรอดที่เวลาถือเดิม ${h[9]:.2f}")
    for h in sorted((h for h in hit if not h[0] and h[1]), key=lambda h: h[3])[:4]: print(f"  (ไม่ใช่สัญญาณ) {h[4][:60]} · p {h[3]:.3f} · ${h[6]:.2f} ต้องได้ ${h[8]:.2f}")
