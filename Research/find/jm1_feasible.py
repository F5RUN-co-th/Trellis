# -*- coding: utf-8 -*-
"""jm1_feasible — ก่อนเขียน card: ถ้าสัญญาณอ่อนกระจายอยู่ในตัวแปรรายชั่วโมงหลายตัว ตัวทำนายรวมแบบเดินหน้า (ridge · ใช้เฉพาะวันก่อนหน้า) จับได้ดีกว่าการทดสอบทีละตัวแปรไหม
SEARCH 2012–2020 · sim · 06–21 · ผลสลับเครื่องหมายทั้งวันเสมอ แล้วใส่สัญญาณที่รู้ค่า · ไม่คำนวณหรือพิมพ์ผลจริง
r = corr รวมของสัญญาณจริงกับ y · กระจาย = ทิศสุ่มใน 17 ตัวแปรหลังทำให้ไม่สัมพันธ์กัน · เดี่ยว = posrange ตัวเดียว
usage: jm1_feasible.py <Scripts> <npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, nl1_pairs as N1
D = N1.D; X = D.load(sys.argv[2:]); g = np.random.default_rng(20270301); y = (X["P"][..., 0] - X["P"][..., 1]) / X["R"][:, None]; y = np.where(np.isfinite(y), y, 0)[:, len(D.OPEN):]; Z = D.trail(X["X"]); n, F = len(y), Z.shape[2]
live = (Z[..., 0] != 0) & (y != 0); Z = Z * live[..., None]; c = np.einsum("dsk,ds->dk", Z, y); H = np.einsum("dsi,dsj->dij", Z, Z); G = np.cumsum(H, 0); m = live.sum(); s0 = np.sqrt((y[live] ** 2).mean()); B, START, STEP = 1000, 500, 60
cuts = list(range(START, n, STEP)) + [n]; V, U = np.linalg.eigh(G[-1] / m); white = U / np.sqrt(np.maximum(V, 1e-9)); print(f"{n} วัน · {m} เหตุการณ์ · ค่าลักษณะเฉพาะของ 17 ตัวแปร {V.min():.4f}–{V.max():.2f}")


def sims(kind, r):                                        # → ผลรวมรายวันต่อตัวแปร (B, วัน, ตัวแปร)
    C = (g.integers(0, 2, (B, n, 1)) * 2. - 1) * c
    if r:
        w = np.zeros((B, F)); q = g.normal(size=(B, F))
        if kind == "กระจาย": w = q / np.linalg.norm(q, axis=1)[:, None] @ white.T
        else: i = D.NAMES.index("posrange"); w[:, i] = 1 / np.sqrt(G[-1][i, i] / m)
        C = C + r * s0 * np.einsum("dij,bj->bdi", H, w)
    return C


def stats(C, lam):                                        # t ของตัวทำนายรวมนอกตัวอย่าง (ด้านเดียว) · max|t| ทีละตัวแปรบนทุกวัน
    A = np.cumsum(C, 1); P = []
    for a, b in zip(cuts[:-1], cuts[1:]): be = np.linalg.solve(G[a - 1] + lam * np.trace(G[a - 1]) / F * np.eye(F), A[:, a - 1].T).T; P.append(np.einsum("bdi,bi->bd", C[:, a:b], be) / np.sqrt(np.einsum("bi,ij,bj->b", be, G[a - 1] / a, be))[:, None])
    P = np.concatenate(P, 1); return P.sum(1) / np.sqrt((P ** 2).sum(1)), np.abs(C.sum(1) / np.sqrt((C ** 2).sum(1))).max(1)


L = (.01, .1, 1.); z = sims("", 0); cut = {l: np.quantile(stats(z, l)[0], .95) for l in L}; cm = np.quantile(stats(z, L[0])[1], .95); print("เกณฑ์ 5%: รวม " + " ".join(f"λ{l}={cut[l]:.2f}" for l in L) + f" · ทีละตัวแปร max|t| {cm:.2f} (17 ช่อง ทั้งวัน)", flush=True)
for kind in ("กระจาย", "เดี่ยว"):
    for r in (.02, .03, .04, .05, .06): C = sims(kind, r); print(f"{kind} corr รวม {r}: ตัวทำนายรวมพบ " + " · ".join(f"λ{l} {(stats(C, l)[0] > cut[l]).mean():.2f}" for l in L) + f" · ทีละตัวแปรพบ {(stats(C, L[0])[1] > cm).mean():.2f}", flush=True)
