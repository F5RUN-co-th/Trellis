# -*- coding: utf-8 -*-
"""ms1_diffuse — MS-1 post-hoc: ในช่วง 06–21 ช่องที่ |t| > 2 มี 14 จาก 68 เป็นลบทั้งหมด · ผลเดี่ยวของตัวแปร (คงที่ หรือกลับทิศตามเวลา) ทำให้เกิดแบบนี้ได้บ่อยแค่ไหน (sim · SEARCH · ผลสลับเครื่องหมายทั้งวันแล้วใส่ผลเดี่ยวที่รู้ค่า)
usage: ms1_diffuse.py <Scripts> <npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, ms1_states as S1
D = S1.D; X = D.load(sys.argv[2:]); g = np.random.default_rng(20270215); Y = S1.outcome(X["P"], X["R"]); Z, S, A = S1.scores(X["X"], X["E"], X["R"]); n, B, K = len(Y), 4000, 14
live = (Z[..., 0] != 0) & (Y[:, S1.K:] != 0); s0 = np.sqrt((Y[:, S1.K:][live] ** 2).mean()); T0 = S1.parts(A, Y)[0][:, :68]; assert all(c[0] == "06–21" for c in S1.CELLS[:68])


def load(x): v = np.where(live, x, 0.); v = np.where(live, v - v[live].mean(), 0.); o = np.zeros_like(Y); o[:, S1.K:] = v * s0 / np.sqrt((v[live] ** 2).mean()); return S1.parts(A, o)[0][:, :68]


def rate(Ls, L, r):
    T = g.integers(0, 2, (B, n)) * 2. - 1; P = [np.ones((B, n)) if L is None else g.choice([-1., 1.], (B, 1)) * np.cumprod(np.where(g.random((B, n)) < 1 / L, -1., 1.), 1) for _ in Ls]
    num = T @ T0 + (r * sum(p @ l for p, l in zip(P, Ls)) if Ls else 0); sq = (T0 ** 2).sum(0) + (2 * r * sum((T * p) @ (T0 * l) for p, l in zip(P, Ls)) + r * r * sum((p * q) @ (l * k) for p, l in zip(P, Ls) for q, k in zip(P, Ls)) if Ls else 0)
    t = num / np.sqrt(sq); return ((np.abs(t) > 2).sum(1) >= K).mean(), (np.maximum((t < -2).sum(1), (t > 2).sum(1)) >= K).mean()


p = lambda nm, v: print(f"{nm}: ≥ {K} ช่อง {v[0]:.4f} · ≥ {K} ช่องฝั่งเดียว {v[1]:.4f}", flush=True); print(f"{B} ครั้งต่อแถว"); p("ไม่มีผล", rate([], None, 0))
one = {f: load(Z[..., D.NAMES.index(f)]) for f in ("posrange", "ret60", "vol30", "ret5", "slope60")}; trio = [one[f] for f in ("posrange", "ret60", "vol30")]
for r in (.03, .05):
    for L in (None, 250, 60): v = [rate([l], L, r) for l in one.values()]; p(f"ผลเดี่ยว corr {r} {'คงที่' if L is None else f'กลับเฉลี่ย {L} วัน'} (สูงสุดจาก {len(one)} ตัวแปร)", np.max(v, 0)); p(f"สามตัวพร้อมกัน corr {r} {'คงที่' if L is None else f'กลับเฉลี่ย {L} วัน'}", rate(trio, L, r))
