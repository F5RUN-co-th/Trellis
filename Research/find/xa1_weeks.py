"""XA-1 ด่าน (ก2): ส่วนต่างเวลาที่ทองกับ EURUSD สัมพันธ์กันสูงสุด รายสัปดาห์ · ใช้เฉพาะผลที่เกิดพร้อมกัน
usage (จากราก repo): python Research/find/xa1_weeks.py <fx.npz> <m1.csv…>"""
import os, sys
sys.path.insert(0, "Scripts"); sys.stdout.reconfigure(encoding="utf-8")
from datetime import date, timedelta
import numpy as np
import xa1_fx as M


def split(d):
    """วัน (date) อยู่ในช่วงที่สหรัฐกับยุโรปเปลี่ยนเวลาไม่พร้อมกันไหม"""
    sun = lambda y, m, n: (lambda f: f + timedelta(days=(6 - f.weekday()) % 7 + 7 * (n - 1)))(date(y, m, 1)); last = lambda y, m: max(date(y, m, x) for x in range(25, 32) if date(y, m, x).weekday() == 6)
    return sun(d.year, 3, 2) <= d < last(d.year, 3) or last(d.year, 10) <= d < sun(d.year, 11, 1)


assert [split(date(*x)) for x in ((2015, 3, 9), (2015, 3, 30), (2015, 10, 26), (2015, 11, 2), (2015, 3, 6))] == [True, False, True, False, False]
Z = np.load(sys.argv[1]); t, p = M.m1(sys.argv[2:]); u, v = Z["EURUSD_t"], Z["EURUSD_p"]; w0 = lambda x: (x // 1440 + 3) // 7; wt, wu = w0(t), w0(u); n = zero = weak = bad = none = 0; S = []
for w in np.unique(wt):
    a, b = slice(*np.searchsorted(wt, [w, w + 1])), slice(*np.searchsorted(wu, [w, w + 1])); mon = date(1970, 1, 1) + timedelta(days=int(w) * 7 - 3); x = split(mon); c = M.lags(t[a], p[a], u[b], v[b]) if b.stop > b.start and len(t[a]) > 500 else np.array([np.nan])
    if len(c) < 241 or not np.isfinite(c[120]): none += 1; print("ไม่มีข้อมูลพอ", mon, len(t[a]), b.stop - b.start, "ช่วงเปลี่ยนเวลา" if x else ""); bad += x; continue
    k = int(np.nanargmax(c)) - 120; n += 1; m60 = float(np.nanmax(c[[60, 180]])); S += [(mon, k, float(c[120]))] if x else []
    if k == 0: zero += 1; continue
    ok = not x and c[k + 120] < .06 and c[120] > m60; weak += ok; bad += not ok; print("ผ่านแบบสัญญาณอ่อน" if ok else "ไม่ผ่าน", mon, "ส่วนต่าง", k, f"{c[k + 120]:.3f} · ที่ 0 {c[120]:.3f} · ที่ ±60 {m60:.3f}", "ช่วงเปลี่ยนเวลา" if x else "")
print("ช่วงเปลี่ยนเวลาไม่พร้อมกัน:", len(S), "สัปดาห์ · ได้ 0", sum(k == 0 for _, k, _ in S), "· ความสัมพันธ์ที่ 0 ต่ำสุด", round(min(c for *_, c in S), 3)); print(f"สัปดาห์ที่ตรวจ {n} · ได้ 0 = {zero} · สัญญาณอ่อน {weak} · ข้อมูลไม่พอ {none} · ไม่ผ่าน {bad}\n[weeks] {'PASS' if not bad else 'FAIL'}"); sys.exit(1 if bad else 0)
