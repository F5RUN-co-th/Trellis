"""T2-F1. Claim under test: g(S) <= sqrt(E[mu^2|S]/E[y^2|S]) = R/sqrt(q) * (overall rms / rms inside S), R from the FULL conditional mean mu(x); no such bound follows from a measured linear or model correlation.
CRITERION fixed before run: the claim 'measured R bounds every rule' is broken if one world has measured |corr| < .003 and g(S) > .15."""
import numpy as np
print(__doc__);rng=np.random.default_rng(5);n=20_000_000;q=.05
a,b,u=rng.standard_normal(n),rng.standard_normal(n),rng.random(n)
def show(nm,mu,sd,S,f):
    y=mu+sd*rng.standard_normal(n);R=(mu**2).mean()**.5/(y**2).mean()**.5;s=np.sign(mu)[S]*y[S];g=s.mean()/(s**2).mean()**.5;ri=(y[S]**2).mean()**.5/(y**2).mean()**.5
    print(f"{nm}: measured linear corr of f {np.corrcoef(f,y)[0,1]:+.4f} | full R {R:.4f} | share {S.mean():.3f} g {g:.4f} | old limit measured/sqrt(q) {abs(np.corrcoef(f,y)[0,1])/S.mean()**.5:.4f} | full R/sqrt(q) {R/S.mean()**.5:.4f} | with inside swing {R/S.mean()**.5/ri:.4f}")
S=u<q
show("1 gated product sign(a*b), equal swing",np.where(S,.2*np.sign(a*b),0),1.,S,a)
show("2 same, selected share is calm (swing .5)",np.where(S,.1*np.sign(a*b),0),np.where(S,.5,1.),S,a)
T=np.abs(a)>1.96
show("3 same forecast a, effect only in its tail and against its middle",np.where(T,.2*np.sign(a),-.0545*np.sign(a)*(np.abs(a)<1)),1.,T,a)
