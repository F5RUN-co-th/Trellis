# -*- coding: utf-8 -*-
"""fy - follow-up of fx.py (post-hoc). Uses the definitions of fx.py up to its first printed section. usage: fy.py <fx.py> <repo Scripts> <result.txt> <fx.npz> <ag.npz> <M1 csv ...>"""
import sys
src, scr = sys.argv[1], sys.argv[2]; sys.argv = ["fx.py"] + sys.argv[3:]; exec(open(src, encoding="utf-8").read().split('P("== recompute')[0])
sys.path.insert(0, scr); import fl1_fx_lead as FL; P("freeze line on these files:", FL.V.freeze_line(fxf, files))
JA = A[..., 2:]; R4 = ((0, 15, 1), (1, 15, 0), (1, 15, 1), (1, 60, 0)); four = lambda Aj, ys, mask=None: " | ".join((lambda a, q, e: f"{a.sum() / q:+.4f} ({tt(a):+.2f}, n {int(e.sum())})")(*cell(Aj[..., k], ys[m], WIN[z], mask)) for k, m, z in R4)
P("base", four(JA, YB)); dg, dj, de = [np.diff(x, axis=1)[:, 330:1260] for x in (BID, J, E)]; mon = date.astype("M8[M]").astype(int)
def lc(a, b, ix, k): x, y = a[ix], b[ix]; x, y = (x[:, k:], y[:, :-k]) if k > 0 else (x[:, :k], y[:, -k:]) if k < 0 else (x, y); m = np.isfinite(x) & np.isfinite(y); return round(float(np.corrcoef(x[m], y[m])[0, 1]), 3)
for u in ("2012-04", "2012-05", "2012-06", "2012-07"): ix = np.flatnonzero(mon == np.datetime64(u, "M").astype(int)); P(u, "gold-JPY k=-3..3", [lc(dg, dj, ix, k) for k in range(-3, 4)], "gold-EUR", [lc(dg, de, ix, k) for k in range(-3, 4)])
off = [str(np.datetime64(int(u), "M")) for u in np.unique(mon) if np.argmax([abs(lc(dg, de, np.flatnonzero(mon == u), k)) for k in range(-3, 4)]) != 3 and np.argmax([abs(lc(dg, dj, np.flatnonzero(mon == u), k)) for k in range(-3, 4)]) != 3]; P("months where neither pair peaks at 0:", off)
q0, q1 = SP[:, SL - 1], SP[:, SL]; med = np.full(q0.shape, np.nan)
for q in range(20, n): med[q] = np.nanmedian(np.concatenate([q0[max(0, q - 60):q], q1[max(0, q - 60):q]]), 0)
lw = (q0 <= med) & (q1 <= med); hi_ = (lw == 0) & np.isfinite(med); P("spread at or under median:", four(JA, YB, lw)); P("spread over median:", four(JA, YB, hi_)); o = []
for k, m, z in R4: a, qa, _ = cell(JA[..., k], YB[m], WIN[z], lw); b, qb, _ = cell(JA[..., k], YB[m], WIN[z], hi_); o.append(round(float(tt(a / qa - b / qb)), 2))
P("t of the difference low minus high", o)
f = fill(J); old = np.stack([f[:, SL - 16] - f[:, SL - 16 - k] for k in (15, 45)], 2); AO = prep(GF, [old], cu(J)); P("USDJPY move older than 15 min (15, 45 min long) with the last 5, 15 removed; column = 15 or 45 min version", four(AO, YB)); P("same but last 5, 15 not removed", four(prep(GF, [old]), YB)); P("last 5, 15 with those older moves removed", four(prep(GF, [cu(J)], old), YB))
for i, (k, m, z) in enumerate(R4):
    a, y, s = A[..., k + 2], YB[m], WIN[z]; e = (a[:, s] != 0) & np.isfinite(y[:, s]) & np.isfinite(COST[:, s]) & (np.nan_to_num(rank(np.where(a != 0, np.abs(a), np.nan)))[:, s] > .9 + 1e-9); T = (np.sign(a[:, s]) * np.where(e, y[:, s], 0)).sum(1); N = e.sum(); P("10% group", R4[i], "mean", round(T.sum() / N, 5), "own 95% half", round(1.96 * np.sqrt((T ** 2).sum()) / N, 5), "t", round(float(tt(T)), 2), "ratio to cost", round(abs(T.sum() / N) / COST[:, s][e].mean(), 4))
