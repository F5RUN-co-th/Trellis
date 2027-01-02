"""worlds_d.py <same|turn|none> <first seed> <number> [lean] [day of the turn] : D1-D4 on made-up prices of 2012-2020, real settings of the trees, before gold. Not gold: says only whether the comparison works
same = the features lean the same way all nine years (no way of teaching may be found better than the base by luck) · turn = they lean the other way from 1 June 2016 or the day given (teaching on new days should be seen) · none = nothing to know
one line per seed and cell: difference to the base per decision day at $0.39, its error, and the result of the new way alone, one trade at a time. Stops at the file stop_worlds"""
import os, sys, time
import numpy as np
import more as M, teach as T
from test_teach import World, day_of
FROM, COST = day_of("2014-01-01"), .39


def per_day(day, x):
    u, f = np.unique(day, return_inverse=True); s = np.bincount(f, x); return s, np.bincount(f)


def compare(b, dd, base, new, top=.05):
    """-> (mean difference per decision day, error, t), (mean per trade at $0.39, error) of the new way. Every decision where both have a model and a price; not chosen = 0"""
    live = lambda s: np.isin(b.day, np.unique(b.day[s != 0])); pick = lambda s: np.where(np.abs(s) >= 1 - top - 1e-12, np.sign(s), 0).astype(int); got = lambda v: np.where(v > 0, dd.g[1], dd.g[-1]) - COST
    k = np.flatnonzero((b.day >= FROM) & b.ok & dd.ok & live(base) & live(new)); p, n = pick(base)[k], pick(new)[k]; d = np.where(n != 0, got(pick(new))[k], 0.) - np.where(p != 0, got(pick(base))[k], 0.); s, _ = per_day(b.day[k], d); e = s.std(ddof=1) / len(s) ** .5; r = k[n != 0]; v = n[n != 0]
    i = T.one(b.q[r], np.where(v > 0, dd.free[1][r], dd.free[-1][r]), np.zeros(len(r), int)); g = got(pick(new))[r[i]]; c, m = per_day(b.day[r[i]], g); a = g.mean(); w = float(np.sqrt(((c - m * a) ** 2).sum() * len(c) / (len(c) - 1)) / len(g)); return (float(s.mean()), float(e), float(s.mean() / e) if e else 0.), (float(a), w, len(g))


def main(kind, first, number, lean=.5, when="2016-06-01"):
    for seed in range(int(first), int(first) + int(number)):
        if os.path.exists("stop_worlds"): print("stopped by file"); return 3
        t0 = time.time(); w = World(seed, "2012-01-02", "2021-01-01", day_of(when) if kind == "turn" else None, 0. if kind == "none" else float(lean)); b = T.Base(w); dd = T.Daily(w.desk, w.cap, b.q); base = b.yearly(); s4, alarms, trains = T.watched(b, dd)
        for name, s in (("base", base), ("D1", b.yearly(last=250)), ("D2", b.yearly(half=250)), ("D3", b.quarterly()), ("D4", s4)): (d, e, x), (a, v, n) = compare(b, dd, base, s); print(f"{kind} seed {seed} {name} | diff {d:+.4f} error {e:.4f} t {x:+.2f} | alone {a:+.4f} error {v:.4f} trades {n}" + (f" | alarms {len(alarms)} " + " ".join(str(np.datetime64(int(v), "D")) for v in alarms) if name == "D4" else ""), flush=True)
        (d, e, x), _ = compare(b, dd, b.yearly(last=250), s4); print(f"{kind} seed {seed} D4-D1 | diff {d:+.4f} error {e:.4f} t {x:+.2f}")
        print(f"{kind} seed {seed} done {time.time() - t0:.0f} s", flush=True)
    print("WORLDS DONE"); return 0


if __name__ == "__main__": sys.exit(main(*sys.argv[1:]))
