"""worlds_c2.py run <first> <last> <out.jsonl> | judge <folder> | --selftest : C2 (turning points of several sizes, a straight line on eight features) on made-up prices of 2012-2020, before the freeze of GA-2. Not gold
Planted: k1 = the sign of one feature moves the result by .15 or .30 of its risk, before cost; k2 = the sign of two features together, which a straight line is not built to see (shown, and it decides the words beside 'not found')
Both holding times of the cell, each read on its own by worlds_c4.judge. A (100 worlds without an effect) decides at both. B (k1_.30 above the line in 16 of 20) decides at 60 minutes only, where it says that the program works: to 16:50 all 14 decisions of a day end together, one world made for the self-test had t 4.9, and a criterion that shuts the cell for that would shut out gold for a limit of the tool. There it decides only the words. Criteria written before any world of this file was read. C3 is the same program on waves of ticks: its features are not tested here"""
import glob, json, os, sys, time
import numpy as np
import signals as S, taught as T, worlds_c4 as W
import learn as L
from sig_bars import fake
NONE, PLANT, HOLDS = range(2000, 2100), range(2000, 2020), (60, "close")
KINDS = {"none": (0, 0.), "k1_.15": (1, .15), "k1_.30": (1, .30), "k2_.15": (2, .15), "k2_.30": (2, .30)}


class Same:
    """the prices of a world with another result: everything but the label comes from the world"""
    def __init__(self, d, y, z): self.d, self.y, self.z = d, y, z
    def __getattr__(self, n): return getattr(self.d, n)
    def label(self, q, h): return self.y, self.z


def world(seed, kinds):
    t, P, V, X0 = fake(seed=seed, first=15340, n=3288); d = L.Data(t, P, V, X0); q, X = S.waves(t, P); q, X = np.asarray(q), np.asarray(X, float); out = []
    for hold in HOLDS:
        y, z = T.to_close(d, q) if hold == "close" else d.label(q, hold)
        for name in kinds:
            k, size = KINDS[name]; yy, way = W.plant(seed, X, y, k, size); s = T.lines(Same(d, yy, z), q, X, 60)      # lines asks for the label only; the end of each trade is the real one of this holding time
            out.append(dict(seed=seed, kind=name, hold=str(hold), fewer=W.fewer(seed, X, k) if k else 0., c2=W.read(q, s, yy, way, size)))
    return out


def judge(rows):
    worst, text = 0, []
    for h in HOLDS:
        R = [r for r in rows if r["hold"] == str(h)]; c, x = W.judge(R, {f"{r['seed']} {KINDS[r['kind']][0]}": r["fewer"] for r in R if r["kind"] != "none"}, KINDS, "k1_.30", ("c2",), NONE, PLANT, "C2"); c = int("A FAIL" in x) if h == "close" and c == 1 else c; worst = max(worst, c); text.append(f"== hold {h}" + (" (B is shown, it does not decide here)" if h == "close" else "") + f"\n{x}")
    return worst, "\n".join(text)


def selftest():
    bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n), None if c else bad.append(n)); one = lambda t: dict(t=t, mean=9., n=100, share=[.5, .5, .5])
    def book(big=20, wide=5, hold=None): return [dict(seed=s, hold=str(h), fewer=0., kind=k, c2=one((-2.5 if i < (wide if h == hold else 5) else .13) if k == "none" else 9. if k != "k1_.30" or h != hold or i < big else 1.)) for h in HOLDS for k in KINDS for i, s in enumerate(NONE if k == "none" else PLANT)]
    for n, r, want in (("all good", book(), 0), ("60 minutes: large case in 15", book(15, hold=60), 1), ("close: large case in 2 decides nothing", book(2, hold="close"), 0), ("60 minutes: 16", book(16, hold=60), 0), ("close: 11 wide", book(wide=11, hold="close"), 1), ("one missing", book()[:-1], 2), ("one twice", book() + book()[-1:], 2)): ok(f"judge: {n} -> {want}", judge(r)[0] == want)
    a = world(7, ["none", "k1_.30"]); b = world(7, ["none"]); ok("a world made again is the same", [r for r in a if r["kind"] == "none"] == b); g = {(r["hold"], r["kind"]): r["c2"] for r in a}
    for h in ("60", "close"): ok(f"planted and caught, {h}", g[h, "k1_.30"]["share"][2] > .5 and g[h, "k1_.30"]["t"] > g[h, "none"]["t"] + 3); print("   ", g[h, "k1_.30"])
    t, P, V, X0 = fake(seed=7, first=15340, n=3288); d = L.Data(t, P, V, X0); q, X = S.waves(t, P); q, X = np.asarray(q), np.asarray(X, float)
    for h in HOLDS: y, z = T.to_close(d, q) if h == "close" else d.label(q, h); ok(f"with the real result the sides are those of the cell, {h}", np.array_equal(T.lines(Same(d, y, z), q, X, 60), T.lines(d, q, X, h)))
    ok("eight features", X.shape[1] == 8); print("WORLDS C2", "PASS" if not bad else "FAIL " + str(bad)); return int(bool(bad))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]: sys.exit(selftest())
    if a[0] == "judge": c, x = judge(W.load(a[1])); print(x); sys.exit(c)
    for s in range(int(a[1]), int(a[2])):
        if os.path.exists("stop_worlds"): print("stopped by file"); sys.exit(3)
        b = time.time(); r = world(s, list(KINDS) if s in PLANT else ["none"])
        with open(a[3], "a", encoding="utf-8") as f: f.writelines(json.dumps(x) + "\n" for x in r)
        print("world", s, len(r), f"{time.time() - b:.0f} s", flush=True)
    print("DONE")
