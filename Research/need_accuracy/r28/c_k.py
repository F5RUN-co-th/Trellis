#!/usr/bin/env python3
"""c_k.py - Claude's own recomputation of the Engineer's K1 and K2 (M14, 28 Dec 2026). Reads saved synthetic responses and the saved MA-1 result only; no prices.
usage: c_k.py <folder t3> <ma1_test.out>
K1 bound of C60 C15 C240 P for every response world x extra nuisance (none, X1 cube, X2 quiet, both), revision-2 interval, plus coverage of the widest form with target and nuisance planted together.
K2 share of the late speed-up contrast (F high 20% minus F low 20%, windows 15 and 60) explained by the linear terms L1-L5, fitted with and without the F cells."""
import glob, os, re, sys
import numpy as np
T, GOLD = sys.argv[1:3]; NUI = ["L1", "L2", "L3", "L4", "L5", "B15", "B60", "TK"]; TG = {"C60": "P", "C15": "P", "C240": "P", "P": "C60"}; Z = 3.45
def load(k, lo, hi): return [np.load(f) for f in sorted(glob.glob(os.path.join(T, "resp", f"w{k}_*.npz"))) if lo <= int(f[:-4].split("_")[-1]) <= hi]
W = {1: load(1, 102, 117), 2: load(2, 302, 313), 3: load(3, 502, 509)}; cells = [str(x) for x in W[1][0]["cells"]]; ix = {str(r): i for i, r in enumerate(W[1][0]["regs"])}
print("files", {k: len(v) for k, v in W.items()}, "regions", list(ix)); h15 = np.array([c.endswith("ถือ 15") for c in cells]); isF = np.array([" F " in c for c in cells])
R = {k: np.mean([f["U"]/f["N"][:, None]/f["S"][:, None] for f in v], 0) for k, v in W.items()}; CR = {k: np.mean([np.corrcoef(f["D"].T) for f in v], 0) for k, v in W.items()}
G = {}
for l in open(GOLD, encoding="utf-8"):
    m = re.match(r"(ค .+? ถือ \d+) · (\d+) ไม้ · แกว่ง ([\d.]+) bp.*?· g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]", l)
    if m and m[1] in cells: G[m[1]] = (float(m[4]), (float(m[6])-float(m[5]))/2/Z)
assert len(G) == 96, len(G); g, se = np.array([G[c] for c in cells]).T
def fit(g, se, c, use, w):
    A = R[w][np.ix_(use, [ix[x] for x in c])]; V = CR[w][np.ix_(use, use)]*np.outer(se[use], se[use]); V = V+.25*np.diag(np.diag(V)); S = np.linalg.solve(V, A); H = np.linalg.inv(A.T@S); return H@(S.T@g[..., use].T), H
def wide(e, s): q = np.stack([(e+v*1.96*s)/k for v in (-1, 1) for k in (.7, 1.3)]); return q.min(0), q.max(0)
EX = {"none": [], "+cube": ["X1"], "+quiet": ["X2"], "+both": ["X1", "X2"]}
print("K1 centre and largest size of the revision-2 interval")
for tg in TG:
    for w in W:
        o = []
        for n, x in EX.items(): b, H = fit(g, se, [tg]+NUI+[TG[tg]]+x, h15, w); lo, hi = wide(b[0], H[0, 0]**.5); o.append(f"{n} {b[0]:+.3f} max {max(-lo, hi):.3f}")
        print(f"  {tg} world {w}: "+" | ".join(o))
print("K1 coverage, response world 1, both extras in the fit, data from world 2 and 3 with target and X1, X2, L1 planted together")
rng = np.random.default_rng(77)
for tg in TG:
    for w in (2, 3):
        o = []
        for a in (-.1, 0., .1):
            hit = []
            for f in W[w]:
                D = f["D"].astype(float); s = rng.integers(0, 2, (60, len(D)))*2-1; pl = {tg: a, "X1": -.05, "X2": -.05, "L1": -.03}; y = (s@D+sum(v*f["U"][:, ix[k]] for k, v in pl.items()))/f["N"]/f["S"]; e = np.sqrt((D**2).sum(0))/f["N"]/f["S"]
                b, H = fit(y, e, [tg]+NUI+[TG[tg]]+["X1", "X2"], h15, 1); lo, hi = wide(b[0], H[0, 0]**.5); hit.append(((lo <= a) & (a <= hi)).mean())
            o.append(f"{a:+.2f}:{np.mean(hit):.3f}")
        print(f"  {tg} data world {w}: "+" ".join(o))
print("K2 share of the contrast explained by L1-L5"); pr = [(i, cells.index(c.replace("มาก", "น้อย"))) for i, c in enumerate(cells) if " F " in c and "มาก 20%" in c]
C = np.zeros((len(pr), 96)); C[range(len(pr)), [a for a, _ in pr]] = 1; C[range(len(pr)), [b for _, b in pr]] = -1; print("  contrasts", [cells[a][2:] for a, _ in pr]); full = (C@g).mean(); L = ["L1", "L2", "L3", "L4", "L5"]
for w in W:
    for nm, use in (("no F cells", ~isF), ("all cells", isF | True)):
        for n, x in EX.items():
            c = NUI+["C60", "P"]+x; b, H = fit(g, se, c, use, w); r = (C@R[w][:, [ix[k] for k in L]]).mean(0); v = r@b[:5]; print(f"  world {w} {nm} {n}: share {v/full:.2f} se {(r@H[:5, :5]@r)**.5/abs(full):.2f} (contrast {full:+.4f})")
