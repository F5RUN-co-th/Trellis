"""exness_spread.py — spread ทองรายชั่วโมงและราคาล่าสุดหนึ่งค่าจากไฟล์ history ของ MT5 (Exness XAUUSDm ปี 2026) สำหรับใบ DB-1
วินอนุญาต 26 ธ.ค. 2026: อ่านเฉพาะ spread กับราคาล่าสุด · ไม่พิมพ์และไม่เก็บการเคลื่อนของราคา ทิศ หรือความผันผวน
usage: exness_spread.py <2026.hcc> <cost.csv ใหม่> | --selftest
กติกา: record 60 byte = เวลา, เปิด, สูง, ต่ำ, ปิด, จำนวน tick, spread (point), ปริมาณ · point = 0.001
  นาฬิกาของไฟล์ต้องเป็น UTC: แท่งแรกหลังตลาดพักรายวันต้องตรง 18:00 นิวยอร์ก (± 5 นาที) อย่างน้อย 95% ของวัน ไม่ถึง = หยุด
  ชั่วโมง server = UTC + eet() ของ db1_drift_fade · ค่ารายชั่วโมง = ระดับ 90% ของทุกแท่ง · ใช้ค่าที่สูงกว่าระหว่างทั้งไฟล์กับ 30 วันล่าสุด · ชั่วโมงใดไม่ถึง 100 แท่งใน 30 วัน ใช้ทั้งไฟล์
  PRICE = ราคาปิดของแท่งสุดท้าย
  ฉบับแรก (a713019) ใช้ค่าเฉลี่ย เปลี่ยนเป็นระดับ 90% หลังเห็น spread แต่ก่อนเห็นทิศหรือกำไร: spread ในแท่งน่าจะเป็นค่าต่ำสุดของนาที และ DB-1 เข้าตอนตลาดแรง ค่าเฉลี่ยจึงต่ำเกินจริง"""
import csv, datetime as D, os, struct, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "Scripts"))
import db1_drift_fade as F
REC = np.dtype([("t", "<i8"), ("o", "<f8"), ("h", "<f8"), ("l", "<f8"), ("c", "<f8"), ("n", "<i8"), ("s", "<i4"), ("v", "<i8")]); U0 = D.datetime(1970, 1, 1); ONE = struct.Struct("<q4dqiq")

def bars(b, year):
    """เดินทั้งไฟล์: ตรงรูป record = เก็บ ไม่ตรง = ขยับ 1 byte และนับเป็น byte ที่ข้าม"""
    lo, hi = (int((D.datetime(y, 1, 1) - U0).total_seconds()) for y in (year, year + 1)); at, i, skip = [], 0, 0
    while i + 60 <= len(b):
        t, o, h, l, c, n, s, v = ONE.unpack_from(b, i)
        if lo <= t < hi and t % 60 == 0 and 100 < l <= min(o, c) and max(o, c) <= h < 1e5 and 0 < n < 1e7 and 0 <= s < 1e6: at.append(i); i += 60
        else: i += 1; skip += 1
    r = np.concatenate([np.frombuffer(b, REC, 1, i) for i in at]) if at else np.empty(0, REC); u, k = np.unique(r["t"], return_index=True); return r[k], len(r) - len(u), skip

def table(t, s):
    """(24 × [ทั้งไฟล์, 30 วันล่าสุด, จำนวนแท่งทั้งไฟล์, จำนวนแท่ง 30 วัน]), ค่าที่ใช้, ส่วนของวันที่นาฬิกาตรง"""
    u = [U0 + D.timedelta(seconds=int(x)) for x in np.unique(t // 3600) * 3600]; off = {int((x - U0).total_seconds()) // 3600: (F.eet(x), F.ny_off(x)) for x in u}
    h = np.array([(x + off[int(x)][0]) % 24 for x in t // 3600]); w = t >= t[-1] - 30 * 86400; j = np.flatnonzero(np.diff(t) >= 40 * 60) + 1; j = j[np.diff(t)[j - 1] <= 3 * 3600]          # พักรายวัน 1 ชั่วโมง ไม่นับสุดสัปดาห์
    ny = np.array([(t[i] + off[int(t[i] // 3600)][1] * 3600) % 86400 for i in j]); good = float((abs(ny - 18 * 3600) <= 300).mean()) if len(j) else 0.
    A = np.array([[np.quantile(s[h == q], .9) if (h == q).any() else np.nan, np.quantile(s[(h == q) & w], .9) if ((h == q) & w).sum() >= 100 else np.nan, (h == q).sum(), ((h == q) & w).sum()] for q in range(24)]); return A, np.fmax(A[:, 0], A[:, 1]), good, len(j)

def run(path, out, year=2026):
    if os.path.exists(out): raise SystemExit("STOP มี cost.csv แล้ว")
    b = open(path, "rb").read(); r, dup, skip = bars(b, year); t = r["t"]; s = r["s"] * .001; f = lambda x: f"{U0 + D.timedelta(seconds=int(x)):%Y-%m-%d %H:%M}"
    print(f"ไฟล์ {len(b)} byte · {len(r)} แท่ง · เวลาซ้ำ {dup} · ข้าม {skip} byte · {f(t[0])} ถึง {f(t[-1])} UTC · spread 0 = {(s == 0).sum()} แท่ง")
    if skip > .02 * len(b) or (s == 0).any(): raise SystemExit("STOP อ่านรูปไฟล์ไม่ครบ หรือมี spread 0")
    A, use, good, n = table(t, s); print(f"เปิดหลังพักตรง 18:00 นิวยอร์ก {good:.1%} จาก {n} วัน")
    if good < .95: raise SystemExit("STOP นาฬิกาของไฟล์ไม่ใช่ UTC")
    if not np.isfinite(use).all(): raise SystemExit(f"STOP ไม่มีข้อมูลชั่วโมง {np.flatnonzero(~np.isfinite(use))}")
    print("ชั่วโมง server | ทั้งไฟล์ | 30 วันล่าสุด | ใช้ | แท่งทั้งไฟล์ | แท่ง 30 วัน")
    for q in range(24): print(f"{q:02d} | {A[q, 0]:.3f} | {A[q, 1]:.3f} | {use[q]:.3f} | {A[q, 2]:.0f} | {A[q, 3]:.0f}")
    print("spread ทั้งไฟล์ ต่ำสุด กลาง 90% 99% สูงสุด:", " ".join(f"{x:.3f}" for x in np.quantile(s, (0, .5, .9, .99, 1)))); print(f"PRICE = {r['c'][-1]:.3f} ({f(t[-1])} UTC)")
    with open(out, "x", newline="", encoding="utf-8") as h: w = csv.writer(h); w.writerow(["hour", "spread"]); w.writerows((q, f"{use[q]:.4f}") for q in range(24))
    F.costs(out); return 0

def selftest():
    bad = []
    def ok(n, c, x=""): print("ok  " if c else "FAIL", n, x); bad.extend([] if c else [n])
    def make(shift):
        o = []; day = D.datetime(2026, 2, 2)
        for d in range(120):
            x = day + D.timedelta(days=d)
            if x.weekday() > 4: continue
            for m in range(0, 1440):
                u = x + D.timedelta(minutes=m); ny = u + D.timedelta(hours=F.ny_off(u))
                if ny.hour == 17 or (ny.weekday() == 4 and ny.hour > 17): continue
                q = (u.hour + F.eet(u)) % 24; o.append(ONE.pack(int((u - U0).total_seconds()) + shift * 3600, 3000, 3001, 2999, 3000.5, 9, 200 + q + (100 if d > 100 and q == 9 else 0), 0))
        return b"HEAD" * 50 + b"".join(o[:5000]) + b"\x07" * 33 + b"".join(o[5000:]) + o[-1], len(o)
    with tempfile.TemporaryDirectory() as td:
        p, c = os.path.join(td, "a.hcc"), os.path.join(td, "c.csv"); b, n = make(0); open(p, "wb").write(b); r, dup, skip = bars(b, 2026); ok("พบครบ ตัดซ้ำ และนับที่ข้าม", (len(r), dup, skip) == (n, 1, 233), (len(r), dup, skip)); run(p, c); z = F.costs(c)
        ok("ชั่วโมง server ถูกข้ามฤดู", all(abs(z[q] - (.2 + q / 1000)) < 1e-4 for q in range(24) if q != 9), z); ok("ใช้ค่าที่แพงกว่า", z[9] > .25, z[9])
        for k in (2, -1): open(p, "wb").write(make(k)[0]); 
        try: run(p, os.path.join(td, "d.csv")); ok("นาฬิกาผิด = หยุด", False)
        except SystemExit as e: ok("นาฬิกาผิด = หยุด", "UTC" in str(e), e)
    print("SELFTEST", "FAIL" if bad else "PASS"); return 1 if bad else 0

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); v = sys.argv[1:]
    if v == ["--selftest"]: raise SystemExit(selftest())
    if len(v) != 2: raise SystemExit(__doc__)
    raise SystemExit(run(*v))
