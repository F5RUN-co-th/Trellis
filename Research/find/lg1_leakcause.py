# -*- coding: utf-8 -*-
"""lg1_leakcause — ทำไมด่าน leak ของ LG-1 DRAFT 1 ตกที่ทอง 10 นาที: ชุดทองที่หักสามแบบ · ผลของทองสลับเครื่องหมายทั้งวันเท่านั้น ไม่พิมพ์ทิศจริง
usage: lg1_leakcause.py <Scripts dir> <แบบ A|B|C> <seed> <ag.npz> <M1 csv ...>"""
import sys, numpy as np
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8"); import lg1_lead as L
D = L.D; w, seed = sys.argv[2], int(sys.argv[3]); SET = dict(A=(1, 5, 15, 60, 0), B=(1, 5, 10, 15, 60, 0), C=(1, 3, 5, 10, 15, 30, 60, 120, 0))[w]; CHK = (1, 2, 3, 5, 7, 10, 12, 15, 20, 30, 45, 60, 90, 120, 180, 0)
d = L.load(sys.argv[4], sys.argv[5:]); F, X, E = L.feats(d["G"], d["S"]); g, now = L.ff(d["G"]), L.GRID - 1; m = np.isfinite(F).all(2); r = lambda k: np.where(m, X[..., 4] if k == 0 else g[:, now] - g[:, now - k], np.nan)
A = L.residual(F, np.stack([r(k) for k in SET], 2)); Y = L.outcome(d["G"], d["R"]); T, _ = L.parts(A, Y); rg = np.random.default_rng(seed); c = np.quantile(D.null(T, rg, 200000), .95); V = L.trail(np.stack([r(k) for k in CHK] + [np.abs(r(5))], 2)); o = []
print(f"แบบ {w} หัก {SET} · เหตุการณ์ {(A[60:] != 0).any(2).sum()} · เกณฑ์ {c:.3f}")
pw = np.mean(np.concatenate([np.abs(t) > c for t in L.shifted(T, L.inject(A, A, Y, .02), rg, 4000)]), 0); print(f"พบที่ corr 0.02: ต่ำสุด {pw.min():.3f} เฉลี่ย {pw.mean():.3f}")
for j, k in enumerate(list(CHK) + ["|5|"]):
    I = L.inject(np.repeat(V[..., j:j + 1], 2, 2), A, Y, .05); f = np.mean(np.concatenate([np.abs(t).max(1) > c for t in L.shifted(T, I, rg, 100000)])); cr = [np.round(float((A[:, s, q] * V[:, s, j]).sum() / np.sqrt((A[:, s, q] ** 2).sum() * (np.where(A[:, s, q] != 0, V[:, s, j], 0) ** 2).sum())), 3) for q in range(2) for _, s in L.WINS]; o.append(f); print(f"ทอง {k if k else chr(48)+chr(49)+chr(58)+chr(48)*2}: พบผิด {f:.4f} · corr กับส่วนที่เหลือสูงสุด {max(np.abs(cr)):.3f}")
print(f"สูงสุด {max(o):.4f}")
