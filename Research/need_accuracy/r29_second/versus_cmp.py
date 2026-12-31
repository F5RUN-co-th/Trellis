"""S - B: main code (hold.versus) against the independent versus_s.py, on the main code's own trades. Synthetic prices only.
usage (from the r29 folder): versus_cmp.py <in.pkl> <b.pkl> <s.pkl> <independent out.pkl> · exit 1 when any value differs
Every fixture is also run with S and B exchanged and with a shifted S, so that all three answers appear."""
import os, sys, pickle, subprocess, tempfile
import numpy as np
sys.path[:0] = [os.getcwd()]
import hold as HO
Z, B, S = (pickle.load(open(p, "rb")) for p in sys.argv[1:4]); day = np.asarray(Z["t"]) // 1440; bad = 0; said = set()
here = os.path.dirname(os.path.abspath(__file__))
def move(L, d): return [(*y[:4], y[4] + d, y[5] + d, *y[6:]) for y in L]
def own(b, s):
    with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(sys.argv[4]))) as D:
        p = [os.path.join(D, x) for x in ("b.pkl", "s.pkl", "o.pkl")]; pickle.dump({"system": b}, open(p[0], "wb")); pickle.dump({"system": s}, open(p[1], "wb"))
        subprocess.run([sys.executable, "-B", os.path.join(here, "versus_s.py"), sys.argv[1], *p], check=True, stdout=subprocess.DEVNULL); return pickle.load(open(p[2], "rb"))
W = [k[0] for k in B["system"] if k[1] == "B"]
for name, f in (("as run", lambda s, b: (s, b)), ("exchanged", lambda s, b: (b, s)), ("S + $2", lambda s, b: (move(s, 2.), b)), ("S - $2", lambda s, b: (move(s, -2.), b)), ("first 40 trades", lambda s, b: (s[:40], b[:40]))):
    pair = {w: f(list(S["system"][w, "S", 0]), list(B["system"][w, "B"])) for w in W}; o = own({(w, "B"): b for w, (s, b) in pair.items()}, {(w, "S", 0): s for w, (s, b) in pair.items()})
    for w, (s, b) in pair.items():
        m = HO.versus(day, s, b, 6); x = o[w]; said.add(m["say"]); d = []
        if m["say"] != x["say"]: d.append(("say", m["say"], x["say"]))
        for q, u, v in [("find", m["find"], x["find"])] + [(k + " " + a, m[k][a], x[k][a]) for k in ("39", "28") for a in ("total", "days", "weeks", "wide", "lo", "hi")]:
            if not (u == v or abs(u - v) <= 1e-6 * max(1, abs(u))): d.append((q, u, v))
        bad += bool(d); print(name, w, "trades", len(s), len(b), "|", m["say"], "days", m["39"]["days"], "weeks", m["39"]["weeks"], "total", round(m["39"]["total"], 4), "wide", round(m["39"]["wide"], 4), "|", "SAME" if not d else f"DIFFERENT {d}")
print("answers seen", sorted(said)); print("COMPARE", "SAME" if not bad else f"DIFFERENT {bad}"); sys.exit(bool(bad))
