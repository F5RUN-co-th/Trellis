# -*- coding: utf-8 -*-
"""tk1_recompute - independent recomputation of card TK-1 (imports no project code).
  prep  <cache.npz> <mk.npz> <M1 csv ...>   read prices once
  score <cache.npz> <score.npz>             features, scores, residuals
  main  <score.npz> <seed> [seed ...]       12 cells, strongest 10%, 200,000 flips per seed
  rows  <score.npz> <seed>                  three explanatory rows + POST-HOC checks (not tests)
  tail4 <score.npz> <seed>                  POST-HOC: strongest 10% without the four big days / without 2016.06.24
  clock <cache.npz>                         minute lead/lag of each market against gold, 02:15-05:45
Times are minutes of the server day; a bar is named by its start minute."""
import sys, datetime
import numpy as np
from scipy.special import ndtri
MK = ("USDJPY", "EURUSD", "XAGUSD"); Q = list(range(135, 346, 15)); HOLD = (60, 240); BACK = (5, 15); GB = (1, 3, 5, 10, 15, 30, 60)
BIG = ("2013.04.15", "2013.04.16", "2016.06.24", "2016.11.09"); NAME = [f"{m} {k}->{h}" for m in MK for k in BACK for h in HOLD]
EP = datetime.date(1970, 1, 1)


def prep(out, mk, *csv):
    T, C, S, day = [], [], [], {}
    for f in csv:
        for ln in open(f, encoding="utf-8"):
            p = ln.rstrip("\n").split("\t"); d = p[0]; e = day.get(d)
            if e is None: e = day[d] = [(datetime.date(int(d[:4]), int(d[5:7]), int(d[8:10])) - EP).days, 0, -1e9, 1e9]
            m = int(p[1][:2]) * 60 + int(p[1][3:5]); h, l = float(p[3]), float(p[4]); e[1] += 1; e[2] = max(e[2], h); e[3] = min(e[3], l)
            if m < 700: T.append(e[0] * 1440 + m); C.append(float(p[5])); S.append(float(p[8]) * .01)
    assert min(day)[:4] == "2012" and max(day)[:4] == "2020"
    good = [d for d in sorted(day) if day[d][1] >= 600]; rg = [np.log(day[d][2] / day[d][3]) for d in good]; z = np.load(mk); o = {}
    for s in MK: t = z[s + "_t"].astype(np.int64); k = t % 1440 < 700; i = np.argsort(t[k], kind="stable"); o[s + "_t"], o[s + "_p"] = t[k][i], z[s + "_p"][k][i].astype(float); assert (np.diff(o[s + "_t"]) > 0).all()
    np.savez(out, gt=np.array(T, np.int64), gc=np.array(C), gs=np.array(S), dn=np.array([day[d][0] for d in good[14:]]), ds=np.array(good[14:]), R=np.array([np.median(rg[i - 14:i]) for i in range(14, len(good))]), **o); print("days", len(good) - 14)


def at(t, v, m, stale):
    """last value at or before minute m, not older than `stale` minutes"""
    i = np.searchsorted(t, m, "right") - 1; k = np.maximum(i, 0); return np.where((i >= 0) & (m - t[k] <= stale), v[k], np.nan)


def ns(X):
    """normal score against the 250 previous days at the same time; fewer than 60 = 0"""
    O = np.zeros(X.shape)
    for d in range(60, len(X)):
        H = X[max(0, d - 250):d]; n = (~np.isnan(H)).sum(0)
        with np.errstate(invalid="ignore"): u = ((H < X[d]).sum(0) + (H == X[d]).sum(0) / 2 + .5) / (n + 1)
        O[d] = np.where((n >= 60) & ~np.isnan(X[d]), ndtri(np.clip(u, 1e-9, 1 - 1e-9)), 0)
    return O


def score(cache, out):
    z = np.load(cache); t, lp, dn = z["gt"], np.log(z["gc"]), z["dn"]; B = dn[:, None] * 1440 + np.array(Q)[None]; n, s = B.shape
    now = at(t, lp, B - 1, 0); F = np.stack([at(z[m + "_t"], z[m + "_p"], B - 1, 0) - at(z[m + "_t"], z[m + "_p"], B - 1 - k, 5) for m in MK for k in BACK], 2)
    first = np.full(n, np.nan)
    for i, d in enumerate(dn): j = np.searchsorted(t, d * 1440 + 60); first[i] = lp[j] if j < len(t) and t[j] < d * 1440 + 126 else np.nan
    X = np.stack([now - at(t, lp, B - 1 - k, 5) for k in GB] + [now - first[:, None]], 2); bad = np.isnan(F).any(2) | np.isnan(X).any(2); F[bad] = np.nan; X[bad] = np.nan; f, x = ns(F), ns(X); A = np.zeros(F.shape)
    use = (f != 0).any(2); xx = np.concatenate([np.ones((n, s, 1)), x], 2)
    for d in range(1, n):
        a = max(0, d - 250); u = use[a:d]; nd = u.any(1).sum()
        if nd < 60: continue
        P, V = xx[a:d][u], f[a:d][u]; w = np.linalg.solve(P.T @ P + 1e-6 * nd * np.eye(9), P.T @ V); A[d] = np.where(f[d] != 0, f[d] - xx[d] @ w, 0)
    top = ns(np.where(A != 0, np.abs(A), np.nan)) >= 1.2815516; R = z["R"][:, None]; sp = at(t, z["gs"], B, 0); mid = np.log(z["gc"] + z["gs"] / 2); Y = {}
    for g in range(1, 6):
        for tag, v in (("b", lp), ("m", mid)): Y[f"{tag}{g}"] = np.stack([at(t, v, B - 1 + g + h, 5) - at(t, v, B - 1 + g, 0) for h in HOLD], 2) / R[..., None]
    np.savez(out, A=A, raw=f, top=top, cost=(sp + .02) / np.exp(at(t, lp, B, 0)) / R, ds=z["ds"], **Y); print("days", n, "events", int((A[..., 0] != 0).sum()))


def cells(A, Y):
    for k in range(6):
        for h in range(2): a, y = A[..., k], Y[..., h]; g = (a != 0) & ~np.isnan(y); yield k, np.where(g, a, 0), np.where(g, y, 0)


def daily(A, Y): P = list(cells(A, Y)); T = np.stack([(a * y).sum(1) for _k, a, y in P], 1); return T, T.sum(0) / np.array([np.sqrt((a ** 2).sum() * (y ** 2).sum()) for _k, a, y in P])
def tv(T): return T.sum(0) / np.sqrt((T ** 2).sum(0))


def flips(T, seed, n=200000):
    g = np.random.default_rng(seed); U = T / np.sqrt((T ** 2).sum(0)); o = []
    for i in range(0, n, 1000): b = np.unpackbits(g.integers(0, 256, (1000, (len(T) + 7) // 8), np.uint8), axis=1)[:, :len(T)]; o.append(np.abs(U.sum(0) - 2 * (b @ U)).max(1))
    return np.concatenate(o)


def pv(M, t): return (1 + (M[:, None] >= np.abs(t)).sum(0)) / (len(M) + 1)


def main(f, *seeds):
    z = np.load(f); A, Y, top, cost, yr = z["A"], z["b1"], z["top"], z["cost"], np.array([d[:4] for d in z["ds"]]); T, r = daily(A, Y); t = tv(T); L = []; se = np.sqrt((T ** 2).sum(0)) * r / T.sum(0)
    for k, a, y in cells(A, Y): b = top[..., k] & (a != 0) & ~np.isnan(cost); L.append(((np.sign(a) * y * b).sum(1), b.sum(), cost[b].mean()))
    W = np.stack([x[0] for x in L], 1); n, c = (np.array([x[i] for x in L]) for i in (1, 2)); m, se10 = W.sum(0) / n, np.sqrt((W ** 2).sum(0)) / n; print(f"max|t| {np.abs(t).max():.4f}")
    for s in map(int, seeds):
        M = flips(T, s); q = np.quantile(M, .95); q2 = np.quantile(flips(W, s + 10 ** 6), .95); p = pv(M, t); h = q2 * se10; print(f"== seed {s}: p {p.min():.5f} · cut {q:.3f} · cut10 {q2:.3f} · closed both ways {(np.abs(m) + h < c).sum()}/12")
        for i, x in enumerate(NAME): print(f"{x}: corr {r[i]:+.4f} t {t[i]:+.2f} p {p[i]:.4f} se {se[i]:.4f} up {abs(r[i]) + 1.96 * se[i]:.4f} joint {abs(r[i]) + q * se[i]:.4f} yrs {sum(np.sign(T[yr == v, i].sum()) == np.sign(t[i]) for v in np.unique(yr))}/9 | top {n[i]} {m[i]:+.4f} +- {h[i]:.4f} cost {c[i]:.4f} {'closed' if abs(m[i]) + h[i] < c[i] else 'OPEN'}")


def rows(f, seed):
    z = np.load(f); A, ds = z["A"], z["ds"]; k = ~np.isin(ds, BIG); show = lambda n, T, r: print(f"{n}: " + " | ".join(f"{x} {a:+.4f} {b:+.2f}" for x, a, b in zip(NAME, r, tv(T))))
    print("-- declared rows"); show("drop4 (%d)" % (~k).sum(), *daily(A[k], z["b1"][k])); show("gap5", *daily(A, z["b5"])); show("mid", *daily(A, z["m1"]))
    print("-- POST-HOC, no decision")
    for g in range(1, 6): T, r = daily(A[k], z[f"b{g}"][k]); show(f"drop4 gap{g}", T, r); p = pv(flips(T, int(seed) + g, 50000), tv(T)); print("   family-adjusted p, EURUSD 5->240 / 15->240:", p[5], p[7])
    T, r = daily(A[k], z["m1"][k]); show("drop4 mid", T, r)
    for d in BIG: show("drop only " + d, *daily(A[ds != d], z["b1"][ds != d]))
    T, _r = daily(A, z["b1"]); U = T / np.sqrt((T ** 2).sum(0))
    for i in (5, 7): j = np.argsort(-U[:, i] ** 2)[:6]; print(NAME[i], "largest days (share, signed t part):", " ".join(f"{ds[a]} {U[a, i] ** 2:.2f} {U[a, i]:+.2f}" for a in j))
    o = np.argsort(-(U ** 2).max(1))
    for m in (1, 2, 4, 8, 16, 32): q = np.ones(len(T), bool); q[o[:m]] = False; V = T[q]; p = pv(flips(V, int(seed) + 100 + m, 50000), tv(V)); print(f"drop {m} largest by size: max|t| {np.abs(tv(V)).max():.2f} at {NAME[np.abs(tv(V)).argmax()]} family p {p.min():.4f}")
    show("scores without removing gold", *daily(z["raw"], z["b1"]))
    for a, b in ((2012, 2014), (2015, 2017), (2018, 2020)): q = np.array([a <= int(d[:4]) <= b for d in ds]); show(f"{a}-{b}", *daily(A[q], z["b1"][q]))
    w = np.random.default_rng(int(seed) + 7); u = T[:, :4] / np.sqrt((T[:, :4] ** 2).sum(0)); v = u.sum(0).mean(); e = np.array([((w.integers(0, 2, len(u)) * 2 - 1) @ u).mean() for _ in range(20000)]); print(f"USDJPY mean t of 4 cells {v:+.2f} two-sided p {(1 + (np.abs(e) >= abs(v)).sum()) / 20001:.4f}")


def tail4(f, seed):
    z = np.load(f); ds = z["ds"]
    for n, q in (("all days", ds == ds), ("without 4 days", ~np.isin(ds, BIG)), ("without 2016.06.24", ds != "2016.06.24")):
        W, N, C = [], [], []
        for k, a, y in cells(z["A"][q], z["b1"][q]): c = z["cost"][q]; b = z["top"][q][..., k] & (a != 0) & ~np.isnan(c); W.append((np.sign(a) * y * b).sum(1)); N.append(b.sum()); C.append(c[b].mean())
        W = np.stack(W, 1); N, C = np.array(N), np.array(C); m = W.sum(0) / N; h = np.quantile(flips(W, int(seed)), .95) * np.sqrt((W ** 2).sum(0)) / N; print(f"== {n}: closed both ways {(np.abs(m) + h < C).sum()}/12")
        for i, x in enumerate(NAME): print(f"{x}: {m[i]:+.4f} +- {h[i]:.4f} cost {C[i]:.4f} {'closed' if abs(m[i]) + h[i] < C[i] else 'OPEN'}")


def clock(cache):
    z = np.load(cache); t, lp, dn, ds = z["gt"], np.log(z["gc"]), z["dn"], z["ds"]; mo = np.array([int(d[5:7]) for d in ds]); y = np.array([int(d[:4]) for d in ds]); B = dn[:, None] * 1440 + np.arange(135, 346)[None]; G = at(t, lp, B, 0) - at(t, lp, B - 1, 0)
    grp = [("all", mo > 0), ("Jan-Feb,Dec", np.isin(mo, (12, 1, 2))), ("May-Sep", (mo > 4) & (mo < 10)), ("Mar", mo == 3), ("Oct-Nov", (mo > 9) & (mo < 12))] + [(str(v), y == v) for v in range(2012, 2021)]
    for m in MK:
        a, p = z[m + "_t"], z[m + "_p"]
        for n, k in grp:
            o = []
            for lag in range(-3, 4):
                x = at(a, p, B - lag, 0) - at(a, p, B - lag - 1, 0); g = k[:, None] & ~np.isnan(x) & ~np.isnan(G); o.append(np.corrcoef(np.clip(x[g], -.003, .003), np.clip(G[g], -.003, .003))[0, 1])
            print(f"{m} {n}: market leads by -3..+3 min: " + " ".join(f"{v:+.3f}" for v in o))


if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); globals()[sys.argv[1]](*sys.argv[2:])
