"""XA-1: เวลาของ FXCM เทียบ Dukascopy (UTC) ด้วยคู่เงินเดียวกัน · ชั่วโมงละหนึ่งไฟล์ต่อสัปดาห์
usage: python xa1_clock_direct.py <fx.npz> <โฟลเดอร์ Scripts ที่มี de2_data.py> <โฟลเดอร์เก็บไฟล์>"""
import os, sys, time
sys.path.insert(0, sys.argv[2]); sys.stdout.reconfigure(encoding="utf-8")
from datetime import date, datetime, timedelta, timezone
import numpy as np
import de2_data as D
sun = lambda y, m, n: (lambda f: f + timedelta(days=(6 - f.weekday()) % 7 + 7 * (n - 1)))(date(y, m, 1)); last = lambda y, m: max(date(y, m, x) for x in range(25, 32) if date(y, m, x).weekday() == 6)
mon = [date(2012, 1, 2) + timedelta(days=7 * i) for i in range(470)]; mis = [d for d in mon if sun(d.year, 3, 2) <= d < last(d.year, 3) or last(d.year, 10) <= d < sun(d.year, 11, 1)]; weak = [date(2013, 3, 25), date(2016, 6, 27), date(2019, 9, 9), date(2019, 10, 21)]
jobs = [("EURUSD", d) for d in sorted(set(mis + weak))] + [("USDJPY", d) for d in weak]; Z = np.load(sys.argv[1]); get = D.Site(1.); os.makedirs(sys.argv[3], exist_ok=True); bad = 0; low = 1.
for s, m in jobs:
    t = datetime(m.year, m.month, m.day, 14) + timedelta(days=2); f = os.path.join(sys.argv[3], f"{s}_{t:%Y%m%d_%H}.bi5")
    if not os.path.exists(f):
        for i in range(4):
            try: code, b = get(f"/datafeed/{s}/{t:%Y}/{t.month - 1:02d}/{t:%d}/{t:%H}h_ticks.bi5"); D.decode(b); open(f, "wb").write(b); break
            except Exception as e: err = f"{type(e).__name__}"; time.sleep(20 * (i + 1))
        else: bad += 1; print(s, m, "ดึงไม่ได้", err, flush=True); continue
    k = D.decode(open(f, "rb").read()); q = np.log(k["bid"].astype(float) + k["ask"]); mi = k["ms"] // 60000; x = np.full(60, np.nan); x[mi] = q          # ค่าสุดท้ายของแต่ละนาที
    a = int((t.replace(tzinfo=timezone.utc).astimezone(D.EET).replace(tzinfo=None) - datetime(1970, 1, 1)).total_seconds()) // 60; T, P = Z[s + "_t"], Z[s + "_p"]; y = np.full(300, np.nan); i = slice(*np.searchsorted(T, [a - 120, a + 180])); y[T[i] - a + 120] = P[i]; dx, dy = np.diff(x), np.diff(y); c = []
    for g in range(-120, 121): v = dy[120 + g:179 + g]; o = np.isfinite(dx) & np.isfinite(v); c.append(np.corrcoef(dx[o], v[o])[0, 1] if o.sum() >= 40 and dx[o].std() > 0 and v[o].std() > 0 else np.nan)
    c = np.array(c); b = int(np.nanargmax(c)) - 120 if np.isfinite(c).any() else None; ok = b == 0 and c[120] >= .8; bad += not ok; low = min(low, c[120]); print(s, m, "ช่วงเปลี่ยนเวลา" if m in mis else "", "ส่วนต่าง", b, f"ที่ 0 {c[120]:.3f}" + (f" · รองลงมา {np.nanmax(np.delete(c, 120)):.3f}"), "" if ok else "✗", flush=True)
print(f"ไฟล์ {len(jobs)} · สัปดาห์เปลี่ยนเวลา {len(mis)} · ค่าที่ 0 ต่ำสุด {low:.3f} · ไม่ผ่าน {bad}\n[direct] {'PASS' if not bad and len(mis) == 32 else 'FAIL'}"); sys.exit(1 if bad or len(mis) != 32 else 0)
