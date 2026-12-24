# independent recompute of TM-1 and SD-1 from raw csv. nothing imported from the project
import csv, sys, numpy as np
from datetime import datetime, timedelta
sys.stdout.reconfigure(encoding="utf-8"); D = sys.argv[1]; which = sys.argv[2]; q = np.sqrt(252)
def rd(n, f): return {datetime.strptime(a, f): float(b) for a, b in list(csv.reader(open(f"{D}/{n}.csv", encoding="utf-8")))[1:] if b.strip() not in ("", ".")}
UK, US = "%d %b %Y", "%Y-%m-%d"; gold = rd("fix", UK)
if which == "tm":
    d = sorted(gold); lp = np.log([gold[x] for x in d]); r = np.diff(lp); d = d[1:]; n = len(r); e = r - r.mean()
    vol = np.array([np.sqrt(np.mean(e[k-60:k]**2)) for k in range(60, n)]); y = r[60:] / vol; dd = d[60:]
    byM = {}
    for k, x in enumerate(d): byM.setdefault((x.year, x.month), []).append(k)
    ks = sorted(byM); win = np.zeros(n, bool)
    for m in ks:
        idx = byM[m]; win[idx[:3]] = True
        if m != ks[-1]: win[idx[-1]] = True
    x = win[60:].astype(float); a = x - x.mean()
    def T(Y): c = Y - Y.mean(-1, keepdims=True); return (c * a).sum(-1) / np.sqrt((c**2 * a**2).sum(-1))
    t = T(y); lab = np.array([z.year * 12 + z.month + (z.day >= 16) for z in d]); lab -= lab[0]; g = np.random.default_rng(909001); E = e[60:] / vol; mv = r.mean() / vol; L = lab[60:]
    A = np.concatenate([np.abs(T(E * (g.integers(0, 2, (500, lab[-1] + 1)) * 2. - 1)[:, L] + mv)) for _ in range(200)])
    s = y[x == 1].std(); u = q * np.sqrt(x.mean()) / s; est = (y[x == 1].mean() - y[x == 0].mean()) * u; se = np.sqrt(y[x == 1].var() / x.sum() + y[x == 0].var() / (1 - x).sum()) * u; cut = np.quantile(A, .95)
    print(f"TM-1 own: days {len(y)} {dd[0]:%F}..{dd[-1]:%F} window {int(x.sum())} t {t:+.4f} p {(1 + (A >= abs(t)).sum()) / (len(A) + 1):.4f} ({len(A)}) cut {cut:.3f} size at 1.819 {(A > 1.819).mean():.4f} est {est:+.3f} [{est - 1.819 * se:+.3f},{est + 1.819 * se:+.3f}] at card cut")
else:
    fx = {k: rd("s_XUDL" + k, UK) for k in ("USS", "JYD", "SFD", "ERD")}; d = sorted(set(gold).intersection(*fx.values())); us = {k: rd(k, US) for k in ("DGS10", "NASDAQCOM", "DCOILWTICO")}
    def asof(s):
        ks = sorted(s); o = []; j = -1
        for x in d:
            while j + 1 < len(ks) and ks[j + 1] <= x: j += 1
            o.append(s[ks[j]] if j >= 0 else np.nan)
        return np.array(o)
    usd = (-np.log([fx["USS"][x] for x in d]) + np.log([fx["JYD"][x] for x in d]) + np.log([fx["SFD"][x] for x in d]) + np.log([fx["ERD"][x] for x in d])) / 4
    P = np.stack([np.log([gold[x] for x in d]), usd, asof(us["DGS10"]), np.log(asof(us["NASDAQCOM"])), np.log(asof(us["DCOILWTICO"]))]); R = np.diff(P); st = int(np.isnan(P[4]).sum()); R = np.nan_to_num(R); n = R.shape[1]
    I = np.arange(250, n - 1); m = np.array([R[j, (st if j == 4 else 0):].mean() for j in range(5)])[:, None] * np.where((np.arange(n) >= st) | (np.arange(5)[:, None] < 4), 1., 0.); E = R - m
    vol = np.array([np.sqrt(np.mean(E[0, i-60:i]**2)) for i in I])
    def stat(X, full=False):
        C = np.concatenate([np.zeros((5, 1)), np.cumsum(X, 1)], 1); C2 = np.concatenate([np.zeros((5, 1)), np.cumsum(X**2, 1)], 1); y = X[0, I + 1] / vol
        tr = lambda j: np.stack([np.sign(C[j, I] - C[j, I - L]) for L in (20, 60, 250)], 1); Z = np.c_[np.ones(len(I)), tr(0), tr(1).mean(1)]; o = []; Q1, _ = np.linalg.qr(Z); Q2, _ = np.linalg.qr(Z[st:])
        for j in range(5):
            s = st if j == 4 else 0; B = Q2 if j == 4 else Q1; ry = y[s:] - B @ (B.T @ y[s:]); v = np.sqrt((C2[j, I[s:]] - C2[j, I[s:] - 60]) / 60)
            for h in (1, 5):
                w = np.clip((C[j, I[s:]] - C[j, I[s:] - h]) / (v * np.sqrt(h)), -2, 2); w = w - B @ (B.T @ w); k = w * ry; V = k @ k + 2 * sum((1 - l / 6) * (k[l:] @ k[:-l]) for l in range(1, 6)); o.append((k.sum() / np.sqrt(V), k.sum() / np.sqrt(k @ k) * q / np.sqrt(len(k)), np.sqrt(V / (k @ k)) * q / np.sqrt(len(k))))
        o = np.array(o); return o if full else o[:, 0]
    o = stat(R, True); print(f"SD-1 own: returns {n} {d[0]:%F}..{d[-1]:%F} decisions {len(I)} oil starts {d[st]:%F}", flush=True)
    for (j, h), v in zip([(j, h) for j in ("gold", "usd", "rate", "stock", "oil") for h in (1, 5)], o): print(f"  {j} {h}d t {v[0]:+.3f} est {v[1]:+.3f} [{v[1] - 2.797 * v[2]:+.3f},{v[1] + 2.797 * v[2]:+.3f}]")
    N = int(sys.argv[3]); g = np.random.default_rng(909002); A = np.array([np.abs(stat(E * (g.integers(0, 2, n) * 2. - 1) + m)).max() for _ in range(N)]); t = np.abs(o[:, 0]).max(); print(f"  max|t| {t:.3f} p {(1 + (A >= t).sum()) / (N + 1):.4f} ({N}) cut {np.quantile(A, .95):.3f}")
