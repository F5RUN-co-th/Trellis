#!/usr/bin/env python3
"""t3 resp.py - which of the 96 saved MA-1 rule cells respond to each formula region, and what the saved gold values then say. Synthetic prices only; the gold step (resp_fit.py gold) reads the saved result file.
CRITERIA, WRITTEN BEFORE ANY RUN (28 Dec 2026). I had already seen the saved gold cells (they are in the task text and in ma1_test.out), so nothing below may be changed after the validation without saying so.
 strength of a region = expected gross g of its own 5% strongest rows, hold 15 (as in map2.py), sign + = the formula as written, sign - = the opposite side.
 planted effect = drift in the 15 minutes after each decision; a hold-60 trade collects four of them. Response of a cell = (cell g with plant - without) / strength, mean over design seeds.
 (1) RESPONDS: at strength 0.175 at least one hold-15 cell moves by >= 2 gold standard errors of that cell, and the response has the same sign in every design seed.
 (2) ESTIMATE: generalised least squares on the 48 hold-15 cells, all of these at once: target, L1 L2 L3 L4 L5 (linear move 0-5, 5-15, 15-30, 30-60, 60-240 min), B15 B60 (move x volatility), TK (60 min move x tick count) and the
     other of {C60, P}. Covariance = correlation of daily sums in design worlds x cell se, plus 0.25 x its diagonal for model error. 96 cells = sensitivity only. "Alone" (target only) is reported, never used as the bound.
 (3) VALID on new seeds in the same world AND in a second world with other tails, clustering and tick law: planted 0, +-0.10, +-0.175: |bias| <= max(0.02, 15% of planted); 95% interval covers >= 92% (same world), >= 90% (second world).
 (4) SEPARATED from the plain fades: L1 or L3 planted at -0.05 and -0.10 with no C: |mean estimate of C| <= 0.02 and interval excludes 0 in <= 8% of draws. Fail = "C cannot be separated from it" and no bound for C is claimed.
 (5) BOUNDED: half width of the 95% interval <= 0.175. Otherwise "not bounded by anything opened".
 Challenge, reported and not a pass rule: X1 = 15 min move cubed, X2 = 5 min move x (quiet hour), neither is in the fit.
 IN-1 cell used: up/down pattern k=3, M15, hold 60, every trade (the only saved cell that is the P formula up to size). Bound for |P| = largest planted strength whose synthetic cell value falls at or below the gold value in >= 2.5% of draws.
usage: resp.py <world 1|2> <first seed> <last seed>"""
import os, sys, time
for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"): os.environ[k] = "1"
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "repo", "Scripts"), os.path.join(HERE, "repo", "Research", "need_accuracy")]
import numpy as np
import in1_path as Q, in2_combo as C, r11_cells as M
from scipy.signal import lfilter
DAY = 1440
def world(rng, kind, years=9):
    """kind 1 = the world of map2.py; kind 2 = heavier tails, faster and stronger clusters, flatter day, tick count only half tied to volatility"""
    nu, c, tau, prof, tie = {1: (5, .45, 90, .45, 1.), 2: (3.3, .65, 40, .25, .5), 3: (4, .30, 240, .70, 1.4)}[kind]
    d0 = int(np.datetime64("2012-01-02", "D").astype(int)); d = np.arange(d0, d0+int(365.25*years)); d = d[(d+3) % 7 < 5]; m = np.arange(60, 1440); n = len(m); N = len(d)*n
    a = lfilter([1.], [1., -.95], .12*rng.standard_normal(len(d))); f = lfilter([1.], [1., -np.exp(-1/tau)], rng.standard_normal(N))*np.sqrt(1-np.exp(-2/tau))*c
    s = 2.4e-4*np.exp(np.repeat(a, n)+np.tile(prof*np.sin((m-540)/DAY*2*np.pi), len(d))+f-.1); x = s*rng.standard_t(nu, N)/np.sqrt(nu/(nu-2)); x = np.clip(x, -40*s, 40*s); w = s/3
    p = np.cumsum(x); o = np.r_[0., p[:-1]]; hi = np.maximum(o, p)+w*rng.exponential(1, N); lo = np.minimum(o, p)-w*rng.exponential(1, N)
    t = (d[:, None]*DAY+m).ravel(); g = lfilter([1.], [1., -np.exp(-1/30)], rng.standard_normal(N))*np.sqrt(1-np.exp(-2/30))*.4
    v = np.maximum(1, np.round(40*(s/2.4e-4)**tie*np.exp(g))); p0 = 1400*np.exp(-p.mean()); return t, np.vstack([p0*np.exp(np.stack([o, hi, lo, p])), v])
def z(x):
    ok = np.isfinite(x); y = np.where(ok, x, 0.); y = (y-y[ok].mean())/y[ok].std(); return np.clip(np.where(ok, y, 0.), -4, 4)
def order(p, k, w, n):
    """T1: sum of r_i x (variance after i - variance before i), n steps over w minutes, excess over an even spread"""
    h = w//n; J = k[:, None]-np.arange(w-h, -1, -h); B = p[J]-p[J-h]; q = B*B; m = q.mean(1, keepdims=True); c = np.cumsum(q-m, 1); return (B*((c[:, -1:]-c)-(c-(q-m)))).sum(1)/(m[:, 0]**1.5*n+1e-30)
def regions(t, P, dec, V, rng):
    p = np.log(P[3]); r = np.diff(p, prepend=p[0]); s2 = np.cumsum(np.r_[0., r*r]); k = np.maximum(np.searchsorted(t, dec)-1, 9000)
    mv = lambda a, b: (p[k-a]-p[k-b])/(V*(b-a)**.5); rv = lambda w: np.sqrt((s2[k+1]-s2[k+1-w])/w); d = dec//DAY; hr = (dec % DAY)//60; wd = (d+3) % 7; T = rng.standard_normal((7, 25)); T -= T.mean(0)
    days = np.unique(d); st = np.where(np.cumsum(rng.random(len(days)) < np.log(2)/10) % 2, 1., -1.)[np.searchsorted(days, d)]; tk = np.cumsum(np.r_[0., P[4]]); tr = lambda w: np.log((tk[k+1]-tk[k+1-w])/w/((tk[k+1]-tk[k+1-DAY])/DAY))
    c0 = lambda x: x-np.nanmean(x); lag = np.maximum(np.searchsorted(t, dec-DAY)-1, 20); a, b, e = mv(0, 15), mv(15, 30), mv(30, 45); kk = np.maximum(k, 27700); tr20 = np.where(k > 27700, (p[kk]-p[kk-27600])/(V*27600**.5), np.nan); n60 = mv(0, 60)
    W = {"L1": mv(0, 5), "L2": mv(5, 15), "L3": mv(15, 30), "L4": mv(30, 60), "L5": mv(60, 240), "B15": a*c0(np.log(rv(15)/V)), "B60": n60*c0(np.log(rv(60)/V)), "TK": n60*c0(tr(60)),
         "C60": order(p, k, 60, 12), "P": np.sign(a*b*e)*np.minimum(np.abs(a*b*e), 3), "C15": order(p, k, 15, 15), "C240": order(p, k, 240, 12), "E": np.log(rv(15)/rv(60)), "V": -np.clip(tr20, -2, 2)*np.log(rv(240)/rv(6900)),
         "J": n60*st, "G": np.sin(2*np.pi*P[3][k]/10), "H": T[wd, hr], "I": (p[np.minimum(lag+15, len(p)-1)]-p[lag])/(V*15**.5), "X1": np.clip(a, -3, 3)**3, "X2": mv(0, 5)*(np.log(rv(60)/V) < np.nanmedian(np.log(rv(60)/V)))}
    return {x: z(y) for x, y in W.items()}
def run(kind, seed, out):
    t0 = time.time(); rng = np.random.default_rng([28, kind, seed]); t, P = world(rng, kind); G = M.signals(t, P); dec, sig, (X, way, vol) = G; R = regions(t, P, dec, vol, rng); days = np.unique(t//DAY); nd = len(days)
    fl = {h: Q.fills(t, P[0], dec, h) for h in (15, 60)}; a, zc, r = fl[15]; ok = np.isfinite(r) & np.isfinite(vol) & (vol > 0) & (np.searchsorted(t, dec) > 27800); di = np.searchsorted(days, dec//DAY).clip(0, nd-1); u = np.where(ok, vol, 0.)*15**.5; eff = {}
    for n, s in R.items():
        I = np.flatnonzero(ok); w = np.zeros(len(dec), bool); w[I] = C.strong(s[I], di[I], di[I][0], .05); w &= Q.take(a, zc, w); A = 0.; assert w.sum() > 500, n
        for _ in range(30): A = np.sqrt(((r[w]+.1*A*u[w]*s[w])**2).mean())/(u[w]*np.abs(s[w])).mean()                                     # effect per unit strength, tuned at 0.10
        eff[n] = np.where(np.isfinite(s), A*u*s, 0.)
    nx = [np.where(dec[np.minimum(q := np.searchsorted(dec, dec+15*j), len(dec)-1)] == dec+15*j, np.minimum(q, len(dec)-1), -1) for j in range(4)]
    path = lambda d, h: d if h == 15 else sum(np.where(q >= 0, d[q], 0.) for q in nx); names, D, N, S, U = [], [], [], [], []
    for h in (15, 60):
        a, zc, r = fl[h]; fin = np.isfinite(r); dd = np.searchsorted(days, a//DAY).clip(0, nd-1); E = np.stack([path(d, h) for d in eff.values()])
        for n, s in sig.items(): k = Q.take(a, zc, fin & (s != 0)); names.append(f"{n} ถือ {h}"); D.append(np.bincount(dd[k], s[k]*r[k], nd)); N.append(k.sum()); S.append(np.sqrt((r[k]**2).mean())); U.append((E[:, k]*s[k]).sum(1))
    D, N, S, U = np.array(D).T, np.array(N), np.array(S), np.array(U)
    # IN-1 pattern cell k=3 M15 hold 60, learned from earlier years, every trade
    end, bo, _, _, bc, _ = Q.bars(t, P, 15); assert (end == dec).all(); up = (bc > bo).astype(int); pt = sum(np.roll(up, q) << q for q in range(3)); a, zc, r = fl[60]; I = np.flatnonzero(np.isfinite(r) & (np.arange(len(dec)) > 64)); yr = (dec[I]//DAY).astype("datetime64[D]").astype("datetime64[Y]").astype(int); yi = yr-yr[0]; e = path(eff["P"], 60)[I]; k = np.flatnonzero(Q.take(a[I], zc[I], np.ones(len(I), bool)) & (yi > 0)); g8 = {}
    for sgn in (0, .025, .05, .075, .10, .125, .15, .175, .20):
        q = []
        for _ in range(20):
            y = r[I]*(rng.integers(0, 2, nd)*2-1)[di[I]]+sgn*e; T = np.zeros((yi.max()+1, 8)); np.add.at(T, (yi, pt[I]), y); T = np.r_[np.zeros((1, 8)), np.cumsum(T, 0)[:-1]]; v = np.sign(T[yi[k], pt[I][k]])*y[k]; q.append(v.mean()/np.sqrt((y[k]**2).mean()))
        g8[sgn] = q
    chk = []
    if seed % 100 == 1:                                                                                                                 # the shortcut must equal r11_cells.cells itself
        n2, D2, N2, S2 = M.cells(t, P, G, tree=False); assert n2 == names and (N2 == N).all() and np.allclose(D2, D) and np.allclose(S2, S); chk = [len(n2)]
    np.savez(os.path.join(out, f"w{kind}_{seed}.npz"), D=D.astype(np.float32), N=N, S=S, U=U, cells=np.array(names), regs=np.array(list(R)), p3=np.array([g8[x] for x in sorted(g8)]), grid=np.array(sorted(g8))); print(f"world {kind} seed {seed} rows {len(dec)} cells {len(names)} checked against r11_cells {chk} {time.time()-t0:.0f}s", flush=True)
if __name__ == "__main__":
    o = os.path.join(HERE, "resp"); os.makedirs(o, exist_ok=True)
    for s in range(int(sys.argv[2]), int(sys.argv[3])+1): run(int(sys.argv[1]), s, o)
