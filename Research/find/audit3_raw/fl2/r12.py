# HistData label rule. FX only: no gold is opened. usage: r12.py <Scripts> <hist folder> <fx1 npz or -> 
import sys, os, collections
sys.path.insert(0, sys.argv[1]); import numpy as np, fl2_confirm as C
from datetime import date, datetime, timedelta
o0=date(1970,1,1).toordinal(); eu=lambda y:(C.last(y,3),C.last(y,10))
def phase(d): u=C.us(d.year)[0]<=d<C.us(d.year)[1]; e=eu(d.year)[0]<=d<eu(d.year)[1]; return "both" if u and e else "US only" if u else "EU only" if e else "winter"
ref=np.load(sys.argv[3]) if sys.argv[3]!="-" else None
def lag(T,P,t,p,c):   # best shift of reference minutes (hour steps) for a day
    r=[]
    for k in c: i=np.searchsorted(T,t+k); i=np.minimum(i,len(T)-1); ok=T[i]==t+k; v=np.where(ok,P[i],np.nan); a,b=np.diff(v),np.diff(p); m=np.isfinite(a)&np.isfinite(b)&(np.diff(t)==1); r.append(np.corrcoef(a[m],b[m])[0,1] if m.sum()>200 and a[m].std()>0 and b[m].std()>0 else np.nan)
    return r
for s in ("EURUSD","USDJPY"):
    dup=collections.Counter(); NEWS=collections.defaultdict(list); L=collections.defaultdict(collections.Counter); NF=[]; odd=[]
    for y in [*range(2003,2011),*range(2012,2021)]:
        x=[q.split(";") for q in open(os.path.join(sys.argv[2],f"DAT_ASCII_{s}_M1_{y}.csv")).read().split("\n") if q.strip()]
        t=np.array([f"{q[0][:4]}-{q[0][4:6]}-{q[0][6:8]}T{q[0][9:11]}:{q[0][11:13]}" for q in x],"M8[m]").astype(np.int64); p=np.log(np.array([float(q[4]) for q in x])); u,n=np.unique(t,return_counts=True)
        for v in u[n>1]: dup[str(v.astype("M8[m]"))[:13]]+=1
        u,i=np.unique(t,return_index=True); p=p[i]
        for d in np.unique(u//1440):
            D=date.fromordinal(o0+int(d))
            if D.weekday()>4: continue
            f=phase(D); a=np.searchsorted(u,[d*1440+440,d*1440+640]); q=np.full(200,np.nan); q[u[a[0]:a[1]]-d*1440-440]=p[a[0]:a[1]]; m=np.abs(np.diff(q)); 
            if np.isfinite(m).sum()>150: NEWS[y,f].append(m/np.nanmean(m))
            if D.weekday()==4 and D.day<=7 and f in ("US only","EU only") and np.isfinite(m).sum()>150: k=int(np.nanargmax(m))+441; NF.append(f"{D} {f} {k//60:02d}:{k%60:02d}")
            if ref is not None and y>=2012:
                a=np.searchsorted(u,[d*1440+60,d*1440+960]); tt=u[a[0]:a[1]]
                if len(tt)>400:
                    base=C.V.M.server(tt+300); r=lag(ref[s+"_t"],ref[s+"_p"],base,p[a[0]:a[1]],(-60,0,60)) ; b=lag(ref[s+"_t"],ref[s+"_p"],base,p[a[0]:a[1]],(-1,1,-61,-59,59,61)) if f!="winter" and D.day<8 else [0]
                    if np.isfinite(r).any(): k=int(np.nanargmax(r)); L[y,f][(-60,0,60)[k]]+=1; (np.nanmax(r)<.5 or np.nanmax(b)>np.nanmax(r)) and odd.append((str(D),np.round(r,2).tolist()))
    print(s,"duplicate labels by hour",dict(dup))
    for k in sorted(NEWS):
        z=np.nanmean(NEWS[k],0); j=int(np.nanargmax(z))+441; e=lambda h:z[h-441]; print(s,k[0],k[1],"days",len(NEWS[k]),f"largest move minute (label) {j//60:02d}:{j%60:02d} · size at 07:30 {e(450):.1f} 08:30 {e(510):.1f} 09:30 {e(570):.1f}", "· HistData read as fixed EST matches FXCM shifted by" if L.get(k) else "",dict(L.get(k,{})),flush=True)
    print(s,"first Fridays in weeks when US and EU differ, largest minute:",NF); print(s,"days with weak or other-minute match",len(odd),odd[:12],flush=True)
