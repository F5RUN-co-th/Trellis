# -*- coding: utf-8 -*-
"""tm1_feasible — ความไวของช่วงเปลี่ยนเดือน (วันทำการสุดท้าย + 3 วันแรก) บน fixing รายวัน 1979–2017 · สลับเครื่องหมายทั้งก้อน ขอบก้อนอยู่กลางเดือนเพื่อให้ช่วงเปลี่ยนเดือนทั้งช่วงอยู่ก้อนเดียว
ไม่พิมพ์ค่าของข้อมูลจริง · usage: tm1_feasible.py <Scripts dir> <fix.csv>"""
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, ca1_calendar as C
r, d = C.load(sys.argv[2]); m = np.array([t.year * 12 + t.month for t in d]); day = np.array([t.day for t in d]); new = np.r_[True, np.diff(m) > 0]; idx = np.arange(len(d)); start = np.maximum.accumulate(np.where(new, idx, 0)); rank = idx - start; last = np.r_[np.diff(m) > 0, False]
X = ((rank < 3) | last)[C.V:, None].astype(float); b = m + (day >= 16); blk = b - b[0]; g = np.random.default_rng(99); z = np.flatnonzero(X[:, 0]); print("วัน", len(X), "วันในช่อง", len(z), "ก้อน", blk[-1] + 1, "ต่อเดือน", round(len(z) / (blk[-1] + 1), 2))
runs = np.split(z, np.flatnonzero(np.diff(z) > 1) + 1); w = blk[C.V:]; print("ช่วงที่คร่อมสองก้อน", sum(len(set(w[q])) > 1 for q in runs), "จาก", len(runs))
e = r - r.mean(); vol = C.T.vols(e); a = C.null(r, X, blk, g, 20000); cut = np.quantile(a, .95); print(f"เกณฑ์ |t| {cut:.3f} · ไม่ใส่สัญญาณพบ {(C.null(r, X, blk, g, 20000) > cut).mean():.4f}")
for s in (.3, .4, .5, .6, .7): print(f"Sharpe {s}: พบ {np.mean([(np.abs(C.stats(C.add(y, X, 0, s), X)).max(-1) > cut).mean() for y in (C.scaled(e * C.flips(g, 200, blk) + r.mean(), vol) for _ in range(50))]):.3f}")
k = np.sqrt(C.q252 ** 2 * X.mean()); print(f"ต้นทุนไปกลับ 0.03% ต่อรอบ 12 รอบ = Sharpe ราว {12 * .0003 / (np.std(r) * np.sqrt(252 * X.mean())):.3f} ต่อปี")
