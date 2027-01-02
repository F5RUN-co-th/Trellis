"""test_ticks.py [wrong k m] : ticks.py against a slow reading tick by tick, on made-up ticks; a few cases with answers by hand"""
import sys, types
import numpy as np
import ticks as T0
from signals import DAY, Wave, box
MIN = 60000


def world(seed=2, days=12):
    g = np.random.default_rng(seed); ms, b = [], []; p = 1300.
    for d in range(16000, 16000 + days):
        n = int(g.integers(9000, 16000)); w = np.sort(np.r_[g.integers(0, 1425 * MIN, n), np.repeat(np.arange(0, 1425, 15) * MIN, 2)]); w = w[(w <= 13 * 60 * MIN) | (w > 15 * 60 * MIN)] if d % 4 == 0 else w; s = np.round(g.choice([0, 0, .05, -.05, .1, -.1, .3, -.3], len(w)) + g.normal(0, .02, len(w)), 2); x = np.round(p + np.cumsum(s), 2); p = x[-1]; ms.append(d * DAY * MIN + w); b.append(x)
    ms, b = np.concatenate(ms), np.concatenate(b); m = ms // MIN; t, f = np.unique(m, return_index=True); e = np.r_[f[1:], len(m)]; P = np.array([b[f], np.maximum.reduceat(b, f), np.minimum.reduceat(b, f), b[e - 1]]) + .15; return ms, b, t, P


def slow_waves(ms, b, t, P):
    q, X = [], []
    for a, n, e, hi, lo in box(t, P):
        m0 = int(t[a] // DAY * DAY); s = (m0 + 60) * MIN
        for h in range(8, 22):
            end = (m0 + h * 60) * MIN; k = [i for i in range(*np.searchsorted(ms, [s, end]).tolist())]
            if not k or ms[k[-1]] < end - 60 * MIN: continue
            way, far = [], []
            for f in (.1, .25, .5):
                w = Wave(f * (hi - lo)); mark, sh, last = None, 0, 0
                for i in k:
                    old = w.mode; w.add(b[i])
                    if w.mode != old or (w.turns and w.since == w.n - 1): sh += old * (ms[i] - mark) if mark is not None else 0; mark = ms[i]
                way.append(w.mode); far.append((b[k[-1]] - w.at) / (f * (hi - lo)) if w.mode else 0.); sh += w.mode * (end - mark) if mark is not None else 0
                if f == .1: share = sh / (end - s)
                if f == .25: age = w.mode * (end - mark) / (end - s) if mark is not None else 0.
            q.append(m0 + h * 60); X.append([*way, *far, share, age])
    return q, np.array(X)


def slow_last(ms, b, q, v, n):
    row, out = [], []
    for k, m in enumerate(q.tolist()):
        w = [i for i in range(len(ms)) if (m // DAY * DAY + 60) * MIN <= ms[i] < m * MIN][-n:]
        if len(w) < n or not v[k] > 0: continue
        up = dn = run = side = 0; best = {1: 0, -1: 0}; total = 0.; sq = 0.
        for i, j in zip(w, w[1:]):
            g = round(b[j] - b[i], 6); total += abs(g); sq += g * g
            if g > 0: up += 1
            if g < 0: dn += 1
            if g: s = 1 if g > 0 else -1; run = run + 1 if s == side else 1; side = s; best[s] = max(best[s], run)
        gap = [float(ms[j] - ms[i]) for i, j in zip(w, w[1:])]; mu = sum(gap) / len(gap); row.append(k); out.append([(up - dn) / (up + dn), (b[w[-1]] - b[w[0]]) / total, (best[1] - best[-1]) / (n - 1), (sq / (n - 1)) ** .5 / b[w[-1]] / v[k], (sum((x - mu) ** 2 for x in gap) / len(gap)) ** .5 / mu])
    return row, np.array(out)


W = world(); SW = slow_waves(*W); G = np.array([d * DAY + m for d in range(16000, 16003) for m in range(0, DAY, 45)]); VV = np.where(np.arange(len(G)) % 9 == 4, np.nan, 3e-4); SL = slow_last(W[0][:60000], W[1][:60000], G, VV, 3000)


def checks(T):
    out = []; add = lambda n, ok: out.append((n, bool(ok))); ms, b, t, P = W
    at, side = T.turns(np.array([10., 10.4, 11, 12, 11.2, 11, 10.9, 12]), 1.); add("turns by hand", at.tolist() == [2, 5, 7] and side.tolist() == [1, -1, 1])
    for d in (.3, 1.1, 4.):
        w = Wave(d); mine = []
        for i, c in enumerate(b[:30000].tolist()):
            w.add(c)
            if w.turns and w.since == i: mine.append((i, w.mode))
        at, side = T.turns(b[:30000], d); add(f"turns {d} = one by one", list(zip(at.tolist(), side.tolist())) == mine and len(mine) > 3); z = T.turns(b[:30000], d, block=37); add(f"turns {d}: block does not matter", np.array_equal(z[0], at) and np.array_equal(z[1], side))
    q, X = T.clock_waves(ms, b, t, P); add("C3 = tick by tick", q.tolist() == SW[0] and np.allclose(X, SW[1], atol=1e-9)); add("C3: an hour without ticks has no signal", len(q) < 12 * 14 and 16000 * DAY + 15 * 60 not in q)
    r, Y = T.last_ticks(ms[:60000], b[:60000], G, VV); add("E1 = tick by tick", r.tolist() == SL[0] and np.allclose(Y, SL[1], atol=1e-9) and len(r) > 20)
    add("longest runs", T.longest(np.array([1, 0, 1, -1, 1, 0, 0, 1, 1, -1, -1])) == (3, 2) and T.longest(np.zeros(4)) == (0, 0))
    cut = int(q[60]); k = ms >= cut * MIN; c = np.where(k, b + 7, b); R = P.copy(); R[:, t >= cut] += 7; q2, X2 = T.clock_waves(ms, c, t, R); n = q <= cut; add("C3: later ticks change nothing", np.array_equal(q2[q2 <= cut], q[n]) and np.array_equal(X2[q2 <= cut], X[n]))
    cut = int(G[r[len(r) // 2]]); c = np.where(ms >= cut * MIN, b * 2, b); r2, Y2 = T.last_ticks(ms[:60000], c[:60000], G, VV); n = G[r] <= cut; add("E1: later ticks change nothing", np.array_equal(r2, r) and np.array_equal(Y2[n], Y[n]) and not np.array_equal(Y2, Y))
    bid = P - .15; add("bars made again", T.agree(ms, b, t, bid) == 1. and T.same_clock(0, ms, b, t, bid) == 1.)
    add("a minute without ticks is not made again", abs(T.agree(np.array([0, 2 * MIN]), np.full(2, 1300.), np.arange(3), np.full((4, 3), 1300.)) - 2 / 3) < 1e-12)
    def stops(f):
        try: f()
        except SystemExit: return True
        return False
    k = ms < ms[len(ms) // 3]; far = b.copy(); far[::400] += .05
    for n, x in (("two hours early", (ms - 120 * MIN, b, t, bid)), ("one minute late", (ms + MIN, b, t, bid)), ("a third of the year", (ms[k], b[k], t, bid)), ("bars of the mid price", (ms, b, t, P)), ("one tick in 400 wrong", (ms, far, t, bid))): add(f"stops: {n}", stops(lambda: T.same_clock(0, *x)))
    flat = P.copy(); d = t // DAY == 16001; flat[:, d] = 1300.; q3, _ = T.clock_waves(ms, b, t, flat); add("C3: a morning without range has no signal", not (q3 // DAY == 16001).any() and (q3 // DAY == 16002).any())
    z = np.arange(4000) * 500 + (16000 * DAY + 60) * MIN; u = np.array([16000 * DAY + 60 + 40]); _, a = T.last_ticks(z, np.full(4000, 1300.), u, np.array([3e-4])); _, c = T.last_ticks(np.full(4000, z[0]), np.full(4000, 1300.), u, np.array([3e-4])); add("E1: nothing moves", a.tolist() == [[0.] * 5] and c.tolist() == [[0.] * 5])
    return out


WRONG = [("np.searchsorted(w, end))", "np.searchsorted(w, end, \"right\"))"), ("np.searchsorted(w, end - 60 * MIN))", "np.searchsorted(w, end - 60 * MIN, \"right\"))"), ("m * MIN])", "m * MIN + 1])"), ("if hi <= lo: continue", "if hi < lo: continue"), ("if u + d else 0.", ""), ("if a else 0.", ""), ("if w.mean() > 0 else 0.", ""), ("(m[f][i] == t) & ", ""), ("(np.abs(O[:, i] - P[:4]) < 5e-4).all(0)", "True"), ("least=.999", "least=.9"), ("d - EPS; hi", "d + .01; hi"), ("hi = lo = x[j]; k += j + 1", "k += j + 1"), ("hi = lo = x[j]; k += j + 1", "hi = lo = x[j]; k += j + 2"), ("hi, lo, k = H[-1], L[-1], k + len(x)", "k = k + len(x)"), ("x >= L + d", "x > L + d + 1e-6"), ("mode != 1 else", "mode == -1 else"), ("s = (m0 + 60) * MIN", "s = m0 * MIN"), ("end - 60 * MIN", "end - 600 * MIN"), ("np.searchsorted(w, end))", "np.searchsorted(w, end, \"right\")) + 1"), ("np.searchsorted(at, k))", "np.searchsorted(at, k + 5))"), ("x[k - 1] - x[at[c - 1]]", "x[k - 1] - x[at[c - 1] - 1]"), ("* side[:c]", "* -side[:c]"), ("float(m * (end - w", "float((end - w"), ("f == scales[1]", "f == scales[2]"), ("f == scales[0]", "f == scales[1]"), ("s = s[s != 0]\n", "s = s + 0\n"), ("+ 60) * MIN, m * MIN", "+ 0) * MIN, m * MIN"), ("m * MIN])", "m * MIN + MIN])"), ("j - i < n or not v[k] > 0", "j - i < n"), ("j - i < n or", "j - i < 9 or"), ("/ (n - 1), np", "/ n, np"), ("r[0] - r[1]", "r[1] - r[0]"), ("/ x[-1] / v[k]", "/ v[k]"), ("(u - d) / (u + d)", "(u - d) / (n - 1)"), ("g.sum() / a", "abs(g.sum()) / a")]


def main():
    r = checks(T0); bad = [n for n, ok in r if not ok]; [print("  FAIL", n) for n in bad]; print("TICKS", "PASS" if not bad else "FAIL", len(r) - len(bad), "of", len(r), flush=True)
    if bad or sys.argv[1:2] != ["wrong"]: return bool(bad)
    a, b = (int(x) for x in sys.argv[2:4]) if len(sys.argv) > 2 else (0, 1); src = open(T0.__file__, encoding="utf-8").read(); miss = 0; todo = WRONG[a::b]
    for x, y in todo:
        if src.count(x) != 1: print("  NOT ONCE IN THE CODE", x, src.count(x)); miss += 1; continue
        m = types.ModuleType("m"); exec(compile(src.replace(x, y), "m", "exec"), m.__dict__)
        try: hit = [n for n, ok in checks(m) if not ok]
        except Exception as e: hit = [f"{type(e).__name__} {e}"]
        miss += not hit; print("  ok  " if hit else "  MISSED", repr(x), "->", repr(y), "|", len(hit), *hit[:2], flush=True)
    print("WRONG", "PASS" if not miss else "FAIL", len(todo) - miss, "of", len(todo)); return bool(miss)


if __name__ == "__main__": sys.exit(int(main()))
