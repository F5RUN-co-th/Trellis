# Claude: does the 90% interval for the spread of true strength survive when true strengths overlap like the cells do? saved results and synthetic noise only
import numpy as np
P=np.load("pack.npz"); L=np.load("law.npz"); g,se,f1,C,H,Z=[P[k] for k in("g","se","f1","C","H","Z")]; I=np.flatnonzero(f1); s=se[I]; g=g[I]; z=Z[:,I]*s; rng=np.random.default_rng(5); obs=np.mean(g*g-s*s)
law=H.mean(0)[I]@L["c"] if H.shape[-1]==len(L["c"]) else H.mean(0)[I][:,:len(L["c"])]@L["c"]
v=np.ones(len(I)); K=C[np.ix_(I,I)]
for _ in range(200): v=K@v; v/=np.linalg.norm(v)
def interval(make):
    ok=[]
    for tau in np.arange(0,.0301,.0005):
        q=[]
        for i in rng.choice(len(z),400,replace=False): th=make()*tau; q.append(np.mean((th+z[i])**2-s*s))
        a,b=np.quantile(q,[.05,.95]); ok+=[tau] if a<=obs<=b else []
    return min(ok),max(ok)
nrm=lambda x:x/np.sqrt((x*x).mean()); sg=lambda:rng.choice([-1.,1.])
print("observed tau %.4f"%obs**.5,"cells",len(I))
print("independent",interval(lambda:nrm(rng.normal(size=len(I)))))
print("follows the fitted linear law",interval(lambda:sg()*nrm(law)))
print("all along the main overlap direction",interval(lambda:sg()*nrm(v*s)))
