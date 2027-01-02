"""Five-minute files of stocks and oil for GA-1 (SPXUSD_M5, WTIUSD_M5, BCOUSD_M5) from the yearly minute files of pack.py. Order of work: hd_merge.py, pack.py, clock.py, this.
usage: m5.py <folder with SYMBOL_2011.csv .. SYMBOL_2020.csv> <folder with the files in use>  ->  builds each file in memory and compares it with the one in use, value by value
known = first minute at which the close is known: a bar that starts at t is known at t+1, so the five-minute mark is (t//5+1)*5 and the last bar before the mark is kept."""
import hashlib, os, sys, numpy as np
src, used = sys.argv[1:]; bad = 0
for s in ("SPXUSD", "WTIUSD", "BCOUSD"):
    x = np.concatenate([np.loadtxt(os.path.join(src, f"{s}_{y}.csv"), delimiter=",", ndmin=2)[:, :2] for y in range(2011, 2021)]); t, c = x[:, 0].astype(int), x[:, 1]; T = (t // 5 + 1) * 5
    last = np.r_[np.flatnonzero(np.diff(T)), len(T) - 1]; p = os.path.join(used, f"{s}_M5.csv"); z = np.loadtxt(p, delimiter=",", skiprows=1, ndmin=2); got = np.column_stack([T[last], c[last], T[last] - t[last] - 1])
    same = len(got) == len(z) and (got[:, 0] == z[:, 0]).all() and np.allclose(got[:, 1], z[:, 1], rtol=1e-9, atol=0) and (got[:, 2] == z[:, 2]).all(); bad += not same
    print(s, "bars", len(got), "file", len(z), "SAME" if same else "DIFFERENT", "minutes between the last known close and the mark:", *np.unique(got[:, 2]).astype(int), "sha", hashlib.sha256(open(p, "rb").read()).hexdigest()[:16])
sys.exit(bad > 0)
