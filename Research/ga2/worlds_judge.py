"""worlds_judge.py <folder> | --selftest : the criteria of D4 on the new made-up worlds, written before any of them was run (audit_math_21, 6.561)
needs seeds 11-16 of: turn on 2015-03-01, turn on 2018-09-01, same, none, effect .5 (files w2_<kind>_<lean>_<day>.out). One missing or twice = no verdict (exit 2)
pass = D4 above the base in all 12 turned worlds, and t > 1.645 in at most 2 of the 12 worlds without a turn. Exit 0 pass, 1 fail. Made-up prices, not gold"""
import glob, os, re, sys
LINE = re.compile(r"^(turn|same|none) seed (\d+) (base|D1|D2|D3|D4|D4-D1) \| diff ([+-][\d.]+) error ([\d.]+) t ([+-][\d.]+)"); SEEDS = range(11, 17)
NEED = [("turn", ".5", "2015-03-01"), ("turn", ".5", "2018-09-01"), ("same", ".5", "-"), ("none", "0", "-")]


def read(folder):
    got, twice = {}, []
    for f in sorted(glob.glob(os.path.join(folder, "w2_*.out"))):
        kind, lean, day = os.path.basename(f)[3:-4].split("_")
        for l in open(f, encoding="utf-8"):
            m = LINE.match(l)
            if not m: continue
            k = (kind, lean, day, int(m[2]), m[3]); assert m[1] == kind, f; twice += [k] * (k in got); got[k] = (float(m[4]), float(m[5]), float(m[6]))
    return got, twice


def judge(got, twice):
    lost = [(*w, s) for w in NEED for s in SEEDS if (*w, s, "D4") not in got]
    if lost or twice: return 2, f"no verdict: missing {len(lost)} {lost[:3]} twice {len(twice)}"
    up = [got[(*w, s, "D4")][0] > 0 for w in NEED[:2] for s in SEEDS]; false = [got[(*w, s, "D4")][2] > 1.645 for w in NEED[2:] for s in SEEDS]; ok = all(up) and sum(false) <= 2
    return int(not ok), f"{'PASS' if ok else 'FAIL'}: turned worlds above the base {sum(up)} of 12 (needs 12) · found without a turn {sum(false)} of 12 (at most 2)"


def table(got):
    for w in sorted({k[:3] for k in got}):
        for c in ("D1", "D2", "D3", "D4", "D4-D1"):
            v = [got[(*w, s, c)] for s in SEEDS if (*w, s, c) in got]
            if v: print(*w, c, f"| worlds {len(v)} | diff {min(x[0] for x in v):+.2f} to {max(x[0] for x in v):+.2f} | t {min(x[2] for x in v):+.1f} to {max(x[2] for x in v):+.1f} | above 1.645: {sum(x[2] > 1.645 for x in v)} | above the line of GA-2 (about 4.46): {sum(x[2] > 4.46 for x in v)}")


def selftest():
    full = lambda a=1., t=0.: {(*w, s, "D4"): (a if w[0] == "turn" else 0., 1., a if w[0] == "turn" else t) for w in NEED for s in SEEDS}; r = lambda g, d=(): judge(g, list(d))[0]; a = full(); b = full(); b[(*NEED[1], 16, "D4")] = (0., 1., 0.); c = full(); d = full(); e = full(); del e[(*NEED[3], 12, "D4")]
    for i, s in enumerate((11, 12, 13)):
        d[(*NEED[2], s, "D4")] = (1., 1., 2.)
        if i < 2: c[(*NEED[2], s, "D4")] = (1., 1., 2.)
    got = [r(a), r(b), r(c), r(d), r(e), r(a, [1])]; m = LINE.match("turn seed 11 D4 | diff +0.3664 error 0.2227 t +1.65 | alone -0.4170 error 0.1202 trades 6268 | alarms 2 2016-06-20"); n = LINE.match("turn seed 11 D4-D1 | diff -0.1 error 0.2 t -0.50"); ok = got == [0, 1, 0, 1, 2, 2] and m[3] == "D4" and float(m[4]) == .3664 and n[3] == "D4-D1" and float(n[6]) == -.5
    print("JUDGE", "PASS" if ok else "FAIL", got); return int(not ok)


if __name__ == "__main__":
    if sys.argv[1] == "--selftest": sys.exit(selftest())
    try: G, D = read(sys.argv[1])
    except Exception as e: print("no verdict: a file cannot be read", type(e).__name__, e); sys.exit(2)
    table(G); c, s = judge(G, D); print(s); sys.exit(c)
