"""Puts the 400-world gate together from the fixed sources of plan 8.24 T8 and says whether every world is there. Prints counts, never a result.
usage: gate_sets.py join <folder with one sub-folder per source> <new folder>      copies <source>/<file>.jsonl to <file>@<source>.jsonl, nothing is written over
       gate_sets.py check <joined folder> <folder of repeats> <read.sha>           exit 0 only when every line of the table is filled and true
       gate_sets.py same <joined folder> <same191> <exit.log of st137> <exit.log of raw192> <folder of repeats>
           the sets made before the unit fix: do the new code and the old code give the same numbers? writes same.txt in the folder of repeats, without which check stops
       gate_sets.py --selftest
Repeats are worlds made again on .19 by the same code version; each must equal the world used in every value but the time. read.sha = `sha256sum` of the files read before (join2); it holds the planted sets and size.json only, because null_O, early and jump were made again and were never read."""
import collections, glob, hashlib, json, os, re, shutil, sys, tempfile
OLD, NEW, UNIT = "28c03d6d581f147f", "a034b0e6ebd628b9", "a21f17b8a6bbffd1"; P = 500000; three = {P + 17, P + 77, P + 137}
# null_O, early and jump were made again after the unit fix (plan 8.26): worlds 0-239 of null_O on .24, the rest on .25
# set: (first world, end, code version, {source folder: machine that calculated}, worlds repeated on .19)
SETS = {"null_O": (0, 400, UNIT, {"m24_unit": ".24", "m25_unit": ".25"}, set(range(15, 400, 20))), "early": (0, 40, UNIT, {"m25_unit": ".25"}, {5, 25}), "jump": (0, 60, UNIT, {"m25_unit": ".25"}, {5, 25, 45}),
        "plant_plain": (P, P + 200, NEW, {"m25_queue3": ".25"}, three), "plant_target": (P, P + 200, NEW, {"m25_queue3": ".25"}, three), "plant_limit": (P, P + 200, NEW, {"m25_queue3": ".25"}, three),
        "plant_trail": (P, P + 200, OLD, {"m19_gate": ".24 .25"}, three), "plant_flip": (P, P + 200, OLD, {"m19_gate": ".24"}, three),
        "null_I": (0, 400, OLD, {"m19_gate": ".19", "m19_st151": ".19", "m24_after4": ".24", "m25_after3": ".25", "m24_after5": ".24", "m25_after5": ".25"}, {237, 377})}
OWNER = {237: "m24_after4", 377: "m25_after3"}; SIZE, KINDS = "m25_queue3", ("plain", "target", "limit", "trail", "flip")      # a repeat on .19 says something only about a world made on another machine · judge also reads size.json
rows = lambda p: [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]; sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest(); bare = lambda r: {k: v for k, v in r.items() if k not in ("seconds", "code")}
owner = lambda f: next((k for k in SETS if f == k or f.startswith(k + "_") or f.startswith(k + ".")), None)


def join(src, out):
    os.makedirs(out); n = 0
    for d in sorted(os.listdir(src)):
        for p in sorted(glob.glob(os.path.join(src, d, "*.jsonl"))):
            f = os.path.basename(p)[:-6]; k = owner(f)
            if k is None or d not in SETS[k][3]: print("not a fixed source, left out:", d, f); continue
            q = os.path.join(out, f"{f}@{d}.jsonl"); assert not os.path.exists(q), q; shutil.copyfile(p, q); assert sha(p) == sha(q); n += 1; print(sha(q), os.path.basename(q))
    shutil.copyfile(os.path.join(src, SIZE, "size.json"), os.path.join(out, "size.json")); print(sha(os.path.join(out, "size.json")), "size.json"); print("files", n); return 0


def same(old, new, raw0, raw1, again):
    """plan 8.26: one planted world of each kind and the raw numbers of three indicator worlds, old code against new code"""
    L = []; pick = lambda d, k: [r for p in sorted(glob.glob(os.path.join(d, f"plant_{k}*.jsonl"))) for r in rows(p) if r["seed"] == P + 17]
    for k in KINDS:
        a, b = pick(old, k), pick(new, k); L.append((k, len(a) == len(b) == 1 and a[0].get("code") == SETS["plant_" + k][2] and b[0].get("code") == UNIT and bare(a[0]) == bare(b[0])))
    raw = lambda p, n: {m[1]: m[2] for m in re.finditer(rf"^{n}(\d+) exit 0 \d+s raw (\{{.+\}})\s*$", open(p, encoding="utf-8").read(), re.M)}; a, b = raw(raw0, "git89_"), raw(raw1, "")      # git89 is the code version that made the kept worlds of null_I
    L += [(f"null_I {w}", w in a and a[w] == b.get(w)) for w in ("45", "237", "377")]; good = sum(x for _, x in L); text = f"SAME {good} of {len(L)}"
    print("\n".join(f"{k}: {'same' if x else 'DIFFERENT OR MISSING'}" for k, x in L)); print(text); open(os.path.join(again, "same.txt"), "w", encoding="utf-8").write(text + "\n"); return good != len(L)


def check(folder, again, seen):
    bad = []; p = os.path.join(again, "same.txt")
    if not os.path.exists(p) or open(p, encoding="utf-8").read().strip() != "SAME 8 of 8": bad.append("the sets made before the unit fix were not shown to be the same with the new code (gate_sets.py same)")
    D = {k: collections.defaultdict(list) for k in SETS}; A = {k: collections.defaultdict(list) for k in SETS}
    for p in sorted(glob.glob(os.path.join(folder, "*.jsonl"))):
        f = os.path.basename(p)[:-6]; k = owner(f.split("@")[0]); s = f.split("@")[-1]
        if k is None or "@" not in f or s not in SETS[k][3]: bad.append(f"file that has no place: {f}"); continue
        [D[k][r["seed"]].append((s, r)) for r in rows(p)]
    for p in sorted(glob.glob(os.path.join(again, "*.jsonl"))):
        k = owner(os.path.basename(p)[:-6])
        if k: [A[k][r["seed"]].append(r) for r in rows(p)]
    print("| set | worlds | machine that calculated | folder | code | missing | twice | repeated on .19 |\n|---|---|---|---|---|---|---|---|")
    for k, (a, b, code, src, want) in SETS.items():
        d = D[k]; lost = sorted(set(range(a, b)) - set(d)); out = sorted(set(d) - set(range(a, b))); two = sorted(s for s, v in d.items() if len(v) > 1); ver = {r.get("code") for v in d.values() for _, r in v}
        diff = [s for s in two if any(bare(r) != bare(d[s][0][1]) for _, r in d[s])]; miss = sorted(want - set(A[k])); wrong = sorted(s for s, v in A[k].items() if s not in d or any(bare(x) != bare(d[s][0][1]) or x.get("code") != code for x in v)); old = sorted(s for s, v in A[k].items() if any(x.get("code") != code for x in v)); own = [s for s in want if k == "null_I" and s in d and d[s][0][0] != OWNER[s]]
        for t, v in (("missing worlds", lost), ("worlds outside the set", out), ("same world twice", two), ("same world twice and different: stop, rule of plan 8.13", diff), ("other code version", sorted(ver - {code}, key=str)), ("no repeat on .19", miss), ("repeat on .19 differs: the whole machine is thrown away, plan 8.13", [x for x in wrong if x not in old]), ("repeat made by other code: not a repeat of this set", old), ("repeated world was not made on the machine it stands for", own)):
            if v: bad.append(f"{k}: {t} {v[:8]} ({len(v)})")
        print(f"| {k} | {len(d)} | {' '.join(sorted(set(src.values())))} | {' '.join(src)} | {' '.join(map(str, ver))} | {len(lost)} | {len(two)} | {len(want) - len(miss) - len(set(wrong) & want)} of {len(want)} |")
    H = {}
    for x in open(seen, encoding="utf-8"):
        if x.strip(): h, f = x.split(None, 1); H[os.path.basename(f.strip().lstrip("*"))] = h
    p = os.path.join(folder, "size.json"); z = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None
    if z is None or not all(any(x == q or x.startswith(q) for x in z) for q in KINDS) or H.get("size.json") != sha(p): bad.append("size.json is missing, lacks a kind, or is not the file that was read before")
    n = 0
    for p in glob.glob(os.path.join(folder, "*.jsonl")):
        f = os.path.basename(p).split("@")[0] + ".jsonl"
        if not str(owner(f)).startswith("plant_"): continue
        n += 1
        if H.get(f) != sha(p): bad.append(f"not the file that was read before: {os.path.basename(p)}")
    if n != sum(f.endswith(".jsonl") and str(owner(f)).startswith("plant_") for f in H): bad.append(f"files read before {len(H)}, here {n}")
    [print("BAD", x) for x in bad]; print("GATE SETS", "STOP" if bad else "COMPLETE"); return bool(bad)


def selftest():
    n = []; ok = lambda t, c: (n.append(bool(c)), print("  OK " if c else "  BAD", t))
    with tempfile.TemporaryDirectory() as T:
        def build(change=None):
            d = tempfile.mkdtemp(dir=T); S, R = {}, {}; put = lambda p, L: (os.makedirs(os.path.dirname(p), exist_ok=True), open(p, "w", encoding="utf-8").writelines(json.dumps(x) + "\n" for x in L))
            for k, (a, b, code, src, want) in SETS.items():
                m = list(src); L = [dict(seed=s, code=code, v=s * 2, seconds=1) for s in range(a, b)]
                for i, s in enumerate(m): S[s, k + ("_240" if (k, s) == ("null_O", "m25_unit") else "_0")] = [x for x in L if (x["seed"] // 80 if k == "null_I" else 0) in ({"m19_gate": (0,), "m19_st151": (1,), "m24_after4": (2,), "m25_after3": (4,), "m24_after5": (3,), "m25_after5": ()}[s] if k == "null_I" else (0,)) and (k != "null_O" or (x["seed"] < 240) == (s == "m24_unit"))]
                R[k] = [dict(L[s - a], seconds=9) for s in sorted(want)]
            Z = {q: 1. for q in KINDS}; late = change(S, R, Z) if change else None
            for (s, f), L in S.items(): put(os.path.join(d, "src", s, f + ".jsonl"), L)
            for k, L in R.items(): put(os.path.join(d, "again", k + ".jsonl"), L)
            json.dump(Z, open(os.path.join(d, "src", SIZE, "size.json"), "w")); join(os.path.join(d, "src"), os.path.join(d, "all")); open(os.path.join(d, "read.sha"), "w").writelines(f"{sha(os.path.join(d, 'src', s, f + '.jsonl'))}  ./{f}.jsonl\n" for (s, f) in S if f.startswith("plant_")); open(os.path.join(d, "read.sha"), "a").write(sha(os.path.join(d, "src", SIZE, "size.json")) + "  ./size.json\n")
            old, new = os.path.join(d, "old"), os.path.join(d, "new"); [put(os.path.join(q, f"plant_{k}.jsonl"), [dict(seed=P + 17, code=c, v=1)]) for k in KINDS for q, c in ((old, SETS["plant_" + k][2]), (new, UNIT))]; log = lambda n, x: open(os.path.join(d, n), "w").write("".join(f"{'git89_' if n == 'r0' else ''}{w} exit 0 9s raw {{5: '{w}'}}\n" for w in x)); log("r0", (45, 237, 377)); log("r1", (45, 237, 377)); same(old, new, os.path.join(d, "r0"), os.path.join(d, "r1"), os.path.join(d, "again"))
            if callable(late): late(d)
            return check(os.path.join(d, "all"), os.path.join(d, "again"), os.path.join(d, "read.sha"))
        q = ("m25_queue3", "plant_limit_0"); i = ("m19_st151", "null_I_0"); ok("everything there", build() is False); ok("one world missing", build(lambda S, R, Z: S[q].pop())); ok("one world twice", build(lambda S, R, Z: S[i].append(S["m19_gate", "null_I_0"][0]))); ok("world outside the set", build(lambda S, R, Z: S[q].append(dict(S[q][0], seed=7))))
        ok("other code", build(lambda S, R, Z: S[q][5].update(code=OLD))); ok("repeat missing", build(lambda S, R, Z: R["early"].pop())); ok("repeat differs", build(lambda S, R, Z: R["null_O"][3].update(v=-1))); ok("repeat made by other code", build(lambda S, R, Z: R["plant_limit"][0].update(code=OLD)))
        ok("file changed after it was read", build(lambda S, R, Z: lambda d: open(os.path.join(d, "all", "plant_limit_0@m25_queue3.jsonl"), "a").write("\n"))); ok("file from another folder is left out, its worlds are missing", build(lambda S, R, Z: S.update({("m19_gate", "plant_limit_0"): S.pop(q)})))
        again_ = lambda d, r1="r1": same(os.path.join(d, "old"), os.path.join(d, "new"), os.path.join(d, "r0"), os.path.join(d, r1), os.path.join(d, "again"))
        ok("not compared with the new code", build(lambda S, R, Z: lambda d: os.remove(os.path.join(d, "again", "same.txt")))); ok("a planted world differs with the new code", build(lambda S, R, Z: lambda d: (open(os.path.join(d, "new", "plant_flip.jsonl"), "w").write(json.dumps(dict(seed=P + 17, code=UNIT, v=2)) + "\n"), again_(d)))); ok("the old planted world is of another version than the one kept", build(lambda S, R, Z: lambda d: (open(os.path.join(d, "old", "plant_flip.jsonl"), "w").write(json.dumps(dict(seed=P + 17, code=NEW, v=1)) + "\n"), again_(d)))); ok("raw numbers differ or one world is missing", all(build(lambda S, R, Z: lambda d: (open(os.path.join(d, "r1"), "w").write(t), again_(d))) for t in ("45 exit 0 9s raw {5: '45'}\n237 exit 0 9s raw {5: '237'}\n", "45 exit 0 9s raw {5: '45'}\n237 exit 0 9s raw {5: '9'}\n377 exit 0 9s raw {5: '377'}\n")))
        ok("a planted file never read before", build(lambda S, R, Z: lambda d: open(os.path.join(d, "read.sha"), "w").write(sha(os.path.join(d, "src", SIZE, "size.json")) + "  ./size.json\n")))
        ok("no size.json", build(lambda S, R, Z: lambda d: os.remove(os.path.join(d, "all", "size.json")))); ok("other size.json", build(lambda S, R, Z: lambda d: open(os.path.join(d, "all", "size.json"), "a").write(" "))); ok("size.json lacks a kind", build(lambda S, R, Z: Z.pop("limit") and None))
        a, b = ("m24_after4", "null_I_0"), ("m19_st151", "null_I_0"); move = lambda S, R, Z: S[b].append(S[a].pop(next(i for i, x in enumerate(S[a]) if x["seed"] == 237))); ok("world 237 made on .19", build(move)); ok("two repeats, the second differs", build(lambda S, R, Z: R["jump"].append(dict(R["jump"][0], v=-1)))); ok("a repeat outside the list differs", build(lambda S, R, Z: R["jump"].append(dict(R["jump"][0], seed=7, v=-1))))
    print("SELFTEST", "PASS" if all(n) else "FAIL", sum(n), "of", len(n)); return not all(n)


if __name__ == "__main__": a = sys.argv[1:]; sys.exit(selftest() if a == ["--selftest"] else join(*a[1:]) if a[:1] == ["join"] and len(a) == 3 else check(*a[1:]) if a[:1] == ["check"] and len(a) == 4 else same(*a[1:]) if a[:1] == ["same"] and len(a) == 6 else (print(__doc__), 2)[1])
