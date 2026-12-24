# HistData labels only (no prices): label of the first bar after each weekend gap, by calendar phase. usage: <hist folder>
import sys, glob, os, collections; sys.stdout.reconfigure(encoding="utf-8")
from datetime import datetime, date, timedelta
sun=lambda y,m,n:(lambda f:f+timedelta(days=(6-f.weekday())%7+7*(n-1)))(date(y,m,1)); last=lambda y,m:max(date(y,m,x) for x in range(25,32) if date(y,m,x).weekday()==6)
us=lambda y:(sun(y,4,1),last(y,10)) if y<2007 else (sun(y,3,2),sun(y,11,1)); eu=lambda y:(last(y,3),last(y,10))
for s in ("EURUSD","USDJPY"):
    for y in [*range(2003,2011),*range(2012,2021)]:
        T=[datetime.strptime(x[:15],"%Y%m%d %H%M%S") for x in open(os.path.join(sys.argv[1],f"DAT_ASCII_{s}_M1_{y}.csv")) ]; C=collections.defaultdict(collections.Counter)
        for a,b in zip(T,T[1:]):
            if (b-a).total_seconds()>86400 and b.weekday() in (6,0): d=b.date(); u=us(y)[0]<=d<us(y)[1]; e=eu(y)[0]<=d<eu(y)[1]; C["US+EU summer" if u and e else "winter" if not (u or e) else "US only" if u else "EU only"][f"{b:%H}h"]+=1; C["Friday close "+("US summer" if us(y)[0]<=a.date()<us(y)[1] else "US winter")][f"{a:%H}h"]+=1
        print(s,y,{k:dict(v.most_common(3)) for k,v in sorted(C.items())})
