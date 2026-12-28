# T4 F1/F2/F4: which returning pressure (w,tau) survives gold price-only results 2012-2020 (saved files) and the COMEX flow study
# world: P = permanent walk (var 1-w per min) + p, p = AR(1) q=exp(-1/tau) shock var w. Only pressure that returns; independent of the permanent part.
import json, sys, numpy as np
from math import exp, sqrt, pi
from scipy.signal import lfilter
C=json.load(open("t4b_cells.json")); f=np.array([c["f"] for c in C]); se=np.array([c["se"] for c in C]); NS=int(sys.argv[1]); rng=np.random.default_rng(28281)
def wts(c):                                             # x = sum v_j (P_t - P_{t-jB})
    if c["k"]=="S": n=c["n"]; return np.full(n-1,1/n)
    if c["k"]=="E": a=2/(c["n"]+1); m=int(min(6/a,900)); return a*(1-a)**np.arange(1,m+1)
    v=np.zeros(c["n"]); v[-1]=1; return v
W=[wts(c) for c in C]
def model(w,tau,kap):
    q=exp(-1/tau); V=w/(1-q*q); out=[]
    for c,v in zip(C,W):
        B,h=c["tf"],c["h"]; j=np.arange(1,len(v)+1); qj=q**(j*B); tail=np.cumsum(v[::-1])[::-1]; s=v.sum()
        z=np.r_[s,-v]; K=np.arange(len(z)); y=z.copy()                                  # var of temporary part in O(n)
        fw=lfilter([1],[1,-q**B],z); vt=V*(2*(z*fw).sum()-(z*z).sum())
        vx=(1-w)*B*(tail**2).sum()+vt; cv=V*(v*(1-qj)).sum()*(1-q**h); vy=(1-w)*h+2*V*(1-q**h)
        out.append(cv/sqrt(vx*vy)*(1.271 if c["k"]=="A" else sqrt(2/pi))*kap)
    return np.array(out)
def sim(T=2317*1380,w=0,tau=60):
    e=rng.standard_normal(T).astype(np.float32); 
    if w: P=np.cumsum(sqrt(1-w)*e.astype(float))+lfilter([sqrt(w)],[1,-exp(-1/tau)],rng.standard_normal(T))
    else: P=np.cumsum(e.astype(float))
    o=np.empty(len(C)); X={}; mask=rng.random(T)
    for i,c in enumerate(C):
        B,h,n=c["tf"],c["h"],c["n"]; key=(c["k"],n,B); cl=P[B-1::B]
        if c["k"]=="A":
            x=P[14::15].copy(); d=B//15; x=np.r_[np.full(d,np.nan),x[d:]-x[:-d]]; st=15; base=15
            idx=np.arange(d,len(x)-h//15-1,max(1,h//15)); s=x[idx]; k=np.abs(s)>np.nanmedian(np.abs(x)); k&=mask[idx*15]<.4; idx=idx[k]; s=np.sign(s[k])
            t=idx*15+14
        else:
            if key not in X:
                if c["k"]=="S": cs=np.cumsum(np.r_[0.,cl]); m=np.full(len(cl),np.nan); m[n-1:]=(cs[n:]-cs[:-n])/n; X[key]=cl-m
                elif c["k"]=="E": a=2/(n+1); X[key]=cl-lfilter([a],[1,-(1-a)],cl)
                else: m=np.full(len(cl),np.nan); m[n:]=cl[n:]-cl[:-n]; X[key]=m
            st=-(-h//B); idx=np.arange(1000,len(cl)-1-st,st); s=np.sign(X[key][idx]); t=idx*B+B-1
        y=-s*(P[t+h]-P[t]); o[i]=y.mean()/sqrt((y*y).mean())
    return o
Z=np.array([sim() for _ in range(NS)]); R=np.corrcoef(Z.T); print("cells",len(C),"| null mean abs z max %.2f"%np.abs(Z.mean(0)/Z.std(0)*sqrt(NS)).max(),"| mean corr %.2f"%R[np.triu_indices(len(C),1)].mean())
def zst(ff,w,tau,kap=1,m=None):
    m=model(w,tau,kap) if m is None else m; a=m/se; return (a*(ff-m)/se).sum()/sqrt(a@R@a)
print("CHECK planted worlds: recover w (3 runs each)")
grid=np.r_[1e-5,np.geomspace(1e-4,.95,60)]
def fit(ff,tau,kap=1,sse=se):
    z=np.array([zst(ff,w,tau,kap) for w in grid]); lo=grid[z>1.645].max() if (z>1.645).any() else 0; hi=grid[z<-1.645].min() if (z<-1.645).any() else 1
    k=np.flatnonzero(z<0); est=0 if len(k) and k[0]==0 else (grid[k[0]] if len(k) else 1); return lo,est,hi,z[0]
for w,tau in [(.03,30),(.03,120),(.1,120)]:
    for _ in range(3): o=sim(w=w,tau=tau); m=model(w,tau,1); print(" planted",w,tau,"theory/sim mean %.4f/%.4f"%(m.mean(),o.mean()),"fit lo %.4f est %.4f hi %.4f z0 %.1f"%fit(o,tau))
def th(w,tau,h,rho=1,d=0):
    q=exp(-1/tau); vp=w/(1-q*q); return rho*exp(-d/tau)*sqrt(vp)*(1-q**h)/sqrt((1-w)*h+2*vp*(1-q**h))
def line(s,n,c): return (max(c+.01956*s*s,132.5/n+c)+1.645*s/sqrt(8*n))/s
H=(5,10,15,20,30,37,45,60,90,120,180,240,360)
def best(w,tau,rho,c,kap,top=.1):
    b=None
    for h in H:
        s=2.9*sqrt(h/15); n=top*252*1380/h; g=(2.024 if top==.1 else 2.892)*kap*th(w,tau,h,rho,1); L=line(s,n,c)
        if b is None or g/L>b[0]: b=(g/L,h,g,L)
    return b
SC=.0063; SS=.0067*sqrt(5)                                                              # COMEX 1-min flow -> next 5 min, robust-inflated se
print("\nF1 what the 5-minute number says about g (rho 1): slope of g per unit c5, and 1 se of c5 (%.4f)"%SS)
for tau in (4,15,30,60,120,240):
    r1=sqrt(1-exp(-2/tau)); w=.01; k=best(w,tau,1,.39,1); a=k[2]/th(w,tau,5,r1); print(f" tau {tau}: g = {a:.0f} x c5 -> {a*SC:.3f} +- {a*SS:.3f} (hold {k[1]})")
print("\nF2 price-only bound per tau (one-sided 95% each side), then with the COMEX number; g at rho, line at same hold, 1 min late, top 10%")
for kap in (1,.8):
  print("volatility-mix factor",kap)
  for tau in (2,4,8,15,30,60,120,240,480,960):
    lo,est,hi,z0=fit(f,tau,kap); r1=sqrt(1-exp(-2/tau)); hc=max([w for w in grid if (th(w,tau,5,r1)-SC)/SS<1.645])
    # joint: sum of squares profile
    q=np.array([zst(f,w,tau,kap)**2*(1 if True else 0)+((th(w,tau,5,r1)-SC)/SS)**2 for w in grid]); k=int(q.argmin()); hj=[w for w in grid[k:] if zst(f,w,tau,kap)**2+((th(w,tau,5,r1)-SC)/SS)**2-q[k]<2.71][-1]
    b=best(hj,tau,1,.39,kap); b2=best(hj,tau,1,.28,kap); e=best(grid[k],tau,1,.39,kap); t1=best(hj,tau,1,.28,kap,.01)
    print(f" tau {tau:4d} | price z0 {z0:+.2f} w lo {lo:.4f} est {est:.4f} hi {hi:.4f} | comex hi {hc:.4f} | joint est {grid[k]:.4f} hi {hj:.4f} | at hi: hold {b[1]} g by rho "+" ".join(f"{r}:{b[2]*r:.3f}" for r in (.1,.3,.5,.7,1.))+f" line .39 {b[3]:.3f} need rho {1/b[0]:.2f} | .28 need {1/b2[0]:.2f} top1% {1/t1[0]:.2f} | at est g {e[2]:.3f} need {1/e[0] if e[0]>0 else 99:.2f}")
print("\nF4 lowest rho if pressure were nearly all swing (w .99), line at same hold")
for tau in (2,4,8,15,30,60,120,240): 
    a,b=best(.99,tau,1,.39,1),best(.99,tau,1,.28,1); print(f" tau {tau}: $0.39 {1/a[0]:.3f} (hold {a[1]}, line {a[3]:.3f}) | $0.28 {1/b[0]:.3f} (hold {b[1]}, line {b[3]:.3f})")
