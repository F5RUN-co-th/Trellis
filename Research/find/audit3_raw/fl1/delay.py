# synthetic: currency does NOT lead gold; observed gold = delayed by a fixed clock slip and/or stale quotes. Which entry gap removes the false lead?
import numpy as np
def run(slip,stale,rep,seed,n=2300,slots=20):
    g=np.random.default_rng(seed); L=60; r=g.normal(size=(n*slots,L)); j=-.31*r+np.sqrt(1-.31**2)*g.normal(size=r.shape)
    G=np.cumsum(r,1); J=np.cumsum(j,1); idx=np.arange(L)[None]-slip; idx=np.repeat(idx,len(G),0)
    for _ in range(rep): idx=idx-(g.random(idx.shape)<stale)   # rep>1: stale can last several minutes
    O=np.take_along_axis(G,np.clip(idx,0,L-1),1); q=30; X=np.stack([O[:,q-1]-O[:,q-1-k] for k in (1,3,5,10,15)],1); s=J[:,q-1]-J[:,q-6]; s=s-X@np.linalg.lstsq(X,s,rcond=None)[0]; o=[]
    for gap in (1,2,3,5): e=q-1+gap; y=O[:,e+15]-O[:,e]; T=(s*y).reshape(n,slots).sum(1); o.append(T.sum()/np.sqrt((T**2).sum()))
    return o
for name,a in (("no slip, stale 0.3",(0,.3,1)),("slip 1, no stale",(1,0,1)),("slip 1, stale 0.3",(1,.3,1)),("slip 1, stale 0.6",(1,.6,1)),("slip 1, stale 0.3 up to 3 min",(1,.3,3)),("slip 3",(3,0,1))):
    M=np.array([run(*a,seed) for seed in range(6)]); print(f"{name:32s} mean t at entry gap 1/2/3/5 = "+" / ".join(f"{v:+.2f}" for v in M.mean(0)))
