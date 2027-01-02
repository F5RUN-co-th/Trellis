"""test_taught.py [wrong k n] : taught.py against the same rules worked out decision by decision, on made-up prices"""
import os, sys, types
import numpy as np
from test_teach import day_of
import taught as T0
import learn as L, in2_combo as I, in1_path as Q
from sig_bars import Cap
DAY = 1440


class World:
    """hourly decisions 08:00-21:00; the next hour leans on the first feature; bars missing at random"""
    def __init__(self, seed=1, first="2012-01-02", last="2015-02-01", lean=.6):
        g = np.random.default_rng(seed); u = np.arange(day_of(first), day_of(last)); u = u[(u + 3) % 7 < 5]; t = (u[:, None] * DAY + np.arange(60, 1435)).ravel(); self.q = (u[:, None] * DAY + np.arange(8, 22) * 60).ravel(); n = len(self.q); self.X = g.normal(0, 1, (n, 5)); r = g.normal(0, 3e-4, len(t)); k = np.searchsorted(t, self.q)
        for w in range(60): r[k + w] += lean * self.X[:, 0] * 3e-4 * 60 ** .5 / 60
        keep = np.ones(len(t), bool)
        for a in g.integers(0, len(t), 1500): keep[a:a + int(g.integers(1, 12))] = False
        p = 1300 * np.exp(np.cumsum(r)); o = np.r_[1300, p[:-1]]; self.t = t[keep]; self.P = np.array([o, np.maximum(o, p) * 1.0001, np.minimum(o, p) * .9999, p])[:, keep]; self.cap = Cap(self.t); self.v = L.vol24(self.P); self.X[g.random(n) < .01, 2] = np.nan
    vol = L.Data.vol; label = L.Data.label


def by_hand(d, q, X, y, z, score, top):
    """the walk again with plain loops: teach before the last 60 days of the years before, rank against the 60 days before"""
    ok = np.isfinite(X).all(1); day = [(v - 1) // DAY for v in q.tolist()]; yr = [int(str(np.datetime64(int(k), "D"))[:4]) for k in day]; out = np.zeros(len(q), int)
    for Y in sorted(set(yr))[1:]:
        before = sorted({k for k, v, o in zip(day, yr, ok) if v < Y and o}); guard = before[-60:]
        if len({k for k, v, o, r in zip(day, yr, ok, y) if v < Y and o and np.isfinite(r)}) < 200: continue
        tr = [i for i in range(len(q)) if ok[i] and yr[i] < Y and np.isfinite(y[i]) and z[i] <= guard[0] * DAY]; te = [i for i in range(len(q)) if ok[i] and (yr[i] == Y or (yr[i] < Y and day[i] >= guard[0]))]; s = score(np.array(tr), np.array(te)); per = {}
        for i, v in zip(te, s.tolist()):
            if v: per.setdefault(day[i], []).append((i, v))
        ds = sorted(per)
        for m, k in enumerate(ds):
            if m < 60: continue
            old = np.sort([abs(v) for b in ds[m - 60:m] for _, v in per[b]])
            for i, v in per[k]:
                if yr[i] == Y and ((old < abs(v)).sum() + .5 * (old == abs(v)).sum()) / len(old) >= 1 - top - 1e-12: out[i] = 1 if v > 0 else -1
    return out


def checks(T, d):
    out = []; add = lambda n, ok: out.append((n, bool(ok))); q, X = d.q, d.X; y, e = T.to_close(d, q); pos = {int(v): i for i, v in enumerate(d.t)}
    def hand(d, q):
        mine = np.full(len(q), np.nan)
        for i, m in enumerate(q.tolist()):
            end = int(d.cap.next(np.array([m]))[0]); a = next((pos[k] for k in range(m, m + 6) if k in pos), None); b = next((pos[k] for k in range(end, end + 6) if k in pos), None)
            if a is not None and b is not None and d.cap.open(np.array([m]))[0] and d.v[a] > 0: mine[i] = min(5., max(-5., (d.P[0, b] / d.P[0, a] - 1) / (d.v[a] * (end - m) ** .5)))
        return mine
    mine = hand(d, q); j = types.SimpleNamespace(t=d.t, P=d.P * np.where(d.t // 400 % 3 == 0, 1.1, 1.), cap=d.cap, v=d.v, vol=d.vol); qq = np.arange(q[300], q[300] + 30 * DAY, 10); far = hand(j, qq); add("result to 16:50, all day long and with jumps", np.allclose(T.to_close(j, qq)[0], far, equal_nan=True, rtol=1e-9) and (abs(far) == 5).any() and np.isnan(far).any())
    add("result to 16:50", np.allclose(y, mine, equal_nan=True, rtol=1e-9) and np.isnan(mine).any() and (np.array(e) == [int(d.cap.next(np.array([m]))[0]) for m in q.tolist()]).all())
    def line(y):
        def f(tr, te): A = X[tr]; m, s = A.mean(0), A.std(0); A = (A - m) / s; k = A.shape[1]; G = A.T @ A; w = np.linalg.solve(G + np.eye(k) * sum(G[j, j] for j in range(k)) / k, A.T @ (y[tr] - y[tr].mean())); return (X[te] - m) / s @ w
        return f
    y6, z6 = d.label(q, 60); a = T.lines(d, q, X, 60); b = T.lines(d, q, X, "close"); add("lines, 60 minutes", np.array_equal(a, by_hand(d, q, X, y6, z6, line(y6), .1))); add("lines, to 16:50", np.array_equal(b, by_hand(d, q, X, mine, e, line(mine), .1)) and not np.array_equal(a, b))
    k = (a != 0) & np.isfinite(y6); add("lines find what was put in", k.sum() > 300 and (a[k] * y6[k]).mean() > .5); add("no side in the first year or without features", not a[(q - 1) // DAY < day_of("2013-01-01")].any() and not a[np.isnan(X[:, 2])].any())
    c = T.mirrored(d, q, X, 60); V = X.copy(); V[:, 2] *= 1; n = len(q); R = X.copy(); R[:, :3] = -R[:, :3]; Z = np.r_[X, R].astype(np.float32)
    import lightgbm as lgb; par = dict(I.LGB); par["feature_fraction"] = 1.0
    def tree(tr, te): j = np.r_[tr, tr + n]; s = lgb.train(par, lgb.Dataset(Z[j], np.r_[y6, -y6][j], params=dict(max_bin=63, verbose=-1)), I.ROUNDS).predict(Z[np.r_[te, te + n]]); return (s[:len(te)] - s[len(te):]) / 2
    own8 = dict(I.LGB); own8.update(feature_fraction=1.0, min_data_in_leaf=152)
    for h, yy, zz in ((60, y6, z6), ("close", mine, e)):
        w = T.branches(d, q, X, h); add(f"trees beside the line, {h}", np.array_equal(w, by_hand(d, q, X, yy, zz, lambda tr, te: lgb.train(own8, lgb.Dataset(X[tr].astype(np.float32), yy[tr], params=dict(max_bin=63, verbose=-1)), I.ROUNDS).predict(X[te].astype(np.float32)), .1)) and (w != 0).sum() > 300)
    add("trees with mirrored rows", np.array_equal(c, by_hand(d, q, X, y6, z6, tree, .05))); k = (c != 0) & np.isfinite(y6); add("trees find what was put in", k.sum() > 150 and (c[k] * y6[k]).mean() > .5)
    g = np.random.default_rng(5); q4 = (q[:, None] + np.arange(0, 60, 15)).ravel(); m = len(q4); X4 = g.normal(0, 1, (m, 5)); yy = np.clip(.5 * X4[:, 0] * np.sign(X4[:, 3]) + g.normal(0, 1, m), -5, 5); h = types.SimpleNamespace(label=lambda q, k: (yy, q + k)); k = T.mirrored(h, q4, X4, 60); print("   fourth column:", round(float((k * yy)[k != 0].mean()), 3), (k != 0).sum()) if T is T0 else 0; add("a way that turns with the fourth column is found", (k != 0).sum() > 100 and (k * yy)[k != 0].mean() > .3)
    still = types.SimpleNamespace(t=d.t, P=d.P, cap=d.cap, vol=lambda q: np.zeros(len(q))); add("no result without volatility", np.isnan(T.to_close(still, q)[0]).all())
    f = types.SimpleNamespace(t=d.t, P=2e6 / d.P[[0, 2, 1, 3]], cap=d.cap, v=d.v, vol=d.vol); f.label = lambda q, h: (-y6, z6); g = T.mirrored(f, q, R, 60); add("turned world: never the same side (the trees draw other rows, so not every pick is the same)", not (g * c > 0).any() and (g * c < 0).sum() > 50)
    cut = day_of("2014-07-01") * DAY; w = types.SimpleNamespace(t=d.t, P=np.where(d.t >= cut, d.P * 1.2, d.P), cap=d.cap, v=d.v, vol=d.vol); w.label = lambda q, h: L.Data.label(w, q, h); U = np.where((q >= cut)[:, None], -3 * X, X); add("later days change nothing", all(np.array_equal(g(w, q, U, h)[q < cut], r[q < cut]) for g, h, r in ((T.lines, 60, a), (T.lines, "close", b), (T.mirrored, 60, c))))
    add("rows of a leaf: 1,000 for 92 decisions a day, 16 here", round(1000 * 16 / 92) == 174)
    q1, X1, e1, y1 = L.base54(d); Z1 = np.c_[X1, (q1 % DAY) / 60].astype(np.float32); own = dict(I.LGB); own.update(feature_fraction=1.0, min_data_in_leaf=174); z = T.several(d); add("C4 on the features of row 051", np.array_equal(z[0], q1) and np.array_equal(z[2], e1) and np.array_equal(z[1], by_hand(d, q1, Z1, y1, e1, lambda tr, te: lgb.train(own, lgb.Dataset(Z1[tr], y1[tr], params=dict(max_bin=63, verbose=-1)), I.ROUNDS).predict(Z1[te]), .1)) and (z[1] != 0).sum() > 300)
    u = np.arange(day_of("2012-01-02"), day_of("2017-01-01")); u = u[(u + 3) % 7 < 5]; q2 = (u[:, None] * DAY + np.arange(6, 22) * 60).ravel(); n2 = len(q2); g = np.random.default_rng(8); X2 = g.normal(0, 1, (n2, 17)); hour = q2 // 60 % 24; yy = {"two": np.sign(X2[:, 1] * X2[:, 6]), "two and the hour": np.sign(X2[:, 1] * X2[:, 6]) * np.where(hour < 14, 1, -1)}; old = L.base54; ys = (q2 - 1) // DAY; got = {}
    try:
        for n, s in yy.items():
            y2 = .5 * s + g.normal(0, 1, n2); L.base54 = lambda d: (q2, X2, q2 + 30, y2); k = T.several(d)[1]; got[n] = [float((k * s)[(k != 0) & (ys >= day_of(a)) & (ys < day_of(b))].mean()) if ((k != 0) & (ys >= day_of(a)) & (ys < day_of(b))).sum() > 50 else 0. for a, b in (("2013-01-01", "2014-01-01"), ("2015-01-01", "2017-01-01"))]
        H = X2.copy(); H[g.random(n2) < .05, 3] = np.nan; L.base54 = lambda d: (q2, H, q2 + 30, y2); hole = T.several(d)[1]; add("C4 has no side where a feature is missing", (hole != 0).sum() > 300 and not hole[np.isnan(H[:, 3])].any())
    finally: L.base54 = old
    print("   part of the planted way found, 2013 and 2015-16:", {n: [round(x, 2) for x in v] for n, v in got.items()}) if T is T0 else 0; add("C4 finds two conditions together, also in 2013", got["two"][0] > .3 and got["two"][1] > .8); add("C4 finds two conditions that turn with the hour", got["two and the hour"][1] > .5)
    return out


WRONG = [("leaf=152", "leaf=174"), ("X, hold, top=.1, leaf", "X, hold, top=.05, leaf"), ("tree(Z, y, tr, te, leaf)", "tree(Z, -y, tr, te, leaf)"), ("tr, te, leaf)), top)\n\n\ndef tree", "tr, te, leaf)), .2)\n\n\ndef tree"), ("e, np.isfinite(X).all(1), lambda", "e, np.ones(len(q), bool), lambda"), ("z, np.isfinite(X).all(1), lambda", "z, np.isfinite(y), lambda"), ("leaf=174", "leaf=1000"), ("tree(X, y, tr, te, leaf)", "I.tree(X, y, tr, te)"), ("q // 60 % 24]", "q // 60 % 24 * 0]"), ("min_data_in_leaf=leaf", "min_data_in_leaf=1000"), ("lambda tr, te, Y: tree(X, y,", "lambda tr, te, Y: tree(X, -y,"), ("X, y, tr, te, leaf)), top), e", "X, y, tr, te, leaf)), top), q"), ("dict(I.LGB, feature_fraction=1.,", "dict(I.LGB,"), ("ok & (u > 0)", "ok"), ("(d.t[i] - q <= 5)", "True"), ("(d.t[j] - e <= 5)", "True"), ("& d.cap.open(q)", ""), ("d.cap.next(q); last", "q + 60; last"), ("np.sqrt(e - q)", "np.sqrt(60)"), ("-5, 5), np.nan), e", "-9, 9), np.nan), e"), ("d.P[0][j] / d.P[0][i]", "d.P[3][j] / d.P[0][i]"), ("def lines(d, q, X, hold, top=.1", "def lines(d, q, X, hold, top=.05"), ("several(d, top=.1", "several(d, top=.05"), ("top=.05", "top=.1"), ('hold == "close" else d.label(q, hold); return L.pick', 'False else d.label(q, 60); return L.pick'), ('hold == "close" else d.label(q, hold); Z', 'False else d.label(q, 60); Z'), ("L.ridge1(X, y)", "L.ridge1(X[:, :2], y)"), ("np.r_[y, -y]", "np.r_[y, y]"), ("R[:, list(odd)] *= -1", "R *= -1"), ("odd=(0, 1, 2)", "odd=(0, 1)"), ("(s[:len(te)] - s[len(te):]) / 2", "s[:len(te)]"), ("np.isfinite(X).all(1), fit", "np.ones(len(q), bool), fit"), ("np.isfinite(X).all(1), L.ridge1", "np.isfinite(y), L.ridge1")]


def main():
    d = World(); r = checks(T0, d); bad = [n for n, ok in r if not ok]; [print("  FAIL", n) for n in bad]; print("TAUGHT", "PASS" if not bad else "FAIL", len(r) - len(bad), "of", len(r), flush=True)
    if bad or sys.argv[1:2] != ["wrong"]: return bool(bad)
    a, b = (int(x) for x in sys.argv[2:4]) if len(sys.argv) > 2 else (0, 1); src = open(T0.__file__, encoding="utf-8").read(); miss = 0; todo = WRONG[a::b]
    for x, y in todo:
        if src.count(x) != 1: print("  NOT ONCE IN THE CODE", x, src.count(x)); miss += 1; continue
        m = types.ModuleType("m"); exec(compile(src.replace(x, y), "m", "exec"), m.__dict__)
        try: hit = [n for n, ok in checks(m, d) if not ok]
        except Exception as e: hit = [f"{type(e).__name__} {e}"]
        miss += not hit; print("  ok  " if hit else "  MISSED", x, "->", y, "|", len(hit), *hit[:2], flush=True)
    print("WRONG", "PASS" if not miss else "FAIL", len(todo) - miss, "of", len(todo)); return bool(miss)


if __name__ == "__main__": sys.exit(int(main()))
