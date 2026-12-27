import sys, math, numpy as np, r20_label as R, r20_match as M
from scipy.signal import lfilter
Y = M.Y; base = M.world
def world(kind, amp, seed, years):
    if kind not in ("r15", "r30", "mix", "decay"): return base(kind, amp, seed, years)
    n = years * Y; g = np.random.default_rng(seed); u = (g.standard_t(4, n) / 2 ** .5).tolist(); vol = np.exp(lfilter([.016], [1, -.9995], g.normal(size=n))).tolist()
    p = [0.] * (n + 1); mu = [0.] * n; f = sl = 1.; tanh = math.tanh; push = 0.
    W = {"r15": 15, "r30": 30}.get(kind, 5); rw = W ** .5; sg = lambda z: 1. if z > 0 else -1.
    for t in range(n):
        if t >= 240:
            v = math.sqrt(sl); P = p[t]; c = (P - p[t - W]) / v / rw; q = f / sl; x = min(max(abs(c) - 1., 0.), 5.) * (1 if q > 1.21 else .2)
            m = -math.copysign(x, c)
            if kind == "mix":   # eight weak rules + rare strong rule
                a = (P - p[t - 1]) / v; b = (P - p[t - 3]) / v / 3 ** .5; d = (P - p[t - 15]) / v / 15 ** .5; e = (P - p[t - 60]) / v / 60 ** .5; q2 = math.sqrt(q)
                h = (-tanh(c) * (q2 > 1.1) + sg(a) * (abs(d) > 1) - sg(b) * (abs(e) < .5) + sg(d) * (q2 < .9) - tanh(e) * (abs(c) > 1) + sg(a * c) * sg(d) * .7 + sg(b) * (d * e < 0) - sg(d) * (abs(a) > 1.5)) / 2.2
                m = .5 * m + .5 * h
            if kind == "decay":  # pressure fades with a 3 minute half life after the trigger, instead of vanishing with the pattern
                push = push * .5 ** (1 / 3) + .2063 * m; m = push
            mu[t] = amp * m
        x = vol[t] * (mu[t] + u[t]); p[t + 1] = p[t] + x; f += (x * x - f) / 10; sl += (x * x - sl) / 240
    return np.array(p), np.array(mu + [0.])
M.world = world
def dc(kind, amp, seed, fac, years=8):
    """EV-1 rule D: delta = half of the range of minutes 0-420 of the day, directional-change confirmation afterwards, fade at next bar. Gold: first minute t 4.12 on 16860 trades"""
    p, mu = world(kind, amp, seed, years); ev = []
    for day in range(1, years * R.YR):
        s = day * R.DAY; r = p[s:s + 421]; dl = fac * (r.max() - r.min()); hi = lo = p[s + 420]; mode = 0
        for t in range(s + 421, s + 1380 - 130):
            x = p[t]
            if mode >= 0 and x > hi: hi = x
            if mode <= 0 and x < lo: lo = x
            if mode >= 0 and hi - x >= dl: ev.append((t, -1, dl)); mode = -1; lo = x; hi = x
            elif mode <= 0 and x - lo >= dl: ev.append((t, 1, dl)); mode = 1; hi = x; lo = x
    e = np.array(ev); t = e[:, 0].astype(int); d = e[:, 1]; dl = e[:, 2]
    for a, b in ((0, 1), (1, 3), (3, 10), (0, 10), (0, 120)):
        r = -d * (p[t + b] - p[t + a]) / (dl); print(f"DCF|{kind} {amp} {fac}|{seed}|{a}-{b}|{len(r)/years:.0f}|{r.mean()/r.std():.5f}|{r.mean():.5f}", flush=True)
def trunc(seed):
    p, mu = world("rare", .065, seed, 2); X, v = R.features(p); bad = 0
    for t in range(1000, len(p) - 10, 20011):
        X2, v2 = R.features(p[:t + 1]); bad += not np.array_equal(X2[t], X[t], equal_nan=True) or v2[t] != v[t]
    print("TRUNC bad", bad)
a = sys.argv[1:] if __name__ == "__main__" else ["none"]
if a[0] == "none": pass
elif a[0] == "dc": dc(a[1], float(a[2]), int(a[3]), float(a[4]))
elif a[0] == "trunc": trunc(int(a[1]))
else: M.run(a[0], a[1], float(a[2]), int(a[3]))
