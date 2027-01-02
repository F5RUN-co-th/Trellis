"""try_day.py: makes a copy of open_day.sh whose 'after' steps work on a finished rehearsal (X5-09, X5-15) · the copy is never edited by hand
usage (in the clone, on .19):  try_day.py <one|three> <rehearsal folder in probe_r29, such as st193>   |   try_day.py --selftest
→ r29_second/try_day_<name>.sh and the folder probe_r29/try_<name>; then:  sh try_day_<name>.sh after <step>
one = the rehearsal holds only the base price: the loops over prices keep the base and the check for three main tables is left out. Everything else is the script of the day itself.
It refuses a folder of real gold, and the copy knows no command but 'after', no redo, no thin and no chance."""
import json, os, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = "/home/dev-ai/trellis-test/probe_r29"
SAME = [("P=$T/probe_r29;", "P=$T/probe_r29/try_{};"), ('"$P/dataC"', '"$T/probe_r29/dataC"'), ('[ "$OPEN_DAY" = 1 ] || exec', 'case "$1 $2" in "after "|"after cmp"|"after second"|"after counts"|"after versus"|"after row33"|"after rows"|"after list") ;; *) echo "STOP this copy only tries the steps after the opening"; exit 1;; esac; [ "$OPEN_DAY" = 1 ] || exec')]
SAME.append(("$Y Scripts/review_gate.py check Plan/reviews/GA-1.json Scripts/ga1_open.py > /dev/null ||", 'echo "trial copy: the record of the engineer is not asked for" ||'))      # that record exists only after the freeze; the check has its own case in test_open_day.py (X5-18)
ONE = [("for n in ฐาน:4132.477 ต่ำ25:3099.35775 สูง25:5165.59625; do", "for n in ฐาน:4132.477; do", 2), ("for n in ฐาน ต่ำ25 สูง25; do D=", "for n in ฐาน; do D=", 1), ("    tables; FLOOR=$CMPRAM;", "    FLOOR=$CMPRAM;", 1)]


def copy(text, kind, name):
    for a, b, n in [(a, b.replace("{}", name), 1) for a, b in SAME] + (ONE if kind == "one" else []):
        if text.count(a) != n: raise SystemExit(f"STOP open_day.sh has changed: {text.count(a)} times {a!r}, expected {n}")
        text = text.replace(a, b)
    return text


def make(kind, name, root=ROOT, here=HERE):
    if kind not in ("one", "three") or not re.fullmatch(r"\w+", name): raise SystemExit(__doc__)
    full = os.path.join(root, name, "full"); j = json.load(open(os.path.join(full, "start.json"), encoding="utf-8"))
    if j.get("fake") is None: raise SystemExit("STOP this is not a rehearsal on made prices")
    text = copy(open(os.path.join(here, "open_day.sh"), encoding="utf-8", newline="").read(), kind, name); d = os.path.join(root, "try_" + name); os.makedirs(os.path.join(d, "ga1_after")); os.symlink(full, os.path.join(d, "ga1_gold")); p = os.path.join(here, f"try_day_{name}.sh"); open(p, "w", encoding="utf-8", newline="").write(text); return p


def selftest():
    bad = []; ok = lambda t, c: (print("ok  " if c else "FAIL", t), None if c else bad.append(t)); day = open(os.path.join(HERE, "open_day.sh"), encoding="utf-8", newline="").read(); A = day.split("\n")
    def stops(f):
        try: f()
        except SystemExit as e: return str(e).startswith("STOP")
        return False
    for kind, n in (("one", 8), ("three", 4)): B = copy(day, kind, "st1").split("\n"); d = [i for i, (x, y) in enumerate(zip(A, B)) if x != y]; ok(f"{kind}: only the written lines differ ({len(d)})", len(A) == len(B) and len(d) == n)
    B = copy(day, "one", "st1"); ok("no line of the copy writes beside the real result", "probe_r29/ga1" not in B and B.count("P=$T/probe_r29") == 1 and "P=$T/probe_r29/try_st1;" in B); ok("a changed open_day.sh stops", stops(lambda: copy(day.replace("    tables; FLOOR", "    tables;  FLOOR"), "one", "st1")))
    with tempfile.TemporaryDirectory() as D:
        os.makedirs(os.path.join(D, "st1", "full")); s = os.path.join(D, "st1", "full", "start.json"); h = os.path.join(D, "h"); os.makedirs(h); open(os.path.join(h, "open_day.sh"), "w", encoding="utf-8", newline="").write(day)
        json.dump(dict(fake=None), open(s, "w")); ok("real gold is refused and nothing is made", stops(lambda: make("one", "st1", D, h)) and not os.path.exists(os.path.join(D, "try_st1")) and os.listdir(h) == ["open_day.sh"])
        json.dump(dict(fake=[3, .05]), open(s, "w")); p = make("one", "st1", D, h); ok("a rehearsal gets its copy and its own folder", os.path.exists(p) and os.path.exists(os.path.join(D, "try_st1", "ga1_gold", "start.json")))
        for c in ("open", "power", "freeze", "after redo", "after thin 1", "after chance"): ok(f"the copy refuses {c}", "only tries" in os.popen(f"OPEN_DAY=1 sh {p} {c} 2>&1").read())
        # an allowed step reaches the real programs: a stand-in python that answers as they do
        T = os.path.join(D, "T"); s = open(p, encoding="utf-8").read(); q = os.path.join(h, "a", "b", "c"); os.makedirs(q); made = os.path.join(q, "day.sh"); root = os.path.join(T, "probe_r29"); os.makedirs(os.path.join(root, "dataC")); os.makedirs(os.path.join(root, "try_st1", "ga1_gold")); os.makedirs(os.path.join(h, "Research", "need_accuracy", "r29")); os.makedirs(os.path.join(T, "python", "bin")); os.makedirs(os.path.join(T, "probe_in4"))
        for x in ("probe_sv1/real/ag.npz", "probe_ct1/data/cot_gold.csv", "m1", "fx", "mem"): os.makedirs(os.path.dirname(os.path.join(T, x)), exist_ok=True); open(os.path.join(T, x), "w").write("MemAvailable: 99999999 kB\nSwapFree: 0 kB\n")
        open(os.path.join(T, "probe_in4", "env.sh"), "w").write(f"export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 IN2_THREADS=1 M1={T}/m1 FX={T}/fx\n"); y = os.path.join(T, "python", "bin", "python3.11"); open(y, "w").write(f'#!/bin/sh\necho "$*" >> {T}/calls\necho "COMPARE SAME"\n'); os.chmod(y, 0o755)
        for a, b in (("T=/home/dev-ai/trellis-test;", f"T={T};"), ("MEM=/proc/meminfo;", f"MEM={T}/mem;"), ("TICK=60; NAP=1;", "TICK=1; NAP=0.1;")): assert s.count(a) == 1, a; s = s.replace(a, b)
        open(made, "w", encoding="utf-8", newline="").write(s); said = os.popen(f"sh {made} after cmp 2>&1").read(); calls = open(os.path.join(T, "calls")).read().splitlines() if os.path.exists(os.path.join(T, "calls")) else []
        ok(f"after cmp runs the comparison once, at the base price, without a review record {said.strip()[-90:]!r}", len(calls) == 1 and "verdict_cmp.py runs" in calls[0] and "ฐาน" in calls[0] and os.path.exists(os.path.join(root, "try_st1", "ga1_after", "cmp.ok")) and "review_gate" not in calls[0])
    print("SELFTEST", "FAIL" if bad else "PASS"); return int(bool(bad))


if __name__ == "__main__": sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else print(make(*sys.argv[1:])) if len(sys.argv) == 3 else __doc__)
