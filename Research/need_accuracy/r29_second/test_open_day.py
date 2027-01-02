"""Runs a copy of open_day.sh against made-up programs and folders, with every fault of plan 8.24 T1, and checks what was started.
usage (Linux): python test_open_day.py <new empty folder>      about one minute · no price is read, no real program is called
The copy differs from the real script only in the constants of its second code line (folder, nap of the memory writer, memory file, hash of the model bars)."""
import concurrent.futures as cf, hashlib, itertools, json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); N = ("ฐาน", "ต่ำ25", "สูง25"); LATER = ("redo", "cmp", "second", "versus", "row33", "thin", "chance", "list")
GOOD = dict(check=0, frozen="same", run=0, makes="full", lost=[], cmp={}, second={}, thin=0, redo="fill")
STUB = r'''
import json, os, sys
T = os.environ["FAKE"]; NAME = os.path.basename(__file__) if "__file__" in globals() else "-c"; conf = lambda: json.load(open(T + "/fake.json", encoding="utf-8"))
def call(a=None): open(T + "/calls.txt", "a", encoding="utf-8").write(json.dumps([NAME, *(a or sys.argv[1:])], ensure_ascii=False) + "\n")
def save(c): json.dump(c, open(T + "/fake.json", "w", encoding="utf-8"), ensure_ascii=False)
def extra(): return sorted(k for k in os.environ if k in ("GA1_REPS", "R29_PRICE", "R29_POOL"))
'''
GA = STUB + r'''
def missing(out):
    if conf()["lost"] == "broken": raise SystemExit("STOP")
    return [tuple(x) for x in conf()["lost"]]
def home(out, n): return out + "/" + n
def folders(out, n): return [out + "/" + n]
if __name__ == "__main__":
    a = sys.argv[1:]; call(); c = conf()
    if extra(): call(["LEFTOVER", *extra()])
    if a[0] == "freeze": open(a[6], "w").write("frozen" if c["frozen"] == "same" or "now" not in a[6] else "other"); sys.exit(c["frozen"] == "fail")
    if a[0] == "power": open(a[6], "x").write("power")
    if a[0] == "test":
        if c["makes"] == "empty": os.makedirs(a[6])
        elif c["makes"] != "nothing": os.makedirs(a[6] + "/ฐาน"); open(a[6] + "/start.json", "w").write("{}"); open(a[6] + "/ฐาน/maths.txt", "w").write("")
        if c["makes"] == "full": open(a[6] + "/report.md", "w").write("")
        sys.exit(max(c["run"], 0))
    if a[0] == "redo":
        if c["redo"] == "fill": c["lost"] = [x for x in c["lost"] if x[0] != a[7] or x[1] not in a[8].split(",")]; save(c)
        sys.exit(0 if c["redo"] == "fill" else 137)
'''
GATE = STUB + r'''
import subprocess
a = sys.argv[1:]; call(); c = conf()
if c["check"]: sys.exit(1)
if a[0] == "run":
    p = T + "/test_once/trellis-010_card_ga1_all_open_rows"
    try: log = open(p + ".log", "x")
    except FileExistsError: sys.exit(9)
    log.write("start\n"); log.flush(); open(p + ".out", "x"); r = subprocess.run([sys.executable, a[2], *a[3:]]).returncode
    if c["run"] == "none": os._exit(1)                                     # the machine went down: no exit line
    log.write(f"exit={c['run']}\n"); sys.exit(r)
'''
SECOND = STUB + r'''
call(); c, a = conf(), sys.argv[1:]
if a[0] == "counts": sys.exit(not os.path.isdir(a[1]))
if a[0] == "all": os.makedirs(a[8]); open(os.path.join(a[8], "pairs.csv"), "w").close() if not conf().get("nopairs") else None; call(["WALKS", os.environ.get("WALKS")])
n = a[2] if NAME == "verdict_cmp.py" else a[7]; say = c["cmp" if NAME == "verdict_cmp.py" else "second"].get(n, "same"); call(["PRICE", n, os.environ["R29_PRICE"], os.path.basename(os.getcwd())])
word = "COMPARE" if NAME == "verdict_cmp.py" else "SECOND"
if say == "same": print(word, "SAME")
if say == "differs": print(word, "DIFFERENT 1")
if say == "quiet": sys.exit(0)
sys.exit(say != "same")
'''
NOTE = STUB + 'call()\nif NAME == "s_minus_b.py": sys.exit(conf().get("sb", 0))\nif sys.argv[1:2] == ["thin"]: call(["WALKS", os.environ.get("WALKS"), os.environ.get("GA1_WALKS")])\nif sys.argv[1:2] == ["thin"]: sys.exit(conf()["thin"])\nprint("text")\n'

DATA = STUB + 'call()\nsys.exit(conf().get("data", "same") != "same" or not os.path.exists(sys.argv[2]) or open(sys.argv[3]).read() != "frozen")\n'


class Day:
    def __init__(s, root, change=None, **conf):
        s.T = T = os.path.join(root, f"t{time.time_ns()}"); w = lambda p, x: (os.makedirs(os.path.dirname(os.path.join(T, p)), exist_ok=True), open(os.path.join(T, p), "w", encoding="utf-8").write(x)); s.w = w
        for d in ("probe_r29", "probe_in4", "test_once", "python/bin", "m1", "probe_r29/dataC"): os.makedirs(os.path.join(T, d))
        os.symlink(sys.executable, T + "/python/bin/python3.11"); R = "clone/Research/need_accuracy/"
        w("probe_in4/env.sh", f'B={T}; cd $B/probe_in4\nexport FAKE={T} PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 IN2_THREADS=1\nM1=$B/m1; FX=$B/fx.npz\n')
        for p in ("fx.npz", "probe_sv1/real/ag.npz", "probe_ct1/data/cot_gold.csv", "probe_de2/gate_aug03/m1_aug03.csv"): w(p, "x")
        w("mem", "MemAvailable: 22528000 kB\nSwapFree: 2048000 kB\n"); w("probe_r29/st193/full/start.json", "{}"); w("clone/Scripts/ga1_open.py", GA); w("clone/Scripts/review_gate.py", GATE); w("clone/Plan/reviews/GA-1.json", "{}"); w(R + "r29/freeze.json", "frozen")
        for f, x in dict(verdict_cmp=SECOND, real_in=SECOND, pick_note=NOTE, versus_row=NOTE, row33_note=NOTE, row_answers=NOTE, s_minus_b=NOTE, rehearsal_check=DATA).items(): w(R + f"r29_second/{f}.py", x)
        code = open(os.path.join(HERE, "open_day.sh"), encoding="utf-8").read(); old = "T=/home/dev-ai/trellis-test; FLOOR=22000; CMPRAM=8000; SECRAM=22000; TICK=60; NAP=1; MEM=/proc/meminfo; MODEL=5b055960; ROOM=20000; GOLDROOM=40000"; assert code.count(old) == 1
        code = code.replace(old, f"T={T}; FLOOR=22000; CMPRAM=8000; SECRAM=20000; TICK=60; NAP=0.1; MEM=$T/mem; MODEL={hashlib.sha256(b'x').hexdigest()[:8]}; ROOM=1; GOLDROOM=1"); code = change(code) if change else code; w(R + "r29_second/open_day.sh", code)
        w("probe_r29/ga1_power.md", "power"); s.tell("power", "probe_r29/ga1_power.md"); s.tell("open", R + "r29/freeze.json"); s.conf = {**GOOD, **conf}; w("fake.json", json.dumps(s.conf)); s.out = ""
    def tell(s, n, p): s.w(f"probe_r29/ga1_told_{n}.txt", f"sha {hashlib.sha256(open(os.path.join(s.T, p), 'rb').read()).hexdigest()}\n17:00 text\n")
    def go(s, *a, env=None, wait=True):
        p = subprocess.Popen(["setsid", "sh", s.T + "/clone/Research/need_accuracy/r29_second/open_day.sh", *a], cwd="/", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, env={**os.environ, **(env or {})})
        if not wait: return p
        s.out = p.communicate()[0]; return p.returncode
    def calls(s): p = s.T + "/calls.txt"; return [json.loads(x) for x in open(p, encoding="utf-8")] if os.path.exists(p) else []
    def runs(s): return [c for c in s.calls() if c[0] == "ga1_open.py" and c[1] == "test"]
    def set(s, **k): c = json.load(open(s.T + "/fake.json", encoding="utf-8")); c.update(k); s.w("fake.json", json.dumps(c))


def rm(p): os.path.exists(p) and os.remove(p)
def busy(d): d.extra = subprocess.Popen(["sleep", "8"], cwd=d.T + "/probe_r29")
FAULT = {                                                                  # name of the guard: every way it can be wrong
    "threads": [lambda d: d.w("probe_in4/env.sh", open(d.T + "/probe_in4/env.sh").read().replace("OMP_NUM_THREADS=1", "OMP_NUM_THREADS=2"))],
    "data": [lambda d: os.remove(d.T + "/fx.npz"), lambda d: os.rmdir(d.T + "/m1")],
    "stopfile": [lambda d: d.w("clone/stop", ""), lambda d: d.w("clone/Research/need_accuracy/r29/stop", "")],
    "disk": [lambda d: os.mkdir(d.T + "/probe_r29/ga1_disk.tmp")],
    "others": [busy],
    "ram": [lambda d: d.w("mem", "MemAvailable: 22527999 kB\n"), lambda d: d.w("mem", ""), lambda d: os.remove(d.T + "/mem")],
    "toldopen": [lambda d: rm(d.T + "/probe_r29/ga1_told_open.txt"), lambda d: d.tell("open", "probe_r29/ga1_power.md"), lambda d: d.w("probe_r29/ga1_told_open.txt", "")],
    "folder": [lambda d: os.mkdir(d.T + "/probe_r29/ga1_gold")],
    "once": [lambda d: os.rmdir(d.T + "/test_once")],
    "used": [lambda d: d.w("test_once/trellis-010_card_ga1_all_open_rows.log", "start\n"), lambda d: d.w("test_once/trellis-010_card_ga1_all_open_rows.out", "")],
    "check": [lambda d: d.set(check=1)],
    "rehearsed": [lambda d: d.set(data="other"), lambda d: os.remove(d.T + "/probe_r29/st193/full/start.json")],
    "freeze": [lambda d: d.set(frozen="other"), lambda d: d.set(frozen="fail")],
}
def drop(name): return lambda code: "\n".join(x for x in code.split("\n") if not x.rstrip().endswith("#g:" + name))


def main(root):
    os.makedirs(root); bad, n = [], [0]
    def ok(t, c, d=None):
        n[0] += 1
        if not c: bad.append(t); print("FAIL", t, "|", (d.out[-300:] if d else ""), flush=True)
    def clean():
        d = Day(root); r = d.go("open", env=dict(GA1_REPS="5", R29_PRICE="9", R29_POOL="3")); T = d.T; R = d.runs(); ok("open reaches the run", r == 0 and len(R) == 1, d)
        ok("the seven arguments in order", R and R[0][1:] == ["test", T + "/m1", T + "/probe_r29/dataC", T + "/fx.npz", T + "/probe_sv1/real/ag.npz", T + "/probe_ct1/data/cot_gold.csv", T + "/probe_r29/ga1_gold"], d); ok("nothing left over from the shell", not any(c[1] == "LEFTOVER" for c in d.calls()), d); ok("free memory was written", os.path.exists(T + "/probe_r29/ga1_ram.txt"), d)
        ok("second open refused", d.go("open") == 1 and len(d.runs()) == 1, d)
    def fault(k, i, other=None):
        d = Day(root); FAULT[k][i](d); other and FAULT[other][0](d); r = d.go("open"); ok(f"{k} {i} {other or ''}: not opened", r == 1 and not d.runs(), d)
    def mutant(k):
        d = Day(root, drop(k)); FAULT[k][-1 if k != "stopfile" else 0](d); d.go("open"); ok(f"guard {k} taken out is noticed", bool(d.runs()) or k in ("folder", "used", "once", "check", "data", "ram") and any(c[0] == "review_gate.py" and c[1] == "run" for c in d.calls()), d)
    def twice():
        d = Day(root); p = [d.go("open", wait=False) for _ in range(2)]; [x.communicate() for x in p]; ok("two at once: at most one run", len(d.runs()) <= 1, d)
    def ends(run, makes):
        d = Day(root, run=run, makes=makes); d.go("open"); r = d.go("open"); ok(f"ended {run} with {makes}: no second run", r == 1 and len(d.runs()) == 1, d); s = d.go("after"); ok(f"ended {run} with {makes}: state from the files", s == (2 if makes in ("nothing", "empty") else 0) and ("no start.json" in d.out) == (makes == "empty") and ("no report.md" in d.out) == (makes == "part") and ("single permission was used" in d.out) == (makes == "nothing"), d)
    def before():
        d = Day(root); P = d.T + "/probe_r29/"; F = d.T + "/clone/Research/need_accuracy/r29/freeze.json"; ok("power does not write over", d.go("power") == 1, d); ok("freeze does not write over", d.go("freeze") == 1, d); rm(F); ok("freeze after Win saw power", d.go("freeze") == 0 and os.path.exists(F), d); rm(F); d.w("probe_r29/ga1_power.md", "new"); ok("freeze refused when power changed", d.go("freeze") == 1 and not os.path.exists(F), d)
        rm(P + "ga1_power.md"); ok("power runs", d.go("power") == 0, d); ok("power never opens", not d.runs(), d); ok("unknown command", d.go("opne") == 1, d); ok("after before open", d.go("after", "list") == 1 and d.go("after") == 2, d)
    def after(lost, cmp, second):
        d = Day(root, lost=lost, cmp=cmp, second=second); d.go("open"); t = f"{lost} {cmp} {second}: "; called = lambda f, *a: [c for c in d.calls() if c[0] == f and c[1:1 + len(a)] == list(a)]
        for x in ("list", "chance", "versus", "row33", "rows", "thin"): d.go("after", x, "1")
        ok(t + "nothing shown before both agree", not called("pick_note.py") and not called("versus_row.py") and not called("row33_note.py") and not called("row_answers.py"), d)
        if lost == "broken": ok(t + "unreadable: state and cmp stop", d.go("after") == 2 and d.go("after", "cmp") == 1 and not called("verdict_cmp.py"), d); return
        seen = []
        for _ in range(6):
            if d.go("after") != 3: break
            d.go("after", "redo")
        seen = [c[8:] for c in called("ga1_open.py", "redo")]; want = []
        want = [[p, "ตารางหลัก"] for p in N if [p, "ตารางหลัก"] in lost] + [[p, ",".join(q)] for p in N for q in [[x for m, x in lost if m == p and x != "ตารางหลัก"]] if q]
        ok(t + f"redo in the right order {seen}", seen == want, d); ok(t + "redo refused when nothing is missing", d.go("after", "redo") == 1, d)
        r = d.go("after", "cmp"); good = all(v == "same" for v in cmp.values()); ok(t + "cmp", (r == 0) == good and os.path.exists(d.T + "/probe_r29/ga1_after/cmp.ok") == good, d)
        pr = [c[2:] for c in d.calls() if c[0] == "verdict_cmp.py" and c[1] == "PRICE"]; ok(t + "price of each folder", pr == [["ฐาน", "4132.477", "r29"], ["ต่ำ25", "3099.35775", "r29"], ["สูง25", "5165.59625", "r29"]][:len(pr)] and (len(pr) == 3 or not good), d)
        d.go("after", "thin", "1"); ok(t + "thin only after cmp", bool(called("pick_note.py", "thin")) == good, d); d.go("after", "list"); ok(t + "list waits for the second program", not called("pick_note.py", "list"), d)
        r = d.go("after", "second"); both = good and all(v == "same" for v in second.values()); ok(t + "second", (r == 0) == both, d)
        if good and not both:                                                 # a price that agreed is not done again
            k = len(d.calls()); d.set(second={}); ok(t + "second again", d.go("after", "second") == 0, d); again = [c[2] for c in d.calls()[k:] if c[0] == "real_in.py" and c[1] == "PRICE"]; first = next(p for p in N if second.get(p, "same") != "same"); ok(t + f"only the prices not done {again}", again == list(N[N.index(first):]), d); both = True
        for x in ("rows", "chance", "list"): d.go("after", x)
        ok(t + "S against B is checked before any list or draft", not called("row_answers.py") and not called("pick_note.py", "list") and not called("pick_note.py", "chance"), d)
        if both: ok(t + "the state names the step after second", d.go("after") == 0 and "after counts" in d.out, d)
        for x in ("counts", "versus", "row33", "rows", "chance", "list"): d.go("after", x)
        ok(t + "shown only when both agree", all(bool(x) == both for x in (called("pick_note.py", "list"), called("pick_note.py", "chance"), [c for c in called("versus_row.py") if len(c) > 2 and re.search(r"/second_[^/]*\.ฐาน\.d/pairs\.csv$", c[2])], called("row33_note.py"), [c for c in called("row_answers.py", "draft", d.T + "/probe_r29/ga1_gold") if re.search(r"/second_[^/]*\.ฐาน\.d/pairs\.csv$", c[3])])) and [c[4] for c in called("real_in.py", "counts")] == (list(N) if both else []), d); ok(t + "still one run", len(d.runs()) == 1, d)
    def rent():
        d = Day(root); d.go("open"); d.go("after", "cmp"); d.go("after", "second"); d.go("after", "counts")
        for x in ("list", "chance"): d.go("after", x); d.go("after", x, "20")
        ok("cost of the machine reaches list and chance only when it is given", [c[-1] == "20" for x in ("list", "chance") for c in d.calls() if c[:2] == ["pick_note.py", x]] == [False, True] * 2, d)
    def small():
        d = Day(root, nopairs=1); d.go("open"); d.go("after", "cmp"); d.go("after", "second"); d.go("after", "counts"); ok("no pairs file, no comparison and no draft", [(d.go("after", x), "pairs.csv" in d.out) for x in ("versus", "rows")] == [(1, True)] * 2 and not [c for c in d.calls() if c[0] in ("versus_row.py", "row_answers.py")], d)
        d = Day(root); d.go("open"); d.go("after", "cmp"); d.go("after", "second", env=dict(WALKS="99")); ok("number of processes of the second program is the one in the script", [c[2] for c in d.calls() if c[:2] == ["real_in.py", "WALKS"]] == ["4"] * 3, d)
        d = Day(root, lambda x: x.replace(" ROOM=1;", " ROOM=999999999;")); d.go("open"); d.go("after", "cmp"); ok("second refused without disk", d.go("after", "second") == 1 and "disk" in d.out and not [c for c in d.calls() if c[0] == "real_in.py"], d)
        d = Day(root, thin=1); d.go("open"); d.go("after", "cmp"); r = d.go("after", "thin", "2"); ok("thin 1 passed on and explained", r == 1 and "an answer" in d.out, d); ok("thin takes the number of processes", [d.go("after", "thin", "3", x) for x in ("2", "5", "0", "x")][1:] == [1] * 3 and [c[2:] for c in d.calls() if c[:2] == ["pick_note.py", "WALKS"]] == [["4", "4"], ["2", "2"]], d); k = len(d.calls()); ok("round 6 refused", d.go("after", "thin", "6") == 1 and d.go("after", "thin") == 1, d)
        e = Day(root, lambda x: x.replace("GOLDROOM=1\n", "GOLDROOM=999999999\n")); ok("gold is not opened without disk", e.go("open") == 1 and "disk" in e.out and not e.runs(), e)
        e = Day(root, sb=1); e.go("open"); e.w("mem", "MemAvailable: 7000000 kB\n"); a = e.go("after", "cmp"); e.w("mem", "MemAvailable: 9000000 kB\n"); b = e.go("after", "cmp"); c = e.go("after", "second"); ok("cmp needs less memory than the steps that walk", (a, b, c) == (1, 0, 1), e); e.w("mem", "MemAvailable: 21504000 kB\n"); ok("the second program has its own line", e.go("after", "second") == 0 and e.go("after", "thin", "1") == 1 and "needs 22000" in e.out, e); ok("S against B differs: counts stop", e.go("after", "counts") == 1 and "S against B" in e.out and e.go("after", "list") == 1, e); e.set(sb=0); ok("counts again", e.go("after", "counts") == 0, e)
        d.w("probe_de2/gate_aug03/m1_aug03.csv", "y"); ok("other model bars refused", d.go("after", "thin", "1") == 1 and not [c for c in d.calls()[k:] if c[0] == "pick_note.py"], d); d.set(check=1); ok("changed file after opening refused", d.go("after", "second") == 1, d)
        d = Day(root, lost=[["ฐาน", "exit"], ["ฐาน", "scale"], ["สูง25", "ตารางหลัก"], ["สูง25", "exit"]]); d.go("open"); did = lambda: [c[8:] for c in d.calls() if c[:2] == ["ga1_open.py", "redo"]]
        for a in (("ฐาน", "first"), ("ฐาน", "ตารางหลัก"), ("ต่ำ25", "exit"), ("ฐาน",), ("ฐาน", "parts"), ("สูง25", "exit"), ("ฐาน", "scale,first"), ("ฐาน", "scale,scale"), ("ฐาน", ","), ("ฐาน", "*"), ("สูง25", "ตารางหลัก,exit"), ("สูง25", "exit,ตารางหลัก")): ok(f"named part refused {a}", d.go("after", "redo", *a) == 1 and not did(), d)
        d.go("after", "redo", "ฐาน", "scale"); ok("named part done alone", did() == [["ฐาน", "scale"]], d); d.go("after", "redo", "สูง25", "ตารางหลัก"); ok("named table", did()[1:] == [["สูง25", "ตารางหลัก"]], d)
        e = Day(root, lost=[["ฐาน", x] for x in ("exit", "scale", "hidden")]); e.go("open"); ok("the state says what can go on", e.go("after") == 3 and "cmp and second may run now" in e.out, e); e.go("after", "redo", "ฐาน", "scale,hidden"); ok("two named parts in one run", [c[8:] for c in e.calls() if c[:2] == ["ga1_open.py", "redo"]] == [["ฐาน", "scale,hidden"]], e)
        ok("same part again refused", d.go("after", "redo", "ฐาน", "scale") == 1 and len(did()) == 2, d)
        d = Day(root, lost=[["ฐาน", "exit"]], redo="fails"); d.go("open"); d.go("after", "redo"); ok("failed redo is not repeated by itself", len([c for c in d.calls() if c[1] == "redo"]) == 1 and "missing" in d.out, d); d.w("mem", "MemAvailable: 9000000 kB\n"); d.go("after", "redo"); ok("redo waits for memory", len([c for c in d.calls() if c[1] == "redo"]) == 1, d)
    def mutant2(k, x):
        d = Day(root, drop(k), **({"cmp": {"ต่ำ25": "differs"}} if k == "cmp" else {"second": {"ฐาน": "differs"}} if k == "second" else {})); d.go("open"); d.go("after", "cmp"); k not in ("list", "counts") and d.go("after", "second"); k in ("second", "aftercheck") and d.go("after", "counts")
        if k == "aftercheck": d.set(check=1)
        if k == "model": d.w("probe_de2/gate_aug03/m1_aug03.csv", "y")
        d.go("after", *x); ok(f"guard {k} taken out is noticed", any(c[0] == "pick_note.py" for c in d.calls()), d)
    TAB = "ตารางหลัก"; J = [(clean,), (twice,), (before,), (small,), (rent,), *((fault, k, i) for k in FAULT for i in range(len(FAULT[k]))), *((fault, a, 0, b) for a, b in itertools.combinations(FAULT, 2) if {a, b} != {"toldopen", "freeze"}), *((mutant, k) for k in FAULT), *((ends, r, m) for r in (0, 1, 3, 9, -9, "none") for m in ("full", "part", "nothing", "empty")),
         *((after, l, {}, {}) for l in ([], [[N[0], TAB], [N[0], "exit"], [N[1], TAB], [N[1], "exit"]], [[N[1], TAB], [N[0], "first"]], [[N[2], "exit"], [N[2], "scale"]], [[N[0], "exit"], [N[0], "force"], [N[1], "scale"], [N[2], TAB], [N[2], "exit"]], "broken")), *((after, [], {p: w}, {}) for p in N for w in ("differs", "fails", "quiet")), *((after, [], {}, {p: w}) for p in N for w in ("differs", "quiet")), *((mutant2, k, x) for k, x in (("cmp", ("thin", "1")), ("second", ("list",)), ("list", ("list",)), ("model", ("thin", "1")), ("aftercheck", ("list",))))]
    with cf.ThreadPoolExecutor(int(os.environ.get("JOBS", 3))) as ex:
        for f, j in [(ex.submit(*j), j) for j in J]:
            try: f.result()
            except Exception as e: bad.append(str(j)); print("FAIL", j[0].__name__, j[1:], repr(e), flush=True)
    print("OPEN DAY", "FAIL" if bad else "PASS", n[0] - len(bad), "of", n[0], "checks ·", len(J), "cases"); return bool(bad)


if __name__ == "__main__": sys.exit(main(sys.argv[1]))
