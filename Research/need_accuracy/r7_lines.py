"""เส้นที่ต้องได้ของหัวข้อรอบ 7 คิดจากจำนวนครั้งต่อปีและความแกว่ง ก่อนค้น · ไม่เปิดราคา · python -X utf8 -B Research/need_accuracy/r7_lines.py"""
import contextlib, io, math
with contextlib.redirect_stdout(io.StringIO()): import paper_bcp as P
PRICE, COST, YEAR = 4132.477, .39, 132.5    # ราคาเดียวกับ card DB-1 · ต้นทุนต่อไม้ $ · กำไรก่อนต้นทุนขั้นต่ำต่อปี $ (เกณฑ์เดียวกับ r5_spread.md)
BP = {60: 21.6, 120: 29.0, 300: 45.0}       # ความแกว่งของทองหลังลอนดอน 16:00 ปี 2012–2020 (gate_r4_sigma.out)
print(f"ทอง ${PRICE} · ต้นทุน ${COST} · เส้น = ค่าสูงสุดของ รอด 5 ปี, พิสูจน์ได้ใน 9 ปี, กำไรก่อนต้นทุนปีละ ${YEAR}")
print("วันแรง 1.5 เท่า = สมมติ ยังไม่ได้วัด")
for h, bp in BP.items():
    for m in (1, 1.5):
        s = PRICE * bp / 1e4 * m
        for n in (5, 25, 50, 84):
            v = (P.need_n(s, n * 5, COST), (P.q(.95) + P.q(.8)) / math.sqrt(9 * n) + COST / s, YEAR / (n * s))
            print(f"ถือ {h:3d} นาที x{m:<3} แกว่ง ${s:4.1f} · {n:2d} ครั้ง/ปี · รอด {v[0]:.3f} · พิสูจน์ {v[1]:.3f} · เงินต่อปี {v[2]:.3f} · เส้น {max(v):.3f}")
