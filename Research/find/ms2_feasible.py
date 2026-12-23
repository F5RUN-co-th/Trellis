# -*- coding: utf-8 -*-
"""ms2_feasible — ก่อนเขียน card MS-2: คะแนนเดียว (ค่าเฉลี่ยคะแนนคู่ ผันผวน20 × ret5, ret15, ret60, ret240, slope60 · 06–21 · ด้านเดียว) จับ corr เท่าไรได้ที่จำนวนปีของข้อมูลใหม่
sim · payoff และคะแนนจาก SEARCH 2012–2020 · ผลสลับเครื่องหมายทั้งวันเสมอ แล้วใส่ corr ที่รู้ค่า · ไม่คำนวณหรือพิมพ์ผลจริงของคะแนนนี้
วันสุ่มแบบไม่ซ้ำจาก SEARCH · อัตราพบที่ corr 0 ต้องใกล้ระดับที่ตั้ง
usage: ms2_feasible.py <Scripts> <npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, ms1_states as S1
from scipy.stats import norm
D = S1.D; X = D.load(sys.argv[2:]); Y = S1.outcome(X["P"], X["R"])[:, S1.K:]; A = S1.scores(X["X"], X["E"], X["R"])[2]["06–21", "ผันผวน20"]
Q = A[..., [D.NAMES.index(f) for f in ("ret5", "ret15", "ret60", "ret240", "slope60")]]; m = (Q != 0).all(2) & (Y != 0); z = np.where(m, Q.mean(2), 0.)
s0 = np.sqrt((Y[m] ** 2).mean()); sz = np.sqrt((z[m] ** 2).mean()); T0 = (z * Y).sum(1); L = (z * z).sum(1) * s0 / sz; days = np.flatnonzero(m.any(1)); g = np.random.default_rng(20270220); B = 20000
c = np.corrcoef(Q[m].T); print(f"{len(days)} วัน · {m.sum()} เหตุการณ์ · corr ระหว่างคะแนนคู่ 5 ตัว {c[np.triu_indices(5, 1)].min():.2f}–{c[np.triu_indices(5, 1)].max():.2f} · {B} ครั้งต่อช่อง")
RS = (0, .02, .025, .03, .04, .05); print("ปี (วัน) · ระดับ | corr " + " | ".join(str(r) for r in RS))
for yrs in (3, 5, 6, 7, 8):
    n = min(int(yrs * 257) - 60, len(days)); num = {r: [] for r in RS}
    for _ in range(B // 1000):
        i = days[np.argpartition(g.random((1000, len(days))), n - 1, 1)[:, :n]]; e = (g.integers(0, 2, i.shape) * 2. - 1) * T0[i]; l = L[i]
        for r in RS: v = e + r * l; num[r].append(v.sum(1) / np.sqrt((v ** 2).sum(1)))
    for a in (.05, .025): print(f"{yrs} ({n}) · {a} | " + " | ".join(f"{(np.concatenate(num[r]) > norm.ppf(1 - a)).mean():.3f}" for r in RS), flush=True)
