"""synthetic only. usage: treeov.py <first seed> <n paths> <flips per path> <variants e.g. A60,B60,A15,B15> <out> [time]"""
import os, sys, time
import numpy as np
import sim2 as M2
Q, R = M2.Q, M2.R; C = R.C; NAME = {"A": "A tick", "B": "B ผันผวน"}
s0, npath, nf, var, out = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4].split(","), sys.argv[5]; quiet = len(sys.argv) > 6
for sd in range(s0, s0 + npath):
    T0 = time.time(); C.KEEP.clear(); t, P, _, _ = M2.path(sd, 30, .4, 2317); dec, sig, (X, way, vol) = R.signals(t, P); T1 = time.time()
    # ---- same lines as r11_cells.cells for hold 15
    hold = 15; days = np.unique(t // 1440); a, z, r = Q.fills(t, P[0], dec, hold); ok = np.isfinite(r); dd = np.searchsorted(days, a // 1440).clip(0, len(days) - 1); yr = days[dd].astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970; u15 = vol * hold ** .5
    I = np.flatnonzero(ok & np.isfinite(X[:, :7]).all(1) & (way != 0) & (vol > 0)); x, e, q = X[I], dd[I], yr[I]; U = np.unique(q)[1:]; sp = []
    for Y in U: first = e[q == Y][0]; te = np.flatnonzero((q == Y) | ((q < Y) & (e >= first - R.BACK))); sp.append((Y, first, np.flatnonzero(q < Y), te))
    def treeg(y):
        lab = np.clip(y[I] * way[I] / u15[I], -5, 5).astype(np.float32); W = {p: np.zeros(len(dec)) for p in C.TOPS}
        for Y, first, tr, te in sp:
            v = C.tree(x, lab, tr, te, Y)
            for p in C.TOPS: k = C.strong(v, e[te], first, p); W[p][I[te[k]]] = np.sign(v[k]) * way[I[te[k]]]
        o = []
        for p in C.TOPS: k = Q.take(a, z, ok & (W[p] != 0)); g = W[p][k] * y[k]; o += [g.mean() / np.sqrt((y[k] ** 2).mean()), int(k.sum())]
        return o
    rng = np.random.default_rng(5000 + sd); y0 = np.where(ok, r, 0.); plan = []
    for vn in var:
        w = vn[1:]; A = np.nan_to_num(sig[f"ค {NAME[vn[0]]} น้อย 20% หน้าต่าง {w}"]); F = np.nan_to_num(sig[f"ค F ลำดับ มาก 20% หน้าต่าง {w}"]); O = A * (F != 0); u = np.nan_to_num(u15); tk = lambda s: Q.take(a, z, ok & (s != 0)); kO, kA, kF = tk(O), tk(A), tk(F); rms = lambda k, y: np.sqrt((y[k] ** 2).mean()); Aq, Fl = np.where(O == 0, A, 0), np.where(O == 0, F, 0)
        for G in [float(g) for g in os.environ.get("GS", ".10,.15,.20,.25").split(",")]:
            b = 0.
            for _ in range(20): yy = y0 - b * u * O; b = G * rms(kO, yy) / u[kO].mean()
            K = np.array([[(u * (Aq != 0))[kA].mean(), 0.], [0., (u * (Fl != 0))[kF].mean()]]); rhs = np.array([.030 * rms(kA, y0) - b * (u * (O != 0))[kA].mean(), .025 * rms(kF, y0) - b * (u * (O != 0))[kF].mean()]); bq = rhs / np.diag(K)
            gq, gl = bq[0] * u[tk(Aq)].mean() / rms(tk(Aq), y0), bq[1] * u[tk(Fl)].mean() / rms(tk(Fl), y0)
            plan += [(vn, G, "Z", -b * u * O, 0., 0., int(kO.sum())), (vn, G, "K", -u * (b * O + bq[0] * Aq + bq[1] * Fl), gq, gl, int(kO.sum()))]
    if quiet: treeg(y0 * 1.); T2 = time.time(); treeg(y0 * 1.); print(f"features {T1-T0:.0f}s first tree set {T2-T1:.0f}s next {time.time()-T2:.1f}s rows {len(I)} plans {len(plan)}"); break
    for f in range(nf):
        fl = rng.integers(0, 2, len(days)) * 2. - 1; yf = y0 * fl[dd]; o = treeg(yf); L = [f"{sd},{f},none,0,-,0,0,0," + ",".join(f"{v:.5g}" for v in o)]
        for vn, G, m, add, gq, gl, nO in plan: o = treeg(yf + np.where(ok, add, 0.)); L.append(f"{sd},{f},{vn},{G},{m},{gq:.4f},{gl:.4f},{nO}," + ",".join(f"{v:.5g}" for v in o))
        open(out, "a").write("\n".join(L) + "\n")
    print(sd, round(time.time() - T0), flush=True)
