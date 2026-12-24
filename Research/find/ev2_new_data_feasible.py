# -*- coding: utf-8 -*-
"""EV-2 บนข้อมูลก่อนปี 2011: จะมีกี่ไม้ และไวถึง 0.80 ที่ +0.0178 R/ไม้ (ด่านที่ตรึงใน card §6) ไหม · ไม่แตะ M1/tick ก่อนปี 2011
จำนวนไม้ = k × ผลรวม |fixing วันนี้ − เมื่อวาน| / 10 ต่อปี · k จาก 2012–2016 (ไฟล์ fixing จบ พ.ค. 2017) · ผลสลับเครื่องหมายทั้งวันเสมอ · usage: ev2_feasible.py <boe_fix.csv> <ev2 npz>"""
import sys
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from datetime import datetime
D, V = [], []
for r in open(sys.argv[1], encoding="utf-8", errors="replace").read().splitlines():
    p = [x.strip().strip('"') for x in r.split(",")]
    for f in ("%d %b %Y", "%Y-%m-%d", "%d/%b/%Y"):
        try: d = datetime.strptime(p[0], f); v = float(p[-1]); D.append(d.year); V.append(v); break
        except ValueError: pass
D, V = np.array(D), np.array(V); dv = np.r_[0, np.abs(np.diff(V))]; mv = {y: dv[D == y].sum() / 10 for y in np.unique(D)}; px = {y: V[D == y].mean() for y in np.unique(D)}
A = dict(np.load(sys.argv[2])); m = A["kind"] == 0; n = len(A["date"]); j, w, R = A["j"][m], A["w"][m], A["R"][m]; P = A["two"][m]; T = np.bincount(j, w * (P[:, 0] - P[:, 1]) / R, n); N = np.bincount(j, minlength=n); yr = A["date"].astype("M8[D]").astype("M8[Y]").astype(int) + 1970
Y = [y for y in range(2012, 2017) if y in mv]; k = sum(N[yr == y].sum() for y in Y) / sum(mv[y] for y in Y); print("k", round(k, 3), "ไม้จริง/คาด รายปี:", " · ".join(f"{y} {N[yr == y].sum()}/{k * mv[y]:.0f}" for y in Y))
E = {y: k * mv[y] * (8 / 12 if y == 2003 else 1) for y in range(2003, 2011) if y in mv}; print("คาดจำนวนไม้: " + " · ".join(f"{y} {v:.0f} (ราคา {px[y]:.0f})" for y, v in E.items())); g = np.random.default_rng(20270305)
d = np.flatnonzero(N > 0); print("จำนวนไม้ | พบด้านเดียว 5% / 2.5% ที่ 0.0178 | 5% ที่ 0.0089")
for q in (400, 600, 800, 1000, 1300, 1700, 2100, 2528):
    h = np.zeros(4)
    for _ in range(20):
        i = g.permutation(d); i = i[:np.searchsorted(np.cumsum(N[i]), q) + 1]; F = (g.integers(0, 2, (1000, len(i))) * 2. - 1) * T[i]
        for a, mu in enumerate((.0178, .0089)): S = F + 2 * mu * N[i]; t = S.sum(1) / np.sqrt((S ** 2).sum(1)); h[2 * a:2 * a + 2] += np.array([(t > 1.645).mean(), (t > 1.96).mean()]) / 20
    print(q, f"{h[0]:.3f} / {h[1]:.3f} | {h[2]:.3f}")
for a in (2004, 2005, 2006, 2007): print(f"ใช้ได้ {a}–2010: คาด {sum(v for y, v in E.items() if y >= a):.0f} ไม้")
