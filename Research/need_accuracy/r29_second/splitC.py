"""splitC.py <plant.json to write> <parts for M5> <5 data>   false_find.choose with the indicator formulas taken in groups, so that less memory is held. Run inside r29/.
The list that is sorted is the same list, so the chosen channels are the same; proven by running it on the old code and comparing with the old plant.json"""
import json, os, sys, time
sys.path.insert(0, os.getcwd())
import numpy as np
import false_find as F
R = F.R; dst, parts = sys.argv[1], int(sys.argv[2]); R.limit_memory(6); base = F.Base(sys.argv[3:8]); w = base.world(900000); X = {k: [] for k in F.KINDS}; f = R.Fill(w); seen = 0; print("code", F.START, flush=True)


def take(C, part):
    for c in C:
        if c.get("report") or c["kind"] not in X: continue
        row, i, *_, x, st = f(c)[0][1]; q, free, _ = R.clockwork(w, c, row, i, x, st); k = R.single(q, free); days = len(np.unique(w.desk.day[i[k]]))
        if days >= 30: X[c["kind"]].append((len(k), c["name"], c["row"], part))


with F.only("O"): take(R.cells(w), "O")
for tf in R.sig_in1.Q.TFS:
    names = [x[0] for x in F.SIGNALS[3](w.t, w.P, w.V, (tf,))]
    for g in np.array_split(np.array(names, object), parts if tf == 5 else (parts + 2) // 3 if tf == 15 else 1):
        a = time.time()
        with F.only("I", tf=tf): C = R.cells(w, names=set(g.tolist())); seen += F.COUNTS(C)["I"]; take(C, "I")
        del C; print(f"M{tf} {time.time() - a:.0f}s", next(x.strip() for x in open("/proc/self/status") if x.startswith("VmHWM")), flush=True)
assert seen == F.FULL["I"], (seen, F.FULL["I"]); out = {}
for k, y in X.items():
    n, name, row, part = sorted(y)[len(y) // 2]; signal = name.split(" · ")[1] if part == "I" else None; out[k] = dict(row=row, name=name, pool=part, signal=signal, tf=int(signal.rsplit(" M", 1)[1]) if signal else None, trades=n, among=len(y))
json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(json.dumps(out, ensure_ascii=False, indent=1))
