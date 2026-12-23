"""independent recomputation of RR-1 from raw csv; no project module is imported. numpy, pandas-free."""
import csv, sys
from datetime import date, datetime
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); D = "/home/dev-ai/trellis-test/probe_rr1/data/"
def rd(f, fmt): return {datetime.strptime(a, fmt).date(): float(b) for a, b in list(csv.reader(open(D + f, encoding="utf-8")))[1:] if b.strip() not in ("", ".")}
gold = rd("fix.csv", "%d %b %Y"); fx = {k: rd(f"s_XUDL{k}.csv", "%d %b %Y") for k in ("USS", "JYD", "SFD", "ERD")}; dgs = rd("DGS10.csv", "%Y-%m-%d"); cpi = {(d.year, d.month): v for d, v in rd("CPIAUCNS.csv", "%Y-%m-%d").items()}
days = [d for d in sorted(gold) if all(d in s for s in fx.values())]; n = len(days); print("days", n, days[0], days[-1])
lg = np.log([gold[d] for d in days]); lu = np.array([(-np.log(fx["USS"][d]) + np.log(fx["JYD"][d]) + np.log(fx["SFD"][d]) + np.log(fx["ERD"][d])) / 4 for d in days])
# real rate on its own calendar
rk = sorted(dgs); rr = []
for d in rk:
    y, mo = (d.year, d.month - 2) if d.month > 2 else (d.year - 1, d.month + 10)
    rr.append(dgs[d] - 100 * (cpi[(y, mo)] / cpi[(y - 1, mo)] - 1) if (y - 1, mo) in cpi else np.nan)
rr = np.array(rr); sig = {}; p = -1; look = []
for d in days:
    while p + 1 < len(rk) and rk[p + 1] <= d: p += 1
    look.append(-np.sign(rr[p] - np.mean(rr[p - 1250:p])))
look = np.array(look); rg, ru = np.diff(lg), np.diff(lu); t = np.arange(250, len(rg) - 1)     # decide on day t, hold from t+1 to t+2
vol = np.array([np.sqrt(np.mean((rg[a - 60:a] - rg.mean()) ** 2)) for a in t]); x = look[t]
def ctrl(r): c = np.r_[0., np.cumsum(r)]; return np.stack([np.sign(c[t] - c[t - L]) for L in (20, 60, 250)], 1)
edges = [k * len(t) // 8 for k in range(9)]
def tstat(g, u, sg=None, robust=False):
    C = np.c_[ctrl(g), -ctrl(u).mean(1)]; W = np.zeros((len(t), 33)); W[:, 0] = 1
    for b in range(8): W[edges[b]:edges[b + 1], 1 + 4 * b:5 + 4 * b] = C[edges[b]:edges[b + 1]]
    V = np.c_[x if sg is None else sg, g[t + 1] / vol]; q, s, _ = np.linalg.svd(W, full_matrices=False); q = q[:, s > 1e-9 * s[0]]; V = V - q @ (q.T @ V); z = V[:, 0] * V[:, 1]; return z.sum() / np.sqrt((z ** 2).sum()), V
obs, V = tstat(rg, ru); print(f"t = {obs:.4f}")
g = np.random.default_rng(5551212); a, b = rg - rg.mean(), ru - ru.mean(); N = []
B = int(sys.argv[1])
for _ in range(B): f = g.choice([-1., 1.], len(rg)); N.append(tstat(a * f + rg.mean(), b * f + ru.mean())[0])
N = np.array(N); p = (1 + (N >= obs).sum()) / (B + 1); print(f"p = {p:.4f} (se {np.sqrt(p*(1-p)/B):.4f}, {B} flips) cut95 {np.quantile(N,.95):.3f}")
z = V[:, 0] * V[:, 1]; yr = np.array([days[k + 2].year for k in t]); print("5y t", " ".join(f"{k} {z[(yr>=k)&(yr<k+5)].sum()/np.sqrt((z[(yr>=k)&(yr<k+5)]**2).sum()):+.2f}" for k in range(1980, 2020, 5)))
y = rg[t + 1] / vol; print("low mean", (y[x > 0]).mean().round(4), (x > 0).sum(), "| high", (y[x <= 0]).mean().round(4), (x <= 0).sum(), "zeros", (x == 0).sum())
u = V[:, 0]; xs = (x - x.mean()) / x.std(); be = (u * V[:, 1]).sum() / (u * u).sum() * x.std(); se = np.sqrt((z ** 2).sum()) / (u * u).sum() * x.std(); k = np.sqrt(252)
print(f"effect per year (signal units): estimate {be*k:+.3f} se {se*k:.3f} · one-sided 95% upper {(be+1.645*se)*k:+.3f} · two-sided 95% [{(be-1.96*se)*k:+.3f}, {(be+1.96*se)*k:+.3f}]")
h = rg[t + 1]; C1 = np.corrcoef(xs, y)[0, 1] * np.sqrt(len(y)); print(f"no controls, mean removed: t {C1:+.3f}")
# unflipped data + sized effect: how often would t be <= observed if the true effect were r
Q = None
C = np.c_[ctrl(rg), -ctrl(ru).mean(1)]; W = np.zeros((len(t), 33)); W[:, 0] = 1
for b_ in range(8): W[edges[b_]:edges[b_ + 1], 1 + 4 * b_:5 + 4 * b_] = C[edges[b_]:edges[b_ + 1]]
q, s, _ = np.linalg.svd(W, full_matrices=False); q = q[:, s > 1e-9 * s[0]]; e0 = a[t + 1] / vol
for r in (.2, .3, .4, .5, .55, .6):
    o = []
    for _ in range(10): Y = e0 * g.choice([-1., 1.], (500, len(t))) + r / k * xs; E = Y - (Y @ q) @ q.T; Zz = E * u; o.append(Zz.sum(1) / np.sqrt((Zz ** 2).sum(1)))
    o = np.concatenate(o); print(f"true effect {r}: P(t <= observed) {(o <= obs).mean():.4f} · P(t > cut) {(o > np.quantile(N,.95)).mean():.3f}")
