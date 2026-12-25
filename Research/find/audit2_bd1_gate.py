# BD-1 gate diagnosis. sign-flipped draws only; never calls observed or test
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, bd1_big_day as X
M = X.M; _y, R, st, _k = M.load(sys.argv[2])
def boom(*a): raise SystemExit("blocked")
M.observed = X.test = boom
g = np.random.default_rng(X.SEED); A = M.null(R, st, g, 20000); B = M.null(R, st, g, 10000); cut = np.quantile(A, .95); print(f"replay of gate draws: cut {cut:.5f} hits {(B > cut).sum()} of 10000", flush=True)
N = int(sys.argv[3]); L = M.null(R, st, np.random.default_rng(909004), N); q = np.quantile(L, .95); np.savez(sys.argv[4], A=A, B=B, L=L)
print(f"independent {N} draws: q95 {q:.4f} · size at gate cut {(L > cut).mean():.5f} (se {np.sqrt(.05 * .95 / N):.5f}) · gate 10000 exceed fine q95: {(B > q).mean():.4f} · gate 20000 exceed fine q95: {(A > q).mean():.4f}")
P = np.r_[A, B, L]; r = np.random.default_rng(1); f = []
for _ in range(20000): a, b = r.choice(P, 20000), r.choice(P, 10000); f.append((b > np.quantile(a, .95)).mean() > .05 + 2 * np.sqrt(.05 * .95 * (1 / 10000 + 1 / 20000)))
print(f"chance this row fails with nothing wrong: {np.mean(f):.4f}")
# deliberately wrong statistic: outcome window starts at the event day itself, so the gold cells see their own event. does the row notice?
i = X.days(R.shape[-1]); s0 = X.S.first(st)
def wrong(Q, vol, start):
    c = X.F.level(Q[..., 0, :]); o = []
    for j, H in X.CELL: y = (c[..., i + H] - c[..., i - 1]) / vol[i - X.T.V]; q = X.events(Q, j, s0[j]) * (y - y.mean(-1, keepdims=True)); o.append(q.sum(-1) / np.sqrt(X.var(q, H)))
    return np.stack(o, -1)
M.stats = wrong; g = np.random.default_rng(909005); A = M.null(R, st, g, 20000); B = M.null(R, st, g, 10000); cw = np.quantile(A, .95)
print(f"wrong (look-ahead) statistic: cut {cw:.2f} · no-signal row {(B > cw).mean():.4f} vs ceiling 0.0553 · its draws above the correct cut {q:.2f}: {(B > q).mean():.4f}")
