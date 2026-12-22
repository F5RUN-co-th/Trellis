"""หลังผล EV-1 (post-hoc · ไม่ใช่หลักฐานยืนยัน): D/2ชม ที่ทิศกลับด้านเป็นผลของ spread ไหม และเหลือเท่าไรหลังต้นทุน
usage: ev1_d2_check.py <ev1.npz>   (รันจากราก repo)"""
import sys; sys.path.insert(0, "Scripts")
import numpy as np, ev1_events as V, de1_hourly_direction as D
A = dict(np.load(sys.argv[1], allow_pickle=True)); m = A["kind"] == V.KIND.index("D"); j, w, R, sp, avg = A["j"][m], np.sign(A["w"][m]), A["R"][m], A["sp"][m], A["avg"][m]; P = A["two"][m] / R[:, None]; y = P[:, 0] - P[:, 1]; n = len(A["date"]); yr = np.array([int(str(np.datetime64(int(d), "D") if not isinstance(d, str) else d)[:4]) for d in A["date"]])
def t(k, v): T = np.bincount(j[k], (w * v)[k], n); return T.sum() / np.sqrt((T ** 2).sum())
def row(s, k): print(f"{s:46s} n {k.sum():6d} · ไปต่อเฉลี่ย {(w * y)[k].mean() / 2:+.4f} R · t {t(k, y):+.2f}")
al = np.ones(len(j), bool); row("ทั้งหมด (ต้องเท่า test −0.0037, −3.54)", al); row("สัญญาณขึ้น", w > 0); row("สัญญาณลง", w < 0)
med = np.array([np.median(sp[yr[j] == q]) for q in range(2012, 2021)])[yr[j] - 2012]
print("spread tick แรก เฉลี่ย: ขึ้น %.2f ลง %.2f · ค่าเฉลี่ยแท่ง: ขึ้น %.2f ลง %.2f" % (sp[w > 0].mean(), sp[w < 0].mean(), avg[w > 0].mean(), avg[w < 0].mean()))
row("spread ตอนเข้า <= มัธยฐานของปี", sp <= med); row("spread ตอนเข้า > มัธยฐานของปี", sp > med); row("spread <= 1.5 x มัธยฐาน", sp <= 1.5 * med)
f = np.where(w > 0, P[:, 1], P[:, 0]); g = np.where(w > 0, P[:, 0], P[:, 1]); print(f"เทรดสวนสัญญาณ หลังต้นทุน: เฉลี่ย {f.mean():+.4f} R/ไม้ · ตามสัญญาณ {g.mean():+.4f} · รายปีสวน " + " ".join(f"{q}:{f[yr[j] == q].mean():+.4f}" for q in range(2012, 2021)))
o = np.lexsort((A["q"][m], j)); r = np.empty(len(j), int); c = np.r_[0, np.flatnonzero(np.diff(j[o])) + 1]; r[o] = np.arange(len(j)) - np.repeat(c, np.diff(np.r_[c, len(j)]))
for a, b in ((0, 1), (1, 3), (3, 7), (7, 999)): row(f"ลำดับสัญญาณในวัน {a + 1}–{b if b < 999 else 'ท้าย'}", (r >= a) & (r < b))
q = A["tmin"][m] % 1440 // 60
for a, b in ((8, 12), (12, 16), (16, 22)): row(f"เวลา {a:02d}–{b - 1:02d}", (q >= a) & (q < b))
