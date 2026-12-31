"""r33_mean.py: does row 033 miss planted trends because ridge1 drops the average result of the training trades? (finding MA-186, MA-189) · made-up prices only, decides nothing about gold
usage (inside r29/):  r33_mean.py run <first> <last> <window> <k> <out.jsonl>   |   r33_mean.py judge <folder>
as_is = the code of GA-1 · fixed = the same with the average of the training results added back to the score, in row 033 only
rules written before the first run (1 Jan 2027):
  cause confirmed  = at window 60, k .6 the fixed version finds the trend in at least 16 of worlds 100-119, and in the no-trend worlds 100-119 in at most 1
  bias in no-trend worlds (seeds 200-399, not used before) = mean of the world means / its error, 3 or more either way = look for a use of the future before gold is opened"""
import collections, glob, json, os, sys
import numpy as np
sys.path.insert(0, os.getcwd())
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__))); import learnable as Q, learn as L
from sig_more import events
KEEP = L.ridge1


def fixed(X, y):
    f = KEEP(X, y); return lambda tr, te, Y: f(tr, te, Y) + y[tr].mean()


def one(seed, window, k):
    t, P, V = Q.world(seed, window, k); d = L.Data(t, P, V, jobs=np.arange(15310, 16300, 30) * L.DAY + 930); out = dict(seed=seed, window=window, k=k, code=Q.CODE)
    x = np.array([e[:2] for e in events(d.t, d.P)["ทะลุ"]]); side = x[np.argsort(x[:, 0], kind="stable")][:, 1]
    for name, f in (("as_is", KEEP), ("fixed", fixed)):
        L.ridge1 = f; q, s = L.r33(d)[("", 60)]; L.ridge1 = KEEP; go = s != 0; out[name] = Q.measure(d, q, s, 60, 1.); out[name + "_with"] = float((np.sign(s[go]) == side[go]).mean())
    out["break"] = Q.measure(d, q, np.where(go, side, 0), 60, 1.); return out


def judge(folder):
    W = collections.defaultdict(dict)
    for f in sorted(glob.glob(os.path.join(folder, "*.jsonl"))):
        for r in map(json.loads, open(f, encoding="utf-8")): assert r["seed"] not in W[r["window"], r["k"]]; W[r["window"], r["k"]][r["seed"]] = r
    assert len({r["code"] for x in W.values() for r in x.values()}) == 1; hit = lambda x: x[1] > 3 * x[2]
    print("| window | k | worlds | version | found | mean | trades that follow the break |\n|---|---|---|---|---|---|---|")
    for c in sorted(W):
        for part, X in (("100-119", [r for s, r in W[c].items() if s < 120]), ("200-399", [r for s, r in W[c].items() if s >= 200])):
            for n in ("as_is", "fixed", "break") if X else ():
                m = np.array([r[n][1] for r in X]); se = m.std(ddof=1) / len(m) ** .5; print(f"| {c[0]} | {c[1]} | {part} ({len(X)}) | {n} | {sum(hit(r[n]) for r in X)} | {m.mean():+.4f} (t {m.mean() / se:+.2f}) | {np.mean([r.get(n + '_with', 1.) for r in X]):.0%} |")


if __name__ == "__main__":
    if sys.argv[1] == "judge": judge(sys.argv[2])
    else:
        for s in range(int(sys.argv[2]), int(sys.argv[3])): open(sys.argv[6], "a", encoding="utf-8").write(json.dumps(one(s, int(sys.argv[4]), float(sys.argv[5]))) + "\n")
