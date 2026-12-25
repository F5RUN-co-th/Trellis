# HYPOTHETICAL numbers only: no market data used
import numpy as np
from math import log,exp,sqrt
rng=np.random.default_rng(7); E0=98.7
def theta(x,p):
    if (x*p).sum()<=0: return 0.
    lo,hi=1e-9,5.
    f=lambda t:(p*np.exp(-t*x)).sum()-1
    for _ in range(200):
        m=(lo+hi)/2
        if f(m)<0: lo=m
        else: hi=m
    return lo
def ruin(x,p,n,nb=20000):
    e=np.full(nb,E0);dead=np.zeros(nb,bool)
    for a in range(n):
        e+=rng.choice(x,nb,p=p); dead|=e<=0
    return dead.mean()
print("theta needed 2%%: %.4f per $; mean needed = %.4f*var"%(log(50)/E0,log(50)/E0/2))
print("A same mean 0.20R net, risk $5, vary payoff b; n=1000")
for b in (1,2,4,8):
    p=1.2/(1+b); x=np.array([-5.,5*b]);q=np.array([1-p,p]); t=theta(x,q)
    print(b,"WR %.3f"%p,"bound %.4f"%exp(-t*E0),"MC %.4f"%ruin(x,q,1000),"P(10 losses in row at a given start) %.4f"%((1-p)**10))
print("B risk $ varies, b=2, net mean .2R")
for r in (2,5,10,15):
    x=np.array([-r,2.*r]);q=np.array([.6,.4]);print(r,"bound %.4f"%exp(-theta(x,q)*E0),"MC",ruin(x,q,1000))
print("C net mean required for 2% bound (b, risk$): R units, WR")
for r in (2,5,10):
  for b in (1,2,4):
    lo,hi=1/(1+b),.999
    for _ in range(60):
        m=(lo+hi)/2
        if exp(-theta(np.array([-r,b*r*1.]),np.array([1-m,m]))*E0)>.02: lo=m
        else: hi=m
    print(r,b,"mean %.3fR WR %.1f%%"%(m*(1+b)-1,100*m))
print("D number of trades: b=2 risk5 mean .2R", [(n,round(ruin(np.array([-5.,10.]),np.array([.6,.4]),n),4)) for n in (50,100,200,500,1000,2000)])
print("E k streams each full min-lot, b=2,WR.4,risk5; common-factor mix prob rho (pair corr=rho); 300 periods and 1200")
def multi(k,rho,T,nb=20000):
    e=np.full(nb,E0);d=np.zeros(nb,bool)
    for _ in range(T):
        c=rng.random((nb,1))<.4; i=rng.random((nb,k))<.4; u=rng.random((nb,k))<sqrt(rho)
        w=np.where(u,c,i); e+=np.where(w,10.,-5.).sum(1); d|=e<=0
    return round(d.mean(),4),round(float(np.median(e)))
for k,rho in ((1,0),(3,0),(3,.1),(3,.3),(3,.6)): print(k,rho,multi(k,rho,300),multi(k,rho,1200))
print("F add independent weaker/stronger stream")
def comb(ms):
    # b=2 risk5
    x=np.array([0.]);p=np.array([1.])
    for m in ms:
        w=(1+m)/3; x=np.concatenate([x-5,x+10]);p=np.concatenate([p*(1-w),p*w])
    return exp(-theta(x,p)*E0)
for ms in ((.2,),(.2,.2),(.2,.1),(.2,.3),(.1,.1),(.1,)): print(ms,"%.4f"%comb(ms))
print("G constant drift price, step sigma=.5,  mu s.t. 2mu/s2=.04; exits differ; cost 0 / 0.30")
s=.5;mu=.02*s*s
def exits(stop,tgt,trail,cost,nb=40000,T=4000):
    z=np.zeros(nb);pk=z.copy();out=np.full(nb,np.nan);al=np.ones(nb,bool)
    for _ in range(T):
        z=np.where(al,z+mu+s*rng.standard_normal(nb),z);pk=np.maximum(pk,z)
        h=al&((z<=(pk-stop if trail else -stop))|(z>=tgt)); out[h]=z[h];al&=~h
        if not al.any():break
    out[al]=z[al];x=out-cost;return x
for nm,a in (("stop5 tgt5",(5,5,0)),("stop5 tgt15",(5,15,0)),("stop2 tgt15",(2,15,0)),("trail5",(5,1e9,1))):
  for c in (0,.3):
    x=exits(*a,c);p=np.full(len(x),1/len(x));print(nm,"cost",c,"mean$ %.3f sd %.2f skew %.2f"%(x.mean(),x.std(),((x-x.mean())**3).mean()/x.std()**3),"theta %.4f"%theta(x,p),"bound %.3f"%exp(-theta(x,p)*E0))
