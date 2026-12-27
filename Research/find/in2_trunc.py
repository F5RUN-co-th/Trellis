#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""in2_trunc — ตัดราคาหลังนาทีที่กำหนดทิ้ง แล้วรันตัวแปรและโมเดลเดิมของใบ (ถือ 15): สัญญาณก่อนจุดตัดต้องเหมือน layer1.npz ทุกตัว = ไม่ใช้อนาคต
ใช้ code ของใบ จึงไม่อิสระเรื่องสูตร · ไม่เรียก test หรือ layer2 ไม่พิมพ์กำไร · usage: in2_trunc.py SCRIPTS M1DIR layer1.npz YYYY-MM-DDTHH:MM"""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1])
import in2_combo as C, numpy as np
t, P = C.Q.load(sys.argv[2]); P = C.mid(sys.argv[2], t, P); cut = int(np.datetime64(sys.argv[4], "m").astype(np.int64)); k = t < cut; t, P = t[k], P[:, k]; L = np.load(sys.argv[3]); names = [str(q) for q in L["names"]]; C.HOLDS = (15,); got = {}; C.cells(t, P, C.feats(t, P), got=got)
print("จุดตัด", sys.argv[4], "แท่งสุดท้าย", np.datetime64(int(t[-1]), "m"))
for n, x in got.items(): i = names.index(n); a, z, s, h = x["sig"]; m, w = a < cut - 30, L[f"{i}_a"] < cut - 30; print(n, "ก่อนจุดตัด", m.sum(), "ในผลจริง", w.sum(), "ตรงทุกตัว", np.array_equal(a[m], L[f"{i}_a"][w]) and np.array_equal(s[m], L[f"{i}_side"][w]))
