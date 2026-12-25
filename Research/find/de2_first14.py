# -*- coding: utf-8 -*-
"""de2_first14 — แยกแท่งที่ติดด่าน wild ใน 14 วันแรกของไฟล์ และรายงานวันหยุดกรอบแคบ (card DE-2 run §2 ข้อ 2) · รายงานอย่างเดียว ไม่แก้ข้อมูล ไม่ดูผลใด
ใช้สูตรและเพดานของ de2_data (jump, WILD) · รอบข้าง = 60 วันที่มีแท่งก่อนและหลังวันนั้น · exit 1 = ส่วนหลัง 14 วันแรกเกินเพดานรายปี · 3 = มีแท่งติดใน 14 วันแรก ต้องตรวจ tick ดิบก่อนเดินต่อ · 0 = ไม่มีทั้งสอง
usage: de2_first14.py <โฟลเดอร์ Scripts> <M1 csv…>  (ปีแรกก่อน)"""
import sys, numpy as np
sys.stdout.reconfigure(encoding="utf-8"); sys.path.insert(0, sys.argv[1]); import de2_data as D
L = [r.split("\t") for f in sys.argv[2:] for r in open(f, encoding="utf-8").read().splitlines()]; t = np.array([p[0].replace(".", "-") + "T" + p[1][:5] for p in L], "M8[m]").astype(np.int64); o, h, l, c = np.array([[float(v) for v in p[2:6]] for p in L]).T; ah = np.array([float(p[10]) if len(p) == 11 else np.nan for p in L])
u, f, inv = np.unique(t // 1440, return_index=True, return_inverse=True); yr = t.astype("M8[m]").astype("M8[Y]").astype(int) + 1970; N = {k: np.nan_to_num(D.jump(t, o, h, l, c, k)) > .5 for k in D.WILD}; G = D.asks(t, h, l, ah) if np.isfinite(ah).all() else {}; first = inv < 14; day = lambda i: str(np.datetime64(int(u[i]), "D")); bad = 0
print("14 วันแรก", day(0), "ถึง", day(13), {f"{k} แท่ง": {day(i): int(v[inv == i].sum()) for i in range(14) if v[inv == i].any()} for k, v in N.items()}, "· ask" if G else "· ไม่มี ask", {k: {day(i): int(v[inv == i].sum()) for i in range(14) if v[inv == i].any()} for k, v in G.items()})
if G: g = ah - h; print("ask high − bid high มัธยฐาน / สูงสุดรายวันของ 14 วันแรก ($):", " ".join(f"{day(i)} {np.median(g[inv == i]):.2f}/{g[inv == i].max():.2f}" for i in range(14)))
for y in np.unique(yr): n = {k: int(v[(yr == y) & ~first].sum()) for k, v in N.items()}; x = any(n[k] > D.WILD[k] for k in D.WILD); bad += x; print(f"{y} หลังตัด 14 วันแรก: {n}{' ✗ เกินเพดาน' if x else ''}")
r = np.maximum.reduceat(h, f) - np.minimum.reduceat(l, f); n = np.diff(np.r_[f, len(t)])
for i in range(len(u)):
    m = np.median(np.r_[r[max(0, i - 60):i], r[i + 1:i + 61]])
    if r[i] < .2 * m: print("กรอบแคบ", day(i), "แท่ง", int(n[i]), "กรอบ", round(float(r[i]), 2), "มัธยฐานรอบข้าง", round(float(m), 2))
hit = any(v[first].any() for v in [*N.values(), *G.values()]); print("[first14]", "FAIL" if bad else "ต้องตรวจ tick ดิบของ 14 วันแรก" if hit else "PASS"); sys.exit(1 if bad else 3 if hit else 0)
