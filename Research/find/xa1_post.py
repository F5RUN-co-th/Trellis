# -*- coding: utf-8 -*-
"""xa1_post — [post-hoc · หลังเปิดผล XA-1 · ไม่ใช่การทดสอบใหม่] (1) หักผลตอบแทนทองตั้งแต่ 01:00 เพิ่มเป็นตัวที่ 18 (2) ความไวเมื่อจุดคุ้มทุนอยู่ที่ขอบล่าง
usage: xa1_post.py <โฟลเดอร์ Scripts> <fx.npz> <de1 npz…> -- <M1 csv ทอง…>"""
import sys
sys.path.insert(0, sys.argv[1]); import numpy as np, xa1_fx as M
sys.stdout.reconfigure(encoding="utf-8"); D, N2 = M.D, M.N2; c = sys.argv.index("--"); X = D.load(sys.argv[3:c]); t, p = M.m1(sys.argv[c + 1:]); fx = sys.argv[2]
Y = (X["P"][..., 0] - X["P"][..., 1]) / X["R"][:, None]; Y = np.where(np.isfinite(Y), Y, 0)
d = np.array(X["dts"], "M8[D]").astype(np.int64)[:, None] * 1440; i = np.minimum(np.searchsorted(t, d + 60), len(t) - 1); base = np.where((t[i] >= d + 60) & (t[i] <= d + 125), p[i], np.nan)      # ฐานเดียวกับ xa1_leak_wide.py
gold = (M.at(t, p, d + np.array(D.DAY)[None] * 60) - base)[..., None]; F = M.feats(np.load(fx), X["dts"])
def show(name, A):
    T, _ = N2.parts(A, Y); s = D.tstat(T); q = D.pval(D.null(T, np.random.default_rng(M.SEED + 7), 200000), s); print(f"{name}: max|t| {np.abs(s).max():.3f} · p {q.min():.4f} · " + " · ".join(f"{M.CELLS[k][0]} {M.CELLS[k][1]} {s[k]:+.2f}" for k in np.argsort(-np.abs(s))[:4])); return T
T17 = show("หัก 17 ตัว (seed อื่น)", M.resid(F, X["X"])[1]); A = M.resid(F, X["X"])[1]
ok = np.isfinite(X["X"]).all(2) & np.isfinite(F).all(2); F2 = np.where(ok[..., None], F, np.nan); Z = np.concatenate([D.trail(X["X"]), D.trail(gold)], 2); Q = D.trail(F2); show("หัก 18 ตัว (เพิ่มทองตั้งแต่ 01:00)", [M.rest(Q[:, s], Z[:, s]) for _, s in N2.WINS])
g = np.random.default_rng(M.SEED + 8); cut = np.quantile(D.null(T17, g, 20000), .95); LOW = {"06–11": .029, "12–16": .040, "17–21": .082}
for w, (n, s) in enumerate(N2.WINS):
    row = []; y = Y[:, N2.K:][:, s]
    for j in range(M.NF):
        x = A[w][..., j]; m = (x != 0) & (y != 0); G = LOW[n] * np.sqrt((y[m] ** 2).mean() / (x[m] ** 2).mean()) * (x ** 2 * m).sum(1); tt = T17[:, w * M.NF + j]; h = 0
        for _ in range(40): S = (g.integers(0, 2, (500, len(tt))) * 2. - 1) * tt + G; h += (np.abs(S.sum(1)) > cut * np.sqrt((S ** 2).sum(1))).sum()
        row.append(h / 20000)
    print(f"{n} ที่ {LOW[n]}: " + " · ".join(f"{f} {v:.3f}" for f, v in zip(M.FEAT, row)))
