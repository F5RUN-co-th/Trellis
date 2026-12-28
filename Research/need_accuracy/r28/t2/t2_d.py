"""T2-D splitting gold into own part + dollar part (exact covariance algebra, no sampling, no prices).
CRITERION fixed before run: splitting ADDS only if R rises >=20% over the plain regression on the same raw inputs (gold's own last move + USDJPY + EURUSD), not over gold alone.
World A: gold follows a hidden dollar move late. World B: gold follows only yen's own part late. World 0: nothing. In A and B size is set so USDJPY alone shows |r|=.0138 and gold's own last move alone shows r_own.
Loads are ASSUMED (given with each line); measured on gold: corr gold-dollar about .41-.45 (gate_r4_beta.out), USDJPY .0138 all day, EURUSD see FL-1."""
import numpy as np
print(__doc__)
def R(C,r,i):i=list(i);return max(r[i]@np.linalg.solve(C[np.ix_(i,i)],r[i]),0)**.5
for lj,le,lo,lx in((.6,.8,.6,.55),(.5,.9,.7,.5),(.75,.75,.6,.6)):
  # order: 0 X gold, 1 JPY(dollar-down sign), 2 EUR, 3..8 six more currencies, 9 D
  l=np.array([lx,lj,le]+[lo]*6+[1.]);C=np.outer(l,l);np.fill_diagonal(C,1.)
  G=np.zeros(10);G[0]=1
  for own in(0,-.0192):
    for w in("0","A","B"):
      if w=="0":r=np.zeros(10)
      else:
        # y = a*cause - b*G_own ; cause=D or yen idio e_j ; G_own = X-lx*D
        cD=l.copy();eJ=np.zeros(10);eJ[1]=1-lj*lj                  # cov with D, with yen own part
        cg=C[0]-lx*l;cg[9]=0                                         # cov of G_own with everything
        v=cD if w=="A" else eJ
        a,b=np.linalg.solve(np.array([[v[1],cg[1]],[v[0],cg[0]]]),np.array([.0138,own]));r=a*v+b*cg
      s=lambda *i:round(R(C,r,i),4)
      base=s(0,1,2);full=s(*range(9));tr=s(0,1,2,9)
      print(f"loads JPY {lj} EUR {le} other {lo} gold {lx} | gold own last move r {own} | world {w}: EURUSD alone would show {r[2]:+.4f} | R: gold {s(0)} +JPY {s(0,1)} +JPY+EUR {base} +8 currencies {full} true dollar known {tr} | gain of split over raw {tr/base-1 if base else 0:+.0%}, 8 cur {full/base-1 if base else 0:+.0%}")
r=np.array([.0119,.0056,-.0066]);print("measured EURUSD 15->15 (FL-1): signed, hours-weighted 15h ",round((6*r[0]+5*r[1]+4*r[2])/15,4),"se about",round(((6*.0056)**2+(5*.0052)**2+(4*.0061)**2)**.5/15,4),"; same average USDJPY ",round((6*.0183+5*.0197+4*.0028)/15,4))
print("\nlinear identity: gold-own = X - beta*D^ is a fixed mix of columns already in a joint regression, so R cannot change; check:")
rng=np.random.default_rng(3);n=400000;D=rng.standard_normal(n);X=.55*D+.835*rng.standard_normal(n);J_=.6*D+.8*rng.standard_normal(n);y=.02*D-.02*X+rng.standard_normal(n)
f=lambda *c:np.stack(c,1)@np.linalg.lstsq(np.stack(c,1),y,rcond=None)[0]
bt=(X@J_)/(J_@J_);print(" max difference of the two forecasts",np.abs(f(X,J_)-f(X-bt*J_,J_)).max())
