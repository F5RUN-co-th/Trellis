"""ความแม่นขั้นต่ำที่ทำให้ทุน $100 รอด (โอกาสล้างใน 5 ปี < 2%) ไม้สมมติ 1:1 ไม่ขึ้นต่อกัน lot 0.01 · ไม่ใช้ราคาจริง
ชนะ +S เสีย -S แล้วหักต้นทุน c ทุกไม้ · หา p ต่ำสุดด้วยการจำลองตรง (ล้าง = ทุนหลังปิดไม้ถึง 0 · ไม่รวม margin และขาดทุนลอยของไม้ที่ชนะ: คิดรวมแล้วเส้นสูงขึ้นราว 0.004–0.02) เส้นร่วมกันทุก p
"รอด" ไม่ได้แปลว่ากำไร: แถวที่สุทธิติดลบมีป้าย · usage: need.py ไม้ต่อสัปดาห์ ต้นทุน · need.out = รัน 4 และ 15 ไม้ ที่ต้นทุน 0, 0.15, 0.25, 0.40"""
import numpy as np, sys
sys.stdout.reconfigure(encoding="utf-8")
def ruin(p, S, c, n, U):
    dead = np.zeros(len(U), bool); 
    x = np.where(U[:, :n] < p, S - c, -S - c); return ((100 + np.cumsum(x, 1)) <= 0).any(1).mean()
def need(S, c, n, U):
    a, b = .5, .95
    for _ in range(11):
        m = (a + b) / 2
        if ruin(m, S, c, n, U) < .02: b = m
        else: a = m
    return b
k = int(sys.argv[1]); c = float(sys.argv[2]); U = np.random.default_rng(5).random((8000, 260 * k), dtype=np.float32)
for S in (1, 1.5, 2, 3, 4, 5, 7, 10, 15, 20): p = need(S, c, 260 * k, U); print(f"ต้นทุน ${c:.2f} สัปดาห์ละ {k} stop ${S:g}: ต้องถูกอย่างน้อย {p:.1%} · k ก่อนต้นทุน {2*p-1:.3f} · สุทธิต่อสัปดาห์ ${k*((2*p-1)*S-c):+.2f}" + (" · รอดแต่ขาดทุน" if (2*p-1)*S < c else ""))
