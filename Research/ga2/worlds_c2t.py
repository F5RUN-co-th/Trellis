"""worlds_c2t.py run <first> <last> <out.jsonl> | judge <folder> | --selftest : the trees beside the line in C2 (taught.branches) on made-up prices of 2012-2020, before the freeze of GA-2. Not gold. Worlds of their own (3000-3099)
Planted, .15 or .30 of the risk of a decision, before cost: k1 = the sign of one feature; k2 = the signs of two features together: all eight turn with the price, so this gives the same side whether prices rise or fall; f2 = the way of one wave times 'far or not' of another: it turns with the price
Each holding time is read on its own by worlds_c4.judge: A with 100 worlds without an effect, B with k2_.30 (the gap of the line that the trees are there for), 16 of 20. B fails = find the cause first. To 16:50 the first trade of a day. The line is shown beside, it decides nothing. 152 rows in a leaf are fixed before any world was made and are not changed after the reading.
C3 is not tested here: its features come from ticks"""
import json, os, sys, time
import numpy as np
import signals as S, taught as T, worlds_c4 as W
import learn as L
from sig_bars import fake
from worlds_c2 import Same, HOLDS
NONE, PLANT = range(3000, 3100), range(3000, 3020)
KINDS = {"none": (0, 0.), "k1_.15": (1, .15), "k1_.30": (1, .30), "k2_.15": (2, .15), "k2_.30": (2, .30), "f2_.15": ("f", .15), "f2_.30": ("f", .30)}


def turning(seed, X):
    """two columns of signs: the way of one wave (columns 0-2), and whether the price is far from the turn of a wave of another size (columns 3-5 without their sign, cut at the middle value)"""
    a, b = np.random.default_rng([seed, 9]).choice(3, 2, replace=False); return np.c_[X[:, a], np.abs(X[:, 3 + b])]


def planted(seed, X, y, k, size):
    """-> result with the way added, the way, the part of it that fewer conditions explain"""
    if k != "f": return (*W.plant(seed, X, y, k, size), W.fewer(seed, X, k))
    Z = turning(seed, X); return (*W.plant(seed, Z, y, 2, size), W.fewer(seed, Z, 2))      # both columns are drawn, so their order does not matter


def prices(seed): t, P, V, X0 = fake(seed=seed, first=15340, n=3288); q, X = S.waves(t, P); return L.Data(t, P, V, X0), np.asarray(q), np.asarray(X, float)


def world(seed, kinds, holds=HOLDS):
    d, q, X = prices(seed); out = []
    for hold in holds:
        y, z = T.to_close(d, q) if hold == "close" else d.label(q, hold)
        for name in kinds:
            k, size = KINDS[name]; yy, way, part = planted(seed, X, y, k, size); w = Same(d, yy, z); r = lambda s: W.read(q, s, yy, way, size, hold == "close")
            out.append(dict(seed=seed, kind=name, hold=str(hold), fewer=part, tree=r(T.branches(w, q, X, 60)), line=r(T.lines(w, q, X, 60))))
    return out


def judge(rows):
    worst, text = 0, []
    for h in HOLDS:
        R = [r for r in rows if r["hold"] == str(h)]; ways = {}
        for r in R:
            if r["kind"] != "none": ways[f"{r['seed']} {KINDS[r['kind']][0]}"] = r["fewer"]
        c, x = W.judge(R, ways, KINDS, "k2_.30", ("tree", "line"), NONE, PLANT, "C2 TREES"); worst = max(worst, c); text.append(f"== hold {h}\n{x}")
    return worst, "\n".join(text)


def selftest(part):
    bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n), None if c else bad.append(n)); one = lambda t: dict(t=t, mean=9., n=100, share=[.5, .5, .5])
    if part == "judge":
        def book(big=20, wide=5, hold=None, other=0): return [dict(seed=s, hold=str(h), fewer=0., kind=k, line=one(9.), tree=one((-2.5 if i < (wide if h == hold else 5) else .13) if k == "none" else 9. if (k != "k2_.30" or h != hold or i < big) and not (other and k != "k2_.30") else 1.)) for h in HOLDS for k in KINDS for i, s in enumerate(NONE if k == "none" else PLANT)]
        for n, r, want in (("all good", book(), 0), ("60: k2_.30 in 15", book(15, hold=60), 1), ("60: 16", book(16, hold=60), 0), ("close: 15", book(15, hold="close"), 1), ("close: 16", book(16, hold="close"), 0), ("close: 11 wide", book(wide=11, hold="close"), 1), ("the other kinds decide nothing", book(other=1), 0), ("one missing", book()[:-1], 2), ("one twice", book() + book()[-1:], 2)): ok(f"judge: {n} -> {want}", judge(r)[0] == want)
        g = np.random.default_rng(2); X = np.c_[np.where(g.random((6000, 3)) < .6, -1., 1.), g.normal(0, 1, (6000, 5))]; y = g.normal(0, 1, 6000); a, b = np.random.default_rng([5, 9]).choice(3, 2, replace=False); far = abs(X[:, 3 + b]); by = X[:, a] * np.where(far >= np.median(far), 1, -1); z, w, p = planted(5, X, y, "f", .3); ok("f2 is the way of one wave times far or not of another", a != b and np.allclose(w, by - by.mean()) and np.allclose(z, y + .3 * w) and abs(p - X[:, a].mean() ** 2) < .01)
        M = -X; w2 = planted(5, M, y, "f", .3)[1]; ok("f2 turns with the price, k2 does not", np.corrcoef(w, w2)[0, 1] < -.99 and np.corrcoef(planted(5, X, y, 2, .3)[1], planted(5, M, y, 2, .3)[1])[0, 1] > .99)
    else:
        h = 60 if part == "60" else "close"; r = {x["kind"]: x for x in world(7, ["none", "k2_.30", "f2_.30"], [h])}; ok("the trees see both kinds", all(r[k]["tree"]["t"] > r["none"]["tree"]["t"] + 3 and r[k]["tree"]["share"][2] > .5 for k in ("k2_.30", "f2_.30"))); print("   ", {k: (round(v["tree"]["t"], 2), round(v["line"]["t"], 2)) for k, v in r.items()})
        d, q, X = prices(7); y, z = T.to_close(d, q) if h == "close" else d.label(q, h); ok("with the real result the sides are those of the cell", np.array_equal(T.branches(Same(d, y, z), q, X, 60), T.branches(d, q, X, h)))
    print("WORLDS C2T", part, "PASS" if not bad else "FAIL " + str(bad)); return int(bool(bad))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--selftest": sys.exit(max(selftest(p) for p in (a[1:] or ["judge", "60", "close"])))
    if a[0] == "judge": c, x = judge(W.load(a[1])); print(x); sys.exit(c)
    for s in range(int(a[1]), int(a[2])):
        if os.path.exists("stop_worlds"): print("stopped by file"); sys.exit(3)
        b = time.time(); r = world(s, list(KINDS) if s in PLANT else ["none"])
        with open(a[3], "a", encoding="utf-8") as f: f.writelines(json.dumps(x) + "\n" for x in r)
        print("world", s, len(r), f"{time.time() - b:.0f} s", flush=True)
    print("DONE")
