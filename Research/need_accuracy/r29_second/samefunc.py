"""samefunc.py: may the gate results of the older code be used for the newer code? (plan 8.21) · made-up prices only
usage (inside r29/ of the newer clone):
  samefunc.py diff <root of the older clone>      every file in the fingerprint is compared function by function; only the names in MAY may differ
  samefunc.py uncalled null O <first> <last> <out.jsonl> <5 data paths>      (or: early <first> <last> <out.jsonl> <5 data paths>)   the gate job with every learning method and run29.passed replaced by a function that raises
  samefunc.py uncalled plant <kind> <first> <last> <plant.json> <size.json> <out.jsonl> <5 data paths>    the same; the sizes of the older code are used as they are
  samefunc.py cmp <old.jsonl> <new.jsonl>         same worlds, same numbers, only the fingerprint may differ"""
import ast, json, os, sys
sys.path.insert(0, os.getcwd())
MAY = {"learn.py": {"r33", "break_check", "selftest"}, "run29.py": {"passed"}, "false_find.py": {"<after READ>"}}


def parts(path, cut=None):
    s = open(path, encoding="utf-8").read(); s = s.split("\n" + cut)[0] if cut else s; out = {}
    for x in ast.parse(s).body: k = x.name if isinstance(x, (ast.FunctionDef, ast.ClassDef)) else "<module>"; out[k] = out.get(k, "") + ast.dump(x)
    return out


def diff(old):
    import false_find as F
    for m in F.LATER: __import__(m)
    root = os.path.realpath(os.path.join(F.HERE, "..", "..", "..")); old = os.path.realpath(old); files = sorted({os.path.realpath(m.__file__) for m in list(sys.modules.values()) if getattr(m, "__file__", None)}); files = [x for x in files if x.startswith(root + os.sep) and x != os.path.realpath(__file__)]; bad = []; n = 0
    for f in files:
        r = os.path.relpath(f, root); g = os.path.join(old, r); name = os.path.basename(f)
        if not os.path.exists(g): bad.append((r, "not in the older clone")); continue
        a, b = (parts(x, F.READ if name == "false_find.py" else None) for x in (g, f)); n += len(b); d = {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}
        if d: print(r, sorted(d))
        if d - MAY.get(name, set()): bad.append((r, sorted(d - MAY.get(name, set()))))
    for x in ("db1_cost.csv", "r29/in1_names.txt", "r29/us_federal_closed_2012_2020.csv"):
        a, b = (open(os.path.join(z, "Research", "need_accuracy", x), "rb").read().replace(b"\r\n", b"\n") for z in (old, root)); bad += [] if a == b else [(x, "table differs")]
    print("files", len(files), "parts", n, "fingerprint", F.START); print("ONLY THE ALLOWED PARTS DIFFER" if not bad else f"OTHER PARTS DIFFER {bad}"); return bool(bad)


def uncalled(argv):
    import false_find as F, learn as L, run29 as R
    def stop(name):
        def f(*a, **k): raise SystemExit(f"CALLED {name}")
        return f
    for k in list(L.RUN): L.RUN[k] = stop(f"learning method {k}")
    L.r33 = stop("r33"); R.passed = stop("passed"); print("replaced", len(L.RUN), "methods and passed", flush=True); 
    if argv[0] != "plant": return F.main(argv)
    F.R.limit_memory(8); base = F.Base(argv[-5:]); p, x = json.load(open(argv[4], encoding="utf-8"))[argv[1]], json.load(open(argv[5], encoding="utf-8"))[argv[1]]["size"]; F.each(argv[6], range(500000 + int(argv[2]), 500000 + int(argv[3])), lambda s: dict(F.planted(base, p, s, x), size=x, cell=p["name"]))


def cmp(a, b):
    X, Y = ({r["seed"]: r for r in map(json.loads, open(p, encoding="utf-8"))} for p in (a, b)); s = sorted(set(X) & set(Y)); bad = [k for k in s if {z: v for z, v in X[k].items() if z not in ("code", "seconds")} != {z: v for z, v in Y[k].items() if z not in ("code", "seconds")}]
    print("worlds", s, "different", bad, {r["code"] for r in X.values()}, {r["code"] for r in Y.values()}); return bool(bad or not s)


if __name__ == "__main__": sys.exit({"diff": lambda a: diff(a[0]), "uncalled": uncalled, "cmp": lambda a: cmp(*a)}[sys.argv[1]](sys.argv[2:]))
