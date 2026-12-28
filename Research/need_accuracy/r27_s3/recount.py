# independent recount of S3 from raw lines only. Makes no prices, imports nothing from s3*.
# ruin formula: Brownian motion with drift m*n and variance v*n a year, chance to touch -$100 within 5 years
import numpy as np
from math import exp, sqrt
from statistics import NormalDist
F = NormalDist().cdf; B = "/home/dev-ai/trellis-test/probe_r27/s3/"; T23, T3 = 2.0687, 3.1824
D = {}
for s in range(501, 525):
    for l in open(B + "out7/mix_%d.txt" % s, encoding="utf-8"):
        q = l.strip().split("|")
        if q[0] == "USE": assert int(q[2]) == s; D.setdefault(tuple(q[3:7]), {})[s] = [float(x) for x in q[7:]]
A = {k: np.array([v[s] for s in range(501, 525)]) for k, v in D.items()}
print("cells", len(A), "seeds per cell", sorted({len(v) for v in D.values()}))
def ci(x, t=T23): x = np.asarray(x, float); h = t * x.std(ddof=1) / sqrt(len(x)); return "%.3f [%.3f, %.3f]" % (x.mean(), x.mean() - h, x.mean() + h)
def hit(m, v, n): n = 5 * n; s = sqrt(v * n); return 100 * (F((-100 - m * n) / s) + exp(min(50, -200 * m / v)) * F((-100 + m * n) / s))
usd = lambda a, c=.39, i=3: a[:, 0] * (a[:, i] - c)
L1, L5, D1 = A["L5", "1", "700", "1"], A["L5", "5", "700", "1"], A["D5", "1", "700", "1"]
print("(a1) paired dollars drift", ci(usd(L1) - usd(L5)), "| by result", ci(usd(L1, i=1) - usd(L5, i=1)))
print("(a2) resampled ruin %", ci(100 * L1[:, 7])); print("(a3) dollars drift", ci(usd(L1)), "| by result", ci(usd(L1, i=1)))
print("D5 minus L5 every minute, dollars", ci(usd(D1) - usd(L1)), "| gain in g", round((L1[:, 3] / L1[:, 2] ** .5).mean() / (L5[:, 3] / L5[:, 2] ** .5).mean(), 3))
for nm, a in (("L5 every 1", L1), ("D5 every 1", D1), ("L5 every 5", L5)):
    for c, i in ((.39, 7), (.28, 8), (.55, 9)):
        x, y, z = 100 * a[:, i], np.array([hit(r[1] - c, r[2], r[0]) for r in a]), np.array([hit(r[3] - c, r[2], r[0]) for r in a])
        print("(b) %s cost %.2f: resampled %s | formula, realised mean %s | formula, true drift %s | seeds above 2%%: %d, %d, %d | resampled minus true-drift %s" % (nm, c, ci(x), ci(y), ci(z), (x > 2).sum(), (y > 2).sum(), (z > 2).sum(), ci(x - z)))
print("    log-correlation, resampled ruin with luck (result minus drift per trade), L5 every 1: %.2f" % np.corrcoef(np.log(L1[:, 7] + .0005), L1[:, 1] - L1[:, 3])[0, 1])
print("    sd over seeds per trade: result %.4f, drift %.4f, expected from luck alone %.4f" % (L1[:, 1].std(ddof=1), L1[:, 3].std(ddof=1), np.sqrt(L1[:, 2] / (6 * L1[:, 0])).mean()))
for w in ("quote", "mix"):
    G = {}
    for s in range(451, 455):
        for l in open(B + "out4/%s_%d.txt" % (w, s), encoding="utf-8"):
            q = l.strip().split("|")
            if q[0] == "SK": G.setdefault(q[3], []).append((float(q[4]), float(q[5])))
    G = {k: np.array(v) for k, v in G.items()}; assert all(len(v) == 4 for v in G.values())
    for n, a, b in (("delay alone SK5/L5", "SK5", "L5"), ("D5 alone D5/L5", "D5", "L5"), ("both SKD5/L5", "SKD5", "L5"), ("both over delay alone SKD5/SK5", "SKD5", "SK5"), ("both over D5 alone SKD5/D5", "SKD5", "D5")):
        r = np.log(G[a][:, 0] / G[b][:, 0]); h = T3 * r.std(ddof=1) / 2; print("(c) %s %s x%.3f [%.3f, %.3f] | strength top 1%% difference %s" % (w, n, exp(r.mean()), exp(r.mean() - h), exp(r.mean() + h), ci(G[a][:, 1] - G[b][:, 1], T3)))
