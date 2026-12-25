# JT-1 round 2 probe B: own implementation of the sensitivity rows; whole-day flipped payoffs only
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import jt1_joint as J, numpy as np
D = J.D; X, (y, live, Z, Q) = J.data(sys.argv[2:]); g = np.random.default_rng(99102); n = len(y); y = y * (g.integers(0, 2, (n, 1)) * 2. - 1); s0 = np.sqrt((y[live] ** 2).mean()); c = [J.day(q, y) for q in Q]; H = [np.linalg.cholesky(np.linalg.inv(x.T @ x)) for x in c]; NM = D.NAMES; hr = np.array(D.DAY); mid = ((hr >= 12) & (hr <= 16))[None]
fl = lambda b: g.integers(0, 2, (b, n)) * 2. - 1; st = lambda F: np.stack([((F @ x @ h) ** 2).sum(1) for x, h in zip(c, H)], 1)
T = np.sort(np.concatenate([st(fl(1000)) for _ in range(40)]), 0); pv = lambda q: np.stack([1 - np.searchsorted(T[:, i], q[:, i]) / len(T) for i in (0, 1)], 1); cut = np.quantile(np.concatenate([pv(st(fl(1000))).min(1) for _ in range(40)]), .05); print("cut", cut, flush=True)
def rate(v, r, B):
    v = np.where(live, v, 0); v = v / np.sqrt((v[live] ** 2).mean()) * r * s0; a = [J.day(q, v) for q in Q]; p = pv(np.array([[J.quad(s * x + e) for x, e in zip(c, a)] for s in (g.integers(0, 2, (n, 1)) * 2. - 1 for _ in range(B))])); return (*(p <= .05).mean(0), (p.min(1) <= cut).mean())
def show(t, v, r, B=600): print(f"{t} corr {r}: " + " ".join(f"{q:.3f}" for q in rate(v, r, B)), flush=True)
z = lambda k: Z[..., NM.index(k)]
print("== single variables at .03 (single pair adj)")
for k in NM: show(k, z(k), .03, 400)
print("== shapes of ONE other variable, corr .06: does the pair set respond?")
for k in ("ret60", "ret240", "vol30", "dist_pdl", "clv"):
    for t, f in (("sign", np.sign), ("cubic", lambda x: x ** 3), ("extreme", lambda x: x * (abs(x) > 1.28))): show(f"{k} {t}", f(z(k)), .06, 300)
print("== each of the 152 residual pairs alone, corr .04 of the residual score, B=100 (pair, adj)")
P = np.array([rate(Q[1][..., j], .04, 100)[1:] for j in range(Q[1].shape[2])]); o = np.argsort(P[:, 1]); print("quantiles adj", np.quantile(P[:, 1], [0, .05, .1, .25, .5, .75]).round(2), "share adj<.8", (P[:, 1] < .8).mean().round(3)); print("lowest", [(NM[J.PAIR[i][0]], NM[J.PAIR[i][1]], float(P[i, 1].round(2))) for i in o[:20]], flush=True)
print("== each of 16 residual singles alone, corr .03 of the residual score")
print([(k, float(np.round(rate(Q[0][..., j], .03, 200)[2], 2))) for j, k in enumerate([q for q in NM if q != "posrange"])])
