"""trend.py --selftest : is the profit of a learned cell more than knowing which way gold went that year? (ga2_plan.md, line 37, S-01, T-01 to T-03)
apart(day, s, r, own, gain): one row for each trade of the main test of the side that is read, chosen one at a time with the stop (the other side of a cell has its own trades). day = server day of the bar of entry, days since 1970 (trades.Desk.day); s = +1 bought, -1 sold; r = result of BUYING from the bar of entry to the planned exit, no stop, before cost; own = the same of the side taken, asked from Desk.both on its own, so a wrong r or s stops; gain = average profit of this side in the main test after $0.39, with the stop
Read in this order: under 30 days, no profit in the main test, profit that needs the stop, then the three readings
It only describes: it fails no cell, and `rest` is not a profit, because the profit of a column that leans to one side is taken out too. A trend that turns inside a year stays in"""
import sys
import numpy as np
from scipy.stats import t as student


def apart(day, s, r, own, gain):
    day = np.asarray(day, np.int64); s, r, own = (np.asarray(x, float) for x in (s, r, own)); N = len(s)
    assert N and len(day) == len(r) == len(own) == N and np.isin(s, (-1, 1)).all() and np.isfinite(r).all() and np.isfinite(gain), "a trade without a side or a result"
    assert np.allclose(s * r, own, rtol=0, atol=1e-9), "r is not the result of buying, or s is not the side taken"
    year = day.astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970; assert year.min() >= 2012 and year.max() <= 2020, "day is not a day of 2012-2020"
    ys, y = np.unique(year, return_inverse=True); ds, d = np.unique(day, return_inverse=True); n = np.bincount(y); mean = lambda v: (np.bincount(y, v) / n)[y]; D = len(ds)
    e = (s - mean(s)) * (r - mean(r)); rest = e.sum() / N; u = np.bincount(d, e - mean(e)); se = np.sqrt((u * u).sum() * D / (D - 1)) / N if D > 1 else np.nan
    wide = student.ppf(.975, D - 1) * se if D > 1 else np.nan; whole = (s * r).sum() / N; low, high = rest - wide, rest + wide
    read = "ไม่อ่าน: น้อยกว่า 30 วัน" if D < 30 else "ไม่อ่าน: ฝั่งนี้ไม่มีกำไรในการทดสอบหลัก" if gain <= 0 else "ไม่อ่าน: กำไรขึ้นกับ stop" if whole <= 0 else "มีส่วนที่ไม่ใช่แนวโน้มของปี" if low > 0 else "กำไรมาจากแนวโน้มของปี" if high <= 0 else "แยกไม่ออกว่าเป็นสัญญาณหรือแนวโน้มของปี"
    return dict(n=N, days=D, whole=float(whole), rest=float(rest), se=float(se), low=float(low), high=float(high), read=read, bought={int(a): float(b) for a, b in zip(ys, np.bincount(y, s > 0) / n)})


FIRST = np.array([f"{y}-01-02" for y in range(2013, 2021)], "datetime64[D]").astype(np.int64)


def selftest(say=print):
    f = lambda d, s, r, gain=1.: apart(d, s, r, np.asarray(s) * np.asarray(r), gain)
    bad = []; g = np.random.default_rng(5); k = 4; per = 60
    def ok(name, x): bad.extend([] if x else [name]); say(("ok   " if x else "FAIL ") + name)
    def world(edge, p, drift, days=per, years=8):
        q = np.repeat(np.arange(years), days * k); d = np.repeat(np.arange(years * days), k); real = (FIRST[:years, None] + np.arange(days)).ravel()[d]; mu = drift * g.choice([-1, 1], years); s = np.where(g.random(len(q)) < np.where(mu > 0, p, 1 - p)[q], 1, -1); return real, s, mu[q] + edge * s + .5 * g.normal(size=years * days)[d] + .75 ** .5 * g.normal(size=len(q))
    d, s, r = world(.1, .7, .1); o = (np.arange(len(d)) % k == 0) | (d > FIRST[3] - 2) | (g.random(len(d)) < .4); d, s, r = d[o], s[o], r[o]; y = np.searchsorted(FIRST, d, "right") + 2012          # years with few and with many trades
    a = f(d, s, r); N = len(s)
    slow = (sum(x * z for x, z in zip(s, r)) - sum(((s[y == q] > 0).sum() - (s[y == q] < 0).sum()) * r[y == q].mean() for q in range(2013, 2021))) / N; ok("the same as all profit less the net side of each year", abs(a["rest"] - slow) < 1e-12 and abs(a["whole"] - (s * r).mean()) < 1e-12 and a["n"] == N)
    v = {q: [] for q in d.tolist()}
    for q in range(2013, 2021):
        i = np.flatnonzero(y == q); ms, mr = s[i].mean(), r[i].mean(); e = [(s[j] - ms) * (r[j] - mr) for j in i]; m = sum(e) / len(e); [v[d[j]].append(x - m) for j, x in zip(i, e)]
    se = (sum(sum(x) ** 2 for x in v.values()) * len(v) / (len(v) - 1)) ** .5 / N; ok("error and range, one day at a time", abs(a["se"] - se) < 1e-12 and a["days"] == len(v) and abs(a["high"] - a["rest"] - student.ppf(.975, len(v) - 1) * se) < 1e-12 and abs(a["rest"] - a["low"] - (a["high"] - a["rest"])) < 1e-12)
    b = f(d, -s, r); ok("the same trades on the other side: exactly the negative", abs(a["rest"] + b["rest"]) < 1e-15 and abs(a["se"] - b["se"]) < 1e-15 and abs(a["whole"] + b["whole"]) < 1e-15)
    o = g.permutation(N); c = f(d[o], s[o], r[o]); ok("the order of the trades does not matter", abs(c["rest"] - a["rest"]) < 1e-12 and abs(c["se"] - a["se"]) < 1e-12)
    ok("share bought, by year", a["bought"] == {q: float((s[y == q] > 0).mean()) for q in range(2013, 2021)})
    one = np.where(y % 2, 1, -1); c = f(d, one, one * .2 + r * .01); ok("one side all year: nothing is left, and it is the year's trend", c["rest"] == c["low"] == c["high"] == 0 and c["whole"] > .1 and c["read"] == "กำไรมาจากแนวโน้มของปี")
    R = [f(*world(0, .8, .2)) for _ in range(1200)]; x = np.array([q["low"] > 0 for q in R]).mean(); m = np.mean([q["rest"] for q in R]); w = np.mean([q["whole"] for q in R]); ok(f"only trend: profit {w:.3f}, left {m:.4f}, lower end above 0 in {100 * x:.1f}%", w > .1 and abs(m) < .003 and .012 < x < .04)
    sd = np.std([q["rest"] for q in R]); ok("the error is the spread between worlds", .93 < np.mean([q["se"] for q in R]) / sd < 1.07)
    E = [f(*world(.1, .7, .1)) for _ in range(300)]; ok("trend and signal: the signal is found", np.mean([q["low"] > 0 for q in E]) > .8 and np.mean([q["rest"] for q in E]) < .1)
    yes = f(*world(.4, .5, .0)); no = f(*world(-.4, .8, .8)); mid = next(q for q in R if q["whole"] > 0 and q["low"] <= 0 < q["high"]); ok("three readings", yes["read"] == "มีส่วนที่ไม่ใช่แนวโน้มของปี" and no["whole"] > 0 and no["high"] <= 0 and no["read"] == "กำไรมาจากแนวโน้มของปี" and mid["read"].startswith("แยกไม่ออก"))
    ok("profit that needs the stop is not read", f(*world(-.4, .5, .0))["read"].endswith("stop")); z = world(.4, .5, 0., 29, 1); z2 = world(.4, .5, 0., 30, 1); ok("under 30 days is not read", "30 วัน" in f(*z)["read"] and "30 วัน" not in f(*z2)["read"])
    h = lambda s, r, days=400, gain=1.: f(np.repeat(FIRST[0] + np.arange(days) % 360 + (np.arange(days) // 360) * 365, 4), s, r, gain); u = g.random(1600); s = np.where(u < .1, 1, -1); r = .5 + .3 * s + .5 * g.normal(size=1600); c = h(s, r)
    ok("order: needs the stop comes before the three readings", c["whole"] < 0 < c["low"] and c["read"].endswith("stop")); c = h(s, r, gain=0.); ok("order: no profit in the main test comes before the stop", c["whole"] < 0 and "การทดสอบหลัก" in c["read"]); ok("no profit in the main test is not read, however clear the signal", "การทดสอบหลัก" in f(*world(.4, .5, 0.), -.01)["read"]); c = h(s[:80], r[:80], 20, -1.); ok("order: under 30 days comes first", c["whole"] < 0 and "30 วัน" in c["read"])
    z = np.tile([1, -1], 800); c = h(z, np.ones(1600)); ok("a profit of exactly zero needs the stop", c["whole"] == 0 and c["read"].endswith("stop"))
    def stops(d, s, r, own=None, gain=1.):
        try: apart(d, s, r, np.asarray(s) * np.asarray(r) if own is None else own, gain); return False
        except AssertionError: return True
    d, s, r = world(.1, .7, .1); i = s.copy(); i[3] = 0; n = r.copy(); n[3] = np.nan; w = s * r; w[3] += 1e-6; ok("no side, no result, no trades, or no main profit: stops", stops(d, i, r) and stops(d, s, n) and stops([], [], []) and stops(d, s, r, gain=np.nan) and not stops(d, s, r)); ok("the result of the side taken sent as the result of buying: stops", stops(d, s, s * r, s * r) and stops(d, s, r, w)); ok("minutes sent as days, or a day of 2011 or 2021: stops", stops(d * 1440, s, r) and stops(np.r_[15339, d[1:]], s, r) and stops(np.r_[d[:-1], 18628], s, r) and not stops(np.r_[15340, d[1:-1], 18627], s, r))
    return bad


if __name__ == "__main__":
    assert sys.argv[1:] == ["--selftest"], __doc__; b = selftest(); print("TREND", "FAIL " + str(b) if b else "PASS"); sys.exit(bool(b))
