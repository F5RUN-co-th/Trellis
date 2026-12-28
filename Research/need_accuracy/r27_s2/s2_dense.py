"""s2_dense - does a denser fixed list replace naming the state? simulated prices only. All of this is fixed before any run.
lists: old = the 189 forms of s2_sim. dense = old + |gold k| for the missing k of 1..12, 16, 24, 32, 60 (same shares, both ends).
state = gold still: |T| below its lowest share p. T = sum of the last L bars, or off-list 'ew': T = (5/9) T + bar (span 3.5 bars, set in advance, not tuned).
cut-offs: 95% point of the largest |t| of each list in avg 0.0138, seeds 10001-11000. evaluation seeds 20001-20400 (never used before).
PRIMARY = later top 1% g over ALL worlds; a world with no find trades the plain signal.
dense goes forward if ew yen: g >= 1.5 x old with paired 95% lower bound > 0; window 4: loses <= 10%; false finds null+avg+noise <= 5% within simulation error.
windows 3 5 6 11 are on the dense list: reported, not deciding. shrink 0.7 = next bar (noise and effect) smaller in the state: reported.
usage: test | run <state> <r> <shrink> <seed0> <n> | sum <cal> <eval>     state: 3 4 5 6 11 ew null avg noise"""
import sys, numpy as np, s2_sim as S
from s2_paper0 import need
B=S.B; P=.1; LAM=5/9; ADD=(3,5,6,7,9,10,11,12,24,32)
def world(st,r,shrink,seed):
    if st in ("null","avg","noise"): G,F,on=S.world(st,r,P,seed); return G,F,np.full(len(G),0. if st=="null" else r),on
    g=np.random.default_rng(seed); n=S.ND*B; dv=np.zeros(S.ND); q=g.standard_normal(S.ND)          # same draws and order as s2_sim.world
    for i in range(1,S.ND): dv[i]=.95*dv[i-1]+.11*q[i]
    lv=np.zeros(n); q=g.standard_normal(n)
    for i in range(1,n): lv[i]=.8*lv[i-1]+.18*q[i]
    tod=np.tile(np.exp(.35*np.cos(np.arange(B)/B*2*np.pi)),S.ND); sig=np.exp(np.repeat(dv,B)+lv)*tod
    e=g.standard_t(5,n)/np.sqrt(5/3); u=g.standard_t(5,n)/np.sqrt(5/3); yv=np.exp(.6*np.repeat(dv,B)+.2*g.standard_normal(n))*tod
    ew=st=="ew"; L=0 if ew else int(st); ker=LAM**np.arange(60) if ew else np.ones(L); thr=np.quantile(np.abs(np.convolve(e,ker)[:n]),P)
    z=e.tolist(); uu=u.tolist(); on=np.zeros(n,bool); T=0.; b=r/P; prev=False
    for i in range(n):
        if prev: z[i]=(z[i]+b*uu[i-1])*shrink
        T=LAM*T+z[i] if ew else T+z[i]-(z[i-L] if i>=L else 0.); prev=abs(T)<thr; on[i]=prev
    z=np.array(z); return z*sig, (-.29*z+np.sqrt(1-.29**2)*u)*yv, on*b, on
def score(ftr,fte,y,dol,m,q):
    c=np.quantile(np.abs(ftr),1-q); L=len(y)-1-m; k=np.where(np.abs(fte[:L])>=c)[0]
    if len(k)<10: return [0.]*5
    d=np.sign(fte[k]); z,w=d*y[m+k],d*dol[m+k]; g=z.mean()/z.std(); n=len(k)/S.YV; return [g,w.mean()-S.COST,w.std(),n,float(g>=need(max(n,1),w.std()))]
def one(st,r,shrink,seed):
    G,F,mu,on=world(st,r,shrink,seed); s,y,vg,X=S.build(G,F); N,A=S.gates(X); g1=G/np.r_[vg[0],vg[:-1]]; N2,A2=S.gates({f"|gold {k}|":np.abs(S.ma(g1,k))*k**.5 for k in ADD})
    n0=len(N); N=N+N2; A=np.vstack([A,A2]); i=slice(S.D0*B,None); s,y,vg,mu,on=s[i],y[i],vg[i],mu[i],on[i]; m=(S.DT-S.D0)*B; dol=y*vg/vg.mean()*S.DOL
    t=np.abs(S.tint(s[:m],y[:m],A[:,:m])[0]); sl=lambda q:(s[:m][q]*y[:m][q]).sum()/(s[:m][q]**2).sum(); both=lambda f:score(f[:m],f[m:],y,dol,m,.01)+score(f[:m],f[m:],y,dol,m,.02)
    o={"plain":("-",0.,0.,both(sl(np.ones(m,bool))*s)),"true":("-",0.,1.,both(mu*s) if st!="null" else [0.]*10)}
    for nm,h in (("old",n0),("dense",len(N))): j=int(t[:h].argmax()); a=A[j]>0; o[nm]=(N[j],float(t[j]),float(np.corrcoef(a[:m],on[:m])[0,1]) if on.any() else 0.,both(np.where(a,sl(a[:m]),sl(~a[:m]))*s))
    return o,[float(on.mean()),float((s*y).mean()/(s.std()*y.std())),float(y[:-1][on[:-1]].std()/y.std()) if on.any() else 1.],(n0,len(N))
def rd(f):
    D={}
    for l in open(f):
        q=l.strip().split(";")
        if q[0]=="C": D.setdefault(tuple(q[1:4]),{}).setdefault(q[5],{})[int(q[4])]=(q[6],[float(x) for x in q[7:]])
        elif q[0]=="X": D.setdefault(tuple(q[1:4]),{}).setdefault("X",{})[int(q[4])]=(q[5],[float(x) for x in q[5:]])
        else: sys.exit("bad line "+l)
    return D
def total(cal,ev):
    c=next(iter(rd(cal).values())); cut={}; ci=lambda x:f"{x.mean():.3f}±{1.96*x.std(ddof=1)/len(x)**.5:.3f}"; FF={"old":[],"dense":[]}
    for k in FF: v=np.array([x[1][0] for x in c[k].values()]); cut[k]=float(np.quantile(v,.95)); b=np.random.default_rng(1).choice(v,(2000,len(v))); print(k,"cut",round(cut[k],3),"range",np.quantile(np.quantile(b,.95,1),[.025,.975]).round(2),"n",len(v))
    for w,d in rd(ev).items():
        I=sorted(d["plain"]); g=lambda k:np.array([d[k][s][1] for s in I]); x=g("X").mean(0); Q=g("plain"); T={"plain":Q}; print(f"\n== state {w[0]} r {w[1]} next bar x{w[2]} n {len(I)} | share {x[0]:.3f} average r {x[1]:.4f} next-bar size in state {x[2]:.2f}")
        for k in ("old","dense"):
            a=g(k); f=a[:,0]>cut[k]; T[k]=np.where(f[:,None],a,Q); nm=[d[k][s][0] for s,h in zip(I,f) if h]; u,cn=np.unique(nm,return_counts=True) if nm else ([],[]); top=[(str(u[j]),int(cn[j])) for j in np.argsort(cn)[::-1][:4]] if nm else []
            if w[0] in ("null","avg","noise"): FF[k].append(f)
            print(f"{k}: found {f.mean():.3f} match with true state when found {a[f,1].mean() if f.any() else float('nan'):.2f} picks {top}")
        T["true"]=g("true")
        for k,a in T.items(): print(f"  {k:6s}"+" | ".join(f"top {n}: g {ci(a[:,o])} net $ {ci(a[:,o+1])} sd {a[:,o+2].mean():.2f} n/yr {a[:,o+3].mean():.0f} above line {a[:,o+4].mean():.3f}" for n,o in (("1%",2),("2%",7))))
        for n,o in (("1%",2),("2%",7)): z=T["dense"][:,o]-T["old"][:,o]; e=z.std(ddof=1)/len(z)**.5; print(f"  dense - old top {n}: {z.mean():+.4f} [{z.mean()-1.96*e:+.4f}, {z.mean()+1.96*e:+.4f}] ratio {T['dense'][:,o].mean()/T['old'][:,o].mean():.2f} smallest seen 80% {2.8*e:.4f}")
    for k,v in FF.items():
        if v: z=np.concatenate(v); print("false finds",k,round(z.mean(),4),"±",round(1.96*(z.mean()*(1-z.mean())/len(z))**.5,4),"n",len(z))
if __name__=="__main__":
    a=sys.argv[1:]
    if a[0]=="test":
        ok=[]
        for st,kind in (("4","gate"),("3","miss")): q=world(st,.0138,1.,7); v=S.world(kind,.0138,P,7); ok.append(bool(np.allclose(q[0],v[0]) and np.allclose(q[1],v[1])))
        o,x,h=one("4",.0138,1.,7); v,nm,M=S.one("gate",.0138,P,7); ok+=[o["old"][0]==nm and abs(o["old"][1]-v[0])<1e-3 and h==(M,M+7*len(ADD)), o["dense"][1]>=o["old"][1]]
        o,x,_=one("ew",.05,1.,8); ok+=[abs(x[0]-P)<.01,o["dense"][1]>6]; print("ew",x,o["old"][:3],o["dense"][:3]); o,x,_=one("6",.05,1.,8); ok.append(o["dense"][0].startswith(("|gold 5|","|gold 6|","|gold 7|"))); print("6",o["dense"][:3]); x=one("ew",.0138,.7,8)[1]; ok.append(.65<x[2]<.8)
        print("forms",h,"SELFTEST","PASS" if all(ok) else "FAIL",ok)
    elif a[0]=="sum": total(a[1],a[2])
    else:
        for q in range(int(a[4]),int(a[4])+int(a[5])):
            o,x,_=one(a[1],float(a[2]),float(a[3]),q); h=";".join(a[1:4])+f";{q};"; print("X;"+h+";".join(f"{v:.4f}" for v in x))
            for k,(nm,t,c,v) in o.items(): print("C;"+h+f"{k};{nm};{t:.4f};{c:.4f};"+";".join(f"{z:.4f}" for z in v),flush=True)
