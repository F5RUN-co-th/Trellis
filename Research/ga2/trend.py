"""trend.py --selftest : is the profit of a learned cell more than knowing which way gold went that year? (ga2_plan.md, line 37, S-01, T-01 to T-03)
apart(day, year, s, r): one row for each trade of the main test, chosen one at a time with the stop. day, year = server day and year of the bar of entry; s = +1 bought, -1 sold, on the side that is read; r = result of BUYING from the bar of entry to the planned exit, no stop, before cost
It only describes: it fails no cell, and `rest` is not a profit, because the profit of a column that leans to one side is taken out too. A trend that turns inside a year stays in"""
import sys
import numpy as np
from scipy.stats import t as student


def apart(day, year, s, r):
    day, year = np.asarray(day), np.asarray(year); s, r = np.asarray(s, float), np.asarray(r, float); N = len(s)
    assert N and len(day) == len(year) == len(r) == N and np.isin(s, (-1, 1)).all() and np.isfinite(r).all(), "a trade without a side or a result"
    ys, y = np.unique(year, return_inverse=True); ds, d = np.unique(day, return_inverse=True); n = np.bincount(y); mean = lambda v: (np.bincount(y, v) / n)[y]; D = len(ds)
    assert len(np.unique(np.c_[d, y], axis=0)) == D, "one day in two years"
    e = (s - mean(s)) * (r - mean(r)); rest = e.sum() / N; u = np.bincount(d, e - mean(e)); se = np.sqrt((u * u).sum() * D / (D - 1)) / N if D > 1 else np.nan
    wide = student.ppf(.975, D - 1) * se if D > 1 else np.nan; whole = (s * r).sum() / N; low, high = rest - wide, rest + wide
    read = "ไม่อ่าน: น้อยกว่า 30 วัน" if D < 30 else "ไม่อ่าน: กำไรขึ้นกับ stop" if whole <= 0 else "มีส่วนที่ไม่ใช่แนวโน้มของปี" if low > 0 else "กำไรมาจากแนวโน้มของปี" if high <= 0 else "แยกไม่ออกว่าเป็นสัญญาณหรือแนวโน้มของปี"
    return dict(n=N, days=D, whole=float(whole), rest=float(rest), se=float(se), low=float(low), high=float(high), read=read, bought={int(a): float(b) for a, b in zip(ys, np.bincount(y, s > 0) / n)})


def selftest(f=apart, say=print):
    bad = []; g = np.random.default_rng(5); k = 4; per = 60
    def ok(name, x): bad.extend([] if x else [name]); say(("ok   " if x else "FAIL ") + name)
    def world(edge, p, drift, days=per, years=8):
        q = np.repeat(np.arange(years), days * k); d = np.repeat(np.arange(years * days), k); mu = drift * g.choice([-1, 1], years); s = np.where(g.random(len(q)) < np.where(mu > 0, p, 1 - p)[q], 1, -1); return d, 2013 + q, s, mu[q] + edge * s + .5 * g.normal(size=years * days)[d] + .75 ** .5 * g.normal(size=len(q))
    d, y, s, r = world(.1, .7, .1); o = (np.arange(len(d)) % k == 0) | (y > 2015) | (g.random(len(d)) < .4); d, y, s, r = d[o], y[o], s[o], r[o]          # years with few and with many trades
    a = f(d, y, s, r); N = len(s)
    slow = (sum(x * z for x, z in zip(s, r)) - sum(((s[y == q] > 0).sum() - (s[y == q] < 0).sum()) * r[y == q].mean() for q in range(2013, 2021))) / N; ok("the same as all profit less the net side of each year", abs(a["rest"] - slow) < 1e-12 and abs(a["whole"] - (s * r).mean()) < 1e-12 and a["n"] == N)
    v = [[] for _ in range(d[-1] + 1)]
    for q in range(2013, 2021):
        i = np.flatnonzero(y == q); ms, mr = s[i].mean(), r[i].mean(); e = [(s[j] - ms) * (r[j] - mr) for j in i]; m = sum(e) / len(e); [v[d[j]].append(x - m) for j, x in zip(i, e)]
    se = (sum(sum(x) ** 2 for x in v) * len(v) / (len(v) - 1)) ** .5 / N; ok("error and range, one day at a time", abs(a["se"] - se) < 1e-12 and a["days"] == len(v) and abs(a["high"] - a["rest"] - student.ppf(.975, len(v) - 1) * se) < 1e-12 and abs(a["rest"] - a["low"] - (a["high"] - a["rest"])) < 1e-12)
    b = f(d, y, -s, r); ok("the other side is exactly the negative", abs(a["rest"] + b["rest"]) < 1e-15 and abs(a["se"] - b["se"]) < 1e-15 and abs(a["whole"] + b["whole"]) < 1e-15)
    o = g.permutation(N); c = f(d[o], y[o], s[o], r[o]); ok("the order of the trades does not matter", abs(c["rest"] - a["rest"]) < 1e-12 and abs(c["se"] - a["se"]) < 1e-12)
    ok("share bought, by year", a["bought"] == {q: float((s[y == q] > 0).mean()) for q in range(2013, 2021)})
    one = np.where(y % 2, 1, -1); c = f(d, y, one, one * .2 + r * .01); ok("one side all year: nothing is left", abs(c["rest"]) < 1e-15 and c["whole"] > .1 and c["low"] <= 0 <= c["high"])
    R = [f(*world(0, .8, .2)) for _ in range(1200)]; x = np.array([q["low"] > 0 for q in R]).mean(); m = np.mean([q["rest"] for q in R]); w = np.mean([q["whole"] for q in R]); ok(f"only trend: profit {w:.3f}, left {m:.4f}, lower end above 0 in {100 * x:.1f}%", w > .1 and abs(m) < .003 and .012 < x < .04)
    sd = np.std([q["rest"] for q in R]); ok("the error is the spread between worlds", .93 < np.mean([q["se"] for q in R]) / sd < 1.07)
    E = [f(*world(.1, .7, .1)) for _ in range(300)]; ok("trend and signal: the signal is found", np.mean([q["low"] > 0 for q in E]) > .8 and np.mean([q["rest"] for q in E]) < .1)
    yes = f(*world(.4, .5, .0)); no = f(*world(-.4, .8, .8)); mid = next(q for q in R if q["whole"] > 0 and q["low"] <= 0 < q["high"]); ok("three readings", yes["read"] == "มีส่วนที่ไม่ใช่แนวโน้มของปี" and no["whole"] > 0 and no["high"] <= 0 and no["read"] == "กำไรมาจากแนวโน้มของปี" and mid["read"].startswith("แยกไม่ออก"))
    ok("profit that needs the stop is not read", f(*world(-.4, .5, .0))["read"].endswith("stop")); z = world(.4, .5, 0., 29, 1); z2 = world(.4, .5, 0., 30, 1); ok("under 30 days is not read", "30 วัน" in f(*z)["read"] and "30 วัน" not in f(*z2)["read"])
    def stops(*q):
        try: f(*q); return False
        except AssertionError: return True
    h = s.copy(); h[3] = 0; n = r.copy(); n[3] = np.nan; t = y.copy(); t[1] = 2014; ok("no side, no result, or one day in two years: stops", stops(d, y, h, r) and stops(d, y, s, n) and stops(d, t, s, r) and stops([], [], [], []))
    return bad


if __name__ == "__main__":
    assert sys.argv[1:] == ["--selftest"], __doc__; b = selftest(); print("TREND", "FAIL " + str(b) if b else "PASS"); sys.exit(bool(b))
