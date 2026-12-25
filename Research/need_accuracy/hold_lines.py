# เส้นตามระยะถือของแผน OF-1 · ไม่อ่านราคา · รันจากโฟลเดอร์ repo: python -X utf8 hold_lines.py [นาที ...]
# ความแกว่ง 60 นาที $2.3 (02-05 · 2012-2020 · paper_bcp.out) ย่อขยายด้วยรากที่สองของเวลา = ค่าประมาณ · x1.5 = ช่วง 12-16 โดยประมาณ (lg1_design_probe.out:51-52)
import sys, io, contextlib, math
sys.path.insert(0, "Research/need_accuracy")
with contextlib.redirect_stdout(io.StringIO()): import paper_bcp as b
z = b.q(.95) + b.q(.8)
for h in [float(x) for x in sys.argv[1:]] or (5, 15, 30, 60, 120, 240):
    s = 2.3 * math.sqrt(h / 60); L = lambda k, c: b.need_n(s * k, 1300, c)
    go = max(L(2.5, .39), L(3.75, .39)); shut = min(L(k, .25) for k in (1, 1.5, 2.5, 3.75))
    print(f"ถือ {h:g} นาที: เส้นไปต่อ {go:.3f} · เส้นปิดทาง {shut:.3f} · พิสูจน์ใน 3 ปี 780 ไม้ {z/math.sqrt(780)+.39/(2.5*s):.3f} · ราคาเดิม x1 ต้นทุน $0.39 รอด {L(1,.39):.3f}")
