import sys, numpy as np
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
E = ZoneInfo("Europe/Athens"); N = ZoneInfo("America/New_York")
for y in range(2012, 2021):
    L = [r.split("\t") for r in open(f"{sys.argv[1]}/XAUUSD_M1_{y}.csv", encoding="utf-8")]; t = np.array([r[0].replace(".", "-") + "T" + r[1][:2] for r in L], "M8[h]"); h, c = np.unique(t, return_counts=True); H = np.zeros(24, int); days = set()
    for a, n in zip(h.astype(object), c):
        k = a.replace(tzinfo=E).astimezone(N); H[k.hour] += n
        if k.hour == 17: days.add((str(k.date()), int(n)))
    print(y, "bars in NY hour 17:", H[17], "on", len(days), "days | hour 16:", H[16], "hour 18:", H[18], "| largest", sorted(days, key=lambda v: -v[1])[:3])
