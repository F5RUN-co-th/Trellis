"""worlds_c4.py run <first> <last> <out.jsonl> | ways <out.json> | judge <folder with ways.json> | --selftest : C4 (several conditions together) on made-up prices of 2012-2020, before the freeze of GA-2. Not gold
Every world: random prices, the 18 real columns of row 051 on them, and the result to 16:50 New York of those prices. none = nothing added · k2, k3 = the sign of two or three columns together moves the result by .15 or .30 of its risk, before cost
Every world is also given to the trees of row 051 as GA-1 has them (1,000 rows in a leaf, a fifth of the columns in a tree), so that the two can be compared on the same prices
Criteria, written before any world of this file was read (ga2_plan.md, C4): see judge(). A missing or double world = no verdict"""
import glob, itertools, json, math, os, sys, time
import numpy as np
import taught as T
import learn as L, in2_combo as I
from sig_bars import fake
LINE, NONE, PLANT = 4.60, range(1000, 1100), range(1000, 1020)      # line of GA-2 for 11,574 tests, two-sided (audit_math_21, 6.571)
KINDS = {"none": (0, 0.), "k2_.15": (2, .15), "k2_.30": (2, .30), "k3_.15": (3, .15), "k3_.30": (3, .30)}
COSTS, HELD, MIXED, FEW = (0., .02, .03, .04, .05, .08, .12), (1., .9, .8, .7, .6, .5, .4), .15, 10      # cost of a trade in units of its risk · a way is clean when fewer conditions explain less than this part of it · fewer clean worlds than this = cannot say (D-01, D-02)


def plant(seed, X, y, k, size):
    """-> result with the way added, the way itself (a sign less its mean, so up to 2 away from 0; a share caught can pass 1). The columns are drawn from the seed. Stops when one side holds less than a tenth of the planted decisions: then the name of the world would not be true (F-01)"""
    if not k: return y, np.zeros(len(y))
    w = signs(X, columns(seed, k, X.shape[1])).prod(1); ok = np.isfinite(w) & (w != 0); least = min((w[ok] > 0).mean(), (w[ok] < 0).mean()) if ok.any() else 0.
    if least < .1: raise ValueError(f"seed {seed}, {k} conditions: nothing to plant, the smaller side holds {least:.3f}")
    w = np.where(ok, w - w[ok].mean(), 0.); return np.clip(y + size * w, -5, 5), w


def signs(X, c):
    """the side of each column: a column of two or three values (the way of a wave) by its own sign, 0 = nothing planted there; any other cut at its middle value"""
    S = np.sign(X[:, c] - np.nanmedian(X[:, c], 0)); S[S == 0] = 1
    for i, j in enumerate(c):
        if len(np.unique(X[np.isfinite(X[:, j]), j])) <= 3: S[:, i] = np.sign(X[:, j])
    return S


def columns(seed, k, n=18): return np.random.default_rng([seed, k]).choice(n, k, replace=False)


def fewer(seed, X, k):
    """part of the planted way that its own columns explain with fewer conditions than k, in the prices of that world"""
    if k < 2: return 0.
    S = signs(X, columns(seed, k, X.shape[1])); S = S[np.isfinite(S).all(1) & (S != 0).all(1)]; w = S.prod(1); A = np.c_[np.ones(len(w)), np.array([S[:, list(z)].prod(1) for r in range(1, k) for z in itertools.combinations(range(k), r)]).T]; b = np.linalg.lstsq(A, w, rcond=None)[0]; return float(1 - np.var(w - A @ b) / np.var(w))


def read(q, s, y, way, size, first=False):
    """-> t by day over the sides taken, mean result of one decision, decisions, and the share of the planted way that was caught in 2013, 2014 and 2015-2020. first = only the first trade of each day, as gold is traded when every trade of the day ends together (F-02)"""
    m = (s != 0) & np.isfinite(y); day = (q - 1) // 1440
    if first: k = np.flatnonzero(m); k = k[np.argsort(q[k], kind="stable")]; k = k[np.unique(day[k], return_index=True)[1]]; m = np.zeros(len(q), bool); m[k] = True
    yr = L.year(q - 1); u, f = np.unique(day[m], return_inverse=True); v = np.bincount(f, (s * y)[m]); t = v.mean() / v.std(ddof=1) * len(u) ** .5
    share = lambda a, b: float((s * way)[m & (yr >= a) & (yr <= b)].mean()) if size and (m & (yr >= a) & (yr <= b)).any() else None; return dict(t=float(t), mean=float((s * y)[m].mean()), n=int(m.sum()), share=[share(2013, 2013), share(2014, 2014), share(2015, 2020)])


def world(seed, kinds):
    t, P, V, X0 = fake(seed=seed, first=15340, n=3288); d = L.Data(t, P, V, X0); keep = L.base54; q, X, e, y = keep(d); H = np.c_[X, q // 60 % 24]; out = []
    try:
        for name in kinds:
            k, size = KINDS[name]; yy, way = plant(seed, H, y, k, size); L.base54 = lambda d: (q, X, e, yy)
            a = T.several(d)[1]; q5, s5 = L.r51(d)[("", "END")]; out.append(dict(seed=seed, kind=name, c4=read(q, a, yy, way, size), r51=read(q5, L.pick(q5, s5, .1), yy, way, size), c4_first=read(q, a, yy, way, size, True), r51_first=read(q5, L.pick(q5, s5, .1), yy, way, size, True)))
    finally: L.base54 = keep
    return out


def after(v, c, h):
    """t once the trade pays c and is held for h of the time planned"""
    return v["t"] * h ** .5 * (1 - c / (h * v["mean"])) if v["mean"] > 0 else -math.inf


def judge(rows, ways, kinds=KINDS, main="k2_.30", models=("c4", "r51"), none=NONE, seeds=PLANT, name="C4", costs=COSTS):
    """A  none: |t| > 1.96 in at most 10 of 100 worlds (a correct program has 11 or more in 1.1% of cases) and |t| > 4.60 in none, and the mean t of the 100 within 0.26 of zero (D-03: a program that sees ahead moves every world the same way)
    B  the tool works: k2_.30 above the line in at least 16 of 20
    A and B -> C4 may be frozen. A fails = the way of reading finds what is not there: find the cause before gold. B fails = C4 cannot see even the large case: it is not opened with these settings
    The words beside 'not found' on gold come from t after stop and cost, t x sqrt(r) x (1 - cost / (r x mean)), in the clean worlds only; r = time held with the stop over the time planned (D-07: the worlds hold to the end, gold leaves at its stop): 80% of them above the line = that size would have been seen; fewer = gold cannot rule it out.
    The cost to read is the smallest one listed that is not below the cost of gold in units of risk, measured without looking at a direction before the freeze; the r to read is the largest one listed that is not above r of gold, measured the same way. A cost above .12 or an r below .4 = cannot be ruled out. The trees of row 051 are shown, they decide nothing"""
    G = {}; wide, lean = {100: (10, .26), 200: (17, .18)}[len(none)]      # 200 = the first 100 and 100 more, judged together, only when no cause was found for a failing A (K-04)
    for r in rows:
        if (r["kind"], r["seed"]) in G: return 2, "no verdict: a world is there twice"
        G[r["kind"], r["seed"]] = r
    need = [("none", s) for s in none] + [(k, s) for k in kinds if k != "none" for s in seeds]; lost = [x for x in need if x not in G]
    if lost or len(G) != len(need): return 2, f"no verdict: missing {len(lost)} {lost[:3]} · not asked for {len(G) - len(need) + len(lost)}"
    if sorted(ways) != sorted(f"{s} {k}" for s in seeds for k in {v[0] for v in kinds.values() if v[0]}) or not all(math.isfinite(v) for v in ways.values()): return 2, "no verdict: the share of fewer conditions is missing"
    N = [G["none", s] for s in none]; text = []; val = lambda R, m: [r[m]["t"] for r in R]
    if not all(math.isfinite(x) for r in G.values() for m in models for x in (r[m]["t"], r[m]["mean"])): return 2, "no verdict: a number is missing"
    for m in models: v = val(N, m); text.append(f"none {m}: |t| > 1.96 in {sum(abs(x) > 1.96 for x in v)} of {len(none)} · above the line {sum(abs(x) > LINE for x in v)} · t {min(v):+.2f} to {max(v):+.2f} · mean t {np.mean(v):+.2f}")
    a = sum(abs(x) > 1.96 for x in val(N, models[0])) <= wide and not any(abs(x) > LINE for x in val(N, models[0])) and abs(np.mean(val(N, models[0]))) <= lean; hit = {}
    for k in kinds:
        if k == "none": continue
        R = [G[k, s] for s in seeds]
        for m in models: hit[k, m] = sum(x > LINE for x in val(R, m)); sh = [[r[m]["share"][i] for r in R if r[m]["share"][i] is not None] for i in range(3)]; text.append(f"{k} {m}: above the line {hit[k, m]} of 20 · median t {np.median(val(R, m)):+.2f} · share caught 2013, 2014, 2015-20: " + ", ".join(f"{np.mean(x):.2f}" if x else "-" for x in sh))
        clean = [r[models[0]] for r in R if ways[f"{r['seed']} {kinds[k][0]}"] < MIXED]; net = {h: {c: sum(after(x, c, h) > LINE for x in clean) for c in costs} for h in HELD}; text.append(f"   clean worlds {len(clean)}; above the line after cost: " + ", ".join(f"{c:.2f}: {v}" for c, v in net[1.].items()))
        text += [f"   beside 'not found' on gold, held {h:.1f}, by cost: " + ("cannot say, too few clean worlds" if len(clean) < FEW else ", ".join(f"{c:.2f} {'would have been seen' if v >= .8 * len(clean) else 'cannot be ruled out'}" for c, v in net[h].items())) for h in HELD]
    b = hit[main, models[0]] >= 16; text.append(f"A {'pass' if a else 'FAIL'} · B {'pass' if b else 'FAIL'}"); text.append(name + " WORLDS " + ("PASS" if a and b else "FAIL")); return int(not (a and b)), "\n".join(text)


def load(folder): return [json.loads(l) for f in sorted(glob.glob(os.path.join(folder, "*.jsonl"))) for l in open(f, encoding="utf-8")]


def selftest():
    bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n), None if c else bad.append(n)); one = lambda t: dict(t=t, mean=9., n=100, share=[.5, .5, .5])
    W = {f"{s} {k}": 0. for s in PLANT for k in (2, 3)}; judge_ = lambda r, w=W: judge(r, w)
    def book(wide=5, over=0, big=20, small=20): return [dict(seed=s, kind="none", c4=one(5. if i < over else -2.5 if i < wide else .13), r51=one(9.)) for i, s in enumerate(NONE)] + [dict(seed=s, kind=k, c4=one(9. if i < (big if k == "k2_.30" else small) else 1.), r51=one(0.)) for k in KINDS if k != "none" for i, s in enumerate(PLANT)]
    for n, r, want in (("all good", book(), 0), ("10 wide", book(10), 0), ("11 wide, all on the lower side", book(11), 1), ("one over the line", book(1, 1), 1), ("large case in 16", book(big=16), 0), ("large case in 15", book(big=15), 1), ("small sizes unseen do not decide", book(small=0), 0), ("one world missing", book()[:-1], 2), ("one twice", book() + book()[:1], 2), ("one more than asked", book() + [dict(book()[0], seed=5)], 2), ("a number is nan", book()[:-1] + [dict(book()[-1], c4=one(float("nan")))], 2)): c, x = judge_(r); ok(f"judge: {n} -> {want}", c == want)
    ok("judge: words of a size seen in 15", "k3_.15 c4: above the line 15" in judge_(book(small=15))[1] and judge_(book(small=15))[1].count("cannot be ruled out") == 3 * len(COSTS) * len(HELD))
    line = lambda x, k, h=1.: x.split(k + " c4")[1].split("\n")[3 + HELD.index(h)] if k + " c4" in x else ""; cut = [dict(r, c4=dict(r["c4"], t=5.7, mean=.163)) if r["kind"] == "k2_.15" else r for r in book()]; ok("cost .02: seen when held to the end (5.00), not when the stop leaves .7 of the time (3.93)", "0.02 would" in line(judge_(cut)[1], "k2_.15") and "0.02 cannot" in line(judge_(cut)[1], "k2_.15", .7) and "held 0.7" in line(judge_(cut)[1], "k2_.15", .7)); ok("cost counts more when held for less: r .8, mean .5, t 6.2, cost .08", "0.08 cannot" in line(judge_([dict(r, c4=dict(r["c4"], t=6.2, mean=.5)) if r["kind"] == "k2_.15" else r for r in book()])[1], "k2_.15", .8) and "0.05 would" in line(judge_([dict(r, c4=dict(r["c4"], t=6.2, mean=.5)) if r["kind"] == "k2_.15" else r for r in book()])[1], "k2_.15", .8)); x = line(judge_(cut)[1], "k2_.15"); ok("seen before cost, not after .04", "0.00 would have been seen" in x and "0.02 would have been seen" in x and "0.04 cannot be ruled out" in x and "0.12 cannot be ruled out" in x)
    neg = [dict(r, c4=dict(r["c4"], t=5.7, mean=-.1)) if r["kind"] == "k2_.15" else r for r in book()]; ok("a mean below zero is never seen", line(judge_(neg)[1], "k2_.15").count("cannot be ruled out") == len(COSTS))
    mix = {f"{s} {k}": .2 if k == 3 and s < 1007 else 0. for s in PLANT for k in (2, 3)}; part = [dict(r, c4=one(1.)) if r["kind"] == "k3_.15" and r["seed"] >= 1017 else r for r in book()]; x = judge(part, mix)[1]; ok("13 clean worlds, 10 seen: not enough, though 17 of all 20", "clean worlds 13; above the line after cost: 0.00: 10" in x and "0.00 cannot be ruled out" in line(x, "k3_.15") and "0.00 would" in line(judge_(part)[1], "k3_.15"))
    most = [dict(r, c4=one(1.)) if r["kind"] == "k3_.15" and r["seed"] >= 1018 else r for r in book()]; ok("13 clean worlds, 11 seen: enough", "0.00 would" in line(judge(most, mix)[1], "k3_.15"))
    ok("too few clean worlds: cannot say", "cannot say" in line(judge(book(), {k: .15 if k.endswith("3") and int(k[:4]) < 1011 else 0. for k in W})[1], "k3_.30")); ok("no list of ways: no verdict", judge(book(), {})[0] == 2); ok("every t moved by .3: A fails", judge_([dict(r, c4=one(.27 if r["seed"] % 2 else .33)) if r["kind"] == "none" else r for r in book()])[0] == 1)
    g = np.random.default_rng(1); X = g.normal(0, 1, (4000, 18)); y = g.normal(0, 1, 4000); X[5, :] = np.nan; z, w = plant(3, X, y, 3, .3); c = np.random.default_rng([3, 3]).choice(18, 3, replace=False); by = np.array([0. if i == 5 else float(np.prod([1 if X[i, j] >= np.nanmedian(X[:, j]) else -1 for j in c])) for i in range(4000)]); k = np.arange(4000) != 5; by[k] -= by[k].mean(); ok("the way is the sign of the three columns together, without a lean", np.allclose(w, by) and np.allclose(z, y + .3 * by) and abs(w[k].mean()) < 1e-12)
    Y = X.copy(); c2 = columns(3, 2); Y[:, c2[1]] = Y[:, c2[0]] + g.normal(0, .3, 4000); ok("fewer conditions: nothing for columns on their own, much when one holds the other", fewer(3, X, 3) < .01 and fewer(3, X, 2) < .01); Z2 = X.copy(); c3 = columns(3, 3); Z2[:, c3[1]] = Z2[:, c3[0]] + g.normal(0, .3, 4000); ok("three conditions of which two are nearly one", fewer(3, Z2, 3) > .5); Z3 = X.copy(); Z3[:, c3[2]] = np.where(g.random(4000) < .1, -g.integers(1, 4, 4000), 0.); ok("three conditions of which one nearly always holds", fewer(3, Z3, 3) > .5)
    B = X.copy(); two = columns(3, 1)[0]; B[:, two] = np.where(g.random(4000) < .6, -1., 1.); z, w = plant(3, B, y, 1, .3); ok("a column of -1 and 1 with more -1 is planted by its own sign", np.allclose(w, B[:, two] - B[:, two].mean()) and np.std(w) > .9); B[:1000, two] = 0.; w = plant(3, B, y, 1, .3)[1]; ok("three values: nothing is planted where the column is 0", not w[:1000].any() and abs(w[1000:].mean()) < 1e-12 and np.std(w[1000:]) > .9)
    def stops(v):
        B[:, two] = v
        try: plant(3, B, y, 1, .3)
        except ValueError: return True
        return False
    ok("a column with one value stops the program, 5% on one side too, 15% does not", stops(1.) and stops(0.) and stops(np.where(np.arange(4000) < 200, -1., 1.)) and not stops(np.where(np.arange(4000) < 600, -1., 1.)))
    ok("one column alone says nothing", max(abs(np.corrcoef(np.sign(X[k, j]), w[k])[0, 1]) for j in c) < .06)
    q = np.repeat(np.arange(15800, 15900), 3) * 1440 + np.tile([360, 420, 480], 100); s = np.ones(300, int); s[::3] = 0; y = g.normal(.2, 1, 300); r = read(q, s, y, np.full(300, .5), .1); v = np.array([y[i + 1] + y[i + 2] for i in range(0, 300, 3)]); ok("t is by day, not by decision", abs(r["t"] - v.mean() / v.std(ddof=1) * 10) < 1e-9 and r["n"] == 200 and r["share"] == [.5, None, None]); r = read(q[::-1], s[::-1], y[::-1], np.full(300, .5), .1, True); v = y[1::3]; ok("first trade of the day only, whatever the order of the rows", r["n"] == 100 and abs(r["t"] - v.mean() / v.std(ddof=1) * 10) < 1e-9 and abs(r["mean"] - v.mean()) < 1e-12)
    r = world(7, ["none", "k2_.30"]); r2 = world(7, ["none"]); ok("a world made again is the same", r[0] == r2[0]); ok("the planted world differs and is caught", r[1]["c4"]["share"][2] > .5 and r[1]["c4"]["t"] > r[0]["c4"]["t"] + 3); print("   ", r[1])
    print("WORLDS C4", "PASS" if not bad else "FAIL " + str(bad)); return int(bool(bad))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]: sys.exit(selftest())
    if a[0] in ("judge", "judge_first"): c, x = judge(load(a[1]), json.load(open(os.path.join(a[1], "ways.json"), encoding="utf-8")), models=("c4", "r51") if a[0] == "judge" else ("c4_first", "r51_first")); print(x); sys.exit(c)
    if a[0] == "ways":      # only the columns of every world: no model, no result
        W = {}
        for s in PLANT: t, P, V, X0 = fake(seed=s, first=15340, n=3288); d = L.Data(t, P, V, X0); q, X, e, y = L.base54(d); W.update({f"{s} {k}": fewer(s, np.c_[X, q // 60 % 24], k) for k in (2, 3)})
        json.dump(W, open(a[1], "w", encoding="utf-8"), indent=0); print(len(W), {k: round(v, 2) for k, v in W.items() if v >= MIXED}); sys.exit(0)
    for s in range(int(a[1]), int(a[2])):
        if os.path.exists("stop_worlds"): print("stopped by file"); sys.exit(3)
        b = time.time(); r = world(s, list(KINDS) if s in PLANT else ["none"])
        with open(a[3], "a", encoding="utf-8") as f: f.writelines(json.dumps(x) + "\n" for x in r)
        print("world", s, len(r), f"{time.time() - b:.0f} s", flush=True)      # no result is printed: the files are read once, by judge
    print("DONE")
