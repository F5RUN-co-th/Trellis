"""review probe round 4: every replicate sign-flips gold; the statistic on unflipped gold is never computed"""
import sys, os, csv, hashlib
S = "/home/dev-ai/trellis-test/probe_rr1/repo6/Scripts"; D = "/home/dev-ai/trellis-test/probe_rr1/data"
sys.path.insert(0, S); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, rr1_real_era as A
M, F, T = A.M, A.F, A.T; g = np.random.default_rng(90210); mode = sys.argv[1]
def P(*a): print(*a, flush=True)
def pair(t1, t0, nm):
    c = np.quantile(t0, .95); r = (t1 > c).mean(); P(f"{nm}: linked rate {r:.4f} (se {np.sqrt(r*(1-r)/len(t1)):.4f}, cut from unlinked {c:.3f}) · mean t linked {t1.mean():+.3f} unlinked {t0.mean():+.3f} · n {len(t1)}")
if mode == "real":
    h = lambda b: hashlib.sha256(b).hexdigest(); rd = lambda f: open(f, "rb").read(); lf = lambda f: h(rd(os.path.join(S, f)).replace(b"\r\n", b"\n"))
    c = lf("td1_daily_trend.py")
    for f in ("fx1_dollar_lead.py", "mx1_macro_trend.py", "rr1_real_era.py"): c = h((lf(f) + c).encode())
    fs = ["fix.csv"] + [f"s_XUDL{k}.csv" for k in ("USS", "JYD", "SFD", "ERD")] + ["DGS10.csv", "NASDAQCOM.csv", "DCOILWTICO.csv", "CPIAUCNS.csv"]; P("freeze hash recomputed", h((c + "".join(h(rd(os.path.join(D, f))) for f in fs)).encode()))
    yr, R5, _s, k = M.load(D); low = A.load(D)[3]; R = R5[:3]; m = R.mean(1, keepdims=True); E = R - m; vol = T.vols(E[0]); n = R.shape[1]; i = T.days(n)
    rate = A.column(os.path.join(D, "DGS10.csv")); C = {(t.year, t.month): v for t, v in A.column(os.path.join(D, "CPIAUCNS.csv"))}
    def infl(t): a, b = divmod(t.year * 12 + t.month - 3, 12); return 100 * (C[(a, b + 1)] / C[(a - 1, b + 1)] - 1)
    pre = np.array([v - infl(t) for t, v in rate if t < k[0]]); inf = np.array([infl(t) for t in k]); r0 = [v for t, v in rate if t <= k[0]][-1]
    def lows(d): return np.stack([A.against_base(np.r_[pre, r0 + np.r_[0., np.cumsum(x)] - inf])[len(pre):] for x in d])
    P("signal rebuilt from own path agrees with card signal on", round(float((lows(R[2:3])[0] == low).mean()), 4), "of days")
    z = E[0] / E[0].std(); e = E[2] / E[2].std(); c0 = (z * e).mean(); w = e - c0 * z; w /= w.std(); P("same-day corr gold-rate", round(float(c0), 3))
    for nm, x in [("actual same-day link", E[2])] + [(f"link forced to corr {c:+.2f} all days", E[2].std() * (c * z + np.sqrt(1 - c * c) * w)) for c in (-.2, .13, .27)]:
        a, b, sw = [], [], []
        for _ in range(120):
            f = g.integers(0, 2, (50, n)) * 2. - 1; B = np.stack([E[0] * f, E[1] * f], 1) + m[:2]; L = lows(x * f + m[2]); Z, y = A.parts(B, vol)
            for o, LL in ((a, L), (b, np.roll(L, 1, 0))): u, v = A.clear(Z, LL[:, i], y); o.append(A.tval(u * v))
            sw.append((np.diff(L, axis=1) != 0).sum(1))
        pair(np.concatenate(a), np.concatenate(b), nm); P("   side changes, median", np.median(np.concatenate(sw)))
if mode == "fake":
    n = 9500; i = T.days(n); a = {c: [] for c in (-.2, 0., .2)}; b = {c: [] for c in a}
    for _ in range(400):
        r0, d0 = F.pair(g, n); r0 = r0 - r0.mean(); d0 = d0 - d0.mean(); v = T.garch(g, n); v = (v - v.mean()) / v.std(); vol = T.vols(r0); f = g.integers(0, 2, (12, n)) * 2. - 1; Z, y = A.parts(np.stack([r0 * f, d0 * f], 1) + 2e-4 * np.array([1., 0.])[:, None], vol)
        for c in a:
            q = .01 * (c * r0 / r0.std() + np.sqrt(1 - c * c) * v); L = np.stack([A.fake_low(np.stack([r0, d0, q * s])) for s in f])
            for o, LL in ((a, L), (b, np.roll(L, 1, 0))): u, w = A.clear(Z, LL[:, i], y); o[c].append(A.tval(u * w))
    for c in a: pair(np.concatenate(a[c]), np.concatenate(b[c]), f"synthetic world corr {c:+.1f}")
