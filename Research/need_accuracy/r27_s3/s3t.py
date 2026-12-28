#!/usr/bin/env python3
"""s3t - same learned drift, better use of it: decide every minute instead of every 5, and hold while the predicted drift still pays for its own risk. Simulated prices only.
FIXED BEFORE RUNNING (28 Dec 2026), seeds 431 and up, not used before:
  Primary: mix 0.08, model D5, 225 trades a year: (every minute + hold while) minus (every 5 + hold 5), paired over seeds, both survive-by-drift and dollars a year by drift must have 95 percent intervals above 0.
  null: gross result per trade must include 0. Trade counts are matched: the threshold is set on the previous year so that that year gives the wanted number of trades.
Changed after s3f mix results and before any seed of this script ran: rank = predicted move - cost - 0.01956 x 5 x (minute spread)^2, in dollars (row 287 of the register), with the prediction rescaled by one slope taken from the previous year.
  Extra cell "zero" = no wanted count, enter whenever that value is above 0 (secondary).
Hold while: leave at the first minute where side x predicted 5-minute move (dollars) <= 0.01956 x 5 x (minute spread in dollars)^2, never later than 30 minutes. 0.01956 = ruin line of the project at $100. Cost $0.39 once per trade.
usage: s3t.py run WORLD AMP SEED | sum FILES"""
import sys, math, numpy as np
import s3f as B
R, Y, COST, TH = B.R, B.Y, B.COST, .01956; WANT = (75, 225, 700, 0)
def trades(w, side, cut, t0, t1, step, hold, stay, cap=30):
    """w = score, side, stay = keep holding flag for long and short, all per minute -> entry, exit"""
    a, b, last = [], [], -1
    for t in (np.flatnonzero(w[t0:t1] >= cut) + t0).tolist():
        if t % step or t < last: continue
        if hold: e = t + hold
        else:
            e = t + 1; k = 0 if side[t] > 0 else 1
            while e < t + cap and stay[k][e]: e += 1
        a.append(t); b.append(e); last = e
    return np.array(a, int), np.array(b, int)
def run(kind, amp, seed, test=7):
    p, o, D, mu = B.world(kind, amp, seed, R.TRAIN + test); X, v = R.features(o); end = R.TRAIN * Y; a = np.arange(end + 240, len(p) - 61, 15); f = dict(B.labels(o, X, v, end, ("L15", "L5", "D5")))
    q = np.abs(f["L15"](X[a])); k = q >= np.quantile(q, .99); unit = 5.04 / (p[a[k] + 15] - p[a[k]]).std(); z = end + 240; n = len(p) - 61; vd = v * unit; cD = np.r_[0, np.cumsum(D)] * unit; P = p * unit
    for m in ("L5", "D5"):
        s = np.zeros(len(p)); s[z:n + 40] = f[m](X[z:n + 40]); e = s * vd; u5 = np.arange(z, n); yy = np.minimum((u5 - z) // Y, test - 1); act = (o[u5 + 5] - o[u5]) / v[u5]; sl = [max(0., float((s[u5][yy == y] * act[yy == y]).sum() / (s[u5][yy == y] ** 2).sum())) for y in range(test - 1)]; print(f'SLOPE|{m}|' + ' '.join(f'{x:.2f}' for x in sl), flush=True)
        V = []
        for c in sl: w = np.abs(e) * c - COST - TH * 5 * vd ** 2; w[:z] = -np.inf; w[np.isnan(w)] = -np.inf; V.append((w, (e * c > TH * 5 * vd ** 2, -e * c > TH * 5 * vd ** 2)))
        for step in (5, 1):
            for hold in (5, 0):
                for want in WANT:
                    r, d, h = [], [], []
                    for y in range(1, test):
                        y0, y1 = z + (y - 1) * Y, z + y * Y; w, stay = V[y - 1]; g = np.sort(w[y0:y1][(np.arange(y0, y1) % step) == 0])[::-1]; lo, hi = 1, min(len(g) - 1, max(want, 1) * 60)
                        while want and hi - lo > max(1, want // 100):   # number of ranked minutes that gives the wanted number of trades last year
                            c = (lo + hi) // 2; lo, hi = (c, hi) if len(trades(w, s, g[c], y0, y1, step, hold, stay)[0]) < want else (lo, c)
                        i, j = trades(w, s, g[hi] if want else 1e-9, y1, min(y1 + Y, n), step, hold, stay); sg = np.sign(s[i]); r += list(sg * (P[j] - P[i])); d += list(sg * (cD[j] - cD[i])); h += list(j - i)
                    r, d = np.array(r), np.array(d); yr = test - 1
                    if len(r) < 2: print(f'NONE|{kind} {amp}|{seed}|{m}|{step}|{hold}|{want}|{len(r)}', flush=True); continue
                    u, med = B.ruin(r - COST, len(r) / yr, 1); print(f"USE|{kind} {amp}|{seed}|{m}|every {step}|{'hold 5' if hold else 'hold while'}|{want}|{len(r) / yr:.1f}|{r.mean():.4f}|{r.var():.4f}|{d.mean():.4f}|{np.mean(h):.2f}|{u:.4f}|{med:.2f}", flush=True)
def total(files):
    K = {}
    for f in files:
        for x in open(f, encoding="utf-8"):
            if x.startswith("USE|"): q = x.strip().split("|"); K.setdefault((q[1], q[6]), {}).setdefault((q[3], q[4], q[5]), {})[q[2]] = [float(c) for c in q[7:]]
    ci = lambda x: f"{x.mean():+.3f}+-{1.96 * x.std(ddof=1) / len(x) ** .5:.3f}"; cd = lambda x: f"${x.mean():+.0f}+-{1.96 * x.std(ddof=1) / len(x) ** .5:.0f}"
    for (w, want), d in K.items():
        S = sorted(set.intersection(*[set(e) for e in d.values()])); print(f"\n-- {w} · about {want} trades a year · seeds {S[0]}-{S[-1]} n {len(S)}"); st = {}
        for k, e in d.items():
            N, m, var, dr, h, u, med = np.array([e[s] for s in S]).T; st[k] = ((dr - COST) / var / TH, N * (dr - COST)); b = st.get((k[0], "every 5", "hold 5"))
            print(f"  {k[0]} {k[1]:8s} {k[2]:10s} {N.mean():4.0f}/yr · held {h.mean():4.1f} min · gross ${ci(m)} · g drift {ci(dr / var ** .5)} · spread ${var.mean() ** .5:.2f} · survive {ci(st[k][0])} (diff {ci(st[k][0] - b[0])}) · {cd(st[k][1])}/yr (diff {cd(st[k][1] - b[1])}) · ruin5y {u.mean():.1%} worst {u.max():.1%} median {cd(med)}/yr")
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv[1:]
    if a[0] == "run" and int(a[3]) > (436 if a[1] == "mix" else 433): print("SKIPPED to save time, decided before any result of this script")
    elif a[0] == "run": run(a[1], float(a[2]), int(a[3]))
    else: total(a[1:])
