# audit 2 part 2 (2026-12-24) · written by the Engineer reviewer, code separate from the project · XA-1 with the frozen 60-day minimum · its last comparison line ("2223") is not usable, see audit2_xa1_warmup.out
# -*- coding: utf-8 -*-
"""audit2b step 2: XA-1 and MS-1 main statistic, p, 95% bounds. Imports nothing from the project.
usage: a2_stats.py <rebuilt.npz> <fxcm_dir> <w3_dir> <xa1 result> <ms1 result> <out.npz>"""
import sys, glob, gzip, re, time, datetime as dtm
import numpy as np
from scipy.special import ndtri
t0 = time.time(); sys.stdout.reconfigure(encoding="utf-8"); Z0 = np.load(sys.argv[1]); X, E, P, R, DT = (Z0[k] for k in ("X", "E", "P", "R", "dts")); n = len(R); yr = np.array([int(d[:4]) for d in DT]); dn = np.array(DT, "M8[D]").astype(np.int64)
Y = (P[:, 4:, 0] - P[:, 4:, 1]) / R[:, None]; Y[np.isnan(Y)] = 0
WIN = {"06–11": (0, 6), "12–16": (6, 11), "17–21": (11, 16), "06–21": (0, 16)}; BE = {"06–11": .039, "12–16": .048, "17–21": .088, "06–21": .049}; LOW = {"06–11": .029, "12–16": .040, "17–21": .082}


def score(v):
    """normal score against the 250 preceding rows; nan = no score (exact zero counts as none, as in the frozen definition)"""
    s = np.full(v.shape, np.nan); f = v.reshape(n, -1); g = s.reshape(n, -1)
    for k in range(f.shape[1]):
        x = f[:, k]
        for i in range(60, n):
            if np.isnan(x[i]): continue
            w = x[max(0, i - 250):i]; w = w[np.isfinite(w)]
            if len(w) >= 60: g[i, k] = ndtri(((w < x[i]).sum() + (w == x[i]).sum() / 2 + .5) / (len(w) + 1))
    s[s == 0] = np.nan; return s


def stat(z, y): z = np.nan_to_num(z); T = np.einsum("dhk,dh->dk", z, y); return T, np.sqrt((z ** 2).sum((0, 1)) * np.array([(y[z[..., k] != 0] ** 2).sum() for k in range(z.shape[2])]))


def flips(T, seed, N=200000, grp=None, extra=None):
    U = T / np.sqrt((T ** 2).sum(0))
    if grp is not None: _, k = np.unique(grp, return_inverse=True); V = np.zeros((k.max() + 1, U.shape[1])); np.add.at(V, k, U); U = V
    g = np.random.default_rng(seed); m, e = [], []
    for _ in range(N // 500):
        a = np.where(g.random((500, len(U))) < .5, -1., 1.) @ U; m.append(np.abs(a).max(1))
        if extra: e.append(extra(a))
    return np.concatenate(m), (np.concatenate(e) if extra else None)


def table(name, cells, T, N, cut):
    r = T.sum(0) / N; sd = np.sqrt((T ** 2).sum(0)); se = sd / N; t = T.sum(0) / sd; det = (cut + .8416212) * se; one, sim = np.abs(r) + 1.959964 * se, np.abs(r) + cut * se; be = np.array([BE[c[0]] for c in cells])
    print(f"-- {name}: 95% bounds, cut {cut:.4f}, cells {len(cells)}")
    for w in dict.fromkeys(c[0] for c in cells):
        k = np.array([c[0] == w for c in cells]); lo = LOW.get(w); s = k & (det <= be); q = f"{w}: cells {k.sum()} | sensitive(80%) at BE {s.sum()} | excluded at BE: per-cell {(k & (one < be)).sum()} simultaneous {(k & (sim < be)).sum()} | within sensitive: per-cell {(s & (one < be)).sum()} simultaneous {(s & (sim < be)).sum()} | excluded at own detectable size (sensitive): per-cell {(s & (one < det)).sum()} simultaneous {(s & (sim < det)).sum()}"
        print(q + (f" | at lower BE {lo}: per-cell {(k & (one < lo)).sum()} simultaneous {(k & (sim < lo)).sum()}" if lo else ""))
    print(f"total: per-cell {(one < be).sum()} simultaneous {(sim < be).sum()}"); return r, se, t, det, one, sim


Z = score(X); print("gold scores done", round(time.time() - t0), "s")
# ---------- XA-1 ----------
def lastsun(y, m): d = dtm.date(y, m, 31); return d - dtm.timedelta((d.weekday() + 1) % 7)
def eet(u):
    o = np.full(len(u), 120)
    for y in range(2011, 2022):
        a, b = (int(np.datetime64(lastsun(y, m), "D").astype(np.int64)) * 1440 + 60 for m in (3, 10)); o[(u >= a) & (u < b)] = 180
    return u + o
def price(t, p, q):
    i = np.searchsorted(t, q) - 1; j = np.maximum(i, 0); return np.where((i >= 0) & (t[j] >= q - 6), p[j], np.nan)            # last bar that has ended by q, started no more than 6 min before q
F = []
for s in ("EURUSD", "USDJPY"):
    u, p = [], []
    for f in sorted(glob.glob(f"{sys.argv[2]}/{s}_*.csv.gz")):
        for ln in gzip.open(f, "rt").readlines()[1:]:
            c = ln.strip().split(","); q = c[0]; u.append(dtm.date(int(q[6:10]), int(q[0:2]), int(q[3:5])).toordinal() * 1440 + int(q[11:13]) * 60 + int(q[14:16])); p.append(np.log((float(c[4]) + float(c[8])) / 2))
    u = np.array(u) - dtm.date(1970, 1, 1).toordinal() * 1440; p = np.array(p); u, i = np.unique(u, return_index=True); p = p[i]; sv = eet(u); keep = {}
    for a, b in zip(sv.tolist(), p.tolist()): keep[a] = b                                                                        # repeated autumn hour: later bar wins
    sv = np.array(sorted(keep)); p = np.array([keep[a] for a in sv.tolist()]); print(s, "bars", len(sv), "first/last server", np.datetime64(int(sv[0]), "m"), np.datetime64(int(sv[-1]), "m"))
    q = dn[:, None] * 1440 + np.arange(6, 22)[None] * 60; now = price(sv, p, q); F += [now - price(sv, p, q - 60), now - price(sv, p, dn[:, None] * 1440 + 60)]
F = np.stack(F, 2); have = np.isfinite(X).all(2) & np.isfinite(F).all(2); F[np.logical_not(have)] = np.nan; Q = score(F); XF = ["EURUSD 60 นาที", "EURUSD ตั้งแต่ 01:00", "USDJPY 60 นาที", "USDJPY ตั้งแต่ 01:00"]
cx, Tx, Nx, Tr = [], [], [], []
for w in ("06–11", "12–16", "17–21"):
    a, b = WIN[w]; q, z = np.nan_to_num(Q[:, a:b]), np.nan_to_num(Z[:, a:b]); use = (q != 0).any(2); D = np.concatenate([np.ones(z.shape[:2] + (1,)), z], 2); res = np.zeros_like(q)
    for d in range(1, n):
        lo = max(0, d - 250); m = use[lo:d]
        if m.any(1).sum() < 60 or not use[d].any(): continue
        co = np.linalg.lstsq(D[lo:d][m], q[lo:d][m], rcond=None)[0]; res[d] = np.where(q[d] != 0, q[d] - D[d] @ co, 0)
    T, N = stat(res, Y[:, a:b]); Tx.append(T); Nx.append(N); cx += [(w, f) for f in XF]; Tr.append(stat(q, Y[:, a:b])[0])
Tx, Nx, Tr = np.concatenate(Tx, 1), np.concatenate(Nx), np.concatenate(Tr, 1); mx, _ = flips(Tx, 881001); cut = np.quantile(mx, .95); tx = Tx.sum(0) / np.sqrt((Tx ** 2).sum(0)); pv = lambda m, t: (1 + (m >= np.abs(t).max()).sum()) / (len(m) + 1)
print(f"\n[XA-1] max|t| {np.abs(tx).max():.4f} · p {pv(mx, tx):.5f} · cell {cx[int(np.abs(tx).argmax())]}"); r, se, t, det, one, sim = table("XA-1", cx, Tx, Nx, cut); old = {}
for s in open(sys.argv[4], encoding="utf-8").read().splitlines()[1:]: m = re.match(r"(\S+) (.+?): corr (\S+) \(.*?\) · t (\S+) ·", s); old[m[1], m[2]] = float(m[3]), float(m[4])
for i, c in enumerate(cx): print(f"{c[0]} {c[1]}: corr {r[i]:+.5f} (file {old[c][0]:+.4f}) t {t[i]:+.4f} (file {old[c][1]:+.2f}) se {se[i]:.5f} | upper per-cell {one[i]:.5f} simultaneous {sim[i]:.5f} | BE {BE[c[0]]} low {LOW[c[0]]} | detectable {det[i]:.4f}")
dow = (dn + 3) // 7; mon = np.array(DT, "M8[M]").astype(np.int64)
print("[XA-1 post-hoc] week flips p", pv(flips(Tx, 881002, 100000, dow)[0] , (lambda G: G)(tx)), "| month", pv(flips(Tx, 881003, 100000, mon)[0], tx), "(statistic keeps the daily denominator)")
def grouped(T, g, seed):
    _, k = np.unique(g, return_inverse=True); V = np.zeros((k.max() + 1, T.shape[1])); np.add.at(V, k, T); u = V.sum(0) / np.sqrt((V ** 2).sum(0)); m, _ = flips(V, seed, 100000); return np.abs(u).max(), pv(m, u)
print("[XA-1 post-hoc] own denominator per block: week max|t|, p", grouped(Tx, dow, 881004), "| month", grouped(Tx, mon, 881005)); tr = Tr.sum(0) / np.sqrt((Tr ** 2).sum(0)); print("[XA-1 post-hoc] no gold control: max|t|", np.abs(tr).max(), "p", pv(flips(Tr, 881006)[0], tr)); print("sec", round(time.time() - t0))

np.savez(sys.argv[6], T=Tx, N=Nx, dts=DT)
o = np.load(sys.argv[7]); A, B = o["T"], Tx; df = np.flatnonzero((np.abs(A - B) > 1e-12).any(1)); print("days whose contribution differs between min 60 rows and min 60 days:", len(df), DT[df[0]], DT[df[-1]], "row index", df[0], df[-1])
mxx, _ = flips(Tx, 881007); print("other seed p", pv(mxx, tx))
print("cell USDJPY from 01:00, 06-11: t 60 rows", round(float(A[:, 3].sum() / np.sqrt((A[:, 3] ** 2).sum())), 4), "t 60 days", round(float(B[:, 3].sum() / np.sqrt((B[:, 3] ** 2).sum())), 4))
