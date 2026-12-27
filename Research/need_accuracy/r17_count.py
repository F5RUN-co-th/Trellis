#!/usr/bin/env python3
"""r17_count — "เส้นตัดกัน" แบบไหนให้จำนวนไม้ตรงกับที่งานพิมพ์ (arXiv 2301.13204 รูป 4 และ 6 · ปี 2018–2020) · นับอย่างเดียว ไม่คำนวณผลตอบแทนหลังเข้า
usage: r17_count.py <fx.npz>"""
import datetime as dt, sys
import numpy as np
import r17_open as O
from r17_yen import gotobi, server
PAPER = {1: 55, 2: 72, 3: 65, 4: 79, 5: 69}
F = np.load(sys.argv[1]); t, p = F["USDJPY_t"], F["USDJPY_p"]; k = (t >= server(dt.date(2017, 12, 20), 0, 0, 0)) & (t < server(dt.date(2020, 12, 31), 0, 12, 0)); t, p = t[k], p[k]
off = frozenset().union(*(O.holidays(y) for y in range(2017, 2021))); days = sorted(d for d in gotobi(2018, 2020, off)); print("วันโกโทบิ อังคาร–ศุกร์:", len(days), "· งาน 185 · ไม่เลื่อนวันหยุด:", len(gotobi(2018, 2020)))


def sma(x, n): c = np.r_[0., np.cumsum(x)]; o = np.full(len(x), np.nan); o[n - 1:] = (c[n:] - c[:-n]) / n; return o


def ema(x, n):
    a = 2 / (n + 1); o = np.empty(len(x)); s = x[0]
    for i, v in enumerate(x): s += a * (v - s); o[i] = s
    return o


def thin(m): i = np.flatnonzero(np.r_[(t[1:] // m) != (t[:-1] // m), True]); return t[i] // m * m + m, p[i]


V = {}
for name, f in (("ธรรมดา", sma), ("ถ่วงน้ำหนัก", ema)):
    for m in (1, 5):
        u, x = (t + 1, p) if m == 1 else thin(m); g = f(x, 25 // m) - f(x, 100 // m); V[name, m] = u, g
for (name, m), (u, g) in V.items():
    R = {a: [] for a in ("ตัดขึ้น", "ตัดทางใดก็ได้", "อยู่เหนือตอนจบ", "ตัดขึ้นและยังอยู่เหนือตอนจบ")}
    for n in PAPER:
        c = dict.fromkeys(R, 0)
        for d in days:
            i = np.arange(np.searchsorted(u, server(d, -1, 14 + n, 30), "right"), np.searchsorted(u, server(d, -1, 15 + n, 0), "right"))
            if not len(i): continue
            s, b = g[i], g[i - 1]; up = ((s > 0) & (b <= 0)).any(); dn = ((s <= 0) & (b > 0)).any(); c["ตัดขึ้น"] += up; c["ตัดทางใดก็ได้"] += up or dn; c["อยู่เหนือตอนจบ"] += s[-1] > 0; c["ตัดขึ้นและยังอยู่เหนือตอนจบ"] += up and s[-1] > 0
        for a in R: R[a].append(c[a])
    for a, v in R.items(): print(f"เส้น{name} แท่ง {m} นาที {a}: {v} · ห่างจากงาน {sum(abs(x - y) for x, y in zip(v, PAPER.values())) / 5:.0f} ไม้")
print("งาน:", list(PAPER.values()))
