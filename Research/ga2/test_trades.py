"""test_trades.py : every trade of signals.py (A1 A2 G2 G3 G4, entered at once and 1 or 2 minutes late) against a walk bar by bar written from r29_rules.md and cells.py.
The walk after se2_g.py of the second reviewer. Shared with the code under test: volatility, slip table, half costs of trades.Desk
python test_trades.py          python test_trades.py wrong [k m]   one fault at a time in signals.py, each has to be seen
python test_trades.py many a b          worlds a to b-1, one line each, stops when a file `stop_many` lies next to it
python test_trades.py size              every signal and A1 A2 G2 G3 G4 on 3.15 million random bars: seconds, memory, counts"""
import os, sys, types
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import signals as S0
import clock as C
from test_signals import prices
from trades import Desk
PR, DAY = S0.PRICE, 1440


def world(seed, calm):
    """jumps over night, wide spreads, big bars, days that end early; calm = an eighth of the volatility, so the cap of $15 does not hide the planned time"""
    t, P, sp = prices(seed); g = np.random.default_rng(seed + 99); P = P[:, :1] * (P / P[:, :1]) ** (.125 if calm else 1); k = np.flatnonzero(np.diff(t) > 30) + 1; j = np.zeros(len(t)); j[k] = g.normal(0, 3e-3, len(k)); P = P * np.exp(np.cumsum(j)); big = g.random(len(t)) < .01; P[1, big] *= 1.003; P[2, big] *= .997
    sp = sp * (1 + (g.random(len(t)) < .05) * g.exponential(4, len(t))); short = g.choice(np.unique(t // DAY), 8, replace=False); keep = ~(np.isin(t // DAY, short) & (t % DAY > 1080)); return Desk(t[keep], P[:, keep], sp[keep], np.full(24, .36)), g


def cap(q): return np.array([C.leave(("clock", "America/New_York", "16:50"), int(x)) for x in np.atleast_1d(q)])
def first(D, q, wait=5): i = int(np.searchsorted(D.t, q)); return i if i < len(D.t) and D.t[i] - q <= wait and D.v[i] > 0 else None
def far(D, i, minutes): return min(2 * D.v[i] * minutes ** .5, 15 / PR)
def slip(D, i, minutes): return float(D.slide(np.array([i]), np.array([minutes]))[0])


def trade(D, a, px, s, end, stop, sl, goal=None):
    """in at mid px at or inside bar a; out at the open of the first bar from minute `end`, at the stop, or at the goal"""
    O, H, L = D.P[:3]; hf = D.path.hf; k = a; how = 0
    while True:
        if k >= len(D.t): return None
        bid, ask = O[k] - hf[k], O[k] + hf[k]; near = bid if s > 0 else ask; best = H[k] - hf[k] if s > 0 else L[k] + hf[k]; worst = L[k] - hf[k] if s > 0 else H[k] + hf[k]
        if D.t[k] >= end and k > a: x = O[k]; break
        if k > a and goal is not None and s * (near - goal) >= -1e-9: x, how = O[k], 2; break
        if k > a and s * (near - stop) <= 0: x, how = O[k], 1; break
        if s * (worst - stop) <= 1e-9: x, how = (stop + s * hf[k] if s * (px - stop) > hf[k] else px) - s * sl, 1; break
        if goal is not None and s * (best - goal) >= -1e-9: x, how = goal + s * hf[k], 2; break
        k += 1
    g = s * (x - px) / px * PR; return (g, g - (hf[a] / O[a] + hf[k] / O[k]) * PR, g - D.low[a] - D.low[k]), k, how


def waits(D, q, end, price, s):
    """limit: -> bar, mid price"""
    O, H, L = D.P[:3]; hf = D.path.hf; k = int(np.searchsorted(D.t, q))
    while k < len(D.t) and D.t[k] <= end:
        if s * (price - O[k]) - hf[k] >= -1e-9: return k, O[k]
        if s * (price - (L[k] if s > 0 else H[k])) - hf[k] >= -1e-9: return k, price - s * hf[k]
        k += 1


def hits(D, i, q, end, lev):
    """stop orders at two levels from minute q until `end` -> bar, {side touched: mid price before slip}"""
    k = max(i, int(np.searchsorted(D.t, q)))
    while k < len(D.t) and D.t[k] < end:
        got = {}
        for s, y in lev.items():
            h = D.path.hf[k]; o = D.P[0, k]; edge = D.P[1, k] if s > 0 else D.P[2, k]
            if s * (o - y) + h >= -1e-9: got[s] = o
            elif s * (edge - y) + h >= -1e-9: got[s] = y - s * h
        if got: return k, got
        k += 1
    return -1, {}


def same(a, b): return np.allclose(np.array(a, float), np.array(b, float), atol=1e-7)


def check(S, seeds=range(2), N=None):
    N = {} if N is None else N; bad = []; add = lambda n, k: N.__setitem__(n, N.get(n, 0) + int(k))
    for seed in seeds:
        for calm in (0, 1):
            D, g = world(seed, calm); t, O = D.t, D.P[0]; B = S.breaks(t, D.P); dec, side, lv = (np.array([f(b) for b in B]) for f in (lambda b: t[b[0]] + 1, lambda b: b[1], lambda b: b[2])); end = cap(dec); V = S.votes(t, D.P, (2, 3, 5)); q2 = np.unique(np.r_[S.opens(t), g.choice(t[1500:-200], 1500)])
            odd = g.random(len(lv)) < .2; lv = np.where(odd, lv - side * .004 * lv, lv)                                     # some levels beyond the stop
            for late, life in ((0, 60), (1, 60), (2, 60), (0, 6), (1, 6), (2, 6)):                                           # a short order, so that many run out
                for s in (1, -1):
                    w = side == s; ok, now, lim, at, d0, d1, x, st = S.retest(D, dec[w], s, lv[w], end[w], life, late); ok2, hold, goal, i2, x2, st2 = S.target(D, dec[w], s, end[w], delay=late); n = 0
                    for m, (q, L, e) in enumerate(zip(dec[w].tolist(), lv[w].tolist(), end[w].tolist())):
                        i = first(D, q + late); dead = i is None or not np.searchsorted(t, e) > i or np.searchsorted(t, e) >= len(t)
                        if dead: bad += ["A kept"] * bool(ok[m] or ok2[m]); add("A no price", 1); continue
                        if not (ok[m] and ok2[m]): bad.append("A kept"); continue
                        R = far(D, i, e - t[i]); sl = slip(D, i, e - t[i]) * O[i]; stop = O[i] * (1 - s * R); a = trade(D, i, O[i], s, e, stop, sl); b = trade(D, i, O[i], s, e, stop, sl, O[i] * (1 + s * 1.5 * R)); f = waits(D, q + late, min(q + life - 1, e - 1), L, s) if s * (L - stop) > 0 else None; f = None if f and t[f[0]] >= e else f
                        if not (same(now[:, n], a[0]) and same(hold[:, n], a[0]) and same(d0[n], R * O[i])): bad.append("A at once")
                        if not (same(goal[:, n], b[0]) and i2[n] == i and x2[n] == b[1] and st2[n] == (b[2] > 0)): bad.append("A2")
                        if f is None: bad += ["A1 none"] * bool(at[n] >= 0 or lim[:, n].any() or x[n] >= 0)
                        else: r = trade(D, f[0], f[1], s, e, stop, sl); bad += ["A1"] * (not (at[n] == f[0] and same(lim[:, n], r[0]) and x[n] == r[1] and st[n] == (r[2] > 0) and same(d1[n], s * (f[1] - stop))))
                        add("A1 filled", f is not None); add("A1 not filled", f is None and s * (L - stop) > 0); add("A1 wrong side", s * (L - stop) <= 0); add("A2 goal", b[2] == 2); n += 1
                if life < 60: continue
                (e1, r1, a1, x1, s1), (e2, r2, a2, x2, s2) = S.straddle(D, q2, delay=late); A, F = {}, {}
                for m, q in enumerate(q2.tolist()):
                    i = first(D, q)
                    if i is None: continue
                    X = .5 * D.v[i] * 60 ** .5; lev = {1: O[i] * (1 + X), -1: O[i] * (1 - X)}; k, got = hits(D, i, q + late, q + 60, lev); k0, got0 = hits(D, i, q, q + 60, lev); z = []
                    for s, p in got.items(): p += s * slip(D, k, 3) * O[k]; z.append(trade(D, k, p, s, t[k] + 60, p * (1 - s * far(D, k, 60)), slip(D, k, 60) * p))
                    if z and None not in z: A[m] = (k, min(z, key=lambda y: y[0][1])); add("G2 both sides", len(z) == 2); add("G2", 1)
                    if len(got0) == 1:                                                                                       # against: the touch of the order that was not late, then in at the next minute + late, out 60 minutes after the next minute
                        s = -next(iter(got0)); q3 = int(t[k0]) + 1; i = first(D, q3 + late); j = int(np.searchsorted(t, q3 + 60))
                        if i is not None and i < j < len(t): h = q3 + 60 - t[i]; F[m] = (i, trade(D, i, O[i], s, q3 + 60, O[i] * (1 - s * far(D, i, h)), slip(D, i, h) * O[i])); add("G2 against", 1)
                for n, W, E, R, I, J, T in (("G2", A, e1, r1, a1, x1, s1), ("G2 against", F, e2, r2, a2, x2, s2)):
                    if sorted(W) != E.tolist() or not all(W[m][0] == I[c] and same(W[m][1][0], R[:, c]) and W[m][1][1] == J[c] and (W[m][1][2] > 0) == T[c] for c, m in enumerate(E.tolist())): bad.append(n)
                for sign in (1, -1):
                    U = [(q, s * sign) for q, s in V]; want = []; old = 0
                    for m, (q, s) in enumerate(U):
                        if s == old: continue
                        old = s; i = first(D, q + late); z = next((y for y, w in U[m + 1:] if w != s), None); e = t[-1] if z is None else t[np.searchsorted(t, z)]
                        if i is not None and e > t[i]: h = cap(q)[0] - t[i]; r = trade(D, i, O[i], s, e, O[i] * (1 - s * far(D, i, h)), slip(D, i, h) * O[i]); want.append((i, r[1], s, *r[0], r[2])); add("G3", 1); add("G3 stopped", r[2])
                    G = [(a, b, s, *r, int(x)) for a, b, s, r, x in S.follow(D, U, cap, delay=late)]; bad += ["G3"] * (len(G) != len(want) or not same(G, want) if want else bool(G))
            for s in (1, -1):
                q3 = np.arange(t[1500] // 15 * 15 + 15, t[-50], 15); ok, x, got = S.waiting(D, q3, s); n = 0; hf = D.path.hf
                for m, q in enumerate(q3.tolist()):
                    i, y = first(D, q), first(D, q + 14)
                    if (i is None or y is None) != (not ok[m]): bad.append("G4 kept"); continue
                    if not ok[m]: continue
                    f = waits(D, q, q + 13, O[i] - s * hf[i], s); paid = O[y] + s * hf[y] if f is None else f[1] + s * hf[f[0]]; bad += ["G4"] * (got[n] != (f is not None) or not same(x[n], s * (paid - O[i] - s * hf[i]) / O[i] * PR)); n += 1; add("G4", 1)
    return bad


WRONG = [("H = end - desk.t[i]; d = d", "H = desk.t[j] - desk.t[i]; d = d"), ("H = end[ok] - desk.t[i]", "H = desk.t[j] - desk.t[i]"), ("now = np.array(desk.both(i, j, plan=H)", "now = np.array(desk.both(i, j)"), ("dec + delay, level, 10 ** 7, dec + life - 1", "dec + delay, level, 10 ** 7, dec + delay + life - 1"), ("dec + delay, level", "dec, level"), ("dec + life - 1, end, side); at = np", "dec + life, end, side); at = np"), ("(side * (level - stop) > 0) & ", ""), ("desk.slide(i[k], H[k]) * O[i[k]]", "0 * O[i[k]]"), ("stop = O[i] - side * d;", "stop = O[i] - 2 * side * d;"),
    ("ratio=1.5", "ratio=1.2"), ("target=ratio * distance(desk.v[i], H), plan=H)", "target=ratio * distance(desk.v[i], H), dist=distance(desk.v[i], H), plan=H)"), ("i, R[3], R[4] > 0", "i, j, R[4] > 0"), ("x[k], st[k] = held", "st[k], x[k] = held"), ("px + s * slip", "px - s * slip"), ("px + s * slip", "px"), ("j, p - s * d, desk", "j, p + s * d, desk"), ("d = distance(desk.v[a], hold)", "d = distance(desk.v[a], 2 * hold)"), ("desk.slide(a, np.full(len(a), hold)) * p", "desk.slide(a, np.full(len(a), 3)) * p"), ("desk.slide(a, np.full(len(a), 3))", "desk.slide(a, np.full(len(a), hold))"),
    ("np.where(r[1] < best[1], y, x)", "np.where(r[1] > best[1], y, x)"), ("np.isfinite(buy[f]), -1, 1)", "np.isfinite(buy[f]), 1, -1)"), (" & (np.isfinite(buy) != np.isfinite(sell)))", ")"), ("touch(desk, i, go, dec, up, lo) if delay else (at, buy, sell)", "(at, buy, sell)"), ("return ok, now, late, at, d,", "return ok, now, late, at, 2 * d,"), ("side * (px - stop), np.nan)", "side * (O[i] - stop), np.nan)"), ("q = desk.t[at[f]] + 1;", "q = desk.t[at[f]];"), ("desk.open(q, q + hold, delay)", "desk.open(q + delay, q + delay + hold)"), (", plan=(q + hold - desk.t[i2])[k])", ")"), ("& (desk.t[k] >= dec + delay)", ""), ("touch(desk, i, go, dec, up, lo, delay=delay)", "touch(desk, i, go, dec + delay, up, lo)"),
    ("np.array([q + delay])", "np.array([q])"), ("j = n - 1 if z is None", "j = n - 2 if z is None"), (", plan=plan)[s]", ")[s]"), (", plan=plan)[s]", ", plan=plan)[-s]"), ("turn = [k for k in range(len(V)) if not k or V[k][1] != V[k - 1][1]]", "turn = list(range(len(V)))"), ("O[k] + side * hf[k]); return", "O[k]); return"), ("enter(desk.t, dec + life)", "enter(desk.t, dec + life + 1)"), ("q + life - 1, q + 10 ** 7", "q + life, q + 10 ** 7"), ("np.maximum(d - hf[x], 0) - slip", "np.maximum(d - hf[x], 0)"), ("O[x] - stop) <= hf[x])", "O[x] - stop) <= 0)")]


def many(a, b):
    bad = 0
    for k in range(a, b):
        if os.path.exists(os.path.join(HERE, "stop_many")): print("STOPPED at", k); return True
        N = {}; x = check(S0, range(k, k + 1), N); bad += bool(x); print(k, "ok" if not x else "FAIL", N, sorted({*x}), flush=True)
    print("MANY", "PASS" if not bad else "FAIL", b - a - bad, "of", b - a); return bool(bad)


def size():
    import time
    z = time.time(); say = lambda *x: print(f"[{time.time() - z:6.0f}s]", *x, "| peak MB", next((int(l.split()[1]) // 1024 for l in open("/proc/self/status") if l.startswith("VmHWM")), 0), flush=True)
    t, P, sp = prices(7, 2300); say("bars", len(t), "days", len(np.unique(t // DAY))); S = S0; B = S.breaks(t, P); say("breaks", len(B)); say("C1", len(S.structure(t, P))); say("C2", len(S.waves(t, P))); say("B1-B5", {k: (len(v), sum(x[2] for x in v)) for k, v in S.split(t, P, B).items()}); say("B6", len(S.back(t, P)))
    D = Desk(t, P, sp, np.full(24, .36)); say("desk"); dec, side, lv = (np.array([f(b) for b in B]) for f in (lambda b: t[b[0]] + 1, lambda b: b[1], lambda b: b[2])); end = cap(dec)
    for s in (1, -1): w = side == s; say("A1", s, int((S.retest(D, dec[w], s, lv[w], end[w])[3] >= 0).sum())); say("A2", s, int(S.target(D, dec[w], s, end[w])[0].sum()))
    a, b = S.straddle(D, S.opens(t)); say("G2", len(a[0]), len(b[0])); V = S.votes(t, P, (21, 63, 252)); say("G3 votes", len(V), "trades", len(S.follow(D, V, cap))); q = np.arange(t[1500] // 15 * 15 + 15, t[-50], 15); say("G4", *[int(S.waiting(D, q, s)[2].sum()) for s in (1, -1)]); print("SIZE PASS"); return False


def main():
    if sys.argv[1:2] == ["many"]: return many(int(sys.argv[2]), int(sys.argv[3]))
    if sys.argv[1:2] == ["size"]: return size()
    N = {}; bad = check(S0, range(3), N); print("TRADES", "PASS" if not bad else "FAIL", N, sorted({*bad}), flush=True); ok = not bad and all(N.get(k, 0) >= 5 for k in ("A1 filled", "A1 not filled", "A1 wrong side", "A2 goal", "A no price", "G2", "G2 both sides", "G2 against", "G3", "G3 stopped", "G4"))
    if not ok or sys.argv[1:2] != ["wrong"]: return not ok
    a, b = (int(x) for x in sys.argv[2:4]) if len(sys.argv) > 2 else (0, 1); src = open(S0.__file__, encoding="utf-8").read(); miss = 0; todo = WRONG[a::b]
    for x, y in todo:
        if src.count(x) < 1: print("  NOT IN THE CODE", x); miss += 1; continue
        M = types.ModuleType("m"); M.__file__ = S0.__file__; exec(compile(src.replace(x, y, 1), "m", "exec"), M.__dict__)
        try: hit = check(M, range(1)) or check(M, range(1, 3))
        except Exception as e: hit = [type(e).__name__]
        miss += not hit; print("  ok  " if hit else "  MISSED", x, "->", y, "|", *sorted({*hit})[:3], flush=True)
    print("WRONG", "PASS" if not miss else "FAIL", len(todo) - miss, "of", len(todo)); return bool(miss)


if __name__ == "__main__": sys.exit(int(main()))
