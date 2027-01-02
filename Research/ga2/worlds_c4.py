"""worlds_c4.py run <first> <last> <out.jsonl> | judge <folder> | --selftest : C4 (several conditions together) on made-up prices of 2012-2020, before the freeze of GA-2. Not gold
Every world: random prices, the 18 real columns of row 051 on them, and the result to 16:50 New York of those prices. none = nothing added · k2, k3 = the sign of two or three columns together moves the result by .15 or .30 of its risk, before cost
Every world is also given to the trees of row 051 as GA-1 has them (1,000 rows in a leaf, a fifth of the columns in a tree), so that the two can be compared on the same prices
Criteria, written before any world of this file was read (ga2_plan.md, C4): see judge(). A missing or double world = no verdict"""
import glob, json, math, os, sys, time
import numpy as np
import taught as T
import learn as L, in2_combo as I
from sig_bars import fake
LINE, NONE, PLANT = 4.60, range(1000, 1100), range(1000, 1020)      # line of GA-2 for 11,574 tests, two-sided (audit_math_21, 6.571)
KINDS = {"none": (0, 0.), "k2_.15": (2, .15), "k2_.30": (2, .30), "k3_.15": (3, .15), "k3_.30": (3, .30)}


def plant(seed, X, y, k, size):
    """-> result with the way added, the way itself (-1 to 1, mean 0). The columns are drawn from the seed; cut at the middle value of each column"""
    if not k: return y, np.zeros(len(y))
    c = np.random.default_rng([seed, k]).choice(X.shape[1], k, replace=False); S = np.sign(X[:, c] - np.nanmedian(X[:, c], 0)); S[S == 0] = 1; w = S.prod(1); ok = np.isfinite(w); w = np.where(ok, w - w[ok].mean(), 0.); return np.clip(y + size * w, -5, 5), w


def read(q, s, y, way, size):
    """-> t by day over the sides taken, mean result of one decision, decisions, and the share of the planted way that was caught in 2013, 2014 and 2015-2020"""
    m = (s != 0) & np.isfinite(y); day = (q - 1) // 1440; yr = L.year(q - 1); u, f = np.unique(day[m], return_inverse=True); v = np.bincount(f, (s * y)[m]); t = v.mean() / v.std(ddof=1) * len(u) ** .5
    share = lambda a, b: float((s * way)[m & (yr >= a) & (yr <= b)].mean()) if size and (m & (yr >= a) & (yr <= b)).any() else None; return dict(t=float(t), mean=float((s * y)[m].mean()), n=int(m.sum()), share=[share(2013, 2013), share(2014, 2014), share(2015, 2020)])


def world(seed, kinds):
    t, P, V, X0 = fake(seed=seed, first=15340, n=3288); d = L.Data(t, P, V, X0); keep = L.base54; q, X, e, y = keep(d); H = np.c_[X, q // 60 % 24]; out = []
    try:
        for name in kinds:
            k, size = KINDS[name]; yy, way = plant(seed, H, y, k, size); L.base54 = lambda d: (q, X, e, yy)
            a = T.several(d)[1]; q5, s5 = L.r51(d)[("", "END")]; out.append(dict(seed=seed, kind=name, c4=read(q, a, yy, way, size), r51=read(q5, L.pick(q5, s5, .1), yy, way, size)))
    finally: L.base54 = keep
    return out


def judge(rows):
    """A  none: |t| > 1.96 in at most 10 of 100 worlds (a correct program has 11 or more in 1.1% of cases) and |t| > 4.60 in none
    B  the tool works: k2_.30 above the line in at least 16 of 20
    A and B -> C4 may be frozen. A fails = the way of reading finds what is not there: find the cause before gold. B fails = C4 cannot see even the large case: it is not opened with these settings
    The other three sizes decide only the words beside 'not found' on gold: 16 or more of 20 = that size would have been seen; fewer = gold cannot rule it out. The trees of row 051 are shown, they decide nothing"""
    G = {}
    for r in rows:
        if (r["kind"], r["seed"]) in G: return 2, "no verdict: a world is there twice"
        G[r["kind"], r["seed"]] = r
    need = [("none", s) for s in NONE] + [(k, s) for k in KINDS if k != "none" for s in PLANT]; lost = [x for x in need if x not in G]
    if lost or len(G) != len(need): return 2, f"no verdict: missing {len(lost)} {lost[:3]} · not asked for {len(G) - len(need) + len(lost)}"
    N = [G["none", s] for s in NONE]; text = []; val = lambda R, m: [r[m]["t"] for r in R]
    if not all(math.isfinite(x) for r in G.values() for m in ("c4", "r51") for x in (r[m]["t"], r[m]["mean"])): return 2, "no verdict: a number is missing"
    for m in ("c4", "r51"): v = val(N, m); text.append(f"none {m}: |t| > 1.96 in {sum(abs(x) > 1.96 for x in v)} of 100 · above the line {sum(abs(x) > LINE for x in v)} · t {min(v):+.2f} to {max(v):+.2f} · mean t {np.mean(v):+.2f}")
    a = sum(abs(x) > 1.96 for x in val(N, "c4")) <= 10 and not any(abs(x) > LINE for x in val(N, "c4")); hit = {}
    for k in KINDS:
        if k == "none": continue
        R = [G[k, s] for s in PLANT]
        for m in ("c4", "r51"): hit[k, m] = sum(x > LINE for x in val(R, m)); sh = [[r[m]["share"][i] for r in R if r[m]["share"][i] is not None] for i in range(3)]; text.append(f"{k} {m}: above the line {hit[k, m]} of 20 · median t {np.median(val(R, m)):+.2f} · share caught 2013, 2014, 2015-20: " + ", ".join(f"{np.mean(x):.2f}" if x else "-" for x in sh))
        text.append(f"   beside 'not found' on gold: this size {'would have been seen' if hit[k, 'c4'] >= 16 else 'cannot be ruled out'}")
    b = hit["k2_.30", "c4"] >= 16; text.append(f"A {'pass' if a else 'FAIL'} · B {'pass' if b else 'FAIL'}"); text.append("C4 WORLDS " + ("PASS" if a and b else "FAIL")); return int(not (a and b)), "\n".join(text)


def load(folder): return [json.loads(l) for f in sorted(glob.glob(os.path.join(folder, "*.jsonl"))) for l in open(f, encoding="utf-8")]


def selftest():
    bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n), None if c else bad.append(n)); one = lambda t: dict(t=t, mean=.1, n=100, share=[.5, .5, .5])
    def book(wide=5, over=0, big=20, small=20): return [dict(seed=s, kind="none", c4=one(5. if i < over else -2.5 if i < wide else .3), r51=one(9.)) for i, s in enumerate(NONE)] + [dict(seed=s, kind=k, c4=one(6. if i < (big if k == "k2_.30" else small) else 1.), r51=one(0.)) for k in KINDS if k != "none" for i, s in enumerate(PLANT)]
    for n, r, want in (("all good", book(), 0), ("10 wide", book(10), 0), ("11 wide, all on the lower side", book(11), 1), ("one over the line", book(1, 1), 1), ("large case in 16", book(big=16), 0), ("large case in 15", book(big=15), 1), ("small sizes unseen do not decide", book(small=0), 0), ("one world missing", book()[:-1], 2), ("one twice", book() + book()[:1], 2), ("one more than asked", book() + [dict(book()[0], seed=5)], 2), ("a number is nan", book()[:-1] + [dict(book()[-1], c4=one(float("nan")))], 2)): c, x = judge(r); ok(f"judge: {n} -> {want}", c == want)
    ok("judge: words of a size seen in 15", "k3_.15 c4: above the line 15" in judge(book(small=15))[1] and judge(book(small=15))[1].count("cannot be ruled out") == 3)
    g = np.random.default_rng(1); X = g.normal(0, 1, (4000, 18)); y = g.normal(0, 1, 4000); X[5, :] = np.nan; z, w = plant(3, X, y, 3, .3); c = np.random.default_rng([3, 3]).choice(18, 3, replace=False); by = np.array([0. if i == 5 else float(np.prod([1 if X[i, j] >= np.nanmedian(X[:, j]) else -1 for j in c])) for i in range(4000)]); k = np.arange(4000) != 5; by[k] -= by[k].mean(); ok("the way is the sign of the three columns together, without a lean", np.allclose(w, by) and np.allclose(z, y + .3 * by) and abs(w[k].mean()) < 1e-12)
    ok("one column alone says nothing", max(abs(np.corrcoef(np.sign(X[k, j]), w[k])[0, 1]) for j in c) < .06)
    q = np.repeat(np.arange(15800, 15900), 3) * 1440 + np.tile([360, 420, 480], 100); s = np.ones(300, int); s[::3] = 0; y = g.normal(.2, 1, 300); r = read(q, s, y, np.full(300, .5), .1); v = np.array([y[i + 1] + y[i + 2] for i in range(0, 300, 3)]); ok("t is by day, not by decision", abs(r["t"] - v.mean() / v.std(ddof=1) * 10) < 1e-9 and r["n"] == 200 and r["share"] == [.5, None, None])
    r = world(7, ["none", "k2_.30"]); r2 = world(7, ["none"]); ok("a world made again is the same", r[0] == r2[0]); ok("the planted world differs and is caught", r[1]["c4"]["share"][2] > .5 and r[1]["c4"]["t"] > r[0]["c4"]["t"] + 3); print("   ", r[1])
    print("WORLDS C4", "PASS" if not bad else "FAIL " + str(bad)); return int(bool(bad))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]: sys.exit(selftest())
    if a[0] == "judge": c, x = judge(load(a[1])); print(x); sys.exit(c)
    for s in range(int(a[1]), int(a[2])):
        if os.path.exists("stop_worlds"): print("stopped by file"); sys.exit(3)
        b = time.time(); r = world(s, list(KINDS) if s in PLANT else ["none"])
        with open(a[3], "a", encoding="utf-8") as f: f.writelines(json.dumps(x) + "\n" for x in r)
        print("world", s, len(r), f"{time.time() - b:.0f} s", flush=True)      # no result is printed: the files are read once, by judge
    print("DONE")
