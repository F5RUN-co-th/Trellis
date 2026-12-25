# Sunday nights around the European clock change 2019-2020: HistData label against FXCM server minute, hour by hour. FX only
import sys, os, numpy as np
from datetime import date
z=np.load(sys.argv[2]); o0=date(1970,1,1).toordinal()
for s in ("EURUSD","USDJPY"):
    T,P=z[s+"_t"],z[s+"_p"]
    for D in (date(2019,3,10),date(2019,3,31),date(2019,10,27),date(2019,11,3),date(2020,3,8),date(2020,3,29),date(2020,10,25),date(2020,11,1)):
        a=D.strftime("%Y%m%d"); b=date.fromordinal(D.toordinal()+1).strftime("%Y%m%d"); R=[l for l in open(os.path.join(sys.argv[1],f"DAT_ASCII_{s}_M1_{D.year}.csv")) if l[:8] in (a,b) and not (l[:8]==b and int(l[9:11])>=6)]
        seg=[]; prev=None                                  # split where the label hour changes or time goes back, in file order
        for l in R:
            t=(date(int(l[:4]),int(l[4:6]),int(l[6:8])).toordinal()-o0)*1440+int(l[9:11])*60+int(l[11:13])
            if prev is None or t<=prev or t//60!=prev//60: seg.append([])
            seg[-1].append((t,np.log(float(l.split(";")[4])))); prev=t
        o=[]
        for g in seg:
            t=np.array([x[0] for x in g]); p=np.array([x[1] for x in g]); c={}
            for k in range(300,541,60):
                i=np.minimum(np.searchsorted(T,t+k),len(T)-1); v=np.where(T[i]==t+k,P[i],np.nan); u,w=np.diff(v),np.diff(p); m=np.isfinite(u)&(np.diff(t)==1)
                if m.sum()>=25 and u[m].std()>0 and w[m].std()>0: c[k//60]=np.corrcoef(u[m],w[m])[0,1]
            k=max(c,key=c.get) if c else None; o.append(f"{t[0]%1440//60:02d}h n{len(t)} "+(f"+{k}({c[k]:.2f})" if c else "-"))
        print(s,D," | ".join(o),flush=True)
