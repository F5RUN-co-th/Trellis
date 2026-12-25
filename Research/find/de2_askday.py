# -*- coding: utf-8 -*-
"""de2_askday — ตรวจ tick ดิบของวันที่ด่าน "ask วัน" ใน de2_data.wild ทำเครื่องหมาย (มัธยฐานรายวันของ ask high − bid high > 10% ของมัธยฐานกรอบ 14 วันก่อน)
แยกสองแบบ: ask ที่ quote กว้างแต่ขยับตาม bid · ask ที่ค้างหรือผิดขณะ bid ขยับ · ไม่คำนวณผลหรือทิศของกลยุทธ์ใด
usage: de2_askday.py <โฟลเดอร์ Scripts> <โฟลเดอร์ tick ดิบ> <ปีที่ตรวจ> <m1.csv …>"""
import sys, os, numpy as np
sys.stdout.reconfigure(encoding="utf-8"); sys.path.insert(0, sys.argv[1]); import de2_data as D
from datetime import datetime, timedelta, timezone
raw, Y = sys.argv[2], int(sys.argv[3]); L = [r.split("\t") for f in sys.argv[4:] for r in open(f, encoding="utf-8").read().splitlines()]
t = np.array([p[0].replace(".", "-") + "T" + p[1][:5] for p in L], "M8[m]").astype(np.int64); h, l, ah = np.array([[float(p[3]), float(p[4]), float(p[10])] for p in L]).T
d, f = np.unique(t // 1440, return_index=True); r = np.maximum.reduceat(h, f) - np.minimum.reduceat(l, f); M = np.array([np.median(r[max(0, i - 14):i]) if i else np.nan for i in range(len(f))]); m = np.array([np.median(v) for v in np.split(ah - h, f[1:])])
flag = set((t[D.asks(t, h, l, ah)["วัน"]] // 1440).tolist()); yr = d.astype("M8[D]").astype("M8[Y]").astype(int) + 1970; k = yr == Y; hit = np.array([x in flag for x in d]); assert (hit == (np.nan_to_num(m / M) > .1)).all()
mon = d.astype("M8[D]").astype("M8[M]")
print("รายเดือน: มัธยฐาน spread ($) · มัธยฐานกรอบ 14 วัน ($) · วันที่ติด/วันทั้งหมด"); [print(f"  {q} {np.median(m[mon == q]):.2f} · {np.nanmedian(M[mon == q]):.2f} · {int(hit[mon == q].sum())}/{int((mon == q).sum())}") for q in np.unique(mon[k])]


def day(x):
    a = (datetime(1970, 1, 1) + timedelta(days=int(x))).replace(tzinfo=D.EET).astimezone(timezone.utc).replace(tzinfo=None); K = []      # 00:00 ของวัน server
    for i in range(24):
        p = D.path(raw, a + timedelta(hours=i)) + ".bi5"
        if os.path.exists(p):
            z = D.decode(open(p, "rb").read())
            if len(z): K.append(np.c_[z["ms"].astype(float) / 6e4 + 60 * i, z["bid"] * .001, z["ask"] * .001])
    K = np.concatenate(K); s = K[:, 2] - K[:, 1]; ch = np.abs(np.diff(K[:, 1])) > 1e-9; same = np.abs(np.diff(K[:, 2])) < 1e-9
    e = np.r_[0, np.flatnonzero(~same) + 1, len(K)]; stale = max((np.ptp(K[a:b, 1]) for a, b in zip(e[:-1], e[1:])), default=0)      # bid ขยับมากสุดขณะ ask ไม่เปลี่ยน
    return len(K), *np.quantile(s, [.05, .5, .95]), s.max(), (same & ch).sum() / max(1, ch.sum()), stale, int(((s <= 0) | (s > 3 * np.median(s))).sum())


rows, base = {}, float(np.median(m[k]))
REF = .46; print("ระดับปี (มัธยฐานของ ask high − bid high รายวัน · ค่าอ้างอิง 2005–2010 " + f"{REF}): " + " · ".join(f"{y} {np.median(m[yr == y]):.2f}{'' if abs(np.median(m[yr == y]) / REF - 1) <= .2 else ' ✗ เกิน 20%'}" for y in np.unique(yr)))
for name, q in (("ติด", d[k & hit]), ("ไม่ติด", d[k & ~hit & (np.bincount(np.searchsorted(d, t // 1440)) > 300)])):
    if not len(q): print(f"\nวันที่{name} 0"); continue
    R = np.array([day(x) for x in q]); rows[name] = (q, R)
    print(f"\nวันที่{name} {len(q)} · tick/วัน {np.median(R[:, 0]):.0f} · spread 5/50/95% มัธยฐาน {np.median(R[:, 1]):.2f}/{np.median(R[:, 2]):.2f}/{np.median(R[:, 3]):.2f} · spread สูงสุดของทุกวัน {R[:, 4].max():.2f} · bid ขยับแต่ ask ไม่ขยับ {np.median(R[:, 5]):.3f} ของการขยับ (สูงสุด {R[:, 5].max():.3f}) · bid ไปไกลสุดขณะ ask ค้าง ${R[:, 6].max():.2f} · tick ที่ spread ≤ 0 หรือ > 3 เท่ามัธยฐานของวัน {int(R[:, 7].sum())}")
if "ติด" not in rows: raise SystemExit(0)
q, R = rows["ติด"]; keep = (np.abs(R[:, 2] / base - 1) <= .2) & (R[:, 5] <= .01) & (R[:, 7] == 0); print(f"\nกติกา: spread มัธยฐานของวันห่างจากมัธยฐานของปี ({base:.2f}) ไม่เกิน 20% · bid ขยับ ask ค้าง ≤ 0.01 · tick ผิดปกติ 0 → เข้าเกณฑ์ทั้งสาม {int(keep.sum())}/{len(keep)} · ไม่เข้า {[str(np.datetime64(int(x), chr(68))) for x in q[~keep]]}"); i = np.searchsorted(d, q); print("\nวัน (server) | m/M | M $ | tick | spread 5/50/95/สูงสุด | bid ขยับ ask ค้าง (สัดส่วน · ไกลสุด $) | tick ผิดปกติ")
for x, j, v in zip(q, i, R): print(f"{np.datetime64(int(x), 'D')} {m[j] / M[j]:.3f} {M[j]:.2f} {int(v[0])} {v[1]:.2f}/{v[2]:.2f}/{v[3]:.2f}/{v[4]:.2f} {v[5]:.3f} {v[6]:.2f} {int(v[7])}")
if abs(base / REF - 1) > .2: sys.exit(f"ปีนี้เกินระดับปี ({base:.2f} เทียบ {REF}) · กติการายวันข้างบนใช้ไม่ได้ ต้องตรวจ tick ดิบทั้งปี")
