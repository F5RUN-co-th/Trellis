"""AD-4 main (CLAIM-0034): independent recomputation written by the Engineer in the execution review, outside the runner and its record; run it on a copy of the frozen repo. usage: ad4_main_recompute.py <repo> <n frozen draws> <n compared with frozen code>
Shared with the project: load_ctx (M1 reader) and build_rows (19 features, row list). Own: exit walk/payoffs, folds, embargo, quarters, fit (batched), rotation, statistic, p."""
import os, sys, io, time, zlib, hashlib, contextlib
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
R = sys.argv[1]; NF, NC = int(sys.argv[2]), int(sys.argv[3]); os.chdir(R); sys.path.insert(0, R + "/Scripts")
import numpy as np
import brain_v1_run as B, direction_at_real_exit as DR, ad1_card, ad4_card as C
box = {}
def once():
    if "c" not in box: box["c"] = B.load_ctx()
    return box["c"]
def rows_once(ctx):
    if "r" not in box: box["r"] = DR.build_rows(ctx)
    return box["r"]
ad1_card.load_ctx, ad1_card.build_rows = once, rows_once
with contextlib.redirect_stdout(io.StringIO()): ad = C.AD4.__new__(C.AD4); C.AD1.__init__(ad)
ctx, rows = box["c"], box["r"]
print("frozen data_hash", C.data_hash(ad), "closure", C.closure_sha()[:12])
o, h, l, c, sp, day, hour, dow = (ctx[k] for k in ("o", "h", "l", "c", "sp", "day", "hour", "dow"))
def leg(k, d, entry, stop, rng_):
    best, q, sd = entry, k + 1, sp * .01
    out = lambda px, q: ((px - entry) if d == 1 else (entry - px - sd[q]), q)
    while True:
        if day[q] != day[k]:
            gap = o[q] <= stop if d == 1 else o[q] >= stop
            return out(o[q] - .03 * d if gap else o[q], q)
        if (l[q] <= stop) if d == 1 else (h[q] >= stop):
            return out((min(stop, o[q]) if d == 1 else max(stop, o[q])) - .03 * d, q)
        if hour[q] >= (20 if dow[q] == 5 else 23): return out(c[q], q)
        best = max(best, c[q]) if d == 1 else min(best, c[q])
        if (best - entry) * d >= rng_: stop = max(stop, best - rng_) if d == 1 else min(stop, best + rng_)
        q += 1
F = ctx["facts"]; uniq = np.unique(day); PL, PS, RR, hold = [], [], [], []
for r in rows:
    ds = str(np.datetime64(int(uniq[r["dayix"]]), "D")); f = F[ds]; k = ctx["pos"][ds + "T" + f["entry_time"]]; d = int(f["dir"]); hi, lo = ctx["lv"][ds]; rg = hi - lo
    e = {1: o[k] + sp[k] * .01 + .02, -1: o[k] - .02}; st = max(lo, e[1] - rg) if d == 1 else min(hi, e[-1] + rg); dist = abs(e[d] - st)
    res = {d: leg(k, d, e[d], st, rg), -d: leg(k, -d, e[-d], e[-d] + d * dist, rg)}
    PL.append(res[1][0]); PS.append(res[-1][0]); RR.append(rg); hold.append(day[res[d][1]] - day[k])
X = np.array([r["feat"] for r in rows], float); dix = np.array([r["dayix"] for r in rows]); yr = np.array([int(r["yr"]) for r in rows])
pL, pS, RR = map(np.array, (PL, PS, RR)); nemb = int(max(hold))
print("rows", len(rows), "max abs payoff diff own vs frozen", float(np.abs(pL - ad.pL).max()), float(np.abs(pS - ad.pS).max()), "embargo", nemb, ad.Nemb)
rl, rs = pL / RR, pS / RR; years = range(2016, 2021); te = {y: np.where(yr == y)[0] for y in years}; q4 = {y: len(te[y]) // 4 for y in years}; pre = {y: te[y][:3 * q4[y]] for y in years}
g_ = np.random.default_rng(np.random.SeedSequence([20260723, zlib.crc32(b"ad4_v2_main") & 0xffffffff]))
S = np.vstack([np.zeros((1, 5), int), np.array([[g_.integers(0, len(pre[y])) for y in years] for _ in range(NF)])])
def fit_dir(tr, ev, dl):
    mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-9; Z = np.c_[np.ones(len(X)), (X - mu) / sd]; A = Z[tr]; D = dl[tr]; W = np.zeros((A.shape[1], D.shape[1]))
    for _ in range(2000):
        P = 1 / (1 + np.exp(-np.clip(A @ W, -30, 30))); W += .5 * (A.T @ (D * P * (1 - P)) / len(A) - 2e-3 * W)
    return Z[ev] @ W >= 0
t0 = time.time(); stat, segm = [], []; CH = 50
for a in range(0, len(S), CH):
    s = S[a:a + CH]; K = len(s); ix = np.tile(np.arange(len(X))[:, None], (1, K))
    for j, y in enumerate(years): m = len(pre[y]); ix[pre[y]] = pre[y][(np.arange(m)[:, None] + s[:, j][None, :]) % m]
    D = (rl - rs)[ix]; L_, S_ = pL[ix], pS[ix]; tot = np.zeros(K); cnt = 0; sg = np.zeros((3, K)); sc = np.zeros(3)
    for y in years:
        t = te[y]; q = q4[y]; ann = fit_dir(np.where((yr < y) & (dix < dix[t[0]] - nemb))[0], t, D)
        for u in (1, 2, 3):
            pos = np.arange(u * q, (u + 1) * q if u < 3 else len(t)); e = t[pos]; new = fit_dir(np.where(dix < dix[e[0]] - nemb)[0], e, D)
            df = np.where(new, L_[e], S_[e]) - np.where(ann[pos], L_[e], S_[e]); tot += df.sum(0); cnt += len(e); sg[u - 1] += df.sum(0); sc[u - 1] += len(e)
    stat.append(tot / cnt); segm.append(sg / sc[:, None])
v = np.concatenate(stat); sg = np.hstack(segm); print("rows", cnt, "own S1", v[0], "segments", sg[:, 0].tolist(), f"{time.time()-t0:.1f}s for {len(S)} columns")
rng = C._rng("ad4_v2_main", C.PERM_ROOT); w = []
for i in range(NC):
    pm = ad.label_perms(rng, "c1full"); w.append((pm == S[i + 1].tolist(), abs(ad.s1_quart(ad, pm) - v[i + 1])))
print("draws compared with frozen code", NC, "same shifts", all(x[0] for x in w), "max abs diff", max(x[1] for x in w) if w else None)
x = int((v[1:] >= v[0]).sum()); print("null >= S1:", x, "of", NF, "p", (1 + x) / (NF + 1), "null mean", v[1:].mean(), "null q95", np.quantile(v[1:], .95))
