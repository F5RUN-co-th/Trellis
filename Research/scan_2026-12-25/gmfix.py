# HYPOTHETICAL trades only: same worlds, longer blocks inside and outside
import sys, numpy as np
sys.path.insert(0,sys.argv[1]); import goal_measure as G
exec(open("gmcheck.py",encoding="utf-8").read().split("sys.stdout.reconfigure")[0].split("import goal_measure as G")[1])
sys.stdout.reconfigure(encoding="utf-8")
def m2(a,l,rng,B):
    n=len(a); pt=max(G.paths(a,l,260,1500,b,rng)[0].mean() for b in (1,4,B)); up=[]
    for _ in range(80):
        s=rng.integers(0,n,-(-n//B)); i=((s[:,None]+np.arange(B))%n).ravel()[:n]; up.append(G.paths(a[i],l[i],260,300,B,rng)[0].mean())
    return pt,max(pt,np.quantile(up,.95))
for p,d,b,r in ((.60,.15,1,5),(.47,.15,2,5),(.60,.10,1,5),(.65,0,1,5),(.60,0,1,5)):
  for B in (26,52):
    k=0
    for s in range(40):
        rng=np.random.default_rng(1000+s); a,l=weekly(regime(468,p,d,26,rng) if d else np.full(468,p),b,r,4,rng); k+=m2(a,l,np.random.default_rng(11),B)[1]<.02
    print(p,d,f"{b}:1 block {B}w  says survive {k}/40",flush=True)
