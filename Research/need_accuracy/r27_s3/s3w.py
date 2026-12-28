"""s3w - is D5 bad in the changing world because its teacher for the newest years was fitted on the oldest years? Same seeds and refit dates as s3r, folds = alternate weeks instead of two time halves. Exploration. Half life one year.
usage: s3w.py SEED"""
import sys, numpy as np, s3f as B
R, Y = B.R, B.Y; seed = int(sys.argv[1]); p, o, D, mu = B.world("turn", .08, seed, 7); X, v = R.features(o); cD = np.r_[0, np.cumsum(D)]
for part in range(4):
    end = 5 * Y + part * Y // 2; at = np.arange(end + 240, min(end + Y // 2, len(p) - 61), 5); d5 = (cD[at + 5] - cD[at]) / v[at]; i = np.arange(end - 5 * Y + 300, end - 60); z = (o[i + 1] - o[i]) / v[i]; y = B.scorelab(z, *B.tfit(z)); W = lambda k: .5 ** ((end - k) / Y)
    f = (i // 6900) % 2; q = i % 6900; clear = (q >= 300) & (q < 6900 - 300); e = np.full(len(o), np.nan)
    for a in (0, 1): k = (f == a) & clear; b = B.fit(X[i[k]], y[k], 1, W(i[k])); e[i[f != a]] = B.pr(b, X[i[f != a]])
    j = i[:-5][::2]; s = B.pr(B.fit(X[j], sum(e[j + h] for h in range(5)), 2, W(j)), X[at]); print(f"REFIT|{seed}|D5weeks|1.0|{part}|{np.corrcoef(s, d5)[0, 1]:.4f}", flush=True)
