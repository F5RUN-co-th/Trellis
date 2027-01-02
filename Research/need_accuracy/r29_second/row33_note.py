"""row33_note.py: the note that stands next to the gold result of row 33 (plan 8.21, MA-202) · report only, decides nothing
usage (inside r29/, env R29_PRICE as in the run):  row33_note.py <opened folder of one price> <5 data paths>   |   row33_note.py --selftest
Real gold or made prices is read from start.json beside that folder and cannot be typed (X5-14): without it, or when systems.json says another source, it stops before any price is read.
Prints how many signals of row 33 follow the break and what following every break would have given on the same signals.
Row 33 is calculated again here and must equal the line already written in table.csv, otherwise the program stops. It never opens a price that has no finished table."""
import csv, json, math, os, sys
sys.path.insert(0, os.getcwd())
import numpy as np
import learn as L, real, run29 as R
from sig_more import events


def signals(d, first=2013):
    """→ (minute, side by row 33, side of the break, exit minute), the same selection as run29.cells"""
    q, s = L.r33(d)["", 60]; x = np.array([e[:2] for e in events(d.t, d.P)["ทะลุ"]]); x = x[np.argsort(x[:, 0], kind="stable")]; assert (x[:, 0] == q).all(); p, z = L.pick(q, s, 1.), q + 60; k = (p != 0) & d.cap.open(q) & (z <= d.cap.next(q)); return q[k], p[k], x[k, 1].astype(int), z[k]


def cell(i, name, q, s, z): return dict(id=i, row=33, name=name, pool="O", dec=np.asarray(q, np.int32), s=np.asarray(s, np.int8), out=np.asarray(z, np.int32), kind="plain", first=2013)


def source(folder):
    """→ None for real gold, (seed, effect) for made prices, as the run itself wrote it"""
    p, q = os.path.join(os.path.dirname(os.path.abspath(folder)), "start.json"), os.path.join(folder, "systems.json")
    if not os.path.exists(q): raise SystemExit("STOP this price has no finished table")
    if not os.path.exists(p): raise SystemExit("STOP no start.json beside this folder: it is not known whether this is real gold")
    j, k = (json.load(open(x, encoding="utf-8")) for x in (p, q))
    if "fake" not in j or j["field"] != k["field"] or (j["fake"] is None) != (j["field"] == "ทองจริง"): raise SystemExit("STOP start.json and systems.json do not say the same source")
    return None if j["fake"] is None else (int(j["fake"][0]), float(j["fake"][1]))


def main(a):
    assert len(a) == 6, __doc__; fake = source(a[0])
    csv.field_size_limit(10 ** 9); old = [r for r in csv.DictReader(open(os.path.join(a[0], "table.csv"), encoding="utf-8-sig")) if r["row"] == "33" and r["way"] == "ตาม"]; assert len(old) == 1, len(old)
    w = real.world(*a[1:6], fake=fake); d = L.Data(w.t, w.P, w.V, w.other, w.cal["jobs_min"]); q, s, side, z = signals(d); rows = {r["name"]: r for r in R.table(w, [cell(0, "row 33", q, s, z), cell(1, "follow every break", q, side, z)])[0] if r["way"] == "ตาม"}
    r = rows["row 33"]; bad = [k for k in ("signals", "n", "days", "gross", "net", "low", "se") if not math.isclose(float(old[0][k]), float(r[k]), rel_tol=1e-9, abs_tol=1e-12)]
    if bad: raise SystemExit(f"STOP row 33 differs from the opened table: {[(k, old[0][k], r[k]) for k in bad]}")
    print("row 33 equals the opened table"); print(f"signals that follow the break: {(s == side).mean():.1%} of {len(s)}")
    for n, r in rows.items(): print(f"{n}: trades {r['n']} days {r['days']} · before cost {r['gross']:+.3f} · after $0.39 {r['net']:+.3f} · error {r['se']:.3f}")
    print("report only, not used for any decision")


def selftest():
    """a folder decides the source; nothing typed can turn a rehearsal into an opening"""
    import tempfile
    bad, seen = [], []; ok = lambda t, c: (print("ok  " if c else "FAIL", t), None if c else bad.append(t)); made = "ราคาจำลอง seed 3 แรง 0.05"
    class Read(Exception): pass
    def world(*a, fake=None): seen.append(fake); raise Read
    keep, real.world = real.world, world
    try:
        with tempfile.TemporaryDirectory() as D:
            d = os.path.join(D, "ฐาน"); os.makedirs(d); put = lambda p, j: json.dump(j, open(p, "w", encoding="utf-8")); top, low = os.path.join(D, "start.json"), os.path.join(d, "systems.json")
            with open(os.path.join(d, "table.csv"), "w", encoding="utf-8-sig", newline="") as f: f.write("row,way\n33,ตาม\n")
            def go(*more):
                seen.clear()
                try: main([d, *"12345", *more])
                except Read: return "read"
                except SystemExit as e: return str(e)
                except AssertionError: return "usage"
            ok("no table: stop, no price read", go().startswith("STOP this price") and not seen)
            put(low, dict(field=made)); ok("no start.json: stop, no price read", go().startswith("STOP no start.json") and not seen)
            put(top, dict(field=made, fake=[3, .05])); ok("made prices are read again as the same made prices", go() == "read" and seen == [(3, .05)])
            ok("the source cannot be typed", go("fake", "3", "0.05") == "usage" and not seen)
            for t, j in (("another source in systems.json", dict(field="ทองจริง", fake=None)), ("gold by name, made by number", dict(field=made, fake=None)), ("no number at all", dict(field=made))): put(top, j); ok(t + ": stop, no price read", go().startswith("STOP start.json") and not seen)
            put(top, dict(field="ทองจริง", fake=None)); put(low, dict(field="ทองจริง")); ok("an opened folder is read as real gold", go() == "read" and seen == [None])
    finally: real.world = keep
    print("SELFTEST", "FAIL" if bad else "PASS"); return int(bool(bad))


if __name__ == "__main__": sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:]))
