# -*- coding: utf-8 -*-
"""fx - independent recomputation of the FL-1 result and post-hoc rival explanations. Nothing imported from the project. usage: fx.py <result.txt> <fx.npz> <ag.npz> <M1 csv ...>"""
import sys, re, numpy as np
from scipy.special import ndtri
sys.stdout.reconfigure(encoding="utf-8"); res, fxf, agf, files = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
P = lambda *a: print(*a, flush=True)
rows = [x.rstrip("\n").split("\t") for f in files for x in open(f, encoding="utf-8")]
tm = np.array([r[0].replace(".", "-") + "T" + r[1][:5] for r in rows], "M8[m]").astype(np.int64); hi, lo, cl, tv, sp = [np.array([float(r[i]) for r in rows]) for i in (3, 4, 5, 6, 8)]; sp = sp * .01
d0 = int(tm[0] // 1440); nd = int(tm[-1] // 1440) - d0 + 1
def grid(t, v):
    O = np.full(nd * 1440, np.nan); q = t - d0 * 1440; k = (q >= 0) & (q < nd * 1440); O[q[k]] = v[k]; return O.reshape(nd, 1440)
G0, SP, TV, H, L = grid(tm, cl), grid(tm, sp), grid(tm, tv), grid(tm, hi), grid(tm, lo)
cnt = np.isfinite(G0).sum(1); keep = np.flatnonzero(cnt >= 600); w = np.log(np.nanmax(H[keep], 1) / np.nanmin(L[keep], 1)); R = np.array([np.median(w[j - 14:j]) for j in range(14, len(w))]); keep = keep[14:]
n = len(keep); date = (d0 + keep).astype("M8[D]"); yr = date.astype("M8[Y]").astype(int) + 1970
zf, za = np.load(fxf), np.load(agf); cur = lambda z, s: grid(z[s + "_t"].astype(np.int64), z[s + "_p"].astype(float))[keep]
E, J, AG = cur(zf, "EURUSD"), cur(zf, "USDJPY"), cur(za, "XAGUSD"); SP, TV = SP[keep], TV[keep]; G0 = G0[keep]; BID, MID = np.log(G0), np.log(G0 + SP / 2)
SL = np.arange(60) * 15 + 360; WIN = (slice(0, 24), slice(24, 44), slice(44, 60)); WN = ("06-11", "12-16", "17-20")
def fill(X, k=5):
    O = X.copy()
    for j in range(1, k + 1): O[:, j:] = np.where(np.isfinite(O[:, j:]), O[:, j:], X[:, :-j])
    return O
def gold(X):
    f = fill(X); now = X[:, SL - 1]; i = np.isfinite(X[:, 60:126]).argmax(1) + 60; b = X[np.arange(n), i][:, None]
    return np.stack([now - f[:, SL - 1 - j] for j in (1, 3, 5, 10, 15, 30, 60, 120)] + [now - b], 2)
def cu(X, lag=0): f = fill(X); return np.stack([X[:, SL - 1 - lag] - f[:, SL - 1 - lag - k] for k in (5, 15)], 2)
def out(X, a, b): f = fill(X); return (f[:, SL + b] - X[:, SL + a]) / R[:, None]              # entry close of bar q+a, exit bar q+b
def rank(X):
    U = np.full(X.shape, np.nan)
    for q in range(60, n):
        h, v = X[max(0, q - 250):q], X[q]; kk = np.isfinite(h).sum(0); ok = np.isfinite(v) & (kk >= 60)
        with np.errstate(invalid="ignore"): p = ((h < v).sum(0) + .5 * (h == v).sum(0) + .5) / (kk + 1)
        U[q][ok] = p[ok]
    return U
norm = lambda X: np.nan_to_num(ndtri(rank(X)))
def resid(C, F, win=250):
    """scores: C controls, F targets -> part of F left after own least squares on the previous win days, per day window"""
    A = np.zeros(F.shape); m = (F != 0).any(2); D = np.concatenate([np.ones(C.shape[:2] + (1,)), C], 2) * m[..., None]
    for s in WIN:
        XX = np.einsum("dsi,dsj->dij", D[:, s], D[:, s]); XY = np.einsum("dsi,dsk->dik", D[:, s], F[:, s]); has = m[:, s].any(1)
        for q in range(61, n):
            a = max(0, q - win)
            if has[a:q].sum() < 60 or not has[q]: continue
            b = np.linalg.lstsq(XX[a:q].sum(0), XY[a:q].sum(0), rcond=None)[0]; A[q, s] = np.where(F[q, s] != 0, F[q, s] - D[q, s] @ b, 0)
    return A
def prep(GX, cols, extra=None, win=250):
    X = np.concatenate([GX] + ([extra] if extra is not None else []) + cols, 2); k = sum(c.shape[2] for c in cols); X = np.where(np.isfinite(X).all(2)[..., None], X, np.nan); Q = norm(X); return resid(Q[..., :-k], Q[..., -k:], win)
def cell(a, y, s, mask=None):
    e = (a[:, s] != 0) & np.isfinite(y[:, s])
    if mask is not None: e = e & mask[:, s]
    x, z = np.where(e, a[:, s], 0), np.where(e, y[:, s], 0); T = (x * z).sum(1); return T, np.sqrt((x ** 2).sum() * (z ** 2).sum()), e
tt = lambda T: T.sum() / np.sqrt((T ** 2).sum())
YB = {m: out(BID, 0, m) for m in (15, 30, 60)}; GF = gold(BID); A = prep(GF, [cu(E), cu(J)]); COST = (SP[:, SL] + .02) / G0[:, SL] / R[:, None]
B = np.nan_to_num(rank(np.where(A != 0, np.abs(A), np.nan))) > .9 + 1e-9
P("== recompute · days", n); T, S, T2, N2 = [], [], [], []; cells = [(k, m, z) for k in range(4) for m in (15, 30, 60) for z in range(3)]
for k, m, z in cells: a, y = A[..., k], YB[m]; s = WIN[z]; t, q, e = cell(a, y, s); T.append(t); S.append(q); b = B[:, s, k] & e & np.isfinite(COST[:, s]); T2.append((np.sign(a[:, s]) * np.where(b, y[:, s], 0)).sum(1)); N2.append((int(b.sum()), COST[:, s][b].mean()))
T, S, T2 = np.stack(T, 1), np.array(S), np.stack(T2, 1); t = T.sum(0) / np.sqrt((T ** 2).sum(0)); r = T.sum(0) / S; se = np.sqrt((T ** 2).sum(0)) / S
def null(T, seed, N=200000):
    g = np.random.default_rng(seed); U = T / np.sqrt((T ** 2).sum(0)); return np.concatenate([np.abs((g.integers(0, 2, (2000, len(T))) * 2. - 1) @ U).max(1) for _ in range(N // 2000)])
for sd in (99201, 99202, 99203, 99204, 99205): W = null(T, sd); P("seed", sd, "max|t|", np.abs(t).max().round(4), "cut", np.quantile(W, .95).round(3), "p of the four", [round(float((1 + (W >= v - 1e-12).sum()) / 200001), 5) for v in sorted(np.abs(t))[::-1][:5]])
c = np.quantile(W, .95); W2 = null(T2, 99211); c2 = np.quantile(W2, .95); t2 = T2.sum(0) / np.sqrt((T2 ** 2).sum(0)); P("table cut", c2.round(3), "max |t| of 10% table", np.abs(t2).max().round(3), "cell", cells[int(np.abs(t2).argmax())], "p", round(float((W2 >= np.abs(t2).max()).mean()), 4))
lines = [l for l in open(res, encoding="utf-8") if ": corr" in l]; mm, mx = [], []
for i, l in enumerate(lines):
    f = lambda p: float(re.search(p, l).group(1)); nb, co = N2[i]; mean = T2[:, i].sum() / nb; half = c2 * np.sqrt((T2[:, i] ** 2).sum()) / nb; ys = sum(np.sign(T[yr == v, i].sum()) == np.sign(t[i]) for v in range(2012, 2021))
    mm.append(np.abs(np.array([r[i], t[i], se[i], abs(r[i]) + 1.96 * se[i], abs(r[i]) + c * se[i], ys, nb, mean, half, co, (1 + (W >= abs(t[i]) - 1e-12).sum()) / 200001]) - [f(r"corr ([-+\d.]+)"), f(r"· t ([-+\d.]+)"), f(r"· se ([\d.]+)"), f(r"รายช่อง ([\d.]+)"), f(r"พร้อมกัน ([\d.]+)"), f(r"ตรง (\d)/9"), f(r"แรงสุด (\d+)"), f(r": ([-+][\d.]+) ±"), f(r"± ([\d.]+)"), f(r"ต้นทุน ([\d.]+)"), f(r"ปรับแล้ว ([\d.]+)")])); mx.append((abs(mean) + half, (abs(mean) + half) / co, abs(mean) / co))
P("rows", len(lines), "max diff corr t se b1 b36 years n mean half cost p", np.max(mm, 0).round(5)); mx = np.array(mx); P("max |mean|+half", mx[:, 0].max().round(4), "ratio", mx[:, 1].max().round(3)); F4 = [i for i in np.argsort(-np.abs(t))[:4]]; P("found", [(cells[i], round(r[i], 4), round(t[i], 2), "mean/cost", mx[i, 2].round(3)) for i in F4])
P("corr of daily sums among the four\n", np.corrcoef(T[:, F4].T).round(2)); P("JPY cells negative", int((t[18:] < 0).sum()), "EUR cells positive", int((t[:18] > 0).sum()))
R4 = ((0, 15, 1), (1, 15, 0), (1, 15, 1), (1, 60, 0)); LAB = ["5>15 12-16", "15>15 06-11", "15>15 12-16", "15>60 06-11"]; JA = A[..., 2:]
def four(Aj, ys, mask=None):
    o = []
    for k, m, z in R4: a, q, e = cell(Aj[..., k], ys[m], WIN[z], mask); o.append(f"{a.sum() / q:+.4f} ({tt(a):+.2f}, n {int(e.sum())})")
    return " | ".join(o)
P("== post-hoc · columns:", " | ".join(LAB)); P("base", four(JA, YB))
P("-- bid against mid"); YM = {m: out(MID, 0, m) for m in YB}; YS = {m: YM[m] - YB[m] for m in YB}; P("outcome mid, features bid", four(JA, YM)); P("outcome = half-spread change only", four(JA, YS)); JM = prep(gold(MID), [cu(E), cu(J)])[..., 2:]; P("features and outcome mid", four(JM, YM))
AS = np.log(G0 + SP); P("features and outcome ask", four(prep(gold(AS), [cu(E), cu(J)])[..., 2:], {m: out(AS, 0, m) for m in YB}))
q0 = SP[:, SL - 1]; q1 = SP[:, SL]; med = np.full(q0.shape, np.nan)
for q in range(20, n): med[q] = np.nanmedian(np.concatenate([q0[max(0, q - 60):q], q1[max(0, q - 60):q]]), 0)
for lim in (1.25, 1.0): P(f"spread at both bars <= {lim} x 60-day median", four(JA, YB, (q0 <= lim * med) & (q1 <= lim * med)))
fs = fill(SP); ds = np.stack([(fs[:, SL - 1] - fs[:, SL - 1 - k]) / G0[:, SL - 1] for k in (1, 5, 15)] + [q0 / G0[:, SL - 1]], 2); P("spread changes 1, 5, 15 and level also removed", four(prep(GF, [cu(E), cu(J)], ds)[..., 2:], YB))
P("-- clock and stale price")
for a in (1, 2, 4, 9, 14): P(f"entry gap {a + 1} min, exit at the same clock time q+m+{a}", four(JA, {m: out(BID, a, a + m) for m in YB}))
for lag in (1, 2, 3, 5): P(f"currency known only to {lag} min earlier", four(prep(GF, [cu(E, lag), cu(J, lag)])[..., 2:], YB))
P("currency 2 min earlier and entry gap 3", four(prep(GF, [cu(E, 2), cu(J, 2)])[..., 2:], {m: out(BID, 2, 2 + m) for m in YB}))
P("where the move happens (corr, t) segments of minutes after entry")
for a, b in ((-1, 0), (0, 1), (1, 3), (3, 5), (5, 10), (10, 15), (15, 30), (30, 60)): y = out(BID, a, b); P(f"  {a}->{b}", four(JA, {m: y for m in YB}))
dg, dj = np.diff(BID, axis=1)[:, 330:1260], np.diff(J, axis=1)[:, 330:1260]
def lc(ix, k):
    x, y = dg[ix], dj[ix]; x, y = (x[:, k:], y[:, :-k]) if k > 0 else (x[:, :k], y[:, -k:]) if k < 0 else (x, y); m = np.isfinite(x) & np.isfinite(y); return np.corrcoef(x[m], y[m])[0, 1]
P("minute corr, gold k minutes after currency, k=-3..3:", [round(lc(np.arange(n), k), 4) for k in range(-3, 4)]); mon = date.astype("M8[M]").astype(int); LC = {u: np.array([lc(np.flatnonzero(mon == u), k) for k in range(-3, 4)]) for u in np.unique(mon)}
badm = [u for u, v in LC.items() if np.abs(v).argmax() != 3]; P("months", len(LC), "months whose largest |corr| is not at 0:", len(badm), [str(np.datetime64(int(u), "M")) for u in badm]); wk = (date.astype(np.int64) + 3) // 7
LW = {u: np.array([lc(np.flatnonzero(wk == u), k) for k in range(-3, 4)]) for u in np.unique(wk) if (wk == u).sum() >= 3}; badw = [u for u, v in LW.items() if np.abs(v).argmax() != 3]; P("weeks", len(LW), "not at 0:", len(badw)); gm = np.logical_not(np.isin(wk, badw)) & np.isin(wk, list(LW)); P("only weeks aligned at 0", four(JA, YB, np.repeat(gm[:, None], 60, 1)))
asy = {u: abs(v[4]) - abs(v[2]) for u, v in LC.items()}; md = np.median(list(asy.values())); P("next-minute asymmetry |k=+1| - |k=-1| median by month", round(float(md), 4)); lowm = np.array([asy[u] <= md for u in mon]); P("months with low asymmetry", four(JA, YB, np.repeat(lowm[:, None], 60, 1))); P("months with high asymmetry", four(JA, YB, np.repeat((lowm == 0)[:, None], 60, 1)))
dst = lambda y, m, k: (np.datetime64(f"{y}-{m:02d}-01") + (6 - (np.datetime64(f"{y}-{m:02d}-01").astype(int) + 3) % 7) % 7 + 7 * k)
gap = np.zeros(n, bool)
for y in range(2012, 2021): gap |= ((date >= dst(y, 3, 1)) & (date < dst(y, 4, 0) - 7)) | ((date >= dst(y, 11, 0) - 7) & (date < dst(y, 11, 0)))
P("days in weeks where US and EU clocks differ", int(gap.sum())); P("without them", four(JA, YB, np.repeat((gap == 0)[:, None], 60, 1)))
P("gold minutes with no price change", round(float((dg == 0).sum() / np.isfinite(dg).sum()), 4), "| tick count at q-1 median", np.nanmedian(TV[:, SL - 1])); same = lambda k: BID[:, SL - 1] != fill(BID)[:, SL - 1 - k]; P("gold moved in the last minute and at entry bar", four(JA, YB, same(1) & (BID[:, SL] != BID[:, SL - 1]))); tq = np.nanquantile(TV[:, SL - 1], .5, axis=1, keepdims=True); P("tick count above the day's median", four(JA, YB, TV[:, SL - 1] > tq))
P("-- gold itself, other markets"); sq = np.concatenate([GF * np.abs(GF), np.abs(GF)], 2); P("gold signed squares and sizes also removed", four(prep(GF, [cu(E), cu(J)], sq)[..., 2:], YB)); P("coefficients from 60 days", four(prep(GF, [cu(E), cu(J)], None, 60)[..., 2:], YB))
ex = np.stack([BID[:, SL - 1] - fill(BID)[:, SL - 1 - j] for j in (2, 4, 7, 12, 20, 45, 90, 180)], 2); P("eight more gold spans removed", four(prep(GF, [cu(E), cu(J)], ex)[..., 2:], YB))
P("EURUSD 5, 15 removed from USDJPY", four(prep(GF, [cu(J)], cu(E)), YB)); P("silver 5, 15 removed", four(prep(GF, [cu(E), cu(J)], cu(AG))[..., 2:], YB)); jl = np.stack([J[:, SL - 1] - fill(J)[:, SL - 1 - k] for k in (30, 60, 120)], 2); P("USDJPY 30, 60, 120 removed", four(prep(GF, [cu(E), cu(J)], jl)[..., 2:], YB)); eu = prep(GF, [cu(E)], cu(J)); P("EURUSD after USDJPY removed (same four cells)", four(eu, YB))
P("-- days, hours, years, null"); top = np.zeros(n, bool)
for i in F4: top[np.argsort(-np.abs(T[:, i]))[:10]] = True
P("without the 10 largest days of each cell", int(top.sum()), four(JA, YB, np.repeat((top == 0)[:, None], 60, 1))); sl = np.ones((n, 60), bool); sl[:, 36:43] = False; P("without 15:00-16:30", four(JA, YB, sl))
P("daily mean of the score taken out", four(np.where(JA != 0, JA - (JA.sum(1) / np.maximum((JA != 0).sum(1), 1))[:, None], 0), YB)); mY = {}
for m in YB:
    M = np.zeros(YB[m].shape)
    for q in range(60, n): M[q] = np.nanmean(YB[m][max(0, q - 250):q])
    mY[m] = YB[m] - M
P("250-day drift taken out", four(JA, mY)); P("outcome cut at 1% and 99%", four(JA, {m: np.clip(v, *np.nanquantile(v, (.01, .99))) for m, v in YB.items()}))
for a, b in ((2012, 2014), (2015, 2017), (2018, 2020)): P(f"{a}-{b}", four(JA, YB, np.repeat(((yr >= a) & (yr <= b))[:, None], 60, 1)))
lo1 = [min((abs(tt(T[yr != v, i])), v) for v in range(2012, 2021)) for i in F4]; P("smallest |t| leaving out one year", [(cells[i], round(float(a), 2), v) for i, (a, v) in zip(F4, lo1)])
for nm, u in (("week", wk), ("month", mon)): _, iv = np.unique(u, return_inverse=True); TB = np.zeros((iv.max() + 1, 36)); np.add.at(TB, iv, T); tb = TB.sum(0) / np.sqrt((TB ** 2).sum(0)); W = null(TB, 99221, 100000); P("flip whole", nm, "max|t|", np.abs(tb).max().round(3), cells[int(np.abs(tb).argmax())], "p", round(float((W >= np.abs(tb).max()).mean()), 4), "t of the four", tb[F4].round(2))
for h in (1, 2, 5): Js = np.roll(JA, h, 0); Js[:h] = 0; P(f"score of {h} trading days earlier (placebo)", four(Js, YB))
g = np.random.default_rng(99231); U = T / np.sqrt((T ** 2).sum(0)); K = np.concatenate([(np.abs((g.integers(0, 2, (2000, n)) * 2. - 1) @ U) > c).sum(1) for _ in range(50)]); P("chance of >=4 cells past the cut by luck", float((K >= 4).mean()), "given at least one", round(float((K >= 4).sum() / (K >= 1).sum()), 3))
P("-- size by decile of |score|, both windows 06-16, USDJPY 15 > 15: mean of sign x move, cost"); a = JA[:, :44, 1]; y = YB[15][:, :44]; e = (a != 0) & np.isfinite(y) & np.isfinite(COST[:, :44]); q = np.quantile(np.abs(a[e]), np.linspace(0, 1, 11)); q[-1] += 1
for i in range(10): m = e & (np.abs(a) >= q[i]) & (np.abs(a) < q[i + 1]); P(" ", i + 1, int(m.sum()), round(float((np.sign(a) * np.where(m, y, 0)).sum() / m.sum()), 5), round(float(COST[:, :44][m].mean()), 4))
p = np.sort([.00373, .0051, .0095, .015, .0414, .0437]); P("BH ranks", [(k + 1, float(p[k]), round(.05 * (k + 1) / 24, 5), round(.05 * (k + 1) / 40, 5)) for k in range(6)], "passes 24:", bool((p <= .05 * np.arange(1, 7) / 24).any()), "passes 40:", bool((p <= .05 * np.arange(1, 7) / 40).any()))
