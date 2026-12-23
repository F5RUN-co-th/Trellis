# -*- coding: utf-8 -*-
"""nl2_leak — NL-2 post-hoc: ถ้าทองทำนายตัวเอง (posrange และ ret60 corr 0.05) ส่วนที่หักไม่หมดเลื่อน t ของแต่ละช่องคู่เท่าไร และลดความไวเท่าไรเมื่อสวนทิศ · ผลสลับเครื่องหมายทั้งวันเสมอ
usage: nl2_leak.py <โฟลเดอร์ Scripts> <จำนวนครั้ง> <de1 npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); import numpy as np, nl2_windows as N2
sys.stdout.reconfigure(encoding="utf-8"); D, n = N2.D, int(sys.argv[2]); g = np.random.default_rng(20261223); X = D.load(sys.argv[3:])
Y = (X["P"][..., 0] - X["P"][..., 1]) / X["R"][:, None]; Y = np.where(np.isfinite(Y), Y, 0); flip = lambda: Y * (g.integers(0, 2, (len(Y), 1)) * 2. - 1); Z, A = N2.scores(X["X"]); T, N = N2.parts(A, flip()); M = D.null(T, g, 4000); cut = np.quantile(M, .95); det = N2.detect(T, N, M)


def gold(y):
    for k in ("posrange", "ret60"):
        for w, s in N2.WINS: y = N2.put(y, w, Z[:, s, D.NAMES.index(k)], .05)
    return y


def one(c, y):                                            # t ของช่องเดียว คำนวณตรงจากผลรวมรายวัน
    v = (A[c // N2.NP][..., c % N2.NP] * y[:, N2.K:][:, N2.WINS[c // N2.NP][1]]).sum(1); return v.sum() / np.sqrt((v ** 2).sum())


S = np.zeros((2, len(N2.CELLS)))
for h in (0, 1):
    for _ in range(40): y = flip(); S[h] += (D.tstat(N2.parts(A, gold(y))[0]) - D.tstat(N2.parts(A, y)[0])) / 40
m = np.abs(S[0]); o = np.argsort(m); print(f"เกณฑ์ {cut:.2f} · การเลื่อนของ t: กลาง {np.median(m):.2f} · p95 {np.quantile(m, .95):.2f} · สูงสุด {m.max():.2f} · สองครึ่งตรงกัน corr {np.corrcoef(*S)[0, 1]:.3f}", flush=True)
for name, c in (("ช่องกลาง", int(o[len(o) // 2])), ("ช่องแย่สุด", int(o[-1]))):
    x, w = A[c // N2.NP][..., c % N2.NP], N2.CELLS[c][0]; r = []
    for _ in range(n): y = N2.put(flip(), w, x, -np.sign(S[0, c]) * det[c]); r.append([abs(one(c, y)) > cut, abs(one(c, gold(y))) > cut])
    r = np.array(r, float); d = r[:, 1] - r[:, 0]; print(f"{name} {N2.CELLS[c]} เลื่อน {S[1, c]:+.2f}: ความไว {r[:, 0].mean():.3f} → {r[:, 1].mean():.3f} · ต่าง {d.mean():+.3f} ± {d.std() / np.sqrt(n):.3f} ({n} ครั้ง)", flush=True)
