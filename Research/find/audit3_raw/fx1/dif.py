import sys, math, numpy as np
sys.path.insert(0, "Scripts"); sys.stdout.reconfigure(encoding="utf-8"); import fx1_dollar_lead as F; T = F.T; g = np.random.default_rng(5)
P = lambda t: math.erfc(abs(t) / 2 ** .5)
def slope(d, e, x):
    """ผลเปลี่ยนตาม x ไหม: ถดถอย e บน d และ d·x (se แบบ robust)"""
    x = (x - x.mean()) / x.std(); Z = np.c_[d, d * x]; b, *_ = np.linalg.lstsq(Z, e, rcond=None); u = e - Z @ b; A = np.linalg.inv(Z.T @ Z); V = A @ ((Z * u[:, None]).T @ (Z * u[:, None])) @ A; t = b[1] / V[1, 1] ** .5; return round(float(t), 2), round(P(t), 3)
yr, lg, ld, _l, k = F.load("../data"); rg, rd = np.diff(lg), np.diff(ld); vg, vd = T.vols(rg - rg.mean()), T.vols(rd - rd.mean()); i = T.days(len(rg)); D, G, y = F.parts(rg, rd, vg); u = -rd[i + 1] / vd[i - T.V]; _b, (d, e, w) = F.clear(G, D, y, u); Y = yr[i + 2]
print("FX-1 effect vs time (slope t, p):", slope(d, e, np.arange(len(d)) * 1.), "| before/after 1998 difference:", slope(d, e, (Y >= 1998) * 1.))
n = len(d); s = []
for _ in range(3000): o = (g.integers(0, n - 60, n // 60 + 1)[:, None] + np.arange(60)).ravel()[:n]; b = (e[o] * w[o]).sum() / (w[o] ** 2).sum(); s.append(b * (d[o] * w[o]).sum() / (d[o] * e[o]).sum())
print("share through the same day 5-95%:", np.quantile(s, [.05, .5, .95]).round(2))
yr, lp = T.load("../data/fix.csv"); r = np.diff(lp); i = T.days(len(r)); v = T.vols(r - r.mean()); S, y = T.parts(r, v); q = np.argsort(np.argsort(v[i - T.V])) * 1.
print("TD-1 effect vs volatility rank:", slope(S - S.mean(), y - y.mean(), q), "| vs time:", slope(S - S.mean(), y - y.mean(), np.arange(len(y)) * 1.))
