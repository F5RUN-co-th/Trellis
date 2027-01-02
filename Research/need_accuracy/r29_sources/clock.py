# Clock check: unsigned minute range only (high-low)/close. No sign, no return printed.
import sys
import numpy as np,datetime as dt,collections
R=sys.argv[1]
def load(s):
    D={};prev=None;back=[]
    for l in open(f"{R}/{s}_M1_2011_2020.csv"):
        if l[0]=='t':continue
        t,o,h,lo,c=l.rstrip().split(',')
        if prev and t<prev: back.append((prev,t))
        prev=t
        d=t[:8]
        if d not in D: D[d]=np.full(1440,np.nan)
        D[d][int(t[9:11])*60+int(t[11:13])]=(float(h)-float(lo))/float(c)
    return {dt.date(int(k[:4]),int(k[4:6]),int(k[6:])):v for k,v in D.items()},back
def nth(y,m,n):
    d=dt.date(y,m,1);d+=dt.timedelta((6-d.weekday())%7);return d+dt.timedelta(7*(n-1))
def last(y,m):
    d=dt.date(y,m,31);return d-dt.timedelta((d.weekday()+1)%7)
us=lambda d:nth(d.year,3,2)<=d<nth(d.year,11,1)
eu=lambda d:last(d.year,3)<=d<last(d.year,10)
hm=lambda m:'--' if m is None else f"{m//60:02d}:{m%60:02d}"
def jump(days,lo,hi,a=5,b=15):
    # mean over days of log(range after)/log(before); argmax minute
    X=[]
    for v in days:
        if np.isfinite(v[lo-b:hi+a]).mean()<.6: continue
        x=np.nan_to_num(v);cs=np.r_[0,np.cumsum(x)];n=np.r_[0,np.cumsum(np.isfinite(v))]
        m=np.arange(lo,hi);e=1e-6
        X.append(np.log((cs[m+a]-cs[m])/a+e*5)-np.log((cs[m]-cs[m-b])/b+e*5))
    if not X: return None,0,0
    J=np.mean(X,0);i=int(J.argmax());K=J.copy();K[max(0,i-6):i+7]=-9
    return lo+i,J[i],J[i]-K.max()
def gaps(D,days):
    # daily break: longest run without bars 14:00..next 04:00 for Mon-Thu
    A=[]
    for d in days:
        if d.weekday()>3 or d+dt.timedelta(1) not in D or d not in D: continue
        v=np.r_[D[d][840:],D[d+dt.timedelta(1)][:240]];f=np.flatnonzero(np.isfinite(v))
        if len(f)<100: continue
        g=np.diff(f);i=int(g.argmax());A.append(((840+int(f[i])+1)%1440,(840+int(f[i+1]))%1440,int(g[i])))
    if not A: return None,None,None
    med=lambda k:int(sorted(a[k] for a in A)[len(A)//2]);return med(0),med(1),med(2)
if __name__=='__main__':
    for s in ("SPXUSD","WTIUSD","BCOUSD","UDXUSD"):
        D,back=load(s);print("##",s,"days",len(D),"time goes back at",back)
        w=open(f"{R}/clock_{s}.csv",'w',newline='\n');w.write("week_mon,us_dst,eu_dst,jump_min,jump_size,jump_lead,sun_first,fri_last,gap_start,gap_end,gap_len,bars\n")
        M=sorted({d-dt.timedelta((d.weekday()+1)%7)+dt.timedelta(1) for d in D})
        for m in M:
            ds=[m+dt.timedelta(i) for i in range(5)];have=[D[d] for d in ds if d in D]
            if s=="SPXUSD": j=jump(have,420,690)
            elif s in("WTIUSD","BCOUSD"): j=jump([D[ds[2]]] if ds[2] in D else [],510,720)
            else: j=jump(have,420,690)
            su=m-dt.timedelta(1);f=lambda d,k:(None if d not in D or not np.isfinite(D[d]).any() else int(np.flatnonzero(np.isfinite(D[d]))[k]))
            g=gaps(D,ds);nb=sum(int(np.isfinite(v).sum()) for v in have)
            w.write(f"{m},{int(us(m))},{int(eu(m))},{hm(j[0])},{j[1]:.2f},{j[2]:.2f},{hm(f(su,0))},{hm(f(ds[4],-1))},{hm(g[0])},{hm(g[1])},{g[2]},{nb}\n")
        w.close()
        L=[l.split(',') for l in open(f"{R}/clock_{s}.csv")][1:]
        for y in range(2011,2021):
            for nm,c in (("winter(US0 EU0)",('0','0')),("summer(US1 EU1)",('1','1')),("mis-Mar(US1 EU0)&Oct",('1','0'))):
                q=[l for l in L if l[0][:4]==str(y) and (l[1],l[2])==c]
                T=lambda k,n=3:' '.join(f"{a}x{b}" for a,b in collections.Counter(l[k] for l in q).most_common(n))
                print(y,nm,len(q),'| jump',T(3,4),'| sun',T(6),'| fri',T(7,2),'| gap',T(8),'->',T(9))
