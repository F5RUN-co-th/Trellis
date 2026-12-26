"""db1_recompute.py — Engineer คำนวณเก้าช่องของ CLAIM-0046 ซ้ำจาก out.npz ด้วย code แยก ไม่ import อะไรจาก project · usage: db1_recompute.py <out.npz>"""
import numpy as np, math, datetime as D, sys
sys.stdout.reconfigure(encoding="utf-8")
z = np.load(sys.argv[1]); ev = z["ev"]; PRICE = float(z["price"]); cost = z["cost"]; print("price", PRICE, "events", len(ev), "cost", cost[[0, 1, 9, 23]])
from statistics import NormalDist
P = NormalDist().cdf
def ruin(m, s, n):          # Brownian motion starting at 100, absorbed at 0
    a = s*math.sqrt(n); e = -200*m/s**2; return P((-100 - m*n)/a) + math.exp(min(e, 700))*P((-100 + m*n)/a)
def line(s, n, c):
    lo, hi = 0., 2.
    while hi - lo > 1e-9:
        k = (lo + hi)/2
        if ruin(k*s, s, n) < .02: hi = k
        else: lo = k
    return hi + c/s
E, hr, side, m0, top, vol, close, ok, fx = ev[:, :9].T; cells = []; sm = {}
for nm, w in (("all day", hr >= 9), ("alone", (hr >= 9) & (fx < 1.5)), ("night", (hr >= 1) & (hr <= 8))):
    for c, h in enumerate((60, 180, 360)):
        res, xt = ev[:, 9 + 6*c], ev[:, 10 + 6*c]; usd = 3*vol*math.sqrt(h)/m0*PRICE; free = -1; tr = []; n_close = n_cap = n_busy = 0
        for i in np.flatnonzero(w):
            if not ok[i]: continue
            if E[i] + h*5000 > close[i]: n_close += 1; continue
            if usd[i] > 15: n_cap += 1; continue
            if E[i] < free: n_busy += 1; continue
            tr.append(i); free = xt[i]
        tr = np.array(tr); v = res[tr]/m0[tr]; assert np.isfinite(v).all(); day = E[tr]//86400000; ch = np.array([int(t//3600000) % 24 for t in xt[tr]]); co = (cost[hr[tr].astype(int)] + cost[ch]).mean()/2; late = (xt[tr] - E[tr] - h*5000) > 0
        cells.append((nm, h//12, w.sum(), tr, v, day, co, n_close, n_cap, n_busy, late.sum(), (v[late].sum()/v.sum()) if late.any() else 0, late.any() and (xt[tr]-E[tr]).max()/3600000))
days = np.unique(E//86400000)
def boot(B, seed, days):
    r = np.random.default_rng(seed); out = np.empty((B, 9)); S = [np.stack([np.bincount(np.searchsorted(days, d), v**k, len(days)) for k in (0, 1, 2)]) for _, _, _, _, v, d, *_ in cells]
    for b in range(B):
        q = np.bincount(r.integers(0, len(days), len(days)), minlength=len(days))
        for i, s in enumerate(S): n, a, a2 = s @ q; mu = a/n; out[b, i] = mu/math.sqrt(a2/n - mu*mu)
    return out
g = np.array([c[4].mean()/c[4].std() for c in cells]); R = boot(20000, 77, days); se = R.std(0); crit = np.quantile(np.abs((R - g)/se).max(1), .95); print("critical", round(crit, 3), "| 10 seeds of 4000:", [round(float(np.quantile(np.abs((q - g)/q.std(0)).max(1), .95)), 2) for q in (boot(4000, k, days) for k in range(10))])
wk = np.unique(days//7)
for i, (nm, mi, n0, tr, v, day, co, a, b, c, l, ls, lm) in enumerate(cells):
    s = v.std()*PRICE; L = line(s, max(1, round(len(v)/9*5)), co); lo, hi = g[i] - crit*se[i], g[i] + crit*se[i]; print(f"{nm} {mi}: n {len(v)} of {n0} | g {g[i]:+.3f} ({lo:+.3f} to {hi:+.3f}) se {se[i]:.4f} (1/sqrt n {1/math.sqrt(len(v)):.4f}) | line {L:.3f} swing {s:.2f} cost {co:.3f} | {'PASS' if lo > L else 'CLOSED' if hi < L else 'UNKNOWN'} | skipped close {a} cap {b} busy {c} | exits after planned time {l}, share of sum {ls:+.2f}, longest {lm:.1f} h")
i = 5; nm, mi, n0, tr, v, day, co, *_ = cells[i]; s = v.std()*PRICE; L = line(s, round(len(v)/9*5), co); y = len(v)/9; print("\nopen cell: net at centre", round(g[i]*s - co, 3), "a year", round((g[i]*s - co)*y, 1), "| net at top", round((g[i] + crit*se[i])*s - co, 3), "a year", round(((g[i] + crit*se[i])*s - co)*y, 1), "| net at zero-cost line", round(co/s, 3))
k = se[i]*math.sqrt(len(v))
for tg in (0, g[i], .12, .20, .25, g[i] + crit*se[i]):
    d = abs(L - tg); print(f"true {tg:.3f}: side {'close' if tg < L else 'pass'}: total trades for 50% {(crit*k/d)**2:.0f} ({(crit*k/d)**2/y:.0f} y), for 80% {((crit+.8416)*k/d)**2:.0f} ({((crit+.8416)*k/d)**2/y:.0f} y)")
print("events with no price after signal", int((~ok.astype(bool)).sum()), "unmeasured fx", int(np.isnan(fx).sum()), "| nan results among events with price", int(np.isnan(ev[ok == 1][:, [9, 15, 21]]).sum()), "| buys", int((side > 0).sum()), "sells", int((side < 0).sum()), "| hour 0", int((hr == 0).sum()))
print("chance under zero effect that one cell of nine has t as large as the open cell:", round(float((((R - g)/se).max(1) >= g[i]/se[i]).mean()), 3), "its t", round(g[i]/se[i], 2))
