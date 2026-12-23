# -*- coding: utf-8 -*-
"""fx1_varying — FX-1 (เปิดผลแล้ว) post-hoc: t และ p เมื่อหักแนวโน้มทองด้วยสัมประสิทธิ์ที่เปลี่ยนตามเวลา และอัตราพบผิดเมื่อผลของทองต่อตัวเองเปลี่ยนตามช่วงที่ทองผูกกับดอลลาร์
usage: fx1_varying.py <โฟลเดอร์ Scripts> <โฟลเดอร์ข้อมูล>"""
import sys
sys.path.insert(0, sys.argv[1]); import numpy as np, fx1_dollar_lead as F
sys.stdout.reconfigure(encoding="utf-8"); T = F.T; L = F.load(sys.argv[2]); yr, rg, rd = L[0], np.diff(L[1]), np.diff(L[2]); vol = T.vols(rg - rg.mean()); i = T.days(len(rg)); Y = yr[i + 2]; u = np.linspace(-1, 1, len(i))
P = {"card": np.ones((len(i), 1)), "เชิงเส้น": np.c_[np.ones(len(i)), u], "กำลังสาม": np.c_[np.ones(len(i)), u, u ** 2, u ** 3], **{f"แยกทุก {w} ปี": (lambda q: (q[:, None] == np.unique(q)).astype(float))(np.minimum((Y - Y[0]) // w, (Y[-1] - Y[0] + 1) // w - 1)) for w in (10, 5, 3)}}


def fast(D, G, y, p):                                     # OLS ของทุกคอลัมน์ทองคูณฐานเวลา ผ่าน QR
    Z = (np.c_[np.ones(len(y)), G][:, None, :] * p[:, :, None]).reshape(len(y), -1); q = np.linalg.qr(Z)[0]; d, e = D - q @ (q.T @ D), y - q @ (q.T @ y); v = d * e; return v.sum() / np.sqrt((v ** 2).sum())


real = F.parts(rg, rd, vol); t = {k: fast(*real, p) for k, p in P.items()}; print("ตรงกับ code ของ card", np.isclose(t["card"], F.observed(rg, rd))); g = np.random.default_rng(11); N = 1000; a, b = rg - rg.mean(), rd - rd.mean(); H = {k: [] for k in P}; W = []; D0, G0, _y = real; q = (Y - Y[0]) // 5; link = np.array([np.corrcoef(D0[q == k], G0[q == k].mean(1))[0, 1] for k in np.unique(q)])[q]; s = np.where(link > np.median(link), 1., -1.) * .5 / np.sqrt(252)
for _ in range(N):
    f = F.flips(g, 1, len(rg))[0]; D, G, y = F.parts(a * f + rg.mean(), b * f + rd.mean(), vol)
    for k, p in P.items(): H[k].append(fast(D, G, y, p))
    m = G.mean(1); W.append(fast(D, G, y + s * y.std() * m / m.std(), P["card"]))
for k in P: print(f"{k}: t {t[k]:+.2f} · p ด้านเดียว {(1 + (np.array(H[k]) >= t[k]).sum()) / (N + 1):.4f}")
c = np.quantile(H["card"], .95); print(f"กรณีแย่สุด 0.5 ต่อปี: พบผิด {(np.array(W) > c).mean():.3f} · ไม่ใส่ 0.05 โดยนิยามเกณฑ์ ({N} ครั้ง)")
