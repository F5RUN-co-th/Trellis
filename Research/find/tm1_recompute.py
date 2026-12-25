# -*- coding: utf-8 -*-
"""tm1_recompute - independent recomputation of card TM-1 (CLAIM-0043) by the reviewing Engineer. Imports no project code.
usage: tm1_recompute.py <fix.csv> <n_flips> <seed> [<seed> ...]
Part A = the registered numbers. Part B = post-hoc checks of the same cell (not decisions, no new cell or window)."""
import math, sys
from datetime import date
import numpy as np

MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
days, price = [], []
for line in open(sys.argv[1], encoding="utf-8").read().splitlines()[1:]:
    a, b = line.split(",")
    if b.strip():
        q = a.strip('"').split(); days.append(date(int(q[2]), MON[q[1]], int(q[0]))); price.append(float(b))
assert all(u < v for u, v in zip(days, days[1:])) and days[-1] == date(2017, 5, 26) and min(price) > 0
N, SEEDS, ANN, W = int(sys.argv[2]), [int(s) for s in sys.argv[3:]], math.sqrt(252), 60

ret = np.array([math.log(v / u) for u, v in zip(price, price[1:])]); rd = days[1:]; mu = ret.mean(); dev = ret - mu
vol = np.array([math.sqrt(np.mean(dev[i - W:i] ** 2)) for i in range(W, len(ret))])          # only the 60 returns before day i
R, D = ret[W:], rd[W:]
# window: rank counted from the front and from the back inside each calendar month
month = {}
for k, t in enumerate(rd): month.setdefault((t.year, t.month), []).append(k)
inside = set()
for key, ks in month.items():
    inside.update(ks[:3])
    if key != (2017, 5): inside.add(ks[-1])          # May 2017 is not complete in the file
x = np.array([1. if k in inside else 0. for k in range(W, len(ret))])
half = np.array([t.year * 24 + 2 * (t.month - 1) + (t.day >= 16) for t in D]); blk = (half + 1) // 2; blk -= blk[0]          # 16th .. 15th
nb = blk[-1] + 1; agg = lambda v: np.bincount(blk, v, nb)


def tstat(y, x):
    a = x - x.mean(); e = y - y.mean(); return (a * e).sum() / math.sqrt(((a * e) ** 2).sum())


def flips(scale, n, seed):
    """t of (sign x deviation + mean) / scale, one sign per block, from block sums; denominator recomputed for every draw"""
    g = np.random.default_rng(seed); a = x - x.mean(); a2 = a * a; e = R - mu; n_ = len(x)
    A, B1, B2, B3 = agg(a * e / scale), agg(e / scale), agg(a2 * e / scale), agg(a2 * 2 * mu * e / scale ** 2)
    c0, c1, c2, c3 = (a * mu / scale).sum(), (mu / scale).sum(), (a2 * mu / scale).sum(), (a2 * (e ** 2 + mu ** 2) / scale ** 2).sum(); sa = a2.sum(); out = []
    while n > 0:
        k = min(n, 5000); s = g.choice([-1., 1.], (k, nb)); m = (s @ B1 + c1) / n_
        out.append((s @ A + c0) / np.sqrt(s @ B3 + c3 - 2 * m * (s @ B2 + c2) + m * m * sa)); n -= k
    return np.concatenate(out)


def est(y):
    h, o = y[x == 1], y[x == 0]; u = ANN * math.sqrt(x.mean()) / h.std(); return (h.mean() - o.mean()) * u, math.sqrt(h.var() / len(h) + o.var() / len(o)) * u


y = R / vol; t = tstat(y, x); d, se = est(y)
print(f"A. {len(y)} days {D[0]} to {D[-1]} | in window {int(x.sum())} | blocks {nb} | t {t:+.4f} | estimate {d:+.4f} per year")
g1 = np.random.default_rng(1); S = g1.choice([-1., 1.], (5, nb)); direct = [tstat(((R - mu) * q[blk] + mu) / vol, x) for q in S]; print(f"   block-sum formula vs direct t, 5 draws, largest gap {np.abs(flips(vol, 5, 1) - direct).max():.1e}")
for sd in SEEDS:
    M = np.abs(flips(vol, N, sd)); c = np.quantile(M, .95); print(f"   seed {sd}: p {(1 + (M >= abs(t)).sum()) / (N + 1):.4f} | cut {c:.3f} | 95% {d - c * se:+.3f} to {d + c * se:+.3f}")
for a in (1979, 1989, 1999, 2009): w = np.array([a <= q.year < a + 10 for q in D]); print(f"   {a}-{a + 9}: t {tstat(y[w], x[w]):+.2f}")
turn = np.abs(np.diff(np.r_[0., x])); v = R * x * np.sign(t); print("   raw, sign of t: " + " | ".join(f"{k * 100:.3f}% per side {(v - k * turn).mean() / (v - k * turn).std() * ANN:+.3f}" for k in (0, .00015, .0005)) + f" | long every day {R.mean() / R.std() * ANN:+.3f}")

print("B. post-hoc, same cell only")
one = np.ones(len(R)); M = np.abs(flips(one, N, SEEDS[0])); tr = tstat(R, x); dr, sr = est(R); c = np.quantile(M, .95); print(f"   not divided by volatility: t {tr:+.3f} p {(1 + (M >= abs(tr)).sum()) / (N + 1):.3f} | {dr:+.3f}, 95% {dr - c * sr:+.3f} to {dr + c * sr:+.3f}")
g = np.random.default_rng(SEEDS[-1]); rows = [np.flatnonzero(blk == b) for b in range(nb)]; bs = []
for _ in range(4000): k = np.concatenate([rows[b] for b in g.integers(0, nb, nb)]); h, o = y[k][x[k] == 1], y[k][x[k] == 0]; bs.append((h.mean() - o.mean()) * ANN * math.sqrt(x[k].mean()) / h.std())
print(f"   block bootstrap 95%: {np.quantile(bs, .025):+.3f} to {np.quantile(bs, .975):+.3f}")
for cap in (3., 5.): z = np.clip(y, -cap, cap); print(f"   returns capped at {cap:.0f} volatilities: t {tstat(z, x):+.3f} | {est(z)[0]:+.3f}")
ms = math.sqrt((y[x == 1] ** 2).mean())
for q in (-.6, -.5, .3, .4, .5): z = y + q * ms / (ANN * math.sqrt(x.mean())) * x; print(f"   add {q:+.1f} per year to the real series: t {tstat(z, x):+.2f} | {est(z)[0]:+.3f}")
print(f"   unchanged fixings: window {(R[x == 1] == 0).mean():.4f}, other {(R[x == 0] == 0).mean():.4f} | largest |y| {np.abs(y).max():.1f} | mean scaled variance window/other {(y[x == 1] ** 2).mean() / (y[x == 0] ** 2).mean():.3f}")
