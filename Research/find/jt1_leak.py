# -*- coding: utf-8 -*-
"""jt1_leak — ก่อนเขียน card JT-1: การทดสอบตัวแปรร่วมกัน 16 ตัว หลังหัก posrange (CLAIM-0024) ออก รั่วจาก posrange เท่าไร และไวเท่าไร
SEARCH 2012–2020 · sim · 06–21 · ผลสลับเครื่องหมายทั้งวันเสมอ แล้วใส่สัญญาณที่รู้ค่า · ไม่คำนวณหรือพิมพ์ผลจริง
สถิติ = zᵀ S⁻¹ z ของตัวแปรที่เหลือ · หัก = OLS ของคะแนนบน (ก) posrange (ข) posrange แยกช่วง 06–11/12–16/17–21 · เกณฑ์มาจากการสลับเครื่องหมาย
usage: jt1_leak.py <Scripts> <npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, nl1_pairs as N1
D = N1.D; X = D.load(sys.argv[2:]); g = np.random.default_rng(20270301); y = (X["P"][..., 0] - X["P"][..., 1]) / X["R"][:, None]; y = np.where(np.isfinite(y), y, 0)[:, len(D.OPEN):]; Z = D.trail(X["X"]); n, F = len(y), Z.shape[2]
live = (Z[..., 0] != 0) & (y != 0); Z = Z * live[..., None]; c = np.einsum("dsk,ds->dk", Z, y); H = np.einsum("dsi,dsj->dij", Z, Z); G = np.cumsum(H, 0); m = live.sum(); s0 = np.sqrt((y[live] ** 2).mean()); B = 1000
V, U = np.linalg.eigh(G[-1] / m); white = U / np.sqrt(np.maximum(V, 1e-9)); print(f"{n} วัน · {m} เหตุการณ์ · ค่าลักษณะเฉพาะของ 17 ตัวแปร {V.min():.4f}–{V.max():.2f}")


I = D.NAMES.index("posrange"); K = [i for i in range(F) if i != I]; hr = np.arange(y.shape[1]) + 6; assert y.shape[1] == 16, y.shape; seg = np.digitize(hr, [12, 17]); yr = X["yr"]; x1 = Z[..., I]
def design(kind): return x1[..., None] if kind == "ก" else np.stack([x1 * (seg == q) for q in range(3)], 2)
def resid(kind): q = design(kind); A, W = q[live], Z[live][:, K]; out = np.zeros(Z.shape[:2] + (len(K),)); out[live] = W - A @ np.linalg.lstsq(A, W, rcond=None)[0]; return out
R = {k: resid(k) for k in ("ก", "ข")}; cR = {k: np.einsum("dsk,ds->dk", v, y) for k, v in R.items()}


def stat(C): z = C.sum(1); S = np.einsum("bdi,bdj->bij", C, C); return np.einsum("bi,bi->b", z, np.linalg.solve(S, z[..., None])[..., 0])


def lift(k, kind, r, b):
    """→ ส่วนที่สัญญาณเพิ่มในผลรวมรายวัน (b, วัน, 16) · corr r กับ y บนแถวที่ใส่"""
    if kind == "กระจาย": q = g.normal(size=(b, F)); return r * s0 * np.einsum("dik,bk->bdi", np.einsum("dsi,dsk->dik", R[k], Z), q / np.linalg.norm(q, axis=1)[:, None] @ white.T)
    i = D.NAMES.index(kind) if kind in D.NAMES else I; on = {"posrange 12–16": seg == 1, "posrange 06–16": seg < 2}.get(kind, np.ones(16, bool))[None] * np.ones((n, 1)); on = on * {"posrange 2013–14": np.isin(yr, (2013, 2014)), "posrange กลับทิศปี 2016": np.where(yr < 2016, 1, -1)}.get(kind, np.ones(n))[:, None]
    return r * s0 * np.einsum("dsi,ds->di", R[k], Z[..., i] * on)[None] / np.sqrt((Z[..., i][live] ** 2).mean())


def draws(k, kind, r, reps=4, b=500): return np.concatenate([stat((g.integers(0, 2, (b, n, 1)) * 2. - 1) * cR[k] + (lift(k, kind, r, b) if r else 0)) for _ in range(reps)])


cut = {k: np.quantile(draws(k, "", 0, 20), .95) for k in R}; print("เกณฑ์ 5% (null 10,000 ครั้ง): " + " · ".join(f"{k} {v:.2f}" for k, v in cut.items()), flush=True)
def line(tag, kind, r): print(f"{tag} · {kind} corr {r}: " + " · ".join(f"หัก {k} {(draws(k, kind, r) > cut[k]).mean():.3f}" for k in R), flush=True)
for kind in ("posrange", "posrange 12–16", "posrange 06–16", "posrange 2013–14", "posrange กลับทิศปี 2016"):
    for r in (.06, .1): line("รั่ว", kind, r)
for kind in ("กระจาย", "ret60", "dist_pdh"):
    for r in (.02, .03, .04, .05): line("ไว", kind, r)
