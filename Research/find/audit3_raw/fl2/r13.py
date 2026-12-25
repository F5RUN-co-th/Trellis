# HistData 2003-2006 only, FX only: in the one week a year when only Europe is on summer time, which label holds the 08:30 New York releases, day by day, both pairs together
import sys, os, numpy as np
from datetime import date
W={2003:(date(2003,3,30),date(2003,4,6)),2004:(date(2004,3,28),date(2004,4,4)),2005:(date(2005,3,27),date(2005,4,3)),2006:(date(2006,3,26),date(2006,4,2))}
for y,(a,b) in W.items():
    Z={}
    for s in ("EURUSD","USDJPY"):
        for l in open(os.path.join(sys.argv[1],f"DAT_ASCII_{s}_M1_{y}.csv")):
            if a.strftime("%Y%m%d")<=l[:8]<b.strftime("%Y%m%d"): Z.setdefault((l[:8],s),{})[int(l[9:11])*60+int(l[11:13])]=np.log(float(l.split(";")[4]))
    for d in sorted({k[0] for k in Z}):
        o=[]
        for s in ("EURUSD","USDJPY"):
            p=Z.get((d,s),{}); m={t:abs(p[t]-p[t-1]) for t in p if t-1 in p and 420<=t<=660}
            if len(m)<100: o.append(f"{s} few rows, first label {min(p)//60:02d}:{min(p)%60:02d}"); continue
            q=np.mean(list(m.values())); r=sorted(m,key=m.get)[::-1][:3]; o.append(f"{s} top "+" ".join(f"{t//60:02d}:{t%60:02d}({m[t]/q:.0f}x)" for t in r)+" | 08:30-31 %.1f 09:30-31 %.1f 07:30-31 %.1f"%tuple(max(m.get(h,0),m.get(h+1,0))/q for h in (510,570,450)))
        print(d,date(int(d[:4]),int(d[4:6]),int(d[6:])).strftime("%a"),"||".join(o))
