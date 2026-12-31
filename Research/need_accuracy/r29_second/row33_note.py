"""row33_note.py: the note that stands next to the gold result of row 33 (plan 8.21, MA-202) · report only, decides nothing
usage (inside r29/, env R29_PRICE as in the run):  row33_note.py <opened folder of one price> <5 data paths> [fake <seed> <effect>]
Prints how many signals of row 33 follow the break and what following every break would have given on the same signals.
Row 33 is calculated again here and must equal the line already written in table.csv, otherwise the program stops. It never opens a price that has no finished table."""
import csv, math, os, sys
sys.path.insert(0, os.getcwd())
import numpy as np
import learn as L, real, run29 as R
from sig_more import events


def signals(d, first=2013):
    """→ (minute, side by row 33, side of the break, exit minute), the same selection as run29.cells"""
    q, s = L.r33(d)["", 60]; x = np.array([e[:2] for e in events(d.t, d.P)["ทะลุ"]]); x = x[np.argsort(x[:, 0], kind="stable")]; assert (x[:, 0] == q).all(); p, z = L.pick(q, s, 1.), q + 60; k = (p != 0) & d.cap.open(q) & (z <= d.cap.next(q)); return q[k], p[k], x[k, 1].astype(int), z[k]


def cell(i, name, q, s, z): return dict(id=i, row=33, name=name, pool="O", dec=np.asarray(q, np.int32), s=np.asarray(s, np.int8), out=np.asarray(z, np.int32), kind="plain", first=2013)


def main(a):
    fake = (int(a[7]), float(a[8])) if a[6:7] == ["fake"] else None; assert len(a) == (9 if fake else 6), __doc__
    if not os.path.exists(os.path.join(a[0], "systems.json")): raise SystemExit("STOP this price has no finished table")
    csv.field_size_limit(10 ** 9); old = [r for r in csv.DictReader(open(os.path.join(a[0], "table.csv"), encoding="utf-8-sig")) if r["row"] == "33" and r["way"] == "ตาม"]; assert len(old) == 1, len(old)
    w = real.world(*a[1:6], fake=fake); d = L.Data(w.t, w.P, w.V, w.other, w.cal["jobs_min"]); q, s, side, z = signals(d); rows = {r["name"]: r for r in R.table(w, [cell(0, "row 33", q, s, z), cell(1, "follow every break", q, side, z)])[0] if r["way"] == "ตาม"}
    r = rows["row 33"]; bad = [k for k in ("signals", "n", "days", "gross", "net", "low", "se") if not math.isclose(float(old[0][k]), float(r[k]), rel_tol=1e-9, abs_tol=1e-12)]
    if bad: raise SystemExit(f"STOP row 33 differs from the opened table: {[(k, old[0][k], r[k]) for k in bad]}")
    print("row 33 equals the opened table"); print(f"signals that follow the break: {(s == side).mean():.1%} of {len(s)}")
    for n, r in rows.items(): print(f"{n}: trades {r['n']} days {r['days']} · before cost {r['gross']:+.3f} · after $0.39 {r['net']:+.3f} · error {r['se']:.3f}")
    print("report only, not used for any decision")


if __name__ == "__main__": main(sys.argv[1:])
