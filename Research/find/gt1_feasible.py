# -*- coding: utf-8 -*-
"""gt1_feasible — ความไวก่อนเปิด card: รูปแบบที่ใช้สามตัวแปรขึ้นไปพร้อมกัน (ทุกชั่วโมง 06–21 · SEARCH) · ผลจริงถูกสลับเครื่องหมายทั้งวันเสมอ ไม่คำนวณหรือพิมพ์ผลจริง
สองชุดคะแนน หลังหัก posrange ทุกรูปร่าง ตัวแปรเดี่ยว 16 และคู่ 152: สาม = ผลคูณของสามตัวต่างกัน 680 ชุด · สุ่ม = cos(w·s+b) 600 ชุด (ฟังก์ชันเรียบใดก็ได้ของ 17 ตัว)
สถิติ zᵀ(S + λ·diag S)⁻¹z ที่ λ = 0, 1, ∞ (ผลรวมกำลังสองที่หารความแปรปรวนรายตัว) · corr = ส่วนที่เหลือหลังหัก
ทุกครั้งคำนวณ S ใหม่รวมส่วนของสัญญาณ (ฉบับแรกตรึง S ไว้ = ได้ความไวสูงเกินจริงเมื่อจำนวนคะแนนใกล้จำนวนวัน เลิกใช้) · ตัวเทียบ: ชุดคู่ 152 ของ JT-1 ซึ่ง `gate` วัดไว้ 0.513 / 0.868 / 0.990 ที่ corr 0.03 / 0.04 / 0.05
ครบ = สาม + |x_i|·x_j (ทิศของตัวหนึ่งขึ้นกับขนาดของอีกตัว) 272 + x·|x| 16 = 968 ชุด · สถิติที่สาม = max|t| รายชุด
usage: gt1_feasible.py <seed> <คู่|สาม|สุ่ม|ครบ> <จำนวนครั้ง> <s0.npz> <s1.npz> <s2.npz>"""
import os, sys, time
for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"): os.environ[k] = "1"
import numpy as np
from itertools import combinations
from scipy.stats import norm
sys.stdout.reconfigure(encoding="utf-8"); t0 = time.time(); g = np.random.default_rng(int(sys.argv[1])); FAM, REP = sys.argv[2], int(sys.argv[3]); Z = [np.load(f) for f in sys.argv[4:]]; K = {k: np.concatenate([z[k] for z in Z]) for k in ("X", "P", "R", "yr", "dts")}; o = np.argsort(K["dts"]); K = {k: v[o] for k, v in K.items()}
X, P, R, yr = K["X"], K["P"][:, 4:], K["R"], K["yr"]; assert yr.min() == 2012 and yr.max() == 2020
PR = 4; n, H, F = X.shape; y = (P[..., 0] - P[..., 1]) / R[:, None]; has = np.isfinite(X).all(2) & np.isfinite(y); S = np.zeros_like(X)
for h in range(H):
    for d in range(60, n):
        if not np.isfinite(X[d, h]).all(): continue
        w = X[max(0, d - 250):d, h]; w = w[np.isfinite(w).all(1)]
        if len(w) >= 60: S[d, h] = norm.ppf(((w < X[d, h]).sum(0) + .5 * (w == X[d, h]).sum(0) + .5) / (len(w) + 1))
use = has & (S != 0).any(2) & (np.where(np.isfinite(y), y, 0) != 0); dd = np.nonzero(use)[0]; s = S[use]; e = y[use] * (g.integers(0, 2, n) * 2. - 1)[dd]; s0 = np.sqrt((e ** 2).mean()); N = len(e)
p = s[:, PR]; b = np.searchsorted(norm.ppf(np.arange(1, 20) / 20), p, side="right"); pq = [s[:, i] * s[:, j] if i != j else abs(s[:, i]) for i in range(F) for j in range(i, F) if (i, j) != (PR, PR)]
BASE = [(b[:, None] == np.arange(20)).astype(float), p[:, None], p[:, None] ** 3, np.delete(s, PR, 1)] + ([] if FAM == "คู่" else [np.stack(pq, 1)]); W = np.linalg.svd(np.hstack(BASE), full_matrices=False)[0]; res = lambda A: A - W @ (W.T @ A); unit = lambda A: A / np.sqrt((A ** 2).mean(0)); T3 = list(combinations(range(F), 3))
D2 = ((s[g.integers(0, N, 4000)] - s[g.integers(0, N, 4000)]) ** 2).sum(1); om = g.normal(size=(F, 600)) / np.sqrt(np.median(D2) / 2)
raw = {"คู่": lambda: np.stack(pq, 1), "สาม": lambda: np.stack([s[:, i] * s[:, j] * s[:, k] for i, j, k in T3], 1), "ครบ": lambda: np.stack([s[:, i] * s[:, j] * s[:, k] for i, j, k in T3] + [abs(s[:, i]) * s[:, j] for i in range(F) for j in range(F) if (i, j) != (PR, PR)], 1), "สุ่ม": lambda: np.cos(s @ om + g.uniform(0, 2 * np.pi, 600))}
T0 = unit(res(raw["สาม" if FAM == "สุ่ม" else FAM]())); U = T0 if FAM != "สุ่ม" else unit(res(raw["สุ่ม"]())); print(f"{FAM} {U.shape[1]} คะแนน · {n} วัน · {N} เหตุการณ์ · {time.time() - t0:.0f} วิ", flush=True)


def tree():
    """ผลรวมของต้นไม้สุ่มลึก 3 (ตัวแปรต่างกันสามตัว จุดตัดสุ่ม ใบ ±) 20 ต้น"""
    v = np.zeros(N)
    for _ in range(20): i = g.choice(F, 3, False); c = g.normal(0, .6, 3); v += g.normal(size=8)[((s[:, i] > c) * (1, 2, 4)).sum(1)]
    return v


def region(): i = g.choice(F, 3, False); q = g.choice((-1., 1.), 3); a = s[:, i] * q; return (a > .5).all(1) * 1. - (a < -.5).all(1)


EIG = np.linalg.eigh(T0.T @ T0 / N); WH = EIG[1] / np.sqrt(np.maximum(EIG[0], EIG[0].max() * 1e-6))
def diffuse(): return T0 @ (WH @ g.normal(size=WH.shape[1]))


def daily(v): c = np.zeros((n, U.shape[1])); np.add.at(c, dd, U * v[:, None]); return c
def stats(c): C = c.T @ c; z = c.sum(0); d = np.diag(C); return [z @ np.linalg.solve(C + np.diag(lam * d), z) if lam < 2 else (abs(z) / np.sqrt(d)).max() for lam in LAM]


LAM = (0, 1, 2); c0 = daily(e); C = c0.T @ c0; z0 = (g.integers(0, 2, (6000, n)) * 2. - 1) @ c0; CUT = []
for lam in LAM[:2]: Q = np.linalg.cholesky(np.linalg.inv(C + lam * np.diag(np.diag(C)))); CUT.append(np.quantile(((z0 @ Q) ** 2).sum(1), .95))
CUT.append(np.quantile((abs(z0) / np.sqrt(np.diag(C))).max(1), .95)); print(f"เกณฑ์ max|t| {CUT[2]:.2f} · จับได้ 80% ที่ corr (0.84 + เกณฑ์) × se ราย ช่อง: " + " / ".join(f"{x:.3f}" for x in np.quantile((CUT[2] + .84) * np.sqrt(np.diag(C)) / (N * s0), (0, .1, .5, .9, 1))) + " (ต่ำสุด 10% กลาง 90% สูงสุด)", flush=True)
SIG = [("กระจาย", diffuse), ("ชุดเดียว", lambda: T0[:, g.integers(T0.shape[1])])] + ([] if FAM == "คู่" else [("บริเวณสามเงื่อนไข", region), ("ต้นไม้ลึก 3 × 20", tree)])
for nm, f in SIG:
    hit = {r: np.zeros(len(LAM)) for r in (.03, .04, .05, .07)}
    for _ in range(REP):
        a = daily(unit(res(f()[:, None]))[:, 0] * s0); q = (g.integers(0, 2, n) * 2. - 1)[:, None] * c0
        for r in hit: hit[r] += np.array(stats(q + r * a)) > CUT
    print(f"{nm}: " + " · ".join(f"corr {r} " + "/".join(f"{x / REP:.2f}" for x in h) for r, h in hit.items()) + f" (λ 0 / λ 1 / max|t| · {REP} ครั้ง) · {time.time() - t0:.0f} วิ", flush=True)
