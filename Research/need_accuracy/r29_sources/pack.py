"""HistData → เวลา server · ก่อน 16 ธ.ค. 2018 ไฟล์เป็นเวลานิวยอร์ก (DST สหรัฐ) หลังจากนั้น = server − 7 ชั่วโมง (DST ยุโรป)
พิมพ์แค่ขนาดการขยับ ไม่พิมพ์ทิศ · usage: pack.py <โฟลเดอร์> <symbol>"""
import sys, datetime as D, numpy as np, pandas as pd
from zoneinfo import ZoneInfo as Z
R, sym = sys.argv[1], sys.argv[2]; NY, HEL, E0 = Z("America/New_York"), Z("Europe/Helsinki"), D.date(1970, 1, 1)
x = pd.read_csv(f"{R}/{sym}_M1_2011_2020.csv"); x.columns = [k.lower() for k in x.columns]; s0 = str(x.iloc[0, 0]); print("ช่อง", list(x.columns), "เวลาแรก", s0)
raw = pd.to_datetime(x.iloc[:, 0].astype(str), format="%Y%m%d %H%M%S" if "-" not in s0 else None); assert raw.max() < pd.Timestamp("2021-01-01")
m = (raw.to_numpy().astype("datetime64[m]").astype(np.int64)); d = m // 1440; U = np.unique(d)


def shift(k):
    q = E0 + D.timedelta(int(k))
    if q >= D.date(2018, 12, 16): return 420
    a = D.datetime(q.year, q.month, q.day, 18, tzinfo=NY); return int((a.astimezone(HEL).replace(tzinfo=None) - a.replace(tzinfo=None)).total_seconds() // 60)


t = m + np.array([shift(k) for k in U])[np.searchsorted(U, d)]; p = x["close"].to_numpy(np.float64); back = int((np.diff(t) <= 0).sum())
n = len(t); _, i = np.unique(t[::-1], return_index=True); i = n - 1 - i; t, p = t[i], p[i]; np.savez_compressed(f"{R}/{sym}.npz", t=t.astype(np.int32), c=p.astype(np.float32))
print(sym, "แถว", n, "เหลือ", len(p), "จุดที่เวลาไม่เดินหน้า", back, "ช่วง", E0 + D.timedelta(int(t[0] // 1440)), E0 + D.timedelta(int(t[-1] // 1440)))
r = np.abs(np.diff(np.log(p))); u = t[1:]; r = np.where(np.diff(t) == 1, r, np.nan); at = 570 if sym.startswith("SPX") else 630; W = {}
for k in np.unique(u // 1440):
    q = E0 + D.timedelta(int(k))
    if q.weekday() > 4 or (at == 630 and q.weekday() != 2): continue
    z = D.datetime(q.year, q.month, q.day, at // 60, at % 60, tzinfo=NY).astimezone(HEL); g = int(k) * 1440 + z.hour * 60 + z.minute; odd = z.hour * 60 + z.minute - at != 420; v = []
    for s in (-60, 0, 60):
        a, b = np.searchsorted(u, [g + s, g + s + 3]); e, f = np.searchsorted(u, [g + s - 20, g + s]); v.append(np.nanmean(r[a:b]) / np.nanmean(r[e:f]) if np.isfinite(r[a:b]).any() and np.nansum(r[e:f]) > 0 else np.nan)
    W.setdefault((q.year, odd), []).append(v)
print("ปี · DST สหรัฐกับยุโรปไม่ตรงกันไหม · ขนาดขยับ 3 นาทีแรกเทียบ 20 นาทีก่อน ที่ [เร็วไป 1 ชม., ตรง, ช้าไป 1 ชม.] · จำนวนวัน")
for k in sorted(W): print(k[0], "ไม่ตรง" if k[1] else "ตรง   ", np.round(np.nanmedian(np.array(W[k]), 0), 2), len(W[k]))
