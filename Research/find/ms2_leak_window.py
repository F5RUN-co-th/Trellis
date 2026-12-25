# -*- coding: utf-8 -*-
"""ms2_leak_window — การรั่ว 110 แบบของ MS-2 (ด่าน §4 ข้อ 6) บนช่วงปีที่สั้นลงของ SEARCH: หักผลเดี่ยวเฉพาะปีที่ใช้ แล้วเรียก score, singles, leak ของ ms2_run ตรงๆ
sim · ผลสลับเครื่องหมายทั้งวันเสมอ (ใน leak) · ไม่คำนวณหรือพิมพ์ผลจริง · รายงานอย่างเดียว ไม่เปลี่ยนเกณฑ์ · 20,000 ครั้งต่อแบบ
"ตัดหลังหัก" = หักจากปี 2012–2020 แล้วค่อยตัดวัน (แบบ ms2_stat_form แถว 1,700 วัน) ไว้เทียบว่าต่างเพราะวิธีวัดหรือไม่
usage: ms2_leak_window.py <Scripts> <npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, ms2_run as M
X = M.D.load(sys.argv[2:]); yr = X["yr"]; Y = M.S1.outcome(X["P"], X["R"])[:, M.S1.K:]


def show(name, Z, S, z, y):
    T = M.daily(z, y)[0]; nm, H = M.leak(Z, S, z, y, B=20000, r=(.05,)); out = []
    for j, a in enumerate(M.LEAK): v = sorted(((H[0, u, w, j], nm[w], M.KIND[u][0]) for u in range(len(M.KIND)) for w in range(len(nm))), reverse=True); out.append(f"{a}: " + " · ".join(f"{b} {d} {x:.4f}" for x, b, d in v[:3]) + f" · เกินเพดาน {sum(x > M.LEAK[a] for x, _b, _d in v)}/{len(v)}")
    print(f"{name} | {len(T)} วัน {len(M.blocks(T))} ช่วง | " + " | ".join(out), flush=True)


print("เพดานด่าน 6:", M.LEAK)
for a, b in ((2012, 2020), (2014, 2020), (2015, 2020), (2016, 2020), (2012, 2018), (2012, 2017), (2013, 2019)):
    m = (yr >= a) & (yr <= b); Z, S, z = M.score(X["X"], X["E"], X["R"], m); show(f"หักเฉพาะปีที่ใช้ {a}–{b}", Z, S, z, Y[m])
Z, S, z = M.score(X["X"], X["E"], X["R"], np.ones(len(yr), bool)); k = np.flatnonzero(M.daily(z, Y)[1])[1700]; show("ตัดหลังหัก 1,700 วันแรก", Z[:k], S[:k], z[:k], Y[:k])
