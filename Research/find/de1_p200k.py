import sys
import numpy as np
sys.path.insert(0, "/home/dev-ai/trellis-test/probe_de1/repo_e6af5d1/Scripts")
import de1_hourly_direction as H
F = ["/home/dev-ai/trellis-test/probe_de1/step0_e6af5d1/s%d.npz" % i for i in range(3)]
D, X, E, Y = H.prepare(F); T, N = H.parts(X, E, Y); t = H.tstat(T); m = np.abs(t).max()
U = T / np.sqrt((T ** 2).sum(0)); g = np.random.default_rng(777); P = []
for k in range(50):
    M = np.concatenate([np.abs((g.integers(0, 2, (500, len(T))) * 2. - 1) @ U).max(1) for _ in range(8)]); P.append((M >= m).mean())
P = np.array(P); p = P.mean(); print(f"max|t| {m:.4f} p(200k) {p:.4f} se {np.sqrt(p*(1-p)/2e5):.4f} batches min {P.min():.3f} max {P.max():.3f} share<=.05 {(P<=.05).mean():.2f}")
for c in [("12–16", "posrange"), ("ทั้งวัน", "posrange")]:
    i = H.CELLS.index(c); v = T[:, i]; f = lambda x: x.sum() / np.sqrt((x ** 2).sum()); yr = D["yr"]
    print(c, "t %.2f" % f(v), "drop top |T| 10/23: %.2f %.2f" % tuple(f(np.delete(v, np.argsort(-np.abs(v))[:n])) for n in (10, 23)), "drop top signed 10/23: %.2f %.2f" % tuple(f(np.delete(v, np.argsort(-v)[:n])) for n in (10, 23)))
    print("  year t", {int(y): round(float(f(v[yr == y])), 2) for y in np.unique(yr)}); print("  LOO  t", {int(y): round(float(f(v[yr != y])), 2) for y in np.unique(yr)}, "no 2013-14 %.2f" % f(v[(yr != 2013) & (yr != 2014)]))
