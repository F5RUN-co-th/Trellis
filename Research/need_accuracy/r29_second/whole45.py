"""splitI.py run|raw|drop <first> <last> <out.jsonl> <parts for M5> <5 data paths>   run inside r29/ of the gate's code; this file stays outside the project.
false_find.null for the indicator set, with the formulas of each bar size taken in consecutive groups so that less memory is held. Nothing in the gate's files changes.
raw = also print sha256 of every raw number of the result table per bar size · drop = leave out one group on purpose, must stop"""
import sys, os, json, hashlib, time
sys.path.insert(0, os.getcwd())
import numpy as np
import false_find as F
R = F.R; mode, first, last, dst, parts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], int(sys.argv[5]); ORDER = {}; print("code", F.START, "runner", hashlib.sha256(open(__file__, "rb").read()).hexdigest()[:16], flush=True)
peak = lambda: next(int(x.split()[1]) // 1024 for x in open("/proc/self/status") if x.startswith("VmHWM"))


def null(base, seed, parts, raw=None, drop=False):
    w = base.world(seed); fill = R.Fill; shared = fill(w); n, out, seen = 0, dict(bad=[], loose=0, bound=0, by={}), []
    for tf in R.sig_in1.Q.TFS:
        if tf not in ORDER: ORDER[tf] = [x[0] for x in F.SIGNALS[3](w.t, w.P, w.V, (tf,))]                                  # order in which the gate meets the formulas
        names = ORDER[tf]; groups = [g.tolist() for g in np.array_split(np.array(names, object), max(1, parts if tf == 5 else (parts + 2) // 3 if tf == 15 else 1))]
        for k, g in enumerate(groups):
            if drop and tf == 5 and k == 1: continue
            a = time.time()
            with F.only("I", tf=tf):
                C = R.cells(w, names=set(g)); n += F.COUNTS(C)["I"]; seen += [c["name"] for c in C]; R.Fill = lambda w: shared
                try: rows = R.table(w, C)[0]
                finally: R.Fill = fill
            y = F.count(rows, {c["id"]: c["kind"] for c in C}); out["bad"] += y["bad"]; out["loose"] += y["loose"]; out["bound"] += y["bound"]
            for q, v in y["by"].items(): out["by"][q] = [i + j for i, j in zip(out["by"].get(q, [0] * 4), v)]
            if raw is not None:
                for r in rows:
                    for key in sorted(r):
                        if key != "id": v = r[key]; raw.setdefault(tf, hashlib.sha256()).update((key + "=" + (float(v).hex() if isinstance(v, (float, np.floating)) else repr(v.tolist() if hasattr(v, "tolist") else v)) + ";").encode())
            del C, rows; print(f"M{tf} group {k + 1}/{len(groups)} {time.time() - a:.0f}s peak {peak()}", flush=True) if mode != "run" else None
    assert n == F.FULL["I"] and len(seen) == len(set(seen)) == n, ("channels missing or doubled", n, len(set(seen)), F.FULL["I"]); return out


R.limit_memory(14); base = F.Base(sys.argv[6:11])
if mode == "run": F.each(dst, range(first, last), lambda s: null(base, s, parts))
elif mode == "drop":
    try: null(base, first, parts, drop=True)
    except AssertionError as e: print("DROP CAUGHT", e); sys.exit(0)
    sys.exit("DROP NOT CAUGHT")
else:
    raw = {}; a = time.time(); r = null(base, first, parts, raw); print("raw", {k: v.hexdigest()[:24] for k, v in raw.items()}); json.dump(dict(seed=first, code=F.START, **r), open(dst, "w", encoding="utf-8"), ensure_ascii=False); print("seconds", round(time.time() - a), "peak", peak())
