#!/usr/bin/env python3
"""t3 j_fit.py - power, false alarms and size reading for J (criteria: j_criteria.md). usage: j_fit.py"""
import glob, os
import numpy as np
from scipy.fft import rfft, irfft, next_fast_len
HERE = os.path.dirname(os.path.abspath(__file__)); HS = (2, 5, 10, 20, 40, 60); LAG = 250; ND = 2313; NF = next_fast_len(ND+LAG+1); Z3 = 3.45
rho = {h: 1-2*np.log(2)/h if h > 2 else 1-2*.5*np.log(2) for h in HS}; W = np.array([[rho[h]**l for l in range(1, LAG+1)] for h in HS]); CNT = ND-np.arange(1, LAG+1)
def load(k, lo, hi): return [dict(np.load(f)) for f in sorted(glob.glob(os.path.join(HERE, "jday", f"j{k}_*.npz"))) if lo <= int(f[:-4].split("_")[-1]) <= hi]
def proj(f, name, adj):
    n, _, q = f[name][:3]; yr = f["year"]; A = [(yr == y)*1. for y in np.unique(yr)]
    if adj: v = .5*np.log(np.maximum(q, 1e-30)/np.maximum(n, 1)); v = np.where(n > 5, v, np.median(v)); v = np.clip((v-v.mean())/v.std(), -4, 4); A += [v, v*v]
    return np.linalg.qr(np.stack(A, 1))[0]
def xday(f, name, fl, c):
    """fl draws x days signs, c = {effect index: draws x days slope} -> self-scaled day profit"""
    S = f[name]; num = fl*S[1]; den = np.broadcast_to(S[2], fl.shape).copy()
    for e, s in c.items(): num = num+s*S[3+e]; den = den+2*fl*s*S[6+e]+s*s*S[9+e]
    return np.where(S[0] > 5, num/np.sqrt(np.maximum(den, 1e-30)), 0.)
def stat(x, Qm):
    x = x-(x@Qm)@Qm.T; x = x/x.std(1, keepdims=True)*1.; F = rfft(x, NF); R = irfft(F*np.conj(F), NF)[:, 1:LAG+1]; return R@W.T/np.sqrt((W**2*CNT).sum(1))
def rawR(x, Qm): x = x-(x@Qm)@Qm.T; F = rfft(x, NF); return irfft(F*np.conj(F), NF)[:, 1:LAG+1]
def size(x, Qm):                                                                                                         # shared day effect squared, per assumed H
    return rawR(x, Qm)@W.T/((W*W*CNT).sum(1))
def vstat(f, fl, c):
    C = f["cells"]; v = []
    for k in C:
        N = k[0].sum(); D = fl*k[1]+sum(s*k[3+e] for e, s in c.items()); S = np.sqrt((k[2].sum()+sum((s*s*f["_e2"][e]*k[0]).sum(1) for e, s in c.items()))/N); g = D.sum(1)/N/S; h = Z3*np.sqrt((D**2).sum(1))/N/S; w = np.round(g+h, 3)-np.round(g-h, 3); v.append(N*(w/2/Z3)**2)
    return np.mean(v, 0)
def states(rng, n, h): return np.where(np.cumsum(rng.random((n, ND)) < np.log(2)/h, 1) % 2, 1., -1.)*np.where(rng.random((n, 1)) < .5, 1, -1)
class Lab:
    def __init__(s, files):
        s.f = files
        for f in files: f["_e2"] = [np.divide(f["all"][9+e], np.maximum(f["all"][0], 1)) for e in range(3)]; f["_p"] = {(n, a): proj(f, n, a) for n in ("saved", "all", "size") for a in (0, 1)}
    def draw(s, make, rng, n=40):
        out = {k: [] for k in ("saved1", "saved0", "all1", "size1", "V", "d2")}
        for f in s.f:
            fl = rng.integers(0, 2, (n, ND))*2.-1; c = make(f, rng, n)
            for m, a in (("saved", 1), ("saved", 0), ("all", 1), ("size", 1)):
                x = xday(f, m, fl, c); out[m+str(a)].append(stat(x, f["_p"][m, a]))
                if m == "saved" and a: out["d2"].append(size(x, f["_p"][m, a]))
            out["V"].append(vstat(f, fl, c))
        return {k: np.concatenate(v) for k, v in out.items()}
J = lambda r, h: (lambda f, rng, n: {0: r*states(rng, n, h)} if r else {})
def vz(f): v = f["lv"]; return np.clip((v-v.mean())/v.std(), -3, 3)
def smooth(kind):
    def m(f, rng, n):
        t = np.arange(ND)/ND
        return {0: np.tile(-.06*(1-t) if kind == "lin" else .04*np.sin(2*np.pi*(t*9/2)+rng.random()*6.28), (n, 1))}
    return m
def yearly(s): return lambda f, rng, n: {0: rng.normal(0, s, (n, 12))[:, f["year"]-f["year"][0]]}
CONF = {"constant -0.02": lambda f, r, n: {0: np.full((n, ND), -.02)}, "constant -0.05": lambda f, r, n: {0: np.full((n, ND), -.05)}, "constant -0.09": lambda f, r, n: {0: np.full((n, ND), -.09)}, "5-min fade -0.05": lambda f, r, n: {1: np.full((n, ND), -.05)},
        "new level each year sd 0.03": yearly(.03), "new level each year sd 0.06": yearly(.06), "fade fading -0.06 to 0": smooth("lin"), "slow wave 2 years +-0.04": smooth("sin"),
        "slope x day volatility 0.03": lambda f, r, n: {0: np.tile(.03*vz(f), (n, 1))}, "slope x day volatility 0.06": lambda f, r, n: {0: np.tile(.06*vz(f), (n, 1))}, "fade -0.06 on quiet days only": lambda f, r, n: {0: np.tile(-.06*(vz(f) < 0), (n, 1))}, "move x last-hour volatility 0.05": lambda f, r, n: {2: np.full((n, ND), .05)}}
rng = np.random.default_rng(2814); cal = Lab(load(1, 101, 112)); assert len(cal.f) == 12; z0 = cal.draw(J(0, 5), rng, 400); MU = {}; CR = {}
for k in ("saved1", "saved0", "all1", "size1"): MU[k] = (z0[k].mean(0), z0[k].std(0)); CR[k] = np.quantile(((z0[k]-MU[k][0])/MU[k][1]).max(1), .95)
CR["V"] = np.quantile(z0["V"], .95); print(f"critical values (world 1 calibration, {len(z0['V'])} draws): " + " ".join(f"{k} {v:.3f}" for k, v in CR.items()) + f" | V no-signal mean {z0['V'].mean():.4f} sd {z0['V'].std():.4f}")
B0 = z0["d2"].mean(0); unit = np.mean([(f["saved"][3]/np.sqrt(np.maximum(f["saved"][2], 1e-30)))[f["saved"][0] > 5].mean() for f in cal.f]); un2 = np.mean([((f["saved"][3]/np.sqrt(np.maximum(f["saved"][2], 1e-30)))[f["saved"][0] > 5]**2).mean() for f in cal.f])
def ev(o):
    r = {}; 
    for k in ("saved1", "saved0", "all1", "size1"): r[k] = ((o[k]-MU[k][0])/MU[k][1]).max(1) > CR[k]
    r["V"] = o["V"] > CR["V"]; i = ((o["saved1"]-MU["saved1"][0])/MU["saved1"][1]).argmax(1); r["rh"] = np.sqrt(np.maximum(o["d2"]-B0, 0)/un2)[np.arange(len(i)), i]; return r
print(f"unit response of a day {unit:.2f} (self-scaled day profit per r = 1)")
tests = {f"world {k}": Lab(load(k, 201, 208)) for k in (1, 2, 3)}; tests["world 4"] = Lab(load(4, 201, 208)); assert all(len(x.f) == 8 for x in tests.values())
# permutation inside years against the calibration critical value
f = tests["world 2"].f[0]; P = f["_p"]["saved", 1]; ag = []
for q in range(200):
    r0 = 0 if q < 100 else .02; x = xday(f, "saved", rng.integers(0, 2, (1, ND))*2.-1, J(r0, 10)(f, rng, 1)); x = x-(x@P)@P.T; o = ((stat(x, P)-MU["saved1"][0])/MU["saved1"][1]).max(); idx = np.stack([np.concatenate([rng.permutation(np.flatnonzero(f["year"] == y)) for y in np.unique(f["year"])]) for _ in range(200)]); s = ((stat(x[0][idx], P)-MU["saved1"][0])/MU["saved1"][1]).max(1); ag.append(((1+(s >= o).sum())/201 <= .05, o > CR["saved1"], r0))
ag = np.array(ag); print(f"permutation p <= 0.05 against calibration rule: agree {np.mean(ag[:, 0] == ag[:, 1]):.3f}; no signal: permutation {ag[:100, 0].mean():.2f} calibration {ag[:100, 1].mean():.2f}")
print("\nFALSE ALARMS (no flipping slope) | saved rule adjusted | plain | all decisions | size weighted | V (printed output)")
for w, L in tests.items():
    for n, m in [("no signal", J(0, 5))]+list(CONF.items()): e = ev(L.draw(m, rng)); print(f"{w} | {n} | " + " | ".join(f"{e[k].mean():.3f}" for k in ("saved1", "saved0", "all1", "size1", "V")))
print("\nPOWER | world | H | r | saved adjusted | plain | all | size weighted | V | r_hat median [5%, 95%] | P(r_hat >= 0.09)")
for w in ("world 1", "world 2", "world 3"):
    for h in HS:
        for r in (.03, .05, .07, .09, .12): e = ev(tests[w].draw(J(r, h), rng)); q = np.quantile(e["rh"], (.05, .5, .95)); print(f"{w} | {h} | {r:.2f} | " + " | ".join(f"{e[k].mean():.3f}" for k in ("saved1", "saved0", "all1", "size1", "V")) + f" | {q[1]:.3f} [{q[0]:.3f}, {q[2]:.3f}] | {(e['rh'] >= .09).mean():.3f}", flush=True)
print("\nknown-state g of the 5% strongest rows at r 0 / 0.05 / 0.09 / 0.12:", {w: np.round(np.mean([f["g5"] for f in L.f], 0), 3).tolist() for w, L in tests.items()})
