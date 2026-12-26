"""เส้นที่ต้องได้ของหัวข้อรอบ 7 คิดจากจำนวนครั้งต่อปีและความแกว่ง ก่อนค้น · ไม่เปิดราคา · python -X utf8 Research/need_accuracy/r7_lines.py"""
import contextlib, io, math
with contextlib.redirect_stdout(io.StringIO()): import paper_bcp as P
COST = .39                                                          # ต้นทุน Exness ฝั่งแพงที่ใช้ในใบก่อน
print("ครั้ง/ปี · ความแกว่งต่อไม้ $ · รอด 5 ปี · พิสูจน์ได้ใน 9 ปี (ก่อนต้นทุน) · กำไรสุทธิ $/ปี ถ้าได้พอดีเส้นที่สูงกว่า")
for n in (5, 25, 50, 84, 250):
    for s in (6, 10, 20, 30):
        a = P.need_n(s, n * 5, COST); b = (P.q(.95) + P.q(.8)) / math.sqrt(9 * n) + COST / s
        print(f"{n:4d} {s:4d}  {a:.3f}  {b:.3f}  {(max(a, b) * s - COST) * n:.0f}")
