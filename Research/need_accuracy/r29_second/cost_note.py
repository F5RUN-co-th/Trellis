"""What Win may choose from when the true monthly cost of the machine is given after the freeze (r29_worth_plan.md 4.3).
usage: cost_note.py <folder of the opening, all three prices> <dollars per month> | cost_note.py --selftest
Changes no frozen file: worth.final takes the cost from worth.WIN_COST, set here in memory; everything is read from the saved tables.
Must run where the code is the code of the opening day (ga1_open.started stops otherwise). Not used after the opening: `open_day.sh after list <dollars>` calls pick_note.py, which holds the rules of sections 12 and 13. This file keeps the older rules, for reading only."""
import contextlib, io, json, os, sys, tempfile
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path[:0] = [os.path.join(R, "r29"), os.path.join(R, "..", "..", "Scripts")]
import ga1_open as G, worth


def note(out, cost):
    """prints the list and returns its names in order"""
    if not (cost > 0 and worth.WIN_COST is None): raise SystemExit("STOP the cost must be above zero, and the frozen code must hold no cost of its own")
    j = G.started(out); before = [y[0] for y in G.candidates(out)]; no = []; worth.WIN_COST = cost
    try:
        new = G.candidates(out, no); after = [y[0] for y in new]
        if not set(after) <= set(before): raise SystemExit("STOP a cost can only take away")
        print(f"[{j['field']}] cost ${cost:g} a month · could be chosen before: {len(before)} · now: {len(after)} · this order replaces the one in report.md and in the chance table")
        for i, y in enumerate(new, 1): print(f"[{j['field']}] {i}. {y[0]}: {worth.first_line(y[5], y[7], cost)}{y[6]}")
        for n in before:
            if n not in after: print(f"[{j['field']}] OUT", *([x for x in no if x.startswith(n + ": ")] or [n]))
    finally: worth.WIN_COST = None
    return after


def selftest():
    """made tables: system S earns $200-260 a year, B $400-470, A $1000-1400; all other answers are good at every price"""
    import numpy as np
    z = np.zeros(0); base = worth.assess([], z, z, z, ([], []), ([], []), worth.REAL, 1., 2., G.G5.YES, None, G.G5.datetime(2015, 1, 1), G.G5.datetime(2021, 1, 1), more=False); bad = []
    good = lambda lo, hi: dict(base, n=7000, days=1500, each=.4, late=.4, skip=G.G5.YES, real=worth.REAL, chance=G.G5.YES, short=0, broke=0, starts=72, group={}, steady=worth.STEADY, untagged=0, cost=.39, gold=G.BASE, income=[lo, (lo + hi) / 2, hi])
    S = {"S": good(200., 260.), "B": good(400., 470.), "A": good(1000., 1400.)}; none = dict(good(0., 0.), real="บอกไม่ได้"); ok = lambda n, c: (print("ok  " if c else "FAIL", n, flush=True), bad.extend([] if c else [n]))
    with tempfile.TemporaryDirectory() as T:
        for n, _ in G.PRICES:
            d = os.path.join(T, n); os.makedirs(d); open(os.path.join(d, "table.csv"), "w", encoding="utf-8").write(",".join(["ที่มา", *G.COLS, "late1", "late2", "sec5", "goal", "worth"]) + "\n")
            json.dump(dict(systems={k: dict(worth=S.get(k, none), net=.4, lo39=.2) for k in G.run29.SYSTEMS}), open(os.path.join(d, "systems.json"), "w", encoding="utf-8"))
        put = lambda state: json.dump(dict(field="made", fake=[0, 0], quick=True, state=state), open(os.path.join(T, "start.json"), "w", encoding="utf-8")); put(G.ours())
        def run(cost):
            t = io.StringIO()
            with contextlib.redirect_stdout(t): r = note(T, cost)
            return [x[-1] for x in r], t.getvalue()
        for cost, want in ((5, "SBA"), (15, "SBA"), (20, "BAS"), (30, "BA"), (35, "AB"), (50, "A"), (200, "")):
            r, t = run(cost); ok(f"${cost}: {r}", "".join(r) == want and t.count(" OUT ") == 3 - len(want) and all(f"${cost:g}" in x for x in t.splitlines() if " OUT " in x) and all(f"ที่ ${cost:g} ต่อเดือน" in x for x in t.splitlines() if " OUT " not in x and "could be chosen" not in x) and "[made]" in t and worth.WIN_COST is None)
        for name, state in (("other code", {k: "x" for k in G.ours()}),):
            put(state)
            try: run(20); ok(name + " stops", False)
            except SystemExit as e: ok(name + " stops", "STOP" in str(e))
        for c in (0, -5):
            try: run(c); ok(f"cost {c} stops", False)
            except SystemExit: ok(f"cost {c} stops", True)
    print("SELFTEST", "FAIL" if bad else "PASS"); return bool(bad)


if __name__ == "__main__": sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else 0 if note(sys.argv[1], float(sys.argv[2])) is not None else 1)
