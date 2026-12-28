"""นับช่องที่ "ปิด" ใน IN-1, IN-2, MA-1 ใหม่ด้วยกำไรหลังต้นทุน แทนเส้นรอดของทุน $100 · อ่านผลที่เปิดแล้วเท่านั้น ไม่เปิดราคา
ไม่มีกำไร = ขอบบนของทั้งทางตามและทางสวนไม่เกินต้นทุน $0.28 · กำไรแน่ = ขอบล่างเกิน $0.39 · เลขในไฟล์ปัดสามตำแหน่ง ช่องที่อยู่ติดเส้นอาจสลับฝั่ง"""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__)); PRICE = 4132.477; HI, LO = .39 / PRICE * 1e4, .28 / PRICE * 1e4; T = [0] * 4
for n in ("in1", "in2", "ma1"):
    q = [[float(x) for x in m.groups()] for l in open(os.path.join(HERE, n + "_test.out"), encoding="utf-8") if "ปิด" in l and (m := re.search(r"แกว่ง ([\d.]+) bp.*? g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]", l))]
    no, yes = sum(s * h <= LO and -s * o <= LO for s, g, o, h in q), sum(s * o > HI or -s * h > HI for s, g, o, h in q); r = [len(q), no, yes, len(q) - no - yes]; T = [x + y for x, y in zip(T, r)]; print(n, "ปิด %d · ไม่มีกำไรทั้งสองทิศ %d · กำไรแน่ %d · ยังบอกไม่ได้ %d" % tuple(r))
# DB-1: g ของไฟล์เป็นทางสวน หน่วยความแกว่งเป็น $ · นับครบเก้าช่องรวมช่องที่ใบเขียนว่ายังบอกไม่ได้
q = [[float(x) for x in m.groups()] for l in open(os.path.join(HERE, "db1_judge.out"), encoding="utf-8") if (m := re.search(r"95% ([+-][\d.]+) ถึง ([+-][\d.]+)\).*?แกว่ง \$([\d.]+) ต้นทุน", l))]; assert len(q) == 9
no, yes = sum(s * h <= .28 and -s * o <= .28 for o, h, s in q), sum(s * o > .39 or -s * h > .39 for o, h, s in q); print("db1 เก้าช่อง · ไม่มีกำไรทั้งสองทิศ %d · กำไรแน่ %d · ยังบอกไม่ได้ %d (ไม่รวมในบรรทัดถัดไป)" % (no, yes, 9 - no - yes))
print("รวม", "ปิด %d · ไม่มีกำไรทั้งสองทิศ %d · กำไรแน่ %d · ยังบอกไม่ได้ %d" % tuple(T))
