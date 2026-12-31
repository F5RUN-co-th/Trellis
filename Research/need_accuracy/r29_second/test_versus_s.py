"""versus_s by hand, against a plain copy written with calendar dates, and with faults on purpose
usage: test_versus_s.py [mutants]"""
import sys, os, math, types, pickle, subprocess, datetime as dt
import numpy as np
from scipy.integrate import quad

QUIET = "mutants" in sys.argv
D0 = dt.date(1970, 1, 1)


def world(s, b):
    """trades given as (date, minute of the day, net39, net28); returns t and the two lists; every trade enters a day earlier"""
    t = sorted({(d - D0).days * 1440 + m for d, m, *_ in s + b} | {(d - D0).days * 1440 + m - 1440 for d, m, *_ in s + b})
    at = {a: i for i, a in enumerate(t)}
    f = lambda z: [(at[(d - D0).days * 1440 + m - 1440], at[(d - D0).days * 1440 + m], 1, 99., x, y, 0) for d, m, x, y in z]
    return np.array(t), f(b), f(s)


def each(first, n, step, x, y=None):
    return [(first + dt.timedelta(i * step), 600, x, x if y is None else y) for i in range(n)]


def plain(V, t, b, s, f):
    """dates from the calendar, sums in dictionaries"""
    day, week = {}, {}
    for z, v in ((s, 1), (b, -1)):
        for r in z:
            d = D0 + dt.timedelta(minutes=0, days=int(t[r[1]]) // 1440)
            day[d] = day.get(d, 0) + v * r[f]
            week[d.isocalendar()[:2]] = week.get(d.isocalendar()[:2], 0) + v * r[f]
    w, n = [], []
    for z in (day, week):
        a = [x for x in z.values() if abs(x) > 1e-6]
        n.append(len(a))
        w.append(math.inf if len(a) < 30 else math.sqrt(sum(x * x for x in a) * len(a) / (len(a) - 1)) * crit(len(a) - 1))
    tot = sum(day.values())
    return [tot / 6, *n, max(w) / 6, (tot - max(w)) / 6, (tot + max(w)) / 6]


KNOWN = {}
def crit(df):
    """two-sided t value by halving the step on the density itself, no table"""
    if df not in KNOWN:
        c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
        up = lambda x: quad(lambda u: c * (1 + u * u / df) ** (-(df + 1) / 2), x, math.inf, epsabs=1e-16, epsrel=1e-11)[0]
        lo, hi = 1., 20.
        for _ in range(60):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if up(m) > .004 / 61 / 2 else (lo, m)
        KNOWN[df] = lo
    return KNOWN[df]


def tests(V):
    bad, cnt = [], [0]

    def eq(name, a, b):
        cnt[0] += 1
        try:
            a_, b_ = np.asarray(a, float), np.asarray(b, float)
            ok = a_.shape == b_.shape and np.allclose(a_, b_, atol=1e-6, rtol=0)
        except (TypeError, ValueError):
            ok = a == b
        if not ok: bad.append(name)
        if not QUIET: print("ok  " if ok else "FAIL", name, "" if ok else (a, b))

    val = lambda r: [r[k] for k in ("total", "days", "weeks", "wide", "lo", "hi")]
    go = lambda s, b: V.versus(*world(s, b))
    mon = dt.date(2015, 1, 5)                                 # a Monday
    inf = math.inf
    # 30 Mondays, S one dollar more each: total 30, squares 30, error sqrt(30*30/29), days = weeks = 30
    c29 = crit(29); w = math.sqrt(900 / 29) * c29
    r = go(each(mon, 30, 7, 1.), [])
    eq("30 periods", val(r["39"]), [5, 30, 30, w / 6, (30 - w) / 6, (30 + w) / 6]); eq("30 periods: helps", r["say"], "ช่วยจริง")
    eq("smallest size found", r["find"], (w + .84 * math.sqrt(900 / 29)) / 6)
    r = go(each(mon, 29, 7, 1.), [])
    eq("29 periods: endless", val(r["39"]), [29 / 6, 29, 29, inf, -inf, inf]); eq("29 periods: cannot tell", (r["say"], r["find"]), ("บอกไม่ได้", inf))
    r = go([], each(mon, 30, 7, 1.))
    eq("B better", val(r["39"]), [-5, 30, 30, w / 6, (-30 - w) / 6, (-30 + w) / 6]); eq("B better: does not help", r["say"], "ไม่ช่วย")
    # both trade the same days: 3 - 2 = 1
    eq("S minus B", val(go(each(mon, 30, 7, 3.), each(mon, 30, 7, 2.))["39"]), [5, 30, 30, w / 6, (30 - w) / 6, (30 + w) / 6])
    # 29 real differences + one day where S and B earn the same: that day does not count
    x = each(mon + dt.timedelta(700), 1, 1, 4.)
    eq("a day that cancels is no period", val(go(each(mon, 29, 7, 1.) + x, x)["39"])[1:4], [29, 29, inf])
    for v, k in ((.9e-6, 29), (1.1e-6, 30)):
        eq(f"difference {v}", val(go(each(mon, 29, 7, 1.) + each(mon + dt.timedelta(700), 1, 1, v), [])["39"])[1], k)
    # Monday +2, Tuesday -2: two days, no week
    y = [(mon, 600, 2., 2.), (mon + dt.timedelta(1), 600, -2., -2.)]
    eq("a week that cancels", val(go(y, [])["39"])[:3], [0, 2, 0])
    # Mon 31 Dec 2018, Tue 1 Jan 2019, Sun 6 Jan = one week (7 to 13 Jan the next)
    d = lambda y, m, k, h=600: (dt.date(y, m, k), h, 1., 1.)
    eq("week across the new year", val(go([d(2018, 12, 31), d(2019, 1, 1), d(2019, 1, 6)], [])["39"])[1:3], [3, 1])
    eq("Sunday and Monday are two weeks", val(go([d(2019, 1, 6), d(2019, 1, 7)], [])["39"])[1:3], [2, 2])
    eq("Sunday 23:59 and Monday 00:00", val(go([d(2019, 1, 6, 1439), d(2019, 1, 7, 0)], [])["39"])[1:3], [2, 2])
    eq("Monday to Sunday is one week", val(go(each(dt.date(2019, 1, 7), 7, 1, 1.), [])["39"])[1:3], [7, 1])
    # one trade per day, closed the day after it was opened: the day of the exit counts (Mon exit, Sun entry)
    eq("day of the exit", val(go([d(2019, 1, 7), d(2019, 1, 8)], [])["39"])[2], 1)
    # Monday to Friday +1 for 30 weeks: days 150 (squares 150), weeks 30 of 5 (squares 750). weeks are wider
    five = [q for k in range(5) for q in each(mon + dt.timedelta(k), 30, 7, 1.)]
    r = go(five, []); w5 = math.sqrt(750 * 30 / 29) * c29
    eq("weeks wider", val(r["39"]), [25, 150, 30, w5 / 6, (150 - w5) / 6, (150 + w5) / 6])
    # Monday +3, Tuesday -2: days 60 (squares 390), weeks 30 of 1. days are wider; smallest size uses the 30 weeks
    r = go(each(mon, 30, 7, 3.) + each(mon + dt.timedelta(1), 30, 7, -2.), []); w6 = math.sqrt(390 * 60 / 59) * crit(59)
    eq("days wider", val(r["39"]), [5, 60, 30, w6 / 6, (30 - w6) / 6, (30 + w6) / 6]); eq("smallest size, fewer weeks than days", r["find"], (w6 + .84 * w6 / c29) / 6)
    # 40 days in 8 weeks: weeks too few
    r = go([q for k in range(5) for q in each(mon + dt.timedelta(k), 8, 7, 1.)], [])
    eq("enough days, too few weeks", val(r["39"])[1:4], [40, 8, inf])
    V.OPT["short"] = 1
    eq("same, other reading", V.versus(*world([q for k in range(5) for q in each(mon + dt.timedelta(k), 8, 7, 1.)], []))["39"]["wide"], math.sqrt(40 * 40 / 39) * crit(39) / 6)
    V.OPT["short"] = 0
    # the two costs: both sides of zero must agree
    eq("only at .28", go(each(mon, 30, 7, .0, 1.), [])["say"], "บอกไม่ได้")
    eq("only at .39", go(each(mon, 30, 7, 1., .0), [])["say"], "บอกไม่ได้")
    eq("opposite at the two costs", go(each(mon, 30, 7, -1., 1.), [])["say"], "บอกไม่ได้")
    r = go(each(mon, 30, 7, 1., 2.), []); eq("each cost its own money", [r["39"]["total"], r["28"]["total"]], [5, 10])
    eq("smallest size is that of .39", r["find"], (w + .84 * math.sqrt(900 / 29)) / 6)      # .28 would give twice this
    b = lambda lo, hi: dict(lo=lo, hi=hi)
    eq("borders at exactly zero", [V.verdict(b(0, 1), b(1, 2)), V.verdict(b(-1, 0), b(-1, 0)), V.verdict(b(-1, 0), b(-1, 1e-9)), V.verdict(b(1e-9, 1), b(1e-9, 1))],
       ["บอกไม่ได้", "ไม่ช่วย", "บอกไม่ได้", "ช่วยจริง"])
    r = go(each(mon, 40, 7, 1.), each(mon, 40, 7, 1.)); eq("S equal to B", (val(r["39"])[:3], r["say"]), ([0, 0, 0], "บอกไม่ได้"))
    r = go([], []); eq("no trades at all", (val(r["39"])[:3], r["say"]), ([0, 0, 0], "บอกไม่ได้"))
    V.OPT["show"] = 1; r = go(each(mon, 30, 7, 1.), [])["39"]; eq("total and wide over six years", [r["total"], r["wide"], r["lo"]], [30, w, (30 - w) / 6])
    V.OPT["show"] = 2; r = go(each(mon, 30, 7, 1.), [])["39"]; eq("all over six years", [r["total"], r["wide"], r["lo"]], [30, w, 30 - w]); V.OPT["show"] = 0
    V.OPT["finddf"] = 1; eq("smallest size, other degrees", go(each(mon, 30, 7, 1.), [])["find"], (w + .84 * w / crit(30)) / 6); V.OPT["finddf"] = 0
    # random lists against the copy with calendar dates
    rng, off, say = np.random.default_rng(2), 0, set()
    for k in range(60):
        z = []
        for n in rng.integers(20, 500, 2):
            q = rng.integers(0, 2190 if k % 2 else 260, n)
            v = rng.normal((k % 5 - 2) * .8 * (1 if not z else -1), 2, n)
            z.append([(dt.date(2015, 1, 1) + dt.timedelta(int(a)), int(m), float(x), float(x) + .11) for a, m, x in zip(q, rng.integers(0, 1440, n), v)])
        t, bb, ss = world(*z)
        r = V.versus(t, bb, ss); say.add(r["say"])
        off += any(not np.allclose(val(r[c]), plain(V, t, bb, ss, f), atol=1e-6) for c, f in (("39", 4), ("28", 5)))
    eq("60 random pairs of lists that differ from the calendar copy", off, 0); eq("all three answers occurred", len(say), 3)
    return bad, cnt[0]


import versus_s
if not QUIET:
    bad, cnt = tests(versus_s)
    # whole program, files in and out
    mon = dt.date(2015, 1, 5); t, b, s = world(each(mon, 30, 7, 1.), each(mon, 3, 7, 5.))
    for f, z in (("v_in", dict(t=t)), ("v_b", dict(system={("ก", "A"): [], ("ก", "B"): b, ("ข", "B"): s})),
                 ("v_s", dict(system={("ก", "S", 0): s, ("ก", "S", 1): [], ("ข", "S", 0): s, ("ข", "S", 2): b}))):
        pickle.dump(z, open(f + ".pkl", "wb"))
    r = subprocess.run([sys.executable, "-B", "versus_s.py", "v_in.pkl", "v_b.pkl", "v_s.pkl", "v_out.pkl"], capture_output=True, env=dict(os.environ, PYTHONIOENCODING="utf8"))
    z = pickle.load(open("v_out.pkl", "rb"))
    good = r.returncode == 0 and z == {"ก": versus_s.versus(t, b, s), "ข": versus_s.versus(t, s, s)} and list(z["ก"]) == ["say", "find", "39", "28"] and abs(z["ก"]["39"]["total"] - 15 / 6) < 1e-9
    print("ok  " if good else "FAIL", "whole program, exit", r.returncode); cnt += 1; bad += [] if good else ["whole program"]
    for f in ("v_in", "v_b", "v_s", "v_out"): os.remove(f + ".pkl")
    print("checks", cnt, "failed", len(bad)); sys.exit(int(len(bad) > 0))

src = open("versus_s.py", encoding="utf8").read()
MUT = {"nothing broken": ("", ""), "week starts on Sunday": ("(day + 3) // 7", "(day + 4) // 7"), "week starts on Thursday": ("(day + 3) // 7", "day // 7"),
       "day of the entry": ("[r[1] for r in s] + [r[1] for r in b]", "[r[0] for r in s] + [r[0] for r in b]"), "B minus S": ("max(w)\n", "max(w)\n    total = -total\n"),
       "mean taken away": ("(a ** 2).sum()", "((a - a.mean()) ** 2).sum()"), "n - 1 forgotten": ("* n / (n - 1)) *", ") *"), "one-sided t": ("SHARE / 2, df", "SHARE, df"),
       "59 claims": ("0.004 / 61", "0.004 / 59"), "zero periods counted": ("return a[np.abs(a) > ZERO]", "return a"), "endless below 31": ("n < LEAST", "n <= LEAST"),
       "endless below 29": ("n < LEAST", "n < LEAST - 1"), "narrower range": ("float(money.sum()), max(w)", "float(money.sum()), min(w)"), "one cost for the answer": ('verdict(r["39"], r["28"])', 'verdict(r["39"], r["39"])'),
       "one cost for both": ('("28", 5)', '("28", 4)'), "zero counts as helping": ('a["lo"] > 0 and b["lo"] > 0', 'a["lo"] >= 0 and b["lo"] >= 0'), "zero not counted as not helping": ('a["hi"] <= 0 and', 'a["hi"] < 0 and'),
       "five years": ("0.004 / 61, 6,", "0.004 / 61, 5,"), "smallest size at .28": ('smallest(r["39"])', 'smallest(r["28"])'),
       "smallest size with the larger number": ("n = min(k", "n = max(k"), "days only": ("w = [half(days), half(weeks)]", "w = [half(days)] * 2")}
for name, (a, b) in MUT.items():
    assert not a or src.count(a) == 1, name
    m = types.ModuleType("m"); exec(compile(src.replace(a, b) if a else src, "mutant", "exec"), m.__dict__)
    try: bad, _ = tests(m)
    except Exception as e: bad = [f"stopped: {type(e).__name__}"]
    print(f"{name}: {len(bad)} failed", bad[:3], flush=True)
