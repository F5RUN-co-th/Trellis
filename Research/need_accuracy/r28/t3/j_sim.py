#!/usr/bin/env python3
"""t3 j_sim.py - day-level building blocks for the J power study (criteria: j_criteria.md). Synthetic only. usage: j_sim.py <world> <first seed> <last seed>"""
import os, sys, time
import numpy as np
import resp2 as Z
import in1_path as Q, r11_cells as M
from scipy.signal import lfilter
DAY, ND = 1440, 2313
def world(rng, kind):
    if kind < 4: return Z.world(rng, kind)
    t, P = Z.world(rng, 2); d = t//DAY; u, i = np.unique(d, return_inverse=True); a = lfilter([1.], [1., -.985], .16*rng.standard_normal(len(u)))        # world 4: extra day regimes, sd about 0.9 in log volatility
    a = np.clip(a-a.mean(), -1.8, 1.8); k = np.exp(a)[i]; L = np.log(P[:4]); c = L[3]; r = np.diff(c, prepend=L[0][0])*k; p = np.cumsum(r); o = np.r_[0., p[:-1]]
    hi = np.maximum(o, p)+(L[1]-np.maximum(L[0], L[3]))*k; lo = np.minimum(o, p)-(np.minimum(L[0], L[3])-L[2])*k; p0 = 1400*np.exp(-p.mean()); return t, np.vstack([p0*np.exp(np.stack([o, hi, lo, p])), np.maximum(1, np.round(P[4]*k))])
def run(kind, seed, out):
    t0 = time.time(); rng = np.random.default_rng([29, kind, seed]); t, P = world(rng, kind); G = M.signals(t, P); dec, sig, (X, way, vol) = G; a, zc, r = Q.fills(t, P[0], dec, 15); u = vol*15**.5; D = dec//DAY
    R = Z.regions(t, P, dec, vol, rng); ok = np.isfinite(r) & np.isfinite(u) & (u > 0) & (np.searchsorted(t, dec) > 27800); sd = (r[ok]/u[ok]).std(); B = np.stack([np.where(ok, R[n]*u*sd, 0.) for n in ("X60", "L1", "B60")])
    keep = np.sort(rng.permutation(np.unique(t//DAY))[:ND]); ok &= np.isin(D, keep); di = np.searchsorted(keep, D).clip(0, ND-1); y = np.where(ok, r, 0.); s60 = np.sign(R0 := R["X60"])
    N60 = [n for n in sig if n.endswith("หน้าต่าง 60") and n[2] in "ABCF"]; assert len(N60) == 12; S60 = np.array([sig[n] for n in N60]); assert (np.abs(S60).max(0)*np.sign(S60.sum(0)) == np.sign(S60.sum(0))).all(); un = np.sign(S60.sum(0)); W = {"saved": un*ok, "all": s60*ok, "size": R0*ok}
    b = lambda v: np.bincount(di, v, ND); o = {}
    for n, w in W.items(): o[n] = np.stack([b((w != 0)*1.), b(w*y), b(w*w*y*y)]+[b(w*e) for e in B]+[b(w*w*y*e) for e in B]+[b(w*w*e*e) for e in B])
    c8 = [n for n in N60 if "20%" in n]; assert len(c8) == 8; o["cells"] = np.stack([np.stack([b((sig[n]*ok != 0)*1.), b(sig[n]*y), b((sig[n] != 0)*y*y)]+[b(sig[n]*ok*e) for e in B]) for n in c8])
    v = np.bincount(di, np.where(ok, np.log(np.where(u > 0, u, 1)), 0.), ND)/np.maximum(np.bincount(di, ok*1., ND), 1); q = np.abs(R0) >= np.quantile(np.abs(R0[ok]), .95); q &= ok
    g5 = [float((np.sign(R0[q])*(y[q]+x*B[0][q])).mean()/np.sqrt(((y[q]+x*B[0][q])**2).mean())) for x in (0., .05, .09, .12)]
    np.savez(os.path.join(out, f"j{kind}_{seed}.npz"), lv=v, year=keep.astype("datetime64[D]").astype("datetime64[Y]").astype(int), g5=g5, **o); print(f"world {kind} seed {seed} days {ND} saved-rule trades {int(o['saved'][0].sum())} all {int(o['all'][0].sum())} cell N {o['cells'][:, 0].sum(1).astype(int).tolist()} known-state g at r 0/.05/.09/.12 {np.round(g5, 3).tolist()} {time.time()-t0:.0f}s", flush=True)
_r = Z.regions
def regions(t, P, dec, V, rng):
    p = np.log(P[3]); k = np.maximum(np.searchsorted(t, dec)-1, 9000); q = _r(t, P, dec, V, rng); x = (p[k]-p[k-60])/(V*60**.5); x = np.where(np.isfinite(x), x, 0.); q["X60"] = np.clip(x/x.std(), -4, 4); return q
Z.regions = regions
if __name__ == "__main__":
    o = os.path.join(Z.HERE, "jday"); os.makedirs(o, exist_ok=True)
    for s in range(int(sys.argv[2]), int(sys.argv[3])+1): run(int(sys.argv[1]), s, o)
