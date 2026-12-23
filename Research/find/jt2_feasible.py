# -*- coding: utf-8 -*-
"""jt2_feasible — ก่อนเขียน card JT-1: ทดสอบผลคูณทุกคู่ของตัวแปรร่วมกัน (153 คู่ รวมกำลังสอง) หลังหักตัวแปรเดี่ยว 17 ตัว ไวและรั่วเท่าไร
SEARCH 2012–2020 · sim · 06–21 · ผลสลับเครื่องหมายทั้งวันเสมอ แล้วใส่สัญญาณที่รู้ค่า · ไม่คำนวณหรือพิมพ์ผลจริง
สถิติ = zᵀ S⁻¹ z · หัก = OLS ทั้งช่วงบนตัวแปรเดี่ยว 17 ตัวและค่าคงที่ · รวม = p ต่ำสุดของ (เดี่ยว 16 ตัวหลังหัก posrange, คู่) ปรับแล้ว
usage: jt2_feasible.py <Scripts> <npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, nl1_pairs as N1
D = N1.D; X = D.load(sys.argv[2:]); g = np.random.default_rng(20270301); y = (X["P"][..., 0] - X["P"][..., 1]) / X["R"][:, None]; y = np.where(np.isfinite(y), y, 0)[:, len(D.OPEN):]; Z = D.trail(X["X"]); n, F = len(y), Z.shape[2]
live = (Z[..., 0] != 0) & (y != 0); Z = Z * live[..., None]; c = np.einsum("dsk,ds->dk", Z, y); H = np.einsum("dsi,dsj->dij", Z, Z); G = np.cumsum(H, 0); m = live.sum(); s0 = np.sqrt((y[live] ** 2).mean()); B = 1000
V, U = np.linalg.eigh(G[-1] / m); white = U / np.sqrt(np.maximum(V, 1e-9)); print(f"{n} วัน · {m} เหตุการณ์ · ค่าลักษณะเฉพาะของ 17 ตัวแปร {V.min():.4f}–{V.max():.2f}")


I = D.NAMES.index("posrange"); K = [i for i in range(F) if i != I]; hr = np.arange(y.shape[1]) + 6; assert y.shape[1] == 16, y.shape; seg = np.digitize(hr, [12, 17]); yr = X["yr"]; x1 = Z[..., I]
PR = [(i, j) for i in range(F) for j in range(i, F)]; A, W = np.c_[Z[live], np.ones(m)], np.stack([Z[live][:, i] * Z[live][:, j] for i, j in PR], 1)
def put(W): out = np.zeros(Z.shape[:2] + (W.shape[1],)); out[live] = W; return out
Q = put(W - A @ np.linalg.lstsq(A, W, rcond=None)[0]); L1 = put(Z[live][:, K] - x1[live][:, None] @ np.linalg.lstsq(x1[live][:, None], Z[live][:, K], rcond=None)[0]); cQ, cL = (np.einsum("dsk,ds->dk", v, y) for v in (Q, L1))
ev = np.linalg.eigvalsh(np.corrcoef(Q[live].T)); print(f"{len(PR)} คู่ · ค่าลักษณะเฉพาะ {ev[0]:.4f}–{ev[-1]:.1f}", flush=True); V2, U2 = np.linalg.eigh(Q[live].T @ Q[live] / m); W2 = U2 / np.sqrt(np.maximum(V2, 1e-9))


def T2(c): z = c.sum(0); return z @ np.linalg.solve(c.T @ c, z)
def null(c, B=20000): S = np.linalg.cholesky(np.linalg.inv(c.T @ c)); return np.concatenate([((((g.integers(0, 2, (1000, n)) * 2. - 1) @ c) @ S) ** 2).sum(1) for _ in range(B // 1000)])


NL, NQ = np.sort(null(cL)), np.sort(null(cQ)); f = g.integers(0, 2, (20000, n)) * 2. - 1; SL, SQ = (np.linalg.cholesky(np.linalg.inv(c.T @ c)) for c in (cL, cQ)); pj = np.minimum(1 - np.searchsorted(NL, ((f @ cL @ SL) ** 2).sum(1)) / 2e4, 1 - np.searchsorted(NQ, ((f @ cQ @ SQ) ** 2).sum(1)) / 2e4); two = np.quantile(pj, .05); print(f"เกณฑ์ 5%: เดี่ยว {np.quantile(NL, .95):.1f} · คู่ {np.quantile(NQ, .95):.1f} · รวม p {two:.4f}", flush=True)


def run(tag, make, r, B=1000):
    a = np.zeros((B, 2))
    for b in range(B): s, x = g.integers(0, 2, (n, 1)) * 2. - 1, make() * r * s0; a[b] = [1 - np.searchsorted(N, T2(s * c + np.einsum("dsk,ds->dk", v, x))) / 2e4 for N, c, v in ((NL, cL, L1), (NQ, cQ, Q))]
    print(f"{tag} corr {r}: เดี่ยว {(a[:, 0] <= .05).mean():.3f} · คู่ {(a[:, 1] <= .05).mean():.3f} · รวม {(a.min(1) <= two).mean():.3f}", flush=True)


def unit(v): return v / np.sqrt((v[live] ** 2).mean())
def spread(M, W): q = g.normal(size=W.shape[1]); return M @ (W @ (q / np.linalg.norm(q)))
i = D.NAMES.index
for r in (.06, .1): run("รั่ว · posrange", lambda: unit(x1), r); run("รั่ว · posrange กลับทิศปี 2016", lambda: unit(x1 * np.where(yr < 2016, 1, -1)[:, None]), r); run("รั่ว · posrange 06–16", lambda: unit(x1 * (seg < 2)), r)
for r in (.03, .04, .05, .06): run("ไว · คู่กระจาย", lambda: spread(Q, W2), r)
for r in (.03, .05): run("ไว · เดี่ยวกระจาย", lambda: spread(Z, white), r)
for r in (.03, .05): run("ไว · คู่เดียว ret60×vol30" if "vol30" in D.NAMES else "ไว · คู่เดียว ret60²", lambda: unit(Q[..., PR.index(tuple(sorted((i("ret60"), i("vol30") if "vol30" in D.NAMES else i("ret60")))))]), r)
