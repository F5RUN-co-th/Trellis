import sys, numpy as np, se22b as S, r20_label as R, r20_match as M
def go(kind, amp, seed, test=8, cost=(.39, .95)):
    """draft-2 rule: label 5 every 5, decide every 5, top 1%, hold 5, cut from previous year, 7 scored years; entry late 0/1/2 min; also 0.1%"""
    p, mu = S.world(kind, amp, seed, 5 + test); X, v = R.features(p); end = 5 * M.Y; at = np.arange(end + 240, len(p) - 61, 5); yr = np.minimum((at - end) // M.Y, test - 1)
    a2 = np.arange(end + 240, len(p) - 61, 15); s = M.train(X, v, p, end, 15, 15).predict(X[a2], num_threads=1); k = np.abs(s) >= np.quantile(np.abs(s), .99); unit = 5.04 / (p[a2[k] + 15] - p[a2[k]]).std()
    s = M.train(X, v, p, end, 5, 5).predict(X[at], num_threads=1); w = np.abs(s)
    for q in (.01, .001):
        cut = np.array([np.inf] + [np.quantile(w[yr == y - 1], 1 - q) for y in range(1, test)])[yr]; k = M.take(w - cut, at, 5, 0); sg = np.sign(s[k]); r = [sg * (p[at[k] + 5] - p[at[k] + d]) * unit for d in (0, 1, 2)]; sd = r[0].std(); m = r[0].mean()
        wk = at[k] // 6900; W = np.unique(wk); g = np.random.default_rng(1); num = np.bincount(wk - wk.min(), r[0]); n = np.bincount(wk - wk.min()); sq = np.bincount(wk - wk.min(), r[0] ** 2); bs = []
        for _ in range(1000): i = g.integers(0, len(num), len(num)); N = n[i].sum(); mm = num[i].sum() / N; bs.append([mm] + [(mm - c) / (sq[i].sum() / N - mm * mm) / .01956 for c in cost])
        lo, hi = np.percentile(bs, [2.5, 97.5], 0); out = []
        for j, c in enumerate(cost): sv = (m - c) / sd ** 2 / .01956; out.append("PASS" if sv >= 1 and lo[0] > c and r[1].mean() >= m / 2 else "CLOSE" if hi[j + 1] < 1 else "UNKNOWN")
        print(f"RULE|{kind} {amp}|{seed}|{q}|{len(k)}|g {m/sd:.4f}|late {r[1].mean()/m:.2f} {r[2].mean()/m:.2f}|" + "|".join(out), flush=True)
go(sys.argv[1], float(sys.argv[2]), int(sys.argv[3]))
