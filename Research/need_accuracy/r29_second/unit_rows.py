"""which formulas change when the log of a currency or of silver is no longer taken twice (plan 8.26). simulated gold only, prints no profit and no direction
usage, in the folder r29: unit_rows.py <seed> <M1> <data> <fx.npz> <ag.npz> <cot_gold.csv>      fixed rules; exit 1 when a row that reads none of these markets changes"""
import os, sys
import numpy as np
sys.path[:0] = [os.getcwd()]
import false_find as FF, real, run29 as R
TWICE = ("eurusd", "usdjpy", "silver")
READ = {70, 72, 74, 78, 81, 82, 83, 84, 90, 181, 189, 202, 213, 241, 297, 309}                 # rows whose signal code names one of the three markets


def main(seed, files):
    base = FF.Base(files); w = base.world(seed); old = base.world(seed); old.other = {k: (v[0], np.log(v[1])) if k in TWICE else v for k, v in old.other.items()}
    with FF.only("O"): a, b = R.cells(w), R.cells(old)
    assert [c["name"] for c in a] == [c["name"] for c in b] and len(a) > 300; out = {}
    for x, y in zip(a, b):
        p, q = ({(int(t), int(z)): int(s) for t, z, s in zip(c["dec"], c["out"], c["s"])} for c in (x, y)); same = sum(q.get(k) == s for k, s in p.items()); all_ = len(p.keys() | q.keys()); n = out.setdefault(x["row"], [0, 0, 1.]); n[0] += 1; n[1] += same < all_; n[2] = min(n[2], same / max(all_, 1))
    moved = {r: v for r, v in sorted(out.items()) if v[1]}; print(len(a), "formulas,", len(out), "rows,", len(moved), "rows change")
    for r, (n, k, s) in moved.items(): print(f"row {r}: {k} of {n} formulas change, least same signals {s:.1%}")
    odd = sorted(set(moved) - READ); print("rows that should not change but do:", odd or "none"); return 1 if odd else 0


if __name__ == "__main__": sys.exit(main(int(sys.argv[1]), sys.argv[2:7]))
