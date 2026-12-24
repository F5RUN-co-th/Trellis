# independent recompute of FL-1 (36 cells). nothing imported from the project
import sys, numpy as np
from scipy.special import ndtri
sys.stdout.reconfigure(encoding="utf-8"); mk = np.load(sys.argv[1]); files = sys.argv[2:]
T, O = [], []
for f in files:
    for x in open(f, encoding="utf-8"):
        a = x.rstrip("\n").split("\t"); T.append(a[0].replace(".", "-") + "T" + a[1][:5]); O.append((float(a[3]), float(a[4]), float(a[5]), float(a[8])))
T = np.array(T, "M8[m]").astype(np.int64); O = np.array(O); d0 = T[0] // 1440; nd = T[-1] // 1440 - d0 + 1
def lay(t, v): M = np.full(nd * 1440, np.nan); k = (t >= d0 * 1440) & (t < (d0 + nd) * 1440); M[t[k] - d0 * 1440] = v[k]; return M.reshape(nd, 1440)
hi, lo, G, sp = (lay(T, O[:, k]) for k in range(4)); good = np.isfinite(G).sum(1) >= 600; hi, lo, G, sp = hi[good], lo[good], np.log(G[good]), sp[good] * .01; rg = np.log(np.nanmax(hi, 1)) - np.log(np.nanmin(lo, 1)); n = len(G)
FX = [lay(mk[s + "_t"].astype(np.int64), mk[s + "_p"].astype(float))[good] for s in ("EURUSD", "USDJPY")]; yr = (np.flatnonzero(good) + d0).astype("M8[D]").astype("M8[Y]").astype(int) + 1970; assert yr.min() == 2012 and yr.max() == 2020
R = np.array([np.nan] * 14 + [np.median(rg[k-14:k]) for k in range(14, n)]); G, sp, R, yr, FX = G[14:], sp[14:], R[14:], yr[14:], [f[14:] for f in FX]; n = len(G); H = np.arange(360, 1246, 15)
def last(P, c):                                   # latest price at minute column c, at most 5 minutes old
    o = P[:, c].copy()
    for k in range(1, 6): o = np.where(np.isfinite(o), o, P[:, c - k])
    return o
op = np.array([G[k, 60:126][np.isfinite(G[k, 60:126])][0] if np.isfinite(G[k, 60:126]).any() else np.nan for k in range(n)])
X = np.stack([last(G, H - 1) - last(G, H - 1 - k) for k in (1, 3, 5, 10, 15, 30, 60, 120)] + [last(G, H - 1) - op[:, None]], 2); F = np.stack([last(f, H - 1) - last(f, H - 1 - k) for f in FX for k in (5, 15)], 2)
ok = np.isfinite(G[:, H - 1]) & np.isfinite(FX[0][:, H - 1]) & np.isfinite(FX[1][:, H - 1]) & np.isfinite(X).all(2) & np.isfinite(F).all(2); W = np.where(ok[..., None], np.concatenate([X, F], 2), np.nan)
def score(V):                                     # normal score against previous 250 days, same clock time
    S = np.zeros_like(V)
    for k in range(60, n):
        p = V[max(0, k - 250):k]; c = np.isfinite(p).sum(0); u = ((p < V[k]).sum(0) + .5 * (p == V[k]).sum(0) + .5) / (c + 1); S[k] = np.where(np.isfinite(V[k]) & (c >= 60), ndtri(u), 0)
    return S
S = score(W); A = np.zeros((n, 60, 4)); WN = (slice(0, 24), slice(24, 44), slice(44, 60))
for w in WN:
    z = S[:, w]; m = (z[..., 9:] != 0).any(2); has = m.any(1)
    for k in range(60, n):
        a = max(0, k - 250)
        if has[a:k].sum() < 60: continue
        b = m[a:k]; g = z[a:k][b]; M = np.c_[np.ones(len(g)), g[:, :9]]; c = np.linalg.lstsq(M, g[:, 9:], rcond=None)[0]; A[k, w] = np.where(z[k, :, 9:] != 0, z[k, :, 9:] - np.c_[np.ones(z.shape[1]), z[k, :, :9]] @ c, 0)
Y = np.stack([last(G, H + m) - G[:, H] for m in (15, 30, 60)], 2) / R[:, None, None]; top = score(np.where(A != 0, np.abs(A), np.nan)) >= 1.2815516; cost = (sp[:, H] + .02) / np.exp(G[:, H]) / R[:, None]
cells = [(k, m, w) for k in range(4) for m in range(3) for w in range(3)]; C, TT, cc = [], [], []; info = []
for k, m, w in cells:
    a, y = A[:, WN[w], k], Y[:, WN[w], m]; e = np.isfinite(y) & (a != 0); a, y = np.where(e, a, 0), np.where(e, y, 0); s = (a * y).sum(1); b = top[:, WN[w], k] & e & np.isfinite(cost[:, WN[w]]); C.append(s); TT.append((np.sign(a) * y * b).sum(1)); info.append((s.sum() / np.sqrt((a**2).sum() * (y**2).sum()), b.sum(), cost[:, WN[w]][b].mean()))
C, TT = np.stack(C, 1), np.stack(TT, 1); t = C.sum(0) / np.sqrt((C**2).sum(0)); g = np.random.default_rng(909003); U, U2 = C / np.sqrt((C**2).sum(0)), TT / np.sqrt((TT**2).sum(0)); mx, mt = [], []
for _ in range(200): f = g.integers(0, 2, (1000, n)) * 2. - 1; mx.append(np.abs(f @ U).max(1)); mt.append(np.abs(f @ U2).max(1))
mx, mt = np.concatenate(mx), np.concatenate(mt); c2 = np.quantile(mt, .95); print(f"FL-1 own: days {n} max|t| {np.abs(t).max():.3f} cut {np.quantile(mx, .95):.3f} p {(1 + (mx >= np.abs(t).max()).sum()) / (len(mx) + 1):.5f}")
nm = ["EUR5", "EUR15", "JPY5", "JPY15"]; h = c2 * np.sqrt((TT**2).sum(0)) / np.array([i[1] for i in info]); mean = TT.sum(0) / np.array([i[1] for i in info])
for q, (k, m, w) in enumerate(cells): print(f"  {nm[k]}->{(15, 30, 60)[m]} w{w}: corr {info[q][0]:+.4f} t {t[q]:+.2f} p {(1 + (mx >= abs(t[q])).sum()) / (len(mx) + 1):.4f} yrs {sum(np.sign(C[yr == v, q].sum()) == np.sign(t[q]) for v in range(2012, 2021))}/9 | top {info[q][1]} {mean[q]:+.4f}+-{h[q]:.4f} cost {info[q][2]:.4f}")
print(f"  max |mean|+half {(np.abs(mean) + h).max():.4f} ratio {((np.abs(mean) + h) / np.array([i[2] for i in info])).max():.3f}")
