#!/usr/bin/env python3
"""s3r - world where the rule changes (turn, half life one year): refit every half year on the last five years, older data weighted down. Simulated only.
Written after seeing seed 411 of turn in s3f (fixed fit gives about 0.02), so this is exploration, seeds 441 and up. Reported: corr with the true drift of the next 5 minutes in the half year after each refit.
usage: s3r.py run SEED | sum FILES"""
import sys, numpy as np, s3f as B
R, Y = B.R, B.Y
def run(seed):
    p, o, D, mu = B.world("turn", .08, seed, 7); X, v = R.features(o); cD = np.r_[0, np.cumsum(D)]; got = {}
    for part in range(4):
        end = 5 * Y + part * Y // 2; at = np.arange(end + 240, min(end + Y // 2, len(p) - 61), 5); d5 = (cD[at + 5] - cD[at]) / v[at]
        for h in (None, 2., 1., .5):
            if h == 2.: continue
            want = {"L5": 0} if h == .5 else {"L5": 0, "O5": D}
            if h == 1.: want["D5"] = 0
            for n, f in B.labels(o, X, v, end, want, start=end - 5 * Y + 300, w=h): c = np.corrcoef(f(X[at]), d5)[0, 1]; got.setdefault((n, h), []).append(c); print(f"REFIT|{seed}|{n}|{h}|{part}|{c:.4f}", flush=True)
def total(files):
    G = {}
    for f in files:
        for x in open(f, encoding="utf-8"):
            if x.startswith("REFIT|"): _, s, n, h, q, c = x.strip().split("|"); G.setdefault((n, h), {}).setdefault(s, []).append(float(c))
    for k, d in G.items(): a = np.array([np.mean(x) for x in d.values()]); print(f"turn 0.08 · {k[0]} · half life {k[1]} years · corr {a.mean():.3f} +-{1.96 * a.std(ddof=1) / len(a) ** .5:.3f} · seeds {len(a)} · each {np.round(a, 3)}")
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv[1:]
    if a[0] == "run": run(int(a[1]))
    else: total(a[1:])
