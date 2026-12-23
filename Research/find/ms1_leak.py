# -*- coding: utf-8 -*-
"""ms1_leak — MS-1 ก่อน freeze: ผลเดี่ยวที่เปลี่ยนตามเวลาหรือโค้ง ถูกนับเป็น "ขึ้นกับสภาพตลาด" บ่อยแค่ไหน เทียบวิธีหักผลเดี่ยว (sim · SEARCH 2012–2020 · ผลสลับเครื่องหมายทั้งวันเสมอ)
วิธีหัก: past = สัมประสิทธิ์จากวันก่อนหน้า (DRAFT 1) · K = แบ่งวันเป็น K ช่วงเท่ากัน หักด้วยสัมประสิทธิ์ของช่วงนั้นเอง (ใช้เฉพาะตัวแปร ไม่ใช้ผล) ผลเดี่ยวเส้นตรงที่คงที่ภายในช่วงจึงรั่วเป็นศูนย์
usage: ms1_leak.py <Scripts> <npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, ms1_states as S1
D = S1.D; X = D.load(sys.argv[2:]); g = np.random.default_rng(20270211); Y = S1.outcome(X["P"], X["R"]); Z, S, A0 = S1.scores(X["X"], X["E"], X["R"]); n = len(Y); N = 4000; B = 2000


def block(K):
    A = {}; e = np.arange(K + 1) * n // K
    for j, s in enumerate(S1.ST):
        Q = D.trail(S1.raw(Z, S[:, j])); W = np.concatenate([np.ones(Z.shape[:2] + (1,)), Z, np.broadcast_to(S[:, j][:, None, None], Z.shape[:2] + (1,))], 2)
        for w, c in S1.WINS:
            O = np.zeros_like(Q[:, c])
            for a, b in zip(e[:-1], e[1:]):
                q, x = Q[a:b, c], W[a:b, c]; m = (q != 0).any(2)
                if m.sum() > x.shape[2]: o = np.zeros_like(q); o[m] = q[m] - x[m] @ np.linalg.lstsq(x[m], q[m], rcond=None)[0]; O[a:b] = o
            A[w, s] = O
    return A


live = (Z[..., 0] != 0) & (Y[:, S1.K:] != 0); col = lambda f: Z[..., D.NAMES.index(f)]; full = np.zeros_like(Y)
def shape(x): v = np.where(live, x, 0.); v = np.where(live, v - v[live].mean(), 0.); o = full.copy(); o[:, S1.K:] = v * np.sqrt((Y[:, S1.K:][live] ** 2).mean() / (v[live] ** 2).mean()); return o      # ขนาด 1 = corr 1
BASE = {"posrange": shape(col("posrange")), "ret60": shape(col("ret60")), "ทิศแนวโน้ม20": shape(np.broadcast_to(S[:, 2][:, None], live.shape)), "ผันผวน20": shape(np.broadcast_to(S[:, 0][:, None], live.shape))}
CURVE = {"posrange โค้ง": shape(col("posrange") ** 2), "ret60 โค้ง": shape(col("ret60") ** 2)}
rand = lambda L: g.choice([-1., 1.], (B, 1)) * np.cumprod(np.where(g.random((B, n)) < 1 / L, -1., 1.), 1)
year = X["yr"] - X["yr"].min(); PAT = {"คงที่": lambda: np.ones((B, n)), "กลับทุกปี": lambda: np.tile(1. - 2 * (year % 2), (B, 1)), "กลับสุ่มเฉลี่ย 250 วัน": lambda: rand(250), "กลับสุ่มเฉลี่ย 60 วัน": lambda: rand(60)}
CASES = [(f, p) for f in BASE for p in PAT] + [(f, "คงที่") for f in CURVE]; OUT = {}
for nm, A in [("past", A0)] + [(K, block(K)) for K in (1, 9, 18)]:
    T0, Nn = S1.parts(A, Y); M = D.null(T0, g, N); cut = np.quantile(M, .95); d = S1.detect(T0, Nn, M); q = len(S1.ST) * S1.NF
    def rate(L, p, r):
        T = (g.integers(0, 2, (B, n)) * 2. - 1); num = T @ T0; sq = (T0 ** 2).sum(0)[None]
        if L is not None: w = r * p; num = num + w @ L; sq = sq + 2 * r * (T * p) @ (T0 * L) + r * r * (L ** 2).sum(0)
        return (np.abs(num / np.sqrt(sq)).max(1) > cut).mean()
    print(f"\n[{nm}] เกณฑ์ {cut:.2f} · ไม่มีผล พบ {rate(None, None, 0):.3f} · จับได้กลาง " + " · ".join(f"{w} {np.median(d[i * q:(i + 1) * q]):.3f} (ไวถึงคุ้มทุน {(d[i * q:(i + 1) * q] <= S1.BE[w]).sum()}/{q})" for i, (w, _) in enumerate(S1.WINS)), flush=True); worst = 0
    for f, p in CASES: L = S1.parts(A, {**BASE, **CURVE}[f])[0]; v = [rate(L, PAT[p](), r) for r in (.05, .08)]; worst = max(worst, v[0]); print(f"  {f} · {p}: corr 0.05 พบ {v[0]:.3f} · 0.08 พบ {v[1]:.3f}", flush=True)
    OUT[nm] = worst; print(f"  สูงสุดที่ 0.05: {worst:.3f} · {'ผ่าน' if worst <= .1 + 2 * np.sqrt(.09 / B) else 'ไม่ผ่าน'} (เพดาน {.1 + 2 * np.sqrt(.09 / B):.3f})", flush=True)
