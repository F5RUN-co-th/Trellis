# -*- coding: utf-8 -*-
"""ask_gate_search — นับแท่งและวันที่ de2_data.asks ทำเครื่องหมาย ต่อปี บน SEARCH 2012–2020 แล้วพิมพ์เพดาน = ห้าเท่าของค่าเฉลี่ยต่อปี · ไม่ดูผลใดของกลยุทธ์
ask รายนาทีมาจาก ask_minutes.py (tick ในเครื่องวิน ไม่ผ่านตัวตัด tick เสีย) · ให้ไฟล์ที่สี่ = เทียบ ask ที่ de2_data.bars แปลงจาก tick ดิบ กับ ask_minutes ทีละแท่ง
usage: ask_gate_search.py <โฟลเดอร์ Scripts> <โฟลเดอร์ M1> <โฟลเดอร์ ask_<ปี>.npz> [M1 11 ช่องจาก de2_data.bars]"""
import sys, numpy as np
sys.stdout.reconfigure(encoding="utf-8"); sys.path.insert(0, sys.argv[1]); import de2_data as D
Y = range(2012, 2021); mins = lambda p: np.array([q[0].replace(".", "-") + "T" + q[1][:5] for q in p], "M8[m]").astype(np.int64); T, H, L, A, O = [], [], [], [], []
for y in Y:
    p = [r.split("\t") for r in open(f"{sys.argv[2]}/XAUUSD_M1_{y}.csv", encoding="utf-8").read().splitlines()]; t = mins(p); z = np.load(f"{sys.argv[3]}/ask_{y}.npz"); assert np.array_equal(t, z["t"]), y
    T.append(t); H.append([float(q[3]) for q in p]); L.append([float(q[4]) for q in p]); A.append(z["ah"]); O.append(z["ao"])
t, h, l, ah, ao = map(np.concatenate, (T, H, L, A, O)); yr = t.astype("M8[m]").astype("M8[Y]").astype(int) + 1970; print("แท่ง", len(t))
for k, v in D.asks(t, h, l, ah).items(): n = [int(v[yr == y].sum()) for y in Y]; print(f"{k}: รายปี {n} รวม {sum(n)} · ห้าเท่าของค่าเฉลี่ย {5 * sum(n) / 9:.1f} · เพดานใน de2_data {D.ASKGAP[k]}", "· วัน " + " ".join(str(q.astype("M8[m]").astype("M8[D]")) for q in t[v]) if k == "วัน" else "")
if len(sys.argv) > 4: p = [r.split("\t") for r in open(sys.argv[4], encoding="utf-8").read().splitlines()]; i = np.searchsorted(t, mins(p)); assert np.array_equal(t[i], mins(p)); q = np.array([[float(v) for v in r[9:11]] for r in p]); print(f"de2_data.bars เทียบ ask_minutes: {len(p)} แท่ง · ask open ไม่ตรง {(np.abs(q[:, 0] - ao[i]) > .0051).sum()} · ask high ไม่ตรง {(np.abs(q[:, 1] - ah[i]) > .0051).sum()} · แท่งที่ ask high สูงกว่า ask open {(q[:, 1] > q[:, 0]).sum()}")
