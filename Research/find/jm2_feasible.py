# -*- coding: utf-8 -*-
"""jm2_feasible — ต่อจาก jm1_feasible: ทดสอบทุกตัวแปรร่วมกันทั้งช่วง (ไม่เดินหน้า) จับสัญญาณอ่อนที่กระจายได้ดีกว่าการทดสอบทีละตัวแปรไหม
SEARCH 2012–2020 · sim · 06–21 · ผลสลับเครื่องหมายทั้งวันเสมอ แล้วใส่สัญญาณที่รู้ค่า · ไม่คำนวณหรือพิมพ์ผลจริง
ร่วม = zᵀ S⁻¹ z (S = ผลรวมกำลังสองรายวัน) · บวก = Σ t² · 5 แกน = แบบร่วมบน 5 แกนที่ใหญ่สุดของตัวแปร · สองทาง = p ต่ำสุดของ (max|t|, ร่วม) ปรับแล้ว
usage: jm2_feasible.py <Scripts> <npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, nl1_pairs as N1
D = N1.D; X = D.load(sys.argv[2:]); g = np.random.default_rng(20270301); y = (X["P"][..., 0] - X["P"][..., 1]) / X["R"][:, None]; y = np.where(np.isfinite(y), y, 0)[:, len(D.OPEN):]; Z = D.trail(X["X"]); n, F = len(y), Z.shape[2]
live = (Z[..., 0] != 0) & (y != 0); Z = Z * live[..., None]; c = np.einsum("dsk,ds->dk", Z, y); H = np.einsum("dsi,dsj->dij", Z, Z); G = np.cumsum(H, 0); m = live.sum(); s0 = np.sqrt((y[live] ** 2).mean()); B = 1000
V, U = np.linalg.eigh(G[-1] / m); white = U / np.sqrt(np.maximum(V, 1e-9)); print(f"{n} วัน · {m} เหตุการณ์ · ค่าลักษณะเฉพาะของ 17 ตัวแปร {V.min():.4f}–{V.max():.2f}")


def sims(kind, r):                                        # → ผลรวมรายวันต่อตัวแปร (B, วัน, ตัวแปร)
    C = (g.integers(0, 2, (B, n, 1)) * 2. - 1) * c
    if r:
        w = np.zeros((B, F)); q = g.normal(size=(B, F))
        if kind == "กระจาย": w = q / np.linalg.norm(q, axis=1)[:, None] @ white.T
        else: i = D.NAMES.index("posrange"); w[:, i] = 1 / np.sqrt(G[-1][i, i] / m)
        C = C + r * s0 * np.einsum("dij,bj->bdi", H, w)
    return C


TOP = white[:, -5:]


def stats(C):
    z = C.sum(1); S = np.einsum("bdi,bdj->bij", C, C); q = C @ TOP; zq = q.sum(1); SQ = np.einsum("bdi,bdj->bij", q, q); t2 = z ** 2 / np.einsum("bii->bi", S)
    return np.stack([np.sqrt(t2.max(1)), np.einsum("bi,bi->b", z, np.linalg.solve(S, z[..., None])[..., 0]), t2.sum(1), np.einsum("bi,bi->b", zq, np.linalg.solve(SQ, zq[..., None])[..., 0])], 1)


NAME = ("ทีละตัว max|t|", "ร่วม", "บวก", "5 แกน"); null = np.concatenate([stats(sims("", 0)) for _ in range(4)]); cut = np.quantile(null, .95, 0); srt = np.sort(null, 0)
def pv(s): return 1 - np.stack([np.searchsorted(srt[:, i], s[:, i]) for i in range(s.shape[1])], 1) / len(srt)
two = np.quantile(pv(null)[:, [0, 1]].min(1), .05); print("เกณฑ์ 5%: " + " · ".join(f"{a} {b:.2f}" for a, b in zip(NAME, cut)) + f" · สองทาง p {two:.4f} (null 4,000 ครั้ง)", flush=True)
for kind in ("กระจาย", "เดี่ยว"):
    for r in (.02, .03, .04, .05, .06): s = stats(sims(kind, r)); print(f"{kind} corr รวม {r}: " + " · ".join(f"{a} {v:.2f}" for a, v in zip(NAME, (s > cut).mean(0))) + f" · สองทาง {(pv(s)[:, [0, 1]].min(1) <= two).mean():.2f}", flush=True)
