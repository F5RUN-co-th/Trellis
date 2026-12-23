"""SV-1: นับแท่งที่ตัดเพราะตลาดปิด (17:00–17:59 นิวยอร์ก) และแท่งปริมาณผิดปกติ (> 100 เท่าของค่ากลางของวัน) ในชั่วโมงที่ใบใช้ (server 01:00–20:59) รายปี · ไม่พิมพ์ราคาหรือผล · ใช้ก่อน freeze ไม่ใช่ด่าน
usage: python sv1_bars.py <dir> [XAGUSD]"""
import collections, glob, lzma, os, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); R = np.dtype([("s", ">u4"), ("o", ">u4"), ("c", ">u4"), ("l", ">u4"), ("h", ">u4"), ("v", ">f4")]); s = (sys.argv[2:] or ["XAGUSD"])[0]; T = collections.defaultdict(lambda: np.zeros(5, int)); worst = []
for f in sorted(glob.glob(os.path.join(sys.argv[1], s + "_*.bi5"))):
    d = datetime.strptime(os.path.basename(f)[len(s) + 1:-4], "%Y%m%d").replace(tzinfo=timezone.utc); k = np.frombuffer(lzma.decompress(open(f, "rb").read()), R); k = k[k["v"] > 0]; h = k["s"].astype(np.int64) // 3600
    z = lambda n: np.array([(d + timedelta(hours=i)).astimezone(ZoneInfo(n)).hour for i in range(24)])[h]; ny, sv = z("America/New_York"), z("Europe/Athens"); shut = ny == 17; use = ~shut & (sv >= 1) & (sv < 21); odd = use & (k["v"] > 100 * np.median(k["v"])) if len(k) else use
    T[d.year] += [1, len(k), shut.sum(), use.sum(), odd.sum()]; worst += [(int(odd.sum()), f"{d:%Y-%m-%d}")] if odd.any() else []
for y in sorted(T): print(y, dict(zip(("วัน", "แท่ง", "ตัดเพราะตลาดปิด", "แท่งในชั่วโมงที่ใช้", "ปริมาณผิดปกติในชั่วโมงที่ใช้"), map(int, T[y]))))
print("วันที่มีแท่งผิดปกติ", len(worst), "· มากสุด", sorted(worst, reverse=True)[:10])
