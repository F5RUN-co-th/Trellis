import math,numpy as np
from statistics import NormalDist
Z=NormalDist(); L=math.log(50); TH=L/100; Y=132.5
def ruin(m,s,n,C):
    a=s*math.sqrt(n); return Z.cdf((-C-m*n)/a)+math.exp(max(-700.,-2*C*m/s**2))*Z.cdf((-C+m*n)/a)
def bis(f,a,b,k=80):
    for _ in range(k):
        m=(a+b)/2
        if f(m): b=m
        else: a=m
    return b
print("theta",TH,"theta*c",TH*.39,"n proof K/c",100/.39)
print("A. theorem: KL(Q||P)>=theta c. 1:1 bets c=.39, exact line p vs KL")
for S in (2,4,4.47,5,10):
    p=bis(lambda p:p*math.exp(-TH*(S-.39))+(1-p)*math.exp(TH*(S+.39))<=1,.5,1)
    kl=-.5*math.log(4*p*(1-p)); print(S,"g",round(2*p-1,4),"p",round(p,4),"KL/theta c",round(kl/(TH*.39),4))
for S,T in((3,6),(6,3),(3,12)):
    q0=S/(S+T); p=bis(lambda p:p*math.exp(-TH*(T-.39))+(1-p)*math.exp(TH*(S+.39))<=1,q0,1)
    kl=q0*math.log(q0/p)+(1-q0)*math.log((1-q0)/(1-p)); sd=math.sqrt(S*T)
    print("stop",S,"tgt",T,"p0",round(q0,3),"p",round(p,3),"KL/thc",round(kl/(TH*.39),3),"info g=sqrt(2KL)",round(math.sqrt(2*kl),4))
print("B. five-year finite horizon + profit 132.5: min g over sigma")
for c in(.39,.28,.21,.16):
  for N in(50,100,200,340,700,1500,5000):
    best=min((( c+max(Y/N,bis(lambda m:ruin(m,s,5*N,100)<=.02,-1,50)))/s,s) for s in np.geomspace(.8,40,90))
    b2=min(((c+max(Y/N,TH*s*s/2))/s,s) for s in np.geomspace(.8,40,400))
    b3=min(((c+max(0,bis(lambda m:ruin(m,s,5*N,100)<=.02,-1,50)))/s,s) for s in np.geomspace(.8,40,90))
    print(c,N,"finite+profit g %.3f s %.1f"%best,"| lundberg+profit g %.3f s %.1f"%b2,"| survive only %.3f s %.1f"%b3)
print("C. line at given sigma / cost ; gross .28 sigma 2.6 g",.28/2.6)
for c in(.39,.33,.28,.21,.16,.05,0): print(c,"min",round(math.sqrt(2*c*TH),4),"chg %",round(100*(math.sqrt(c/.39)-1),1),"at 2.6:",round(c/2.6+TH*1.3,4),"gross needed $",round(c+TH*2.6**2/2,3),"x short",round((c+TH*2.6**2/2)/.28,2))
print("D. capital line; ",[(K,round(math.sqrt(2*.39*L/K),4)) for K in(50,75,100,150,200,300,400)])
print("F. m lots, sharing one signal: ",[(k,round(.39/2.6+k*TH*2.6/2,3)) for k in(1,2,3)])
print("G. unknown true net edge m~N(m0,sd) kept forever 5y N=340 s=4.47: ruin")
for sd in(0,.1,.2,.39):
    x=np.linspace(-4,4,161);w=np.exp(-x*x/2);w/=w.sum()
    f=lambda m0:sum(wi*ruin(m0+sd*xi,4.47,1700,100) for wi,xi in zip(w,x))
    m=bis(lambda m:f(m)<=.02,0,5); print(sd,"ruin at m=.39: %.3f"%f(.39),"need gross/sigma %.3f"%((m+.39)/4.47))
