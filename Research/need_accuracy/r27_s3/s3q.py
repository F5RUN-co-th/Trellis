#!/usr/bin/env python3
"""s3q - quote noise: features and label share the last observed price, so the model learns the quote falling back. Fix tried: the label starts one minute after the features end.
Written after seeing quote seeds 411-413 of s3f. FIXED BEFORE RUNNING, seeds 451 and up: SK5 against L5 in quote, paired corr ratio interval above 1; the loss in the clean mix world is reported next to it.
SK5 = 5-minute label from minute 1 to 6 every 5 · SKD5 = D5 with the teacher label from minute 1 to 2 · SK5T = SK5 with score label · all else as s3f. usage: s3q.py run WORLD AMP SEED | sum FILES"""
import sys, numpy as np, s3f as B
R, Y = B.R, B.Y
def run(kind, amp, seed):
    p, o, D, mu = B.world(kind, amp, seed, R.TRAIN + 3); X, v = R.features(o); end = R.TRAIN * Y; at = np.arange(end + 240, len(p) - 61, 5); cD = np.r_[0, np.cumsum(D)]; d5 = (cD[at + 5] - cD[at]) / v[at]
    def say(n, s):
        k = np.abs(s) >= np.quantile(np.abs(s), .99); a = at[k]; sg = np.sign(s[k]); r = sg * (p[a + 5] - p[a]); d = sg * (cD[a + 5] - cD[a]); print(f"SK|{kind} {amp}|{seed}|{n}|{np.corrcoef(s, d5)[0, 1]:.5f}|{d.mean() / r.std():.5f}", flush=True)
    for n, f in B.labels(o, X, v, end, {"L5": 0, "D5": 0, "O5": D}): say(n, f(X[at]))
    i = np.arange(300, end - 60, 5); z = (o[i + 6] - o[i + 1]) / v[i] / 5 ** .5; say("SK5", B.pr(B.fit(X[i], np.clip(z, -5, 5), 5), X[at])); nu, s = B.tfit(z); say("SK5T", B.pr(B.fit(X[i], B.scorelab(z, nu, s), 5), X[at]))
    o1 = np.r_[o[1:], o[-1]]; f = dict(B.labels(o1, X, v, end, {"D5": 0}))["D5"]; say("SKD5", f(X[at]))
    x = np.diff(o[300:end]) / v[300:end - 1]; print(f"SIGN|{kind}|{seed}|lag one correlation of one-minute steps {np.corrcoef(x[1:], x[:-1])[0, 1]:.4f}", flush=True)
def total(files):
    G = {}
    for f in files:
        for x in open(f, encoding="utf-8"):
            if x.startswith("SIGN"): print(x.strip())
            if x.startswith("SK|"): q = x.strip().split("|"); G.setdefault(q[1], {}).setdefault(q[3], {})[q[2]] = [float(q[4]), float(q[5])]
    from statistics import NormalDist
    for w, d in G.items():
        S = sorted(set.intersection(*[set(e) for e in d.values()])); b = np.array([d["L5"][s] for s in S]); T = {3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571}.get(len(S), 1.96)
        for n, e in d.items(): a = np.array([e[s] for s in S]); r = np.log(a[:, 0] / b[:, 0]); h = T * r.std(ddof=1) / len(S) ** .5; g = a[:, 1] - b[:, 1]; print(f"{w} · {n} · corr {a[:, 0].mean():.3f} · against L5 x{np.exp(r.mean()):.3f} [{np.exp(r.mean() - h):.3f}, {np.exp(r.mean() + h):.3f}] · drift g top 1% {a[:, 1].mean():.3f} (diff {g.mean():+.3f}+-{T * g.std(ddof=1) / len(S) ** .5:.3f}) · seeds {len(S)} (t interval)")
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv[1:]
    if a[0] == "run": run(a[1], float(a[2]), int(a[3]))
    else: total(a[1:])
