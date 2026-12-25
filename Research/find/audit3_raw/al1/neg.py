import sys, os, time
sys.path.insert(0, os.path.join(os.getcwd(), "Scripts")); sys.stdout.reconfigure(encoding="utf-8")
import al1_recency as A, de1_hourly_direction as D, numpy as np
X, Zx, Ze, y = D.prepare(["../real/s%d.npz" % i for i in range(3)]); g = np.random.default_rng(5); t0 = time.time(); T = []; K = len(A.POOL)
f = lambda v: A.judge(Zx, Ze, v, g, 1)[1][:K]
r = f(y)
while time.time() - t0 < 50: T.append(f(y * (g.integers(0, 2, len(y)) * 2. - 1)[:, None]))
T = np.array(T); m = T.mean(0); i = int(r.argmin()); print(len(T), "flips; real min", A.LABEL[i], round(r[i], 2), "null mean there", m[i].round(2), "sd", T[:, i].std().round(2))
for h in (5, 20, 60, 120, 250): k = [q for q in range(K) if A.LABEL[q].startswith(f"{h} ")]; print(h, "null mean t", m[k].mean().round(2))
q = T.min(1); print("p of the lowest of 25:", ((1 + (q <= r[i]).sum()) / (1 + len(q))).round(3), "median", np.median(q).round(2))
