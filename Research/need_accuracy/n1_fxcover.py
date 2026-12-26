"""n1_fxcover.py — ค่าเงินรายนาทีของ HistData ปี 2003–2010 ครบและนาฬิกาตรงไหม สำหรับแยก "ทองวิ่งคนเดียว" ในขั้น 5 · อ่านเฉพาะเวลา ไม่อ่านราคา
usage: n1_fxcover.py <โฟลเดอร์ HistData> <pattern.npz>
นาฬิกา: ป้าย = เวลานิวยอร์กที่ปรับฤดูร้อนตามกฎสหรัฐ (Plan/TRELLIS-010_tracker/FL2_2.md:26, 36, 38) ไม่ใช่ EST คงที่ตามหน้าเว็บ · server = UTC+2 หนาว +3 ร้อน (EU)"""
import os, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import numpy as np
EET, NY, STALE = ZoneInfo("EET"), ZoneInfo("America/New_York"), 2; SYM = ("EURUSD", "USDJPY"); E0 = date(1970, 1, 1).toordinal(); EPOCH = datetime(1970, 1, 1)

def minutes(path):
    """นาที UTC ของทุกแท่ง"""
    with open(path, "rb") as f: s = [x[:13].decode() for x in f if len(x) > 14]
    t = np.unique(np.array([f"{x[:4]}-{x[4:6]}-{x[6:8]}T{x[9:11]}:{x[11:13]}" for x in s], "M8[m]").astype(np.int64)); h, i = np.unique(t // 60, return_inverse=True)
    return np.unique(t - np.array([int((EPOCH + timedelta(hours=int(x))).replace(tzinfo=NY).utcoffset().total_seconds()) // 60 for x in h])[i])

def server(u):
    h, i = np.unique(u // 60, return_inverse=True); return u + np.array([int(datetime.fromtimestamp(int(x) * 3600, timezone.utc).astimezone(EET).utcoffset().total_seconds()) // 60 for x in h])[i]

def year(a):
    root, pat, y = a; z = np.load(pat); r, c = np.nonzero(np.unpackbits(z[f"b{y}"], axis=1, count=17280)); k = (z[f"d{y}"][r].astype(np.int64) - E0) * 17280 + c; q = np.unique(k // 12); h = q // 60 % 24; q = q[(h >= 9)]          # นาที server 09–23 ที่ทองมี tick
    fresh, op = np.ones(len(q), bool), {}
    for s in SYM:
        u = minutes(os.path.join(root, f"DAT_ASCII_{s}_M1_{y}.csv")); t = np.sort(server(u))
        for e in (q, q - 5): i = np.searchsorted(t, e - 1, "right") - 1; fresh &= (i >= 0) & (e - 1 - t[np.maximum(i, 0)] <= STALE)
        g = np.flatnonzero(np.diff(u) > 1440); op[s] = Counter(datetime.fromtimestamp(int(u[j + 1]) * 60, timezone.utc).astimezone(NY).strftime("%a %H") for j in g)
    m = np.array([d.month for d in (date.fromordinal(int(x) // 1440 + E0) for x in q)]); return y, len(q), fresh.mean(), [fresh[m == x].mean() if (m == x).any() else np.nan for x in range(1, 13)], {s: op[s].most_common(3) for s in SYM}

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 3: sys.exit(__doc__)
    print("สัดส่วนนาทีช่วง 09–23 ที่ทองมี tick และค่าเงินทั้งสองคู่มีราคาไม่เก่าเกิน 2 นาที ทั้งต้นและปลายช่วง 5 นาที")
    with ProcessPoolExecutor(2) as ex:
        for y, n, f, M, op in ex.map(year, [(sys.argv[1], sys.argv[2], y) for y in range(2003, 2011)]):
            print(y, f"{n} นาที · ครบ {f:.1%} · รายเดือน", " ".join("-" if x != x else f"{x:.0%}" for x in M)); print("     เวลาเปิดหลังสุดสัปดาห์ (นิวยอร์ก)", op)
