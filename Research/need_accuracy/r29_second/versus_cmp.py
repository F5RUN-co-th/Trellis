"""S - B: main code (hold.versus) against the independent versus_s.py, on the main code's own trades. Synthetic prices only.
usage (from the r29 folder): versus_cmp.py <in.pkl> <b.pkl> <s.pkl> <independent out.pkl> · exit 1 when any value differs
Every fixture is also run with S and B exchanged and with a shifted S, so that all three answers appear.
Then made trades over six whole years (2015-2020), where the answers must come from both programs as stated: S better, S worse, too little to say,
29 and 30 days that differ, the week wider than the day and the day wider than the week. versus_cmp.py six <scratch file> runs only these, without fixtures."""
import os, sys, pickle, subprocess, tempfile
import numpy as np
sys.path[:0] = [os.getcwd()]
import hold as HO
bad = 0; said = set(); ONLY = sys.argv[1] == "six"
if not ONLY: Z, B, S = (pickle.load(open(p, "rb")) for p in sys.argv[1:4]); day = np.asarray(Z["t"]) // 1440
here = os.path.dirname(os.path.abspath(__file__))
def move(L, d): return [(*y[:4], y[4] + d, y[5] + d, *y[6:]) for y in L]
def own(b, s, src=sys.argv[1]):
    with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(sys.argv[2 if ONLY else 4]))) as D:
        p = [os.path.join(D, x) for x in ("b.pkl", "s.pkl", "o.pkl")]; pickle.dump({"system": b}, open(p[0], "wb")); pickle.dump({"system": s}, open(p[1], "wb"))
        subprocess.run([sys.executable, "-B", os.path.join(here, "versus_s.py"), src, *p], check=True, stdout=subprocess.DEVNULL); return pickle.load(open(p[2], "rb"))
def same(name, w, day, s, b, x):
    """both programs on the same trades; returns (answer, 1 if any value differs, the main program's numbers)"""
    m = HO.versus(day, s, b, 6); said.add(m["say"]); d = []
    if m["say"] != x["say"]: d.append(("say", m["say"], x["say"]))
    for q, u, v in [("find", m["find"], x["find"])] + [(k + " " + a, m[k][a], x[k][a]) for k in ("39", "28") for a in ("total", "days", "weeks", "wide", "lo", "hi")]:
        if not (u == v or abs(u - v) <= 1e-6 * max(1, abs(u))): d.append((q, u, v))
    print(name, w, "trades", len(s), len(b), "|", m["say"], "days", m["39"]["days"], "weeks", m["39"]["weeks"], "total", round(m["39"]["total"], 4), "wide", round(m["39"]["wide"], 4), "|", "SAME" if not d else f"DIFFERENT {d}")
    return m["say"], int(bool(d)), m
if not ONLY:
    W = [k[0] for k in B["system"] if k[1] == "B"]
    for name, f in (("as run", lambda s, b: (s, b)), ("exchanged", lambda s, b: (b, s)), ("S + $2", lambda s, b: (move(s, 2.), b)), ("S - $2", lambda s, b: (move(s, -2.), b)), ("first 40 trades", lambda s, b: (s[:40], b[:40]))):
        pair = {w: f(list(S["system"][w, "S", 0]), list(B["system"][w, "B"])) for w in W}; o = own({(w, "B"): b for w, (s, b) in pair.items()}, {(w, "S", 0): s for w, (s, b) in pair.items()})
        for w, (s, b) in pair.items():
            bad += same(name, w, day, s, b, o[w])[1]
# six whole years, one bar a day, trades of B and S that close on it · "week wider" closes trades on Sundays too, which belong to the week that began on Monday
D0 = int(np.datetime64("2015-01-01").astype(int)); D1 = int(np.datetime64("2021-01-01").astype(int)); T = np.arange(D0, D1) * 1440 + 720; g = np.random.default_rng(61); week = (T // 1440 + 3) // 7; wd = (T // 1440 + 3) % 7
def made(diff):
    """diff = $ of S - B on each day (0 = both the same) -> trades of S and B; the two costs differ by $.11 a trade in both systems"""
    at = np.flatnonzero(diff != 0); base = g.normal(0, 3, len(at)); f = lambda x: [(max(int(i) - 1, 0), int(i), 1, 0., float(v), float(v) + .11, 0, 0.) for i, v in zip(at, x)]; return f(base + diff[at]), f(base)
work = wd < 5; few = np.zeros((2, len(T))); one = np.flatnonzero(wd == 2)
for row, n in zip(few, (29, 30)): row[one[np.linspace(0, len(one) - 1, n).astype(int)]] = 5.
noise = np.where(work, g.normal(0, 2, len(T)), 0); by_week = g.normal(0, 2, week.max() - week.min() + 1)[week - week.min()]; turn = np.where(work & (wd < 4), 3. * (-1.) ** wd, 0) + noise * .01
want = [("better", noise + 1. * work, "ช่วยจริง"), ("worse", noise - 1. * work, "ไม่ช่วย"), ("no difference", noise, "บอกไม่ได้"), ("29 days", few[0], "บอกไม่ได้"), ("30 days", few[1], "ช่วยจริง"), ("week wider", by_week, None), ("day wider", turn, None)]
TD = HO.TD; share = HO.SHARE / HO.CLAIMS
for name, diff, answer in want:
    s, b = made(diff); src = os.path.join(os.path.dirname(os.path.abspath(sys.argv[2 if ONLY else 4])), f"six_{os.getpid()}.pkl"); pickle.dump({"t": T}, open(src, "wb"))
    try: x = own({("six", "B"): b}, {("six", "S", 0): s}, src)["six"]
    finally: os.remove(src)
    say, wrong, m = same("six years: " + name, "six", T // 1440, s, b, x); half = []
    for unit in (T // 1440, week): q = np.bincount(unit - unit.min(), diff); q = q[np.abs(q) > 1e-6]; n = len(q); half.append(np.sqrt((q * q).sum() * n / (n - 1)) * TD.ppf(1 - share / 2, n - 1))
    ok = (answer is None or say == answer) and (name != "week wider" or half[1] > half[0] and abs(m["39"]["wide"] * 6 - half[1]) < 1e-6) and (name != "day wider" or half[0] > half[1] and abs(m["39"]["wide"] * 6 - half[0]) < 1e-6) and (name not in ("29 days", "30 days") or m["39"]["days"] == int(name[:2])) and abs(m["39"]["total"] * 6 - diff.sum()) < 1e-6
    bad += wrong or not ok; print("   ", name, "answer as stated" if ok else f"NOT AS STATED: {say} {half}")
print("answers seen", sorted(said)); print("COMPARE", "SAME" if not bad else f"DIFFERENT {bad}"); sys.exit(bool(bad))
