#!/usr/bin/env python3
"""t3 map.py - map of formula kinds: how much of a planted effect in each region would the IN-2 and MA-1 tools have recovered. Synthetic prices only.
CRITERIA, WRITTEN BEFORE ANY RUN (28 Dec 2026):
 planted = gross g of the 5% strongest rows if the planted formula itself were known (oracle), 0.175 and (changed after the timing run, before any seed: 0.28 replaced by) 0.10; hold 15 min; train 5 years, test 3.
 real upper bounds of the same three tools on gold (saved results, hold 15, strongest 5%): IN-2 tree 0.073, IN-2 linear 0.049, MA-1 tree 0.060.
 (a) COVERED at a planted strength: mean over seeds minus 1.96 se of the recovered g of at least one tool is above that tool's real upper bound.
 (b) HOLE: every tool recovers less than 0.25 of the planted 0.175 (mean).
 (c) KEEP a candidate formula (T1 = order of variance and move, J1 = self-adjusting slope): in its own world at 0.175 the MA-1 tree with the added column recovers >= 0.5 of planted,
     and at least 2x the best existing tool; in the no-signal world its mean g interval (1.96 se) contains 0; in world B it keeps >= 0.9 of the plain MA-1 tree.
 Missing any part = not kept.
 ADDED before any V run (seed 1 of the other regions was running, its results not seen): region V = funds that hold with the 20-day trend and cut size when volatility rises:
     V = -(20-day trend) x ln(volatility 4 h / 5 days). Candidate V1 judged by (c) in its own world.
usage: map2.py run <seed> [region letters]"""
import os, sys, time
for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"): os.environ[k] = "1"
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "repo", "Scripts"), os.path.join(HERE, "repo", "Research", "need_accuracy")]
import numpy as np
import in1_path as Q, in2_combo as C, r11_cells as M
DAY, H, TRAIN, TEST = 1440, 15, 5, 3
def world(rng, years=TRAIN+TEST):
    """martingale log price: volatility = day level x hour profile x fast cluster, t(5) steps; 5 days a week, 01:00-24:00, tick count follows volatility"""
    d0 = int(np.datetime64("2012-01-02", "D").astype(int)); d = np.arange(d0, d0+int(365.25*years)); d = d[(d+3) % 7 < 5]; m = np.arange(60, 1440); n = len(m)
    a = np.zeros(len(d)); e = rng.standard_normal(len(d))
    for i in range(1, len(d)): a[i] = .95*a[i-1]+.12*e[i]
    from scipy.signal import lfilter
    N = len(d)*n; f = lfilter([1.], [1., -np.exp(-1/90)], rng.standard_normal(N))*np.sqrt(1-np.exp(-2/90))*.45
    s = 2.4e-4*np.exp(np.repeat(a, n)+np.tile(.45*np.sin((m-540)/DAY*2*np.pi), len(d))+f-.1)
    x = s*rng.standard_t(5, N)/np.sqrt(5/3); w = s/3
    p = np.cumsum(x); o = np.r_[0., p[:-1]]; hi = np.maximum(o, p)+w*rng.exponential(1, N); lo = np.minimum(o, p)-w*rng.exponential(1, N)
    t = (d[:, None]*DAY+m).ravel(); g = lfilter([1.], [1., -np.exp(-1/30)], rng.standard_normal(N))*np.sqrt(1-np.exp(-2/30))*.4
    v = np.maximum(1, np.round(40*(s/2.4e-4)*np.exp(g))); p0 = 1400*np.exp(-p.mean()); return t, np.vstack([p0*np.exp(np.stack([o, hi, lo, p])), v])
def z(x):
    ok = np.isfinite(x); y = np.where(ok, x, 0.); y = (y-y[ok].mean())/y[ok].std(); return np.clip(np.where(ok, y, 0.), -4, 4)
def regions(t, P, dec, V, rng):
    """every planted formula uses closed minutes only"""
    p = np.log(P[3]); r = np.diff(p, prepend=p[0]); s2 = np.cumsum(np.r_[0., r*r]); k = np.searchsorted(t, dec)-1; k = np.maximum(k, 9000)
    net = lambda w, lag=0: p[k-lag]-p[k-lag-w]; rv = lambda w: np.sqrt((s2[k+1]-s2[k+1-w])/w)
    J = k[:, None]-np.arange(59, -1, -5); B = p[J]-p[J-5]; n = B.shape[1]; q = B*B; m = q.mean(1, keepdims=True); c = np.cumsum(q-m, 1); after = c[:, -1:]-c; before = c-(q-m)
    T1 = (B*(after-before)).sum(1)/(m[:, 0]**1.5*n+1e-30)                               # sum r_i [variance after i - variance before i], excess over even spread
    n60 = net(60)/(V*60**.5); lr = np.log(rv(60)/V); d = dec//DAY; hr = (dec % DAY)//60; wd = (d+3) % 7; T = rng.standard_normal((7, 25)); T -= T.mean(0)
    days = np.unique(d); st = np.where(np.cumsum(rng.random(len(days)) < np.log(2)/10) % 2, 1., -1.)[np.searchsorted(days, d)]      # state flips, half life 10 days
    tk = np.cumsum(np.r_[0., P[4]]); t15, t1440 = (tk[k+1]-tk[k-14])/15, (tk[k+1]-tk[k+1-DAY])/DAY; lag = np.searchsorted(t, dec-DAY)-1; lag = np.maximum(lag, 20); same = p[np.minimum(lag+15, len(p)-1)]-p[lag]
    a, b, e = (net(15, 15*i)/(V*15**.5) for i in range(3)); W = {
     "A odd, order 1, 60 min": n60, "B odd, order 3, move x volatility same window": n60*(lr-np.nanmean(lr)), "C odd, order 3, variance after vs before move": T1,
     "P odd, order 3, product of three separate moves": np.sign(a*b*e)*np.minimum(np.abs(a*b*e), 3), "D even, volatility 1h/24h": lr, "E even, volatility 15/60 min": np.log(rv(15)/rv(60)),
     "F even, tick count 15 min": np.log(t15/t1440), "G price level, $10 cycle": np.sin(2*np.pi*P[3][k]/10), "H calendar, weekday x hour": T[wd, hr], "I order 1, same slot yesterday": same/(V*15**.5), "J odd, slope flips every ~10 days": n60*st}
    kk = np.maximum(k, 27700); tr20 = np.where(k > 27700, (p[kk]-p[kk-27600])/(V*27600**.5), np.nan); W["V odd, order 3 long memory, trend x volatility rise"] = -np.clip(tr20, -2, 2)*np.log(rv(240)/rv(6900))
    return {x: z(y) for x, y in W.items()}, z(T1), n60, r, k
def adaptive(n60, y, u, d, half=5.):
    """slope estimated from closed days only: exp-weighted mean of n60*y/u, times n60 now"""
    days, i = np.unique(d, return_inverse=True); g = np.nan_to_num(np.clip(n60, -4, 4)*np.clip(y/u, -5, 5)); s = np.bincount(i, g); n = np.bincount(i); out = np.zeros(len(days)); a = b = 0.; k = .5**(1/half)
    for j in range(len(days)): out[j] = a/max(b, 1.); a, b = a*k+s[j], b*k+n[j]
    return out[i]*np.clip(n60, -4, 4)
def score(s, y, dd, first, a, zc):
    w = C.strong(s, dd, first, .05); q = Q.take(a, zc, w); g = np.sign(s[q])*y[q]; return g.mean()/np.sqrt((y[q]**2).mean()), int(q.sum())
def run(seed, only=""):
    t0 = time.time(); rng = np.random.default_rng([28, seed]); t, P = world(rng); dec, X, names, vol = C.feats(t, P); print(f"seed {seed} minutes {len(t)} rows {len(dec)} features {len(names)} {time.time()-t0:.0f}s", flush=True)
    dec2, _, (X2, way, v2) = M.signals(t, P); assert (dec2 == dec).all(); R, T1, n60, r1, k0 = regions(t, P, dec, vol, rng); print(f"MA-1 features {X2.shape[1]} {time.time()-t0:.0f}s", flush=True)
    a, zc, r = Q.fills(t, P[0], dec, H); u = vol*H**.5; ok = np.isfinite(r) & np.isfinite(X).all(1) & (u > 0) & np.isfinite(X2[:, :7]).all(1) & (way != 0) & np.isfinite(v2) & (np.searchsorted(t, dec) > 9000)
    I = np.flatnonzero(ok); V1 = R["V odd, order 3 long memory, trend x volatility rise"]; X, X2, way, a, zc, r, u, n60, T1, V1 = (q[I] for q in (X, X2, way, a, zc, r, u, n60, T1, V1)); d = dec[I]//DAY; days, dd = np.unique(d, return_inverse=True); cut = d[0]+int(365.25*TRAIN); tr = np.flatnonzero(d < cut); f = int(dd[d >= cut][0]); te = np.flatnonzero(dd >= f-C.BACK)
    L = np.stack([r1[k0[I]-j] for j in range(240)], 1).astype(np.float32); L /= u[:, None]; hf = len(tr); G = L[tr].T@L[tr]+1e-3*np.eye(240)
    def tools(y, extra):
        w = np.clip(y/u, -5, 5).astype(np.float32); sc = lambda s: score(s, y[te], dd[te], f, a[te], zc[te])[0]
        out = [sc(C.tree(X, w, tr, te, ("i2", 0))), sc(C.line(X, w, tr, te, ("i2", 0))), sc(C.tree(X2, w*way, tr, te, ("m1", 0))*way[te])]
        for e in extra: out.append(sc(C.tree(np.c_[X2, (e*way).astype(np.float32)], w*way, tr, te)*way[te]))
        return out
    todo = [("0 no signal", None, 0.)]+[(n, x[I], g) for g in ([float(q) for q in sys.argv[4].split(",")] if len(sys.argv) > 4 else [.175]) for n, x in R.items()]
    for n, s, g in [q for q in todo if q[0][0] in only] if only else [q for q in todo if q[0][0] != "V"]:
        y = r.copy(); org = 0.; lin = 0.
        if s is not None:
            w = C.strong(s[te], dd[te], f, .05); A = 0.                                 # amplitude so that the oracle's EXPECTED g is the planted number
            assert w.sum() > 500, n
            for _ in range(30): A = g*np.sqrt(((r[te][w]+A*u[te][w]*s[te][w])**2).mean())/(u[te][w]*np.abs(s[te][w])).mean()
            y = r+A*u*s; org = score(s[te], y[te], dd[te], f, a[te], zc[te])[0]; b = np.linalg.solve(G, L[tr].T@s[tr]); e = s[te]-L[te]@b; lin = 1-e.var()/s[te].var()
        J1 = adaptive(n60, y, u, d); o = tools(y, (T1, J1, V1)) if n[0] in "0BCJV" else tools(y, ())
        print(f"R|{seed}|{n}|{g}|{org:.4f}|{lin:.3f}|"+"|".join(f"{q:.4f}" for q in o), flush=True)
    print(f"done {time.time()-t0:.0f}s", flush=True)
if __name__ == "__main__": run(int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "")
