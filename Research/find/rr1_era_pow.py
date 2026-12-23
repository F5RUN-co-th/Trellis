"""feasibility only, synthetic: a daily signal whose relation to gold reverses every E years. Which one-number test sees it? No real data."""
import numpy as np
g = np.random.default_rng(20261223); Y = 38; N = 252 * Y; W = 2000; a = np.exp(-1 / 60)
def sig():
    e = g.standard_normal((W, N)); x = np.empty((W, N)); x[:, 0] = e[:, 0]
    for t in range(1, N): x[:, t] = a * x[:, t - 1] + np.sqrt(1 - a * a) * e[:, t]
    return np.sign(x)
def stats(x, y):
    q = x * y; c = np.concatenate([np.zeros((W, 1)), np.cumsum(q, 1)], 1); o = {"static 2-sided": np.abs(c[:, -1]) / np.sqrt(N)}
    for L in (1, 3, 5, 8):
        k = 252 * L; s = np.sign(c[:, k:-1] - c[:, :-1 - k]); r = s * q[:, k:]; o[f"learn {L}y"] = r.sum(1) / np.sqrt(r.shape[1])
    for B in (3, 5, 10):
        e = np.arange(0, N + 1, 252 * B); d = np.diff(c[:, e], axis=1) / np.sqrt(252 * B); o[f"blocks {B}y"] = (d ** 2).sum(1)
    return o
x = sig(); z = g.standard_normal((W, N)); null = stats(x, z)
for m, lev in (("alone 5%", .05), ("one of 4 (1.25%)", .0125)):
    cut = {k: np.quantile(v, 1 - lev) for k, v in null.items()}; print("==", m)
    for sr in (.6, .9, 1.2):
        for E in (38, 19, 10, 5):
            f = np.where((np.arange(N) // (252 * E)) % 2 == 0, 1., -1.); s = stats(x, g.standard_normal((W, N)) + sr / np.sqrt(252) * x * f); print(f"SR {sr} flip every {E:2d}y: " + " ".join(f"{k} {(v > cut[k]).mean():.2f}" for k, v in s.items()), flush=True)
