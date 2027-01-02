"""GA-2, the cells that read ticks: C3 (waves of every bid) and E1 (the last 3,000 ticks). Rules: cells.py. Ticks = arrays (server milliseconds, bid), in order; a tick is known when its time is before the minute of decision
usage: ticks.py <ticks of one year> <folder of the M1 files> <out.npz>      prints counts only, no direction; refuses 2021 and later
       ticks.py all <folder with the ticks and the M1 files> <out folder> [first year [last year]]      2012-2020, one year at a time; a year that is there is not made again"""
import os, sys
import numpy as np
from signals import DAY, EPS, box
MIN, N = 60000, 3000


def turns(b, d, block=4096):
    """waves of size d over the bids -> places where the wave turned, new sides. Same rule as signals.Wave, one leg at a time"""
    at, side, mode, k, n, d = [], [], 0, 0, len(b), d - EPS; hi = lo = b[0] if n else 0.
    while k < n:
        x = b[k:k + block]; H = np.maximum(np.maximum.accumulate(x), hi); L = np.minimum(np.minimum.accumulate(x), lo); up = x >= L + d if mode != 1 else np.zeros(len(x), bool); dn = x <= H - d if mode != -1 else np.zeros(len(x), bool); hit = up | dn; j = int(hit.argmax())
        if not hit[j]: hi, lo, k = H[-1], L[-1], k + len(x); continue
        mode = 1 if up[j] else -1; at.append(k + j); side.append(mode); hi = lo = x[j]; k += j + 1
    return np.array(at, int), np.array(side, int)


def clock_waves(ms, b, t, P, hours=range(8, 22), scales=(.1, .25, .5)):
    """C3 -> minutes, eight values as C2 with time in place of bars"""
    q, X = [], []
    for a, n, e, hi, lo in box(t, P):
        if hi <= lo: continue
        m0 = int(t[a] // DAY * DAY); s = (m0 + 60) * MIN; i, z = np.searchsorted(ms, [s, (m0 + hours[-1] * 60) * MIN]); x = b[i:z]; w = ms[i:z]; W = [(f * (hi - lo), *turns(x, f * (hi - lo))) for f in scales]
        for h in hours:
            end = (m0 + h * 60) * MIN; k = int(np.searchsorted(w, end)); k0 = int(np.searchsorted(w, end - 60 * MIN))
            if k == k0 or not k: continue                                                       # no tick in the hour before = no signal
            way, far, share, age = [], [], 0., 0.
            for f, (d, at, side) in zip(scales, W):
                c = int(np.searchsorted(at, k)); m = int(side[c - 1]) if c else 0; way.append(m); far.append((x[k - 1] - x[at[c - 1]]) / d if c else 0.)
                if c and f == scales[0]: share = float((np.diff(np.r_[w[at[:c]], end]) * side[:c]).sum() / (end - s))
                if c and f == scales[1]: age = float(m * (end - w[at[c - 1]]) / (end - s))
            q.append(m0 + h * 60); X.append([*way, *far, share, age])
    return np.array(q, int), np.array(X, float).reshape(len(q), 8)


def longest(s):
    """longest run of +1 and of -1; zeros neither count nor break a run"""
    s = s[s != 0]
    if not len(s): return 0, 0
    c = np.flatnonzero(np.r_[True, s[1:] != s[:-1], True]); n, v = np.diff(c), s[c[:-1]]; return int(n[v > 0].max(initial=0)), int(n[v < 0].max(initial=0))


def last_ticks(ms, b, q, v, n=N):
    """E1 · q = minutes, v = volatility per minute known then -> rows of q with n ticks since 01:00, five values"""
    out, row = [], []
    for k, m in enumerate(q.tolist()):
        i, j = np.searchsorted(ms, [(m // DAY * DAY + 60) * MIN, m * MIN])
        if j - i < n or not v[k] > 0: continue
        x = b[j - n:j]; g = np.round(np.diff(x), 6); s = np.sign(g); u, d = int((s > 0).sum()), int((s < 0).sum()); a = np.abs(g).sum(); r = longest(s); w = np.diff(ms[j - n:j]).astype(float); out.append([(u - d) / (u + d) if u + d else 0., g.sum() / a if a else 0., (r[0] - r[1]) / (n - 1), np.sqrt((g * g).mean()) / x[-1] / v[k], w.std() / w.mean() if w.mean() > 0 else 0.]); row.append(k)
    return np.array(row, int), np.array(out, float).reshape(len(row), 5)


def agree(ms, b, t, P):
    """share of the bars (bid: open, high, low, close) that the ticks of the same minute make again; ticks on another clock or with a part missing are far from one"""
    m = ms // MIN; f = np.flatnonzero(np.r_[True, m[1:] != m[:-1]]); O = np.array([b[f], np.maximum.reduceat(b, f), np.minimum.reduceat(b, f), b[np.r_[f[1:], len(m)] - 1]]); i = np.minimum(np.searchsorted(m[f], t), len(f) - 1); return float(((m[f][i] == t) & (np.abs(O[:, i] - P[:4]) < 5e-4).all(0)).mean())


def same_clock(year, *x, least=.999):
    """stops the run unless ticks and bars are the same prices at the same minutes"""
    s = agree(*x)
    if not s >= least: raise SystemExit(f"{year}: ticks and bars do not agree, {s:.4%} of the bars")
    return s


def main(tick, m1, out):
    from tick_table import read
    import in1_path as Q, in2_combo as I
    from market import vol
    year = next(y for y in range(2012, 2021) if str(y) in os.path.basename(tick)); ms, b, _ = read(tick); b = np.round(b.astype(float), 3); assert (np.diff(ms) >= 0).all(), "ticks out of order"
    t, P = Q.load(m1); a, z = (int(np.datetime64(f"{y}-01-01").astype("M8[D]").astype(int)) * DAY for y in (year, year + 1)); k = (t >= a) & (t < z); assert k.any() and ms[0] >= a * MIN - DAY * MIN and ms[-1] < z * MIN + DAY * MIN, "ticks and bars are of different years"; same = same_clock(year, ms, b, t[k], P[:, k]); P = I.mid(m1, t, P)
    q, X = clock_waves(ms, b, t[k], P[:, k]); v = vol(P); g = np.unique(t[k] // 15 * 15 + 15); i = np.minimum(np.searchsorted(t, g), len(t) - 1); r, Y = last_ticks(ms, b, g, v[i]); np.savez(out, c3_q=q, c3_x=X, e1_q=g[r], e1_x=Y); print(year, "ticks", len(ms), f"bars made again {same:.4%}", "C3", len(q), "E1", len(r), "of", len(g))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] != "all": main(*a); sys.exit(0)
    for y in range(int(a[3]) if len(a) > 3 else 2012, (int(a[4]) if len(a) > 4 else 2020) + 1):
        out = os.path.join(a[2], f"ticks_{y}.npz")
        if not os.path.exists(out): main(os.path.join(a[1], f"XAUUSD_ticks_eet_{y}.csv"), a[1], out)
