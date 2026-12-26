"""db1_close5.py — เวลาปิดตลาดในปฏิทินของ db1_drift_fade.py ตรงกับ tick สุดท้ายก่อนตลาดหยุดในปี 2003–2010 ไหม · อ่านเฉพาะเวลา (pattern.npz) ไม่มีราคา ไม่คำนวณสัญญาณ
usage: db1_close5.py <pattern.npz> | --selftest"""
import datetime as D, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "Scripts"))
import db1_drift_fade as f
sys.stdout.reconfigure(encoding="utf-8"); H6 = 6 * 3_600_000
def diff(t):
    """นาทีจาก t ถึงเวลาปิดที่ใกล้สุด (ลบ = tick เลยเวลาปิด) · None = ปฏิทินปิดอยู่แล้วเกิน 6 ชั่วโมง"""
    c = [c for c in (f.close_after(t - H6),) + ((f.close_after(t),) if f.close_after(t) > t else ()) if c > t - H6]; return min(((x - t) / 60000 for x in c), key=abs) if c else None
if sys.argv[1:] == ["--selftest"]:
    r = [diff(int((D.datetime(*a) - f.EPOCH).total_seconds() * 1000)) for a in ((2006, 6, 16, 23, 59), (2006, 6, 17, 0, 0), (2006, 6, 16, 23, 30), (2006, 6, 17, 2, 0), (2006, 11, 24, 23, 59), (2006, 4, 14, 23, 59))]
    print("SELFTEST", "PASS" if r == [1, 0, 30, -120, -239, None] else f"FAIL {r}"); sys.exit(r != [1, 0, 30, -120, -239, None])
Z = np.load(sys.argv[1]); E0 = f.EPOCH.toordinal(); K = []
for y in range(2003, 2011):
    b = np.unpackbits(Z[f"b{y}"], axis=1, count=17280).astype(bool); r, c = np.nonzero(b); K.append((Z[f"d{y}"][r] - E0) * 17280 + c)
k = np.unique(np.concatenate(K)); g = np.diff(k); i = np.flatnonzero(g > 45 * 12); W = f.when
print("ช่องว่างเกิน 45 นาที · ปิดก่อนเวลาปฏิทินกี่นาที (ลบ = tick ยังมาหลังเวลาปฏิทิน)")
late, shut = [], []
for y in range(2003, 2011):
    R = []
    for j in i:
        t = (int(k[j]) + 1) * 5000
        if W(t).year != y: continue
        d = diff(t)
        if d is None: shut.append(W(t)); continue
        R.append((d, g[j] / 12, W(t)))
    d = np.array([r[0] for r in R]); n = np.abs(d) <= 15; print(y, "หยุด", len(R), "ครั้ง · ห่างไม่เกิน 15 นาที", int(n.sum()), "· ปิดก่อนปฏิทินเกิน 15", int((d > 15).sum()), "· ปิดหลังปฏิทินเกิน 15", int((d < -15).sum()), "· กลาง", round(float(np.median(d)), 1))
    late += [r for r in R if r[0] > 15]
    over = sorted(-r[0] for r in R if r[0] < -15); print("     หลังปฏิทินกี่นาที (กลาง/มากสุด)", (round(over[len(over) // 2]), round(over[-1])) if over else "-", "· วัน", " ".join(f"{r[2]:%m-%d %H:%M}" for r in R if r[0] < -15)[:400])
print("หยุดขณะที่ปฏิทินปิดอยู่แล้วเกิน 6 ชั่วโมง (นับแยก):", len(shut), " ".join(f"{x:%Y-%m-%d %H:%M}" for x in shut)[:3000])
print("ปิดก่อนปฏิทินเกิน 15 นาที (ไม้ที่เข้าใกล้เวลานี้จะค้างข้ามช่องว่าง) แยกเวลา server:")
h = np.array([r[2].hour for r in late]); print({int(a): int((h == a).sum()) for a in np.unique(h)}); print(" ".join(f"{r[2]:%Y-%m-%d %H:%M}(หยุด {r[1]:.0f} นาที)" for r in late if r[1] > 180)[:6000])
# วันธรรมดาที่ปฏิทินบอกว่าปิด 17:00 นิวยอร์ก แต่ตลาดไม่หยุดเลย
q = np.unique(k // 17280); no = {y: 0 for y in range(2003, 2011)}; al = dict(no)
for a in q:
    s = int(a) * 86_400_000 + 12 * 3_600_000; c = f.close_after(s)
    if c == s or W(c).weekday() == 5: continue
    y = W(s).year
    if y not in al: continue
    al[y] += 1; u = np.searchsorted(k, [c // 5000 - 180, c // 5000 + 900]); x = k[u[0]:u[1]]; no[y] += int(len(x) > 1 and np.diff(x).max() <= 120)
print("วันที่ปฏิทินบอกว่าปิดกลางสัปดาห์ แต่ tick ไม่ขาดเกิน 10 นาที", {y: f"{no[y]}/{al[y]}" for y in al})
