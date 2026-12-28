#!/usr/bin/env python3
"""s3c - confirmation of one cell seen on seed 431 of s3t. Simulated prices only. Fixed hold 5 minutes, rank = value after cost and risk, threshold from the previous year.
FIXED BEFORE RUNNING (28 Dec 2026), seeds 461 and up: D5 decided every minute, about 700 trades a year, against the best existing way (L5 decided every 5 minutes, same count), world mix 0.08, 6 seeds.
  Pass = paired difference of dollars a year by drift has its 95 percent t interval above 0, AND mean ruin in five years from $100 plus its error is at most 2 percent, AND mean dollars a year by drift is at least 132.5.
  Split reported: label alone (D5 every 5), looking alone (L5 every 1). Other worlds: quote 0.08 and decay 0.05, 3 seeds each, reported, not used to pass. SKD = D5 whose labels start one minute later (arm swapped in after s3q quote seeds 451-454, before any seed of this script; the pass rule is unchanged).
  late = same trades entered one minute later, same exit. c55 = cost $0.55.
usage: s3c.py run WORLD AMP SEED | sum FILES"""
import sys, math, numpy as np
import s3f as B
R, Y, COST, TH = B.R, B.Y, B.COST, .01956; WANT = (225, 700)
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
    f["SKD"] = dict(B.labels(np.r_[o[1:], o[-1]], X, v, end, ("D5",)))["D5"]
    for m in ("L5", "D5", "SKD"):
        s = np.zeros(len(p)); s[z:n + 40] = f[m](X[z:n + 40]); e = s * vd; u5 = np.arange(z, n); yy = np.minimum((u5 - z) // Y, test - 1); act = (o[u5 + 5] - o[u5]) / v[u5]; sl = [max(0., float((s[u5][yy == y] * act[yy == y]).sum() / (s[u5][yy == y] ** 2).sum())) for y in range(test - 1)]; print(f'SLOPE|{m}|' + ' '.join(f'{x:.2f}' for x in sl), flush=True)
        V = []
        for c in sl: w = np.abs(e) * c - COST - TH * 5 * vd ** 2; w[:z] = -np.inf; w[np.isnan(w)] = -np.inf; V.append((w, (e * c > TH * 5 * vd ** 2, -e * c > TH * 5 * vd ** 2)))
        for step in (5, 1):
            for hold in (5,):
                for want in WANT:
                    r, d, h, l = [], [], [], []
                    for y in range(1, test):
                        y0, y1 = z + (y - 1) * Y, z + y * Y; w, stay = V[y - 1]; g = np.sort(w[y0:y1][(np.arange(y0, y1) % step) == 0])[::-1]; lo, hi = 1, min(len(g) - 1, max(want, 1) * 60)
                        while want and hi - lo > max(1, want // 100):   # number of ranked minutes that gives the wanted number of trades last year
                            c = (lo + hi) // 2; lo, hi = (c, hi) if len(trades(w, s, g[c], y0, y1, step, hold, stay)[0]) < want else (lo, c)
                        i, j = trades(w, s, g[hi] if want else 1e-9, y1, min(y1 + Y, n), step, hold, stay); sg = np.sign(s[i]); r += list(sg * (P[j] - P[i])); d += list(sg * (cD[j] - cD[i])); h += list(j - i); l += list(sg * (cD[j] - cD[i + 1]))
                    r, d = np.array(r), np.array(d); yr = test - 1
                    if len(r) < 2: print(f'NONE|{kind} {amp}|{seed}|{m}|{step}|{hold}|{want}|{len(r)}', flush=True); continue
                    u, med = B.ruin(r - COST, len(r) / yr, 1); u55 = B.ruin(r - .55, len(r) / yr, 1)[0]; print(f"USE|{kind} {amp}|{seed}|{m}|every {step}|{'hold 5' if hold else 'hold while'}|{want}|{len(r) / yr:.1f}|{r.mean():.4f}|{r.var():.4f}|{d.mean():.4f}|{np.mean(h):.2f}|{u:.4f}|{med:.2f}|{np.mean(l):.4f}|{u55:.4f}", flush=True)
def total(files):
    K = {}
    for f in files:
        for x in open(f, encoding="utf-8"):
            if x.startswith("USE|"): q = x.strip().split("|"); K.setdefault((q[1], q[6]), {}).setdefault((q[3], q[4]), {})[q[2]] = [float(c) for c in q[7:]]
    for (w, want), d in K.items():
        S = sorted(set.intersection(*[set(e) for e in d.values()])); T = {2: 12.71, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571}.get(len(S), 1.96); E = lambda x: T * x.std(ddof=1) / len(x) ** .5; f = lambda x, z=0: f"{x.mean():+.{z}f}+-{E(x):.{z}f}"; A = {k: np.array([e[s] for s in S]).T for k, e in d.items()}; usd = lambda a: a[0] * (a[3] - COST); b = usd(A["L5", "every 5"])
        print(f"\n-- {w} · about {want} trades a year · hold 5 · seeds {S[0]}-{S[-1]} n {len(S)} · t intervals")
        for k, a in A.items(): N, m, var, dr, h, u, med, l, u55 = a; print(f"  {k[0]:3s} {k[1]:8s} {N.mean():4.0f}/yr · g drift {f(dr / var ** .5, 3)} · spread ${var.mean() ** .5:.2f} · net ${dr.mean() - COST:+.2f} · survive {f((dr - COST) / var / TH, 2)} · ${f(usd(a))}/yr (minus L5 every 5 {f(usd(a) - b)}) · ruin {f(100 * u, 2)}% worst {100 * u.max():.1f}% · median path ${f(med)}/yr · one minute late ${(N * (l - COST)).mean():+.0f}/yr · at $0.55 ${(N * (dr - .55)).mean():+.0f}/yr ruin {100 * u55.mean():.1f}%")
        a = A["D5", "every 1"]; x = usd(a) - b
        if w.startswith("mix") and want == "700": print("  VERDICT", "PASS" if x.mean() - E(x) > 0 and a[5].mean() + E(a[5]) <= .02 and usd(a).mean() >= 132.5 else "FAIL")
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv[1:]
    if a[0] == "run": run(a[1], float(a[2]), int(a[3]))
    else: total(a[1:])
