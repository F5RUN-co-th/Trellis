# -*- coding: utf-8 -*-
"""ms2_block — ลดการรั่วของ MS-2 จากผลเดี่ยวที่กลับทิศช้า: นับความแปรปรวนจากผลรวมเป็นช่วง b วันติดกัน แทนทีละวัน
sim · payoff และคะแนนจาก SEARCH 2012–2020 · ผลสลับเครื่องหมายทั้งวันเสมอ แล้วใส่ผลที่รู้ค่า · ไม่คำนวณหรือพิมพ์ผลจริง
ด้านเดียว 2.5% ฝั่งที่แย่กว่า · เกณฑ์ = Student t ที่ df = จำนวนช่วง − 1 · ไว = พบสัญญาณจริงของ MS-2 · 20,000 ครั้ง
usage: ms2_block.py <Scripts> <npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, ms1_states as S1
from scipy.stats import t as tdist
D = S1.D; X = D.load(sys.argv[2:]); Y = S1.outcome(X["P"], X["R"])[:, S1.K:]; Z, S, A = S1.scores(X["X"], X["E"], X["R"]); A = A["06–21", "ผันผวน20"]; five = ("ret5", "ret15", "ret60", "ret240", "slope60"); ix = [D.NAMES.index(f) for f in five]
Q = A[..., ix]; m = (Q != 0).all(2) & (Y != 0); z = np.where(m, Q.mean(2), 0.); live = (Z[..., 0] != 0) & (Y != 0); s0 = np.sqrt((Y[live] ** 2).mean()); g = np.random.default_rng(20270226); B = 20000


def unit(x): x = np.where(live, x, 0.); x = np.where(live, x - x[live].mean(), 0.); return x * s0 / np.sqrt((x[live] ** 2).mean())


d = np.flatnonzero(m.any(1)); n = len(d); T0 = (z * Y).sum(1)[d]; V = {"ห้าตัวพร้อมกัน": Z[..., ix].sum(2), "slope60": Z[..., D.NAMES.index("slope60")], "pos_x_slope": Z[..., D.NAMES.index("pos_x_slope")]}; L = {k: (z * unit(v)).sum(1)[d] for k, v in V.items()}
own = (z * z).sum(1)[d] * np.sqrt((Y[m] ** 2).mean() / (z[m] ** 2).mean()); BL = (1, 20, 60, 120); ed = {b: np.arange(0, n, b) for b in BL}; cut = {b: tdist.ppf(.975, len(ed[b]) - 1) for b in BL}


def rate(f, two=True):
    o = {b: [] for b in BL}
    for _ in range(B // 2000):
        v = (g.integers(0, 2, (2000, n)) * 2. - 1) * T0 + f()
        for b in BL: s = np.add.reduceat(v, ed[b], 1); t = s.sum(1) / np.sqrt((s ** 2).sum(1)); o[b].append([(t > cut[b]).mean(), (t < -cut[b]).mean() if two else 0])
    return " · ".join(f"{max(np.mean(o[b], 0)):.3f}" for b in BL)


def drift(l, r, P): return lambda: r * l * g.choice([-1., 1.], (2000, 1)) * np.cumprod(np.where(g.random((2000, n)) < 1 / P, -1., 1.), 1)


print(f"{n} วัน · ช่วงละ " + " · ".join(f"{b} วัน" for b in BL)); print("ไม่มีผล:", rate(lambda: 0.), flush=True)
for r in (.02, .03, .04): print(f"ไว corr {r}:", rate(lambda: r * own, False), flush=True)
for P in (500, 250, 60):
    for k, l in L.items(): print(f"รั่ว {k} corr 0.05 กลับเฉลี่ย {P} วัน:", rate(drift(l, .05, P)), flush=True)
