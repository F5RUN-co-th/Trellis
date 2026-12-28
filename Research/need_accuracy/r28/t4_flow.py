# T4: strength of a directly seen flow, stand-in share, one-minute delay. Synthetic only, no real prices.
# World A (one-minute steps): price = random walk + temporary pressure p, p_t = a p_{t-1} + sqrt(w) u_t, a = exp(-1/tau)
#   seen flow = stand-in with correlation rho to u_t; unit price-innovation variance split w : 1-w
# World B (control, permanent impact): flow moves price for good; no later move exists.
import numpy as np
from math import exp, sqrt
from scipy.signal import lfilter
rng = np.random.default_rng(2814)
N = 2_000_000
def th(w, tau, h, rho=1, d=0):
    q = exp(-1/tau); vp = w/(1-q*q)                       # pressure variance
    # return h steps from t+d : var = (1-w)h + var(p_{t+d+h}-p_{t+d})
    return rho*exp(-d/tau)*sqrt(vp)*(1-q**h)/sqrt((1-w)*h + 2*vp*(1-q**h))
def run(w, tau, h, rho, d, temp=True):
    q = exp(-1/tau); u = rng.standard_normal(N); e = rng.standard_normal(N)
    if temp:
        p = lfilter([sqrt(w)], [1, -q], u); P = np.cumsum(sqrt(1-w)*e) + p
    else: P = np.cumsum(sqrt(1-w)*e + sqrt(w)*u)
    v = rho*u + sqrt(1-rho*rho)*rng.standard_normal(N)    # stand-in flow
    s = -lfilter([1], [1, -q], v)                         # signal: minus the flow not yet absorbed
    i = np.arange(2000, N-h-d-1, h)
    y = P[i+d+h] - P[i+d]; x = s[i]; r = np.corrcoef(x, y)[0, 1]
    k = np.abs(x) >= np.quantile(np.abs(x), .9); z = np.sign(x[k])*y[k]
    return r, z.mean()/sqrt((z**2).mean()), 1/sqrt(len(i))
print("w tau hold rho delay | r theory | r sim +-se | g top10% sim")
for w, tau, h, rho, d in [(.1,4,5,1,0),(.1,4,5,1,1),(.1,4,5,.3,0),(.1,30,37,1,0),(.1,30,37,1,1),(.1,30,37,.3,1),(.01,4,5,1,0),(.01,30,37,1,0),(.3,30,37,1,1),(.3,30,37,.3,1)]:
    r, g, se = run(w, tau, h, rho, d)
    print(f"{w} {tau} {h} {rho} {d} | {th(w,tau,h,rho,d):.4f} | {r:.4f} +-{se:.4f} | {g:.4f}")
print("control, permanent impact, w .33 (like gold minute R2 .30-.37)")
for tau, h in [(4,5),(30,37)]:
    r, g, se = run(.33, tau, h, 1, 0, temp=False); print(f"tau {tau} hold {h} | r {r:.4f} +-{se:.4f} | g {g:.4f}")
def line(sig, n, c): return (max(c+.01956*sig**2, 132.5/n+c)+1.645*sig/sqrt(8*n))/sig
print("line g: sigma n | $0.39 | $0.28")
for sig, n in [(1.45,1000),(1.45,2000),(2.9,700),(4.5,250),(4.5,500),(4.5,1000),(41,250)]:
    print(sig, n, "| %.3f | %.3f" % (line(sig,n,.39), line(sig,n,.28)))
print("needed rho*sqrt(w), best hold no delay, top10% (r*2.024): ")
for g in (.148,.175,.28): print(g, "r %.4f  rho*sqrt(w) %.3f  w at rho1 %.3f  lowest rho if w=1 %.3f" % (g/2.024, g/2.024/.451, (g/2.024/.451)**2, g/2.024/.451))
print("gold bound from OF-1 one-minute imbalance -> next 5 min; |c|: point .0063 rounding .0255 inflated .158/2.892")
for c in (.0063,.0255,.158/2.892):
    out=[]
    for tau in (2,4,8,15,30):
        rho = sqrt(1-exp(-2/tau))                          # one minute of flow vs whole pressure state
        lo,hi=0,1
        for _ in range(60):
            m=(lo+hi)/2
            if th(m,tau,5,rho)<c: lo=m
            else: hi=m
        best=max(th(lo,tau,hh) for hh in range(1,120)); best1=max(th(lo,tau,hh,1,1) for hh in range(1,120))
        out.append(f"tau {tau}: w {lo:.4f} g10 best {best*2.024:.3f} late1 {best1*2.024:.3f}")
    print(f"c {c:.4f} | "+" | ".join(out))
print("daily information spread evenly: g_hold = g_day*sqrt(h/H); needed g_day for .241 at 36 of 1380 min: %.2f" % (line(4.5,250,.39)/sqrt(36/1380)))
print("smallest r seen (80%%, one-sided 5%%): 8 ITCH days 5-min %.3f, 37-min %.3f ; FINRA 137 months 5-min %.4f" % (2.486/sqrt(8*78),2.486/sqrt(8*10),2.486/sqrt(137*21*78)))
