"""s3x - paired errors missing from sum_confirm2.out, from the same raw files. Not used for the verdict. usage: s3x.py FILES"""
import sys, numpy as np
sys.stdout.reconfigure(encoding="utf-8"); K, F, q95 = {}, {}, 2.0687
for f in sys.argv[1:]:
    for x in open(f, encoding="utf-8"):
        q = x.strip().split("|")
        if q[0] == "USE": K.setdefault(tuple(q[3:7]), {})[int(q[2])] = [float(c) for c in q[7:]]
        if q[0] == "FADE": F.setdefault(q[3], {})[int(q[2])] = [float(c) for c in q[4:]]
S = sorted(next(iter(K.values()))); n = len(S); assert n == 24
A = {k: np.array([d[s] for s in S]).T for k, d in K.items()}; ci = lambda x, z=2: f"{x.mean():+.{z}f}+-{q95 * x.std(ddof=1) / n ** .5:.{z}f}"; usd = lambda a, i=3: a[0] * (a[i] - .39)
for m, st, w in (("L5", "1", "700"), ("L5", "1", "225"), ("L5", "5", "700"), ("D5", "1", "700")):
    a, b = A[m, st, w, "1"], A[m, st, w, "0"]; print(f"stop minus no stop · {m} every {st} · {w}: drift ${ci(usd(a) - usd(b))}/yr · result ${ci(usd(a, 1) - usd(b, 1))}/yr · ruin {ci(100 * (a[7] - b[7]))} points · stopped {ci(100 * a[5])}% = {(a[0] * a[5]).mean():.1f} a year")
a, b = A["L5", "1", "700", "1"], A["L5", "5", "700", "1"]; print(f"L5 every 1 minus every 5, stop, 700: ruin {ci(100 * (a[7] - b[7]))} points · seeds with ruin above 2%: {(a[7] > .02).sum()} of {n} · late minus on time ${ci(usd(a, 4) - usd(a))}/yr · seeds whose worst trade is below -$20: {(a[6] < -20).sum()}")
for q, d in F.items():
    a = np.array([d[s] for s in S]); out = []
    for i in (1, 2, 3):
        j = np.array([np.delete(a[:, i], k).mean() / np.delete(a[:, 0], k).mean() for k in range(n)]); out.append(f"{a[:, i].mean() / a[:, 0].mean():.2f}+-{q95 * ((n - 1) / n * ((j - j.mean()) ** 2).sum()) ** .5:.2f}")
    print(f"fade top {float(q):.0%} by result, left at 1/2/4 late: " + " / ".join(out))
