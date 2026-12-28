"""T2-A ceiling. CRITERION (fixed before run): (1) simulated R matches sqrt(r'C^-1 r) within 3 SE; (2) cap claim
'common-volatility tails cap strength at R*sqrt(nu+d)' holds if simulated g at top 0.1% is below cap and within 5% of the formula g(x) average.
World: gaussian or multivariate-t made-up numbers. No prices."""
import numpy as np
from statistics import NormalDist
Z=NormalDist(); print(__doc__)
sel=lambda q:2*Z.pdf(Z.inv_cdf(1-q/2))/q
print("mean|z| top 5/2/1/0.1%",[round(sel(q),3) for q in(.05,.02,.01,.001)])
a,b=.0192,.0138
J=lambda a,b,r:((a*a+b*b-2*r*a*b)/(1-r*r))**.5
print("\nA1 price shape .0192 + yen .0138 by overlap rho of the two SIGNALS")
for r in(.4,.2,0,-.1,-.2,-.3,-.4,-.5):
    R=J(a,b,r);print(f" rho {r:+.1f} R {R:.4f} x{R/a:.2f} g5% {R*sel(.05):.3f} g1% {R*sel(.01):.3f} g0.1% {R*sel(.001):.3f}")
print("\nA2 k equal signals r=.0138/.0192, overlap rho -> R ; limit r/sqrt(rho)")
for r0 in(.0138,.0192):
  for rho in(0,.05,.1,.2,.37):
    print(r0,rho,[round(r0*(k/(1+(k-1)*rho))**.5,4) for k in(2,5,10,30,100)],"limit",round(r0/rho**.5,4) if rho else "inf")
print("\nA3 strength r_new one extra signal must have so that total reaches target g, base R0, overlap rho with the combined base")
for R0 in(.0237,.0303):
  for q in(.05,.01,.001):
    for g in(.148,.175,.28):
      T=g/sel(q); need=[round(rho*R0+(max(T*T-R0*R0,0)*(1-rho*rho))**.5,4) for rho in(.5,.2,0,-.2,-.5)]
      print(f" base {R0} top {q:.1%} target g {g} total R {T:.4f} need r_new at rho .5/.2/0/-.2/-.5: {need} x yen {need[2]/b:.1f}")
print("\nA4 any rule, even non linear: g_q <= R/sqrt(q)")
for R in(.0192,.0237,.0303,.05): print(R,{f"{q:.1%}":round(R/q**.5,3) for q in(.05,.02,.01,.005,.001)}," q needed for .148/.175/.28:",[f"{(R/g)**2:.2%}" for g in(.148,.175,.28)])
rng=np.random.default_rng(1); n=4_000_000
print("\nA5 simulated: R and joint tails. r=.05 each of 3 signals, overlap .3")
d=3;C=.3+.7*np.eye(d);r=np.full(d,.05);be=np.linalg.solve(C,r);R=(r@be)**.5
S=np.block([[C,r[:,None]],[r[None],np.ones((1,1))]]);L=np.linalg.cholesky(S)
for nu in(0,4,8):
    G=rng.standard_normal((n,4))@L.T
    if nu: G/=np.sqrt(rng.chisquare(nu,n)/nu)[:,None]
    x,y=G[:,:3],G[:,3];f=x@be;rr=np.corrcoef(f,y)[0,1];dl=np.einsum('ij,ij->i',x@np.linalg.inv(C),x)
    print(f" {'gauss' if not nu else 't df '+str(nu)} R theory {R:.4f} sim {rr:.4f} se {n**-.5:.4f}")
    if nu: gx=np.abs(f)/np.sqrt((nu+dl)/(nu+d)*(1-R*R));print("  cap R*sqrt(nu+d)",round(R*(nu+d)**.5,4))
    for q in(.05,.01,.001):
        k=np.abs(f)>=np.quantile(np.abs(f),1-q);p=np.sign(f[k])*y[k]
        g=p.mean()/p.std()
        out=f"  top {q:.1%} raw g {g:.4f} se {k.sum()**-.5:.4f} gaussian line {R*sel(q):.4f}"
        if nu:
            # selecting instead by best g(x) (vol known through joint size)
            k2=gx>=np.quantile(gx,1-q);p2=np.sign(f[k2])*y[k2];w=1/np.sqrt((nu+dl[k2]))
            out+=f" | formula mean m/s of raw pick {np.mean(np.abs(f[k]))/np.sqrt(np.mean((nu+dl[k])/(nu+d)*nu/(nu-2)*0+(nu+dl[k])/(nu+d-2))):.4f} | pick by g(x) {p2.mean()/p2.std():.4f}"
        print(out)
print("\nA6 trades needed. sigma $4.5; null = no edge / not above cost .39 / not above survival line .1747. one-sided 5%, power 90%; second = best-of-40 (5%/40)")
for g in(.05,.10,.20,.28):
    row=[]
    for nul in(0,.39/4.5,.1747):
        D=g-nul
        row.append("never" if D<=0 else f"{(1.645+1.2816)**2/D**2:.0f} / {(Z.inv_cdf(1-.05/40)+1.2816)**2/D**2:.0f}")
    x=.39-g*4.5; print(f" g {g}: no edge {row[0]} | cost {row[1]} | line {row[2]} | real-money mean result per trade ${-x:+.2f}, SD of 100 trades $45")
print("bars, not trades: full information n=8.56/r^2:",{r:f"{8.565/r/r:.0f} bars = {8.565/r/r/(23*12*250):.2f}y at 5min, {8.565/r/r/(23*4*250):.2f}y at 15min" for r in(.0138,.0192,.0237,.03,.04)})
print("share of information kept if only the top q trades are counted (gaussian linear):",{q:round(sel(q)**2*q,3) for q in(.05,.01,.001)})
