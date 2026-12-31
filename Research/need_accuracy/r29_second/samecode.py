"""samecode.py: does the corrected code (rows 225 and 331) give the same numbers for the sets whose old results are kept? (r29_false_find_plan.md 8.16) · made-up prices
run inside r29/ of the code to be checked; any call of the two changed signal files outside the gate's own empty replacements stops the program; the proof is the equal raw numbers
  samecode.py I raw <world> <world + 1> <out.jsonl> <parts> <5 data>               same output as splitI.py raw, to be compared with the old code
  samecode.py plant <kind> <seed,seed> <plant.json> <old size.json> <old folder> <5 data>   every stored number of the old line must be the same bits"""
import glob, json, os, runpy, sys
sys.path.insert(0, os.getcwd())
import false_find as F


def stop(*a, **k): raise SystemExit("STOP a changed signal file was called")


F.SIGNALS = (stop, F.SIGNALS[1], stop, F.SIGNALS[3]); F.R.sig_clock.signals = F.R.sig_more.signals = stop
F.R.sig_clock.no_auction = F.R.sig_more.voters = F.R.sig_more.trend = F.R.sig_more.events = stop
assert F.START == F.NEW, ("this is not the corrected code", F.START, F.NEW)
print("code", F.START, "changed signal files are blocked", flush=True)
if sys.argv[1] == "I":
    s = os.path.join(os.path.dirname(os.path.abspath(__file__)), "splitI.py"); sys.argv = [s, *sys.argv[2:]]; runpy.run_path(s, run_name="__main__")
else:
    kind, seeds, cells, size, old = sys.argv[2:7]; F.R.limit_memory(8); base = F.Base(sys.argv[7:12]); p = json.load(open(cells, encoding="utf-8"))[kind]; x = json.load(open(size, encoding="utf-8"))[kind]["size"]; assert p["pool"] == "I", p
    was = {}
    for f in glob.glob(os.path.join(old, f"plant_{kind}_*.jsonl")):
        for r in map(json.loads, open(f, encoding="utf-8")): was[r["seed"]] = r
    bad = 0
    for s in map(int, seeds.split(",")):
        a, b = json.loads(json.dumps(dict(F.planted(base, p, s, x), size=x, cell=p["name"]))), was[s]; assert b["code"] == F.OLD, b["code"]; keys = sorted(set(a) | set(b) - {"seed", "code", "seconds"}); d = [(k, a.get(k), b.get(k)) for k in keys if repr(a.get(k)) != repr(b.get(k))]; bad += bool(d); print(kind, s, "old code", b["code"], "numbers", len(keys), "different", d, flush=True)
    print("SAME" if not bad else "DIFFERENT"); sys.exit(bool(bad))
