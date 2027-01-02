"""test_hand2.py : the cells of more.py against hand_cases2.py, written by another author from the text before the code. `wrong [k m]` = one fault at a time in more.py, each has to be seen"""
import math, os, sys, types
import numpy as np
import hand_cases2 as H, more as M0, clock as C
from market import PRICE, Paths
from trades import Desk
NY = "America/New_York"


def desk(x):
    """the prices of the case after a flat past, with its own half cost and no slip"""
    t, P = x["t"], x["P"]; n = 1600; d = x["decide"]; p = np.exp(np.cumsum(np.tile([1e-5, -1e-5], n // 2))) * P[0, 0]; t = np.r_[d - n + np.arange(n), t]; P = np.hstack([np.tile(p, (4, 1)), P]); D = Desk(t, P, np.full(len(t), .3), np.full(24, .36), slip=(np.array([5, 60]), np.zeros((2, 11)))); hf = np.full(len(t), x["hf"]); D.path = Paths(t, P, hf * PRICE / P[0]); return D


def pathout(M, c, x):
    D = desk(x); i, j, why = D.open(np.array([x["decide"]]), np.array([x["decide"] + 60]))
    if why[0]: return None
    s = np.array([x["side"]]); d = np.abs(np.array([x["entry"] - x["stop"]])) / D.P[0][i]; plan = x["decide"] + 60 - D.t[i]
    _, g, k, st = M.early(D, i, j, s, plan, dist=d) if c["cell"] == "D5" else M.breakeven(D, i, j, s, plan, cost=x["cost"] / D.P[0][i[0]] * PRICE, dist=d); b = D.both(i, j, plan=plan, dist=d)[x["side"]]
    f = lambda g, k, st: (int(D.t[k]), float(D.P[0][i[0]] * (1 + x["side"] * g / PRICE)), "stop" if st else "time"); return dict(new=f(g[0][0], k[0], st[0]), base=f(b[0][0], b[3][0], b[4][0]))


def answer(M, c):
    x, n, k = c["make"](), c["name"], c["cell"]
    if k in ("D5", "D6"): return pathout(M, c, x)
    if n.startswith("D1_pair"): return M.paired(x["points"])
    if k == "D1" or n == "D4_train_days": u = M.teach(x["days"], x["train"], 250 if k == "D1" else None); return None if u is None else (int(u[0]), int(u[-1]), len(u))
    if k == "D2": w = dict(zip(x["days"], M.decay(x["days"], x["train"]))); return [w[d] for d in x["at"]]
    if n == "D3_quarters": return [(int(d), int(M.teach(x["days"], d)[-1])) for d in M.quarters(x["days"], x["first"], x["last"])]
    if k == "D3": q = M.quarters(x["days"], x["days"][0], x["days"][-1]); return [int(q[np.searchsorted(q, d, "right") - 1]) for d in x["at"]]
    if n == "D4_daily_sum": out = {}; [out.__setitem__(d, out.get(d, 0) + g) for d, g in x["trades"]]; return out
    if "first" in x and k == "D4": return M.seen(x["first"])
    if "rate" in x: return M.smallest(x["rate"])
    if "gap" in x: g = np.array(x["gap"]); a = M.cusum(x["daily"], g.mean(), g.std()); return None if a < 0 else a + 1
    if k == "D4": return M.watch(len(x["daily"]), x["years"], lambda m, d: (x["gaps"][m], x["daily"][d:]))
    if k == "D7" and "rows" in x: return {(r[0], r[1]): float(r[5]) if M.bound(r[3], r[4]) else 0. for r in x["rows"]}
    if k == "D7" and "trades" in x:
        y = np.array([d for d, _ in x["trades"]]); keep = y < int((np.datetime64(str(x["year"]), "D")).astype(int)); u, f = np.unique(y[keep], return_inverse=True); g = np.array([v for _, v in x["trades"]])[keep] - x["cost"]; m, se, ok = M.chosen(np.bincount(f, g + x["cost"])[:, None], np.bincount(f, g)[:, None], np.bincount(f)[:, None]); return float(m[0]), None if np.isnan(se[0]) else float(se[0]), bool(ok[0])
    if k == "D7": d = M.paired([(d, x["b"].get(d, "skip"), x["new"].get(d, "skip")) for d in x["days"]]); return [d[v] for v in x["days"]]
    if "a" in x: z = x["a"] + x["b"]; r = M.two(np.array([d for d, _ in z]), np.array([v for _, v in z]), np.arange(len(z)) < len(x["a"])); return None if np.isnan(r[0]) else r
    if n.startswith("D10_skip"): return [M.may_skip(*r[:4]) for r in x["rows"]]
    if n.startswith("D10_open"): return float(np.mean([o == "open_through" for o in x["outs"]]))
    if k == "D10": w = np.array(sorted(m for m, kind, s in x["news"] if s and kind in ("จ้างงาน", "CPI", "FOMC"))); return [bool(v) for v in M.over_news(np.array([r[0] for r in x["trades"]]), np.array([r[1] for r in x["trades"]]), w)]
    if k == "G5":
        import datetime as D
        d = [C.E0 + D.timedelta(int(r[0])) for r in x["reports"]]; fri = [v + D.timedelta(3) for v in d]; return M.interest([(C.server(NY, a, "17:00"), C.server(NY, b, "15:31"), r[1]) for a, b, r in zip(d, fri, x["reports"])], x["t"], x["P"], [r[2] == C.server(NY, b, "15:30") for b, r in zip(fri, x["reports"])])
    if k == "G6": r = M.weekend(x["t"], x["P"], *(np.array(z) for z in zip(*x["paxg"])), M.sundays(x["t"])); return dict(r["18:05"] + r["19:05"])
    if n in ("H1_features", "H1_history_59", "H2_history_59"): return M.h1(x["t"], x["P"], x["decide"] // 1440, M.days_of(x["t"]))
    if n == "H1_target": return M.span(x["t"], x["P"], x["day"])
    if n == "H1_flags": return M.flags(x["days"], x["news"], ("จ้างงาน", "CPI", "FOMC", "ECB"))
    if "mean20" in x: return M.score(np.array(x["y"]), x["model"], x["mean20"])
    if n.startswith("H2_target"): return float(M.moved(x["t"], x["P"], [x["decide"]])[0])
    if n == "H2_asia_box": return M.span(x["t"], x["P"], x["decide"] // 1440, 0, 480)
    if n == "H3_vols": i = int(np.searchsorted(x["t"], x["decide"])); return [M.rough(x["P"], i, 1440) if i > 1440 else M.rough(np.hstack([np.tile(x["P"][:, :1], (1, 9)), x["P"]]), i + 9, 1440), M.rough(x["P"], i, 60)]
    if k == "H3" and "decide" in x: return M.same_hour(x["t"], x["P"], x["decide"])
    if k == "H3" and "news" in x: return M.news_ahead(x["at"], x["news"]).tolist()
    if k == "H3": return [x["day"] * 1440 + 60 * h for h in M.HOURS]
    h = M.hedge(x["gold"], x["eur"], x["day"]); return h and (h[0], M.saved([h[1:]]))


def same(a, b):
    if isinstance(b, dict): return isinstance(a, dict) and a.keys() == b.keys() and all(same(a[k], b[k]) for k in b)
    if isinstance(b, (list, tuple)): return isinstance(a, (list, tuple)) and len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a is b if b is None or a is None else a == b if isinstance(b, (str, bool)) else abs(a - b) < 1e-9


OWN = 17


def raises(f):
    try: f()
    except ValueError: return True
    return False


def day_of(x): return int(np.datetime64(x).astype(int))


def own(M):
    """checks by the author of the code, for what the two reviews of 2 Jan 2027 found"""
    import datetime as D
    g = np.random.default_rng(5); out = []
    # D7: cost differs from trade to trade
    n = g.integers(0, 3, 400); cost = np.where(np.arange(400) % 2, .1, 2.); G = g.normal(0, 1, 400) * (n > 0); NET = G - cost * n; m, se, _ = M.chosen(G[:, None], NET[:, None], n[:, None]); dn = (n > 0).sum()
    out += [("D7: error before costs, mean after", abs(m[0] - NET.sum() / n.sum()) < 1e-12 and abs(se[0] - math.sqrt(((G - n * G.sum() / n.sum()) ** 2).sum() * dn / (dn - 1)) / n.sum()) < 1e-12)]
    out += [("D4: -1 is refused", raises(lambda: M.seen([5, -1]))), ("D4: day 0 is refused", raises(lambda: M.seen([0])))]
    # D6 with a fixed stop distance: the slip comes from that distance, as in Desk.both
    t = np.arange(1440 * 30) + 1440 * 16000; p = 1300 * np.exp(np.cumsum(g.normal(0, 3e-4, len(t)))); P = np.array([p, p * 1.0002, p * .9998, p]); Q = Desk(t, P, np.full(len(t), .3), np.full(24, .36), slip=(np.array([5, 60]), np.vstack([np.full(11, 1e-4), np.full(11, 9e-4)]))); q = np.arange(1440 * 3, 1440 * 28, 97) + t[0]; i, j, w = Q.open(q, q + 60); i, j = i[w == 0], j[w == 0]; s = np.where(np.arange(len(i)) % 2, 1, -1); d = np.full(len(i), .0009)
    a, c, x, st = M.breakeven(Q, i, j, s, 60, dist=d); e = P[0][i]; lv = e * (1 + s * .39 / PRICE); hf = Q.path.hf; k = st & (x > i) & (np.abs(a[0] - c[0]) > 1e-9) & (s * (P[0][x] - lv) - hf[x] > 1e-6); want = (s * (lv - e) + hf[x] - Q.slide(i, Q.like(i, d)) * e) / e * PRICE
    out += [("D6: the slip of the moved stop", k.sum() > 20 and not np.allclose(Q.slide(i, Q.like(i, d)), Q.slide(i, np.full(len(i), 60))) and np.allclose(c[0][k], want[k]))]
    # G6, G5: age of the last price
    sun = C.E0 + D.timedelta(next(v for v in range(20000) if C.E0 + D.timedelta(v) == type(C.E0)(2015, 6, 14))); a = C.server(NY, sun, "18:05")
    for name, last, ok in (("59 h 59", 3599, True), ("60 h", 3600, False)): out += [(f"G6: last bar {name} before", any(v[1] == a for v in M.sundays(np.r_[a - 9000 + np.arange(9000 - last), a + np.arange(90)])) == ok)]
    tu = [C.server(NY, sun + D.timedelta(v), "17:00") for v in (2, 9)]; rep = [(tu[0], tu[0] + 4200, 1), (tu[1], tu[1] + 4200, 2)]
    for name, u, v, ok in (("5", 0, 5, 1), ("6", 0, 6, 0), ("6, first Tuesday", 6, 0, 0)): q = np.r_[tu[0] - 50 - u + np.arange(50), tu[1] - 50 - v + np.arange(50)]; out += [(f"G5: price {name} minutes old", len(M.interest(rep, q, np.tile(np.r_[np.full(50, 100.), np.full(50, 101.)], (4, 1)), [True, True])) == ok)]
    # H: days with few bars, a missing end, years before 2012, past means, every comparison counts
    out += [("days of more than 300 bars", M.days_of(np.r_[np.arange(400), 1440 + np.arange(300), 2880 + np.arange(301)]).tolist() == [0, 2])]
    q = np.r_[np.arange(0, 70), 80 + np.arange(40)]; out += [("no price at the end", np.isnan(M.moved(q, np.full((4, len(q)), 5.), [10, 12])).tolist() == [True, True])]
    day = np.arange(14976, 16800); y = g.normal(1, .3, len(day)); X = g.normal(0, 1, (len(day), 2)); u = np.where(day < day_of("2012-01-01"), 50., y); k = day >= day_of("2013-01-01"); out += [("before 2012 is not used", np.array_equal(M.yearly(day, X, y), M.yearly(day, X, u), equal_nan=True) and np.array_equal(M.past(day, y)[k], M.past(day, u)[k]))]
    h = np.arange(len(day)) % 3; k = (day >= day_of("2014-01-01")) & (day < day_of("2015-01-01")) & (h == 1); w = (day >= day_of("2012-01-01")) & (day < day_of("2014-01-01")) & (h == 1); out += [("mean of the past years, same hour", np.allclose(M.past(day, y, h)[k], y[w].mean()))]
    one, two = M.better([1, 1, 2, 3], [1., 2., 3., 5.], [1., 2., 3., 4.], [2., 2., 3., 4.], [1., 2., 3., 7.]); out += [("error from daily sums", abs(one[0] + .25) < 1e-12 and abs(one[1] - math.sqrt((.5 ** 2 + .25 ** 2 + .25 ** 2) * 1.5) / 4) < 1e-12 and abs(two[0] + .75) < 1e-12)]
    h = np.arange(len(day)) % 2; lv = np.where(h, 7., 1.); x = g.normal(1, .2, len(day)); o = M.yearly(day, np.c_[x * lv, x], x * lv, key=h, tied=(0,)); k = day >= day_of("2013-01-01"); v = np.where(k, 99., x); w = M.yearly(day, np.c_[x * lv, x], v * lv, key=h, tied=(0,)); n = day < day_of("2014-01-01")
    out += [("H3: shares of the hour", np.nanmax(np.abs(o[k] / lv[k] - 1 - 2 / 3 * (x[k] - 1))) < .05), ("H3: the level of the hour comes from the teaching years", np.array_equal(o[n], w[n], equal_nan=True))]
    out += [("size: every comparison counts", not M.score(np.array([1., 2.]), [1.1, 2.1], [3., 3.], [1., 2.])[1])]
    assert len(out) == OWN, len(out); return out


def go(M, show=True):
    bad = []
    for c in H.CASES:
        try: r = answer(M, c); ok = same(r, c["expect"])
        except Exception as e: r = f"{type(e).__name__} {e}"; ok = False
        if not ok:
            bad.append(c["name"])
            if show: print("  FAIL", c["name"], "|", c["why"], "|", c.get("reading", ""), "\n       got ", str(r)[:250], "\n       want", str(c["expect"])[:250])
    g = np.random.default_rng(3); X = g.normal(0, 1, (900, 4)); y = X @ [.5, 0, -.2, .1] + g.normal(0, .1, 900); day = np.arange(15340, 16240); a = M.yearly(day, X, y); cut = int(np.datetime64("2014-01-01").astype(int)); z = np.where(day >= cut, 99., y); b = M.yearly(day, X, z); k = day < int(np.datetime64("2015-01-01").astype(int))
    try: mine = own(M)
    except Exception as e: mine = [(f"own checks stopped: {type(e).__name__} {e}", False)]
    for n, ok in (*mine, ("H1_train_years", np.array_equal(a[k], b[k], equal_nan=True) and np.isfinite(a[k & (day >= cut)]).all() and np.isnan(a[day < 15706]).all()), ("H1_constant_target", np.allclose(M.yearly(day, X, np.full(900, .7))[day >= 15706], .7)), ("ridge: penalty", abs(M.ridge(np.array([[-1.], [1.]]), np.array([-1., 1.]), np.array([[1.]]))[0] - .5) < 1e-6)):
        if not ok: bad.append(n); show and print("  FAIL", n)
    return bad


WRONG = [("u = u[u < train][:-guard]", "u = u[u <= train][:-guard]"), ("u = u[u < train][:-guard]", "u = u[u < train - guard]"), ("len(u) < last", "len(u) <= last"), ("(n - 1 - k) / half", "(n - 1 - k) // half"), ("k < n, .5", "k <= n, .5"), ("astype(int) // 3; k", "astype(int); k"), ("(mean - v) / sd - slack", "(mean - v) / sd"), ("(mean - v) / sd - slack", "(v - mean) / sd - slack"), ("s = max(0., s + (", "s = (s + ("), ("s > limit + EPS", "s > limit - EPS"), ("if np.isfinite(v): s", "v = np.nan_to_num(v); s"), ("g = g[np.isfinite(g)]", "g = np.nan_to_num(g)"), ("x[:end - d]", "x"), ("if d + a + 1 >= end: break", "pass"), ("d += a + 1; k += 1", "d += a + 1"),
    ("f <= within", "f < within"), ("rate[d] < need - EPS: break", "rate[d] < need - EPS: continue"), ("rate[d] < need - EPS", "rate[d] <= need + EPS"), ("{a, b} & {\"nomodel\", \"noprice\"}", "{a, b} & {\"noprice\"}"), ("> EPS)\n\n\ndef chosen", "> -EPS)\n\n\ndef chosen"), ("z=1.645", "z=1."), ("dn >= 30", "dn >= 2"), ("dn / np.maximum(dn - 1, 1)", "1"), ("c / (c - 1)", "1"), ("(g - g[b].mean()) / nb)", "0 * g)"), ("t_out, \"right\"", "t_out, \"left\""), ("t_in, \"left\"", "t_in, \"right\""), ("spread0 and jumped", "spread0 or jumped"),
    ("ok and y > x", "ok and y >= x"), ("if ok and y", "if y"), ("P[3, j] - P[3, i]))", "P[0, j] - P[0, i]))"), ("np.searchsorted(t, [a, b]) - 1", "np.searchsorted(t, [a, b])"), ("fri - pt[a] > old", "fri - pt[a] >= old"), ("q - pt[b] > old", "False"), ("np.searchsorted(pt, [fri, q]) - 1", "np.searchsorted(pt, [fri, q], \"right\") - 1"), ("P[0, i + 1] if name == \"18:05\" else P[3, j]", "P[0, i + 1]"), ("P[0, i + 1] if name == \"18:05\" else P[3, j]", "P[3, j]"), ("j <= i or", ""), ("\"18:05\", \"19:05\")); i", "\"18:00\", \"19:00\")); i"),
    ("a=60, b=DAY", "a=0, b=DAY"), ("days[days < day][-60:]", "days[days <= day][-60:]"), ("len(u) < 60: return", "len(u) < 50: return"), ("for q, k, s in news if s}", "for q, k, s in news}"), ("P[0][j] / P[0][i])), np.nan)", "P[3][j] / P[0][i])), np.nan)"), ("np.abs(np.log(P[0]", "-(np.log(P[0]"), ("P[3, i - n - 1:i]", "P[3, i - n:i + 1]"), ("np.arange(1, back)", "np.arange(0, back)"), ("if len(x) == n else None", "if len(x) else None"), ("for m, _, s in news if s)", "for m, _, s in news)"), ("q + n, \"left\"", "q + n, \"right\""), ("np.searchsorted(w, q, \"left\")", "np.searchsorted(w, q, \"right\")"),
    ("(Y < v); te", "(Y <= v); te"), ("& (Y >= 2012) & (Y < v); te", "& (Y < v); te"), ("np.isfinite(y) & (Y >= 2012)\n", "np.isfinite(y)\n"), ("(Y < v) & (key", "(Y <= v) & (key"), ("(Y < v) & (key == k)", "(Y < v)"), ("np.where(a & b,", "np.where(a,"), ("y[tr & (key == k)].mean()", "y[key == k].mean()"), ("y[tr & (key == k)].mean()", "y[tr].mean()"), ("Z[te]) * L[te]", "Z[te])"), ("Z[:, list(tied)] /= L[:, None]; ", ""), ("u[n > full]", "u"), ("< 60 * 60: out", "<= 60 * 60: out"), ("< 60 * 60: out", "< 54 * 60: out"), ("< 60 * 60: out", "< 96 * 60: out"), ("a - t[i] - 1 <= 5", "True"), ("b - t[j] - 1 <= 5", "b - t[j] - 1 <= 4"), ("b - t[j] - 1 <= 5", "True"), ("f < 1 for f", "f < 0 for f"), ("f < 1 for f", "False for f"), ("plan if dist is None else desk.like(i, dist)", "plan"), ("N * b) ** 2", "N * m) ** 2"), ("for x in (NET, G)", "for x in (G, G)"), ("d = max(float", "d = min(float"), ("float(1 - r.std()", "float(r.std()"), ("w[:, 0] - b * w[:, 1]\n", "w[:, 0]\n"), ("(np.bincount(f, d) - n * a)", "(np.bincount(f, d) - a)"), ("return y.mean() + (Z", "return (Z"), ("d < -1e-15", "d <= 1e-15"), ("if d < day and d in eur", "if d <= day and d in eur"), ("if len(u) < n: return None\n    x = np.conc", "x = np.conc"), ("v > 1e-18", "True"), ("range(6, 22)", "range(6, 21)"), ("fewer than 20", "fewer than 20 ")][:-1]


def main():
    bad = go(M0); print("HAND2", "PASS" if not bad else "FAIL", len(H.CASES) + 3 + OWN - len(bad), "of", len(H.CASES) + 3 + OWN)
    if bad or sys.argv[1:2] != ["wrong"]: return bool(bad)
    a, b = (int(x) for x in sys.argv[2:4]) if len(sys.argv) > 2 else (0, 1); src = open(M0.__file__, encoding="utf-8").read(); miss = 0; todo = WRONG[a::b]
    for x, y in todo:
        if src.count(x) != 1: print("  NOT ONCE IN THE CODE", x, src.count(x)); miss += 1; continue
        M = types.ModuleType("m"); exec(compile(src.replace(x, y), "m", "exec"), M.__dict__); hit = go(M, False); miss += not hit; print("  ok  " if hit else "  MISSED", x, "->", y, "|", len(hit), *hit[:2], flush=True)
    print("WRONG", "PASS" if not miss else "FAIL", len(todo) - miss, "of", len(todo)); return bool(miss)


if __name__ == "__main__": sys.exit(int(main()))
