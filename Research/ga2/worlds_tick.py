"""worlds_tick.py pairs <first> <last> <features.npz> <out.jsonl> | parts <C3|E1> <folder> | run <C3|E1> <first> <last> <features.npz> <out.jsonl> | judge <C3|E1> <folder> | join <folder of ticks_*.npz> <M1 folder> <features.npz> | --selftest <judge|plant|C3|E1> [features.npz]
C3 and E1 before the freeze of GA-2: the features are those of the real ticks of 2012-2020, the prices after them are made up (K-01): this program never reads a price of gold, only the minutes of its bars and the features. So it says what the models can see, not what gold does
C3 (worlds 4000-4099): planted and read as worlds_c2t.py, two models judged on their own: the line, B = k1_.30, and the trees, B = k2_.30
E1 (worlds 5000-5099): columns 0-2 turn with the price (their own sign, 0 = nothing planted), 3-4 do not (cut at the middle value of each year). o1 = one that turns; oe = one that turns times one that does not, B = oe_.30. Not planted: a way that gives the same side whether prices rise or fall, mirrored rows cannot see it
One trade at a time with trades.one: free again at the earlier of the end of the trade and decision + holding time (K-03). A and B, 16 of 20, for every model and holding time. A fails = find the cause; none found = 100 more worlds and the 200 are judged together (K-04). B fails = find the cause, the cell is not shut by it
Not covered: one set of features for all worlds, the made-up prices do not come from those ticks (reading ahead in the features is for test_ticks.py and same_clock), no long trend, no volatility that goes with the features, no hard jumps (L-03)
The 100 more worlds of K-04, fixed before any reading: 4100-4199 and 5100-5199 (L-01). pairs = E1, ten worlds for each of its six pairs of columns (the first such seeds from 5300 on), beside the 20 that are judged; parts = how many worlds are above the line by what was planted. Both only describe, they judge nothing (L-02)"""
import json, os, sys, time, types
import numpy as np
import taught as T, worlds_c4 as W, worlds_c2t as C
import learn as L
from sig_bars import Cap, bridge, cents
from trades import one
from worlds_c2 import Same
DAY = 1440
WAYS = {"C3": C.KINDS, "E1": {"none": (0, 0.), "o1_.15": ("o", .15), "o1_.30": ("o", .30), "oe_.15": ("e", .15), "oe_.30": ("e", .30)}}
SEEDS = {"C3": (range(4000, 4100), range(4000, 4020)), "E1": (range(5000, 5100), range(5000, 5020))}
HOLDS = {"C3": (60, "close"), "E1": (15, 60)}
MAIN = {"C3": (("line", "k1_.30"), ("tree", "k2_.30")), "E1": (("tree", "oe_.30"),)}
COSTS = {"C3": W.COSTS, "E1": (*W.COSTS, .16, .20)}


class Bare:
    """minutes of the bars and made-up prices on them, as sig_bars.fake: what the models ask of learn.Data and no more"""
    def __init__(self, t, seed):
        g = np.random.default_rng(seed); n = len(t); e = g.normal(0, 1, n); z = np.repeat(np.exp(g.normal(0, .5, n // 97 + 1)), 97)[:n]; c = np.log(1500) + np.cumsum(2e-4 * z * e); o = np.r_[c[0], c[:-1]] + g.normal(0, 2e-5, n); new = np.r_[False, t[1:] // DAY != t[:-1] // DAY]; o[new] += g.normal(0, .003, int(new.sum()))
        self.t, self.P, self.cap = t, cents(np.exp(np.stack([o, *bridge(o, c, 2e-4 * z, seed), c]))), Cap(t); self.v = L.vol24(self.P)
    vol = L.Data.vol; label = L.Data.label


def spread(q, w):
    """smallest share of one side of what is planted, in any one year"""
    yr = L.year(q - 1); return min(min((x > 0).mean(), (x < 0).mean()) if len(x) else 0. for y in np.unique(yr) for x in [w[(yr == y) & np.isfinite(w) & (w != 0)]])


def drawn(seed): g = np.random.default_rng([seed, 9]); return int(g.integers(3)), 3 + int(g.integers(2))


def even(n=10, first=5300):
    """the seeds of the worlds that give each pair of E1 the same number"""
    G = {(a, b): [] for a in range(3) for b in (3, 4)}; s = first
    while min(map(len, G.values())) < n: k = G[drawn(s)]; k.append(s) if len(k) < n else None; s += 1
    return [G[k][i] for i in range(n) for k in G]


def parts(cell, rows):
    """by the columns that were planted: worlds above the line before cost, and for each r (time held over time planned) the highest listed cost at which 80% of the clean worlds are still above it, by the rule of worlds_c4.judge (M-01). Stops unless the worlds are exactly the judged ones or exactly those of even() (M-02)"""
    kinds = [k for k in WAYS[cell] if k != "none"]; rows = [r for r in rows if r["kind"] != "none"]; have = sorted((r["seed"], r["kind"], r["hold"]) for r in rows); out = []
    if have not in [sorted((s, k, str(h)) for s in S for k in kinds for h in HOLDS[cell]) for S in (SEEDS[cell][1], even())]: raise SystemExit("parts: worlds missing, twice or of two sets")
    for m, _ in MAIN[cell]:
        for h in HOLDS[cell]:
            for kind in kinds:
                k = WAYS[cell][kind][0]; G = {}
                for r in rows:
                    if r["kind"] == kind and r["hold"] == str(h): s = r["seed"]; c = (drawn(s)[:1] if k == "o" else drawn(s)) if cell == "E1" else (np.random.default_rng([s, 9]).choice(3, 2, replace=False) + [0, 3]).tolist() if k == "f" else np.sort(W.columns(s, k, 8)).tolist(); G.setdefault(tuple(c), []).append(r)
                for c, x in sorted(G.items()):
                    clean = [r[m] for r in x if r["fewer"] < W.MIXED]; text = f"{cell} {m} {h} {kind} {'+'.join(map(str, c))}: {sum(r[m]['t'] > W.LINE for r in x)} of {len(x)} · clean {len(clean)} · "
                    if len(clean) < W.FEW: out.append(text + "cannot say, too few clean worlds"); continue
                    top = [[c for c in COSTS[cell] if sum(W.after(v, c, r) > W.LINE for v in clean) >= .8 * len(clean)] for r in W.HELD]; out.append(text + "seen up to cost, by r: " + ", ".join(f"{r:.1f} {f'{max(t):.2f}' if t else 'never'}" for r, t in zip(W.HELD, top)))
    return "\n".join(out)


def sides(seed, q, X):
    """E1 -> the sign of one column that turns with the price, and the side of one that does not, cut at the middle value of its year"""
    a, b = drawn(seed); yr = L.year(q - 1); far = np.empty(len(q))
    for y in np.unique(yr): k = yr == y; far[k] = np.where(X[k, b] >= np.nanmedian(X[k, b]), 1., -1.)
    return np.c_[np.sign(X[:, a]), far]


def planted(cell, seed, q, X, y, k, size):
    if not k: return y, np.zeros(len(y)), 0.
    if cell == "C3": z, w, part = C.planted(seed, X, y, k, size)
    else: S = sides(seed, q, X); S = S[:, :1] if k == "o" else S; z, w, part = (*W.plant(seed, S, y, S.shape[1], size), W.fewer(seed, S, S.shape[1]))
    if spread(q, w) < .1: raise ValueError(f"{cell} {seed} {k}: one side holds {spread(q, w):.3f} of a year")
    return z, w, part


def single(t, q, s, z, hold):
    """the sides that are traded when one trade is held at a time"""
    k = np.flatnonzero(s != 0); end = np.minimum(z[k], q[k] + hold) if hold != "close" else z[k]; out = np.zeros(len(s), int)
    if len(k): k = k[one(np.searchsorted(t, q[k]), np.searchsorted(t, end), np.zeros(len(k)))]; out[k] = s[k]
    return out


def world(cell, seed, t, q, X, kinds, holds=None):
    d = Bare(t, seed); out = []
    for hold in holds or HOLDS[cell]:
        y, z = T.to_close(d, q) if hold == "close" else d.label(q, hold)
        for name in kinds:
            k, size = WAYS[cell][name]; yy, way, part = planted(cell, seed, q, X, y, k, size); w = Same(d, yy, z); r = lambda s: W.read(q, single(t, q, np.where(np.isfinite(yy), s, 0), z, hold), yy, way, size); row = dict(seed=seed, kind=name, hold=str(hold), fewer=part)
            row.update(dict(line=r(T.lines(w, q, X, 60)), tree=r(T.branches(w, q, X, 60))) if cell == "C3" else dict(tree=r(T.mirrored(w, q, X, 60)))); out.append(row)
    return out


def judge(cell, rows):
    worst, text, (none, seeds) = 0, [], SEEDS[cell]
    for h in HOLDS[cell]:
        R = [r for r in rows if r["hold"] == str(h)]; ways = {f"{r['seed']} {WAYS[cell][r['kind']][0]}": r["fewer"] for r in R if r["kind"] != "none"}
        for m, main in MAIN[cell]: c, x = W.judge(R, ways, WAYS[cell], main, (m,), none, seeds, f"{cell} {m} {h}", COSTS[cell]); worst = max(worst, c); text.append(f"== {cell} {m}, hold {h}\n{x}")
    return worst, "\n".join(text)


def join(folder, m1, out):
    """the minutes of the bars and the features of nine years in one file; the prices of the bars are not kept"""
    import in1_path as Q
    t = Q.load(m1)[0]; Z = [np.load(os.path.join(folder, f"ticks_{y}.npz")) for y in range(2012, 2021)]; x = {k: np.concatenate([z[k] for z in Z]) for k in ("c3_q", "c3_x", "e1_q", "e1_x")}; assert (np.diff(x["c3_q"]) > 0).all() and (np.diff(x["e1_q"]) > 0).all() and (np.diff(t) > 0).all()
    for c in ("c3", "e1"): print(c, len(x[c + "_q"]), "rows", *np.unique(L.year(x[c + "_q"] - 1), return_counts=True)[1].tolist(), "all finite", bool(np.isfinite(x[c + "_x"]).all()))
    np.savez_compressed(out, t=t, **x)


def features(path, cell): z = np.load(path); c = cell.lower(); return z["t"], z[c + "_q"], z[c + "_x"]


def selftest(part, path=None):
    bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n), None if c else bad.append(n)); val = lambda t: dict(t=t, mean=9., n=100, share=[.5, .5, .5])
    if part == "judge":
        for cell in WAYS:
            none, seeds = SEEDS[cell]
            def book(model=None, hold=None, big=20, wide=5):
                out = []
                for h in HOLDS[cell]:
                    for k in WAYS[cell]:
                        for i, s in enumerate(none if k == "none" else seeds):
                            row = dict(seed=s, kind=k, hold=str(h), fewer=0.)
                            for m, main in MAIN[cell]: hit = m == model and h == hold; row[m] = val((-2.5 if i < (wide if hit else 5) else .13) if k == "none" else 1. if hit and k == main and i >= big else 9.)
                            out.append(row)
                return out
            ok(f"{cell}: all good", judge(cell, book())[0] == 0); ok(f"{cell}: one missing, one twice", judge(cell, book()[:-1])[0] == 2 and judge(cell, book() + book()[-1:])[0] == 2)
            for m, _ in MAIN[cell]:
                for h in HOLDS[cell]: ok(f"{cell} {m} {h}: 16 of 20 passes, 15 does not, 11 wide does not", [judge(cell, book(m, h, *a))[0] for a in ((16,), (15,), (20, 11))] == [0, 1, 1])
        ok("the costs of 15 minutes are in the table of E1", "0.20 " in judge("E1", book())[1] and "0.20 " not in judge("C3", [dict(seed=s, kind=k, hold=str(h), fewer=0., line=val(.1 if k == "none" else 9.), tree=val(.1 if k == "none" else 9.)) for h in HOLDS["C3"] for k in WAYS["C3"] for s in SEEDS["C3"][k != "none"]])[1])
        more = [dict(r, seed=s) for r in book() if r["kind"] == "none" and r["hold"] == "15" for s in (r["seed"], r["seed"] + 100)]; rest = [r for r in book() if r["kind"] != "none" and r["hold"] == "15"]; ways = {f"{s} {k}": 0. for s in seeds for k in "oe"}
        for n, want in ((17, 0), (18, 1)): ok(f"200 worlds together, {n} wide", W.judge([dict(r, tree=val(-2.5 if i < n else .2)) for i, r in enumerate(more)] + rest, ways, WAYS["E1"], "oe_.30", ("tree",), range(5000, 5200), seeds)[0] == want)
        E = even(); ok("pairs: ten worlds each, none of the judged seeds", len(set(E)) == 60 and min(E) >= 5300 and sorted(__import__("collections").Counter(map(drawn, E)).values()) == [10] * 6)
        v = lambda s, k, h, t, mean: dict(seed=s, kind=k, hold=h, fewer=.2 if drawn(s) == (1, 4) and k[0] == "o" and s % 2 else 0., tree=dict(t=t, mean=mean)); R = [v(s, k, h, 7. if drawn(s)[0] < 2 else 4., .15) for s in E for k in WAYS["E1"] if k != "none" for h in ("15", "60")]; x = parts("E1", R).split("\n"); g = lambda n: next(l for l in x if l.startswith("E1 tree 15 " + n))
        ok("parts: t 7 and a mean of .15 are seen at .04 and not at .08", g("oe_.30 0+3").endswith("0+3: 10 of 10 · clean 10 · seen up to cost, by r: 1.0 0.05, 0.9 0.04, 0.8 0.03, 0.7 0.02, 0.6 0.00, 0.5 0.00, 0.4 never")); ok("parts: below the line before cost", "0 of 10" in g("oe_.30 2+4") and g("oe_.30 2+4").count("never") == 7); ok("parts: too few clean worlds", "cannot say" in g("oe_.30 1+4")); ok("parts: every pair, every kind, both holding times", len(x) == 2 * (2 * 3 + 2 * 6))
        C3 = [dict(seed=s, kind=k, hold=str(h), fewer=0., line=val(9.), tree=val(9.)) for s in SEEDS["C3"][1] for k in WAYS["C3"] if k != "none" for h in HOLDS["C3"]]; a, b = np.random.default_rng([4000, 9]).choice(3, 2, replace=False); X = np.arange(1., 9.)[None]; ok("parts C3: the names are the columns that turning() takes", C.turning(4000, X)[0].tolist() == [a + 1, b + 4] and f" f2_.30 {a}+{b + 3}:" in parts("C3", C3))
        for n, bad_rows in (("one missing", R[1:]), ("one twice", R + R[:1]), ("two sets", R + [dict(r, seed=5000) for r in R if r["seed"] == R[0]["seed"]])):
            try: parts("E1", bad_rows); ok("parts stops: " + n, False)
            except SystemExit: ok("parts stops: " + n, True)
    if part == "plant":
        g = np.random.default_rng(3); q = np.sort(g.choice(np.arange(15340 * DAY, 18628 * DAY), 30000, replace=False)); yr = L.year(q - 1); X = np.c_[g.normal(.3, 1, (30000, 2)), g.integers(-2, 3, 30000), g.exponential(1, (30000, 2)) * (1 + (yr - 2012))[:, None]]; y = g.normal(0, 1, 30000); both = set()
        for s in range(60, 80):
            a, b = (lambda g: (int(g.integers(3)), 3 + int(g.integers(2))))(np.random.default_rng([s, 9])); both.add((a, b)); far = np.zeros(30000)
            for v in range(2012, 2021): k = yr == v; far[k] = np.where(X[k, b] >= np.median(X[k, b]), 1, -1)
            for k, by in (("o", np.sign(X[:, a])), ("e", np.sign(X[:, a]) * far)):
                z, w, p = planted("E1", s, q, X, y, k, .3); by = np.where(by != 0, by - by[by != 0].mean(), 0); M = X.copy(); M[:, :3] *= -1; w2 = planted("E1", s, q, M, y, k, .3)[1]; u = by != 0
                if not (np.allclose(w, by) and np.allclose(z, np.clip(y + .3 * w, -5, 5)) and np.corrcoef(w[u], w2[u])[0, 1] < -.99): ok(f"planted {s} {k}", False)
        ok("E1: what is planted, by hand, and it turns with the price", not bad); ok("every pair of columns is drawn", len(both) == 6); Y = X.copy(); Y[yr == 2016, :3] = np.abs(Y[yr == 2016, :3]) + 1
        try: planted("E1", 60, q, Y, y, "o", .3); ok("a year with one side stops the program", False)
        except ValueError: ok("a year with one side stops the program", True)
        t = np.arange(0, 600); q = np.array([60, 75, 90, 120, 180, 241]); z = np.array([120, 135, 150, 181, 240, 301]); s = np.array([1, 1, -1, 1, 1, -1]); ok("one trade at a time: late by one minute is free at decision + 60", single(t, q, s, z, 60).tolist() == [1, 0, 0, 1, 1, -1]); ok("15 minutes: every one", single(t, q, s, q + 15, 15).tolist() == s.tolist()); ok("to the close: the first", single(t, q, np.array([0, 1, 1, 1, 1, 1]), np.full(6, 500), "close").tolist() == [0, 1, 0, 0, 0, 0])
    if part in WAYS:
        t, q, X = features(path, part); big = [m for _, m in MAIN[part]]; a = time.time(); rows = world(part, 7, t, q, X, ["none", *big]); print("   ", f"{time.time() - a:.0f} s for {len(rows)} rows")
        for h in HOLDS[part]:
            r = {x["kind"]: x for x in rows if x["hold"] == str(h)}
            for m, k in MAIN[part]: ok(f"{part} {m} {h}: sees {k}", r[k][m]["t"] > r["none"][m]["t"] + 3 and r[k][m]["share"][2] > .5); print("   ", round(r["none"][m]["t"], 2), round(r[k][m]["t"], 2), r[k][m]["n"])
        ok("a world made again is the same", world(part, 7, t, q, X, ["none"], HOLDS[part][:1])[0] == rows[0])
        for s in (*range(4020, 4040),) if part == "C3" else range(5020, 5040):
            try: [planted(part, s, q, X, np.zeros(len(q)), k, .3) for k, _ in WAYS[part].values()]
            except ValueError as e: print("   ", e)
    print("WORLDS TICK", part, "PASS" if not bad else "FAIL " + str(bad)); return int(bool(bad))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--selftest": sys.exit(selftest(*a[1:]))
    if a[0] == "join": join(*a[1:]); sys.exit(0)
    if a[0] == "judge": c, x = judge(a[1], W.load(a[2])); print(x); sys.exit(c)
    if a[0] == "parts": print(parts(a[1], W.load(a[2]))); sys.exit(0)
    if a[0] == "pairs": a = ["pairs", "E1", *a[1:]]
    cell = a[1]; t, q, X = features(a[4], cell)
    for s in (even()[int(a[2]):int(a[3])] if a[0] == "pairs" else range(int(a[2]), int(a[3]))):
        if os.path.exists("stop_worlds"): print("stopped by file"); sys.exit(3)
        b = time.time(); r = world(cell, s, t, q, X, [k for k in WAYS[cell] if k != "none"] if a[0] == "pairs" else list(WAYS[cell]) if s in SEEDS[cell][1] else ["none"])
        with open(a[5], "a", encoding="utf-8") as f: f.writelines(json.dumps(x) + "\n" for x in r)
        print("world", s, len(r), f"{time.time() - b:.0f} s", flush=True)
    print("DONE")
