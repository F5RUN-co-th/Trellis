"""T2-C stopping inside a trade. Full hold = 20 steps, SD $4.5, cost $0.39, mean strength .20 in every signal world. Thresholds are chosen on one half, scored on the other half (2M chances each).
Score CE = mean[(1-exp(-theta P))/theta] per CHANCE, theta=ln50/100: CE>=0 is exactly the 2% ruin condition at $100. No trade = 0.
CRITERION fixed before run: a stopping rule ADDS in a world if CE is >=20% and >2SE above plain; and in the no-signal world it must choose no trade (CE<=0 within 2SE). Thresholds tuned per world with the world known = favours the method."""
import numpy as np
print(__doc__);rng=np.random.default_rng(7);N=1_000_000;K=20;s=4.5;c=.39;TH=np.log(50)/100
def paths(kind,p=1.):
    e=rng.standard_normal((N,2*K)).astype(np.float32)*s/K**.5
    if kind=="zero":return e
    on=rng.random(N)<p;mu=.2/p*s
    if kind=="const":dr=np.full(2*K,mu/K)
    if kind=="fade":w=.5**(np.arange(2*K)/4.);dr=mu*w/w[:K].sum()
    if kind=="late":w=np.r_[np.zeros(K//2),np.ones(3*K//2)];dr=mu*w/w[:K].sum()
    return e+on[:,None]*dr.astype(np.float32)
def ce(P,tr):v=np.where(tr,(1-np.exp(-TH*P))/TH,0);return v.mean(),v.std()/N**.5
grid=np.linspace(-6,6,25)
def best(f,A,B):
    g=max(f,key=lambda q:ce(*q[1](A))[0]);P,t=g[1](B);m,se=ce(P,t);return g[0],m,se,t.mean(),(P[t].mean()+c)/P[t].std() if t.any() else 0,P[t].sum()/N*700
def show(name,A,B):
    A,B=np.cumsum(A,1),np.cumsum(B,1)
    plain=[("hold20",lambda C:(C[:,K-1]-c,np.ones(N,bool)))]
    ex=[(f"exit at {k} if move<{a:.1f}",lambda C,k=k,a=a:(np.where(C[:,k-1]<a,C[:,k-1],C[:,K-1])-c,np.ones(N,bool))) for k in(4,8,12) for a in grid]
    en=[(f"enter at {k} if move>{a:.1f}, out at {o}",lambda C,k=k,a=a,o=o:(C[:,o-1]-C[:,k-1]-c,C[:,k-1]>a)) for k in(2,4,8) for a in grid for o in(K,K+k,2*K)]
    ho=[(f"hold{h}",lambda C,h=h:(C[:,h-1]-c,np.ones(N,bool))) for h in(4,8,12,16,20,30,40)]
    ac=np.corrcoef(A[:,9],A[:,19]-A[:,9])[0,1];print(f"\n{name}: half-to-half correlation inside a trade {ac:+.4f}, trades to see it (90%) {8.565/ac**2:.0f}")
    r0=best(plain,A,B)
    for t,f in(("plain",plain),("best fixed hold",ho),("early exit",ex),("late entry after confirmation",en)):
        r=best(f,A,B);d=r[1]-r0[1];se=(r[2]**2+r0[2]**2)**.5
        print(f"  {t:30s} {r[0]:42s} CE ${r[1]:+.4f} ±{r[2]:.4f} share traded {r[3]:.2f} g {r[4]:.3f} net $/yr at 700 chances {r[5]:+.0f} {'ADDS' if t[0] in 'el' and d>2*se and r[1]>=1.2*max(r0[1],1e-9) and r[1]>2*r[2] else ''}",flush=True)
show("zero",paths("zero"),paths("zero"))
for p in(1,.5,.25,.1):show(f"const drift, real in {p:.0%} of chances",paths("const",p),paths("const",p))
for p in(1,.25):show(f"fading drift, real in {p:.0%}",paths("fade",p),paths("fade",p))
show("late drift, real in 25%",paths("late",.25),paths("late",.25))
