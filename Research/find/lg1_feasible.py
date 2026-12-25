# -*- coding: utf-8 -*-
"""lg1_feasible — ต้นทุนเทียบขนาดการขยับของทองใน 1–60 นาทีข้างหน้า → corr ขั้นต่ำที่เงินนำทองต้องมีจึงคุ้มทุน
ไม่อ่านไฟล์เงิน ไม่คำนวณความสัมพันธ์หรือทิศใด · เวลา server 06:00–21:59 · SEARCH 2012–2020 เท่านั้น
คุ้มทุน: corr × sd × E|z ของไม้ที่เลือก| = ต้นทุน · ต้นทุน = มัธยฐาน spread + slippage ขาเข้า (ค่าคงที่เดิม) · สมมติเส้นตรงและคะแนนแบบปกติ
usage: lg1_feasible.py <slippage ขาเข้า $> <M1 csv รายปี…>"""
import sys, numpy as np
from math import exp, pi, sqrt
sys.stdout.reconfigure(encoding="utf-8"); K = (1, 3, 5, 10, 15, 30, 60); Q = {"ทุกครั้ง": (0., .7979)}
for n, c in (("10% แรงสุด", 1.6449), ("1% แรงสุด", 2.5758), ("0.1% แรงสุด", 3.2905)): Q[n] = (c, 2 * exp(-c * c / 2) / sqrt(2 * pi) / {1.6449: .1, 2.5758: .01, 3.2905: .001}[c])
slip = float(sys.argv[1]); A = {k: [] for k in K}; S = []
for f in sys.argv[2:]:
    y = f[-8:-4]; assert 2012 <= int(y) <= 2020, y; t, c, s = [], [], []
    for r in open(f, encoding="utf-8"): p = r.rstrip("\n").split("\t"); t.append(p[0].replace(".", "-") + "T" + p[1][:5]); c.append(float(p[5])); s.append(float(p[-1]) * .01)
    t = np.array(t, "M8[m]").astype(np.int64); c, s = np.array(c), np.array(s); h = t % 1440 // 60; m = (h >= 6) & (h < 22); S.append(np.median(s[m])); row = []
    for k in K: j = np.searchsorted(t, t + k); ok = m & (j < len(t)); ok[ok] = t[j[ok]] == t[ok] + k; d = c[j[ok]] - c[ok]; A[k].append(d.std()); row.append(f"{k} น. {d.std():.2f}")
    print(f"{y} · spread มัธยฐาน ${S[-1]:.2f} · sd ของการขยับ ($): " + " · ".join(row), flush=True)
print("corr ที่ต้องมีจึงคุ้มทุน (ค่าต่ำสุดจากทุกปี ถึงค่าสูงสุด)")
for n, (_c, e) in Q.items(): print(f"  {n} (E|z| {e:.2f}): " + " · ".join("{} น. {:.2f}–{:.2f}".format(k, min(x), max(x)) for k in K for x in [[(a + slip) / (b * e) for a, b in zip(S, A[k])]]))
