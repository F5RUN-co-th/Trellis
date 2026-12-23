# -*- coding: utf-8 -*-
"""ms2_leak — ก่อนเขียน card MS-2: (1) ผลเดี่ยวล้วนทำให้คะแนนเดียวของ MS-2 พบผิดบ่อยแค่ไหน (2) ความไวของ DE-2 (posrange 12–16) และ MS-2 ที่ 1,900 วัน ระดับ 5% และ 2.5%
sim · payoff และคะแนนจาก SEARCH 2012–2020 · ผลสลับเครื่องหมายทั้งวันเสมอ แล้วใส่ผลที่รู้ค่า · ไม่คำนวณหรือพิมพ์ผลจริง
รั่ว = อัตรา t เกินเกณฑ์ด้านเดียว 2.5% ฝั่งที่แย่กว่า · ทุกวันที่มี (ไวสุด = เข้มสุด) · 17 ตัวแปร + 4 สภาพตลาด · 20,000 ครั้ง (se ที่ 0.025 = 0.0011)
usage: ms2_leak.py <Scripts> <part leak|power> <npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, ms1_states as S1
from scipy.stats import norm
D = S1.D; X = D.load(sys.argv[3:]); Y = S1.outcome(X["P"], X["R"])[:, S1.K:]; Z, S, A = S1.scores(X["X"], X["E"], X["R"]); A = A["06–21", "ผันผวน20"]; n = len(Y); B = 20000
Q = A[..., [D.NAMES.index(f) for f in ("ret5", "ret15", "ret60", "ret240", "slope60")]]; m = (Q != 0).all(2) & (Y != 0); z = np.where(m, Q.mean(2), 0.); live = (Z[..., 0] != 0) & (Y != 0); s0 = np.sqrt((Y[live] ** 2).mean()); g = np.random.default_rng([20270225, len(sys.argv[2])])


def unit(x): x = np.where(live, x, 0.); x = np.where(live, x - x[live].mean(), 0.); return x * s0 / np.sqrt((x[live] ** 2).mean())


if sys.argv[2] == "leak":
    T0 = (z * Y).sum(1); keep = m.any(1); st = lambda j: live * S[:, j][:, None]
    V = {f: Z[..., k] for k, f in enumerate(D.NAMES)} | {s: st(j) for j, s in enumerate(S1.ST)}; C = 1.96; lin = {k: (z * unit(v)).sum(1) for k, v in V.items()}; sq = {k: (z * unit(v ** 2)).sum(1) for k, v in V.items()}
    five = ("ret5", "ret15", "ret60", "ret240", "slope60"); lin["ห้าตัวพร้อมกัน"] = (z * unit(sum(V[f] for f in five))).sum(1); sq["ห้าตัวพร้อมกัน"] = (z * unit(sum(V[f] for f in five) ** 2)).sum(1); sq["ห้าตัวพร้อมกัน |x|x"] = (z * unit((lambda q: q * np.abs(q))(sum(V[f] for f in five)))).sum(1)
    def rate(l, L, r):
        o = []
        for _ in range(B // 2000):
            e = (g.integers(0, 2, (2000, n)) * 2. - 1) * T0; p = 1. if L is None else g.choice([-1., 1.], (2000, 1)) * np.cumprod(np.where(g.random((2000, n)) < 1 / L, -1., 1.), 1); v = e + r * p * l; t = v.sum(1) / np.sqrt((v ** 2).sum(1)); o.append([(t > C).mean(), (t < -C).mean()])
        return max(np.mean(o, 0))
    print(f"{keep.sum()} วัน · ไม่มีผล {rate(0 * T0, None, 0):.4f}", flush=True)
    for r in (.05, .08):
        for nm, F, L in (("เส้นตรงคงที่", lin, None), ("เส้นตรงกลับเฉลี่ย 250 วัน", lin, 250), ("เส้นตรงกลับเฉลี่ย 60 วัน", lin, 60), ("โค้งคงที่", sq, None)):
            v = sorted(((rate(l, L, r), k) for k, l in F.items()), reverse=True); print(f"corr {r} {nm}: สูงสุด " + " · ".join(f"{k} {a:.3f}" for a, k in v[:3]) + f" · กลาง {np.median([a for a, _ in v]):.3f}", flush=True)
else:
    x = Z[:, 6:11, D.NAMES.index("posrange")]; y = Y[:, 6:11]; k = (x != 0) & (y != 0); W = {"DE-2 posrange 12–16": (np.where(k, x, 0), y, k), "MS-2 คะแนนเดียว 06–21": (z, Y, m)}
    for nm, (x, y, k) in W.items():
        T0 = (x * y).sum(1); l = (x * x).sum(1) * np.sqrt((y[k] ** 2).mean() / (x[k] ** 2).mean()); d = np.flatnonzero(k.any(1))
        for q in (1200, 1900):
            i = [d[np.argpartition(g.random((1000, len(d))), q - 1, 1)[:, :q]] for _ in range(B // 1000)]
            for r in (0, .02, .03, .042, .059): t = np.concatenate([(lambda v: v.sum(1) / np.sqrt((v ** 2).sum(1)))((g.integers(0, 2, j.shape) * 2. - 1) * T0[j] + r * l[j]) for j in i]); print(f"{nm} · {q} วัน · corr {r}: 5% {(t > norm.ppf(.95)).mean():.3f} · 2.5% {(t > norm.ppf(.975)).mean():.3f}", flush=True)
