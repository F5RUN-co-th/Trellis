"""worlds_sizes.py run <C2|C3|C4|E1> <first> <last> <features.npz or -> <out.jsonl> | read <C2|C3|C4|E1> <folder> | --selftest [read|same|ticks <features.npz>] : between which sizes does the tool begin to see? (ga2_plan.md, sizes)
The judged worlds hold .15 and .30 only: .30 is seen in almost every cell and .15 in almost none at the cost of gold. This plants .20 and .25 in the same worlds: same seeds, prices, columns and models, so only the size differs. Made-up prices, not gold
It judges nothing and opens or shuts no cell. Words beside 'not found' follow the rule that is already fixed (worlds_c4.after, 80% of the clean worlds, fewer than 10 = cannot say), at the column of gold fixed before (gold_cost.md) and at one step less time held. E1 is read by its columns, from the worlds of even() only. Beside it, for each r, the highest listed cost at which the size is still seen, as worlds_tick.parts: on gold the worse of two costs is used
<first> <last> count within the worlds of the cell: 0 20 for C2 C3 C4, 0 60 for E1"""
import json, math, os, sys, time
import worlds_c4 as W, worlds_c2t as C, worlds_tick as K
NEW = (.20, .25)
WAYS = {"C2": {f"{n}_{s:.2f}"[:3] + f"{s:.2f}"[1:]: (k, s) for n, k in (("k1", 1), ("k2", 2), ("f2", "f")) for s in NEW}, "C4": {f"k{k}_{s:.2f}".replace("_0", "_"): (k, s) for k in (2, 3) for s in NEW}, "E1": {f"o{k}_{s:.2f}".replace("_0", "_"): ("o" if k == "1" else "e", s) for k in ("1", "e") for s in NEW}}
WAYS["C3"] = WAYS["C2"]
SEEDS = {"C2": list(C.PLANT), "C3": list(K.SEEDS["C3"][1]), "C4": list(W.PLANT), "E1": K.even()}
MODELS = {"C2": ("line", "tree"), "C3": ("line", "tree"), "C4": ("c4_first", "r51_first"), "E1": ("tree",)}
GOLD = {("C2", "60"): (.08, .9), ("C2", "close"): (.04, .7), ("C3", "60"): (.08, .9), ("C3", "close"): (.04, .7), ("C4", "close"): (.04, .7), ("E1", "15"): (.16, .9), ("E1", "60"): (.08, .9)}          # cost, time held: gold_cost.json, "column"


def world(cell, seed, ways, path=None):
    """the world of the judged set with other sizes in it"""
    if cell in ("C3", "E1"):
        old = K.WAYS[cell]; K.WAYS[cell] = ways
        try: return K.world(cell, seed, *K.features(path, cell), list(ways))
        finally: K.WAYS[cell] = old
    M = W if cell == "C4" else C; old = M.KINDS; M.KINDS = ways
    try: r = M.world(seed, list(ways))
    finally: M.KINDS = old
    if cell == "C4": w = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "worlds_c4_first", "ways.json"), encoding="utf-8")); r = [dict(x, hold="close", fewer=w[f"{seed} {ways[x['kind']][0]}"]) for x in r]
    return r


def read(cell, rows):
    holds = [h for c, h in GOLD if c == cell]; have = sorted((r["seed"], r["kind"], r["hold"]) for r in rows); out = []
    if have != sorted((s, k, h) for s in SEEDS[cell] for k in WAYS[cell] for h in holds): raise SystemExit("read: worlds missing, twice or of another set")
    if not all(math.isfinite(r[m][k]) for r in rows for m in MODELS[cell] for k in ("t", "mean")): raise SystemExit("read: a number is missing")
    for h in holds:
        cost, r0 = GOLD[cell, h]
        for m in MODELS[cell]:
            for kind, (k, _) in WAYS[cell].items():
                G = {}
                for r in rows:
                    if r["kind"] == kind and r["hold"] == h: G.setdefault("" if cell != "E1" else " " + "+".join(map(str, K.drawn(r["seed"])[:1 if k == "o" else 2])), []).append(r)
                for c, x in sorted(G.items()):
                    clean = [r[m] for r in x if r["fewer"] < W.MIXED]; say = []
                    for held in (r0, round(r0 - .1, 1)): n = sum(W.after(v, cost, held) > W.LINE for v in clean); say.append(f"cost {cost:.2f} held {held:.1f}: {n} of {len(clean)} " + ("cannot say, too few clean worlds" if len(clean) < W.FEW else "would have been seen" if n >= .8 * len(clean) else "cannot be ruled out"))
                    if len(clean) >= W.FEW: top = [[c for c in K.COSTS["E1" if cell == "E1" else "C3"] if sum(W.after(v, c, r) > W.LINE for v in clean) >= .8 * len(clean)] for r in W.HELD]; say.append("seen up to cost, by r: " + ", ".join(f"{r:.1f} {f'{max(t):.2f}' if t else 'never'}" for r, t in zip(W.HELD, top)))
                    out.append(f"{cell} {h} {m} {kind}{c}: before cost {sum(r[m]['t'] > W.LINE for r in x)} of {len(x)} · " + " · ".join(say))
    return "\n".join(out)


def selftest(part, path=None):
    bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n), None if c else bad.append(n)); here = os.path.dirname(os.path.abspath(__file__))
    if part == "read":
        ok("names and sizes", list(WAYS["C2"]) == ["k1_.20", "k1_.25", "k2_.20", "k2_.25", "f2_.20", "f2_.25"] and list(WAYS["C4"]) == ["k2_.20", "k2_.25", "k3_.20", "k3_.25"] and list(WAYS["E1"]) == ["o1_.20", "o1_.25", "oe_.20", "oe_.25"] and all(float(n[3:]) == s and {"1": (1, "o"), "2": (2, "f"), "3": (3,), "e": ("e",)}[n[1]].count(k) for w in WAYS.values() for n, (k, s) in w.items()))
        ok("the kinds are those of the judged worlds", all({k for k, _ in WAYS[c].values()} == {k for k, _ in old.values()} - {0} for c, old in (("C2", C.KINDS), ("C3", K.WAYS["C3"]), ("C4", W.KINDS), ("E1", K.WAYS["E1"]))))
        g = json.load(open(os.path.join(here, "gold_cost_out", "gold_cost.json"), encoding="utf-8")); flat = {}
        def walk(x, at=()): [walk(v, (*at, k)) for k, v in x.items()] if isinstance(x, dict) and "column" not in x else flat.update({" ".join(at): x["column"]}) if isinstance(x, dict) else None
        walk(g); ok("columns are those measured on gold", len(flat) == 7 and all(list(GOLD[tuple(k.split()[-2:])]) == v for k, v in flat.items()))
        v = lambda t, mean: dict(t=t, mean=mean)
        def book(cell, t=9., mean=.2, f=0., new=lambda r: r): return [new(dict(seed=s, kind=k, hold=h, fewer=f, **{m: v(t, mean) for m in MODELS[cell]})) for s in SEEDS[cell] for k in WAYS[cell] for c, h in GOLD if c == cell]
        x = read("C2", book("C2", 8., .2)).split("\n"); ok("t after cost, by hand: 8 x .9^.5 x (1 - .08/.18) = 4.22 is not above, 8 x .7^.5 x (1 - .04/.14) = 4.78 is, 8 x .6^.5 x (1 - .04/.12) = 4.13 is not", len(x) == 24 and "before cost 20 of 20 · cost 0.08 held 0.9: 0 of 20 cannot be" in x[0] and "cost 0.04 held 0.7: 20 of 20 would" in x[-1] and "held 0.6: 0 of 20 cannot be" in x[-1])
        for n, w, z in ((16, "16 of 20 would", "1.0 0.12"), (15, "15 of 20 cannot be", "1.0 never")): ok(f"{n} of 20", all(w in l and z in l for l in read("C3", book("C3", 30., .9, new=lambda r: dict(r, line=v(1., .9), tree=v(1., .9)) if r["seed"] - 4000 >= n else r)).split("\n")))
        ok("10 clean worlds are read, 9 are not", all("of 10 would" in l and "1.0 0.12" in l for l in read("C4", book("C4", 30., .9, new=lambda r: dict(r, fewer=.2 * (r["seed"] >= 1010)))).split("\n")) and read("C4", book("C4", 30., .9, new=lambda r: dict(r, fewer=.2 * (r["seed"] >= 1009)))).count("cannot say") == 16)
        x = read("E1", book("E1", 30., .9, new=lambda r: dict(r, tree=v(1., .9)) if K.drawn(r["seed"]) == (2, 4) else r)).split("\n"); ok("E1 by its columns: 20 worlds alone, 10 in a pair", len(x) == 2 * (2 * 3 + 2 * 6) and sum("of 20 · cost" in l for l in x) == 12 and sum("of 10 · cost" in l for l in x) == 24 and all(("cannot be" in l) == (" 2:" in l or " 2+4:" in l) for l in x))
        def stops(*q):
            try: read(*q); return False
            except SystemExit: return True
        x = read("C2", book("C2", 8., .2)).split("\n")[0]; ok("highest cost seen, by r, by hand: 8 x (1 - .08/.2) = 4.8 and not at .12; 8 x .9^.5 x (1 - .05/.18) = 5.48; 8 x .5^.5 x (1 - .02/.1) = 4.53 is not above but 5.66 at no cost is; 8 x .4^.5 = 5.06", x.endswith("seen up to cost, by r: 1.0 0.08, 0.9 0.05, 0.8 0.05, 0.7 0.04, 0.6 0.03, 0.5 0.00, 0.4 0.00")); x = [dict(r, tree=v(float("nan"), .2)) if i == 7 else r for i, r in enumerate(book("C2"))]; y = [dict(r, line=v(5., float("inf"))) if i == 7 else r for i, r in enumerate(book("C2"))]; ok("a number that is none: stops", stops("C2", x) and stops("C2", y))
        b = book("C2"); ok("missing, twice, or of another cell: stops", stops("C2", b[1:]) and stops("C2", b + b[:1]) and stops("C3", b) and not stops("C2", b))
    else:
        for cell, seed, folder, kinds in (("C3", 4000, "worlds_c3_out", ("k2_.30", "f2_.15")), ("E1", 5000, "worlds_e1_out", ("o1_.15", "oe_.30"))) if part == "ticks" else (("C2", 3000, "worlds_c2t_out", ("k2_.30", "f2_.15")), ("C4", 1000, "worlds_c4_first", ("k3_.30",))):
            now = lambda: C.KINDS if cell == "C2" else W.KINDS if cell == "C4" else K.WAYS[cell]; old = now(); r = world(cell, seed, {k: old[k] for k in kinds}, path); have = {(x["seed"], x["kind"], x.get("hold")): x for x in W.load(os.path.join(here, folder))}; near = lambda x, y: all(near(x[k], y[k]) for k in y) if isinstance(y, dict) else len(x) == len(y) and all(map(near, x, y)) if isinstance(y, list) else x == y or isinstance(y, float) and abs(x - y) < 1e-9          # the last digits differ between Windows and Linux
            ok(f"{cell}: the sizes of the judged worlds give the stored numbers again", len(r) == (1 if cell == "C4" else 4) and all(near(x, have[seed, x["kind"], x["hold"] if cell != "C4" else None]) for x in r)); ok(f"{cell}: nothing is left changed", now() is old)
    print("SIZES", part, "PASS" if not bad else "FAIL " + str(bad)); return int(bool(bad))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--selftest": sys.exit(selftest(*a[1:3]) if a[1:] else max(selftest("read"), selftest("same")))
    if a[0] == "read": print(read(a[1], W.load(a[2]))); sys.exit(0)
    for s in SEEDS[a[1]][int(a[2]):int(a[3])]:
        if os.path.exists("stop_worlds"): print("stopped by file"); sys.exit(3)
        b = time.time(); r = world(a[1], s, WAYS[a[1]], a[4])
        with open(a[5], "a", encoding="utf-8") as f: f.writelines(json.dumps(x) + "\n" for x in r)
        print("world", s, len(r), f"{time.time() - b:.0f} s", flush=True)          # no result is printed: the files are read once
    print("DONE")
