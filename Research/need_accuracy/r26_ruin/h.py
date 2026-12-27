import math,numpy as np
from statistics import NormalDist
Z=NormalDist()
for q in(.01,.05):
    b=Z.inv_cdf(1-q/2);print("two-sided top",q,"mean |z|",2*Z.pdf(b)/q)
src=open('e.py').read().split("sig=1.05\nimport sys")[0].replace("np.linspace(-5,5,101)","np.linspace(-6,6,241)");exec(src)
sig=1.05;half=3;dt=1;phi=.5**(1/3);T=Tm(phi)
ph=[sum(phi**i for i in range(j)) for j in range(1,60)];pk=max(p/(sig*(j+1)**.5) for j,p in enumerate(ph))
for r in(.0247,.0372):
    for c in(.39,.28,.21,.16):
        a=shot(r/pk,T,sig,c,dt);b=ctrl(r/pk,T,sig,c,dt);print("peak r",r,"c",c,"fixed $/yr %.0f"%max(a[0],0),"control $/yr %.0f"%max(b[0],0),[round(float(x),2) for x in b[1:]],flush=True)
for c in(.39,.21,.16):
    for nm,f in(("fixed",shot),("ctrl",ctrl)):
        lo,hi=.02,.08
        for _ in range(8):
            m=(lo+hi)/2
            if f(m/pk,T,sig,c,dt)[0]>=Y:hi=m
            else:lo=m
        print("need peak r c",c,nm,round(hi,4),flush=True)
