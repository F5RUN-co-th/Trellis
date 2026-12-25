# labels only: Sunday-night hours (label 18h to 23h) that are absent or repeated, 2003-2010 and 2012-2020, both pairs. No price used
import sys, os
from datetime import date
from collections import Counter
for s in ("EURUSD","USDJPY"):
    for y in list(range(2003,2011))+list(range(2012,2021)):
        C=Counter(); seen=Counter()
        for l in open(os.path.join(sys.argv[1],f"DAT_ASCII_{s}_M1_{y}.csv")):
            C[l[:11]]+=1; seen[l[:13]]+=1
        rep=Counter(k[:11] for k,v in seen.items() if v>1); miss=[]
        for d in sorted({k[:8] for k in C}):
            if date(int(d[:4]),int(d[4:6]),int(d[6:])).weekday()==6 and C[d+" 18"]>=20 and C[d+" 20"]>=20 and C[d+" 19"]<10: miss.append(d)
        print(s,y,"absent 19h:",miss,"repeated:",dict(rep),flush=True)
