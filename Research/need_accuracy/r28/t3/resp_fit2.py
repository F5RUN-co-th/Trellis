#!/usr/bin/env python3
"""t3 resp_fit.py - uses the files of resp.py; criteria are in resp.py. Written before any validation result was seen.
REVISION 2, written after `valid` failed (3) for C60, C240, P in the second world (size wrong by 20-26%, no false signal) and BEFORE the gold step was ever run:
 the 95% interval becomes the union of (estimate +- 1.96 se)/k for k from 0.7 to 1.3. PASS = on new seeds of world 2 and a new world 3 (slower and weaker clusters, steeper day, tick over-tied, t4 tails),
 coverage >= 95% at planted 0, +-0.05, +-0.10, +-0.175 and criterion (4) as before. A target that fails is not bounded. No further revision.
usage: resp_fit.py design | valid | gold <saved ma1_test.out>   (gold only after valid)"""
import glob, os, re, sys
import numpy as np
from scipy.stats import chi2
HERE = os.path.dirname(os.path.abspath(__file__)); NUI = ["L1", "L2", "L3", "L4", "L5", "B15", "B60", "TK"]; TG = {"C60": "P", "C15": "P", "C240": "P", "P": "C60"}
Z = 3.45                                                                                                                                 # critical value printed in ma1_test.out
def load(kind, lo, hi): return [np.load(f) for f in sorted(glob.glob(os.path.join(HERE, "resp", f"w{kind}_*.npz"))) if lo <= int(f[:-4].split("_")[-1]) <= hi]
des = load(1, 102, 117); assert len(des) == 16; cells = [str(x) for x in des[0]["cells"]]; regs = [str(x) for x in des[0]["regs"]]; ix = {r: i for i, r in enumerate(regs)}
RS = np.stack([f["U"]/f["N"][:, None]/f["S"][:, None] for f in des]); R = RS.mean(0)                                                       # seeds x cells x regions: g per unit strength
CR = np.mean([np.corrcoef(f["D"].T) for f in des], 0); h15 = np.array([c.endswith("ถือ 15") for c in cells]); SE = np.mean([np.sqrt((f["D"].astype(float)**2).sum(0))/f["N"]/f["S"] for f in des], 0)
def fit(g, se, target, use, alone=False):
    """-> estimate and standard error of the target strength, misfit chi2 p"""
    c = [target] if alone else [target]+NUI+[TG[target]]; A = R[np.ix_(use, [ix[x] for x in c])]; V = CR[np.ix_(use, use)]*np.outer(se[use], se[use]); V = V+.25*np.diag(np.diag(V)); W = np.linalg.solve(V, A); H = np.linalg.inv(A.T@W); b = H@(W.T@g[..., use].T)
    e = g[use].T-A@b if g.ndim == 1 else None; p = chi2.sf(e@np.linalg.solve(V, e), use.sum()-len(c)) if e is not None else np.nan; return b[0], np.sqrt(H[0, 0]), p, dict(zip(c, zip(np.atleast_1d(b.T if g.ndim == 1 else b[:, 0]), np.sqrt(np.diag(H)))))
def wide(e, s): q = np.stack([(e+v*1.96*s)/k for v in (-1, 1) for k in (.7, 1.3)]); return q.min(0), q.max(0)
def draws(files, plant, rng, n=100):
    """g of all cells in fresh worlds: whole-day signs of the outcome flipped at random, planted effect added after the flip"""
    G, E = [], []
    for f in files:
        D = f["D"].astype(float); s = rng.integers(0, 2, (n, len(D)))*2-1; tot = s@D+sum(a*f["U"][:, ix[r]] for r, a in plant.items()); G.append(tot/f["N"]/f["S"]); E.append(np.sqrt((D**2).sum(0))/f["N"]/f["S"])
    return G, E
def recover(files, plant, target, rng, use):
    est, sd = [], []
    for g, se in zip(*draws(files, plant, rng)): b, s, _, _ = fit(g, se, target, use); est.append(b); sd.append(np.full(len(b), s))
    e, s = np.concatenate(est), np.concatenate(sd); return e.mean(), e.std(), s.mean(), e, s
if sys.argv[1] == "design":
    print(f"design seeds {len(des)} · cells {len(cells)} · regions {regs}\nresponse = change of cell g per planted strength 1.0 (x 0.175 for the planted size); 'hits' = hold-15 cells moved >= 2 se at 0.175 with the same sign in all seeds")
    for r in regs:
        x = R[:, ix[r]]; same = (np.sign(RS[:, :, ix[r]]) == np.sign(x)).all(0); hit = same & (np.abs(x)*.175 >= 2*SE); o = np.argsort(-np.abs(x)*hit)[:4]; print(f"{r:5s} hold15 hits {int((hit & h15).sum()):2d}/48 hold60 hits {int((hit & ~h15).sum()):2d}/48 max|resp| {np.abs(x[h15]).max():.3f} seed sd {RS[:, h15, ix[r]].std(0).max():.3f} | "+" ; ".join(f"{cells[i][2:]} {x[i]:+.2f}" for i in o if hit[i]))
    print("F cells, response to C60 / L1 / L3 / P:"); [print("  ", cells[i], " ".join(f"{R[i, ix[r]]:+.3f}" for r in ("C60", "L1", "L3", "P"))) for i in range(96) if " F " in cells[i] and "20%" in cells[i]]
    for tg in TG:
        for nm, use in (("48 cells", h15), ("96 cells", h15 | True)): _, s, _, _ = fit(np.zeros(96), SE, tg, use); _, s1, _, _ = fit(np.zeros(96), SE, tg, use, True); print(f"{tg} {nm}: half width of 95% interval, joint {1.96*s:.3f}, alone {1.96*s1:.3f}")
elif sys.argv[1] == "valid2":
    rng = np.random.default_rng(2813); sets = (("world 2 new seeds", load(2, 402, 409)), ("world 3", load(3, 502, 509))); assert all(len(f) == 8 for _, f in sets)
    for tg in TG:
        good = True
        for nm, files in sets:
            for a in (0, .05, -.05, .1, -.1, .175, -.175):
                m, sd, se, e, s = recover(files, {tg: a}, tg, rng, h15); lo, hi = wide(e, s); cov = ((lo <= a) & (a <= hi)).mean(); good &= cov >= .95; print(f"{tg} {nm} planted {a:+.3f}: mean {m:+.3f} coverage {cov:.3f} {'ok' if cov >= .95 else 'FAIL'}")
            for r in ("L1", "L3"):
                for a in (-.05, -.10): m, sd, se, e, s = recover(files, {r: a}, tg, rng, h15); f = (np.abs(e) > 1.96*s).mean(); k = abs(m) <= .02 and f <= .08; good &= k; print(f"{tg} {nm} only {r} {a:+.2f}: mean {m:+.3f} excludes 0 in {f:.3f} {'ok' if k else 'FAIL'}")
        print(f"== {tg}: {'VALID under revision 2' if good else 'NOT VALID'}")
elif sys.argv[1] == "valid":
    rng = np.random.default_rng(2812); sets = (("same world", load(1, 202, 213), .92), ("second world", load(2, 302, 313), .90)); assert all(len(f) == 12 for _, f, _ in sets)
    for tg in TG:
        for nm, files, need in sets:
            for a in (0, .1, -.1, .175, -.175): m, sd, se, e, s = recover(files, {tg: a}, tg, rng, h15); cov = (np.abs(e-a) <= 1.96*s).mean(); print(f"(3) {tg} {nm} planted {a:+.3f}: mean {m:+.3f} bias {m-a:+.3f} spread {sd:.3f} stated se {se:.3f} coverage {cov:.3f} {'ok' if abs(m-a) <= max(.02, .15*abs(a)) and cov >= need else 'FAIL'}")
            for r in ("L1", "L3"):
                for a in (-.05, -.10): m, sd, se, e, s = recover(files, {r: a}, tg, rng, h15); f = (np.abs(e) > 1.96*s).mean(); print(f"(4) {tg} {nm} only {r} {a:+.2f}: mean estimate {m:+.3f} excludes 0 in {f:.3f} {'ok' if abs(m) <= .02 and f <= .08 else 'FAIL'}")
            for r in ("X1", "X2", "V"): m, sd, se, e, s = recover(files, {r: -.10}, tg, rng, h15); print(f"(challenge) {tg} {nm} only {r} -0.10: mean estimate {m:+.3f} excludes 0 in {(np.abs(e) > 1.96*s).mean():.3f}")
else:
    G = {}
    for l in open(sys.argv[2], encoding="utf-8"):
        m = re.match(r"(ค .+? ถือ \d+) · (\d+) ไม้ · แกว่ง ([\d.]+) bp.*?· g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]", l)
        if m and m[1] in cells: assert m[1] not in G; G[m[1]] = (float(m[4]), (float(m[6])-float(m[5]))/2/Z)
    assert len(G) == 96, len(G); g, se = np.array([G[c] for c in cells]).T; print("gold se / synthetic se, median", f"{np.median(se/SE):.2f}")
    for tg in TG:
        for nm, use in (("48 cells", h15), ("96 cells", h15 | True)):
            for al in (False, True): b, s, p, al2 = fit(g, se, tg, use, al); print(f"{tg} {nm} {'alone' if al else 'joint'}: {b:+.3f} [{b-1.96*s:+.3f}, {b+1.96*s:+.3f}] largest size {max(abs(b-1.96*s), abs(b+1.96*s)):.3f} revision-2 interval [{wide(b, s)[0]:+.3f}, {wide(b, s)[1]:+.3f}] misfit p {p:.3f}" + ("" if al else " | "+" ".join(f"{k} {x:+.3f}({y:.3f})" for k, (x, y) in list(al2.items())[1:])))
    P3 = np.concatenate([f["p3"] for f in load(1, 202, 213)+load(2, 302, 313)+load(2, 402, 409)+load(3, 502, 509)], 1); gr = des[0]["grid"]; print("IN-1 k=3 M15 hold 60 every trade, gold g -0.001: share of synthetic draws at or below it, by planted |P|:", " ".join(f"{a:.3f}:{(q <= -.001).mean():.3f}(mean {q.mean():+.3f})" for a, q in zip(gr, P3)))
