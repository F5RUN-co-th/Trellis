"""วินิจฉัย FAIL ของ sum w2: โลก jump เดิม seed เดิม เทียบ spread เฉลี่ยของแท่ง กับ spread ของ tick แรก (ลำดับการสุ่มเท่ากัน)"""
import sys
sys.path.insert(0, "Scripts")
import numpy as np
from multiprocessing import Pool
import ev1_events as V, de1_hourly_direction as D
W = np.load("../w2/jump_1003.npz"); SEEDS = [s for s in range(1001, 1049) if (s - 1001) % 4 == 2]
def one(a):
    seed, w = a; out = []
    for mode in (0, 1):
        g = np.random.default_rng([seed, w]); ctx = V.scene(g, "jump"); tab = V.table(ctx); sp = ctx["sp"]; first = np.where(np.abs(sp - 117.5) <= 1, 30., np.where(np.abs(sp - 80) <= 1, 130., sp)); tick = None if mode == 0 else dict(zip(ctx["tmin"].tolist(), first.tolist()))
        A = V.assemble(ctx, tab, tick); T, N, sel = V.tstats(A); M = D.null(T, g, 1000); t = D.tstat(T); p = D.pval(M, t); mu = (np.quantile(M, .95) + D.Z80) * np.sqrt((T ** 2).sum(0)) / N; h = []
        for k, m in enumerate(sel): U = T.copy(); U[:, k] += mu[k] * ((A["F"] != 0) * .5 if m is None else np.bincount(A["j"][m], np.abs(A["w"][m]), len(T))); h.append(D.pval(D.null(U, g, 500), D.tstat(U))[k] <= .05)
        out.append((t, p, h))
    odd = sorted(set(np.unique(sp).tolist()) - {30.}); return seed, w, out, odd
if __name__ == "__main__":
    with Pool(int(sys.argv[1])) as pool: R = pool.map(one, [(s, w) for s in SEEDS for w in range(25)], chunksize=5)
    old = {int(np.load(f"../w2/jump_{s}.npz")["seed"]): np.load(f"../w2/jump_{s}.npz") for s in SEEDS}
    print("โลก", len(R), "· t ของรุ่นค่าเฉลี่ยตรงกับ w2:", all(np.allclose(r[2][0][0], old[r[0]]["t"][r[1]]) and (np.array(r[2][0][2]) == old[r[0]]["hit"][r[1]]).all() for r in R), "· ค่า spread ที่พบ", sorted({q for r in R for q in r[3]}))
    n = len(R)
    for mode, nm in ((0, "ค่าเฉลี่ยของแท่ง"), (1, "tick แรก")):
        t, p, h = (np.array([r[2][mode][i] for r in R], float) for i in range(3)); print(nm, f"false alarm {(p.min(1) <= .05).mean():.3f}")
        for k, c in enumerate(V.CELLS): print(f"   {c[0]}/{c[1]} t เฉลี่ย {t[:, k].mean():+.3f} (se {t[:, k].std() / n ** .5:.3f}) sd {t[:, k].std():.2f} สูตร {h[:, k].mean():.3f} · สัดส่วน t > -0.84 {(t[:, k] > -.8416).mean():.3f}")
    d = np.array([r[2][1][0] - r[2][0][0] for r in R]); print("ผลต่าง t (tick แรก − ค่าเฉลี่ย) เฉลี่ย:", " ".join(f"{c[0]}/{c[1]} {q:+.3f}±{s:.3f}" for c, q, s in zip(V.CELLS, d.mean(0), d.std(0) / n ** .5)))
