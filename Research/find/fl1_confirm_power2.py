# FL-1 confirmation: sensitivity by formula for the pinned two-cell statistic (corr, se from CLAIM-0041; assumed correlation between cells 0.10)
from statistics import NormalDist as N
z=N().inv_cdf(.95); k=[(.0217,.0057),(.0183,.0050),(.0197,.0055),(.0172,.0050)]; r=.10
def pw(c,y,f=.5,rho=r,a=.05):
    za=N().inv_cdf(1-a); t=[x/(s*(9/y)**.5)*f for x,s in c]; n=len(t); return N().cdf(sum(t)/(n+n*(n-1)*rho)**.5-za)
for y in (5,7,8): print(y,"one %.2f two %.2f"%(pw(k[:1],y),pw(k[:2],y)))
print("two cells 7y at 1%% %.2f 2%% %.2f"%(pw(k[:2],7,a=.01),pw(k[:2],7,a=.02)))
d=N().inv_cdf(.92)+z
for a in (.04,.03): print("DE-2 at",a,"%.2f"%N().cdf(d-N().inv_cdf(1-a)))
print("two cells, share of seen effect x years")
for f in (.5,.75,.8): print(f," ".join("%dy %.2f"%(y,pw(k[:2],y,f=f)) for y in (4,5,6,7,8)))
