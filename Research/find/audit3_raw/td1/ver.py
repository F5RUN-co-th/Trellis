import sys, numpy as np
sys.path.insert(0, "Scripts"); sys.stdout.reconfigure(encoding="utf-8"); import td1_daily_trend as A
yr, lp = A.load("../fix.csv"); r = np.diff(lp); i = A.days(len(r)); vol = A.vols(r - r.mean()); S, y = A.parts(r, vol); h = r[i + 1]; Y = yr[i + 2]; q = np.sqrt(252)
for n, v in (("trend raw", S * h), ("long raw", h), ("trend vol-scaled", S * y), ("long vol-scaled", y)): print(n, "mean/yr %.4f sd/yr %.4f ratio %.3f" % (v.mean() * 252, v.std() * q, v.mean() / v.std() * q))
m = r.mean(); e = r - m; g = np.random.default_rng(7); t0 = float(A.stat(S, h)); M = np.concatenate([(lambda R: A.stat(A.parts(R, vol)[0], R[:, i + 1]))(e * (g.integers(0, 2, (100, len(e))) * 2. - 1) + m) for _ in range(40)]); print("no vol scaling t %.2f p %.3f" % (t0, A.pval(M, t0)))
b = (Y - 1980) // 5; w = sum(((S[b == k] - S[b == k].mean()) * (y[b == k] - y[b == k].mean())).sum() for k in np.unique(b)); tot = ((S - S.mean()) * (y - y.mean())).sum(); print("within 5y share %.2f" % (w / tot)); k = (Y < 2001) | (Y > 2011); print("without 2001-2011 t %.2f" % A.stat(S[k], y[k]))
u = np.argsort(np.argsort(vol[i - A.V])) * 5 // len(i); print("vol quintile t", [round(float(A.stat(S[u == j], y[u == j])), 2) for j in range(5)])
d = S * h * (h.std() / (S * h).std()) - h; print("equal-risk excess over long t %.2f" % (d.mean() / d.std() * np.sqrt(len(d))))
