#!/usr/bin/env python3
"""r17_link — ทองขยับพร้อมดอลลาร์เยนแค่ไหน เฉพาะวันที่กติกาโกโทบิเข้าจริง แล้วใช้เลขดีที่สุดของงานคิดว่าทองถึงเส้นไหม
ไม่พิมพ์ทิศ ค่าเฉลี่ย หรือกำไรของตลาดใด · กติกาตัดสินเดิมจาก r17_yen.py: แรงอย่างมากต่ำกว่าเส้นรอดหรือเส้นกำไร = ปิดบนกระดาษ
แรงของสองขาคิดแยกขา ไม่ใช้เลข "รวมสองช่วง" ของงาน เพราะ 167 ไม้กับ g 0.470 ไม่เข้ากับสองขา (65 + 113 ไม้)
usage: r17_link.py <M1> <fx.npz>"""
import sys
import numpy as np
import in1_path as Q, in2_combo as C, r17_open as O
from r17_yen import link, lines, table, top
LEG = {"ก": ("ช่วงหนึ่ง", .68, 1.11, 2.62, 65), "ข": ("ช่วงสอง", .57, 1.51, 2.09, 113)}      # ชนะ, กำไรต่อขาดทุน, profit factor, จำนวนไม้สามปี
BEST = {l: max(top(p, b), top(p, f * (1 - p) / p)) for l, (_, p, b, f, _) in LEG.items()}

folder, fx = sys.argv[1:]; t, B = Q.load(folder); P = C.mid(folder, t, B); F = np.load(fx); D = O.data(fx); G, Y = (t, P[3]), (F["USDJPY_t"], F["USDJPY_p"])
print("[SIM M1 ราคากลาง · ไม่พิมพ์ทิศ] แรงสูงสุดที่เลขของงานยอมให้: " + " ".join(f"ขา {l} {v:.3f}" for l, v in BEST.items()))
for k in O.RULE:
    for y0, y1 in ((2012, 2020), (2012, 2017), (2018, 2020)):
        L = {}
        for l, (span, *_, n) in LEG.items():
            days = [d for w in (O.OUT, O.SAME) for d, a, _ in D[k, w] if a == l and y0 <= d.year <= y1]; g, y = table(G, Y, days)[span]; ok = np.isfinite(g + y); g, y = g[ok], y[ok]; L[l] = link(g, y)
            one = [np.corrcoef(np.delete(g, i), np.delete(y, i))[0, 1] for i in range(len(g))]; r, lo, hi, s, m = L[l]; print(f"{k} {y0}–{y1} ขา {l}: ρ {r:+.3f} [{lo:+.3f}, {hi:+.3f}] · ตัดทีละวัน {min(one):+.3f} ถึง {max(one):+.3f} · ทองแกว่ง ${s:.2f} · {m} วัน")
        n = {l: LEG[l][4] for l in LEG}; N = sum(n.values()); s = (sum(n[l] * L[l][3] ** 2 for l in L) / N) ** .5; a, b = lines(s, N / 3); mid, up = (sum(n[l] * BEST[l] * abs(f(L[l])) * L[l][3] for l in L) / N / s for f in (lambda x: x[0], lambda x: x[1]))
        print(f"  → ทองจากเลขดีที่สุดของงาน: ค่ากลาง {mid:.3f} อย่างมาก {up:.3f} · เส้นรอด {a:.3f} เส้นกำไร {b:.3f} · {'ต่ำกว่าเส้น' if up < max(a, b) else 'อย่างมากยังถึงเส้น'}")
