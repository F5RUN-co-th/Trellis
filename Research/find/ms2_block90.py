# -*- coding: utf-8 -*-
"""ms2_block90 — เลือกความยาวช่วงของ MS-2: การรั่วทุกแบบใน card §4 และความไว ที่ช่วง 60, 90, 120 วัน
sim · payoff และคะแนนจาก SEARCH 2012–2020 · ผลสลับเครื่องหมายทั้งวันเสมอ แล้วใส่ผลที่รู้ค่า · ไม่คำนวณหรือพิมพ์ผลจริง · 20,000 ครั้งต่อแถว
ผลที่กลับทิศ = เฉลี่ยสองฝั่ง (สมมาตรโดยการสุ่มเครื่องหมายเริ่มต้น) · ผลคงที่และโค้ง = ฝั่งที่แย่กว่า
usage: ms2_block90.py <Scripts> <part five|power|t0|t1|t2> <npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, ms1_states as S1
from scipy.stats import t as td
D = S1.D; X = D.load(sys.argv[3:]); part = sys.argv[2]; g = np.random.default_rng([20270227, ("five", "power", "t0", "t1", "t2").index(part)]); Y = S1.outcome(X["P"], X["R"])[:, S1.K:]; Z, S, A = S1.scores(X["X"], X["E"], X["R"]); A = A["06–21", "ผันผวน20"]; ix = [D.NAMES.index(f) for f in ("ret5", "ret15", "ret60", "ret240", "slope60")]
Q = A[..., ix]; m = (Q != 0).all(2) & (Y != 0); z = np.where(m, Q.mean(2), 0.); live = (Z[..., 0] != 0) & (Y != 0); s0 = np.sqrt((Y[live] ** 2).mean()); d = np.flatnonzero(m.any(1)); T0 = (z * Y).sum(1)[d]; N = len(d); B = 20000; BL = (60, 90, 120); AL = (.025, .05)


def proj(x): x = np.where(live, x, 0.); x = np.where(live, x - x[live].mean(), 0.); return (z * x).sum(1)[d] * s0 / np.sqrt((x[live] ** 2).mean())


def rate(l, r, P=0, n=N):
    """→ {(ช่วง, ระดับ): (ฝั่งบวก, ฝั่งลบ)} · P = จำนวนวันเฉลี่ยก่อนกลับทิศ (0 = คงที่) · n วันติดกัน เริ่มสุ่ม"""
    o = {(b, a): np.zeros(2) for b in BL for a in AL}; k = B // 2000
    for _ in range(k):
        i = int(g.integers(0, N - n + 1)); p = g.choice([-1., 1.], (2000, 1)) * np.cumprod(np.where(g.random((2000, n)) < 1 / P, -1., 1.), 1) if P else 1.; v = (g.integers(0, 2, (2000, n)) * 2. - 1) * T0[i:i + n] + r * p * l[i:i + n]
        for b in BL:
            e = np.arange(0, n, b); s = np.add.reduceat(v, e, 1); t = s.sum(1) / np.sqrt((s ** 2).sum(1))
            for a in AL: c = td.ppf(1 - a, len(e) - 1); o[b, a] += np.array([(t > c).mean(), (t < -c).mean()]) / k
    return o


def show(o, f): return " | ".join(f"{int(a * 1000) / 10}%: " + " · ".join(f"{f(o[b, a]):.3f}" for b in BL) for a in AL)
V = {f: Z[..., k] for k, f in enumerate(D.NAMES)} | {s: live * S[:, j][:, None] for j, s in enumerate(S1.ST)} | {"ห้าตัว": Z[..., ix].sum(2)}
print(f"[{part}] {N} วัน · ช่วง 60 · 90 · 120 วัน", flush=True)
if part == "five":
    print("ไม่มีผล", show(rate(0 * T0, 0), max))
    for r in (.05, .08):
        for P in (60, 250, 500, 1000): print(f"ห้าตัวพร้อมกัน corr {r} กลับเฉลี่ย {P}", show(rate(proj(V["ห้าตัว"]), r, P), np.mean), flush=True)
elif part == "power":
    own = (z * z).sum(1)[d] * np.sqrt((Y[m] ** 2).mean() / (z[m] ** 2).mean())
    for n in (1700, 1900, 2100):
        for r in (.015, .02, .03): print(f"ความไว {n} วัน corr {r}", show(rate(own, r, 0, n), lambda q: q[0]), flush=True)
else:
    R = []
    for k in list(V)[int(part[1])::3]:
        l, q = proj(V[k]), proj(V[k] ** 2)
        for nm, w, P in (("คงที่", l, 0), ("กลับ 60", l, 60), ("กลับ 250", l, 250), ("กลับ 500", l, 500), ("โค้ง", q, 0)): R.append((k, nm, rate(w, .05, P), np.mean if P else max))
    for a in AL:
        for b in BL: v = sorted(((f(o[b, a]), k, nm) for k, nm, o, f in R), reverse=True); print(f"ระดับ {a} ช่วง {b} วัน · {len(v)} แถว corr 0.05: " + " · ".join(f"{k} {nm} {x:.4f}" for x, k, nm in v[:4]) + f" · เกินระดับ {sum(x > a for x, *_ in v)}", flush=True)
