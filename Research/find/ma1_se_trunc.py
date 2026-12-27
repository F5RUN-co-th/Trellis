# Lookahead check of the pooled-market method: cut all three markets at a moment, relearn, signals before the cut must not change. Uses the card's code (read only copy in try/).
import sys, numpy as np
sys.path.insert(0, "/home/dev-ai/trellis-test/probe_ma1/try/Research/need_accuracy")
import r12_cells as X
folder, fx, npz = sys.argv[1:4]; print("core sha", X.code_sha()); t, B, P, Ms = X.load(folder, fx); L = np.load(npz); names = [str(x) for x in L["names"]]
full = X.cells(Ms, "ข")[0]
for n, x in full.items():
    i = names.index("วิธี " + n); print(n, "full rerun equals layer1:", all(np.array_equal(a, L[f"{i}_{k}"]) for a, k in zip(x["sig"][:3], ("a", "z", "side"))), len(x["sig"][0]), flush=True)
F = np.load(fx)
for cut in ("2015-08-12T11:07", "2018-01-03T09:22", "2019-05-21T14:37"):
    c = int(np.datetime64(cut, "m").astype(np.int64)); k = t < c; M = [X.gold(t[k], P[:, k])]
    for s in ("EURUSD", "USDJPY"): u, p = F[s + "_t"], F[s + "_p"]; q = (u >= t[0]) & (u < c); M.append(X.market(u[q], p[q], np.unique(u[q] // 15 * 15) + 15))
    got = X.cells(M, "ข")[0]
    for n, x in got.items():
        h = x["sig"][3]; lim = c - h - 6; a, z, s = x["sig"][:3]; A, Z, S = full[n]["sig"][:3]; m, m2 = a < lim, A < lim; same = np.array_equal(a[m], A[m2]) and np.array_equal(s[m], S[m2]) and np.array_equal(z[m], Z[m2]); last = (A[m2] >= c - 30 * 1440).sum(); print(cut, n, "signals before cut", m.sum(), m2.sum(), "identical", same, "| in last 30 days", int(last), "| set difference", len(np.setxor1d(a[m], A[m2])), flush=True)
