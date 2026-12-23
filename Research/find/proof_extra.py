import lzma, sys, glob
import numpy as np
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
R = np.dtype([("s", ">u4"), ("o", ">u4"), ("c", ">u4"), ("l", ">u4"), ("h", ">u4"), ("v", ">f4")]); E = ZoneInfo("Europe/Athens"); N = ZoneInfo("America/New_York"); d, m = sys.argv[1:3]
for x in ("2012-03-14", "2014-07-09", "2016-10-31", "2019-12-04"):
    t = datetime.strptime(x, "%Y-%m-%d").replace(tzinfo=timezone.utc); G = {tuple(r.split("\t")[:2]) for r in open(f"{m}/XAUUSD_M1_{x[:4]}.csv", encoding="utf-8")}; k = np.frombuffer(lzma.decompress(open(f"{d}/XAUUSD_{t:%Y%m%d}.bi5", "rb").read()), R); u = [t + timedelta(seconds=int(s)) for s in k["s"]]; have = [tuple(a.astimezone(E).strftime("%Y.%m.%d %H:%M:00").split()) in G for a in u]; tr = k["v"] > 0
    ex = [i for i in range(len(k)) if tr[i] and not have[i]]; print(x, "bars", len(k), "traded", int(tr.sum()), "extra", len(ex), "| csv minutes with zero-volume candle", sum(have[i] and not tr[i] for i in range(len(k))))
    a = 0
    for j in range(1, len(ex) + 1):
        if j == len(ex) or ex[j] != ex[j - 1] + 1:
            s = ex[a:j]; print("   UTC", u[s[0]].strftime("%H:%M"), "-", u[s[-1]].strftime("%H:%M"), "NY", u[s[0]].astimezone(N).strftime("%H:%M"), "n", len(s), "vol", [round(float(k["v"][i]), 5) for i in s[:6]], "close", [int(k["c"][i]) for i in s[:4]], "flat", sum(k["h"][i] == k["l"][i] for i in s)); a = j
    v = k["v"][tr]; print("   volume median of all traded", float(np.median(v)), "| csv bars in the server day from 00:00 to 00:59:", sum(q[0] == x.replace("-", ".") and q[1] < "01:00:00" for q in G), "| csv gap minutes around the daily break:", [q for q in sorted(h for a, h in G if a == x.replace("-", ".")) if q[:2] in ("22", "23", "01")][:0])
