# -*- coding: utf-8 -*-
"""ms1_leak2 — MS-1: อัตราพบผลลวงของวิธีหักที่ใช้จริง (ms1_states.rest) จากผลเดี่ยวทุกตัวแปร หลายตัวพร้อมกัน และแบบโค้ง (sim · SEARCH 2012–2020 · ผลสลับเครื่องหมายทั้งวันเสมอ · ใส่ทั้งวัน 06–21)
usage: ms1_leak2.py <Scripts> <ส่วน 0|1|2> <npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, ms1_states as S1
D = S1.D; X = D.load(sys.argv[3:]); part = int(sys.argv[2]); g = np.random.default_rng([20270212, part]); Y = S1.outcome(X["P"], X["R"]); Z, S, A = S1.scores(X["X"], X["E"], X["R"]); n, B = len(Y), 2000
live = (Z[..., 0] != 0) & (Y[:, S1.K:] != 0); s0 = np.sqrt((Y[:, S1.K:][live] ** 2).mean()); T0, _ = S1.parts(A, Y); cut = np.quantile(D.null(T0, g, 4000), .95)


def load(x):                                              # ส่วนที่ผลเดี่ยวขนาด corr 1 เพิ่มให้แต่ละช่อง ต่อวัน
    v = np.where(live, x, 0.); v = np.where(live, v - v[live].mean(), 0.); o = np.zeros_like(Y); o[:, S1.K:] = v * s0 / np.sqrt((v[live] ** 2).mean()); return S1.parts(A, o)[0]


def rate(Ls, L, r):                                       # L = จำนวนวันเฉลี่ยระหว่างการกลับทิศ (None = คงที่) · แต่ละตัวแปรกลับแยกกัน
    T = g.integers(0, 2, (B, n)) * 2. - 1; P = [np.ones((B, n)) if L is None else g.choice([-1., 1.], (B, 1)) * np.cumprod(np.where(g.random((B, n)) < 1 / L, -1., 1.), 1) for _ in Ls]
    num = T @ T0 + r * sum(p @ l for p, l in zip(P, Ls)); sq = (T0 ** 2).sum(0) + 2 * r * sum((T * p) @ (T0 * l) for p, l in zip(P, Ls)) + r * r * sum((p * q) @ (l * k) for p, l in zip(P, Ls) for q, k in zip(P, Ls)); return (np.abs(num / np.sqrt(sq)).max(1) > cut).mean()


one = {f: load(Z[..., i]) for i, f in enumerate(D.NAMES)}; sq = {f: load(Z[..., i] ** 2) for i, f in enumerate(D.NAMES)}; trio = [one[f] for f in ("posrange", "ret60", "vol30")]
print(f"เกณฑ์ {cut:.2f} · {B} ครั้งต่อค่า · se ≤ {.5 / np.sqrt(B):.3f}", flush=True)
for nm, M, L in ([("ตัวแปรเดียว คงที่", one, None)], [("ตัวแปรเดียว กลับเฉลี่ย 250 วัน", one, 250)], [("ตัวแปรเดียว กลับเฉลี่ย 60 วัน", one, 60)])[part] + ([("กำลังสอง คงที่", sq, None)] if part == 0 else []):
    for r in (.05, .08): v = {f: rate([l], L, r) for f, l in M.items()}; k = sorted(v, key=v.get)[::-1]; print(f"{nm} corr {r}: " + " · ".join(f"{f} {v[f]:.3f}" for f in k[:4]) + f" · กลาง {np.median(list(v.values())):.3f}", flush=True)
for L in ((), (250,), (60,))[part]:
    for r in (.05, .08): print(f"posrange+ret60+vol30 พร้อมกัน กลับแยกกันเฉลี่ย {L} วัน corr {r} ต่อตัว: {rate(trio, L, r):.3f}", flush=True)
