# -*- coding: utf-8 -*-
"""ex - independent recomputation of the LG-1 result (outcome already opened). Nothing is imported from the project. usage: ex.py <result.txt> <ag.npz> <M1 csv ...>"""
import sys, re, numpy as np
from scipy.special import ndtri
sys.stdout.reconfigure(encoding="utf-8"); res, ag, files = sys.argv[1], sys.argv[2], sys.argv[3:]
bars, spr, o = {}, {}, []
for f in files:
    for x in open(f, encoding="utf-8"): x = x.rstrip("\n").split("\t"); t = int(np.datetime64(x[0].replace(".", "-") + "T" + x[1][:5], "m").astype(np.int64)); bars[t] = np.log(float(x[5])); spr[t] = float(x[8]) * .01; o.append((t, float(x[3]), float(x[4])))
a = np.load(ag); sil = dict(zip(a["XAGUSD_t"].tolist(), a["XAGUSD_p"].tolist())); o = np.array(o); u, i, c = np.unique((o[:, 0] // 1440).astype(int), return_index=True, return_counts=True); w = np.log(np.maximum.reduceat(o[:, 1], i) / np.minimum.reduceat(o[:, 2], i)); k = c >= 600; day, w = u[k], w[k]; R = np.array([np.median(w[j - 14:j]) for j in range(14, len(w))]); day = day[14:]; n = len(day)
def last(b, t):
    for j in range(6):
        if t - j in b: return b[t - j]
    return np.nan
X = np.full((n, 60, 11), np.nan); Y = np.full((n, 60, 3, 3), np.nan); C = np.full((n, 60), np.nan)
for q in range(n):
    m0 = int(day[q]) * 1440; base = next((bars[m0 + j] for j in range(60, 126) if m0 + j in bars), np.nan)
    for s in range(60):
        t = m0 + 360 + 15 * s
        for g in range(3):
            if t + g in bars: Y[q, s, :, g] = [(last(bars, t + g + m) - bars[t + g]) / R[q] for m in (15, 30, 60)]
        if t in bars: C[q, s] = (spr[t] + .02) / np.exp(bars[t]) / R[q]
        if t - 1 in bars and t - 1 in sil:
            g, v = bars[t - 1], sil[t - 1]; x = [g - last(bars, t - 1 - j) for j in (1, 3, 5, 10, 15, 30, 60, 120)] + [g - base] + [v - last(sil, t - 1 - j) for j in (5, 15)]
            if np.isfinite(x).all(): X[q, s] = x
def rank(X, d):
    U = np.full(X.shape, np.nan)
    for q in range(60, n):
        h, v = X[max(0, q - 250):q], X[q]; kk = np.isfinite(h).sum(0); ok = np.isfinite(v) & (kk >= 60)
        with np.errstate(invalid="ignore"): p = ((h < v).sum(0) + .5 * (h == v).sum(0) + .5) / (kk + 1)
        U[q][ok] = p[ok]
    return U
Q = np.nan_to_num(ndtri(rank(X, 0))); WIN = (slice(0, 24), slice(24, 44), slice(44, 60)); A = np.zeros((n, 60, 2))
for q in range(61, n):
    for s in WIN:
        P = Q[max(0, q - 250):q, s].reshape(-1, 11); P = P[(P[:, 9:] != 0).any(1)]; v = Q[q, s]; g = v[:, 9:] != 0
        if ((Q[max(0, q - 250):q, s][:, :, 9:] != 0).any((1, 2))).sum() < 60 or not g.any(): continue
        b = np.linalg.lstsq(np.c_[np.ones(len(P)), P[:, :9]], P[:, 9:], rcond=None)[0]; A[q, s] = np.where(g, v[:, 9:] - np.c_[np.ones(len(v)), v[:, :9]] @ b, 0)
B = np.nan_to_num(rank(np.where(A != 0, np.abs(A), np.nan), 0)) > .9 + 1e-9
yr = (day.astype("M8[D]").astype("M8[Y]").astype(int) + 1970); L = [l for l in open(res, encoding="utf-8") if ": corr" in l]; T, S, T2, D2, NN = [], [], [], [], []; bad = 0.; cells = [(kk, m, z) for kk in range(2) for m in range(3) for z in range(3)]
def cell(kk, m, z, g=0): s = WIN[z]; x, y = A[:, s, kk], Y[:, s, m, g]; e = (x != 0) & np.isfinite(y); return s, e, np.where(e, x, 0), np.where(e, y, 0)
for kk, m, z in cells:
    s, e, x, y = cell(kk, m, z); T.append((x * y).sum(1)); S.append(np.sqrt((x ** 2).sum() * (y ** 2).sum())); b = B[:, s, kk] & e & np.isfinite(C[:, s]); T2.append((np.sign(x) * y * b).sum(1)); NN.append((int(b.sum()), C[:, s][b].mean(), int(e.sum())))
T, T2 = np.stack(T, 1), np.stack(T2, 1); t = T.sum(0) / np.sqrt((T ** 2).sum(0)); r = T.sum(0) / S; se = np.sqrt((T ** 2).sum(0)) / S
def null(T, seed, N=200000):
    g = np.random.default_rng(seed); d = np.sqrt((T ** 2).sum(0)); return np.concatenate([np.abs((g.integers(0, 2, (2000, len(T))) * 2. - 1) @ T / d).max(1) for _ in range(N // 2000)])
for sd in (88101, 88102, 88103): W = null(T, sd); W2 = null(T2, sd + 50); print("seed", sd, "max|t|", round(np.abs(t).max(), 4), "cell", int(np.abs(t).argmax()), "cut", round(np.quantile(W, .95), 3), "p", round((1 + (W >= np.abs(t).max() - 1e-12).sum()) / (len(W) + 1), 5), "| table cut", round(np.quantile(W2, .95), 3), "max table t", round(np.abs(T2.sum(0) / np.sqrt((T2 ** 2).sum(0))).max(), 3), "p", round((W2 >= np.abs(T2.sum(0) / np.sqrt((T2 ** 2).sum(0))).max()).mean(), 3), flush=True)
c, c2 = np.quantile(W, .95), np.quantile(W2, .95); mism = []; Uu = []
for i, l in enumerate(L):
    f = lambda pat: float(re.search(pat, l).group(1)); nb, cost, ne = NN[i]; mean = T2[:, i].sum() / nb; half = c2 * np.sqrt((T2[:, i] ** 2).sum()) / nb; ys = sum(np.sign(T[yr == v, i].sum()) == np.sign(t[i]) for v in range(2012, 2021)); own = [r[i], t[i], se[i], abs(r[i]) + 1.96 * se[i], abs(r[i]) + c * se[i], ys, nb, mean, half, cost]; txt = [f(r"corr ([-+\d.]+)"), f(r"· t ([-+\d.]+)"), f(r"· se ([\d.]+)"), f(r"รายช่อง ([\d.]+)"), f(r"พร้อมกัน ([\d.]+)"), f(r"ตรง (\d)/9"), f(r"แรงสุด (\d+)"), f(r": ([-+][\d.]+) ±"), f(r"± ([\d.]+)"), f(r"ต้นทุน ([\d.]+)")]; mism.append(np.abs(np.array(own) - txt)); Uu.append([abs(mean) + half, cost, abs(r[i]) + c * se[i], abs(r[i]) + 1.96 * se[i], ne])
print("rows", len(L), "largest differences: corr, t, se, bound1, bound18, years, n10, mean, half, cost\n", np.max(mism, 0).round(5)); U = np.array(Uu)
print("largest |mean|+half", U[:, 0].min().round(4), U[:, 0].max().round(4), "ratio to cost max", (U[:, 0] / U[:, 1]).max().round(3), "| simultaneous bound", U[:, 2].min().round(4), U[:, 2].max().round(4), "| single bound", U[:, 3].min().round(4), U[:, 3].max().round(4), "| events", U[:, 4].min(), U[:, 4].max(), "| corr sign plus", int((r > 0).sum()), "of 18 | corr range", r.min().round(4), r.max().round(4))
s112 = np.random.default_rng(99112).integers(0, 2, n) * 2. - 1; tf = (T * s112[:, None]).sum(0) / np.sqrt((T ** 2).sum(0)); print("rehearsal reproduced: max|t|", np.abs(tf).max().round(4), "cell", int(np.abs(tf).argmax()))
g = np.random.default_rng(5); d = np.sqrt((T ** 2).sum(0)); F = np.concatenate([(g.integers(0, 2, (2000, n)) * 2. - 1) @ T / d for _ in range(50)]); print("chance of at least", int((t > 0).sum()), "cells on one side after flips", round(float(np.mean(np.maximum((F > 0).sum(1), (F < 0).sum(1)) >= max((t > 0).sum(), (t < 0).sum()))), 3), "| mean t real", t.mean().round(3), "two-sided p of mean t", round(float(np.mean(np.abs(F.mean(1)) >= abs(t.mean()))), 3))
