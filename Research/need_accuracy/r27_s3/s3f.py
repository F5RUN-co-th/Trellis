#!/usr/bin/env python3
"""s3 - how much direction can be learned, and which label gets closest. Simulated prices only.
Labels compared on the same worlds and seeds (five training years, same 14 features, same LightGBM settings as r20_label):
  L15   = 15-minute label every 15 (old)            L5 = 5-minute label every 5 (best existing)     L3 = 3-minute label every 1 (existing)
  M1    = 1-minute label every 1, clipped           S1 = same, but label = likelihood score of a t noise fitted on training data (locally optimal weak-signal detector)
  D5    = S1 fitted on two time halves, each half predicts the other; label = sum of the five predicted one-minute drifts; model fitted on that (law of iterated expectations)
FIXED BEFORE RUNNING (28 Dec 2026). Development seeds 401-402, judged on 411 and up.
  Primary: world mix 0.08, D5 against L5: corr(prediction, true drift over the next 5 minutes) up by at least 10 percent, paired 95 percent interval excludes 1.
  Second (separate): drift gain per trade (true drift / spread of result), hold 5, 1 percent cell, paired difference interval above 0.
  null: g interval must include 0 for every label. turn = rule weights wander with a one-year half life. quote = observed price carries noise 0.3 of one-minute spread, money counted on the clean price.
  Added after development seed 401, before any judged seed: O5 = same model fitted on the noise-free 5-minute drift (ceiling for these features and model size; "known" = true drift of this minute only and is not a ceiling),
  A5 = average of L3 and D5. The version of D5 without the score label is compared on development seeds only. Model sizes stay at 200 rounds. The primary criterion is unchanged.
  Passing means a better way to learn, not that gold has direction.
Thresholds always come from the previous test year. unit: old method, hold 15, top 1 percent, spread $5.04. cost $0.39. survive = (mean-cost)/var/0.01956, 1 = line.
usage: s3.py selftest | run WORLD AMP SEED | curve WORLD AMP SEED | sum FILES | fx"""
import os, sys, math, time
import numpy as np
REPO = "/home/dev-ai/trellis-test/probe_r26/repo"; sys.path[:0] = [REPO + "/Research/need_accuracy", REPO + "/Research/find/se_r20"]
import r20_label as R
Y = R.YR * R.DAY; COST = .39

def turn(amp, seed, years, fixed=False):
    """mix world of se22b with nine rule weights that wander (AR, one-year half life, unit variance) in place of constant 1"""
    from scipy.signal import lfilter
    n = years * Y; g = np.random.default_rng(seed); u = (g.standard_t(4, n) / 2 ** .5).tolist(); vol = np.exp(lfilter([.016], [1, -.9995], g.normal(size=n))).tolist()
    h = np.random.default_rng(seed + 10 ** 6); ph = .5 ** (1 / 252); B = [h.normal(size=9)]
    for _ in range(years * 252): B.append(ph * B[-1] + math.sqrt(1 - ph * ph) * h.normal(size=9))
    B = np.ones((len(B), 9)).tolist() if fixed else np.array(B).tolist()
    p = [0.] * (n + 1); mu = [0.] * n; f = sl = 1.; tanh = math.tanh; sg = lambda z: 1. if z > 0 else -1.
    for t in range(n):
        if t >= 240:
            b0 = B[t // R.DAY]; v = math.sqrt(sl); P = p[t]; c = (P - p[t - 5]) / v / 5 ** .5; q = f / sl; x = min(max(abs(c) - 1., 0.), 5.) * (1 if q > 1.21 else .2); m = -math.copysign(x, c)
            a = (P - p[t - 1]) / v; b = (P - p[t - 3]) / v / 3 ** .5; d = (P - p[t - 15]) / v / 15 ** .5; e = (P - p[t - 60]) / v / 60 ** .5; q2 = math.sqrt(q)
            hh = (-tanh(c) * (q2 > 1.1) * b0[1] + sg(a) * (abs(d) > 1) * b0[2] - sg(b) * (abs(e) < .5) * b0[3] + sg(d) * (q2 < .9) * b0[4] - tanh(e) * (abs(c) > 1) * b0[5] + sg(a * c) * sg(d) * .7 * b0[6] + sg(b) * (d * e < 0) * b0[7] - sg(d) * (abs(a) > 1.5) * b0[8]) / 2.2
            mu[t] = amp * (.5 * m * b0[0] + .5 * hh)
        x = vol[t] * (mu[t] + u[t]); p[t + 1] = p[t] + x; f += (x * x - f) / 10; sl += (x * x - sl) / 240
    return np.array(p), np.array(mu + [0.])

def world(kind, amp, seed, years):
    """-> clean price, observed price, true drift in price units per minute, true drift in spread units"""
    if kind == "turn": p, mu = turn(amp, seed, years)
    elif kind == "null": p, mu = R.world("null", amp, seed, years)
    else:
        import se22b as S; p, mu = S.world("mix" if kind == "quote" else kind, amp, seed, years)
    from scipy.signal import lfilter
    n = len(p) - 1; g = np.random.default_rng(seed); g.standard_t(4, n); vol = np.exp(lfilter([.016], [1, -.9995], g.normal(size=n)))
    o = p + np.r_[vol, vol[-1]] * .3 * np.random.default_rng(seed + 2 * 10 ** 6).normal(size=n + 1) if kind == "quote" else p
    return p, o, np.r_[vol * mu[:-1], 0.], mu

def fit(X, y, gap, w=None, rounds=200):
    import lightgbm as lgb
    return lgb.train(dict(R.LGB, min_data_in_leaf=1000 * 15 // gap), lgb.Dataset(X, y, weight=w, params=dict(max_bin=63, verbose=-1)), rounds)
pr = lambda b, X: b.predict(X, num_threads=1)

def tfit(z):
    """t noise by maximum likelihood on a grid -> degrees of freedom, scale"""
    z = z[:: max(1, len(z) // 200000)]; best = None
    for nu in (2.5, 3, 3.5, 4, 5, 6, 8, 12, 30):
        for s in np.linspace(.4, 1.1, 29):
            l = math.lgamma((nu + 1) / 2) - math.lgamma(nu / 2) - .5 * math.log(nu * math.pi) - math.log(s) - (nu + 1) / 2 * np.log1p((z / s) ** 2 / nu).mean()
            if best is None or l > best[0]: best = (l, nu, s)
    return best[1:]
def scorelab(z, nu, s):
    """score of a location shift divided by its information: unbiased for a small shift, smallest possible variance"""
    J = (nu + 1) / (nu + 3) / s ** 2; return (nu + 1) * z / (nu * s * s + z * z) / J

def labels(o, X, v, end, which, start=300, w=None):
    """yield name, function(features) -> expected 5-minute move in units of v"""
    W = (lambda i: None) if w is None else (lambda i: .5 ** ((end - i) / Y / w)); r5 = 5 ** .5
    for name, H, gap in (("L15", 15, 15), ("L5", 5, 5), ("L3", 3, 1)):
        if name in which:
            i = np.arange(start, end - 60, gap); b = fit(X[i], np.clip((o[i + H] - o[i]) / (v[i] * H ** .5), -5, 5), gap, W(i)); k = 5 / H ** .5; yield name, (lambda Z, b=b, k=k: k * pr(b, Z))
    i = np.arange(start, end - 60); z = (o[i + 1] - o[i]) / v[i]
    # one factor turns a one-minute drift into a five-minute move; one parameter, from training data
    kap = lambda q: float((q * np.clip((o[i + 5] - o[i]) / v[i], -11, 11)).sum() / (q * q).sum())
    if "M1" in which: b = fit(X[i], np.clip(z, -5, 5), 1, W(i)); k = kap(pr(b, X[i])); yield "M1", (lambda Z, b=b, k=k: k * pr(b, Z))
    if "S1" in which or "D5" in which:
        nu, s = tfit(z); y = scorelab(z, nu, s); print(f"NOISE|nu {nu} scale {s:.3f} information {(nu + 1) / (nu + 3) / s ** 2:.3f} variance of label {y.var():.3f} of raw {z.var():.3f}", flush=True)
    if "S1" in which: b = fit(X[i], y, 1, W(i)); k = kap(pr(b, X[i])); yield "S1", (lambda Z, b=b, k=k: k * pr(b, Z))
    for name, y in ([("D5c", np.clip(z, -5, 5))] if "D5c" in which else []) + ([("D5", y)] if "D5" in which else []):
        h = len(i) // 2; A, B = i[:h - 300], i[h + 300:]; e = np.full(len(o), np.nan)
        ba = fit(X[A], y[:h - 300], 1, W(A)); bb = fit(X[B], y[h + 300:], 1, W(B)); e[i[:h]] = pr(bb, X[i[:h]]); e[i[h:]] = pr(ba, X[i[h:]])
        j = i[:-5][::2]; t = sum(e[j + q] for q in range(5)); b = fit(X[j], t, 2, W(j)); yield name, (lambda Z, b=b: pr(b, Z))
    if "O5" in which: c = np.r_[0, np.cumsum(which["O5"])]; j = i[:-5][::2]; b = fit(X[j], (c[j + 5] - c[j]) / v[j], 2, W(j)); yield "O5", (lambda Z, b=b: pr(b, Z))

def ruin(z, per, seed, n=2000, block=10):
    """five years from $100 at 0.01, blocks of 10 trades in a row"""
    if len(z) < 30: return float("nan"), float("nan")
    g = np.random.default_rng(seed); k = max(1, round(per * 5 / block)); c = np.cumsum(z[(g.integers(0, len(z) - block + 1, (n, k))[:, :, None] + np.arange(block)).reshape(n, -1)], 1); d = c.min(1) <= -100; return d.mean(), (np.median(np.where(d, -100, c[:, -1]))) / 5

def judge(tag, name, s, p, D, v, at, unit, test):
    yr = np.minimum((at - at[0]) // Y, test - 1); vd = v[at] * unit; cD = np.r_[0, np.cumsum(D)]; d5 = (cD[at + 5] - cD[at]) / v[at]
    print(f"CORR|{tag}|{name}|{np.corrcoef(s, d5)[0, 1] if D.any() else 0:.5f}", flush=True)
    for rank, w in (("strength", np.abs(s)), ("survive", (np.abs(s) * vd - COST) / vd ** 2)):
        for q in (.01, .003, .001):
            cut = np.array([np.inf] + [np.quantile(w[yr == y - 1], 1 - q) for y in range(1, test)])[yr]; k = []; last = -1
            for j in np.flatnonzero(w >= cut):
                if at[j] >= last: k.append(j); last = at[j] + 5
            k = np.array(k, int); a = at[k]; sg = np.sign(s[k]); r = sg * (p[a + 5] - p[a]) * unit; d = sg * (cD[a + 5] - cD[a]) * unit; l = sg * (cD[a + 5] - cD[a + 1]) * unit; sd = r.std(); y = test - 1; u, g = ruin(r - COST, len(k) / y, 1)
            print(f"CELL|{tag}|{name}|{rank}|{q}|{len(k) / y:.1f}|{r.mean():.4f}|{sd:.4f}|{d.mean():.4f}|{l.mean():.4f}|{u:.4f}|{g:.2f}", flush=True)

def run(kind, amp, seed):
    test = 3 if kind == "turn" else 7; t0 = time.time(); p, o, D, mu = world(kind, amp, seed, R.TRAIN + test); X, v = R.features(o); end = R.TRAIN * Y; tag = f"{kind} {amp}|{seed}"; at = np.arange(end + 240, len(p) - 61, 5); print("T world", round(time.time() - t0), flush=True); unit = None
    a = np.arange(end + 240, len(p) - 61, 15)
    want = dict.fromkeys(("L15", "L5", "L3", "D5")); keep = {}
    if D.any(): want["O5"] = D
    for name, f in labels(o, X, v, end, want):
        if unit is None: q = np.abs(f(X[a])); k = q >= np.quantile(q, .99); unit = 5.04 / (p[a[k] + 15] - p[a[k]]).std()
        s = f(X[at]); keep[name] = s; judge(tag, name, s, p, D, v, at, unit, test); print("T", name, round(time.time() - t0), flush=True)
    judge(tag, "A5", (keep["L3"] + keep["D5"]) / 2, p, D, v, at, unit, test)
    if kind == "turn":
        for name, f in labels(o, X, v, end, ("L5", "D5"), w=1.): judge(tag, name + "recent", f(X[at]), p, D, v, at, unit, test)
    judge(tag, "known", mu[at] * (1 if D.any() else 0) + 1e-12, p, D, v, at, unit, test)

def dev(kind, amp, seed):
    """development seeds only: is the model size or the noise the limit?"""
    p, o, D, mu = world(kind, amp, seed, R.TRAIN + 3); X, v = R.features(o); end = R.TRAIN * Y; at = np.arange(end + 240, len(p) - 61, 5); cD = np.r_[0, np.cumsum(D)]; d5 = (cD[at + 5] - cD[at]) / v[at]; i = np.arange(300, end - 60); z = (o[i + 1] - o[i]) / v[i]; nu, s = tfit(z); h = len(i) // 2; t0 = time.time()
    say = lambda n, f: print(f"DEV|{kind} {amp}|{seed}|{n}|{np.corrcoef(f, d5)[0, 1]:.4f}|{time.time() - t0:.0f}s", flush=True)
    for r in (200, 600): k = i[::5]; say(f"L5 rounds {r}", pr(fit(X[k], np.clip((o[k + 5] - o[k]) / v[k] / 5 ** .5, -5, 5), 5, rounds=r), X[at]))
    j = i[:-5][::2]; say("O5 (noise-free 5-minute drift) 200", pr(fit(X[j], (cD[j + 5] - cD[j]) / v[j], 2), X[at])); say("O5 600", pr(fit(X[j], (cD[j + 5] - cD[j]) / v[j], 2, rounds=600), X[at]))
    for lab, y in (("clip", np.clip(z, -5, 5)), ("score", scorelab(z, nu, s))):
        for r in (200, 600):
            if lab == "clip" and r == 600: continue
            ba, bb = fit(X[i[:h - 300]], y[:h - 300], 1, rounds=r), fit(X[i[h + 300:]], y[h + 300:], 1, rounds=r); e = np.full(len(o), np.nan); e[i[:h]] = pr(bb, X[i[:h]]); e[i[h:]] = pr(ba, X[i[h:]]); t = sum(e[j + q] for q in range(5))
            say(f"D5 teacher {lab} {r} student 200", pr(fit(X[j], t, 2), X[at]))

def curve(kind, amp, seed):
    """odds = corr^2/(1-corr^2) relative to a very long fit should grow in proportion to years if the bound holds"""
    p, o, D, mu = world(kind, amp, seed, 13); X, v = R.features(o); end = 10 * Y; at = np.arange(end + 240, len(p) - 61, 5); cD = np.r_[0, np.cumsum(D)]; d5 = (cD[at + 5] - cD[at]) / v[at]
    for yrs in (1.25, 2.5, 5, 10):
        for name, f in labels(o, X, v, end, dict(L5=0, S1=0, D5=0, O5=D), start=int(end - yrs * Y) + 300): print(f"CURVE|{kind} {amp}|{seed}|{name}|{yrs}|{np.corrcoef(f(X[at]), d5)[0, 1]:.5f}", flush=True)

def total(files):
    C, L, K = {}, {}, {}
    for f in files:
        for x in open(f, encoding="utf-8"):
            q = x.strip().split("|")
            if q[0] == "CORR": C.setdefault(q[1], {}).setdefault(q[3], {})[q[2]] = float(q[4])
            if q[0] == "CELL": L.setdefault((q[1], q[4], q[5]), {}).setdefault(q[3], {})[q[2]] = [float(z) for z in q[6:]]
            if q[0] == "CURVE": K.setdefault((q[1], q[3]), {}).setdefault(float(q[4]), []).append(float(q[5]))
    ci = lambda x: (x.mean(), 1.96 * x.std(ddof=1) / len(x) ** .5)
    for w, d in C.items():
        S = sorted(d["L5"]); b = np.array([d["L5"][s] for s in S]); print(f"\n== {w} seeds {S[0]}-{S[-1]} n {len(S)} · corr with true 5-minute drift")
        for n, e in d.items():
            a = np.array([e[s] for s in S]); m, h = ci(a); t = f"  {n:9s} {m:.3f} +-{h:.3f}"
            if not w.startswith("null") and (a > 0).all() and (b > 0).all(): r = np.log(a / b); q = ci(r); t += f" · against L5 x{math.exp(q[0]):.3f} [{math.exp(q[0] - q[1]):.3f}, {math.exp(q[0] + q[1]):.3f}] · smallest change 80% detectable {100 * (math.exp(2.8 * q[1] / 1.96) - 1):.1f}%"
            print(t)
    for (w, rank, q), d in L.items():
        S = sorted(d["L5"]); A = {n: np.array([e[s] for s in S]) for n, e in d.items()}; print(f"\n-- {w} · rank {rank} · top {float(q):.1%} · hold 5 · n {len(S)}")
        g0 = A["L5"][:, 3] / A["L5"][:, 2]
        for n, a in A.items():
            N, m, sd, dr, late, u, med = a.T; tot = N.sum(); mm = (N * m).sum() / tot; dd = (N * dr).sum() / tot; var = (N * (sd ** 2 + m ** 2)).sum() / tot - mm ** 2; g = ci(m / sd); gd = ci(dr / sd); df = ci(dr / sd - g0)
            print(f"  {n:9s} {N.mean():5.0f}/yr · g {g[0]:+.3f}+-{g[1]:.3f} · drift g {gd[0]:+.3f}+-{gd[1]:.3f} (minus L5 {df[0]:+.3f}+-{df[1]:.3f}) · spread ${var ** .5:.2f} · net by drift ${dd - COST:+.2f} by result ${mm - COST:+.2f} · survive by drift {(dd - COST) / var / .01956:+.2f} by result {(mm - COST) / var / .01956:+.2f} · ruin5y {np.nanmean(u):.1%} median ${np.nanmean(med):+.0f}/yr · kept if 1 min late {(N * late).sum() / (N * dr).sum() if dd else 0:.2f}")
    for k, d in K.items(): print("CURVE", *k, " · ".join(f"{y:g}y corr {np.mean(c):.3f} odds {np.mean(np.array(c) ** 2 / (1 - np.array(c) ** 2)):.3f}" for y, c in sorted(d.items())), "n", len(next(iter(d.values()))))

def fx():
    """recorded numbers only: CLAIM-0050 r at 1/8, 1/4, 1/2, 1 of the data. 1/r_out^2 = 1/R^2 + (K/N)/R^4"""
    x = np.array([8, 4, 2, 1.]); y = np.array([.0138, .0188, .0225, .0258]); w = y ** 3 / 2   # equal error in r -> error of 1/r^2 is 2/r^3
    A = np.stack([np.ones(4), x], 1); b = np.linalg.lstsq(A * w[:, None], w / y ** 2, rcond=None)[0]; Rr = b[0] ** -.5
    print(f"FX average of two pairs (CLAIM-0050, hold 15): limit R {Rr:.4f} · share learned rho {.0258 / Rr:.2f} · K/N at full data {b[1] * Rr ** 4:.2e} · fit", (A @ b) ** -.5)
    for M in (2, 4, 8, 1e9): print(f"  information x{M:g}: r {(b[0] + b[1] / M) ** -.5:.4f}")

def selftest():
    import se22b as S
    bad = []; T = lambda n, c: (print("PASS " if c else "FAIL ", n), c or bad.append(n)); a, m = turn(.08, 5, 1, fixed=True); b, m2 = S.world("mix", .08, 5, 1); T("turn with fixed weights equals mix", np.array_equal(a, b) and np.array_equal(m, m2))
    for k, amp in (("mix", .08), ("rare", .065), ("turn", .08), ("null", 0.)):
        p, o, D, mu = world(k, amp, 7, 1); n = len(p) - 1; g = np.random.default_rng(7); u = g.standard_t(4, n) / 2 ** .5; from scipy.signal import lfilter; vol = np.exp(lfilter([.016], [1, -.9995], g.normal(size=n))); T(f"{k}: price step = drift + noise", np.allclose(np.diff(p), D[:-1] + vol * u))
    p, o, D, mu = world("quote", .08, 7, 1); T("quote noise only in observed", abs(np.diff(o).var() / np.diff(p).var() - 1.18) < .06)
    z = np.random.default_rng(1).standard_t(4, 400000) / 2 ** .5; nu, s = tfit(z); y0, y1 = scorelab(z, nu, s), scorelab(z + .05, nu, s); T(f"noise fit nu {nu} scale {s:.3f}", nu == 4 and abs(s - .707) < .03); T(f"score label unbiased {(y1 - y0).mean():.4f} and variance {y0.var():.3f} (theory 0.700)", abs((y1 - y0).mean() - .05) < .003 and abs(y0.var() - .7) < .02)
    e = np.random.default_rng(2).normal(.2, 5, 5000); r = ruin(e, 600, 1); T(f"ruin {r[0]:.3f} formula {math.exp(-2 * .2 * 100 / 25):.3f} upper bound", r[0] <= math.exp(-1.6) + .05)
    print("SELFTEST", "FAIL" if bad else "PASS", bad); return bool(bad)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv[1:]; sys.argv = sys.argv[:1]
    if a == ["selftest"]: sys.exit(selftest())
    elif a == ["fx"]: fx()
    elif a[0] == "sum": total(a[1:])
    elif (a[0] == "run" and a[1] in ("turn", "quote", "decay") and int(a[3]) > 414) or (a[0] == "curve" and int(a[3]) > 421): print("SKIPPED to save time, decided before any result of this world")
    elif a[0] == "run": run(a[1], float(a[2]), int(a[3]))
    elif a[0] == "dev": dev(a[1], float(a[2]), int(a[3]))
    elif a[0] == "curve": curve(a[1], float(a[2]), int(a[3]))
