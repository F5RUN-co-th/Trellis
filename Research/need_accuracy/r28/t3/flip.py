"""Ceiling for region J: the slope of (last 60 min move -> next 15 min) has size r and flips sign at random. Best possible two-state filter that KNOWS r and the flip rate.
CRITERION written before the run: J can matter for $100 only if the best filter gives g >= 0.175 on the strongest 5% at r <= 0.05 (largest single gold number in our register:
Baltussen et al. gold last half hour, R2 0.25% -> r 0.05) for some half life of 5-60 days. r = 0 is the no-signal world and must give 0."""
import numpy as np
def one(r, half, seed, days=258*8, m=88):
    g = np.random.default_rng([half, seed]); s = np.where(np.cumsum(g.random(days) < np.log(2)/half) % 2, 1., -1.); q = np.log(2)/half
    x = g.standard_normal((days, m)); y = r*x*s[:, None]+np.sqrt(1-r*r)*g.standard_t(5, (days, m))/np.sqrt(5/3); r0 = max(r, .03)
    L = 0.; P = np.zeros((days, m))
    for d in range(days):
        p = 1/(1+np.exp(-L)); p = p*(1-q)+(1-p)*q; L = np.log(p/(1-p))                      # state may flip between days
        inc = 2*r0*np.clip(x[d]*y[d], -9, 9)/(1-r0*r0); c = L+np.r_[0., np.cumsum(inc)[:-1]]; P[d] = np.tanh(c/2); L += inc.sum()
    f = P*x; k = np.abs(f) >= np.quantile(np.abs(f), .95); z = np.sign(f[k])*y[k]; return z.mean()/np.sqrt((z*z).mean())
print("r | known state | half life 5 / 10 / 20 / 60 days: g of strongest 5% (mean +- 1.96 se, 12 seeds)")
for r in (0., .019, .03, .05, .075, .10, .13):
    o = []
    for h in (5, 10, 20, 60): a = np.array([one(r, h, s) for s in range(12)]); o.append(f"{a.mean():+.3f}+-{1.96*a.std(ddof=1)/12**.5:.3f}")
    print(f"{r:.3f} | {2.34*r:.3f} | "+" | ".join(o), flush=True)
