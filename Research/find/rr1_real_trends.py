# -*- coding: utf-8 -*-
"""rr1_real_trends — RR-1 ก่อน test: ระดับ p* และความไว บนสัญญาณและแนวโน้มจริง (คงที่) โดยสลับเครื่องหมายผลตอบแทนทองของวันที่ถือทุกครั้ง · ไม่คำนวณ t ของข้อมูลที่ไม่ได้สลับ
วิธีของ Engineer (รอบ 3) เขียนใหม่บนฟังก์ชันของ card · usage: rr1_real_trends.py <Scripts> <data> leak|power"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, rr1_real_era as A
M, T = A.M, A.T; mode = sys.argv[3]; g = np.random.default_rng([A.SEED, 11, mode == "leak"]); yr, R, _k, low = A.load(sys.argv[2]); E, m = A.center(R); vol = T.vols(E[0]); i = T.days(R.shape[1]); n = len(i); x = low[i]; xc = x - x.mean()
Z = A.parts(R, vol)[0]; e0 = E[0][i + 1] / vol[i - T.V]; N = A.null(R, low, g, 20000)[0]; cut = np.quantile(N, .95)
e = np.arange(A.K + 1) * n // A.K; W = np.column_stack([np.ones(n)] + [Z * ((np.arange(n) >= a) & (np.arange(n) < b))[:, None] for a, b in zip(e[:-1], e[1:])]); q, s, _ = np.linalg.svd(W, full_matrices=False); Q = q[:, s > 1e-8 * s[0]]; U = x - Q @ (Q.T @ x)
def noise(B): return e0 * (g.integers(0, 2, (B, n)) * 2. - 1)
def st(y): return A.tval(U * (y - (y @ Q) @ Q.T))
y = noise(3); assert np.allclose(st(y), [A.tval(np.prod(A.clear(Z, x, v), 0)) for v in y]), "ไม่ตรงกับสถิติของ card"
def run(a, B): return np.concatenate([st(noise(500) + a) for _ in range(B // 500)])
def worst(h, w, off):
    f = np.empty(n); ed = sorted({0, n, *range(off, n, w)})
    for a, b in zip(ed[:-1], ed[1:]): f[a:b] = 1. if (xc[a:b] * h[a:b]).sum() >= 0 else -1.
    return f
t = run(0., 20000); print(f"[SIM แนวโน้มจริง K={A.K}] เกณฑ์ {cut:.3f} · ไม่มีผล พบ {(t > cut).mean():.4f}", flush=True)
if mode == "leak":
    H = {"ทอง": Z[:, :3].mean(-1), "ดอลลาร์": Z[:, 3]}; H = {k: h / np.sqrt((h ** 2).mean()) for k, h in H.items()}; low_p = []
    for who, hs in (("ทอง", ("ทอง",)), ("ดอลลาร์", ("ดอลลาร์",)), ("ทั้งสอง", ("ทอง", "ดอลลาร์"))):
        for w in (5, 3):
            o = []
            for part in range(4): t = run(sum(A.SIZE / A.q252 * H[k] * worst(H[k], 252 * w, 252 * w * part // 4) for k in hs), 20000); o.append(((t > cut).mean(), T.pval(N, np.quantile(t, .95))))
            low_p += [p for _f, p in o] if len(hs) == 1 else []; print(f"{who} · แย่สุดราย {w} ปี · ขอบเลื่อน 0, 1/4, 1/2, 3/4 ช่วง: " + " | ".join(f"พบผิด {f:.4f} p พ้น {p:.4f}" for f, p in o), flush=True)
    print(f"p* = {min(low_p):.4f} (ต่ำสุดใน {len(low_p)} ช่องของตัวควบคุมทีละตัว)")
else: print("ความไว ขนาดของสัญญาณเอง: " + " · ".join(f"{r} ต่อปี พบ {(run(r / A.q252 * xc / xc.std(), 10000) > cut).mean():.3f}" for r in (.3, .4, .5, .55, .6)))
