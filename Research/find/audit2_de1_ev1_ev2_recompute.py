# audit 2 part 4 (2026-12-24) · written by the Engineer reviewer, rerun by Claude with seeds 24122451-53 on .19 · output: audit2_de1_ev1_ev2_recompute.out
# independent recheck of DE-1 from minute bars (2011 warm-up, 2012-2020 events)
import numpy as np, sys
from statistics import NormalDist
B = "/home/dev-ai/trellis-test/"; DD = B + "run_d54e50e/repo/D:/workspace/Doc/T.me/R&D/Gloo/Data/XAUUSD_M1_%d.csv"
rows = []
for y in range(2011, 2021):
    for ln in open(DD % y):
        p = ln.split("\t"); hh, mm = p[1][:5].split(":")
        d = np.datetime64(p[0].replace(".", "-")).astype(int)
        rows.append((d, int(hh) * 60 + int(mm), float(p[2]), float(p[3]), float(p[4]), float(p[5]), float(p[8])))
A = np.array(rows); del rows
day = A[:, 0].astype(int); mi = A[:, 1].astype(int); o, h, l, c = A[:, 2], A[:, 3], A[:, 4], A[:, 5]; sp = A[:, 6] * .01
print("bars", len(A), "sorted", bool((np.diff(day * 1440 + mi) > 0).all()))
ud, st = np.unique(day, return_index=True); en = np.r_[st[1:], len(day)]
rng = np.array([h[a:b].max() - l[a:b].min() for a, b in zip(st, en)])

def pay(q0, e, s, R, fri):
    """long s=1 / short s=-1, enter at close of q0; stop 1R, trail .75R after 1R on closes; time exit 23:00 (Fri 20:00) or last bar"""
    en_ = c[q0] + sp[q0] + .02 if s == 1 else c[q0] - .02
    q = np.arange(q0 + 1, e); k = np.flatnonzero(mi[q] >= (20 if fri else 23) * 60)
    T = k[0] if len(k) else len(q); w = q[:T]
    if T:
        cl = c[w] * s; best = np.maximum.accumulate(np.r_[en_ * s, cl])[:-1]        # best close known before bar
        lev = np.full(T, en_ * s - R); arm = best - en_ * s >= R; lev[arm] = np.maximum(lev[arm], best[arm] - .75 * R)
        lev = np.maximum.accumulate(lev); adv = (l[w] if s == 1 else -h[w]); hit = np.flatnonzero(adv <= lev)
        if len(hit):
            i = hit[0]; px = min(lev[i], o[w[i]] * s) - .03; px = px * s
            return ((px if s == 1 else px + sp[w[i]]) - en_) * s
    z = q[T] if T < len(q) else e - 1
    return ((c[z] if s == 1 else c[z] + sp[z]) - en_) * s

H = list(range(2, 22)); dts = []; Y = []; PR = []; R60 = []; OR = []; yr = []
for j in range(len(ud)):
    ds = str(np.datetime64(int(ud[j]), "D"))
    if j < 14 or ds < "2012": continue
    R = rng[j - 14:j].mean(); a, e = st[j], en[j]; g = np.arange(a, e); g = g[(mi[g] >= 60) & (mi[g] < 1320)]
    if len(g) < 30: continue
    fri = (ud[j] + 4) % 7 == 5; y = np.full(20, np.nan); pr = y.copy(); r6 = y.copy(); op = y.copy(); m = mi[g]
    for s, hr in enumerate(H):
        if fri and hr > 18: continue
        i = np.searchsorted(m, hr * 60) - 1
        if i < (30 if hr < 6 else 240) or m[i] < hr * 60 - 5: continue
        q0 = g[i]; seg = g[:i + 1]; hi, lo = h[seg].max(), l[seg].min()
        y[s] = (pay(q0, e, 1, R, fri) - pay(q0, e, -1, R, fri)) / R
        pr[s] = (c[q0] - lo) / (hi - lo) if hi > lo else .5
        if hr >= 6: r6[s] = (c[q0] - c[g[i - 60]]) / R
        else: op[s] = (c[q0] - o[g[0]]) / R
    dts.append(ds); Y.append(y); PR.append(pr); R60.append(r6); OR.append(op); yr.append(int(ds[:4]))
Y, PR, R60, OR, yr, dts = map(np.array, (Y, PR, R60, OR, yr, dts))
assert yr.min() == 2012 and yr.max() == 2020
Z = [np.load(B + f"probe_de1/step0_e6af5d1/s{i}.npz") for i in range(3)]
D = {k: np.concatenate([z[k] for z in Z]) for k in ("X", "E", "P", "R", "dts")}; q = np.argsort(D["dts"]); D = {k: v[q] for k, v in D.items()}
YN = (D["P"][..., 0] - D["P"][..., 1]) / D["R"][:, None]
print("days mine/project", len(dts), len(D["dts"]), "same dates", bool(np.array_equal(dts, D["dts"].astype(dts.dtype))))
def cmp(n, a, b):
    f, g_ = np.isfinite(a), np.isfinite(b); k = f & g_; print(f"{n}: events mine {f.sum()} project {g_.sum()} both {k.sum()} max|diff| {np.abs(a[k]-b[k]).max():.2e} n>1e-6 {(np.abs(a[k]-b[k])>1e-6).sum()}")
cmp("payoff", Y, YN)
cmp("posrange", PR[:, 4:], D["X"][..., 4]); cmp("ret60", R60[:, 4:], D["X"][..., 2]); cmp("open_ret", OR[:, :4], D["E"][..., 6])
nd = NormalDist().inv_cdf
def score(x):
    z = np.zeros(x.shape)
    for d in range(60, x.shape[0]):
        p = x[max(0, d - 250):d]
        for idx in np.ndindex(x.shape[1:]):
            v = x[(d,) + idx]
            if v != v: continue
            u = p[(slice(None),) + idx]; u = u[u == u]
            if len(u) >= 60: z[(d,) + idx] = nd(((u < v).sum() + .5 * (u == v).sum() + .5) / (len(u) + 1))
    return z
y0 = np.nan_to_num(Y); X = D["X"].copy(); X[..., 4] = PR[:, 4:]; X[..., 2] = R60[:, 4:]; E = D["E"].copy(); E[..., 6] = OR[:, :4]
zx, ze = score(X), score(E); cells = []; T = []
for n, a, b in (("06-21", 6, 21), ("06-11", 6, 11), ("12-16", 12, 16), ("17-21", 17, 21)):
    for k in range(17): cells.append((n, k)); T.append((zx[:, a - 6:b - 5, k] * y0[:, a - 2:b - 1]).sum(1))
for k in range(11): cells.append(("02-05", k)); T.append((ze[:, :, k] * y0[:, :4]).sum(1))
T = np.array(T).T; U = T / np.sqrt((T ** 2).sum(0)); t = U.sum(0); top = np.argsort(-abs(t))[:6]
print("cells", len(cells), "max|t|", round(abs(t).max(), 4), [(cells[i], round(t[i], 3)) for i in top], "(posrange=4 ret60=2)")
i6 = cells.index(("06-11", 4)); print("posrange 06-11 t", round(t[i6], 3), " 17-21 t", round(t[cells.index(('17-21', 4))], 3))
dd = dts.astype("datetime64[D]").astype(int); blocks = {"day": np.arange(len(dts)), "week": np.unique((dd + 3) // 7, return_inverse=True)[1], "month": np.unique(dts.astype("datetime64[M]"), return_inverse=True)[1]}
g = np.random.default_rng(24122451)
for n, b in blocks.items():
    S = np.zeros((b.max() + 1, U.shape[1])); np.add.at(S, b, U); M = []
    for _ in range(100): M.append(abs((g.integers(0, 2, (1000, len(S))) * 2. - 1) @ S).max(1))
    M = np.concatenate(M); print(f"flip by {n}: groups {len(S)} p_family {(1+(M>=abs(t).max()).sum())/(1+len(M)):.4f}  95% {np.quantile(M,.95):.3f}  posrange 06-11 p_family {(1+(M>=abs(t[i6])).sum())/(1+len(M)):.4f}")
i = cells.index(("12-16", 4)); v = T[:, i]
for n, b in blocks.items():
    S = np.zeros((b.max() + 1, U.shape[1])); np.add.at(S, b, U); q_ = (S ** 2).sum(0)
    M = np.concatenate([abs((g.integers(0, 2, (1000, len(S))) * 2. - 1) @ (S / np.sqrt(q_))).max(1) for _ in range(100)]); tg = S.sum(0) / np.sqrt(q_)
    print(f"regrouped {n}: t posrange 12-16 {tg[i]:.3f} max|t| {abs(tg).max():.3f} at {cells[abs(tg).argmax()]} p_family {(1+(M>=abs(tg).max()).sum())/(1+len(M)):.4f} p posrange {(1+(M>=abs(tg[i])).sum())/(1+len(M)):.4f} · median var ratio {np.median(q_):.3f} max {q_.max():.3f}")
print("posrange 12-16 by year sign+", sum(v[yr == y].sum() > 0 for y in range(2012, 2021)), "/9")
sr = np.argsort(-abs(v))
for k in (5, 20): w = np.delete(v, sr[:k]); print(f"drop {k} largest days t {w.sum()/np.sqrt((w**2).sum()):.3f}")

# ---- EV-1 (cells A, D rebuilt; other cells from project npz) and EV-2 (both cells rebuilt)
print("---- EV")
tick = {}
for ln in open(B + "probe_ev1/ticks_a92.csv").read().splitlines()[1:]:
    a_, b_ = ln.split(","); tick[int(np.datetime64(a_.replace(" ", "T"), "m").astype(int))] = float(b_) * .01
absmin = day * 1440 + mi
def pay2(s0, e, s, R, fri):
    """enter at open of bar s0; same stop/trail; returns (to day end, closed at open once 120 minutes passed)"""
    spr = tick.get(int(absmin[s0]), sp[s0]); en_ = o[s0] + spr + .02 if s == 1 else o[s0] - .02
    q = np.arange(s0, e); k = np.flatnonzero(mi[q] >= (20 if fri else 23) * 60); full = len(k) > 0
    T = k[0] if full else len(q); w = q[:T]; cl = c[w] * s
    best = np.maximum.accumulate(np.r_[en_ * s, cl])[:-1]; lev = np.full(T, en_ * s - R); arm = best - en_ * s >= R
    lev[arm] = np.maximum(lev[arm], best[arm] - .75 * R); lev = np.maximum.accumulate(lev)
    hit = np.flatnonzero((l[w] if s == 1 else -h[w]) <= lev)
    if len(hit): i = hit[0]; bar = w[i]; px = (min(lev[i], o[bar] * s) - .03) * s
    else: bar = q[T] if full else e - 1; px = c[bar]
    out = ((px if s == 1 else px + sp[bar]) - en_) * s
    late = np.flatnonzero(absmin[q] >= absmin[s0] + 120)
    if len(late) and q[late[0]] <= bar: z = q[late[0]]; return out, ((o[z] if s == 1 else o[z] + sp[z]) - en_) * s
    return out, out
def dc(cl, dl):
    ev = []; up = dn = None; hi = lo = cl[0]; state = 0
    for i, x in enumerate(cl):
        if state != -1: hi = max(hi, x)
        if state != 1: lo = min(lo, x)
        if state != 1 and x >= lo + dl: state = 1; hi = x; ev.append((i, 1))
        elif state != -1 and x <= hi - dl: state = -1; lo = x; ev.append((i, -1))
    return ev
def cross(cl, per_dir):
    lvl = np.floor(cl / 10 + 1e-9).astype(int); seen = set(); ev = []
    for i in range(1, len(cl)):
        if lvl[i] == lvl[i - 1]: continue
        s = 1 if lvl[i] > lvl[i - 1] else -1; L = lvl[i] if s == 1 else lvl[i] + 1; key = (L, s) if per_dir else L
        if key not in seen: seen.add(key); ev.append((i, s))
    return ev
acc = {k: {} for k in ("A", "D", "F1")}; cnt = dict(A=0, D=0, F1=0); dates = []
for j in range(14, len(ud)):
    if str(np.datetime64(int(ud[j]), "D")) < "2012": continue
    R = rng[j - 14:j].mean(); a, e = st[j], en[j]; g_ = np.arange(a, e); g_ = g_[(mi[g_] >= 60) & (mi[g_] < 1320)]
    if len(g_) < 30: continue
    dates.append(int(ud[j])); fri = (ud[j] + 4) % 7 == 5; cl = c[g_]; m = mi[g_]; am = m < 480; sets = {"A": cross(cl, True), "F1": cross(cl, False), "D": []}
    if am.any() and not am.all():
        r = h[g_][am].max() - l[g_][am].min()
        if r > 0: sets["D"] = [x for x in dc(cl.tolist(), .5 * r) if m[x[0]] >= 480]
    k = np.flatnonzero(mi[a:e] >= (20 if fri else 23) * 60); fin = a + k[0] if len(k) else e - 1
    for n, ev in sets.items():
        tot = np.zeros(2)
        for i, s in ev:
            if not 360 <= m[i] + 1 <= (1080 if fri else 1260): continue
            s0 = g_[i] + 1
            if s0 >= fin or absmin[s0] - absmin[s0 - 1] > 5: continue
            L_, S_ = pay2(s0, e, 1, R, fri), pay2(s0, e, -1, R, fri); cnt[n] += 1
            tot += s * (np.array(L_) - np.array(S_)) / R
        acc[n][int(ud[j])] = tot
def grid(name, idx): return np.array([acc[name][d] for d in idx])
def flips(T, names, seed):
    U = T / np.sqrt((T ** 2).sum(0)); t = U.sum(0); i = abs(t).argmax(); g = np.random.default_rng(seed)
    print("  t:", " ".join(f"{n}={v:.3f}" for n, v in zip(names, t)), "| max", names[i])
    dd = np.array(dates); dt = dd.astype("datetime64[D]")
    for n, b in (("day", np.arange(len(dd))), ("week", np.unique((dd + 3) // 7, return_inverse=True)[1]), ("month", np.unique(dt.astype("datetime64[M]"), return_inverse=True)[1])):
        S = np.zeros((b.max() + 1, U.shape[1])); np.add.at(S, b, U)
        M = np.concatenate([abs((g.integers(0, 2, (1000, len(S))) * 2. - 1) @ S).max(1) for _ in range(400)])
        s1 = S[:, i].sum() / np.sqrt((S[:, i] ** 2).sum())
        print(f"  flip by {n}: groups {len(S)} p_family {(1 + (M >= abs(t[i]) - 1e-9).sum()) / (1 + len(M)):.5f} · t grouped {s1:.3f}")
    v = T[:, i]; r = np.argsort(-abs(v)); print("  drop largest days t", [(k, round(np.delete(v, r[:k]).sum() / np.sqrt((np.delete(v, r[:k]) ** 2).sum()), 3)) for k in (5, 20)])
P1 = np.load(B + "probe_ev1/ev1_a92.npz", allow_pickle=True); P1 = {k: P1[k] for k in P1.files}
KIND = ["A", "A5", "Bpd", "Bas", "D", "E", "C", "Gfix", "Gset"]
assert dates == P1["date"].astype(int).tolist(), "dates differ"; N_ = len(dates)
def proj(Z, k, col): q = Z["kind"] == KIND.index(k); P = Z[col][q]; return np.bincount(Z["j"][q], Z["w"][q] * (P[:, 0] - P[:, 1]) / Z["R"][q], N_)
print("EV-1 events mine A", cnt["A"], "D", cnt["D"], "project A", (P1["kind"] == 0).sum(), "D", (P1["kind"] == 4).sum())
for k in ("A", "D"):
    G = grid(k, dates); print("  max |daily diff|", k, "2h", f"{abs(G[:,1]-proj(P1,k,'two')).max():.2e}", "day", f"{abs(G[:,0]-proj(P1,k,'day')).max():.2e}")
CE = [("A", "two"), ("A", "day"), ("Bpd", "two"), ("Bpd", "day"), ("Bas", "two"), ("Bas", "day"), ("D", "two"), ("D", "day"), ("E", "two"), ("E", "day"), ("C", "day"), ("Gfix", "two"), ("Gset", "two")]
T1_ = np.stack([grid(k, dates)[:, 1 if x == "two" else 0] if k in "AD" else proj(P1, k, x) for k, x in CE] + [P1["F"]], 1)
print("EV-1"); flips(T1_, [k + "/" + x for k, x in CE] + ["F"], 24122452)
P2 = np.load(B + "probe_ev2/real.npz", allow_pickle=True); P2 = {k: P2[k] for k in P2.files}
assert dates == P2["date"].astype(int).tolist(), "dates differ EV-2"
G = grid("F1", dates); print("EV-2 events mine", cnt["F1"], "project", (P2["kind"] == 0).sum(), "max |daily diff| 2h", f"{abs(G[:,1]-proj(P2,'A','two')).max():.2e}", "day", f"{abs(G[:,0]-proj(P2,'A','day')).max():.2e}")
print("EV-2"); flips(G[:, ::-1], ["2h", "day"], 24122453)
