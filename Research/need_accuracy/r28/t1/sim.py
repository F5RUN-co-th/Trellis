"""synthetic worlds only (no real price). usage: sim.py <seed> <kind: null|trend|fade> <days>
Runs the IN-1 indicator cells and the 96 MA-1 condition cells on made-up M1 prices.
Saves per cell: names, N, S, day-sum matrix U (each column / its root sum of squares), and sens[k] = change in g per unit of drift basis k."""
import os, sys, time
import numpy as np
B = "/home/dev-ai/trellis-test/probe_r28/t1/code"; sys.path[:0] = [B + "/Scripts", B + "/Research/need_accuracy"]
import in1_path as Q, r11_cells as R
from in1_ind import signals
from scipy.signal import lfilter
seed, kind, days = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]); rng = np.random.default_rng(70000 + seed); T0 = time.time()
n = 1380
# volatility: persistent daily part (sd of ln about 0.40), hour-of-day shape (assumed), fat tails (student 5)
a = np.zeros(days); e = rng.normal(0, 1, days)
for i in range(1, days): a[i] = .97 * a[i - 1] + e[i] * .35 * (1 - .97 ** 2) ** .5
hour = np.array([.6, .7, .7, .75, .7, .65, .7, .9, 1.1, 1.15, 1.1, 1.0, 1.05, 1.2, 1.6, 1.7, 1.6, 1.35, 1.1, .85, .75, .7, .6]); hour = hour / np.sqrt((hour ** 2).mean())
sig = (np.exp(a)[:, None] * np.repeat(hour, 60)[None]).ravel() * 2.4e-4
x = sig * rng.standard_t(5, days * n) / np.sqrt(5 / 3)
C = 0.
if kind != "null":  # exact feedback: drift = C * EMA(past standardised returns), one half-life
    z = x / sig; hl, c = (30., -.001) if kind == "fade" else (600., .0002); al = 1 - .5 ** (1 / hl); z = lfilter([1, -(1 - al)], [1, -(1 - al) - c], z); x = z * sig; C = c
wd = np.array([d for d in range(15340, 15340 + 2 * days) if (d + 3) % 7 < 5][:days]); t = (wd[:, None] * 1440 + 60 + np.arange(n)).ravel()
q = np.log(1500) + np.cumsum(x); o = np.exp(np.r_[np.log(1500), q[:-1]]); cl = np.exp(q); w1, w2 = np.abs(rng.normal(0, .5, (2, len(x)))) * sig
P = np.stack([o, np.maximum(o, cl) * (1 + w1), np.minimum(o, cl) * (1 - w2), cl, np.maximum(1, rng.poisson(60 * sig / 2.4e-4 * np.exp(rng.normal(0, .3, len(x))))).astype(float)])
# drift bases: per-minute drift = sigma * standardised past return in a lag band (nonoverlapping bands)
EDGE = [0, 5, 15, 30, 60, 120, 240, 480, 1380, 1380 * 3, 1380 * 10]; z = x / sig; cs = np.cumsum(np.r_[0., z]); idx = np.arange(len(x)); G = []
for lo, hi in zip(EDGE[:-1], EDGE[1:]):  # known before minute i
    f = (cs[np.maximum(idx - lo, 0)] - cs[np.maximum(idx - hi, 0)]) / np.sqrt(hi - lo); G.append(np.r_[0., np.cumsum(f * sig)])
G.append(np.r_[0., np.cumsum(sig)])      # constant upward drift
G = np.array(G); K = len(G); dy = np.unique(t // 1440); names, N, S, U, H = [], [], [], [], []
def cells(end, sg_, hold, tag):
    a_, z_, r = Q.fills(t, P[0], end, hold); ok = np.isfinite(r); ia, iz = np.searchsorted(t, a_), np.minimum(np.searchsorted(t, z_), len(t) - 1); Y = np.where(ok, G[:, iz] - G[:, ia], 0.); dd = np.searchsorted(dy, a_ // 1440).clip(0, len(dy) - 1)
    for nm, s in sg_:
        k = Q.take(a_, z_, ok & (s != 0)); m = int(k.sum())
        if m < 50: continue
        g = np.sign(s[k]) * r[k]; sw = np.sqrt((r[k] ** 2).mean()); D = np.bincount(dd[k], g, len(dy)); names.append(f"{nm} {tag}ถือ {hold}"); N.append(m); S.append(sw); U.append((D / np.sqrt((D ** 2).sum())).astype(np.float32)); H.append((Y[:, k] @ np.sign(s[k])) / m / sw)
for m in Q.TFS:
    end, bo, bh, bl, bc, bv = Q.bars(t, P, m); s = signals(bo, bh, bl, bc, bv, end)
    # same start rule as in1_path: first L bars have no lag vector
    good = np.arange(len(end)) > Q.L; L_ = [("ค " + a, np.where(good, b, 0).astype(np.int8)) for a, b in s.items()]; del s
    for hold in Q.HOLDS: cells(end, L_, hold, f"M{m} ")
    print(m, len(names), round(time.time() - T0), flush=True)
k1 = len(names); dec, sg2, _ = R.signals(t, P)
for hold in R.HOLDS: cells(dec, [(a, np.nan_to_num(b)) for a, b in sg2.items()], hold, "")
# strength of drift bases themselves: rms of basis over holds, for the ceiling calculation
np.savez(f"w_{kind}_{seed}.npz", names=np.array(names), N=np.array(N), S=np.array(S), U=np.array(U), H=np.array(H), k1=k1, C=C, EDGE=np.array(EDGE)); print("done", len(names), k1, round(time.time() - T0))
