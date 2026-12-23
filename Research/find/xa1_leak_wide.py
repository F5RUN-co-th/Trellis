# -*- coding: utf-8 -*-
"""xa1_leak_wide — ด่านการรั่วของ XA-1 แบบเดิม แต่ให้ทองทำนายตัวเองผ่านรูปแบบที่ไม่อยู่ใน 17 ตัวแปรที่หัก · ผลสลับเครื่องหมายทั้งวันเสมอ ไม่พิมพ์ผลจริง
usage: xa1_leak_wide.py <โฟลเดอร์ Scripts> <fx.npz> <จำนวนครั้ง> <de1 npz…> -- <M1 csv ทอง…>"""
import sys
sys.path.insert(0, sys.argv[1]); import numpy as np, xa1_fx as M
sys.stdout.reconfigure(encoding="utf-8"); D, N2 = M.D, M.N2; n = int(sys.argv[3]); c = sys.argv.index("--"); X = D.load(sys.argv[4:c]); t, p = M.m1(sys.argv[c + 1:]); g = np.random.default_rng(20261224)
Z, A = M.resid(M.feats(np.load(sys.argv[2]), X["dts"]), X["X"]); Y = (X["P"][..., 0] - X["P"][..., 1]) / X["R"][:, None]; Y = np.where(np.isfinite(Y), Y, 0)
d = np.array(X["dts"], "M8[D]").astype(np.int64)[:, None] * 1440; i = np.minimum(np.searchsorted(t, d + 60), len(t) - 1); base = np.where((t[i] >= d + 60) & (t[i] <= d + 125), p[i], np.nan)      # ทองเปิด 01:00: ฐาน = close ของแท่งแรกของวัน (เหมือน SV-1)
since = D.trail((M.at(t, p, d + np.array(D.DAY)[None] * 60) - base)[..., None])[..., 0]; have = (since != 0)[Z[..., 0] != 0].mean(); print(f"มีผลตอบแทนทองตั้งแต่ 01:00 {have:.4f} ของเหตุการณ์"); assert have > .95
q, r = (Z[..., D.NAMES.index(k)] for k in ("posrange", "ret60"))
std = lambda x: np.where(x != 0, (x - x[x != 0].mean()) / x[x != 0].std(), 0)
W = {"ไม่ใส่": [], "เดิม: posrange และ ret60": [q, r], "ทองตั้งแต่ 01:00": [since], "ทองตั้งแต่ 01:00 สองเท่า": [since, since], "เฉพาะเครื่องหมาย posrange และ ret60": [np.sign(q), np.sign(r)], "กำลังสามของ posrange และ ret60": [std(q ** 3), std(r ** 3)]}
flip = lambda: Y * (g.integers(0, 2, (len(Y), 1)) * 2. - 1); cut = np.quantile(D.null(N2.parts(A, flip())[0], g, 4000), .95); H = {k: 0 for k in W}; C = np.zeros((len(W), len(M.CELLS)))
for _ in range(n):
    y0 = flip()
    for i, (k, v) in enumerate(W.items()):
        y = y0
        for x in v:
            for w, s in N2.WINS: y = N2.put(y, w, x[:, s], M.RHO)
        h = np.abs(D.tstat(N2.parts(A, y)[0])); H[k] += h.max() > cut; C[i] += h > cut
print(f"เกณฑ์ {cut:.2f} · {n} ครั้ง · เพดานของด่าน 0.0569 ที่ 4,000 ครั้ง · se ที่ 5% = {np.sqrt(.05 * .95 / n):.4f}")
for i, k in enumerate(W): j = int(C[i].argmax()); print(f"{k}: พบผิด {H[k] / n:.4f} · ช่องที่พบบ่อยสุด {M.CELLS[j]} {C[i][j] / n:.4f}")
