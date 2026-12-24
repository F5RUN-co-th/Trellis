# audit 2 part 2 (2026-12-24) · written by the Engineer reviewer, code separate from the project · rebuilds the hourly dataset from M1
# -*- coding: utf-8 -*-
"""audit2b step 1: rebuild the 17 gold features, 11 prior-day features and long/short outcome from raw M1. Imports nothing from the project.
usage: a1_rebuild.py <m1_dir> <out.npz> <s0> <s1> <s2>   (reads years 2011-2020 only; 2011 = warm-up)"""
import sys, time
import numpy as np
t0 = time.time(); M1, OUT, SH = sys.argv[1], sys.argv[2], sys.argv[3:]
V17 = ["ret5", "ret15", "ret60", "ret240", "posrange", "dist_pdh", "dist_pdl", "vol30", "slope60", "trigpress", "ntrig30", "clv", "clv5", "upwick", "dnwick", "body", "pos_x_slope"]
V11 = ["pd_ret", "pd_pos", "pd_range", "ret5d", "ret20d", "gap", "open_ret", "open_range", "open_pos", "o_dist_pdh", "o_dist_pdl"]
T, B = [], []
for y in range(2011, 2021):
    for s in open(f"{M1}/XAUUSD_M1_{y}.csv", encoding="utf-8"):
        p = s.split("\t"); d = p[0]; T.append((d, int(p[1][:2]) * 60 + int(p[1][3:5]))); B.append((float(p[2]), float(p[3]), float(p[4]), float(p[5]), float(p[8])))
dd = {}; day = np.empty(len(T), np.int64); mod = np.empty(len(T), np.int64)
for i, (d, m) in enumerate(T):
    if d not in dd: dd[d] = int(np.datetime64(d.replace(".", "-"), "D").astype(np.int64))
    day[i] = dd[d]; mod[i] = m
O, H, L, C, S = np.array(B).T; S = S * .01; ab = day * 1440 + mod
print("bars", len(ab), "strictly increasing", bool((np.diff(ab) > 0).all()), "sec", round(time.time() - t0)); assert (np.diff(ab) > 0).all()
cut = np.flatnonzero(np.r_[True, np.diff(day) != 0, True]); days = day[cut[:-1]]; nd = len(days)
rngs = np.array([H[a:b].max() - L[a:b].min() for a, b in zip(cut[:-1], cut[1:])]); dh = np.array([H[a:b].max() for a, b in zip(cut[:-1], cut[1:])]); dl = np.array([L[a:b].min() for a, b in zip(cut[:-1], cut[1:])])
ses = []                                                     # sessions without the hour-0 bars: open, high, low, close, count
for a, b in zip(cut[:-1], cut[1:]):
    k = a + int((mod[a:b] < 60).sum()); ses.append((O[k], H[k:b].max(), L[k:b].min(), C[b - 1], b - k, k < b) if k < b else (np.nan,) * 4 + (0, False))
sidx = [j for j, s in enumerate(ses) if s[5]]; spos = {j: i for i, j in enumerate(sidx)}; SS = np.array([ses[j][:5] for j in sidx])


def trade(q0, end, eod, R, side):
    """vectorised: stop in force at a bar depends only on closes up to the previous bar"""
    e = C[q0] + S[q0] + .02 if side > 0 else C[q0] - .02
    a, b = q0 + 1, end; n = b - a
    if n <= 0: return ((C[end - 1] - e) if side > 0 else (e - C[end - 1] - S[end - 1])), True
    z = np.flatnonzero(mod[a:b] >= eod); lim = int(z[0]) if len(z) else n
    c = side * C[a:a + lim]; se = side * e
    best = np.maximum.accumulate(np.r_[se, c])[:-1] if lim else np.empty(0)
    lev = np.where(best - se >= R, np.maximum(best - .75 * R, se - R), se - R)
    ext = L[a:a + lim] if side > 0 else -H[a:a + lim]
    hit = np.flatnonzero(ext <= lev)
    if len(hit):
        k = int(hit[0]); st = lev[k]; px = min(st, side * O[a + k]) - .03
        return (px - se if side > 0 else px - S[a + k] - se), False
    if len(z): x = a + lim; return ((C[x] - e) if side > 0 else (e - C[x] - S[x])), False
    x = end - 1; return ((C[x] - e) if side > 0 else (e - C[x] - S[x])), True


def frac(x, lo, hi): return (x - lo) / (hi - lo) if hi > lo else .5


X, E, P, RR, DT, CL = [], [], [], [], [], []
for j in range(14, nd):
    if str(np.datetime64(int(days[j]), "D")) < "2012": continue
    R = rngs[j - 14:j].mean(); a0, b0 = cut[j], cut[j + 1]; q = np.arange(a0, b0)[(mod[a0:b0] >= 60) & (mod[a0:b0] < 1320)]
    if len(q) < 30 or not R > 0: continue
    fri = (days[j] + 4) % 7 == 5; eod = 1200 if fri else 1380; h, l, c, o, m = H[q], L[q], C[q], O[q], mod[q]; up, dn = dh[j - 1], dl[j - 1]
    U = np.zeros(len(q), bool); W = np.zeros(len(q), bool); bu = np.array([i >= 60 and c[i] > h[i - 60:i].max() for i in range(len(q))]); bd = np.array([i >= 60 and c[i] < l[i - 60:i].min() for i in range(len(q))])
    for i in range(1, len(q)): U[i] = (bu[i] and not bu[i - 1]) or (c[i] > up and not c[i - 1] > up); W[i] = (bd[i] and not bd[i - 1]) or (c[i] < dn and not c[i - 1] < dn)
    x = np.full((16, 17), np.nan); e = np.full((4, 11), np.nan); pay = np.full((20, 2), np.nan); cl = np.zeros(20, bool); s = spos.get(j)
    w = np.maximum(h - l, 1e-9)
    for n, hr in enumerate(range(2, 22)):
        if fri and hr > 18: continue
        a = int((m < hr * 60).sum()) - 1
        if a < (30 if hr < 6 else 240) or m[a] < hr * 60 - 5: continue
        if hr < 6:
            if s is None or s < 21 or SS[s - 1, 4] < 600: continue
            po, ph, pl, pc, _ = SS[s - 1]; hi, lo = h[:a + 1].max(), l[:a + 1].min(); op = SS[s, 0]
            e[n] = [(pc - po) / R, frac(pc, pl, ph), (ph - pl) / R, (pc - SS[s - 6, 3]) / R, (pc - SS[s - 21, 3]) / R, (op - pc) / R, (c[a] - op) / R, (hi - lo) / R, frac(c[a], lo, hi), (c[a] - ph) / R, (c[a] - pl) / R]
        else:
            hi, lo = h[:a + 1].max(), l[:a + 1].min(); pos = frac(c[a], lo, hi); sl = (c[a] - np.mean(c[a - 60:a + 1])) / R; v = slice(a - 5, a + 1); u3, d3 = int(U[a - 30:a].sum()), int(W[a - 30:a].sum())
            x[n - 4] = [(c[a] - c[a - 5]) / R, (c[a] - c[a - 15]) / R, (c[a] - c[a - 60]) / R, (c[a] - c[a - 240]) / R, pos, (c[a] - up) / R, (c[a] - dn) / R, (h[a - 30:a + 1].max() - l[a - 30:a + 1].min()) / R, sl, u3 - d3, u3 + d3,
                        (2 * c[a] - h[a] - l[a]) / w[a], np.mean((2 * c[v] - h[v] - l[v]) / w[v]), (h[a] - max(o[a], c[a])) / w[a], (min(o[a], c[a]) - l[a]) / w[a], abs(c[a] - o[a]) / w[a], pos * sl]
        r1, r2 = trade(int(q[a]), b0, eod, R, 1), trade(int(q[a]), b0, eod, R, -1); pay[n] = r1[0], r2[0]; cl[n] = r1[1] or r2[1]
    X.append(x); E.append(e); P.append(pay); RR.append(R); DT.append(str(np.datetime64(int(days[j]), "D"))); CL.append(cl)
X, E, P, RR, DT, CL = map(np.array, (X, E, P, RR, DT, CL)); np.savez(OUT, X=X, E=E, P=P, R=RR, dts=DT, C=CL); print("rebuilt", X.shape, "events all", int(np.isfinite(P[..., 0]).sum()), "06-21", int(np.isfinite(P[:, 4:, 0]).sum()), "sec", round(time.time() - t0))
z = [np.load(f) for f in SH]; dt = np.concatenate([k["dts"] for k in z]); od = np.argsort(dt); g = lambda n: np.concatenate([k[n] for k in z])[od]; dt = dt[od]
same = np.array_equal(dt, DT); print("days npz", len(dt), "mine", len(DT), "identical day list", same, "only npz", sorted(set(dt) - set(DT))[:5], "only mine", sorted(set(DT) - set(dt))[:5]); assert same


def cmp(n, A, Bz):
    fa, fb = np.isfinite(A), np.isfinite(Bz); k = fa & fb; df = np.abs(A[k] - Bz[k]); bad = np.zeros(A.shape, bool); bad[k] = df > 1e-9; bad |= fa != fb
    print(f"{n:12s} both {k.sum():6d} | equal(1e-9) {(df <= 1e-9).sum():6d} | differ {(df > 1e-9).sum()} | gap mismatch {(fa != fb).sum()} | max diff {df.max():.2e} | days with any mismatch {bad.reshape(len(A), -1).any(1).sum()}")
NX, NE, NP, NC = g("X"), g("E"), g("P"), g("C")
cmp("R", RR, g("R"))
for i, n in enumerate(V17): cmp(n, X[:, :, i], NX[:, :, i])
for i, n in enumerate(V11): cmp("02-05 " + n, E[:, :, i], NE[:, :, i])
cmp("long 06-21", P[:, 4:, 0], NP[:, 4:, 0]); cmp("short 06-21", P[:, 4:, 1], NP[:, 4:, 1]); cmp("long 02-05", P[:, :4, 0], NP[:, :4, 0]); cmp("short 02-05", P[:, :4, 1], NP[:, :4, 1]); print("closed-at-last-bar flag differs", int((CL != NC).sum()), "count", int(CL.sum()), int(NC.sum())); print("sec", round(time.time() - t0))
