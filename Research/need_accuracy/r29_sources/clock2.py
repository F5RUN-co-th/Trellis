# weekly verdict against rule: 2011-2018 = New York local (US DST) ; 2019-2020 = UTC-5 winter / UTC-4 while EU DST
import sys;sys.path.insert(0,sys.argv[2]);import clock as C
import numpy as np,datetime as dt,collections
R=sys.argv[1];H=lambda s:None if s=='--' else int(s[:2])*60+int(s[3:])
ANC={"SPXUSD":(570,),"WTIUSD":(630,),"BCOUSD":(630,),"UDXUSD":(570,)}
END={990,1065,1080,1200,1215}  # New York times seen as session re-open
data={}
for s in ANC:
    D,_=C.load(s);data[s]=D;tot=collections.Counter();exc=[];w=open(f"{R}/clock_verdict_{s}.csv",'w',newline='\n');w.write("week_mon,off_by_reopen_min,off_by_jump_min,expected_off_min,verdict\n")
    for l in open(f"{R}/clock_{s}.csv").readlines()[1:]:
        f=l.strip().split(',');m=dt.date.fromisoformat(f[0]);mis=C.us(m)!=C.eu(m);exp=-60 if mis and m.year>=2019 else 0
        def reopen(x):
            if x is None:return None
            r=[k for k in(0,-60,60) if any(abs(x-k-e)<=3 for e in END)];return exp if exp in r else (r[0] if r else None)
        a=reopen(H(f[9]));b=reopen(H(f[6]))
        ds=[D[m+dt.timedelta(i)] for i in ([2] if 'O' in s and s!='SPXUSD' else range(5)) if m+dt.timedelta(i) in D]
        best=None
        if ds and not(s=="UDXUSD" and m.year>=2019 or s=="UDXUSD" and False):
            sc={k:C.jump(ds,ANC[s][0]+k-2,ANC[s][0]+k+3) for k in(-60,0,60)};sc={k:v[1] for k,v in sc.items() if v[0] is not None}
            if len(sc)==3: best=max(sc,key=sc.get)
        votes=[x for x in(a,b) if x is not None]
        if votes and all(x==exp for x in votes): v='ok' if best in(exp,None) else 'ok_reopen_only'
        elif exp in votes or best==exp: v='mixed'
        elif not votes and best is None: v='no_data'
        else: v='EXCEPTION'
        tot[(m.year,v)]+=1
        if v in('EXCEPTION','no_data','mixed'): exc.append(f"{m}:{v}(gap {f[8]}->{f[9]} sun {f[6]} jump {f[3]} bars {f[11]})")
        w.write(f"{m},{a if a is not None else b},{best},{exp},{v}\n")
    print("##",s);[print(y,{k[1]:v for k,v in sorted(tot.items()) if k[0]==y}) for y in range(2011,2021)];print('\n'.join(exc))
print("## change Sundays: hours with bars")
for s in ("SPXUSD","WTIUSD","UDXUSD"):
    for d in ("2018-03-11","2018-03-25","2018-10-28","2018-11-04","2019-03-10","2019-03-31","2019-10-27","2019-11-03","2020-03-08","2020-03-29","2020-10-25","2020-11-01"):
        v=data[s].get(dt.date.fromisoformat(d));print(s,d,{h:int(np.isfinite(v[h*60:h*60+60]).sum()) for h in range(14,24) if np.isfinite(v[h*60:h*60+60]).any()} if v is not None else None)
# UDX: is range co-moving with SPX? (unsigned) and is level plausible for a dollar index?
for y in range(2011,2021):
    A=[];B=[]
    for d,v in data["UDXUSD"].items():
        u=data["SPXUSD"].get(d)
        if d.year==y and u is not None: A.append(v[480:960]);B.append(u[480:960])
    a=np.concatenate(A);b=np.concatenate(B);k=np.isfinite(a)&np.isfinite(b);r=lambda x:np.argsort(np.argsort(x));print(y,'UDX~SPX rank corr of minute range',round(float(np.corrcoef(r(a[k]),r(b[k]))[0,1]),2))
