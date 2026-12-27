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

def reach(st, z, K=100.):
    f, m, v, lo = stats(st, z); return bool(((lo > 0) & (2 * lo * K / v >= 3.912)).any())
D = {w: load(w) for w in ("mix", "rare", "decay")}; M = D["mix"]; TR = [s for s in M if s < 209]; TE = [s for s in M if s > 209]; pool = sum(M[s]["st"] for s in TR); wd = lambda d, s: (d[s]["W"], d[s]["D"])
print("F. does any cell reach the 2% line at $100? pooled z1.645", reach(pool, 1.645), "z0", reach(pool, 0), "| one seed z1.645", sum(reach(M[s]["st"], 1.645) for s in TE), "z0", sum(reach(M[s]["st"], 0) for s in TE), "of 32")
f, m, v, lo = stats(pool, 1.645); j = int(np.argmax(lo / v)); print("   pooled fallback cell", C[j], "2*lo*100/var =", round(2 * lo[j] * 100 / v[j], 2), "needed 3.912; with the centre", round(2 * m[j] * 100 / v[j], 2), "; lowest capital that reaches the line", next(K for K in GR if reach(pool, 1.645, K)))
need = [next((K for K in GR if reach(M[s]["st"], 1.645, K)), None) for s in TE]; print("   one seed: lowest capital that reaches the line, sorted", sorted(need, key=lambda x: x or 9e9))
fx = lambda j: np.full(len(GR), j); FM = {s: np.array([sim([wd(M, s)], fx(j), one, 2000) for j in range(48)]) for s in TE}
def table(d, src, tgt, F, lab):
    print(lab, "sources", len(src), "targets", len(tgt)); base = None; un = {}
    for k, z, only in (("lower bound picks", 1.645, 0), ("centre picks", 0, 0), ("centre picks, enter only if lower bound of the pick > 0", 0, 1), ("lower bound picks, enter only if line reached", 1.645, 2), ("centre picks, enter only if line reached", 0, 2)):
        out = []
        for s in src:
            st = d[s]["st"]; f, m, v, lo = stats(st, 1.645); j = int(pol(st, z, 1)[0][at(100)])
            if j >= 0 and ((only == 1 and lo[j] <= 0) or (only == 2 and not reach(st, z))): j = -1
            out.append([np.nan] * 2 if j < 0 else np.mean([F[t][j, :2] for t in tgt if t != s], 0))
        o = np.array(out); ok = ~np.isnan(o[:, 0]); un[k] = o; base = o if base is None else base; b = ok & ~np.isnan(base[:, 0])
        print(f"   {k:58s} enters {ok.sum()}/{len(src)} ruin {np.nanmean(o[:,0]) if ok.any() else 0:.2%} worst {np.nanmax(o[:,0]) if ok.any() else 0:.1%} median$ {np.nanmean(o[:,1]) if ok.any() else 0:.0f}" + (f" | same sources, minus first row: ruin {ci((o-base)[b,0]*100)} median {ci((o-base)[b,1])}" if b.sum() > 2 else ""), flush=True)
table(M, TE, TE, FM, "G. mix 211-242"); table(M, TR, TE, FM, "G. mix sources 201-208")
for w in ("rare", "decay"): d = D[w]; S = list(d); F = {s: np.array([sim([wd(d, s)], fx(j), one, 1000) for j in range(48)]) for s in S}; table(d, S, S, F, "G. " + w)
print("H. is a weak measured seed only 7-year luck? fake 7-year records drawn in 4-week blocks from all 32 seeds, pooled cell"); g = np.random.default_rng(5); W = np.stack([M[s]["W"][j] for s in TE]); Q = np.stack([M[s]["D"][j] for s in TE]); r = []
for _ in range(480):
    s, i = g.integers(0, 32, 88), g.integers(0, 349, 88); a = np.concatenate([W[x, y:y + 4] for x, y in zip(s, i)]); b = np.concatenate([Q[x, y:y + 4] for x, y in zip(s, i)]); r.append(sim([(a[None], b[None])], fx(0), one, 1000, seed=int(g.integers(1e9)))[0])
r = np.array(r); x = np.array([FM[s][j, 0] for s in TE]); print(f"   fake records: mean ruin {r.mean():.2%}, 32-record average 95% range {np.quantile(r[g.integers(0,480,(4000,32))].mean(1),[.025,.975])}, largest of 32: middle {np.median(r[g.integers(0,480,(4000,32))].max(1)):.1%} 95th {np.quantile(r[g.integers(0,480,(4000,32))].max(1),.95):.1%} | real: mean {x.mean():.2%} max {x.max():.1%}, without worst seed {np.sort(x)[:-1].mean():.2%}")
print("I. both-policy median$ by seed", [round(sim([wd(M, s)], *pol(pool, 1.645, 50), 1000)[1]) for s in TE])
