# 30 นาทีก่อนปิด COMEX: ผลตอบแทนตั้งแต่ปิดเมื่อวานทายครึ่งชั่วโมงสุดท้าย (Baltussen และคณะ 2021 ตาราง B3 Panel B หน้า PDF 23 · ถึง พ.ค. 2020) · ไม่อ่านราคา
# เข้าได้วันละครั้ง จึงคิดเส้นตามจำนวนไม้จริง · คำถาม: ต้นทุนต่อไม้ที่ 0.01 lot ต้องไม่เกินกี่ดอลลาร์ จึงถึงทั้งเส้นรอด (5 ปี) และเส้นพิสูจน์ (9 ปี ด้านเดียว 80%)
import sys, io, contextlib, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.stdout.reconfigure(encoding="utf-8")
with contextlib.redirect_stdout(io.StringIO()): import paper_bcp as b
Z = b.q(.95) + b.q(.8); DAYS = 252
R2 = {"ทอง ตั้งแต่ปิดเมื่อวาน": (.25, .08), "ทอง ครึ่งชั่วโมงแรก": (.23, .18), "เงิน ตั้งแต่ปิดเมื่อวาน": (1.42, 1.01), "เงิน ครึ่งชั่วโมงแรก": (.84, .73), "แพลทินัม ตั้งแต่ปิดเมื่อวาน": (.79, .96), "แพลทินัม ครึ่งชั่วโมงแรก": (.95, 1.02)}
for k, (a, o) in R2.items():
    for f in (1, .2, .1):
        g = math.sqrt(o / 100) * b.pick(f); out = []
        for s in (1.5, 3, 6, 10):
            room = min(g - b.need_n(s, DAYS * 5 * f, 0), g - Z / math.sqrt(DAYS * 9 * f)) * s
            out.append(f"แกว่ง ${s:g}: " + (f"ต้นทุนไม่เกิน ${room:.2f}" if room > 0 else "ไม่ถึงแม้ต้นทุน 0"))
        best = max((min(g - b.need_n(s / 4, DAYS * 5 * f, 0), g - Z / math.sqrt(DAYS * 9 * f)) * s / 4, s / 4) for s in range(4, 61))
        out.append(f"เพดานสูงสุดทุกความแกว่ง $1–15: " + (f"${best[0]:.2f} ที่ ${best[1]:g}" if best[0] > 0 else "ไม่ถึงแม้ต้นทุน 0"))
        print(f"{k} · {'ทุกวัน' if f == 1 else f'{f:.0%} แรงสุด'} ({DAYS*f:.0f} ไม้/ปี) · นอกตัวอย่าง g {g:.3f} (ในตัวอย่าง {math.sqrt(a/100)*b.pick(f):.3f}) · " + " · ".join(out))
