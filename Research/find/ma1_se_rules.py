# Independent rebuild of MA-1 rule cells + robustness of signal cells. SIM-SEARCH gold M1 2012-2020. No import of card code.
import sys, os, math, numpy as np
from statistics import NormalDist
src, npz = sys.argv[1:3]; DAY = 1440; PRICE, COST = 4132.477, .39
T, V = [], []
for y in range(2012, 2021):
    with open(os.path.join(src, f"XAUUSD_M1_{y}.csv")) as f:
        for l in f:
            c = l.rstrip("\n").split("\t")
            if len(c) < 9 or not c[0][:4].isdigit(): continue
            assert int(c[0][:4]) == y
            T.append(c[0].replace(".", "-") + "T" + c[1][:5]); V.append((c[2], c[5], c[6], c[8]))
t = np.array(T, "datetime64[m]").astype(np.int64); V = np.array(V, float); bid, bcl, tick, sp = V[:, 0], V[:, 1], V[:, 2], V[:, 3] * .01
del T; n = len(t); o = bid + sp / 2; c = bcl + sp / 2; lc = np.log(c); r = np.zeros(n); r[1:] = lc[1:] - lc[:-1]
print("bars", n, "span", np.datetime64(int(t[0]), "m"), np.datetime64(int(t[-1]), "m"))
cs = lambda x: np.concatenate([[0.], np.cumsum(x)]); C2, CA = cs(r * r), cs(np.abs(r))
usual = np.full(n, np.nan); mod = t % DAY
for m in range(DAY):
    q = np.flatnonzero(mod == m)
    if len(q) <= 20: continue
    s = cs(tick[q]); i = np.arange(20, len(q)); g = t[q[i]] - t[q[i - 20]] <= 40 * DAY; usual[q[i[g]]] = (s[i[g]] - s[i[g] - 20]) / 20
fin = np.isfinite(usual); CF, CT, CU = cs(fin * 1.), cs(np.where(fin, tick, 0)), cs(np.where(fin, usual, 0))
dec = np.unique(t // 15) * 15 + 15; k = np.searchsorted(t, dec, "left") - 1; dd = (dec - 1) // DAY; ud = np.unique(dd); lo = np.searchsorted(dd, ud); hi = np.searchsorted(dd, ud, "right")
def past(x, q):
    out = np.full(len(x), np.nan)
    for j in range(60, len(ud)):
        h = x[lo[j - 60]:hi[j - 1]]; h = h[~np.isnan(h)]
        if len(h) >= 500: out[lo[j]:hi[j]] = np.quantile(h, q)
    return out
def state(w):
    a = k - w + 1; ok = (a >= DAY + 1) & (dec - t[k] <= 5) & (t[k] - t[np.maximum(a - 1, 0)] <= 1.2 * w); i = np.flatnonzero(ok); A, K = a[i], k[i]
    F = {z: np.full(len(dec), np.nan) for z in ("net", "dist", "A", "B", "C", "F")}
    v = np.sqrt((C2[A] - C2[A - DAY]) / DAY); net = lc[K] - lc[A - 1]; tot = CA[K + 1] - CA[A]; rv = np.sqrt((C2[K + 1] - C2[A]) / w); th = lc[K] - lc[K - w // 3]
    with np.errstate(all="ignore"):
        tot = np.where(tot > 1e-15, tot, np.nan); F["net"][i] = np.where(np.abs(net) < 5e-13, 0, net); F["dist"][i] = np.abs(net) / v / math.sqrt(w)
        F["A"][i] = np.where((CF[K + 1] - CF[A]) / w >= .9 - 1e-9, np.log((CT[K + 1] - CT[A]) / (CU[K + 1] - CU[A])), np.nan); F["B"][i] = np.log(np.where(rv > 1e-15, rv, np.nan) / v); F["C"][i] = np.abs(net) / tot; F["F"][i] = np.sign(F["net"][i]) * th / tot
    far = F["dist"] >= past(F["dist"], .5); return F, far
i0 = np.searchsorted(t, dec); good = i0 < n; i0 = np.minimum(i0, n - 1); ent = t[i0]; good &= ent - dec <= 5
def out(hold):
    j = np.searchsorted(t, ent + hold); g = good & (j < n); j = np.minimum(j, n - 1); return j, g & (t[j] - ent - hold <= 5) & (t[j] // DAY == ent // DAY)
def seq(a, z):
    keep, free = [], -1
    for i in range(len(a)):
        if a[i] >= free: keep.append(i); free = z[i]
    return np.array(keep)
L = np.load(npz); names = [str(x) for x in L["names"]]; S = {w: state(w) for w in (15, 60, 240)}; tag = {"A": "A tick", "B": "B ผันผวน", "C": "C เรียบ", "F": "F ลำดับ"}
print("\n== 1. independent rule signals vs layer1.npz (all A B C F cells)"); worst = 0; tot_bad = 0
for w in S:
    F, far = S[w]
    for z in "ABCF":
        x = np.where(far, F[z], np.nan)
        for gname, q, up in (("มาก 20%", .8, 1), ("มาก 2%", .98, 1), ("น้อย 20%", .2, 0)):
            e = past(x, q); hit = (x >= e) if up else (x <= e)
            for hold in (15, 60):
                j, g = out(hold); s = np.sign(F["net"]); m = np.flatnonzero(hit & g & (np.nan_to_num(s) != 0)); nm = f"ค {tag[z]} {gname} หน้าต่าง {w} ถือ {hold}"; h = names.index(nm); a = ent[m]; kk = seq(a, t[j[m]]); gg = s[m][kk] * (o[j[m]][kk] / o[i0[m]][kk] - 1); sd = math.sqrt((gg ** 2).mean()); my = gg.mean() / sd
                La = L[f"{h}_a"]; side = L[f"{h}_side"]; common = np.intersect1d(a, La); diff = len(a) + len(La) - 2 * len(common); flip = 1 if my > 0 else -1; ma = dict(zip(a.tolist(), (s[m] * flip).tolist())); sb = sum(ma[q0] != s0 for q0, s0 in zip(La.tolist(), side.tolist()) if q0 in ma); tr = len(np.setxor1d(a[kk], L[f"{h}_t_a"])); d = abs(abs(my) - float(L["g"][h])); worst = max(worst, d); tot_bad += diff + sb
                if diff or sb or d > 1e-6 or float(L["p"][h]) <= .05: print(f"{nm}: signals {len(a)} vs {len(La)} differ {diff} side differ {sb} trades {len(kk)} vs {len(L[f'{h}_t_a'])} differ {tr} g {my:+.4f} vs |{float(L['g'][h]):.4f}| p {float(L['p'][h]):.4f}")
print("worst |dg|", worst, "total signal/side mismatches", tot_bad)
print("\n== 2. prediction (15 min window, hold 15): share of the run given back"); far15 = np.abs(S[15][0]["net"]); days = np.unique(t // DAY); R = []
for q in ("ค A tick มาก 20% หน้าต่าง 15 ถือ 15", "ค A tick น้อย 20% หน้าต่าง 15 ถือ 15"):
    h = names.index(q); a = L[f"{h}_t_a"]; ii = np.searchsorted(ent, a); s = np.sign(S[15][0]["net"][ii]); z = L[f"{h}_t_z"]; g = s * (o[np.searchsorted(t, z)] / o[np.searchsorted(t, a)] - 1); d = np.searchsorted(days, a // DAY); y, f = np.bincount(d, g, len(days)), np.bincount(d, far15[ii], len(days)); m = y.sum() / f.sum(); R.append((m, (y - m * f) / f.sum(), g, far15[ii], a)); print(q, "ratio %+.4f" % m, "mean run bp %.2f" % (far15[ii].mean() * 1e4), "mean after bp %+.3f" % (g.mean() * 1e4), "g %+.4f" % (g.mean() / math.sqrt((g ** 2).mean())))
def tell(m, e, n_): se = math.sqrt((e ** 2).sum()); print(f"{n_}: {m:+.4f} one-sided95 {1.645*se:.4f} two-sided p {math.erfc(abs(m)/se/math.sqrt(2)):.4f}")
tell(R[0][0], R[0][1], "high"); tell(R[1][0], R[1][1], "low"); tell(R[0][0] - R[1][0], R[0][1] - R[1][1], "high-low")
yrs = lambda a: (a // DAY).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
print("high-low by year:", " ".join(f"{y}:{(lambda u,v:u-v)(*(x[2][yrs(x[4])==y].sum()/x[3][yrs(x[4])==y].sum() for x in R)):+.3f}" for y in range(2012, 2021)))
print("\n== 3. robustness, family of 108 re-flipped each time")
D0 = []; at = lambda q: np.searchsorted(t, q); X = []
for h in range(108): a, z, s = L[f"{h}_t_a"], L[f"{h}_t_z"], L[f"{h}_t_s"]; X.append((at(a), at(z), s, np.searchsorted(days, a // DAY), a, z))
sig = [h for h in range(108) if float(L["p"][h]) <= .05]; sig.sort(key=lambda h: float(L["p"][h])); wk = np.unique((days + 3) // 7, return_inverse=True)[1]
def fam(G, rng, block, reps=20000):
    D = np.stack([np.bincount(b, g, len(days)) for b, g in G], 1)
    if block: E = np.zeros((wk.max() + 1, 108)); np.add.at(E, wk, D); D = E
    U = D / np.sqrt((D ** 2).sum(0)); M = np.concatenate([np.abs((rng.integers(0, 2, (500, len(U))) * 2. - 1) @ U).max(1) for _ in range(reps // 500)]); return U.sum(0), M
def report(name, G):
    T, M = fam(G, np.random.default_rng(7), 0); TW, MW = fam(G, np.random.default_rng(8), 1); print(f"{name} [crit {np.quantile(M,.95):.2f}] " + " | ".join(f"{G[h][1].mean()*1e4:+.3f}bp g{G[h][1].mean()/math.sqrt((G[h][1]**2).mean()):+.3f} p{np.sign(T[h])*(1+(M>=abs(T[h])).sum())/(len(M)+1):+.4f} w{(1+(MW>=abs(TW[h])).sum())/(len(MW)+1):.4f}" for h in sig) + f" | cells p<=.05: {sum((M>=abs(v)).mean()<=.05 for v in T)}", flush=True)
print("cells:", [names[h] for h in sig])
def var(f): return [(d, s * f(ia, iz)) for ia, iz, s, d, a, z in X]
ask = bid + sp; pm = bid + np.r_[sp[0], sp[:-1]] / 2; cp = np.r_[c[0], c[:-1]]
report("mid (card)", var(lambda i, j: o[j] / o[i] - 1)); report("bid only", var(lambda i, j: bid[j] / bid[i] - 1)); report("ask only", var(lambda i, j: ask[j] / ask[i] - 1)); report("mid, spread of previous minute", var(lambda i, j: pm[j] / pm[i] - 1)); report("mid close of previous minute", var(lambda i, j: cp[j] / cp[i] - 1)); report("enter mid close of first minute", var(lambda i, j: o[j] / c[i] - 1))
for q in (1, 2, 3, 5, 10): report(f"entry late {q}, exit fixed", [(d, s * (o[iz] / o[np.minimum(at(a + q), iz)] - 1)) for ia, iz, s, d, a, z in X])
for q in (1, 5): report(f"entry and exit both late {q}", [(d, s * (o[np.minimum(at(z + q), n - 1)] / o[np.minimum(at(a + q), n - 1)] - 1)) for ia, iz, s, d, a, z in X])
yy = yrs(days * DAY); mo = (days).astype("datetime64[D]").astype("datetime64[M]").astype(str); base = var(lambda i, j: o[j] / o[i] - 1)
for nm, keep in (("without 2020", yy < 2020), ("without Mar-Apr 2020", ~np.isin(mo, ["2020-03", "2020-04"])), ("2012-2016", yy < 2017), ("2017-2020", yy > 2016)): report(nm, [(d[keep[d]], g[keep[d]]) for d, g in base])
report("winsor 1% each tail", [(d, np.clip(g, *np.quantile(g, (.01, .99)))) for d, g in base])
print("\nprofile bp by minutes held (exit at open, entry fixed):")
for h in sig:
    ia, iz, s, d, a, z = X[h]; H = int(L["hold"][h]); print(names[h], " ".join(f"{m}:{(s*(o[np.minimum(at(a+m), iz)]/o[ia]-1)).mean()*1e4:+.3f}" for m in (1, 2, 3, 5, 10, 15, 30, 45, 60) if m <= H), "| win %.2f%%" % (100 * (s * (o[iz] / o[ia] - 1) > 0).mean()), "median bp %+.3f" % (np.median(s * (o[iz] / o[ia] - 1)) * 1e4), "| spread then: mean %.2f median %.2f bp" % ((sp[ia] / o[ia]).mean() * 1e4, np.median(sp[ia] / o[ia]) * 1e4), "| net paying that spread %+.3f bp" % ((s * (o[iz] / o[ia] - 1)).mean() * 1e4 - ((sp[ia] + sp[iz]) / 2 / o[ia]).mean() * 1e4))
print("overlap of trades (share of row in column):"); 
for h in sig: print(names[h], " ".join(f"{np.isin(X[h][4], X[q][4]).mean():.0%}" for q in sig))
print("\n== 4. claim numbers"); crit = float(L["crit"]); g, se, need, Sd = (L[q] for q in ("g", "se", "need", "S")); up = g + crit * se; be = COST / (Sd * PRICE); net = g * Sd * PRICE - COST
h = int(np.argmax(np.abs(g))); print("max |g|", names[h], g[h], "need", need[h], "| need min", need.min(), "| max up/need", (up / need).max(), names[int(np.argmax(up / need))], "| max g/need", (g / need).max(), names[int(np.argmax(g/need))]); print("up>=breakeven", (up >= be).sum(), "| up<breakeven", (up < be).sum(), "| lower bound >= breakeven", (g - crit * se >= be).sum(), "| net>0", (net > 0).sum(), "| p>.05 & net>0", ((net > 0) & (L["p"] > .05)).sum())
print("breakeven with learnt-side negative cells:", sum(1 for q in range(108) if g[q] < 0), "cells g<0")
cdf = NormalDist().cdf; ruin = lambda m, s, k_, C: cdf((-C - m * k_) / (s * k_ ** .5)) + math.exp(max(-700., min(700, -2 * C * m / s ** 2))) * cdf((-C + m * k_) / (s * k_ ** .5)); span = (t[-1] - t[0]) / DAY / 365.25
h = names.index("วิธี ข รวมตลาด ถือ 60"); N = len(X[h][0]); per = N / (span - 1); s_ = Sd[h] * PRICE
def cap(m):
    if m <= 0: return float("inf")
    a_, b_ = 0., 1e6
    for _ in range(60): q = (a_ + b_) / 2; a_, b_ = (q, b_) if ruin(m, s_, 5 * per, q) > .02 else (a_, q)
    return b_
for nm, m in (("point", net[h]), ("upper joint", up[h] * s_ - COST), ("lower joint", (g[h] - crit * se[h]) * s_ - COST), ("upper single 95%", (g[h] + 1.96 * se[h]) * s_ - COST), ("lower single 95%", (g[h] - 1.96 * se[h]) * s_ - COST)): print(f"method-b hold60 {nm}: net ${m:+.3f}/trade ${m*per:+.0f}/yr ruin@100 {ruin(m, s_, 5*per, 100):.0%} capital {cap(m):.0f}")
b = np.bincount(X[h][3], base[h][1], len(days)) * PRICE - np.bincount(X[h][3], minlength=len(days)) * COST; print("net t (daily)", b.sum() / math.sqrt((b ** 2).sum()), "trades/yr", per, "sd $", s_)
