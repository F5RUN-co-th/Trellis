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
print("K2 share of the contrast explained by L1-L5"); pr = [(i, cells.index(c.replace("มาก", "น้อย"))) for i, c in enumerate(cells) if " F " in c and "มาก 20%" in c and "หน้าต่าง 240" not in c]
C = np.zeros((len(pr), 96)); C[range(len(pr)), [a for a, _ in pr]] = 1; C[range(len(pr)), [b for _, b in pr]] = -1; print("  contrasts", [cells[a][2:] for a, _ in pr]); full = (C@g).mean(); L = ["L1", "L2", "L3", "L4", "L5"]
for w in W:
    for nm, use in (("no F cells", ~isF), ("all cells", isF | True)):
        for n, x in EX.items():
            c = NUI+["C60", "P"]+x; b, H = fit(g, se, c, use, w); o = []
            for q, k in (("5-min fade only", 1), ("all five fades", 5)): r = (C@R[w][:, [ix[y] for y in L[:k]]]).mean(0); o.append(f"{q} {r@b[:k]/full:.2f} se {(r@H[:k, :k]@r)**.5/abs(full):.2f}")
            print(f"  world {w} {nm} {n}: "+" | ".join(o)+f" (contrast {full:+.4f}, 5-min strength {b[0]:+.3f})")
