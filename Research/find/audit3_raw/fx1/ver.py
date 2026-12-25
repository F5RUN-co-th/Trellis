import sys, numpy as np
sys.path.insert(0, "Scripts"); sys.stdout.reconfigure(encoding="utf-8"); import fx1_dollar_lead as F; T = F.T
yr, lg, ld, _l, k = F.load("../data"); rg, rd = np.diff(lg), np.diff(ld); a, b = rg - rg.mean(), rd - rd.mean(); vol = T.vols(a); beta = (a * b).sum() / (b * b).sum(); g = np.random.default_rng(3); print("beta gold on dollar same day", beta.round(2))
for s in (0., .5, 1.):
    h = []
    for _ in range(3): f = F.flips(g, 200, len(a)); x = T.inject(b * f, 0., s / F.q252)[0]; h += list(F.stat(*F.parts(a * f + beta * (x - b * f) + rg.mean(), x + rd.mean(), vol)))
    h = np.array(h); print("dollar own trend", s, "found", (h > 1.62).mean().round(3), "mean t", h.mean().round(2), "n", len(h))
