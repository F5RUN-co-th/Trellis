# saved 2026-12-25 from the Engineer's g_bd1.py (sha256 88d1acb3...). below this block nothing is changed
# do not use the row 'null flips whole months': flipping a whole month keeps signal x return, so it is not a no-signal world (Engineer)
# the row 'event rms window 250->120' is a 120-day window; the card uses 60
# BD-1 (CLAIM-0045) independent recompute from raw csv. nothing imported from the project. usage: g_bd1.py <data dir> <main flips> <post-hoc flips>
# post-hoc rows were listed here before the first run and every one of them is printed. gold from fixing i to i+1 is never computed
import csv, sys, numpy as np
from datetime import datetime
sys.stdout.reconfigure(encoding="utf-8"); D, NM, NP = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
def rd(n, f): return {datetime.strptime(a, f): float(b) for a, b in list(csv.reader(open(f"{D}/{n}.csv", encoding="utf-8")))[1:] if b.strip() not in ("", ".")}
gold = rd("fix", "%d %b %Y"); fx = [rd("s_XUDL" + k, "%d %b %Y") for k in ("USS", "JYD", "SFD", "ERD")]; d = sorted(set(gold).intersection(*fx)); us = [rd(k, "%Y-%m-%d") for k in ("DGS10", "NASDAQCOM", "DCOILWTICO")]
def asof(s):
    ks = sorted(s); o, a, j = [], [], -1
    for x in d:
        while j + 1 < len(ks) and ks[j + 1] <= x: j += 1
        o.append(s[ks[j]] if j >= 0 else np.nan); a.append((x - ks[j]).days if j >= 0 else 0)
    return np.array(o), np.array(a)
U = [asof(s) for s in us]; L = [np.log([gold[x] for x in d]), sum(g * np.log([f[x] for x in d]) for g, f in zip((-1, 1, 1, 1), fx)) / 4, U[0][0], np.log(U[1][0]), np.log(U[2][0])]
R = np.diff(np.stack(L)); st = int(np.isnan(L[4]).sum()); R = np.nan_to_num(R); n = R.shape[1]; on = np.ones((5, n), bool); on[4, :st] = False
m = np.array([R[j][on[j]].mean() for j in range(5)])[:, None] * on; E = R - m; I = np.arange(250, n - 5); ev = np.array([x.year for x in d]); first = [0, 0, 0, 0, st]
CS = lambda x: np.concatenate([np.zeros(x.shape[:-1] + (1,)), np.cumsum(x, -1)], -1)
def run(X, cut=1.65, win=60, lag=None, demean=True, scale=True, trend=False, skip=1, keep=None, base=60, want=False):
    c2 = CS(X ** 2); g = CS(X[0]); y0 = CS((X[0] - m[0]) ** 2); v = np.sqrt((y0[I] - y0[I - base]) / base) if scale else np.ones(len(I)); out = []; Z = None
    if trend: Z = np.c_[np.ones(len(I)), np.stack([np.sign(g[I] - g[I - k]) for k in (20, 60, 250)], 1)]; Q0 = np.linalg.qr(Z)[0]
    for j in range(5):
        x = X[j, I - 1]; w = np.sign(x) * (np.abs(x) > cut * np.sqrt((c2[j, I - 1] - c2[j, I - 1 - win]) / win)); w[:first[j]] = 0
        if keep is not None: w = w * keep[j]
        for H in (1, 5):
            a = I + skip; b = np.minimum(a + H, n); y = (g[b] - g[a]) / v; y = y - Q0 @ (Q0.T @ y) if trend else (y - y.mean() if demean else y); q = w * y; K = H + 4 if lag is None else lag; V = q @ q + 2 * sum((1 - k / (K + 1)) * (q[k:] @ q[:-k]) for k in range(1, K + 1)); out.append((q.sum() / np.sqrt(V), int((w != 0).sum()), q.sum() / (w != 0).sum(), np.sqrt(V) / (w != 0).sum()))
    o = np.array(out); return o if want else np.abs(o[:, 0]).max()
def flips(N, seed, blk=None, **k): g = np.random.default_rng(seed); return np.array([run(E * (g.integers(0, 2, n) if blk is None else g.integers(0, 2, blk[-1] + 1)[blk]) * 2. * 1 - E + m, **k) for _ in range(N)])
NAME = [f"{a} {h}d" for a in ("gold", "usd", "rate", "stock", "oil") for h in (1, 5)]
o = run(R, want=True); A = flips(NM, 909101); cut = np.quantile(A, .95); t = np.abs(o[:, 0]).max(); print(f"MAIN returns {n} {d[0]:%F}..{d[-1]:%F} decisions {len(I)} | max|t| {t:.4f} cut {cut:.3f} p {(1 + (A >= t).sum()) / (NM + 1):.4f} ({NM} flips seed 909101) | intervals below use the card cut 2.756", flush=True)
for a, r in zip(NAME, o): print(f"  {a}: events {int(r[1])} t {r[0]:+.3f} mean {r[2]:+.3f} [{r[2] - 2.756 * r[3]:+.3f},{r[2] + 2.756 * r[3]:+.3f}] p {(1 + (A >= abs(r[0])).sum()) / (NM + 1):.4f}", flush=True)
mon = np.array([x.year * 12 + x.month for x in d[1:]]); mon -= mon[0]; fresh = np.ones((5, len(I)), bool)
for j in (2, 3, 4): a = U[j - 2][1]; fresh[j] = (a[I] == 0) & (a[I - 1] == 0)
q = np.abs(R[:, I - 1]) / np.maximum(np.sqrt(np.stack([(CS(r ** 2)[I - 1] - CS(r ** 2)[I - 61]) / 60 for r in R])), 1e-12); mild = q < 4
P = [("event size 1.25", dict(cut=1.25)), ("event size 1.5", dict(cut=1.5)), ("event size 2.0", dict(cut=2.)), ("event size 2.5", dict(cut=2.5)), ("event rms window 20", dict(win=20)), ("event rms window 250->120", dict(win=120)), ("gold scale window 20", dict(base=20)), ("gold not scaled (log return)", dict(scale=False)), ("no all-day mean removed", dict(demean=False)), ("gold trend 20/60/250 removed", dict(trend=True)), ("no autocorrelation in denominator", dict(lag=0)), ("autocorrelation 20 days", dict(lag=20)), ("skip two days", dict(skip=2)), ("only events with same-day US quotes", dict(keep=fresh)), ("drop events above 4 rms", dict(keep=mild)), ("null flips whole months", dict(blk=mon))]
print("POST-HOC, all rows", flush=True)
for k, (nm, a) in enumerate(P):
    b = {x: y for x, y in a.items() if x != "blk"}; o = run(R, want=True, **b); A = flips(NP, 909200 + k, **a); t = np.abs(o[:, 0]); print(f"  {nm}: max|t| {t.max():.3f} at {NAME[t.argmax()]} cut {np.quantile(A, .95):.3f} p {(1 + (A >= t.max()).sum()) / (NP + 1):.3f} | t " + " ".join(f"{x:+.2f}" for x in o[:, 0]) + f" | events {int(o[:, 1].min())}-{int(o[:, 1].max())}", flush=True)
