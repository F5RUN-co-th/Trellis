#!/usr/bin/env python3
"""s3e - confirmation: the five-point label (L5) checked every minute instead of every 5, with a stop. Simulated prices only.
CRITERIA SET BY THE COORDINATOR BEFORE ANY RUN (28 Dec 2026). World mix 0.08, 24 new seeds 501-524, hold 5, about 700 trades a year, threshold and slope from the previous year (as s3c).
Stop = 3 x sqrt(5) x (dollar spread of one minute known at entry), checked on one-minute closes, filled at that close. Moves inside the minute are not simulated. Cost $0.39 flat.
PASS = all three for L5 every 1 WITH stop: (a) paired dollars a year minus L5 every 5 with the same stop, 95% t interval above 0; (b) mean 5-year ruin from $100 plus its 95% t error at most 2%; (c) mean dollars a year at least 132.5.
Chosen by S3 before any run: dollars in (a) and (c) = true drift up to the actual exit (the noise part has mean zero up to any exit decided from past prices); the same numbers by trade result are printed and the difference tested.
  Ruin uses trade results, 2000 paths, blocks of 10 trades, balance checked when a trade closes (open loss inside a trade is not checked).
  Trade counts are matched with the stop active in the previous year. Entries are always ranked at cost $0.39; $0.28 and $0.55 only change the accounting of the same trades.
  late = same trades and exits, entered one minute later. All 24 seeds must be present or there is no verdict. One run only: no change of stop, count or seeds after the result.
FADE = old 15-minute label, decided every 15, hold 15, top 5% and 1% over the test years, share of profit left when 0/1/2/4 minutes late (same as r20_match).
usage: s3e.py selftest | run SEED | sum FILES"""
import sys, numpy as np
import s3f as B
R, Y, TH, HOLD = B.R, B.Y, .01956, 5; COSTS = (.39, .28, .55); SEEDS = list(range(501, 525))
def trades(w, side, P, dist, cut, t0, t1, step):
    """entry when w >= cut on the grid, no overlap; exit after HOLD minutes or at the first close at least dist against the trade -> entry, exit"""
    a, b, last = [], [], -1
    for t in (np.flatnonzero(w[t0:t1] >= cut) + t0).tolist():
        if t % step or t < last: continue
        e = t + HOLD
        if dist is not None:
            g = 1 if side[t] > 0 else -1
            for k in range(t + 1, t + HOLD):
                if g * (P[k] - P[t]) <= -dist[t]: e = k; break
        a.append(t); b.append(e); last = e
    return np.array(a, int), np.array(b, int)
def run(seed, test=7):
    tag = f"mix 0.08|{seed}"; p, o, D, mu = B.world("mix", .08, seed, R.TRAIN + test); X, v = R.features(o); end = R.TRAIN * Y; f = dict(B.labels(o, X, v, end, ("L15", "L5", "D5")))
    a = np.arange(end + 240, len(p) - 61, 15); s = f["L15"](X[a]); q = np.abs(s); k = q >= np.quantile(q, .99); unit = 5.04 / (p[a[k] + 15] - p[a[k]]).std(); c0 = np.r_[0, np.cumsum(D)]
    for top in (.05, .01):
        k = q >= np.quantile(q, 1 - top); g = np.sign(s[k]); x = p[a[k] + 15]; sd = (x - p[a[k]]).std(); print(f"FADE|{tag}|{top}|" + "|".join(f"{(g * (x - p[a[k] + d])).mean() / sd:.5f}" for d in (0, 1, 2, 4)) + "|" + "|".join(f"{(g * (c0[a[k] + 15] - c0[a[k] + d])).mean() / sd:.5f}" for d in (0, 1, 2, 4)), flush=True)
    z = end + 240; n = len(p) - 61; vd = v * unit; cD = c0 * unit; P = p * unit; far = 3 * 5 ** .5 * vd; u5 = np.arange(z, n); yy = np.minimum((u5 - z) // Y, test - 1); act = (o[u5 + 5] - o[u5]) / v[u5]
    for m in ("L5", "D5"):
        s = np.zeros(len(p)); s[z:n + 40] = f[m](X[z:n + 40]); e = np.abs(s) * vd; V = []
        for y in range(test - 1): h = yy == y; c = max(0., float((s[u5][h] * act[h]).sum() / (s[u5][h] ** 2).sum())); w = e * c - .39 - TH * 5 * vd ** 2; w[:z] = -np.inf; w[np.isnan(w)] = -np.inf; V.append(w)
        for step in (5, 1):
            for want in (225, 700):
                for stop in (1, 0):
                    r, d, l, hit = [], [], [], 0; dist = far if stop else None
                    for y in range(1, test):
                        y0, y1 = z + (y - 1) * Y, z + y * Y; w = V[y - 1]; g = np.sort(w[y0:y1][(np.arange(y0, y1) % step) == 0])[::-1]; lo, hi = 1, min(len(g) - 1, want * 60)
                        while hi - lo > max(1, want // 100): c = (lo + hi) // 2; lo, hi = (c, hi) if len(trades(w, s, P, dist, g[c], y0, y1, step)[0]) < want else (lo, c)
                        i, j = trades(w, s, P, dist, g[hi], y1, min(y1 + Y, n), step); sg = np.sign(s[i]); r += list(sg * (P[j] - P[i])); d += list(sg * (cD[j] - cD[i])); l += list(sg * (cD[j] - cD[i + 1])); hit += int((j - i < HOLD).sum())
                    r, d, l = np.array(r), np.array(d), np.array(l); yr = test - 1; ru = [B.ruin(r - c, len(r) / yr, 1) for c in COSTS]
                    print(f"USE|{tag}|{m}|{step}|{want}|{stop}|{len(r) / yr:.2f}|{r.mean():.5f}|{r.var():.5f}|{d.mean():.5f}|{l.mean():.5f}|{hit / len(r):.5f}|{r.min():.3f}|" + "|".join(f"{x[0]:.4f}" for x in ru) + f"|{ru[0][1]:.2f}", flush=True)
def total(files):
    from scipy.stats import t as T
    K, F = {}, {}
    for f in files:
        for x in open(f, encoding="utf-8"):
            q = x.strip().split("|")
            if q[0] == "USE": K.setdefault(tuple(q[3:7]), {})[int(q[2])] = [float(c) for c in q[7:]]
            if q[0] == "FADE": F.setdefault(q[3], {})[int(q[2])] = [float(c) for c in q[4:]]
    full = len(K) == 16 and all(sorted(d) == SEEDS for d in K.values()) and all(sorted(d) == SEEDS for d in F.values()) and len(F) == 2; S = sorted(set.intersection(*[set(d) for d in K.values()])); n = len(S); E = lambda x: T.ppf(.975, n - 1) * x.std(ddof=1) / n ** .5; f = lambda x, z=0: f"{x.mean():+.{z}f}+-{E(x):.{z}f}"
    A = {k: np.array([d[s] for s in S]).T for k, d in K.items()}; usd = lambda a, c=.39: a[0] * (a[3] - c); res = lambda a, c=.39: a[0] * (a[1] - c); print(f"seeds {S[0]}-{S[-1]} n {n} complete {full} · 95% t intervals")
    for k in sorted(A, key=lambda k: (k[2], k[3] == "0", k[0] != "L5", k[1] != "5")):
        a = A[k]; b = A["L5", "5", k[2], k[3]]; i = usd(a).argmin(); j = a[7].argmax()
        print(f"\n{k[0]} every {k[1]} · about {k[2]}/yr · {'stop' if k[3] == '1' else 'no stop'}: {a[0].mean():.0f}/yr · g drift {f(a[3] / a[2] ** .5, 3)} · spread ${a[2].mean() ** .5:.2f} · ${f(usd(a))}/yr by drift, {f(res(a))} by result (result minus drift {f(res(a) - usd(a))}) · minus L5 every 5 {f(usd(a) - usd(b))} by drift, {f(res(a) - res(b))} by result")
        print(f"   ruin {f(100 * a[7], 2)}% · worst seed ruin {100 * a[7].max():.1f}% (seed {S[j]}) · worst seed ${usd(a).min():.0f}/yr (seed {S[i]}) · median path ${f(a[10])}/yr · stopped {100 * a[5].mean():.2f}% · worst trade ${a[6].min():.2f} · one minute late ${f(a[0] * (a[4] - .39))}/yr · cost 0.28: ${f(usd(a, .28))}/yr ruin {f(100 * a[8], 2)}% · cost 0.55: ${f(usd(a, .55))}/yr ruin {f(100 * a[9], 2)}%")
    for w in ("700", "225"):
        for st in ("1", "0"): x = usd(A["D5", "1", w, st]) - usd(A["L5", "1", w, st]); u = 100 * (A["D5", "1", w, st][7] - A["L5", "1", w, st][7]); print(f"\nD5 every 1 minus L5 every 1 · {w}/yr · {'stop' if st == '1' else 'no stop'}: ${f(x)}/yr · ruin {f(u, 2)} points")
    for q, d in F.items(): a = np.array([d[s] for s in S]); print(f"FADE top {float(q):.0%}: g {f(a[:, 0], 3)} · left when 1/2/4 late by result " + "/".join(f"{a[:, i].mean() / a[:, 0].mean():.2f}" for i in (1, 2, 3)) + " · by drift " + "/".join(f"{a[:, i].mean() / a[:, 4].mean():.2f}" for i in (5, 6, 7)))
    a = A["L5", "1", "700", "1"]; x = usd(a) - usd(A["L5", "5", "700", "1"]); c = [("a paired gain above 0", x.mean() - E(x) > 0, f(x)), ("b ruin plus error at most 2%", a[7].mean() + E(a[7]) <= .02, f"{100 * (a[7].mean() + E(a[7])):.2f}%"), ("c at least $132.5", usd(a).mean() >= 132.5, f(usd(a)))]
    for q, ok, val in c: print("CRITERION", q, "PASS" if ok else "FAIL", val)
    print("VERDICT", ("PASS" if all(q[1] for q in c) else "FAIL") if full else "NONE, seeds missing")
def selftest():
    import s3c as C
    g = np.random.default_rng(1); w = g.normal(size=20000); s = g.normal(size=20000); P = np.cumsum(g.standard_t(4, 20100)); dist = np.full(20100, 6.); out = []
    for step in (1, 5): x = trades(w, s, P, None, 1., 0, 20000, step); y = C.trades(w, s, 1., 0, 20000, step, 5, None); out.append(np.array_equal(x[0], y[0]) and np.array_equal(x[1], y[1]))
    q = np.array([0, -1, -7, 9, 9, 9, 9, 9, 9, 9.]); one = np.r_[1., np.full(9, -9.)]; out.append([int(x[0]) for x in trades(one, one, q, np.full(10, 6.), 0, 0, 4, 1)] == [0, 2]); out.append([int(x[0]) for x in trades(one, -one, q, np.full(10, 6.), 0, 0, 4, 1)] == [0, 3]); out.append([int(x[0]) for x in trades(one, one, q, np.full(10, 7.5), 0, 0, 4, 1)] == [0, 5])
    i, j = trades(w, s, P, dist, 0., 0, 20000, 1); m = np.sign(s[i]) * (P[j] - P[i]); h = j - i < 5; out.append(h.any() and (m[h] <= -6).all() and (i[1:] >= j[:-1]).all()); out.append(all((np.sign(s[a]) * (P[a + 1:b] - P[a]) > -6).all() for a, b in zip(i, j)))
    out.append(len(set(SEEDS)) == 24); print("SELFTEST", "PASS" if all(out) else "FAIL", out); return not all(out)
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv[1:]
    if a == ["selftest"]: sys.exit(selftest())
    elif a[0] == "run": run(int(a[1]))
    else: total(a[1:])
