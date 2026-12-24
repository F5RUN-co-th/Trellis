# -*- coding: utf-8 -*-
"""tk1_hold — ความไวและจุดคุ้มทุนรายการถือ ช่วง 02:15–05:45 เวลา server · สามตลาด × 5/15 นาที × การถือที่ให้มา
ผลของทองสลับเครื่องหมายทั้งวันเท่านั้น ไม่พิมพ์ความสัมพันธ์จริง
usage: tk1_hold.py <Scripts dir> <fx.npz> <ag.npz> <การถือคั่นด้วย ,> <M1 csv…>"""
import sys, os, tempfile
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, lg1_lead as V
D = V.D; V.GRID = np.arange(135, 346, 15); V.WINS = (("02:15–05:45", slice(0, 15)),); V.GOLD = ("1", "3", "5", "10", "15", "30", "60", "ตั้งแต่ 01:00"); V.EXTRA = ("2", "7", "12", "20", "45", "|5|")
V.MS = tuple(map(int, sys.argv[4].split(","))); nm = len(V.MS); MK = ("USDJPY", "EURUSD", "XAGUSD"); z = {**np.load(sys.argv[2]), **np.load(sys.argv[3])}; A, B = [], []
with tempfile.TemporaryDirectory() as w:
    for s in MK: q = os.path.join(w, s + ".npz"); np.savez(q, XAGUSD_t=z[s + "_t"], XAGUSD_p=z[s + "_p"]); d = V.load(q, sys.argv[5:]); F, X, _ = V.feats(d["G"], d["S"]); a, b = V.score(F, X); A.append(a); B.append(b)
A, B = np.concatenate(A, 2), np.concatenate(B, 2); V.CELLS = [(k, m, 0) for k in range(6) for m in range(nm)]; Y = V.outcome(d["G"], d["R"]); cost = (d["sp"][:, V.GRID] + V.SLIP) / np.exp(d["G"][:, V.GRID]) / d["R"][:, None]
g = np.random.default_rng(98); T, N = V.parts(A, Y); T2, n, k = V.tails(A, B, Y, cost); c, c2 = (np.quantile(D.null(x, g, 40000), .95) for x in (T, T2)); h = c2 * np.sqrt((T2 ** 2).sum(0)) / n
RH = (.02, .03, .04, .05, .06, .08); P = np.stack([np.mean(np.concatenate([np.abs(x) > c for x in V.shifted(T, V.inject(A, A, Y, r), g, 4000)]), 0) for r in RH]); mk = np.array([m for _k, m, _w in V.CELLS]); sd = np.nanstd(Y, axis=(0, 1))
print(f"[SIM-SEARCH · สลับเครื่องหมาย] วัน {len(Y)} · {len(V.CELLS)} ช่อง · เกณฑ์ {c:.3f} · ตาราง 10% {c2:.3f}")
for m in range(nm):
    j = mk == m; e = k[j].mean() / (D.E10 * sd[m]); f = k[j].mean() / (D.EALL * sd[m])
    print(f"ถือ {V.MS[m]} น.: sd {sd[m]:.4f} R · ต้นทุน {k[j].mean():.4f} R · corr คุ้มทุน 10% แรงสุด ~{e:.3f} ทุกครั้ง ~{f:.3f} · ครึ่งช่วง 10% {h[j].min():.4f}–{h[j].max():.4f} · พบต่ำสุดที่ " + " ".join(f"{r}={P[i, j].min():.3f}" for i, r in enumerate(RH)))
