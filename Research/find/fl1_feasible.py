# -*- coding: utf-8 -*-
"""fl1_feasible — ค่าเงินนำทองระดับไม่กี่นาที: ความไวก่อนออกแบบ card · SIM-SEARCH 2012-2020
ใช้ code ของ LG-1 (feats residual tails) เปลี่ยนเงินเป็นค่าเงิน · ผลของทองใช้เฉพาะขนาดหรือหลังสลับเครื่องหมายทั้งวัน ไม่พิมพ์ทิศหรือ corr จริงกับผล
usage: fl1_feasible.py <Scripts dir> <fx.npz> <M1 csv ...>"""
import sys, numpy as np
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8"); import lg1_lead as L
D = L.D; fx = np.load(sys.argv[2]); np.savez("tmp_e.npz", XAGUSD_t=fx["EURUSD_t"], XAGUSD_p=fx["EURUSD_p"]); np.savez("tmp_j.npz", XAGUSD_t=fx["USDJPY_t"], XAGUSD_p=fx["USDJPY_p"])
T, T2, V, N, C, nm = [], [], [], [], [], []
for s, f in (("EURUSD", "tmp_e.npz"), ("USDJPY", "tmp_j.npz")):
    d, A, B, Y, Z, cost = L.prepare(f, sys.argv[3:]); t, _ = L.parts(A, Y); t2, n, c = L.tails(A, B, Y, cost); T.append(t); T2.append(t2); N.append(n); C.append(c); V.append([L.inject(A, A, Y, r) for r in (.02, .03)]); nm += [s + " " + q.replace("เงิน ", "") for q in L.NAME]
    m = np.isfinite(d["G"][:, L.GRID - 1]); print(s, "วัน", len(Y), "· เหตุการณ์ต่อเวลาที่ทองมีแท่ง", round(float((A[60:] != 0).any(2)[m[60:]].mean()), 3), "· corr ส่วนที่เหลือกับทอง 10 ตัว สูงสุด", round(max(abs(float((A[:, w, k] * Z[:, w, j]).sum() / np.sqrt((A[:, w, k] ** 2).sum() * (np.where(A[:, w, k] != 0, Z[:, w, j], 0) ** 2).sum()))) for _, w in L.WINS for k in range(2) for j in range(10)), 3))
T, T2, N, C = np.hstack(T), np.hstack(T2), np.concatenate(N), np.concatenate(C); g = np.random.default_rng(20270118); c1, c2 = (np.quantile(D.null(x, g, 20000), .95) for x in (T, T2)); h = c2 * np.sqrt((T2 ** 2).sum(0)) / N
P = [np.mean(np.concatenate([np.abs(t) > c1 for t in L.shifted(T, np.hstack([V[0][i], V[1][i]]), g, 4000)]), 0) for i in range(2)]
print("36 ช่อง · เกณฑ์ max|t| %.3f · ตาราง 10%% %.3f" % (c1, c2))
for i, q in enumerate(nm): print(f"{q}: พบที่ corr 0.02 / 0.03 = {P[0][i]:.3f} / {P[1][i]:.3f} · 10% แรงสุด {N[i]} ต้นทุน {C[i]:.4f} ครึ่งช่วง {h[i]:.4f} R")
print("ตอบได้ (พบ 0.03 ≥ 0.80 และครึ่งช่วงเล็กกว่าต้นทุน):", int(((P[1] >= .8) & (h < C)).sum()), "จาก 36")
