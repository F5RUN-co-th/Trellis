#!/usr/bin/env python3
"""r9_need — ต้องได้เปรียบเท่าไรต่อไม้ ตามความแกว่งต่อไม้และจำนวนไม้ต่อปี ที่ทุน $100 0.01 lot ต้นทุน $0.39 (สูตร ไม่ใช้ราคา)"""
import contextlib, io, math, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, "."); sys.stdout.reconfigure(encoding="utf-8")
with contextlib.redirect_stdout(io.StringIO()):
    from paper_bcp import need_n
    from r7_lines import COST, YEAR
N = (50, 100, 250, 500, 1000, 5000)
print("เส้น g = max(รอด 5 ปี, กำไรก่อนต้นทุนปีละ $%s) · วงเล็บ = กำไรต่อความเสี่ยงต่อปีก่อนต้นทุน g·√ไม้ต่อปี · แถว = แกว่ง $ ต่อไม้" % YEAR)
print("แกว่ง", *[f"{n:>13}" for n in N])
for s in (3, 4.5, 6, 8, 12, 18):
    v = [max(need_n(s, n * 5, COST), YEAR / (n * s)) for n in N]; print(f"{s:5}", *[f"{x:6.3f} ({x * math.sqrt(n):4.1f})" for x, n in zip(v, N)])
