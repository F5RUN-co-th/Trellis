# cause of the 2003-summer clock-check failure; price level vs BoE fixing and tick counts only, no returns, no direction
import sys
import numpy as np
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import de2_clock as C
W = 1022; OFF = [-180, -120, -60, -30, 0, 30, 60, 120, 180]
days, E = C.table([sys.argv[3]], C.fixes(sys.argv[2]))
d = days.astype("M8[D]"); yr = d.astype("M8[Y]").astype(int) + 1970; mo = d.astype("M8[M]").astype(int) % 12 + 1
S = np.isin(mo, (4, 5, 6, 7, 8, 9))
def line(k, n):
    Q = E[k][:, [W + o for o in OFF]]
    print(n, k.sum(), "days |", " ".join(f"{o:+d}:{np.nanmedian(Q[:, j]):.1f}({np.isfinite(Q[:, j]).sum()})" for j, o in enumerate(OFF)))
print("median |mid - fixing| bp at 17:02 + offset (days with a bar)")
for m in range(5, 13): line((yr == 2003) & (mo == m), f"2003-{m:02d}")
for y in range(2003, 2011): line((yr == y) & S, f"{y} summer")
print("paired: share of days where 17:02 is closer than the offset (n)")
for y in range(2003, 2011):
    k = (yr == y) & S; o = []
    for v in (-120, -60, 60, 120):
        a, b = E[k][:, W], E[k][:, W + v]; f = np.isfinite(a) & np.isfinite(b) & (a != b); o.append(f"{v:+d}: {np.mean(a[f] < b[f]):.2f} ({f.sum()})")
    print(y, " ".join(o))
print("how often correct-clock summers fail the 1.5 rule when cut to the days and minutes available in 2003 (2000 draws)")
g = np.random.default_rng(20261226); a = np.where((yr == 2003) & S)[0]; pat = np.isfinite(E[a])
def fails(Q):
    m = np.nanmedian(Q, 0); n = np.isfinite(Q).sum(0).min(); return n < 30 or min(m[1], m[2]) / m[0] < 1.5
for y in range(2004, 2011):
    b = np.where((yr == y) & S)[0]; r = []
    for _ in range(2000):
        q = E[g.choice(b, len(a), replace=False)][:, [W, W - 60, W + 60]].copy(); q[~pat[g.permutation(len(a))][:, [W, W - 60, W + 60]]] = np.nan; r.append(fails(q))
    print(y, f"{np.mean(r):.3f}")
print("bootstrap of 2003 summer: ratio 5/50/95%")
Q = E[a][:, [W, W - 60, W + 60]]; r = []
for _ in range(2000):
    m = np.nanmedian(Q[g.integers(0, len(a), len(a))], 0); r.append(min(m[1], m[2]) / m[0])
print(np.round(np.percentile(r, [5, 50, 95]), 2))
print("tick count per day at 15:30-15:34 server (US 08:30 releases) vs 14:30 and 16:30, and 15:20-15:24")
rows = [x.split("\t") for x in open(sys.argv[3], encoding="utf-8")]
D = np.array([x[0].replace(".", "-") for x in rows], "M8[D]"); mi = np.array([int(x[1][:2]) * 60 + int(x[1][3:5]) for x in rows]); tk = np.array([float(x[6]) for x in rows])
Y = D.astype("M8[Y]").astype(int) + 1970; M = D.astype("M8[M]").astype(int) % 12 + 1; Su = np.isin(M, (5, 6, 7, 8, 9))
for y in range(2003, 2007):
    k = (Y == y) & Su; n = len(set(D[k].tolist())); print(y, n, {f"{s//60}:{s%60:02d}": round(float(tk[k & (mi >= s) & (mi < s + 5)].sum() / n), 1) for s in (870, 920, 930, 940, 990)})
print("last bar minute on Fridays, summer: median, min, max")
fr = (D.astype(int) + 4) % 7 == 5
for y in range(2003, 2007):
    for ms in ((5, 6), (7, 8, 9)):
        k = fr & (Y == y) & np.isin(M, ms); u = [mi[k & (D == q)].max() for q in np.unique(D[k])]; print(y, ms, f"{np.median(u)/60:.2f} {min(u)/60:.2f} {max(u)/60:.2f} h")
