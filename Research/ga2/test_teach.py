"""test_teach.py [wrong k m] : teach.py on made-up features and results, four years. Trees: the yearly model has to be row 290 to the bit; everything else with a fast linear fit in their place"""
import sys, types
try: import talib
except ImportError: sys.modules["talib"] = types.ModuleType("talib")          # not used here
import numpy as np
import more as M, teach as T0
from signals import DAY
import learn as L, in2_combo as I
from trades import Desk
from sig_bars import Cap
day_of = lambda x: int(np.datetime64(x).astype(int))


class World:
    """decisions every 15 minutes 02:00-22:00 on weekdays; the result leans on two directed features, and from `turn` on the other way"""
    def __init__(self, seed=3, first="2012-01-02", last="2016-01-01", turn=None, lean=.5):
        g = np.random.default_rng(seed); u = np.arange(day_of(first), day_of(last)); u = u[(u + 3) % 7 < 5]; u = u[g.random(len(u)) > .02]; m = np.arange(0, DAY); t = (u[:, None] * DAY + m).ravel(); self.q = (u[:, None] * DAY + np.arange(120, 1321, 15)).ravel(); n = len(self.q); self.X = g.normal(0, 1, (n, 21)).astype(np.float32); self.way = np.where(g.random(n) < .5, 1., -1.); self.way[g.random(n) < .01] = 0; self.u = np.full(n, 3e-4); self.u[g.random(n) < .01] = np.nan
        e = self.X[:, L.ODD[0]] * self.way + .5 * self.X[:, L.ODD[4]] * self.way; e = np.where(self.q >= turn * DAY, -e, e) if turn else e; r = np.zeros(len(t)); k = np.searchsorted(t, self.q); step = g.normal(0, 3e-4, len(t))
        for w in range(60): r[k + w] += lean * np.nan_to_num(e) * 3e-4 * 60 ** .5 / 60 / 4          # the hour after the decision leans; four decisions overlap
        p = 1300 * np.exp(np.cumsum(r + step)); self.t, self.P = t, np.array([p, p * 1.0001, p * .9999, np.r_[p[1:], p[-1]]]); self.P[1] = np.maximum(self.P[1], self.P[3]); self.P[2] = np.minimum(self.P[2], self.P[3]); self.cap = Cap(t); self.desk = Desk(t, self.P, np.full(len(t), .3), np.full(24, .36), slip=(np.array([5, 60]), np.zeros((2, 11))))
    def label(self, q, h, u): a, z, r = I.Q.fills(self.t, self.P[0], q, h); ok = self.cap.open(q) & (q + h <= self.cap.next(q)) & (u > 0); return np.where(ok, np.clip(r / np.where(u > 0, u * h ** .5, 1), -5, 5), np.nan), z


def rough_days(T, seed=4, n=80):
    """daily results on prices with missing bars, decisions all round the clock: what may be entered is worked out here from the clock of New York, one trade at a time"""
    import datetime as D
    from zoneinfo import ZoneInfo
    import clock as C
    g = np.random.default_rng(seed); u = np.arange(day_of("2014-02-03"), day_of("2014-02-03") + n); u = u[(u + 3) % 7 < 5]; t = (u[:, None] * DAY + np.arange(60, DAY)).ravel(); keep = np.ones(len(t), bool)
    for a in g.integers(0, len(t), 900): keep[a:a + int(g.integers(1, 14))] = False
    t = t[keep]; p = 1300 * np.exp(np.cumsum(g.normal(0, 6e-5, len(t)) * np.where(t // 180 % 4 == 0, 4, 1))); P = np.array([p, p * 1.0004, p * .9996, np.r_[p[1:], p[-1]]]); P[1] = np.maximum(P[1], P[3]); P[2] = np.minimum(P[2], P[3]); desk = Desk(t, P, np.full(len(t), .3), np.full(24, .36), slip=(np.array([5, 60]), np.vstack([np.full(11, 1e-4), np.full(11, 3e-4)]))); q = (u[:, None] * DAY + np.arange(0, DAY, 5)).ravel(); side = g.integers(-1, 2, len(q)); dd = T.Daily(desk, Cap(t), q); days = np.unique((q - 1) // DAY); mine, free, why = {}, -1, [0, 0, 0]; bars = t.tolist(); close = [C.server("America/New_York", C.E0 + D.timedelta(int(k)), "16:50") for k in range(int(u[0]) - 3, int(u[-1]) + 5)]; again = [C.server("America/New_York", C.E0 + D.timedelta(int(k)), "18:00") for k in range(int(u[0]) - 3, int(u[-1]) + 5)]
    for m, s in zip(q.tolist(), side.tolist()):
        if not s or m < free: continue
        if any(a <= m < b for a, b in zip(close, again)): why[0] += 1; continue
        if m + 60 > min(c for c in close if c > m): why[1] += 1; continue
        i = next((k for k in range(np.searchsorted(t, m), len(bars))), None)
        if i is None or bars[i] - m > 5: why[2] += 1; continue
        j = int(np.searchsorted(t, m + 60))
        if j >= len(bars) or j <= i or not desk.v[i] > 0: continue
        r, _, _, x, st = desk.both(np.array([i]), np.array([j]), plan=np.array([m + 60 - bars[i]]))[s]; free = bars[int(x[0])] + 1 if st[0] else m + 60; k = (m - 1) // DAY; mine[k] = mine.get(k, 0.) + float(r[0])
    got = dd(np.arange(len(q)), side, days); return all((np.isnan(a) and d not in mine) or (d in mine and abs(a - mine[d]) < 1e-9) for d, a in zip(days.tolist(), got)) and len(mine) > 30 and min(why) > 20


def line(b, seen=None):
    """ridge on the mirrored rows, in place of trees"""
    def fit(tr, te, w):
        if seen is not None: seen.append((tr, te, w))
        n = len(b.q); w = np.ones(len(tr)) if w is None else w; A = np.nan_to_num(np.r_[b.Z[tr], b.Z[tr + n]]).astype(float); y = np.r_[b.y[tr], -b.y[tr]]; W = np.r_[w, w][:, None]; c = np.linalg.solve((A * W).T @ A + 1e-3 * np.eye(A.shape[1]), (A * W).T @ y); return (np.nan_to_num(b.Z[te]) @ c - np.nan_to_num(b.Z[te + n]) @ c) / 2
    return fit


def base(T, w, seen=None): b = T.Base(w); b.fit = line(b, seen); return b


def checks(T, W, turn, trees=True):
    out = []; add = lambda n, ok: out.append((n, bool(ok)))
    if trees:
        small = World(5, last="2014-07-01"); b = T.Base(small); old = I.LGB["min_data_in_leaf"]; I.LGB["min_data_in_leaf"] = 200; rounds, I.ROUNDS = I.ROUNDS, 25
        try: a = b.yearly(); c = L.r290(small)["", 60][1]; e = b.yearly(half=np.inf)
        finally: I.LGB["min_data_in_leaf"], I.ROUNDS = old, rounds
        add("the yearly model is row 290", np.array_equal(a, c) and (a != 0).mean() > .3); add("D2: equal weights = the base", np.allclose(a, e, atol=1e-9))
    seen = []; b = base(T, W, seen); q, day, days, Y = b.q, b.day, b.days, T.first_days(b.days); s = b.yearly(); w = L.walk(q, b.y, b.z, b.ok, lambda tr, te, _: b.fit(tr, te, None)); add("yearly = learn.walk, fast fit", np.array_equal(s, w) and (s != 0).mean() > .5)
    # which rows teach, worked out day by day
    for name, kw in (("D1", dict(last=250)), ("D2", dict(half=250))):
        seen.clear(); b.yearly(**kw); ok = len(seen) == (2 if name == "D1" else 3)
        for (tr, te, v), y in zip(seen, Y[-len(seen):]):
            past = [d for d in days.tolist() if d < y]; guard, rest = past[-60:], past[:-60]; rest = rest[-250:] if name == "D1" else rest; d = day[tr]; ok &= set(d.tolist()) == set(rest) and (b.z[tr] <= guard[0] * DAY).all() and np.isfinite(b.y[tr]).all() and set(day[te].tolist()) == set(guard) | {x for x in days.tolist() if y <= x and x // 1 < (Y[Y > y][0] if (Y > y).any() else days[-1] + 1)}
            if name == "D2": n = {x: k for k, x in enumerate(reversed(rest))}; ok &= np.allclose(v, [.5 ** (n[x] / 250) for x in d.tolist()])
            if name == "D1": ok &= v is None
        add(f"{name}: days and weights", ok)
    a = b.yearly(last=250); y = Y[-1]; lo = days[days < y][:-60][-250:][0]; c = base(T, W); c.y = np.where(day < lo, 9., b.y); k = day >= y; add("D1: results before the window do not matter", np.array_equal(c.yearly(last=250)[k], a[k])); add("D1: no model with fewer than 250 days", not a[day < Y[1]].any() and a[(day >= Y[1]) & b.ok].all())
    r = b.quarterly(); m = days.astype("M8[D]").astype("M8[M]").astype(int); k = np.isin(day, days[(m % 12 < 3) & (days >= Y[0])]); add("D3: first quarter = the base", np.array_equal(r[k], s[k])); k = (day >= Y[0]) & ~k & b.ok; add("D3: other quarters differ", (r[k] != s[k]).mean() > .5)
    # nothing later than the decision: change every price, feature and result from one day on
    cut = int(days[len(days) * 4 // 5]); c = base(T, W); k = day >= cut; c.Z = b.Z.copy(); c.Z[np.r_[k, k]] *= -3; c.y = np.where(k, -b.y * 2, b.y); k = day < cut
    for name, f in (("yearly", lambda x: x.yearly()), ("D1", lambda x: x.yearly(last=250)), ("D2", lambda x: x.yearly(half=250)), ("D3", lambda x: x.quarterly())): add(f"{name}: later days change nothing", np.array_equal(f(c)[k], f(b)[k]))
    c = base(T, World(9, first="2012-06-01", last="2014-07-01")); y = T.first_days(c.days); z = c.yearly(); add("fewer than 200 days: no model", len(c.days[c.days < y[0]]) < 200 and not z[c.day < y[1]].any() and z[c.day >= y[1]].any())
    ok, al, _ = True, *T.watched(c, T.Daily(World(9, first="2012-06-01", last="2014-07-01").desk, Cap(np.arange(day_of("2012-06-01") * DAY, day_of("2014-07-02") * DAY)), c.q))[1:]; add("D4: no watch in a year without a model", not [v for v in al if v < y[1]])
    add("daily results with missing bars, round the clock", rough_days(T))
    seen.clear(); b.quarterly(); m = days.astype("M8[D]").astype("M8[M]").astype(int) // 3; starts = [int(days[k]) for k in range(1, len(days)) if m[k] != m[k - 1]]; starts = [v for v in starts if (days < v).sum() >= 200 and v > days[0]]; add("D3: days that teach", len(seen) == len(starts) and all(set(day[tr].tolist()) == set(days[days < v][:-60].tolist()) and v_ is None for (tr, _, v_), v in zip(seen, starts)))
    # D4 in a world that turns round
    b = base(T, turn); day = b.day; days = b.days; Y = T.first_days(days); dd = T.Daily(turn.desk, turn.cap, b.q); s = b.yearly(); asked = []; x, alarms, trains = T.watched(b, lambda r, v, d: asked.append(np.array(d)) or dd(r, v, d)); add("D4: the guard is the 60 days before", len(asked) > 2 and all(np.array_equal(g, days[days < u[0]][-60:]) for g, u in zip(asked[::2], asked[1::2]))); add("D4: a turn is seen", any(TURN < a < TURN + 60 for a in alarms) and len(trains) == len(Y) + len([a for a in alarms if a not in [days[days < y][-1] for y in [*Y, days[-1] + 1]]]))
    add("D4: taught on the next decision day", all(days[days > a][0] in trains for a in alarms if (days > a).any() and days[days > a][0] not in Y)); k = day <= alarms[0]; add("D4: the base until the first alarm", np.array_equal(x[k], s[k]) and (x[k] != 0).any())
    u = np.arange(1000, 2000); got = lambda n, al: (lambda v: None if v is None else (int(M.teach(u, 1000 + n, v)[0]) - 1000, int(M.teach(u, 1000 + n, v)[-1]) - 1000))(M.since(u, 1000 + n, None if al is None else 1000 + al))
    add("D4: days after an alarm, by hand", got(700, None) is None and got(601, 600) == (291, 540) and got(910, 600) == (600, 849) and got(911, 600) == (601, 850) and got(960, 600) == (601, 899) and got(960, 640) == (641, 899) and got(200, 150) == (0, 139))
    b2 = base(T, turn, seen := []); T.watched(b2, T.Daily(turn.desk, turn.cap, b2.q)); ok = len(seen) == len(trains)
    for (tr, _, _), v in zip(seen, trains): last = [a for a in alarms if a < v]; w = days[days < v][:-60].tolist(); want = w if not last else ([z for z in w if z > last[-1]] if len([z for z in w if z > last[-1]]) >= 250 else w[-250:]); ok &= set(day[tr].tolist()) == set(want)
    add("D4: days that teach, every training", ok and any(v in Y and [a for a in alarms if a < v] for v in trains))
    # the alarm worked out again, trade by trade
    def results(rows, side, want):
        got, free = {}, -1
        for r, v in zip(rows.tolist(), side.tolist()):
            q = int(b.q[r])
            if not v or q < free or not dd.ok[r]: continue
            i, j, _ = turn.desk.open(np.array([q]), np.array([q + 60])); g, _, _, o, st = turn.desk.both(i, j, plan=q + 60 - turn.desk.t[i])[v]; free = int(turn.t[o[0]]) + 1 if st[0] else min(int(turn.t[o[0]]), q + 60); got[(q - 1) // DAY] = got.get((q - 1) // DAY, 0.) + float(g[0])
        return [got.get(d) for d in want]
    g = np.random.default_rng(8); rows = np.arange(len(b.q))[:9000]; v = g.integers(-1, 2, 9000); u = days[:200]; k = np.isin(day[rows], u); one, two = dd(rows[k], v[k], u), results(rows[k], v[k], u.tolist()); add("daily results of trades, with stops", all((np.isnan(a) and c is None) or (c is not None and abs(a - c) < 1e-9) for a, c in zip(one, two)) and any(c is not None for c in two))
    mine = []; taught = []; score = np.zeros(len(b.q))
    for y, e in zip(Y.tolist(), [*Y[1:].tolist(), int(days[-1]) + 1]):
        d = y
        while True:
            taught.append(d); w = days[days < d][:-60].tolist(); after = [z for z in w if mine and z > mine[-1]]; m = b.model(d, e, None if not mine else len(after) if len(after) > 250 else min(250, len(w)))
            if m is None: break
            rows, v = m; old = day[rows] < d; a = np.abs(v[old]); cutoff = sorted(a)[int(np.ceil(.95 * len(a) + .5 - 1e-9)) - 2]; g = [z for z in results(rows[old], np.where(a > cutoff, np.sign(v[old]), 0).astype(int), days[days < d][-60:].tolist()) if z is not None]; full = np.zeros(len(b.q)); full[rows] = v; r = b.rank(b.q, full); side = L.pick(b.q, r, .05)[rows[~old]]; score[(day >= d) & (day < e)] = r[(day >= d) & (day < e)]; use = days[(days >= d) & (days < e)].tolist(); mu = sum(g) / len(g); sd = (sum((z - mu) ** 2 for z in g) / len(g)) ** .5; up, hit = 0., None
            for z, r in zip(use, results(rows[~old], side, use)):
                if r is None: continue
                up = max(0., up + (mu - r) / sd - .5)
                if up > 5: hit = z; break
            if hit is None: break
            mine.append(hit); nxt = [z for z in use if z > hit]
            if not nxt: break
            d = nxt[0]
    add("D4: after an alarm the scores are those of the new model", np.array_equal(score, x)); add("D4: alarms and days of training, trade by trade", mine == alarms and taught == trains)
    cut = int(alarms[0]) + 1; k = day >= cut; c = base(T, turn); c.Z = b.Z.copy(); c.Z[np.r_[k, k]] *= -3; c.y = np.where(k, -b.y * 2, b.y); P = turn.P.copy(); P[:, turn.t >= cut * DAY] *= 1.3; e = T.Daily(Desk(turn.t, P, turn.desk.spread if hasattr(turn.desk, "spread") else np.full(len(turn.t), .3), np.full(24, .36), slip=(np.array([5, 60]), np.zeros((2, 11)))), turn.cap, b.q); z, al, _ = T.watched(c, e); add("D4: later days change nothing", al[:1] == alarms[:1] and np.array_equal(z[day < cut], x[day < cut]))
    add("D4: share of 5% in the guard", T.strongest(np.arange(1., 101)).sum() == 5 and not T.strongest(np.ones(50)).any() and T.strongest(-np.arange(1., 101)).sum() == -5)
    return out, dict(alarms=len(alarms), trains=len(trains))


TURN = day_of("2014-05-01")
WRONG = [("use[al[-1]] if al else alarms[-1] if alarms else None", "use[al[-1]] if al else None"), ("use[al[-1]] if al else alarms[-1] if alarms else None", "alarms[-1] if alarms else None"), ("use[al[-1]] if al else alarms[-1] if alarms else None", "None"), ("M.since(days, day, use[al[-1]] if al else alarms[-1] if alarms else None)", "250"), ("& cap.open(q)", ""), ("& (q + hold <= cap.next(q))", ""), ("plan=q[k] + hold - desk.t[i[k]]", "plan=None"), ("np.minimum(desk.t[x], q[k] + hold)", "desk.t[x]"), ("return [], np.full(len(use) - d, np.nan)", "return [0., 1.] * 15, np.full(len(use) - d, -9.)"), ("u = self.days[self.days < train]", "u = self.days[self.days <= train]"), ("self.z <= first * DAY", "self.z <= train * DAY"), ("tr &= self.z <= first * DAY", "pass"), ("M.teach(self.days, train, last) is None", "False"), ("if last: tr &=", "if False: tr &="), ("half)[np.searchsorted(self.days, self.day[tr])]", "half)[np.searchsorted(self.days, self.day[tr]) - 1]"), ("(self.day >= first) & (self.day < end)", "(self.day >= train) & (self.day < end)"), ("np.r_[self.y[tr], -self.y[tr]]", "np.r_[self.y[tr], self.y[tr]]"), ("X[:, L.ODD] *= d.way[:, None].astype(np.float32); ", ""), ("u[-60:][0]", "u[-61:][0]"), ("day[tr])) < 200", "day[tr])) < 0"),
    ("use[d]; m = b.model(day, end, ", "use[d]; m = b.model(use[0], end, "), ("g = days[days < day][-60:]", "g = days[days < day][-59:]"), ("strongest(x[old], top)", "np.sign(x[old]).astype(int)"), ("strongest(x[old], top)", "strongest(x, top)[old]"), ("daily(new, side, use[d:])", "daily(new, -side, use[d:])"), ("np.where(st > 0, desk.t[x] + 1", "np.where(st > 0, desk.t[x] * 0"), ("p = one(self.q[r]", "p = np.arange(len(r)) if 1 else one(self.q[r]"), ("np.where(n > 0, np.bincount(d, g, len(days)), np.nan)", "np.bincount(d, g, len(days))"), ("s[k] = r[k]", "s[k] = made[0][1][k]"), ("trains += [int(a), *use[tr].tolist()]", "trains += use[tr].tolist()"), ("\"right\") + np.searchsorted(w, a, \"left\")) / 2", "\"right\")) / 1"), ("1 - top - 1e-12, np.sign(x)", "1 - top + 1e-9 + .01, np.sign(x)")]


def main():
    W, turn = World(), World(7, last="2015-07-01", turn=TURN, lean=1.5); r, info = checks(T0, W, turn); bad = [n for n, ok in r if not ok]; [print("  FAIL", n) for n in bad]; print("TEACH", "PASS" if not bad else "FAIL", len(r) - len(bad), "of", len(r), info, flush=True)
    if bad or sys.argv[1:2] != ["wrong"]: return bool(bad)
    a, b = (int(x) for x in sys.argv[2:4]) if len(sys.argv) > 2 else (0, 1); src = open(T0.__file__, encoding="utf-8").read(); miss = 0; todo = WRONG[a::b]
    for x, y in todo:
        if src.count(x) != 1: print("  NOT ONCE IN THE CODE", x, src.count(x)); miss += 1; continue
        m = types.ModuleType("m"); exec(compile(src.replace(x, y), "m", "exec"), m.__dict__)
        try: hit = [n for n, ok in checks(m, W, turn, "yy" in x or "self.y[tr]" in x)[0] if not ok]
        except Exception as e: hit = [f"{type(e).__name__} {e}"]
        miss += not hit; print("  ok  " if hit else "  MISSED", x, "->", y, "|", len(hit), *hit[:2], flush=True)
    print("WRONG", "PASS" if not miss else "FAIL", len(todo) - miss, "of", len(todo)); return bool(miss)


if __name__ == "__main__": sys.exit(int(main()))
