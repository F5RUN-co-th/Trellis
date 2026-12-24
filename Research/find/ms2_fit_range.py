# -*- coding: utf-8 -*-
"""reviewer probe MS-2 draft 2: coverage counts, OLS fit range, ceilings. y is always sign-flipped; no real result printed"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, ms1_states as S1
from scipy.stats import t as td, binom
D = S1.D; X = D.load(sys.argv[2:]); g = np.random.default_rng(777); yr = X["yr"]; K = S1.K
ev = np.isfinite(X["P"][:, K:]).all(2); eo = np.isfinite(X["E"]).all(2)
Z, S, A = S1.scores(X["X"], X["E"], X["R"]); ix = [D.NAMES.index(f) for f in ("ret5", "ret15", "ret60", "ret240", "slope60")]
Q = A["06–21", "ผันผวน20"][..., ix]; full = (Q != 0).all(2)
print("ปี | รวม 06-21 | 06-11 | ชม.21 | มีคะแนนครบห้า/เหตุการณ์ | วันที่มี E")
for y in range(2012, 2021):
    k = yr == y; n = np.busday_count(f"{y}-01-01", f"{y+1}-01-01"); print(y, f"{ev[k].sum()/(n*16):.3f} {ev[k][:, :6].sum()/(n*6):.3f} {ev[k][:, 15].sum()/n:.3f} {full[k].sum()/ev[k].sum():.3f} {eo[k].any(1).mean():.3f}")
Y = S1.outcome(X["P"], X["R"])[:, K:] * (g.integers(0, 2, (len(yr), 1)) * 2. - 1)
use = yr >= 2015; raw = D.trail(S1.raw(Z, S[:, 0])); W = np.concatenate([Z, np.broadcast_to(S[:, 0][:, None, None], Z.shape[:2] + (1,))], 2)
fits = {"ทุกแถว": S1.rest(raw, W)[use][..., ix], "เฉพาะปีที่ใช้": S1.rest(raw[use], W[use])[..., ix]}; Zu, Yu = Z[use], Y[use]; live = (Zu[..., 0] != 0) & (Yu != 0); s0 = np.sqrt((Yu[live] ** 2).mean())
def rate(T0, l, r, b=90, a=.05):
    e = np.arange(0, len(T0), b); c = td.ppf(1 - a, len(e) - 1); q = np.zeros(2)
    for _ in range(10): v = (g.integers(0, 2, (2000, len(T0))) * 2. - 1) * T0 + r * l; s = np.add.reduceat(v, e, 1); t = s.sum(1) / np.sqrt((s ** 2).sum(1)); q += np.array([(t > c).mean(), (t < -c).mean()]) / 10
    return q.max()
for nm, q in fits.items():
    m = (q != 0).all(2) & (Yu != 0); z = np.where(m, q.mean(2), 0.); d = m.any(1); T0 = (z * Yu).sum(1)[d]; out = []
    for k, f in enumerate(list(D.NAMES) + [None]):
        x = Zu[..., k] if f else Zu[..., ix].sum(2); x = np.where(live, x, 0.); x = np.where(live, x - x[live].mean(), 0.); l = (z * x).sum(1)[d] * s0 / np.sqrt((x[live] ** 2).mean()); out.append((rate(T0, l, .05), f or "ห้าตัว"))
    print(nm, d.sum(), "วัน · ผลเดี่ยวคงที่ corr 0.05 ระดับ 5%:", " · ".join(f"{f} {v:.3f}" for v, f in sorted(out, reverse=True)[:5]))
for n in (400, 1000, 2000): c = .05 + 2 * (.05 * .95 / n) ** .5; print(n, f"โลก เพดาน {c:.4f} โอกาสผ่าน:", {p: round(float(binom.cdf(int(n * c), n, p)), 3) for p in (.05, .06, .07, .08, .09, .10)})
