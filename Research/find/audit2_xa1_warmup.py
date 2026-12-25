# audit 2 part 2 (2026-12-24) · written by the Engineer reviewer, code separate from the project · where a 60-row minimum differs from the frozen 60-day minimum
# -*- coding: utf-8 -*-
"""where do the 60-row and 60-day warm-ups differ (same plain OLS), and how much does p move when the first scored days are dropped"""
import numpy as np
a, b = np.load("T.npz"), np.load("Tx4.npz"); A, B, d = a["Tx"], b["T"], b["dts"]; k = np.flatnonzero((np.abs(A - B) > 1e-9).any(1)); print("days that differ", len(k), d[k[0]], d[k[-1]])
t = lambda T: T.sum(0) / np.sqrt((T ** 2).sum(0))
def p(T, seed=883001, N=200000):
    U = T / np.sqrt((T ** 2).sum(0)); g = np.random.default_rng(seed); m = np.concatenate([np.abs(np.where(g.random((500, len(U))) < .5, -1., 1.) @ U).max(1) for _ in range(N // 500)]); s = np.abs(t(T)).max(); return round(float(s), 4), round(float((1 + (m >= s).sum()) / (N + 1)), 5)
print("frozen rule (60 days)", p(B)); print("60 rows", p(A)); s = np.flatnonzero((B != 0).any(1))[0]; print("first scored day, frozen", d[s], "row", s, "| 60 rows", d[np.flatnonzero((A != 0).any(1))[0]])
for lo in (120, 180, 250, 310): print("only days from row", lo, d[lo], "frozen", p(B[lo:]), "60 rows", p(A[lo:]))
