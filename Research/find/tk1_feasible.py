# -*- coding: utf-8 -*-
"""tk1_feasible — ความเป็นไปได้ก่อนเขียน card: USDJPY, EURUSD, เงิน 5/15 นาทีล่าสุด → ทอง 15/30/60 นาที เฉพาะ 02:15–05:45 เวลา server (ช่วงตลาดโตเกียว)
วัดความไวและต้นทุนบนผลที่สลับเครื่องหมายทั้งวันเท่านั้น ไม่พิมพ์ความสัมพันธ์จริง · ใช้ code ของ lg1_lead (ไม่แก้ไฟล์) เปลี่ยนตารางเวลาและตัดทอง 120 นาทีเพราะทองเริ่ม 01:00
usage: tk1_feasible.py <Scripts dir> <fx.npz> <ag.npz> <M1 csv…>"""
import sys, os, tempfile
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, lg1_lead as V
D = V.D; V.GRID = np.arange(135, 346, 15); V.WINS = (("02:15–05:45", slice(0, 15)),); V.GOLD = ("1", "3", "5", "10", "15", "30", "60", "ตั้งแต่ 01:00"); V.EXTRA = ("2", "7", "12", "20", "45", "|5|")
fx, ag, files = sys.argv[2], sys.argv[3], sys.argv[4:]; MK = ("USDJPY", "EURUSD", "XAGUSD"); z = {**np.load(fx), **np.load(ag)}; A, B = [], []; cov = []
with tempfile.TemporaryDirectory() as w:
    for s in MK:
        q = os.path.join(w, s + ".npz"); np.savez(q, XAGUSD_t=z[s + "_t"], XAGUSD_p=z[s + "_p"]); d = V.load(q, files); F, X, _ = V.feats(d["G"], d["S"]); a, b = V.score(F, X); A.append(a); B.append(b); cov.append(np.isfinite(F).all(2).mean())
A, B = np.concatenate(A, 2), np.concatenate(B, 2); V.CELLS = [(k, m, 0) for k in range(6) for m in range(3)]; Y = V.outcome(d["G"], d["R"]); cost = (d["sp"][:, V.GRID] + V.SLIP) / np.exp(d["G"][:, V.GRID]) / d["R"][:, None]
print("วัน", len(Y), "เหตุการณ์ครบต่อเวลา", dict(zip(MK, np.round(cov, 3))), "spread $ มัธยฐาน", np.nanmedian(d["sp"][:, V.GRID]).round(3))
T, N = V.parts(A, Y); g = np.random.default_rng(97); T2, n, k = V.tails(A, B, Y, cost)
for lab, ix in (("18 ช่อง (สามตลาด)", range(18)), ("12 ช่อง (ค่าเงิน)", range(12)), ("6 ช่อง (USDJPY)", range(6))):
    ix = list(ix); t, t2 = T[:, ix], T2[:, ix]; c, c2 = (np.quantile(D.null(x, g, 40000), .95) for x in (t, t2)); h = c2 * np.sqrt((t2 ** 2).sum(0)) / n[ix]
    J = V.CELLS; V.CELLS = [J[i] for i in ix]; P = {r: np.mean(np.concatenate([np.abs(x) > c for x in V.shifted(t, V.inject(A, A, Y, r), g, 4000)]), 0) for r in (.02, .03, .04, .05)}; V.CELLS = J
    print(f"{lab}: เกณฑ์ {c:.3f} · " + " · ".join(f"corr {r}: ต่ำสุด {v.min():.3f} เฉลี่ย {v.mean():.3f} ≥0.8 {int((v >= .8).sum())}/{len(ix)}" for r, v in P.items()) + f" · 10% แรงสุด ครึ่งช่วง {h.min():.4f}–{h.max():.4f} R ต้นทุน {k[ix].min():.4f}–{k[ix].max():.4f} R ครึ่งช่วงเล็กกว่าต้นทุน {int((h < k[ix]).sum())}/{len(ix)}")
sd = np.nanstd(Y, axis=(0, 1)); print("ส่วนเบี่ยงเบนของผล R (15, 30, 60)", sd.round(4), "corr คุ้มทุนของ 10% แรงสุดโดยประมาณ = ต้นทุน / (2.063 × sd)", (np.nanmean(cost) / D.E10 / sd).round(3))
