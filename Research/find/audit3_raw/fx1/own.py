import sys, numpy as np
sys.path.insert(0, "Scripts"); sys.stdout.reconfigure(encoding="utf-8"); import fx1_dollar_lead as F; T = F.T
yr, lg, ld, _l, k = F.load("../data"); rg, rd = np.diff(lg), np.diff(ld); vg, vd = T.vols(rg - rg.mean()), T.vols(rd - rd.mean()); i = T.days(len(rg)); D, G, y = F.parts(rg, rd, vg); u = -rd[i + 1] / vd[i - T.V]; g = np.random.default_rng(11)
print("dollar trend on dollar itself: t %.2f" % T.stat(D, u), "p %.3f" % T.pval(T.null(rd, g, 2000), T.observed(rd)), "| ratio/yr %.2f" % ((D * u).mean() / (D * u).std() * F.q252))
_b, (d, e, w) = F.clear(G, D, y, u); b = (e * w).sum() / (w * w).sum(); s = lambda q: q.sum() / np.sqrt((q ** 2).sum()); tot = (d * e).sum()
print("beta gold on dollar same holding day %.2f" % b, "| share of the effect passing through the same-day dollar move %.2f" % (b * (d * w).sum() / tot), "| t of the part not passing through %.2f" % s(d * (e - b * w)))
Y = yr[i + 2]; q = d * e; o = np.argsort(-np.abs(q)); print("t without the 20 / 100 largest days", [round(float(s(np.delete(q, o[:n]))), 2) for n in (20, 100)], "| t by half", [round(float(F.stat(D[m], G[m], y[m])), 2) for m in (Y < 1998, Y >= 1998)])
