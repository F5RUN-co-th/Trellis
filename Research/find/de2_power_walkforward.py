# Options A/B/C for a posrange rule. The real relation is destroyed in every draw (whole-day long/short swap); a known corr is injected.
import sys, numpy as np
W = '/home/dev-ai/trellis-test/probe_de1/'; sys.path.insert(0, W + 'repo_e6af5d1/Scripts')
import de1_hourly_direction as H
D, X, E, Y = H.prepare([W + f'step0_e6af5d1/s{i}.npz' for i in range(3)]); yr = D['yr']; ys = np.arange(2012, 2021); P = D['P'] / D['R'][:, None, None]; ok = np.isfinite(P).all(2); cst = np.where(ok, np.nan_to_num(P.mean(2)), 0); n = len(Y)
IP = H.NAMES.index('posrange'); z = X[..., IP]; Z = np.zeros((n, 20, 79)); c = 0
for _, a, b in H.BLOCKS:
    for k in range(17): Z[:, a - 2:b - 1, c] = X[:, a - 6:b - 5, k]; c += 1
for k in range(11): Z[:, :4, c] = E[:, :, k]; c += 1
Z *= ok[:, :, None]; T = np.einsum('dsk,ds->dk', Z, Y); C12 = H.CELLS.index(('12–16', 'posrange')); CA = H.CELLS.index(('ทั้งวัน', 'posrange'))
sel = (np.abs(Z) >= 1.645); S = np.sign(Z) * sel; A = np.einsum('dsk,ds->dk', sel.astype(float), cst); Bq = np.einsum('dsk,ds->dk', S, Y) / 2; act = sel.any(1); ntr = sel.sum(1)
def inj(a, b):   # E[y|x] = rho * sd * x / rms(x), sd per hour so that the effect follows each hour's own scale
    J = np.zeros((n, 20))
    for h in range(a, b + 1): s = h - 2; m = ok[:, s] & (z[:, h - 6] != 0); J[m, s] = z[m, h - 6] / np.sqrt((z[m, h - 6] ** 2).mean()) * np.sqrt((Y[m, s] ** 2).mean())
    return J
yy = [yr == y for y in ys]; g = np.random.default_rng(4242); print('days', n, 'cells', c)
def draw(rho, J, reps):
    JT = np.einsum('dsk,ds->dk', Z, J); GJ = np.einsum('dsk,ds->dk', S, J) / 2; out = []
    for _ in range(reps // 2000):
        f = g.integers(0, 2, (2000, n)) * 2. - 1; s1, s2, d1p, d1m, d2p, d2m, na, nt = [], [], [], [], [], [], [], []
        for m in yy:
            F, t, j, a, b, q = f[:, m], T[m], rho * JT[m], A[m], Bq[m], rho * GJ[m]
            s1.append(F @ t + j.sum(0)); s2.append((t * t + j * j).sum(0) + 2 * F @ (t * j)); u = F @ b + q.sum(0); v = (a * a + b * b + q * q).sum(0) + 2 * F @ (b * q); w = 2 * (F @ (a * b) + (a * q).sum(0))
            d1p.append(a.sum(0) + u); d1m.append(a.sum(0) - u); d2p.append(v + w); d2m.append(v - w); na.append(act[m].sum(0)); nt.append(ntr[m].sum(0))
        out.append([np.array(x) for x in (s1, s2, d1p, d1m, d2p, d2m)] + [np.array(na), np.array(nt)])
    return out
tv = lambda s, q, k: (s / k) / np.sqrt(np.maximum(q / k - (s / k) ** 2, 1e-12) / k)
def report(lbl, rho, J, reps):
    full, wf, net, hit, trip, ct, r9 = [], [], [], [], [], [], []
    for s1, s2, p1, m1, p2, m2, na, nt in draw(rho, J, reps):
        r = np.arange(s1.shape[1]); full.append(np.abs(s1.sum(0) / np.sqrt(s2.sum(0))).max(1)); a = b = k = tr = 0; h = 0
        for i in range(3, 9):
            t = s1[:i].sum(0) / np.sqrt(s2[:i].sum(0)); q = np.abs(t).argmax(1); up = t[r, q] > 0; a = a + np.where(up, p1[i][r, q], m1[i][r, q]); b = b + np.where(up, p2[i][r, q], m2[i][r, q]); k = k + na[i][q]; tr = tr + nt[i][q]; h = h + np.isin(q, (C12, CA)) / 6
        wf.append(tv(a, b, k)); net.append(a / tr); hit.append(h); r9.append(tv(p1[:, :, C12].sum(0), p2[:, :, C12].sum(0), na[:, C12].sum()))
        trip.append(np.stack([tv(p1[i:i + 3, :, C12].sum(0), p2[i:i + 3, :, C12].sum(0), na[i:i + 3, C12].sum()) for i in (0, 3, 6)])); ct.append(np.stack([s1[i:i + 3, :, C12].sum(0) / np.sqrt(s2[i:i + 3, :, C12].sum(0)) for i in (0, 3, 6)]))
    full, wf, net, hit, r9 = map(np.concatenate, (full, wf, net, hit, r9)); trip, ct = np.concatenate(trip, 1), np.concatenate(ct, 1); q = full >= 3.29
    print(f'{lbl} rho {rho}: DE-1 passes {q.mean():.3f} | A walk-forward 2015-20 pass {(wf > 1.645).mean():.3f}, given DE-1 passed {(wf[q] > 1.645).mean():.3f} (n {int(q.sum())}), net/trade {net.mean():+.4f} R, right cell {hit.mean():.2f} | known cell 10% rule: 9 years {(r9 > 1.645).mean():.2f}, 3 new years {(trip > 1.645).mean():.2f} | corr test one cell, 3 new years {(ct > 1.645).mean():.2f}', flush=True)
J12, J616 = inj(12, 16), inj(6, 16)
report('no relation', 0., J12, 40000)
for r in (.03, .042, .059): report('12-16', r, J12, 8000)
for r in (.03, .042, .059): report('06-16', r, J616, 8000)
# design of the rule itself, known cell 12-16, nine years, one-sided 5%
x, y, co, o_ = z[:, 6:11], Y[:, 10:15], cst[:, 10:15], ok[:, 10:15] & (z[:, 6:11] != 0); j = J12[:, 10:15]
for nm, w in [(f'|x|>={c_}', (np.abs(x) >= c_) * 1.) for c_ in (0, .5, 1., 1.28, 1.645, 2.)] + [('weight (|x|-0.9)+', np.maximum(np.abs(x) - .9, 0))]:
    w = w * o_; a = (w * co).sum(1); b = (w * np.sign(x) * y / 2).sum(1); q = (w * np.sign(x) * j / 2).sum(1); m = (w > 0).any(1); o = []
    for r in (.03, .042, .059): f = g.integers(0, 2, (4000, m.sum())) * 2. - 1; d = a[m] + f * b[m] + r * q[m]; o.append(f'{r}: {(d.mean(1) / (d.std(1, ddof=1) / m.sum() ** .5) > 1.645).mean():.2f}')
    print('rule', nm, 'share', round((w > 0).sum() / o_.sum(), 3), 'power', ' '.join(o))
