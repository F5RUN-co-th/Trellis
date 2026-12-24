"""วัดบน M1 ปี 2012-2020 ก่อนตรึงด่านของ DE-2: (1) แท่งกระโดดแล้วกลับทันที มีกี่แท่งต่อเกณฑ์ (2) ชั่วโมงที่ขาด (3) spread และจำนวนแท่งต่อวัน · ไม่คำนวณกำไร
usage: de2_gate_search.py <m1.csv ปีแรก=ประวัติ> <m1.csv...>"""
import sys
import numpy as np
L = [r.split("\t") for f in sys.argv[1:] for r in open(f, encoding="utf-8").read().splitlines()]; t = np.array([p[0].replace(".", "-") + "T" + p[1][:5] for p in L], "M8[m]").astype(np.int64); o, h, l, c, sp = np.array([[float(p[k]) for k in (2, 3, 4, 5, 8)] for p in L]).T
day = t // 1440; u, f, inv = np.unique(day, return_index=True, return_inverse=True); rng = np.maximum.reduceat(h, f) - np.minimum.reduceat(l, f); M = np.array([np.median(rng[max(0, i - 14):i]) if i else np.nan for i in range(len(u))])[inv]; yr = t.astype("M8[m]").astype("M8[Y]").astype(int) + 1970; hr = (t // 60) % 24; dow = (day + 4) % 7
def jump(k):
    """ขนาดที่ช่วง k แท่งเริ่มที่ i ยื่นออกจากทั้งราคาก่อนหน้า (close i-1) และราคาหลังจากนั้น (open i+k) เทียบมัธยฐานกรอบ 14 วันก่อน"""
    n = len(c); H = np.max([np.r_[h[j:], np.full(j, np.nan)] for j in range(k)], 0); Q = np.min([np.r_[l[j:], np.full(j, np.nan)] for j in range(k)], 0); a = np.r_[np.nan, c[:-1]]; b = np.r_[o[k:], np.full(k, np.nan)]; near = np.r_[False, np.diff(t) <= 5]; far = np.r_[t[k:] - t[:-k] <= 5 + k, np.zeros(k, bool)]; return np.where(near & far, np.fmax(H - np.fmax(a, b), np.fmin(a, b) - Q) / M, 0)
for k in (1, 2, 3): J = jump(k); print(f"ยื่น {k} แท่ง: " + " · ".join(f">{x} R: {int(np.nansum(J[yr >= 2012] > x))}" for x in (.15, .2, .3, .5)) + f" · สูงสุด {np.nanmax(J[yr >= 2012]):.2f}"); i = [q for q in np.argsort(-np.nan_to_num(J)) if yr[q] >= 2012][:6]; print("   ", " | ".join(f"{t[q].astype('M8[m]')} {J[q]:.2f}" for q in i))
print("spread <= 0:", int((sp[yr >= 2012] <= 0).sum()))
for y in range(2012, 2021):
    k = (yr == y) & (hr >= 1) & (hr < 22) & (dow >= 1) & (dow <= 5); d = np.arange(np.datetime64(f"{y}-01-01"), np.datetime64(f"{y + 1}-01-01")); w = np.is_busday(d).sum(); fri = (d.astype(int) + 4) % 7 == 5; n = len(np.unique(t[k] // 60)); bd = np.unique(day[k], return_counts=True)[1]
    print(y, f"ชั่วโมง 01-21 จันทร์-ศุกร์ที่มีแท่ง {n / (w * 21):.4f} · แท่งต่อวันมัธยฐาน {np.median(bd):.0f} จาก 1260 · spread มัธยฐาน ${np.median(sp[k]) / 100:.2f} · เทียบกรอบ 14 วัน {np.nanmedian(sp[k] / 100 / M[k]):.4f}")
