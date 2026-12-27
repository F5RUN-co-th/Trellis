# independent recomputation of r22 results; own policy and path code, own random numbers; reads saved seed files only
import numpy as np, glob, time
P = "/home/dev-ai/trellis-test/probe_r22/out2/"; T0 = time.time()
HO, RA, QU = (3, 5, 8, 15), ("str", "mon", "sur"), (3, 1, .3, .1); C = [(h, r, q) for h in HO for r in RA for q in QU]
GR = list(range(5, 400, 5)) + list(range(400, 5001, 50)); GRa = np.array(GR, float)
def load(w): return {int(f[-7:-4]): dict(np.load(f)) for f in sorted(glob.glob(P + w + "_*.npz"))}
def stats(st, z, need=3.912, mu=None):
    n, a, b, y = st.T.astype(float); m = a / n; v = b / n - m ** 2; lo = (m if mu is None else mu) - z * np.sqrt(v / n); return n / y, m, v, lo
def pol(st, z, lots, need=3.912, mu=None, allow=None):
    f, m, v, lo = stats(st, z, mu=mu); lo = lo.copy(); 
    if allow is not None: lo[~allow] = -1e9
    cell, lot = [], []
    for K in GR:
        best = None
        for j in range(48):
            if lo[j] <= 0: continue
            L = min(lots, int(np.floor(2 * lo[j] * K / (need * v[j]) + 1e-12)))
            if L >= 1 and (best is None or L * lo[j] * f[j] > best[0] + 1e-12): best = (L * lo[j] * f[j], j, L)
        if best: cell.append(best[1]); lot.append(best[2])
        else: j = int(np.argmax(lo / v)); cell.append(j if lo[j] > 0 else -1); lot.append(1)
    return np.array(cell), np.array(lot)
def sim(worlds, cell, lot, n=4000, seed=77):
    """worlds = list of (W, D): each 4-week block starts in a random world of the list and a random week"""
    g = np.random.default_rng(seed); nw = worlds[0][0].shape[1]; W = np.stack([np.vstack([a, np.zeros(nw)]) for a, _ in worlds]); D = np.stack([np.vstack([b, np.zeros(nw)]) for _, b in worlds])
    K = np.full(n, 100.); dead = np.zeros(n, bool)
    for b in range(63):
        s = g.integers(0, len(worlds), n); i = g.integers(0, nw - 3, n)
        for h in range(4):
            j = np.clip(np.searchsorted(GRa, K, "right") - 1, 0, len(GRa) - 1); c, L = cell[j], lot[j]; dead |= K + L * D[s, c, i + h] <= 0; K = np.where(dead, 0, K + L * W[s, c, i + h])
    return dead.mean(), (np.median(K) - 100) / 5, (K.mean() - 100) / 5
ci = lambda x: f"{np.mean(x):.4g} +-{1.96 * np.std(x, ddof=1) / len(x) ** .5:.2g}"
one = np.ones(len(GR), int); at = lambda K: int(np.searchsorted(GRa, K, "right") - 1); L100 = np.maximum(1, GRa // 100).astype(int)
def four(st, z): 
    t, _ = pol(st, z, 1); J, L = pol(st, z, 50); fx = np.full(len(GR), t[at(100)]); return dict(single=(fx, one), singlelot=(fx, L100), cells=(t, one), both=(J, L))
def show(lab, R):
    for k in R: r = np.array(R[k]); b = np.array(R["single"]); print(f"  {lab} {k:9s} ruin% {ci(r[:,0]*100)} max {r[:,0].max()*100:.1f} median$ {ci(r[:,1])} (middle seed {np.median(r[:,1]):.0f}) mean$ {ci(r[:,2])} | diff ruin {ci((r-b)[:,0]*100)} median {ci((r-b)[:,1])}", flush=True)
print("A. recomputation"); M = None
for w in ("mix", "rare", "decay", "null"):
    d = load(w); S = sorted(d); tr = [s for s in S if s < 209]; te = [s for s in S if s > 209]; X = four(sum(d[s]["st"] for s in tr), 1.645); print(w, len(tr), len(te), "single cell", C[X["single"][0][0]] if X["single"][0][0] >= 0 else None, d[S[0]]["W"].shape)
    if X["single"][0][0] >= 0: show("pooled8", {k: [sim([(d[s]["W"], d[s]["D"])], *X[k]) for s in te] for k in X})
    Q = {s: four(d[te[i - 1]]["st"], 1.645) for i, s in enumerate(te)}; print("  enters from one seed", np.mean([Q[s]["single"][0][0] >= 0 for s in te])); show("one    ", {k: [sim([(d[s]["W"], d[s]["D"])], *Q[s][k]) for s in te] for k in X})
    if w == "mix": M, TR, TE, PX = d, tr, te, X
print("t", round(time.time() - T0))
WD = {s: (M[s]["W"], M[s]["D"]) for s in TE}; ALL = list(WD.values()); st = np.array([M[s]["st"] for s in TE]); m = st[..., 1] / st[..., 0]; se = np.sqrt((st[..., 2] / st[..., 0] - m ** 2) / st[..., 0])
print("B. every fixed cell on the 32 seeds: trades/yr, mean per trade, spread ratio, avg ruin over seeds, ruin when weeks from all 32 are mixed, avg median$, seeds where chosen from that seed alone")
ch = [int(pol(M[s]["st"], 1.645, 1)[0][at(100)]) for s in TE]; F = np.zeros((48, 32, 3)); mixd = np.zeros((48, 3))
for j in range(48):
    f = np.full(len(GR), j)
    for i, s in enumerate(TE): F[j, i] = sim([WD[s]], f, one, 2000)
    mixd[j] = sim(ALL, f, one); print(f"  {C[j]} n {st[:,j,0].mean()/7:.0f} mean {m[:,j].mean():+.3f} ratio {m[:,j].std(ddof=1)/se[:,j].mean():.2f} ruin {F[j,:,0].mean():.2%} max {F[j,:,0].max():.1%} mixed {mixd[j,0]:.2%} median {F[j,:,1].mean():.0f} chosen {ch.count(j)}", flush=True)
A = F[:, :, 0]; print("best cell per seed in hindsight, ruin:", ci(A.min(0) * 100), " worst seed", A.min(0).max(), "; best single cell for all", C[A.mean(1).argmin()], A.mean(1).min())
for lim in (.05, .1): print(f"seeds where the pooled choice ruins above {lim:.0%}:", [(TE[i], round(A[PX['single'][0][0], i], 3), "lowest over cells with n>30", round(A[:, i].min(), 3), "share of 0.1% cells above", np.mean(A[[k for k in range(48) if C[k][2] == .1], i] > lim)) for i in range(32) if A[PX['single'][0][0], i] > lim])
B = np.array([[A[ch[a], b] for b in range(32)] for a in range(32)]); off = ~np.eye(32, dtype=bool); print("C. chosen from one seed (row) measured on another (column), single cell: mean over all ordered pairs", B[off].mean(), "chain only", np.mean([B[i - 1, i] for i in range(32)]))
mu = B.mean(); r, c = B.mean(1) - mu, B.mean(0) - mu; e = B - mu - r[:, None] - c; tot = ((B - mu) ** 2).sum(); print(f"   share of spread: choice {32*(r**2).sum()/tot:.1%} measured seed {32*(c**2).sum()/tot:.1%} both together {(e**2).sum()/tot:.1%}")
pc = int(PX["single"][0][0]); y = np.array([mixd[k, 0] for k in ch]); print(f"D. 2x2 ruin: pooled choice/mixed weeks {mixd[pc,0]:.2%} | pooled/per seed {A[pc].mean():.2%} | one-seed choice/mixed weeks {y.mean():.2%} | one-seed/per seed {B[off].mean():.2%}"); print("t", round(time.time() - T0))
print("E. ways of choosing from one seed (looked at after results were known); each source measured on the 31 others, single cell unless stated")
q = np.array([c[2] for c in C]); G = np.array([[1. * (c[0] == h) for h in HO[1:]] + [1. * (c[1] == r) for r in RA[1:]] + [1. * (c[2] == k) for k in QU[1:]] + [1.] for c in C])
def shrink(s, full=False):
    n, a, b, _ = s.T.astype(float); x = a / n; v = (b / n - x * x) / n; w = 1 / v; fit = G @ np.linalg.solve((G * w[:, None]).T @ G, (G * w[:, None]).T @ x); t2 = max(0, np.mean((x - fit) ** 2 - v)) ; return fit if full else fit + (x - fit) * t2 / (t2 + v)
W = {"baseline z1.645": lambda s: pol(s, 1.645, 1), "z 3.08": lambda s: pol(s, 3.08, 1), "shrink to group": lambda s: pol(s, 1.645, 1, mu=shrink(s)), "group fit only": lambda s: pol(s, 1.645, 1, mu=shrink(s, True)), "only 0.1%": lambda s: pol(s, 1.645, 1, allow=q == .1), "only 0.1% hold 5": lambda s: pol(s, 1.645, 1, allow=(q == .1) & (np.array([c[0] for c in C]) == 5)), "line x2": lambda s: pol(s, 1.645, 1, need=7.824), "lowest risk (max lo/var)": lambda s: pol(s, 1.645, 1, need=1e9), "lowest risk z0": lambda s: pol(s, 0, 1, need=1e9)}
for k, f in W.items():
    h = [int(f(M[s]["st"])[0][at(100)]) for s in TE]; inn = [i for i in range(32) if h[i] >= 0]
    if not inn: print(" ", k, "never enters"); continue
    a = np.array([[F[h[i], b] for b in range(32) if b != i] for i in inn]); u = a[..., 0].mean(1); print(f"  {k:26s} enters {len(inn)}/32 ruin {ci(u*100)} worst source {u.max():.1%} mixed {np.mean([mixd[h[i],0] for i in inn]):.2%} median$ {ci(a[...,1].mean(1))}  cells {len(set(h)-{-1})} share 0.1% {np.mean([C[h[i]][2]==.1 for i in inn]):.0%}")
print("  fixed in advance:", *[f"{C[j]} {A[j].mean():.2%}/${F[j,:,1].mean():.0f}" for j in range(48) if C[j][2] == .1], sep="\n    ")
for lab, need in (("capital policy both", 3.912), ("both line x2", 7.824)):
    r = np.array([sim([WD[TE[(i + 1) % 32]]], *pol(M[s]["st"], 1.645, 50, need=need), n=2000) for i, s in enumerate(TE)]); print(f"  {lab}: ruin {ci(r[:,0]*100)} median {ci(r[:,1])}")
print("t", round(time.time() - T0))
