"""judge_s by hand, against a plain second calculation, and at the borders of every answer
usage: test_judge_s.py      (mutants_judge.py runs the same tests on broken copies)"""
import sys, os, math, pickle, subprocess, datetime as dt
import numpy as np
from scipy import stats
import blind as B

QUIET, STOP = False, False       # STOP: end at the first check that fails (for the broken copies)
PR = 4132.477
D0 = dt.date(1970, 1, 1)
at = lambda y, m, d, h=0, mi=0: (dt.date(y, m, d) - D0).days * 1440 + h * 60 + mi


def bars(seed=0):
    """one bar an hour on working days, 2012 to 2020"""
    days = np.arange(at(2012, 1, 2) // 1440, at(2021, 1, 1) // 1440)
    days = days[(days + 3) % 7 < 5]
    t = (days[:, None] * 1440 + np.arange(24) * 60).ravel()
    rng = np.random.default_rng(seed)
    wild = np.repeat(np.exp(np.cumsum(rng.normal(0, .08, len(days))) * .5), 24)
    C = 1500 * np.exp(np.cumsum(rng.normal(0, .0008, len(t)) * np.clip(wild, .3, 3)))
    O = np.r_[1500, C[:-1]]
    return dict(t=t, P=np.array([O, np.maximum(O, C) * 1.0004, np.minimum(O, C) * .9996, C]), price=PR, years=(2015, 2021),
                sp=np.ones(len(t)), hours=np.full(24, .3))


def run_of(rows, opp=(), **k):
    """rows = (entry, exit, net39, stop[, net28, gross]); costs .39 and .28 unless given"""
    tr, a, b = [], [], []
    for q in rows:
        e, x, n39, stop = q[:4]
        n28, g = q[4:6] if len(q) > 4 else (n39 + .11, n39 + .39)
        tr.append((e, x, 1, g, n39, n28))
        for z, n in ((a, n39), (b, n28)):
            z.append((e, max(x, e + 1), 1, n, max(stop + g - n, -n), g - n, stop, PR, .01))
    return dict(name="r", tr=tr, file39=a, file28=b, opp=list(opp), late=k.pop("late", 1.), same=k.pop("same", 0), shadow=k.pop("shadow", []), unseen=k.pop("unseen", None), solo=None, **k)


def daily(n, gains, first=at(2015, 1, 6, 10), step=1440, hold=60, stop=5.):
    """one trade a day from Tuesday 6 Jan 2015, weekends left out"""
    out, m = [], first
    while len(out) < n:
        if (m // 1440 + 3) % 7 < 5:
            out.append((m, m + hold, gains[len(out) % len(gains)], stop))
        m += step
    return out


def random_run(rng, t, mu, n):
    k = np.sort(rng.choice(np.arange(np.searchsorted(t, at(2015, 1, 1)), len(t) - 60), n, replace=False))
    tr, a, b, busy = [], [], [], -1
    for i in k:
        if i < busy: continue
        j = i + int(rng.integers(0, 12)); busy = max(j, i)
        g, stop = float(rng.normal(mu, 6)), float(rng.uniform(4, 15))
        c = [.39 * rng.uniform(1, 1.6), .28 * rng.uniform(1, 1.2)]
        s = int(rng.choice([-1, 1]))
        tr.append((t[i], t[j], s, g, g - c[0], g - c[1]))
        for z, cost in ((a, c[0]), (b, c[1])):
            z.append((t[i], max(t[j], t[i] + 1), s, round(g - cost, 6), round(max(stop + cost, cost - g), 6), round(cost, 6), round(stop, 6), PR, .01))
        if j == i: busy = i + 1
    ks = np.sort(rng.choice(np.arange(np.searchsorted(t, at(2015, 1, 1)), len(t) - 60), n, replace=False))
    sh = [(t[i], t[i + 2], 1, g, g - .5, g - .3) for i, g in zip(ks, rng.normal(-mu, 5, n))]
    o = np.sort(rng.choice(np.arange(at(2015, 1, 5) // 5, at(2020, 12, 20) // 5), 600, replace=False)) * 5
    opp = [(a_, a_ + int(rng.integers(5, 600)), int(rng.random() < .999)) for a_ in o]
    un = np.sort(rng.choice(t[(t > at(2015, 1, 2)) & (t % 1440 < 1200)], 200, replace=False)) - rng.integers(0, 7, 200)
    return dict(name="x", tr=tr, file39=a, file28=b, opp=opp, late=float(rng.normal(.2, .3)), same=0, shadow=sh, unseen=un, solo=None)


# ---------- the plain second calculation
def slow_bounds(q, share, cut=()):
    """q = list of (gross, n39, n28, day); cut = set of positions left out for the second lower bound"""
    def err(q):
        m, day = sum(a[0] for a in q) / len(q), {}
        for a in q: day[a[3]] = day.get(a[3], 0) + a[0] - m
        return len(day), (math.sqrt(sum(v * v for v in day.values()) * len(day) / (len(day) - 1)) / len(q) if len(day) >= 30 else math.nan)
    D, s = err(q)
    if D < 30: return D, -math.inf, math.inf
    c = stats.t.ppf(1 - share / 2, D - 1)
    lo = sum(a[1] for a in q) / len(q) - c * s
    if cut:
        z = [a for i, a in enumerate(q) if i not in cut]
        D2, s2 = err(z) if z else (0, 0)
        lo = min(lo, sum(a[1] for a in z) / len(z) - c * s2) if D2 >= 30 else -math.inf
    return D, lo, sum(a[2] for a in q) / len(q) + c * s


def slow_money(f):
    """minute by minute over a list of events, one start after the other"""
    y1, y5, short, broke, other, low1, low2 = [0, 0], [0, 0], 0, 0, [], 100., 100.
    for y in range(2015, 2021):
        for mo in range(1, 13):
            t0 = at(y, mo, 1)
            ev = sorted([(max(r[1], r[0] + 1), 0, r) for r in f if r[0] >= t0] + [(r[0], 1, r) for r in f if r[0] >= t0], key=lambda a: a[:2])
            line = sorted((max(r[1], r[0] + 1), r[3]) for r in f if r[0] >= t0); whole = [100. + sum(v for m, v in line[:k + 1]) for k in range(len(line))] if len(line) < 60 else list(100 + np.cumsum([v for m, v in line]))
            broke += bool(whole) and min(whole) <= 1e-9
            money, held, gone, i = 100., 0., None, 0
            while i < len(ev):
                m = ev[i][0]
                while i < len(ev) and ev[i][0] == m:
                    h = ev[i][2][4] + PR / 2000
                    if ev[i][1] == 0: money += ev[i][2][3]; held -= h
                    else: held += h
                    i += 1
                low1, low2 = min(low1, money), min(low2, money - held)
                if money - held <= 1e-9: gone = m; break
            told = False
            for q, k in ((y1, 1), (y5, 5)):
                if at(y + k, mo, 1) <= at(2021, 1, 1):
                    q[1] += 1
                    if gone is not None and gone < at(y + k, mo, 1): q[0] += 1; told = True
            if gone is not None:
                short += 1
                g = D0 + dt.timedelta(int(gone) // 1440)
                if not told: other.append((f"{y}-{mo:02d}", f"{g.year}-{g.month:02d}"))
    return y1, y5, short, broke, other, low1, low2


def slow_tags(Z, D, e):
    t, C = Z["t"], Z["P"][3]
    i = int(np.searchsorted(t, e))
    v = math.sqrt(sum(math.log(C[k] / C[k - 1]) ** 2 for k in range(i - 1440, i)) / 1440)
    vol = "vol_low" if v <= D.cuts[0] * (1 + 1e-12) else "vol_mid" if v <= D.cuts[1] * (1 + 1e-12) else "vol_high"
    close, k = {}, i - 1
    while k >= 0 and len(close) < 62:
        if t[k] // 1440 < e // 1440: close.setdefault(t[k] // 1440, C[k])
        k -= 1
    c = [math.log(close[d]) for d in sorted(close)[-61:]]
    if len(c) < 61: return vol, None
    d = [b - a for a, b in zip(c, c[1:])]; m = sum(d) / 60
    z = (c[-1] - c[0]) / (math.sqrt(sum((x - m) ** 2 for x in d) / 59) * math.sqrt(60))
    return vol, "up" if z > .5 else "down" if z < -.5 else "side"


def slow_chance(f, opp):
    used, unsaid, entered = set(), 0, 0
    for a, z, why in opp:
        k = next((i for i, r in enumerate(f) if r[0] <= a < max(r[1], r[0] + 1)), None)
        if k is None: k = next((i for i, r in enumerate(f) if a < r[0] < z), None)
        if k is None: unsaid += not why
        else: entered += 1; used.add(k)
    week = {}
    monday = lambda m: (D0 + dt.timedelta(int(m) // 1440)) - dt.timedelta((D0 + dt.timedelta(int(m) // 1440)).weekday())
    for k in used: d = monday(max(f[k][1], f[k][0] + 1)); week[d] = week.get(d, 0) + f[k][3]
    w, d = [], monday(at(2015, 1, 1))
    while d <= monday(at(2020, 12, 31)): w.append(week.get(d, 0.)); d += dt.timedelta(7)
    rng, q, n = np.random.default_rng(11), [], len(w)
    for b in (1, 4, 26):
        s = rng.integers(0, n, (1000, math.ceil(n / b)))
        q.append(np.quantile([np.mean([w[(i + j) % n] for i in r for j in range(b)][:n]) for r in s], [.05, .95]))
    return entered, unsaid, w, min(a[0] for a in q), max(a[1] for a in q)


def slow_tries(Z, M, un):
    out = {1: [], -1: []}
    t, P = Z["t"], Z["P"]
    for a in un:
        if a + 60 > min(x for x in M.ny if x > a): continue
        j = max(i for i in range(int(np.searchsorted(t, a)) - 2, int(np.searchsorted(t, a)) + 1) if t[i] < a)
        i = next(i for i in range(max(j - 5, 0), j + 1) if t[i] >= t[j] - 4)
        up = 1 if P[3][j] >= P[0][i] else -1
        e = int(np.searchsorted(t, a)); x = int(np.searchsorted(t, a + 60))
        for v in (1, -1):
            s = up * v
            if t[e] - a > 5 or x <= e: out[v].append(None); continue
            E = P[0][e]; T = a + 60 - t[e]; d = min(2 * M.vol[e] * math.sqrt(T), 15 / PR)
            g, end = s * (P[0][x] / E - 1) * PR, x
            for b in range(e, x):
                h = M.hm[b]
                if b > e and s * (P[0][b] - s * h) <= s * E - d * E + 1e-9: g, end = s * (P[0][b] / E - 1) * PR, b; break
                if s * ((P[2][b] if s > 0 else P[1][b]) - s * h) <= s * E - d * E + 1e-9:
                    u = (int(t[e]) * 2654435761 % 2**32) / 2**32 * 1000; c = next(c for c, z in enumerate(M.slip_h) if z >= T)
                    g, end = (-max(0, d - h / E) - (M.slip[int(u), c] * (1 - u % 1) + M.slip[int(u) + 1, c] * (u % 1)) / 1e4) * PR, b; break
            out[v].append((g, g - M.h39[e] - M.h39[end], g - .28, t[end] // 1440))
    return {v: [q for q in z if q] for v, z in out.items()}, len(out[1])


class Failed(Exception):
    pass


NS, NP, SEEN = "ไม่มีสัญญาณ", "มีสัญญาณแต่ไม่มีหลักฐานกำไรจากปีก่อน", "ต้นทุนสูงกว่ากำไรคาด"


def slow_not_seen(tr, opp, why, raw):
    """every minute of every opportunity, one after the other"""
    rows = []
    for a, z in sorted((o[0], o[1]) for o in opp):
        if any(r[0] <= a < r[1] for r in tr) or any(r[0] == m for m in range(a, z) for r in tr): continue
        said = [why[m] for m in range(a, z) if m in why]
        rows.append((a, z, said[0] if said else NP if any(m in raw for m in range(a, z)) else NS))
    return [r[0] for r in rows if r[2] in (NS, NP)], rows


def tests(J):
    bad, cnt = [], [0]

    def eq(name, a, b, tol=1e-7):
        cnt[0] += 1
        try:
            a_, b_ = np.asarray(a, float), np.asarray(b, float)
            ok = a_.shape == b_.shape and np.allclose(a_, b_, atol=tol, rtol=0, equal_nan=True)
        except (TypeError, ValueError):
            ok = a == b
        if not ok: bad.append(name)
        if not ok and STOP: raise Failed(name)
        if not QUIET: print("ok  " if ok else "FAIL", name, "" if ok else (a, b))

    Z = bars(); D = J.Data(Z); go = lambda r: J.judge(D, r, own=False)
    inf, nan = math.inf, math.nan
    # ---- no trade, one trade
    r = go(run_of([], opp=[(at(2015, 2, 3, 10), at(2015, 2, 3, 11), 0)], shadow=[(at(2015, 2, 3, 10), at(2015, 2, 3, 11), 1, 9., 8., 8.)]))
    eq("no trade", [r["real"], r["chance"]["said"], r["skip"]["said"], r["pays"], r["steady"]], ["ไม่มีระบบรวม", "ไม่มีไม้", "ไม่มีไม้", "ไม่คุ้ม", "ไม่สม่ำเสมอ"])
    eq("no trade, numbers", [r["lo39"], r["hi28"], *r["income"], *r["y1"], *r["y5"], r["starts"], r["short"], r["low_closed"], r["low_stop"]], [0, 0, 0, 0, 0, 0, 61, 0, 13, 72, 0, 100, 100])
    r = go(run_of([(at(2015, 3, 3, 10), at(2015, 3, 3, 12), 6., 5.)]))
    eq("one trade: income and year", [r["income"][1], r["years"][2015]], [1, 6])
    eq("one trade: answer", (r["real"], [math.isnan(r[k]) for k in ("gross", "net", "low")], r["lo39"], r["hi28"], r["find"], r["income"][0], r["income"][2], r["pays"]), ("บอกไม่ได้", [True] * 3, -inf, inf, inf, -inf, inf, "ยังบอกไม่ได้ว่าคุ้ม"))
    # held: 5 + .39 + 4132.477/2000 = 7.4562385 below 100
    eq("one trade: lowest money", [r["low_closed"], r["low_stop"]], [100, 100 - 5.39 - PR / 2000])
    eq("one trade: states still counted", sum(q["n"] for q in r["group"].values()), 2)
    # ---- a. gains 2 and 0 in turn, one a day
    r = go(run_of(daily(29, [2., 0.])))
    eq("29 days", (r["days"], r["real"], r["lo39"], r["hi28"]), (29, "บอกไม่ได้", -inf, inf))
    r = go(run_of(daily(30, [2., 0.]))); c = stats.t.ppf(1 - .01 / 12, 29); se = math.sqrt(30 * 30 / 29) / 30
    eq("30 days", [r["days"], r["net"], r["se"], r["lo39"], r["hi28"], r["find"]], [30, 1, se, 1 - c * se, 1.11 + c * se, (c + .84) * se]); eq("30 days: real gain", r["real"], "มีกำไรจริง")
    for late, same, say in ((0., 0, "บอกไม่ได้"), (-1., 0, "บอกไม่ได้"), (1e-9, 0, "มีกำไรจริง"), (1., 3, "ใช้ยืนยันไม่ได้")):
        eq(f"late {late}, same {same}", go(run_of(daily(30, [2., 0.]), late=late, same=same))["real"], say)
    r = go(run_of(daily(30, [-2., -4.]), same=1)); eq("loss", r["real"], "ไม่มีกำไร")
    # day of the exit: 30 entries on 30 days, but two of them leave on the same day -> 29 days
    q = daily(30, [2., 0.]); q[3] = (q[3][0], q[4][0] - 60, *q[3][2:])
    eq("days are days of the exit", go(run_of(q))["days"], 29)
    # first hour: Monday 00:00 follows a break of two days. 31 days, one of them Monday 00:00 with +50; without it 30 days, two such: 29
    mon = [(at(2015, 3, 2), at(2015, 3, 2, 1), 50., 5.), (at(2015, 3, 9), at(2015, 3, 9, 1), 50., 5.)]
    q = daily(30, [2., 0.]); r = go(run_of(q + [(at(2015, 4, 6), at(2015, 4, 6, 1), 3., 5.)]))
    m = 33 / 31; c30 = stats.t.ppf(1 - .01 / 12, 30); s31 = math.sqrt((15 * (2 - m) ** 2 + 15 * m ** 2 + (3 - m) ** 2) * 31 / 30) / 31      # with it: higher; without it: the lower one counts
    eq("first hour left out", [r["days"], r["lo39"], float(m - c30 * s31 > 1 - c30 * se)], [31, 1 - c30 * se, 1])
    r = go(run_of(q[:29] + mon[:1])); eq("29 days left without the first hour", (r["days"], r["lo39"], r["real"]), (30, -inf, "บอกไม่ได้"))
    eq("Monday 01:00 is no first hour", go(run_of(q[:29] + [(at(2015, 3, 2, 1), at(2015, 3, 2, 2), 50., 5.)]))["lo39"] > -inf, True)
    eq("first hour of the data", [bool(a) for a in D.first_hour(np.array([Z["t"][0], Z["t"][1], at(2015, 3, 3)]))], [True, False, False])
    # ---- b. money. margin 2.0662385, cost .39
    lev = PR / 2000
    a, b, c_ = at(2015, 1, 6, 10), at(2015, 1, 6, 12), at(2015, 1, 6, 14)
    r = go(run_of([(a, b, 1., 100 - lev - .39 - 1e-6)])); eq("a hair above zero", (r["short"], r["low_stop"] > 0), (0, True))
    r = go(run_of([(a, b, 1., 100 - lev - .39)]))
    eq("exactly zero = run out", (r["short"], r["y1"], r["y5"], r["other"], r["broke"], r["starts"]), (1, [1, 61], [1, 13], [], 0, 72))
    # closes with +50 in the minute the next one is entered with 140 at risk: 150 - 142.. > 0
    r = go(run_of([(a, b, 50., 5.), (b, c_, 1., 140.)])); eq("closing before entering", (r["short"], r["low_stop"]), (0, 150 - 140.39 - lev))
    r = go(run_of([(a, b, -101., 5.)])); eq("real loss larger than the stop", (r["short"], r["broke"], r["low_closed"], r["low_stop"]), (1, 1, 100, 100 - 101 - lev))
    # -60, then -60 with stop 5: held at worst 60 -> at the entry of the second 40-60-lev < 0: run out before it closes
    r = go(run_of([(a, b, -60., 5.), (b, c_, -60., 5.)])); eq("closed money, after running out too", (r["short"], r["broke"], r["low_closed"]), (1, 1, 40))
    J.OPT["brokefull"] = 0; r = go(run_of([(a, b, -60., 5.), (b, c_, -60., 5.)])); eq("same, other reading", (r["short"], r["broke"], r["low_closed"]), (1, 0, 40)); J.OPT["brokefull"] = 1
    # -60, -60, +90: closed money 40, -20, 70: has been below zero once although it comes back
    r = go(run_of([(a, b, -60., 5.), (b, c_, -60., 5.), (c_, c_ + 60, 90., 5.)])); eq("closed money that comes back", r["broke"], 1)
    f = [(a, b, 1, -60., 10., .39, 5., PR, .01), (b, c_, 1, -60., 10., .39, 5., PR, .01)]    # worst understated on purpose: closed money itself goes to -20
    r = go(dict(run_of([(a, b, -60., 5.), (b, c_, -60., 5.)]), file39=f)); eq("closed money below zero", (r["short"], r["broke"], r["low_closed"]), (1, 1, -20))
    # entered at the start of the month exactly: 1 Jun 2015 00:00 is a Monday bar
    j = at(2015, 6, 1); r = go(run_of([(j, j + 60, 1., 120.)]))
    eq("entered exactly at the start", (r["short"], r["y1"][0], r["y5"][0], r["other"]), (6, 6, 6, []))
    r = go(run_of([(j - 60 * 49, j + 60, 1., 120.)])); eq("held over the start is not used", r["short"], 5)
    # runs out on 2 Feb 2016 00:00.. starts Jan 2015..Feb 2016. day of one full year: a trade of 1 Mar 2016 00:00 for the start of Mar 2015
    j = at(2016, 3, 1); r = go(run_of([(j, j + 60, 1., 120.)]))
    eq("runs out on the very day the year is full", (r["short"], r["y1"][0], r["y5"][0]), (15, 12, 13)); eq("that start is not in the list, 5 years counted it", r["other"], [])
    # late start: Mar 2018 .. Dec 2018 run out in Jan 2019 within a year, Jan 2015.. earlier: 5 years when full, else listed
    # runs out 2 Jun 2020: 66 starts; within a year Jul 2019 .. Jan 2020 = 7, within five full years Jul 2015 .. Jan 2016 = 7, 52 left
    j = at(2019, 6, 3, 10); r = go(run_of([(j, j + 60, 1., 120.)]))
    eq("starts listed with their months", (r["short"], r["y1"][0], r["y5"][0], len(r["other"]), r["other"][0], r["other"][-1]), (54, 12, 13, 29, ("2016-02", "2019-06"), ("2018-06", "2019-06")))
    r = go(run_of([(at(2020, 6, 2, 10), at(2020, 6, 2, 11), 1., 120.)])); eq("starts without a full year", (r["short"], r["y1"], r["y5"][0], len(r["other"])), (66, [7, 61], 7, 52))
    # ---- c. years: gains by year
    def years(*g): return go(run_of([(at(2015 + i, 5, (5, 5, 5, 4, 6, 5)[i], 10), at(2015 + i, 5, (5, 5, 5, 4, 6, 5)[i], 12), float(v), 5.) for i, v in enumerate(g) if v is not None]))
    for g, say in (((1, 1, 1, 1, 1, -1), "สม่ำเสมอ"), ((1, 1, 1, 1, -.5, -.5), "ก้ำกึ่ง"), ((1, 1, 1, -.1, -.1, -.1), "ไม่สม่ำเสมอ"), ((9, 1, 1, 1, 1, -4), "ไม่สม่ำเสมอ"),
                   ((9, 1, 1, 1, 1, -3.9), "สม่ำเสมอ"), ((1, 1, 1, 1, None, None), "ก้ำกึ่ง"), ((1, 1, 1, 1, 1, None), "สม่ำเสมอ"), ((1, 1, 1, None, None, None), "ไม่สม่ำเสมอ"), ((1, 1, 1, 1, 0, 0), "ก้ำกึ่ง")):
        eq(f"years {g}", years(*g)["steady"], say)
    r = go(run_of([(at(2015, 12, 31, 20), at(2016, 1, 1, 1), 3., 5.)])); eq("gain in the year of the exit", [r["years"][2015], r["years"][2016], r["full"], len(r["years"])], [0, 3, 6, 6])
    # ---- d. 30 trades, 6 years: income = value * 5; border 180
    r = go(run_of(daily(30, [2., 0.]))); eq("income", r["income"], [r["lo39"] * 5, 5, r["hi28"] * 5]); eq("each", r["each"], 1)
    for lo, hi, say in ((180.1, 200, "คุ้ม"), (180, 200, "ยังบอกไม่ได้ว่าคุ้ม"), (0, 180, "ไม่คุ้ม"), (0, 180.1, "ยังบอกไม่ได้ว่าคุ้ม"), (-inf, inf, "ยังบอกไม่ได้ว่าคุ้ม")): eq(f"pays {lo} {hi}", J.worth_it(5, [lo, 0, hi], 15), say)
    # ---- states: exactly on a cut = lower group; 60 and 61 days before
    e = np.array([at(2015, 5, 5, 10)]); keep = D.cuts; v = D.vol[D.bar(e)][0]
    for cuts, k in (((v, v * 2), 0), ((v * (1 - 1e-9), v), 1), ((v / 2, v * (1 - 1e-9)), 2)): D.cuts = np.array(cuts); eq(f"volatility at the cut, group {k}", J.tags(D, e)[0][0], k)
    D.cuts = keep
    # closes that go up and down by .001 in turn: volatility .001. the close of the entry bar itself jumps by 20%: only the bar after it knows
    P = np.tile(np.exp(np.tile([0, .001], 1500)) * 1500, (4, 1)); P[3][2000:] *= 1.2; x = J.Data(dict(Z, t=np.arange(3000) + at(2015, 1, 1), P=P)).vol
    eq("volatility known before the entry", [x[1440], x[1441], x[2000], x[2001] > .004], [nan, .001, .001, 1])
    day = D.days; eq("60 days before are too few, 61 are enough", [int(J.tags(D, np.array([d * 1440 + 600]))[1][0]) >= 0 for d in (day[60], day[61])], [False, True])
    # a price that climbs .1% and .3% in turn: change .12, sd .001*sqrt(60/59), trend .12/(sd*sqrt(60)) = 15.4 -> up; mirrored down; +1 -1 -> 0
    def steps(x):
        t = (np.arange(200) * 1440 + at(2015, 1, 1)); C = np.exp(np.cumsum(np.resize(x, 200))); return J.Data(dict(Z, t=t, P=np.array([C] * 4)))
    eq("trend value", [steps([.001, .003]).trend[80], steps([-.001, -.003]).trend[80], steps([.001, -.001]).trend[80]], [.12 / (.001 * math.sqrt(60 / 59) * math.sqrt(60)), -.12 / (.001 * math.sqrt(60 / 59) * math.sqrt(60)), 0])
    # ---- e. opportunities: trade held at a; first one after a; same trade once
    o = lambda *z: go(run_of([(a, b, 4., 5.), (b + 60, c_ + 60, 8., 5.)], opp=z))["chance"]["39"]
    eq("held at the start", [o((a, a + 5, 1))[k] for k in ("entered", "trades")] + [sum(o((a, a + 5, 1))["week"])], [1, 1, 4])
    eq("closed at the start of the opportunity", o((b, b + 60, 1))["entered"], 0)
    eq("next one, before the end", sum(o((b, b + 61, 1))["week"]), 8); eq("one trade, two opportunities", (o((a, a + 5, 1), (a + 30, a + 35, 1))["entered"], sum(o((a, a + 5, 1), (a + 30, a + 35, 1))["week"])), (2, 4))
    eq("not entered without a reason", (o((b, b + 5, 0))["unsaid"], o((b, b + 5, 0))["said"], o((b, b + 5, 1))["said"]), (1, "ไม่ผ่าน", "บอกไม่ได้"))
    w = o((a, a + 5, 1))["week"]; eq("weeks", [len(w), w[1]], [314, 4])
    q = [(m, m + 60, 3., 5.) for m in (at(2015, 1, 6, 10) + 7 * 1440 * np.arange(311)).tolist()]
    for n, say in ((29, "บอกไม่ได้"), (30, "ผ่าน")):
        z = J.part_chance(J.table(run_of(q)["file39"], 9), J.table(run_of(q)["file28"], 9), np.array([(x[0], x[0] + 5, 1) for x in q[::311 // n][:n]], float), 2015, 2021, False)
        eq(f"{n} opportunities", (z["39"]["entered"], z["39"]["lo"] > 0, z["said"]), (n, True, say))
    z = go(run_of([(x[0], x[1], -.2, 5., .1, .5) for x in q], opp=[(x[0], x[0] + 5, 1) for x in q]))["chance"]; eq("fails at .39 only", (z["39"]["said"], z["28"]["said"], z["said"]), ("ไม่ผ่าน", "ผ่าน", "บอกไม่ได้"))
    z = go(run_of([(x[0], x[1], -2., 5.) for x in q], opp=[(x[0], x[0] + 5, 1) for x in q]))["chance"]; eq("fails at both", z["said"], "ไม่ผ่าน")
    # ten good weeks in a row, then 304 bad ones: single weeks and long blocks differ; the range is the widest of the three
    w = np.r_[np.full(40, 9.), np.full(274, -1.)]; eq("blocks 1 4 26 all used", J.rule_range(w), slow_range(w))
    # ---- skipped trades. system holds 10:00-12:00
    s = lambda e: go(run_of([(a, b, 1., 5.)], shadow=[(e, e + 60, 1, 1., .5, .7)]))["skip"]["n"]
    eq("C entered while held / at the exit / before / with it", [s(a + 60), s(b), s(a - 60), s(a)], [0, 1, 1, 0])
    s = lambda c, *rows: go(run_of([(*r, -5., 5.) for r in rows], shadow=[(c, c + 60, 1, 1., .5, .7)]))["skip"]["n"]
    eq("entered in the bar of C and stopped in it: not skipped", s(a, (a, a)), 0)
    eq("stopped in its entry bar, C one bar later: skipped", s(a + 60, (a, a)), 1)
    eq("closed before / in the entry bar of C: skipped", [s(b + 60, (a, b)), s(b, (a, b))], [1, 1])
    eq("closed and entered again in the bar of C: not skipped", [s(b, (a, b), (b, b + 60)), s(b, (a, b), (b, b))], [0, 0])
    eq("entered again after the bar of C: skipped", s(b, (a, b), (b + 60, b + 120)), 1)
    # ---- opportunities the system did not see: one of [100, 110) unless given
    ns = lambda tr=(), why={}, raw=(), opp=((100, 110),): J.not_seen(tr, opp, why, raw)
    one = lambda text, seen=False: ([] if seen else [100], [(100, 110, text)])
    eq("not seen: no reason, no raw signal", ns(), one(NS)); eq("not seen: no reason, raw signal inside", ns(raw=[104]), one(NP))
    eq("not seen: raw signal at a / before a / last minute / at z", [ns(raw=[m])[1][0][2] for m in (100, 99, 109, 110)], [NP, NS, NP, NS])
    eq("not seen: other reason at a / before a / last minute / at z", [ns(why={m: SEEN}) for m in (100, 99, 109, 110)], [one(SEEN, True), one(NS), one(SEEN, True), one(NS)])
    eq("not seen: reason 'no signal' / 'no proof' written", [ns(why={103: NS}, raw=[103]), ns(why={103: NP})], [one(NS), one(NP)])
    eq("not seen: the first reason decides", [ns(why={107: NS, 103: SEEN}), ns(why={107: SEEN, 103: NP})], [one(SEEN, True), one(NP)])
    eq("not seen: a reason before a is not the first", ns(why={99: SEEN, 105: NP, 106: SEEN}), one(NP))
    eq("not seen: held over a / until the next minute", [ns([(90, 130)]), ns([(90, 101)])], [([], [])] * 2)
    eq("not seen: closed at a / before a", [ns([(90, 100)]), ns([(90, 95)])], [one(NS)] * 2)
    eq("not seen: entered at a / inside / last minute / stopped in its bar", [ns([(m, x)]) for m, x in ((100, 120), (105, 120), (109, 120), (100, 100), (105, 105))], [([], [])] * 5)
    eq("not seen: entered at z / the minute before a and stopped in it", [ns([(110, 120)]), ns([(99, 99)])], [one(NS)] * 2)
    eq("not seen: in order of time", ns(opp=[(300, 310, 1), (100, 110, 0), (200, 210, 0)], why={205: SEEN}), ([100, 300], [(100, 110, NS), (200, 210, SEEN), (300, 310, NS)]))
    eq("not seen: no opportunity", ns(opp=[]), ([], [])); eq("not seen: raw not given", J.not_seen([], [(100, 110)], {}, None), one(NS))
    J.OPT["rawnone"] = 1; eq("not seen: raw not given, other reading", J.not_seen([], [(100, 110)], {}, None), one(None)); J.OPT["rawnone"] = 0
    def refuses(**k):
        try: ns(**k); return False
        except ValueError: return True
    eq("not seen: empty reason and unsorted raw refused", [refuses(why={103: ""}), refuses(raw=[5, 3])], [True, True])
    r_, wrong, kinds = np.random.default_rng(8), 0, set()
    for _ in range(300):
        p = np.sort(r_.choice(400, 24, replace=False)).tolist(); tr = [(i, j - int(r_.integers(0, 2)) * (j - i)) for i, j in zip(p[::2], p[1::2])][:int(r_.integers(0, 13))]
        op = [(int(i), int(i + r_.integers(1, 25))) for i in r_.integers(0, 400, 12)]
        y = {int(m): (NS, NP, SEEN)[r_.integers(3)] for m in r_.integers(0, 420, 15)}; ra = np.unique(r_.integers(0, 420, 15))
        got = J.not_seen(tr, op, y, ra); wrong += got != slow_not_seen(tr, op, y, set(ra.tolist())); kinds |= {q_[2] for q_ in got[1]}
    eq("not seen: 300 random cases against minute by minute", (wrong, len(kinds)), (0, 3))
    q = daily(40, [2., 0.], first=at(2016, 1, 5, 10)); g = lambda v: [(x[0], x[1], 1, x[2] + v + .39, x[2] + v, x[2] + v + .11) for x in q]
    for v, say in ((0, "ไม่ผ่าน"), (-1, "บอกไม่ได้"), (-3, "ผ่าน")): eq(f"skipped trades {v}", go(run_of([(a, b, 1., 5.)], shadow=g(v)))["skip"]["said"], say)
    eq("nothing skipped", go(run_of([(a, b, 1., 5.)]))["skip"]["said"], "ผ่าน")
    x = go(run_of([(a, b, 1., 5.)], unseen=Z["t"][(Z["t"] > at(2016, 1, 5)) & (Z["t"] % 1440 == 600)][:29])); eq("29 unseen: not tried", (x["skip"]["tried"], x["skip"]["with_"]), (29, None))
    x = go(run_of([(a, b, 1., 5.)], unseen=Z["t"][(Z["t"] > at(2016, 1, 5)) & (Z["t"] % 1440 == 600)][:30])); eq("30 unseen: tried", (x["skip"]["tried"], x["skip"]["with_"]["n"]), (30, 30))
    # forced close 16:50 New York = 23:50 server: 60 minutes from 22:00 fit, from 23:00 do not
    u = lambda h: go(run_of([(a, b, 1., 5.)], unseen=Z["t"][(Z["t"] > at(2016, 5, 5)) & (Z["t"] % 1440 == h * 60)][:40]))["skip"]["tried"]
    eq("60 minutes must fit before the forced close", [u(22), u(23)], [40, 0])
    Z2 = dict(Z); P = Z["P"].copy(); k = np.flatnonzero((Z["t"] % 1440 == 600) & (Z["t"] > at(2016, 1, 5)))[:60]      # after these 60 bars the price always goes on
    up = np.where(P[3][k - 1] >= P[0][k - 1], 1, -1); P[0][k + 1] = P[0][k] * (1 + up * (.002 + .0002 * (np.arange(60) % 2))); P[1][k] = np.maximum(P[1][k], P[0][k]) ; Z2["P"] = P
    x = J.judge(J.Data(Z2), run_of([(a, b, 1., 5.)], unseen=Z["t"][k]), False)["skip"]; eq("going with the bar earns: fails though nothing was skipped", (x["n"], x["with_"]["lo39"] > 0, x["against"]["lo39"] > 0, x["said"]), (0, True, False, "ไม่ผ่าน"))
    # ---- single rule
    x = go(dict(run_of(daily(30, [2., 0.])), solo=dict(first=2013, lo39=.5, hi28=.9, real="มีกำไรจริง"), shadow=None))
    eq("single rule", (x["starts"], x["y1"][1], x["y5"][1], x["lo39"], x["hi28"], x["real"], x["skip"]["said"], x["full"], x["income"][0]), (96, 85, 37, .5, .9, "มีกำไรจริง", "ยังไม่ได้ตรวจ", 8, .5 * 30 / 8))
    # ---- final
    ok = lambda **k: {**dict(n=99, days=60, net=1., late=1., real="มีกำไรจริง", chance=dict(said="ผ่าน"), skip=dict(said="ผ่าน"), short=0, steady="สม่ำเสมอ", untagged=0, income=[200., 300., 400.],
                             group={g: dict(said="กำไรเฉลี่ยเป็นบวก") for g in J.GROUPS}), **k}
    sk = lambda s: dict(said=s); two = lambda **k: [ok(**k), ok()]
    F = lambda b, o=None, **k: J.final(b, o or [ok(), ok()], **k)
    eq("final: all good", F(ok()), (True, True, set()))
    for name, b, o, want in (("base not real", ok(real="บอกไม่ได้"), None, (False, False, {("base", "real")})), ("base same", ok(real="ใช้ยืนยันไม่ได้"), None, (False, False, {("base", "same")})),
            ("base no trades", ok(real="ไม่มีระบบรวม", n=0, days=0), None, (False, False, {("base", "no_trades")})), ("base chance open", ok(chance=sk("บอกไม่ได้")), None, (False, False, {("base", "chance")})),
            ("base skip open", ok(skip=sk("บอกไม่ได้")), None, (True, False, {("base", "skip")})), ("base skip fails", ok(skip=sk("ไม่ผ่าน")), None, (False, False, {("base", "skip")})),
            ("single rule", ok(skip=sk("ยังไม่ได้ตรวจ")), two(skip=sk("ยังไม่ได้ตรวจ")), (True, False, {("base", "skip"), ("-25", "skip")})),
            ("other: skip fails", ok(), two(skip=sk("ไม่ผ่าน")), (False, False, {("-25", "skip")})), ("other: skip open", ok(), two(skip=sk("บอกไม่ได้")), (True, False, {("-25", "skip")})),
            ("other: 29 days, rest empty", ok(), two(days=29, net=None, late=None), (False, False, {("-25", "days")})), ("other: no trades", ok(), two(n=0, days=0, real="ไม่มีระบบรวม"), (False, False, {("-25", "no_trades")})),
            ("other: 30 days", ok(), two(days=30), (True, True, set())), ("other: net 0", ok(), two(net=0.), (False, False, {("-25", "net")})), ("other: late 0", ok(), two(late=0.), (False, False, {("-25", "late")})),
            ("other: real open", ok(), two(real="บอกไม่ได้"), (True, False, {("-25", "real")})), ("other: loss", ok(), two(real="ไม่มีกำไร"), (False, False, {("-25", "real")})), ("other: same", ok(), two(real="ใช้ยืนยันไม่ได้"), (False, False, {("-25", "same")})),
            ("other: chance fails", ok(), two(chance=sk("ไม่ผ่าน")), (False, False, {("-25", "chance")})), ("other: chance open", ok(), two(chance=sk("บอกไม่ได้")), (True, False, {("-25", "chance")})),
            ("money ran out once", ok(short=1), None, (True, False, {("base", "money")})), ("money ran out at another price", ok(), two(short=1), (True, True, set())), ("half steady", ok(steady="ก้ำกึ่ง"), None, (True, False, {("base", "steady")})),
            ("a state not known", ok(group={**ok()["group"], "up": dict(said="ยังไม่รู้")}), None, (True, False, {("base", "up")})), ("untagged", ok(untagged=1), None, (True, False, {("base", "untagged")})), ("pays not proven", ok(income=[180., 300, 400]), None, (True, False, {("base", "pays")}))):
        eq(f"final: {name}", F(b, o), want)
    F1 = lambda: J.final(ok(skip=sk("บอกไม่ได้"), short=2, steady="ก้ำกึ่ง"), [ok(skip=sk("ไม่ผ่าน"), real="บอกไม่ได้"), ok(days=29, n=40)])
    every = {("base", "skip"), ("base", "money"), ("base", "steady"), ("-25", "skip"), ("-25", "real"), ("+25", "days")}
    eq("final: every reason", F1(), (False, False, every))
    J.OPT["why"] = 0; eq("final: reasons, other reading", F1(), (False, False, {("-25", "skip"), ("+25", "days")})); J.OPT["why"] = 1
    eq("final: real cost 10, 34", [F(ok(income=[150., 300, 400]), cost=10), F(ok(), cost=34)], [(True, True, set()), (False, False, {("base", "pays")})])
    def stops(b, o=None):
        try: F(b, o); return False
        except ValueError: return True
    eq("final: stops at empty values", [stops(ok(), two(days=None)), stops(ok(), two(net=math.nan)), stops(ok(late=None)), stops(ok(), two(skip=None)), stops(ok(), two(chance=sk(None)))], [True] * 5)
    # ---- random runs against the plain calculation
    ran = 0; rng, off = np.random.default_rng(4), dict.fromkeys(("real", "money", "years", "states", "chance", "skip", "tries"), 0)
    for k, (mu, n) in enumerate(((.6, 900), (-.3, 700), (1.2, 500), (0., 60))):
        R = random_run(rng, Z["t"], mu, n); r = J.judge(D, R, own=k == 0)
        tr = R["tr"]; q = [(*a[3:6], a[1] // 1440) for a in tr]
        t = Z["t"]; brk = [t[0]] + [b_ for a_, b_ in zip(t.tolist(), t[1:].tolist()) if b_ - a_ >= 1440]
        cut = {i for i, a in enumerate(tr) if any(0 <= a[0] - x < 60 for x in brk)}
        off["real"] += not np.allclose([r["days"], r["lo39"], r["hi28"]], slow_bounds(q, .01 / 6, cut), atol=1e-7, rtol=0)
        ran += r["short"]; m = slow_money(R["file39"]); off["money"] += (r["y1"], r["y5"], r["short"], r["broke"], r["other"]) != m[:5] or not np.allclose([r["low_closed"], r["low_stop"]], m[5:], atol=1e-6)
        y = {i: 0. for i in range(2015, 2021)}
        for a in R["file39"]: y[(D0 + dt.timedelta(int(a[1]) // 1440)).year] += a[3]
        off["years"] += not np.allclose(list(r["years"].values()), list(y.values()), atol=1e-7)
        g = {}
        for a, b_ in zip(tr, q):
            for z in slow_tags(Z, D, a[0]): g.setdefault(z, []).append(b_)
        off["states"] += any(r["group"][z]["n"] != len(g.get(z, [])) or g.get(z) and not np.allclose([r["group"][z][i] for i in ("days", "lo", "hi")], slow_bounds(g[z], .05), atol=1e-7) for z in J.GROUPS)
        for i, f in (("39", "file39"), ("28", "file28")):
            z, s_ = r["chance"][i], slow_chance(R[f], R["opp"]); off["chance"] += (z["entered"], z["unsaid"]) != s_[:2] or not np.allclose(z["week"], s_[2], atol=1e-7) or not np.allclose([z["lo"], z["hi"]], s_[3:], atol=1e-9)
        sh = [x for x in R["shadow"] if (lambda p: p is None or p[0] < x[0] and p[1] <= x[0])(next((a for a in reversed(tr) if a[0] <= x[0]), None))]
        off["skip"] += r["skip"]["n"] != len(sh) or not np.allclose([r["skip"]["days"], r["skip"]["lo"], r["skip"]["hi"]], slow_bounds([(*x[3:6], x[1] // 1440) for x in sh], .01 / 6), atol=1e-7)
        s_, tried = slow_tries(Z, D.blind(), R["unseen"])
        off["tries"] += r["skip"]["tried"] != tried or any(r["skip"][i]["n"] != len(s_[v]) or not np.allclose([r["skip"][i][j] for j in ("days", "lo39", "hi28")], slow_bounds(s_[v], .01 / 6), atol=1e-6) for i, v in (("with_", 1), ("against", -1)))
        if k == 0:
            for i in ("39", "28"): z = r["chance"][i]; eq(f"own 20,000 rounds near the 1,000 of the rule, {i}", np.abs(np.array(z["own"]) - [z["lo"], z["hi"]]).max() < .15 * (z["hi"] - z["lo"]), True)
        if k < 3:                                            # borders: the answer behind each one differs between the two shifts
            E = J.edges(D, R); same = []
            for name, (d1, d2) in E.items():
                x, y_ = (J.judge(D, J.shift(R, d), own=False) for d in (d1, d2))
                p = name.split("_")
                val = {"lo39": lambda z: z["lo39"] > 0, "hi28": lambda z: z["hi28"] <= 0, "income": lambda z: z["income"][0 if p[-1] == "lo" else 2] > 180, "year": lambda z: z["good"],
                       "chance": lambda z: z["chance"][p[-1]][p[1]] > 0}.get(p[0], lambda z: z["group"]["_".join(p[:-1])][p[-1]] > 0)
                if val(x) == val(y_): same.append(name)
            eq(f"borders of run {k}: {len(E)}, without a change", (same, len(E) >= 18), ([], True))
    eq("random runs: money ran out in some", ran > 0, True)
    for k, v in off.items(): eq(f"random runs, {k}: differ from the plain calculation", v, 0)
    x = J.shift(run_of([(at(2015, 1, 6, 10), at(2015, 1, 6, 12), 1., 5.)]), -9.); eq("shift", [*x["tr"][0][3:6], *x["file39"][0][3:5], *x["file28"][0][3:5]], [-7.61, -8, -7.89, -8, 8, -7.89, 7.89])
    return bad, cnt[0]


def slow_range(w):
    rng, q, n = np.random.default_rng(11), [], len(w)
    for b in (1, 4, 26):
        s = rng.integers(0, n, (1000, math.ceil(n / b)))
        q.append(np.quantile([np.mean([w[(i + j) % n] for i in r for j in range(b)][:n]) for r in s], [.05, .95]))
    return min(a[0] for a in q), max(a[1] for a in q)


if __name__ == "__main__":
    import judge_s
    bad, cnt = tests(judge_s)
    Z = bars(); rng = np.random.default_rng(6)
    Z["runs"] = [dict(random_run(rng, Z["t"], .5, 300), name="B"), dict(run_of([]), name="empty")]
    pickle.dump(Z, open("j_in.pkl", "wb"))
    r = subprocess.run([sys.executable, "-B", "judge_s.py", "j_in.pkl", "j_out.pkl"], capture_output=True, env=dict(os.environ, PYTHONIOENCODING="utf8"))
    z = pickle.load(open("j_out.pkl", "rb")) if r.returncode == 0 else {}
    good = list(z) == ["B", "empty"] and z["B"]["n"] == len(Z["runs"][0]["tr"]); cnt += 1; bad += [] if good else ["whole program"]
    print("ok  " if good else "FAIL", "whole program, exit", r.returncode, r.stderr.decode("utf8")[-800:])
    for f in ("j_in.pkl", "j_out.pkl"):
        if os.path.exists(f): os.remove(f)
    print("checks", cnt, "failed", len(bad), bad); sys.exit(int(len(bad) > 0))
