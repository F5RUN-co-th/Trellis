# Claude: extend T4's table past tau 30, with the line at the swing of each hold. sigma(15 min)=$2.9 at today's price, sqrt-time (assumption)
from math import exp,sqrt
def th(w,tau,h,rho=1,d=0):
    q=exp(-1/tau); vp=w/(1-q*q)
    return rho*exp(-d/tau)*sqrt(vp)*(1-q**h)/sqrt((1-w)*h+2*vp*(1-q**h))
def line(s,n,c): return (max(c+.01956*s*s,132.5/n+c)+1.645*s/sqrt(8*n))/s
def solve(c,tau):
    rho=sqrt(1-exp(-2/tau)); lo,hi=0,1
    for _ in range(60):
        m=(lo+hi)/2
        if th(m,tau,5,rho)<c: lo=m
        else: hi=m
    return lo
print("c5 tau w | hold sigma trades | g late1 | line .39 .28 | margin(.39) best over hold")
for c in (.0063,.0255,.158/2.892):
    for tau in (4,15,30,60,120,240):
        w=solve(c,tau)
        if w>.9: print(f"{c:.4f} {tau} w>{w:.2f} impossible"); continue
        b=None
        for h in (5,10,15,20,30,37,45,60,90,120,180,240,360):
            s=2.9*sqrt(h/15); n=max(1,.1*252*1380/h*1.0); g=2.024*th(w,tau,h,1,1)
            x=(g-line(s,n,.39),h,s,n,g,line(s,n,.39),line(s,n,.28))
            if b is None or x[0]>b[0]: b=x
        print(f"{c:.4f} {tau:4d} {w:.4f} | {b[1]:4d} {b[2]:5.2f} {b[3]:5.0f} | {b[4]:.3f} | {b[5]:.3f} {b[6]:.3f} | {b[0]:+.3f}")
