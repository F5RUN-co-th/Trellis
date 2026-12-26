"""ด่านกระดาษสายหารอบ 4: เส้นของเหตุการณ์น้อยครั้ง (วันหยุดสหรัฐ, ทองโทเค็น) · ไม่อ่านราคา"""
import contextlib, io, math, sys
sys.stdout.reconfigure(encoding="utf-8")
with contextlib.redirect_stdout(io.StringIO()): import paper_bcp as B
z = B.q(.95) + B.q(.8)
for name, per, years in (("วันหยุดสหรัฐ ปีละ 10 ครั้ง ข้อมูล 9 ปี", 10, 9), ("ทองโทเค็น ปีละ 52 ครั้ง ข้อมูล 1.25 ปี (ก.ย. 2019–2020)", 52, 1.25)):
    print(name, f"· พิสูจน์ได้เมื่อสุทธิ/ความแกว่งต่อไม้ ≥ {z / math.sqrt(per * years):.2f} · เส้นรอด 5 ปี ก่อนต้นทุน:", " · ".join(f"σ ${s}: {B.need_n(s, per * 5):.2f}" for s in (5, 10, 20)))
