# -*- coding: utf-8 -*-
"""reviewer: EV-2 on 2012-2020 thinned to the trade density expected before 2011 (gold was cheaper, so fewer 10-dollar levels per day range); whole-day sign flips always
and the withdrawal rule with the real shape of the daily sums (mean removed)"""
import sys
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
A = dict(np.load(sys.argv[1])); m = A["kind"] == 0; n = len(A["date"]); j, w, R = A["j"][m], A["w"][m], A["R"][m]; P = A["two"][m]; x = w * (P[:, 0] - P[:, 1]) / R; mu = .0178; g = np.random.default_rng(7171); yr = A["date"].astype("M8[D]").astype("M8[Y]").astype(int) + 1970
q = np.argsort(j, kind="stable"); j, x, yj = j[q], x[q], yr[j[q]]
E = {2004: 87, 2005: 84, 2006: 214, 2007: 162, 2008: 375, 2009: 286, 2010: 290}; full = len(j) / 9
def thin(p):
    k = g.random(len(j)) < p; T = np.bincount(j[k], x[k], n); N = np.bincount(j[k], minlength=n); return T, N
print("ไม้ต่อปีบน SEARCH", round(full)); print("สัดส่วนที่เหลือ | ไม้/วันที่มีไม้ | ไม้ที่ต้องมีเพื่อ 0.80 (สูตร normal)")
for p in (1, .7, .5, .3, .1):
    a = np.array([(lambda T, N: (2.4865 ** 2 * (T ** 2).sum() * N.sum() / (2 * mu * N.sum()) ** 2, N.sum() / (N > 0).sum()))(*thin(p)) for _ in range(40)]).mean(0); print(p, round(a[1], 2), round(a[0]))
def power(years, scale=1., only=None):
    h = 0.; c = 0
    for _ in range(60):
        TT, NN = [], []
        for y in years:
            T, N = thin(min(1, E[y] * scale / full)); d = np.flatnonzero((N > 0) & (np.isin(yr, only) if only else True)); d = g.choice(d, 3000); d = d[:np.searchsorted(np.cumsum(N[d]), E[y] * scale) + 1]; TT.append(T[d]); NN.append(N[d])
        T, N = np.concatenate(TT), np.concatenate(NN); c += N.sum() / 60; S = (g.integers(0, 2, (1000, len(T))) * 2. - 1) * T + 2 * mu * N; h += (S.sum(1) / np.sqrt((S ** 2).sum(1)) > 1.645).mean() / 60
    return f"{c:.0f} ไม้ {h:.2f}"
for a in (2004, 2006): print(f"{a}–2010:", " · ".join(f"จำนวน ×{s}: {power(range(a, 2011), s)}" for s in (.7, .85, 1., 1.15, 1.3)))
print("2004–2010 ใช้ไม้จากปี 2017–2019 เท่านั้น:", power(range(2004, 2011), 1., [2017, 2018, 2019]), "· จาก 2012, 2020 เท่านั้น:", power(range(2004, 2011), 1., [2012, 2020]))
T, N = thin(.5); T = T[N > 0]; T = T - T.mean(); print("== ถอนใบด้วยด่าน · รูปร่างผลรายวันจริงหลังหักค่าเฉลี่ย ความเบ้", round(float((T ** 3).mean() / (T ** 2).mean() ** 1.5), 2))
for D in (600, 1000, 1500):
    for sg in (1, -1):
        r = np.zeros(3); B = 200000
        for _ in range(B // 1000): X2, X3 = (sg * T[g.integers(0, len(T), (1000, D))] for _ in range(2)); t2, t3 = (X.sum(1) / np.sqrt((X ** 2).sum(1)) for X in (X2, X3)); s = (X2 ** 2).sum(1); out = s > np.median(s); r += np.array([(t2 > 1.645).sum(), np.where(out, t3 > 1.645, t2 > 1.645).sum(), out.sum()]) / B
        print(f"{D} วัน ทิศ {sg:+d}: ไม่ถอน {r[0]:.4f} · ถอนครึ่งหนึ่งของชุด {r[1]:.4f}", flush=True)
