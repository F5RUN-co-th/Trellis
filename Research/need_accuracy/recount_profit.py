"""นับช่องที่ "ปิด" ใน IN-1, IN-2, MA-1 ใหม่ด้วยกำไรหลังต้นทุน แทนเส้นรอดของทุน $100 · อ่านผลที่เปิดแล้วเท่านั้น ไม่เปิดราคา
ไม่มีกำไร = ขอบบนของทั้งทางตามและทางสวนไม่เกินต้นทุน $0.28 · กำไรแน่ = ขอบล่างเกิน $0.39 · เลขในไฟล์ปัดสามตำแหน่ง ช่องที่อยู่ติดเส้นอาจสลับฝั่ง"""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__)); PRICE = 4132.477; HI, LO = .39 / PRICE * 1e4, .28 / PRICE * 1e4; T = [0] * 4
for n in ("in1", "in2", "ma1"):
    q = [[float(x) for x in m.groups()] for l in open(os.path.join(HERE, n + "_test.out"), encoding="utf-8") if "ปิด" in l and (m := re.search(r"แกว่ง ([\d.]+) bp.*? g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]", l))]
    no, yes = sum(s * h <= LO and -s * o <= LO for s, g, o, h in q), sum(s * o > HI or -s * h > HI for s, g, o, h in q); r = [len(q), no, yes, len(q) - no - yes]; T = [x + y for x, y in zip(T, r)]; print(n, "ปิด %d · ไม่มีกำไรทั้งสองทิศ %d · กำไรแน่ %d · ยังบอกไม่ได้ %d" % tuple(r))
print("รวม", "ปิด %d · ไม่มีกำไรทั้งสองทิศ %d · กำไรแน่ %d · ยังบอกไม่ได้ %d" % tuple(T))
