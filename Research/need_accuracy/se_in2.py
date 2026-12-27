# reviewer probe: real features, day-sign-flipped returns only. never prints unflipped direction.
import sys, os, time
import numpy as np
sys.path.insert(0, "/home/dev-ai/trellis-test/probe_in2/repo/Scripts")
import in1_path as Q, in2_combo as C
HOLD = 15; t0 = time.time()
t, P = Q.load(sys.argv[1]); dec, X, n, vol = C.feats(t, P); days = np.unique(t // 1440)
a, z, r = Q.fills(t, P[0], dec, HOLD); u = vol * HOLD ** .5
I = np.flatnonzero(np.isfinite(r) & np.isfinite(X).all(1) & (u > 0)); A, Z, x, y0, u = a[I], z[I], X[I], r[I], u[I]; del X
dd = np.searchsorted(days, A // 1440); D = days[dd].astype("datetime64[D]"); yr = D.astype("datetime64[Y]").astype(int) + 1970; mon = D.astype("datetime64[M]").astype(int) % 12
c = lambda q: x[:, n.index(q)]
b, v, adx, m15 = c("T01 SMA20 สถานะ M60"), c("ผันผวน 1ชม./24ชม."), c("ADX M60"), c("T01 SMA20 สถานะ M15")
print("rows", len(x), "feats", len(n), round(time.time() - t0), "s", flush=True)
top = v >= np.quantile(v, .9); card = np.where(top, m15 * np.where(m15 == b, 1, -1), 0.)
k = top & (b != 0) & (m15 != 0); print("card plant == H1 side in top10pct:", np.mean(card[k] == b[k]))
hi = adx >= np.median(adx)
plants = dict(null=0 * b, card=card, cancel=np.where(top, b, -b / 9), balanced=np.where(hi, b, -b))
sz = dict(null=0., card=.3, cancel=.3, balanced=float(sys.argv[2]))
zs = lambda q: (np.clip((q - q.mean()) / q.std(), -3, 3)).astype(np.float32)
def inter(X, w, tr, te):
    # ridge with regime terms: x, x*z(ADX H1), x*z(vol 1h/24h); regime scale uses all rows (feature only)
    G = [None, zs(adx), zs(v)]; mk = lambda k: np.concatenate([X[k] if g is None else X[k] * g[k][:, None] for g in G], 1)
    B = mk(tr); m, s = B.mean(0), B.std(0) + 1e-6; B -= m; B /= s; M = (B.T @ B).astype(float); k = np.linalg.solve(M + C.RIDGE * len(B) * np.eye(len(M)), (B.T @ w[tr]).astype(float)); del B
    T = mk(te); T -= m; T /= s; return T @ k
for wd in range(int(sys.argv[3])):
    rng = np.random.default_rng([99, wd]); f = rng.integers(0, 2, len(days)) * 2 - 1
    for pn, side in plants.items():
        y = y0 * f[dd] + sz[pn] * u * side; w = np.clip(y / u, -5, 5).astype(np.float32)
        for nm, fit in (("tree", C.tree), ("line", C.line), ("line+regime", inter)):
            s = np.zeros(len(y)); W = {q: np.zeros(len(y), bool) for q in C.TOPS}
            for Y in np.unique(yr)[1:]:
                first = dd[yr == Y][0]; te = np.flatnonzero((yr == Y) | ((yr < Y) & (dd >= first - C.BACK))); vv = fit(x, w, np.flatnonzero(yr < Y), te); q = yr[te] == Y; s[te[q]] = vv[q]
                for p in C.TOPS: W[p][te] |= C.strong(vv, dd[te], first, p)
            for p in C.TOPS:
                k = Q.take(A, Z, W[p]); g = np.sign(s[k]) * y[k]; G = g.mean() / np.sqrt((g * g).mean()); N = int(k.sum())
                bm = np.bincount(mon[W[p]], minlength=12) / np.bincount(mon[yr > 2012], minlength=12) * 100
                print(f"w{wd} {pn} size {sz[pn]} {nm} top{p:.0%} N {N} g {G:+.3f} t {G*N**.5:+.1f} entry% by month " + " ".join(f"{q:.1f}" for q in bm), round(time.time() - t0), "s", flush=True)
