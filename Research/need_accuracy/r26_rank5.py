"""r26_rank5.py - ค10 ที่ความแกว่ง 5 นาทีที่วัดได้จริง (ฑ6.225 L3) · ใช้แบบจำลองเดิม r26_ruin/d.py เปลี่ยนแค่ค่ากลางกับการกระจาย · usage: r26_rank5.py <path d.py>"""
import sys
sys.stdout.reconfigure(encoding="utf-8"); s = open(sys.argv[1], encoding="utf-8").read(); exec(s[:s.index("for med in(")])
for med, v in ((1.09, .42), (1.37, .48), (1.68, .51), (2.6, .5)):
    for c in (.39, .28):
        qz, qm, qn, qe = [need(h, med, v, [(c, 1)]) for h in ("z", "money", "net/S", "CE")]
        print(f"ค่ากลาง ${med} กระจาย {v} ต้นทุน ${c} | เลือกด้วยแรง {qz:.4f} | หักต้นทุนและความแกว่ง {qe:.4f} | ลด {100*(1-qe/qz):.0f}%", flush=True)
