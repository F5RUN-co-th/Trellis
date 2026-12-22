import sys
import numpy as np
sys.path.insert(0, "/home/dev-ai/trellis-test/probe_nl1/repo_d2/Scripts")
import nl1_pairs as H
import de1_hourly_direction as D
F = ["/home/dev-ai/trellis-test/probe_de1/step0_e6af5d1/s%d.npz" % i for i in range(3)]
X, A, B, Y = H.prepare(F); T, N = H.parts(A, B, Y); t = D.tstat(T); m = np.abs(t).max(); U = T / np.sqrt((T ** 2).sum(0)); g = np.random.default_rng(778)
M = np.concatenate([np.abs((g.integers(0, 2, (500, len(T))) * 2. - 1) @ U).max(1) for _ in range(400)]); p = (M >= m).mean()
det = (np.quantile(M, .95) + D.Z80) * np.sqrt((T ** 2).sum(0)) / N; q = np.array([c[0] == "06–21" for c in H.CELLS])
print(f"max|t| {m:.4f} p(200k) {p:.4f} se {np.sqrt(p*(1-p)/2e5):.4f} q95 {np.quantile(M,.95):.3f} · days with any score {int((np.abs(T).sum(1)>0).sum())} · <=0.05: {int((det[q]<=.05).sum())}/{q.sum()} {int((det[~q]<=.05).sum())}/{(~q).sum()} · max|corr| {np.abs(T.sum(0)/N)[q].max():.4f} {np.abs(T.sum(0)/N)[~q].max():.4f}")
print("not reaching .05:", [H.CELLS[i][1:] for i in np.where(q & (det > .05))[0]])
