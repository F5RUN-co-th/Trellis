# synthetic: rule "top corr minus second >= g" for one day of 3 separate hours; share clear / clear-and-wrong, true shift 0,1,2, none (unrelated), half-day shift
import numpy as np
def day(rng,vol,jit,shift,p0=1.2,pip=1e-4,half=False,rel=True):
    n=1440; x=p0*np.exp(np.cumsum(rng.normal(0,vol*1e-4,n))); z=x if rel else p0*np.exp(np.cumsum(rng.normal(0,vol*1e-4,n))); q=lambda v: np.log(np.rint(v/pip+rng.normal(0,jit,n))*pip)
    a,b=q(x),q(z); s=np.roll(b,shift)
    if half: s=np.r_[b[:660],s[660:]]
    c=[]
    X=np.concatenate([np.diff(a[h*60:h*60+60]) for h in (7,11,14)])
    for g in range(-120,121): Y=np.concatenate([np.diff(s[h*60+g:h*60+60+g]) for h in (7,11,14)]); c.append(np.corrcoef(X,Y)[0,1])
    c=np.array(c); o=np.sort(c); return int(np.argmax(c))-120,o[-1]-o[-2],c[120]
R=np.random.default_rng(25122601)
print("vol jit case | clear&right clear&wrong unclear | corr0 med | for g=.1,.15,.2,.25,.3")
for vol,jit in ((1.,.3),(1.,.6),(1.,.9),(.6,.6),(1.5,.6),(2.5,.6)):
    for name,k in (("shift0",dict(shift=0)),("shift1",dict(shift=1)),("shift2half",dict(shift=2,half=True)),("unrelated",dict(shift=0,rel=False))):
        D=[day(R,vol,jit,**k) for _ in range(400)]; L=np.array([d[0] for d in D]); G=np.array([d[1] for d in D]); t=k["shift"]
        print(vol,jit,name,"|"," ".join(f"{((L==t)&(G>=g)).mean():.2f}/{((L!=t)&(G>=g)).mean():.3f}/{(G<g).mean():.2f}" for g in (.1,.15,.2,.25,.3)),"|",round(float(np.median([d[2] for d in D])),2),flush=True)
