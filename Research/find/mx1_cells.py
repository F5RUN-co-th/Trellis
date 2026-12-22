import sys, numpy as np
sys.path.insert(0, "Scripts"); sys.stdout.reconfigure(encoding="utf-8"); import mx1_macro_trend as M; F, T = M.F, M.T
yr, R, start, k = M.load("../data"); E, m = M.center(R, start); vol = T.vols(E[0]); i = T.days(R.shape[1]); Y = yr[i + 2]; g = np.random.default_rng(int(sys.argv[1]))
def fit(D, G, y):
    Z = np.concatenate([np.ones(G.shape[:-1] + (1,)), G], -1); V = np.stack([D, y], -1); Zt = np.swapaxes(Z, -1, -2); e = V - Z @ (np.linalg.pinv(Zt @ Z, rcond=1e-10, hermitian=True) @ (Zt @ V)); q = e[..., 0] * e[..., 1]; n = np.sqrt((q ** 2).sum(-1)); return np.where(n > 1e-9, q.sum(-1) / np.maximum(n, 1e-9), 0.)
def cells(Q):
    Z, X, y = M.parts(Q, vol); w, f = [], []
    for j, s in enumerate(start):
        S = F.signs(F.level(Q[..., 2 + j, :]), i)
        w += [fit(S[..., s:, q], Z[..., s:, :], y[..., s:]) for q in range(3)]
        for a in range(1980, 2020, 5):
            c = np.flatnonzero((Y >= a) & (Y < a + 5) & (np.arange(len(Y)) >= s))
            if len(c) > 250: f.append(fit(X[..., c, j], Z[..., c, :], y[..., c])); (a == 2015 and Q.ndim == 2) and last.append(len(f) - 1)
    return np.stack(w, -1), np.stack(f, -1)
last = []; w0, f0 = cells(R); W, G = zip(*[cells(M.flip(E, m, g, 40)) for _ in range(25)]); W, G = np.concatenate(W), np.concatenate(G); a = [q for q in range(len(f0)) if q not in last]; p = lambda n, o: round(float((1 + (n >= o).sum()) / (len(n) + 1)), 4); mx = lambda v: np.abs(v).max(-1)
print("cells", len(w0), len(f0), "| max windows", mx(w0).round(2), p(mx(W), mx(w0)), "| max 5y", mx(f0).round(2), p(mx(G), mx(f0)), "| all", p(np.maximum(mx(W), mx(G)), max(mx(w0), mx(f0))), "| sum t2 5y", p((G ** 2).sum(-1), (f0 ** 2).sum()), "| without 2015-16", p((G[:, a] ** 2).sum(-1), (f0[a] ** 2).sum()), "n", len(G))
