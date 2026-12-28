"""T2-A2 repeat of A5 with 100M draws because the first run was too small to judge the cap for df 8.
CRITERION (same as A, fixed): top 0.1% g below cap R*sqrt(nu+d) and within 5% of the formula. Also: dividing every number by a known common volatility before use should restore the gaussian line."""
import numpy as np
print(__doc__);d=3;C=.3+.7*np.eye(d);r=np.full(d,.05);be=np.linalg.solve(C,r);R=(r@be)**.5;iC=np.linalg.inv(C)
S=np.block([[C,r[:,None]],[r[None],np.ones((1,1))]]);L=np.linalg.cholesky(S);n=2_000_000
from statistics import NormalDist
Z=NormalDist();sel=lambda q:2*Z.pdf(Z.inv_cdf(1-q/2))/q
rng=np.random.default_rng(11)
for nu in(4,8):
    acc={q:np.zeros(6) for q in(.05,.01,.001)};th=None;tot=np.zeros(3)
    for b in range(50):
        G=rng.standard_normal((n,4))@L.T;v=np.sqrt(nu/rng.chisquare(nu,n));fz=np.abs(G[:,:3]@be);sg=np.sign(G[:,:3]@be);f=fz*v;y=G[:,3]*v;dl=np.einsum('ij,ij->i',G[:,:3]@iC,G[:,:3])*v*v
        if th is None:th={q:(np.quantile(f,1-q),np.quantile(fz,1-q)) for q in acc}
        for q in acc:
            k=f>=th[q][0];p=sg[k]*y[k];k2=fz>=th[q][1];p2=sg[k2]*G[k2,3]
            acc[q]+=[k.sum(),p.sum(),(p*p).sum(),k2.sum(),p2.sum(),(p2*p2).sum()]
        tot+=[f[k].sum(),((nu+dl[k])/(nu+d-2)).sum(),k.sum()]
    print(f"df {nu} cap {R*(nu+d)**.5:.4f} formula at 0.1%: {tot[0]/tot[2]/(tot[1]/tot[2])**.5:.4f}")
    for q,a in acc.items():g=lambda n,s,s2:(s/n)/(s2/n)**.5;print(f"  top {q:.1%} raw {g(*a[:3]):.4f} ±{a[0]**-.5:.4f} | volatility removed first {g(*a[3:]):.4f} | gaussian line {R*sel(q):.4f}",flush=True)
