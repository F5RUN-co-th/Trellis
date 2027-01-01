"""small cases with answers worked out by hand, plus a bar-by-bar copy of the trade rules on random prices
usage: test_blind.py [full]     (full = also the whole program on a small made-up market)"""
import math, sys, pickle
import datetime as dt
import numpy as np
import blind as B

P = B.PRICE
slip = B.load_slip("slip.csv")
zero = (slip[0], slip[1] * 0)
START = B.ymin(2015) + 14 * 1440
bad = cnt = 0


def eq(name, a, b, tol=1e-9):
    global bad, cnt
    cnt += 1
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = a.shape == b.shape and np.allclose(a, b, atol=tol, rtol=0, equal_nan=True)
    bad += not ok
    print("ok  " if ok else "FAIL", name, "" if ok else (a, b))


def flat(n=2000, hours=None, gone=()):
    k = np.array([i for i in range(n) if i not in gone])
    return B.Market(k + START, np.full((4, len(k)), P), np.ones(len(k)), np.zeros(24) if hours is None else hours, zero)


def go(M, kind, side, dec, out, own=None, hold=0, vol3=1.5):
    M.vol[:] = vol3 / P / 2                                  # stop distance = vol3 dollars * sqrt(minutes)
    M.hm, M.tabs = M.h39 * M.O / P, {}
    r = B.simulate(M, kind, own, [side], [dec + START], [dec + START], [out + START], [hold])
    return [float(r[k][0]) for k in ("ok", "e", "x", "why", "gross", "n39", "n28", "free")]


# time exit: 2 dollars up in 4 minutes; costs .39 and .28
M = flat(); M.O[1504] += 2; M.H[1504] += 2
eq("time exit long", go(M, "plain", 1, 1500, 1504), [1, 1500, 1504, 0, 2, 1.61, 1.72, START + 1504])
eq("time exit short", go(M, "plain", -1, 1500, 1504), [1, 1500, 1504, 0, -2, -2.39, -2.28, START + 1504])
# stop 1.5*sqrt(4) = 3 dollars: bid low P-3 = mid low P-2.805 touches exactly, P-2.80 does not
M = flat(); M.L[1502] = P - 2.805
eq("stop touched exactly", go(M, "plain", 1, 1500, 1504), [1, 1500, 1502, 1, -2.805, -3.195, -3.085, START + 1503])
M = flat(); M.L[1502] = P - 2.80
eq("stop missed", go(M, "plain", 1, 1500, 1504)[2:5], [1504, 0, 0])
# every touch may miss by 1e-9 dollars: .5e-9 short counts, 2e-9 short does not
near, far_ = .5e-9, 2e-9
def tol(kind, bar, L=None, O=None, H=None, look=2, more=0., **k):
    """same case with the price short of the level by near and far_"""
    out = []
    for m in (near, far_) if kind != "inside" else (3e-6, 5e-6):
        M = flat(); M.slip = M.slip + more
        if k.get("trail"): M.H[1501] = P + 10; M.O[1502:] = P + 8; M.L[1502:] = P + 7.9; M.H[1502:] = P + 8
        if kind == "limit": M.L[1450] = P - 1
        if O is not None: M.O[bar] = O + m * k.get("sg", 1)
        if L is not None: M.L[bar] = L + m * (O is None)
        if H is not None: M.H[bar] = H - m * (O is None)
        out.append(go(M, "target" if kind == "inside" else kind, 1, 1500, 1504, hold=30)[look])
    return out
eq("tolerance, stop", tol("plain", 1502, L=P - 2.805), [1502, 1504])
eq("tolerance, trailing stop", tol("trail", 1503, L=P + 7 + .195 * (P + 8) / P, trail=1), [1503, 1504])
eq("tolerance, waiting order", tol("limit", 1503, L=P - 1.195, look=0), [1, 0])
# bid at the open = O - .195*O/P = P-3: beyond the stop -> no slippage; a hair above -> stop inside the bar, slippage 1/10,000 = P/10,000
o = (P - 3) / (1 - .195 / P)
eq("tolerance, open beyond the stop", tol("plain", 1502, O=o, L=P - 6, look=4, more=1.), [o - P, o - P - P / 1e4], 1e-7)
# bid at the open = P+3: beyond the target -> 2; a hair short, and the same bar also reaches the stop -> 1
o = (P + 3) / (1 - .195 / P)
eq("tolerance, open beyond the target", tol("target", 1502, O=o, L=P - 6, H=P + 9, look=3, sg=-1), [2, 1])
# only a touch of the target inside a bar: 1e-9 of the entry price = .0000041 dollars; .000003 short counts, .000005 short does not
eq("tolerance, target inside a bar", tol("inside", 1502, H=P + 3.195), [1502, 1504])
M = flat(); M.O[1502] = P - 5; M.L[1502] = P - 6
eq("open beyond stop", go(M, "plain", 1, 1500, 1504)[2:5], [1502, 1, -5])
M = flat(); M.H[1504] = P + 50
eq("exit bar does not stop", go(M, "plain", -1, 1500, 1504)[2:5], [1504, 0, 0])
M = flat(); M.L[1501] = P - 14.8; M.L[1502] = P - 14.81
eq("stop capped at 15", go(M, "plain", 1, 1500, 1600, vol3=99)[2:5], [1502, 1, -14.805])
eq("stop inside the spread on the entry bar", go(flat(), "plain", 1, 1500, 1504, vol3=.05)[2:5], [1500, 1, 0])
# target = stop distance 3: bid high P+3 -> mid gain 3.195
M = flat(); M.H[1502] = P + 3.195
eq("target", go(M, "target", 1, 1500, 1504)[2:5], [1502, 2, 3.195])
M.L[1502] = P - 9
eq("target and stop in one bar", go(M, "target", 1, 1500, 1504)[2:5], [1502, 1, -2.805])
M.O[1502] = P + 4; M.H[1502] = P + 4
eq("open beyond target, stop in same bar", go(M, "target", 1, 1500, 1504)[2:5], [1502, 2, 4])
M = flat(); M.L[1502] = P * .995 - .195 * 1.0001
eq("row 276 short, target .5%", go(M, "target", -1, 1500, 1504, own=(.01, .005))[2:5], [1502, 2, .005 * P + .195])
# own fixed distances 4 (stop) and 6 (target) dollars: bid low P-4 = mid P-3.805; bid high P+6 = mid gain 6.195
M = flat(); M.L[1501] = P - 3.80; M.L[1502] = P - 3.805
eq("own stop", go(M, "target", 1, 1500, 1504, own=(4 / P, 6 / P))[2:5], [1502, 1, -3.805])
M = flat(); M.H[1501] = P + 6.19; M.H[1502] = P + 6.195
eq("own target", go(M, "target", 1, 1500, 1504, own=(4 / P, 6 / P))[2:5], [1502, 2, 6.195])
eq("own distance not given: no trade", go(M, "target", 1, 1500, 1504, own=(np.nan, np.nan))[0], 0)
# slippage column (holds 3,5,15,30,60,120,240,300,1000): table filled with the column number 1..9, in 1/10,000 of the entry.
# volatility per minute = .75/P. own stop 7.5: (7.5/1.5)^2 = 25 minutes -> column 30 = 4, though the order is held 4 minutes (column 5 = 2)
# own 1% stop: (41.32477/1.5)^2 = 759 minutes -> column 1000 = 9. own stop 100: 4444 minutes, past the table -> last = 9
def slipped(kind, own, out, drop, **k):
    M = flat(); M.slip = np.tile(np.arange(1., 10), (1001, 1)); M.L[1501] = P - drop
    return (-go(M, kind, 1, 1500, out, own=own, **k)[4] - ((own[0] * P if own else 3) - .195)) / P * 1e4
eq("slippage, ordinary stop, 4 minutes", slipped("plain", None, 1504, 50), 2, 1e-7)
eq("slippage, own stop, 25 minutes", slipped("target", (7.5 / P, 9 / P), 1504, 50), 4, 1e-7)
eq("slippage, own 1% stop, 759 minutes", slipped("target", (.01, .005), 1504, 50), 9, 1e-7)
eq("slippage, own stop past the table", slipped("target", (100 / P, .005), 1504, 150), 9, 1e-7)
# the 15 dollar cap plays no part: volatility 6/P, own stop 30 -> (30/12)^2 = 6.25 minutes -> column 15 = 3
eq("slippage, own stop above 15 dollars", slipped("target", (30 / P, .005), 1504, 50, vol3=12), 3, 1e-7)
# plan: 2% for rows 235/236, 1.6% for the rest
eq("shares", [B.SHARE["I"], B.SHARE["O"], B.COUNT_I], [.02, .016, 8309])
ch = lambda i, row, kind="target", **k: dict(id=i, row=row, kind=kind, **k)
f = B.own_distances([ch(0, 259), ch(1, 276), ch(2, 283, stop=.002, goal=.003), ch(3, "295"), ch(4, 301, "plain"), ch(5, 1, "plain")])
eq("which channels have their own distance", sorted(f), [1, 2, 3])
eq("own distances", [f[1], f[2], f[3]], [(.01, .005), (.002, .003), (np.nan, np.nan)])
# trailing: high +10 done at 1501 -> stop +7 from bar 1502
M = flat(); M.H[1501] = P + 10; M.O[1502:] = P + 8; M.L[1502:] = P + 7.9; M.H[1502:] = P + 8; M.L[1503] = P + 7.1
r = go(M, "trail", 1, 1500, 1504)
eq("trailing stop bar", r[1:4], [1500, 1503, 1])
eq("trailing gain", r[4], 7 + .195 * (P + 8) / P)
M = flat(); M.h39[1500] = 5                               # half the spread 5, stop 3: bid of the entry bar is under the stop, out at stop + 5
eq("trailing, half spread wider than the stop", go(M, "trail", 1, 1500, 1504)[1:5], [1500, 1500, 1, 2])
eq("ordinary stop, half spread wider than the stop", go(M, "plain", 1, 1500, 1504)[1:5], [1500, 1500, 1, 0])
# waiting order: 60-bar low P-1, ask low must reach it -> mid low P-1.195
M = flat(); M.L[1450] = P - 1; M.L[1503] = P - 1.195; M.O[1533] = P + 1; M.H[1533] = P + 1
eq("waiting order", go(M, "limit", 1, 1500, 0, hold=30)[:5], [1, 1503, 1533, 0, 2.195 / (P - 1.195) * P])
M.L[1503] = P - 1.19; M.L[1513] = P - 3
eq("waiting order, last bar +13", go(M, "limit", 1, 1500, 0, hold=30)[:2], [1, 1513])
M.L[1513] = P; M.L[1514] = P - 3
eq("waiting order, gone at +14", go(M, "limit", 1, 1500, 0, hold=30)[0], 0)
eq("wait 5 minutes ok", go(flat(gone=range(1500, 1505)), "plain", 1, 1500, 1520)[0], 1)
eq("wait 6 minutes no", go(flat(gone=range(1500, 1506)), "plain", 1, 1500, 1520)[0], 0)
eq("late exit frees at the planned minute", go(flat(gone=range(1520, 1700)), "plain", 1, 1500, 1520)[-1], START + 1520)
eq("no exit bar", go(flat(), "plain", 1, 1500, 2000)[0], 0)


class Fake:
    pass


# 16:50 New York = 23:50 server in January and July, 22:50 on 16 Mar 2015 (US summer time, EU not yet)
for d, h in ((dt.date(2015, 1, 15), 23), (dt.date(2015, 3, 16), 22), (dt.date(2015, 7, 1), 23)):
    m = (d - dt.date(1970, 1, 1)).days * 1440
    q = Fake(); q.ny = B.ny_marks(m, m)
    eq(f"16:50 New York {d}", B.Market.next_ny(q, m + 600), m + h * 60 + 50)
q = Fake(); q.t, q.slip_h, q.slip = np.array([START]), slip[0], np.outer(np.arange(1001.), np.arange(1, 10.))
eq("slip row and column", B.Market.through(q, np.array([0]), np.array([4]))[0] * 1e4,
   (START * 2654435761 % 2**32) / 2**32 * 1000 * 2, 1e-6)
# spread multiple
n = 25 * 1440
sp = np.ones(n); sp[22 * 1440 + 7] = 3; sp[23 * 1440 + 9] = 0; sp[23 * 1440 + 8] = 2
M = B.Market(np.arange(n) + START, np.full((4, n), P), sp, np.zeros(24), zero)
eq("spread multiple", M.mult[[22 * 1440 + 7, 23 * 1440 + 9, 22 * 1440 + 8, 23 * 1440 + 7]], [3, 2, 1, 1])
hr = np.zeros(24); hr[1] = .6
eq("hour table", flat(hours=hr).h39[[59, 60, 120]], [.195, .3, .195])
q = P * np.exp(np.tile([0, .001], 1000))
M = B.Market(np.arange(2000) + START, np.tile(q, (4, 1)), np.ones(2000), np.zeros(24), zero)
eq("volatility", M.vol[[1440, 1441, 1999]], [np.nan, .001, .001])
eq("one at a time", B.one_at_a_time(np.array([0, 5, 5, 10, 12]), np.array([5, 12, 6, 20, 30]), np.ones(5, bool)), [0, 1, 4])
# error: 30 days with two trades of the same sign: day sums +-2, squares 120
g = np.repeat(np.tile([1., -1.], 15), 2)
eq("error by day", B.spread_err(g, np.repeat(np.arange(30), 2))[1], math.sqrt(120 * 30 / 29) / 60)
eq("29 days = none", B.spread_err(g[:58], np.repeat(np.arange(29), 2))[1], np.nan)
# independent voices
eq("3 separate voices", B.independent(np.eye(3)), 3)
eq("3 copies", B.independent(np.ones((3, 3))), 1)
eq("half overlap", B.independent(np.array([[1, .5], [.5, 1]])), 4 / 3)
eq("third voice adds nothing", B.independent(np.array([[1, 0, .8], [0, 1, .8], [.8, .8, 1]])), 2)
f = B.Fuse(np.array([[1, .5], [.5, 1]]))
eq("voices 3 and 1", f([(3., 0), (1., 1)]), 2 + 4 / 3)
eq("order does not matter", f([(1., 1), (3., 0)]), 2 + 4 / 3)
eq("zero voice does nothing", f([(3., 0), (0., 1)]), 3)
# [[1,.9,.9],[.9,1,0],[.9,0,1]]: eigenvalues 1+.9*sqrt2, 1, 1-.9*sqrt2 (cut), first vector (sqrt.5, .5, .5)
c, l = B.to_corr(np.array([[1, .9, .9], [.9, 1, 0], [.9, 0, 1]])), 1 + .9 * math.sqrt(2)
eq("repaired matrix", [c[0, 0], c[0, 1], c[1, 2]],
   [1, l / 2 / math.sqrt(2) / math.sqrt(l / 2 * (l / 4 + .5)), (l / 4 - .5) / (l / 4 + .5)])
# first hour: 30 days of one trade in it, and 30 later days outside it; then too few outside
M = flat(6000, gone=range(1000, 2500))
eq("first hour", [M.first[i] for i in (0, 59, 60, 999, 1000, 1059, 1060)], [1, 1, 0, 0, 1, 1, 0])
q = Fake(); q.t = np.arange(40) * 1440; q.first = np.arange(40) < 5
g = np.tile([1., 3.], 20)
r = B.summary(q, np.arange(40), g, g - .39, g - .28, .05)
se = math.sqrt(40 * 40 / 39) / 40
eq("mean, sd, error", [r[k] for k in ("n", "days", "gross", "net", "low", "sd", "se")], [40, 40, 2, 1.61, 1.72, 1, se])
eq("t limit 39 degrees", r["crit"], 2.022691, 1e-6)
g35 = g[5:]                                                  # 18 threes and 17 ones: mean 71/35
s35 = math.sqrt((18 * (3 - 71 / 35) ** 2 + 17 * (1 - 71 / 35) ** 2) * 35 / 34) / 35
eq("lower and upper", [r["lo39"], r["hi28"]], [min(1.61 - r["crit"] * se, 71 / 35 - .39 - r["crit"] * s35), 1.72 + r["crit"] * se])
q.first = np.arange(40) < 15
eq("fewer than 30 days outside", B.summary(q, np.arange(40), g, g, g, .05)["lo39"], -np.inf)
# swing: 30 flat days, the same 60 minutes gain 1% every day -> .01; news 12 times with 2% in the hour after
n = 60 * 1440
O = np.full(n, 1000.); news = np.arange(30, 50) * 1440 + 900
for d in range(60): O[d * 1440 + 600:d * 1440 + 660] = 1000 * math.exp(-.01)
for a in news: O[a:a + 60] = 1000 * math.exp(-.02)
q = Fake(); q.t, q.n, q.O, q.vol = np.arange(n) + START, n, O, np.full(n, .001)
sw = B.Swing(q, [news + START, [], []])
at = lambda d, m, h: sw(START + d * 1440 + m, h) / P
eq("swing, same clock", at(29, 600, 60.), .01)
eq("swing, volatility larger", at(29, 600, 100.), .01)
eq("swing, volatility only", at(29, 100, 144.9), .012)
eq("swing, fewer than 10 days", at(5, 600, 60.), .001 * math.sqrt(60))
eq("swing over news", at(49, 900, 60.), .02)
eq("swing, 11 news before", at(41, 900, 60.), np.nan)
eq("swing, 60 min after news", at(41, 960, 60.), np.nan)
eq("swing, 61 min after news", at(41, 961, 60.), .001 * math.sqrt(60))
# news days 10,12..34 (13 releases) and 41; signal 30 minutes after the release of day 41, hold 10:
# the latest 12 moved 1%, the 13th (day 10) 50% and the release of day 41 itself 30% -> .01
def news_case(days, minute, hold, moved):
    O = np.full(n, 1000.)
    for d, v in moved.items(): O[d * 1440 + minute] = 1000 * math.exp(-v)
    q = Fake(); q.t, q.n, q.O, q.vol = np.arange(n) + START, n, O, np.full(n, .0001)
    return B.Swing(q, [START + np.array(days) * 1440 + 900, [], []])(START + 41 * 1440 + minute, float(hold)) / P
old = list(range(10, 35, 2))
eq("news just out, 12 before it", news_case(old + [41], 930, 10, {**{d: .01 for d in old}, 10: .5, 41: .3}), .01)
# hold 1500 minutes: the release of day 40 is not over at the signal (ends day 41 16:00), so the 12 before it count
eq("news, latest one not over", news_case(old + [40, 41], 900, 1500, {**{d: .02 for d in old}, 10: .5, 40: .4}), .02)
eq("news, 12 before but only 11 over", news_case(old[2:] + [40, 41], 900, 1500, {d: .02 for d in old}), np.nan)
# learned side, one signal each March 2011-2016. gross with: 99, 5, -20, 100, 7 (none in 2012); against = minus that
def learn_case(ok_with, ok_against):
    te = np.array([B.ymin(y) + 90000 for y in (2011, 2013, 2014, 2015, 2016)]); g = np.array([99., 5, -20, 100, 7])
    al = [dict(ok=np.array(o, bool), te=te, tx=te + 60, e=np.arange(5), gross=v * g, n39=v * g, n28=v * g, free=te + 60)
          for v, o in ((1, ok_with), (-1, ok_against))]
    mix, k = B.learned(al, te)
    return np.r_[k, mix["gross"][k]]
# 2013: nothing since 2012, no trade. 2014: with (5). 2015: mean -7.5, against. 2016: mean 28.3, with
eq("learned side by year", learn_case([1] * 5, [1] * 5), [2, 3, 4, -20, -100, 7])
# against has no result in 2013, so 2014 has nothing to compare; 2015 then knows with -7.5, against +20
eq("learned side, one side without results", learn_case([1] * 5, [1, 0, 1, 1, 1]), [3, 4, -100, 7])
eq("learned side, nothing ever", learn_case([1, 0, 0, 0, 0], [1, 0, 0, 0, 0]), [])
# whole decisions on a flat market; channel: 0 and 1 same family, 2 and 3 others
def system(chs, w, risk=False, R=None, sw=lambda a, b: 1., n=4000, kind="plain", fix=None):
    M = flat(n); M.vol[:] = 1.5 / P / 2
    C = [dict(id=i, row=r, pool="O", kind=kind if isinstance(kind, str) else kind[i], hold=60, dec=np.array(d) + START, s=np.array(s), out=np.array(o) + START) for i, (r, d, s, o) in enumerate(chs)]
    W = np.zeros((len(C), 2)); W[:, 0] = np.maximum(w, 0); W[:, 1] = np.maximum(np.negative(w), 0)
    return [(a[0], a[1], a[2], a[6]) for a in B.run_system(M, C, W, np.full((len(C), 2), 60.), B.Fuse(np.eye(len(C)) if R is None else np.array(R)), sw, fix or {}, risk)]
one = lambda row, s, d=1500, h=60: (row, [d], [s], [d + h])
def eqs(name, a, b):
    global bad, cnt
    cnt += 1; bad += a != b; print("ok  " if a == b else "FAIL", name, "" if a == b else (a, b))
eqs("one voice above cost", system([one(1, 1)], [.40]), [(1500, 1560, 1, 0)])
eqs("one voice below cost", system([one(1, 1)], [.38]), [])
# system C: cost 0 in the decision, the gains still pay .39 and .28. voice .01 enters, a voice of zero net does not; B needs .39
def system_c(chs, w):
    M = flat(4000); M.vol[:] = 1.5 / P / 2
    C = [dict(id=i, row=r, pool="O", kind="plain", hold=60, dec=np.array(d) + START, s=np.array(s), out=np.array(o) + START) for i, (r, d, s, o) in enumerate(chs)]
    W = np.zeros((len(C), 2)); W[:, 0] = w
    return [B.run_system(M, C, W, np.full((len(C), 2), 60.), B.Fuse(np.eye(len(C))), lambda a, b: 1., {}, False, nocost=k) for k in (True, False)]
r = system_c([one(1, 1)], [.01]); eq("system C enters below the cost", r[0][0][3:6], [0, -.39, -.28]); eqs("system B does not", r[1], [])
eqs("system C, voices that cancel", system_c([one(1, 1), one(2, -1)], [.5, .5])[0], [])
eqs("system C, what is left after the other side", [(q[2], q[6]) for q in system_c([one(1, 1), one(2, -1)], [.5, .6])[0]], [(-1, 1)])
eqs("line A, .39 + .01956", system([one(1, 1)], [.40], True), [])
eqs("line A passed", system([one(1, 1)], [.41], True), [(1500, 1560, 1, 0)])
# own stop 3 dollars, swing 10, expected hold 60: ordinary stop 1.5*sqrt(60) = 11.62.
# line = .39 + .01956 * 10^2 * share of time alive; the share is the mean of erf(stop / (10*sqrt(2u))), summed plainly below
def line(d):
    u = (np.arange(200000) + .5) / 200000
    return .39 + .01956 * 100 * np.mean([math.erf(d / 10 / math.sqrt(2 * a)) for a in u[::20]])
a, b = line(1.5 * math.sqrt(60)), line(3.)
own = lambda w, o: (B.OPT.update(ownroom=o), system([one(283, 1)], [w], True, sw=lambda a, b: 10., kind="target", fix={0: (3 / P, .01)}), B.OPT.update(ownroom=0))[1]
print("     lines", a, b)
eqs("row 283 line, reading 0", [len(own(a - .01, 0)), len(own(a + .01, 0))], [0, 1])
eqs("row 283 line, reading 1", [len(own(b - .01, 1)), len(own(b + .01, 1))], [0, 1])
# flip signal at 1500, first bar 1504; time to 16:50 = 2870-1500 = 1370 or 1366 minutes -> stop 1.5*sqrt(that)
# (START is midnight, 1500 = 01:00 of the next day, 16:50 New York = 23:50 server = 1440+1430 = 2870); swing 100 makes the two lines differ
def far(o, w):
    M = flat(4000, gone=range(1500, 1504)); M.vol[:] = .15 / P / 2          # stop .15*sqrt(1370) = 5.5520 or .15*sqrt(1366) = 5.5439
    C = [dict(id=0, row=1, pool="O", kind="flip", dec=np.array([1500]) + START, s=np.array([1]), out=np.array([2000]) + START)]
    B.OPT["farbar"] = o
    r = B.run_system(M, C, np.array([[w, 0.]]), np.full((1, 2), 60.), B.Fuse(np.eye(1)), lambda a, b: 100., {}, True)
    B.OPT["farbar"] = 0
    return len(r)
from scipy.integrate import quad
cut = lambda d: .39 + .01956 * 1e4 * quad(lambda a: math.erf(d / 100 / math.sqrt(2 * a)), 0, 1)[0]
a, b = cut(.15 * math.sqrt(1370)), cut(.15 * math.sqrt(1366))
print("     lines", a, b)
eqs("flip line, time from the signal minute", [far(0, a - 1e-3), far(0, a + 1e-3)], [0, 1])
eqs("flip line, time from the first bar", [far(1, b - 1e-3), far(1, b + 1e-3)], [0, 1])
# waiting order never filled (flat price: ask low is always half a cost above the 60-bar low).
# signal 1500, decided 1503 (.3*(1-3/60) + .2 = .485): it blocks until 1500 + 15, so the .5 voice of 1514 is refused and that of 1515 taken
eqs("unfilled order blocks the system 15 minutes from the signal", system([(1, [1500], [1], [1560]), (2, [1503], [1], [1560]),
    (3, [1514, 1515], [1, 1], [1574, 1575])], [.3, .2, .5], kind=("limit", "plain", "plain")), [(1515, 1575, 1, 2)])
# one channel: order of 1500 ends at 1513 unfilled, order of 1505 is filled at 1516 and is taken
M = flat(); M.vol[:] = 9 / P / 2; M.L[1516] = P - 1; k = np.array([1500, 1505]) + START
r = B.simulate(M, "limit", None, [1, 1], k, k, k, [30, 30])
eq("unfilled order does not block its own channel", np.r_[r["ok"], B.one_at_a_time(k, r["free"], r["ok"]), r["e"][1]], [0, 1, 1, 1516])
eqs("against side", system([one(1, 1)], [-.5]), [(1500, 1560, -1, 0)])
eqs("same family counts once", system([one(1, 1), one(1, 1)], [.3, .3]), [])
eqs("two families add", system([one(1, 1), one(2, 1)], [.3, .3]), [(1500, 1560, 1, 0)])
eqs("two copies do not", system([one(1, 1), one(2, 1)], [.3, .3], R=np.ones((2, 2))), [])
eqs("opposite voices", system([one(1, 1), one(2, -1)], [.5, .9]), [(1500, 1560, -1, 1)])
eqs("longer group wins on more", system([one(1, 1), one(2, -1, h=120)], [.5, .9]), [(1500, 1620, -1, 1)])
eqs("tie takes shorter group", system([one(2, -1, h=120), one(1, 1)], [.5, .5]), [(1500, 1560, 1, 1)])
eqs("unusable channel", system([one(1, 1)], [9], sw=lambda a, b: np.nan), [])
# age: voice of 1500 joins one at 1505: .3*(1-5/60)=.275, +.2 = .475; at 1506 too old
eqs("age 5 joins", system([one(1, 1), one(2, 1, 1505)], [.3, .2]), [(1505, 1560, 1, 0)])
eqs("age 6 does not", system([one(1, 1), one(2, 1, 1506)], [.3, .2]), [])
eqs("busy until the exit minute", system([(1, [1500, 1559, 1560], [1, 1, 1], [1560, 1700, 1700])], [.5]), [(1500, 1560, 1, 0), (1560, 1700, 1, 0)])
eq("shrink, loser", B.shrink(np.array([-1.]), np.array([.5])), [0.])
z = 8.
like = lambda p, k: (1 - p) * math.exp(-z * z / 2) + p / math.sqrt(1 + k * k) * math.exp(-z * z / 2 / (1 + k * k))
p, k = max(((p, k) for p in (.001, .003, .01, .03, .1, .3) for k in (1, 2, 3, 5, 8)), key=lambda a: like(*a))
eq("shrink, z = 8", B.shrink(np.array([4.]), np.array([.5])),
   [(1 - (1 - p) * math.exp(-z * z / 2) / like(p, k)) * 4 * k * k / (1 + k * k)])


# late entry by hand: price P+1 at 1501, P+2 at 1504. In at 1501 instead of 1500, out still at 1504 -> gain 1
ch = lambda kind, d, o, **k: dict(kind=kind, dec=np.array(d) + START, s=np.ones(len(d), int), out=np.array(o) + START, hold=30, **k)
def lates(M, c, d, vol3=9.):
    M.vol[:] = vol3 / P / 2; M.hm = M.h39 * M.O / P
    r = B.alone(M, c, None, 1)
    return [a[:4] for a in B.late_trades(M, c, None, 1, d, B.one_at_a_time(c["dec"], r["free"], r["ok"]))]
M = flat(); M.O[1501] += 1; M.H[1501] += 1; M.O[1504] += 2; M.H[1504] += 2
r = lates(M, ch("plain", [1500], [1504]), 1)
eq("late 1 minute", r, [(0, 1501, 1504, 1 / (P + 1) * P)])
eq("late to the exit minute: no trade", len(lates(M, ch("plain", [1500], [1502]), 2)), 0)
eq("late, five more minutes from the new minute", [len(lates(flat(gone=range(1500, 1506)), ch("plain", [1500], [1520]), d)) for d in (0, 1)], [0, 1])
# order of 1500: price = low of 1440..1499 = P-1, the low P-5 of bar 1500 is no part of it; reached at 1500 already, late one waits
M = flat(); M.L[1450] = P - 1; M.L[1500] = P - 5; M.L[1513] = P - 2
eq("waiting order, on time and late", [lates(M, ch("limit", [1500], [0]), d)[0][1] for d in (0, 1)], [1500, 1513])
M.L[1513] = P; M.L[1514] = P - 2
eq("late waiting order still ends at +13", len(lates(M, ch("limit", [1500], [0]), 1)), 0)
# no bars from the signal on: the order (60-bar low P-1) is alive until 1513, however late the first bar comes; other kinds wait 5 minutes
for d in (0, 2):
    for k, there in ((7, 1), (13, 1), (14, 0)):
        M = flat(gone=range(1500, 1500 + k)); M.L[1450] = P - 1; i = int(np.searchsorted(M.t, 1500 + k + START)); M.L[i] = P - 2
        r = lates(M, ch("limit", [1500], [0]), d)
        # filled at P-1.195 inside the first bar, held 30 minutes, closed at P
        eq(f"waiting order, first bar {k} minutes after the signal, late {d}", [(int(M.t[a[1]]) - START, int(M.t[a[2]]) - START, a[3]) for a in r],
           [(1500 + k, 1530 + k, 1.195 / (P - 1.195) * P)] if there else [])
        eq(f"plain order there, late {d}", len(lates(M, ch("plain", [1500], [1560]), d)), int(k - d <= 5))
        B.OPT["limitwait"] = 1
        eq(f"waiting order, first bar {k}, late {d}, other reading", len(lates(M, ch("limit", [1500], [0]), d)), int(k - d <= 5))
        B.OPT["limitwait"] = 0
# the first bar opens below the order: filled at the open P-3
M = flat(gone=range(1500, 1507)); M.L[1450] = P - 1; i = int(np.searchsorted(M.t, 1507 + START)); M.O[i] = M.L[i] = P - 3
eq("waiting order, late first bar opens below it", lates(M, ch("limit", [1500], [0]), 0)[0][3], 3 / (P - 3) * P)
# bar 1501 reaches the price, then nothing until 1507: on time filled at 1501, two minutes late at 1507
M = flat(gone=[1500, *range(1502, 1507)]); M.L[1450] = P - 1; a, b = np.searchsorted(M.t, [1501 + START, 1507 + START]); M.L[a] = M.L[b] = P - 2
eq("waiting order placed late does not see the bar before", [int(M.t[lates(M, ch("limit", [1500], [0]), d)[0][1]]) - START for d in (0, 2)], [1501, 1507])
# stop 3*sqrt(9)=9 dollars, bid low P-8.6: signals 1500 and 1505, both out at 1509. on time: vol3 3, first stop 9 holds -> only the first.
# late: entry 1501, stop 3*sqrt(8) = 8.49 is hit at 1503 -> free at 1504, so the signal of 1505 is taken too
M = flat(); M.L[1503] = P - 8.405; c = ch("plain", [1500, 1505], [1509, 1509])
eq("on time, one trade", [a[:3] for a in lates(M, c, 0, 3.)], [(0, 1500, 1509)])
eq("late, chosen again", [a[:3] for a in lates(M, c, 1, 3.)], [(0, 1501, 1503), (1, 1506, 1509)])
B.OPT["latepick"] = 1
eq("late, other reading: on-time choice", [a[:3] for a in lates(M, c, 1, 3.)], [(0, 1501, 1503)])
B.OPT["latepick"] = 0


# who takes part: every mix of the two keys; expected answers typed from the rule
WHO = [({}, 1), (dict(report=False), 1), (dict(report=True), 0), (dict(system=None), 1), (dict(system=None, report=True), 0),
       (dict(system=True), 1), (dict(system=True, report=True), 1), (dict(system=False), 0), (dict(system=False, report=True), 0),
       (dict(system=True, report=False), 1), (dict(system=False, report=False), 0), (dict(system=None, report=False), 1)]
def slow_weight(tr, tm, Y):
    """mean, error, average hold of one channel and side, trade by trade"""
    day, g, h = {}, [], []
    for e, x, v in zip(tr["e"], tr["x"], tr["gross"]):
        if dt.date(2012, 1, 1) <= dt.date(1970, 1, 1) + dt.timedelta(int(tm[x]) // 1440) < dt.date(Y, 1, 1):
            day.setdefault(int(tm[x]) // 1440, []).append(v); g.append(v); h.append(tm[x] - tm[e])
    m = sum(g) / len(g)
    return m, math.sqrt(sum((sum(a) - len(a) * m) ** 2 for a in day.values()) * len(day) / (len(day) - 1)) / len(g), sum(h) / len(h)
def slow_shrink(ms):
    """expected gain of each (m, error), plain products instead of logs"""
    z = [m / s for m, s in ms]
    f = lambda a, w: math.exp(-a * a / 2 / w) / math.sqrt(w)
    best = max(((p, k) for p in (.001, .003, .01, .03, .1, .3) for k in (1, 2, 3, 5, 8)),
               key=lambda q: math.prod((1 - q[0]) * f(a, 1) + q[0] * f(a, 1 + q[1] ** 2) for a in z))
    p, k = best
    return [max(0, p * f(a, 1 + k * k) / ((1 - p) * f(a, 1) + p * f(a, 1 + k * k)) * a * k * k / (1 + k * k) * s) for a, (_, s) in zip(z, ms)]
rs = np.random.default_rng(5)
q = Fake(); q.t = B.ymin(2013) + np.arange(80 * 96) * 15                     # 80 days of 15-minute bars
C = [dict(id=i, row=i, pool="O", kind="plain", **a) for i, (a, _) in enumerate(WHO)]
book = []
for i in range(len(C)):
    e = np.arange(0, 80 * 96 - 9, 48)
    g = rs.normal(.2 + .1 * i, 2, len(e))
    book.append([dict(e=e, x=e + 1 + (i % 2), gross=a * g) for a in (1, -1)])
W, H = B.weights(q, C, book, 2015)
ref, hold = np.zeros(W.shape), np.zeros(W.shape)
for v in (0, 1):
    st = [slow_weight(book[i][v], q.t, 2015) for i in range(len(C))]
    hold[:, v] = [a[2] for a in st]
    for h in (15, 30):                                                        # the two hold groups used here
        k = [i for i in range(len(C)) if WHO[i][1] and st[i][2] == h]
        ref[k, v] = slow_shrink([st[i][:2] for i in k])
eq("weights, who takes part", W, ref)
eq("average holds of all channels", H, hold)
eq("weights, some positive, none outside", [(W[[i for i in range(12) if WHO[i][1]]] > 0).sum() > 3, W[[i for i in range(12) if not WHO[i][1]]].sum()], [1, 0])
# decisions: one channel alone with a voice above the cost trades only when it takes part
def voice(a, w=.5):
    M = flat(4000); M.vol[:] = 1.5 / P / 2
    C = [dict(id=0, row=1, pool="O", kind="plain", dec=np.array([1500]) + START, s=np.array([1]), out=np.array([1560]) + START, **a),
         dict(id=1, row=2, pool="O", kind="plain", dec=np.array([1700]) + START, s=np.array([1]), out=np.array([1760]) + START)]
    return [r[6] for r in B.run_system(M, C, np.array([[w, 0], [w, 0]]), np.full((2, 2), 60.), B.Fuse(np.eye(2)), lambda a, b: 1., {}, False)]
eqs("decisions, who takes part", [voice(a) for a, _ in WHO], [[0, 1] if y else [1] for _, y in WHO])


def slow(M, kind, own, s, dec, out, hold, late=0):
    """the same trade, one bar at a time; late = minutes added to the decision minute"""
    t, n = M.t, M.n
    e = next((i for i in range(n) if t[i] >= dec + late), None)
    if e is None or kind != "limit" and t[e] - dec - late > 5:
        return None
    E, ny = M.O[e], min(a for a in M.ny if a > dec)
    if kind == "limit":
        z = [i for i in range(e + 1) if t[i] < dec][-60:]                # bars closed before the signal, not before the late minute
        if len(z) < 60:
            return None
        lim, f = (min(M.L[i] for i in z) if s > 0 else max(M.H[i] for i in z)), None
        for i in range(e, n):
            if t[i] > dec + 13:
                break
            ask_or_bid_open, reach = M.O[i] + s * M.hm[i], (M.L[i] if s > 0 else M.H[i]) + s * M.hm[i]
            if s * (ask_or_bid_open - lim) <= 1e-9:
                f, E = i, M.O[i]
                break
            if s * (reach - lim) <= 1e-9:
                f, E = i, lim - s * M.hm[i]
                break
        if f is None:
            return None
        e, out = f, min(t[f] + hold, ny)
    x = next((i for i in range(n) if t[i] >= out), None)
    vol = M.vol[e]
    if x is None or x <= e or vol != vol:
        return None
    T = {"flip": ny - t[e], "limit": hold}.get(kind, out - t[e])
    d, g = own or [min(2 * vol * math.sqrt(max(T, 0)), 15 / P)] * 2
    if own:
        T = d * d / vol / vol / 4
    u = (int(t[e]) * 2654435761 % 2**32) / 2**32 * 1000
    r, col = int(u), next((j for j, a in enumerate(slip[0]) if a >= T), 8)
    more = ((1 - u + r) * slip[1][r, col] + (u - r) * slip[1][r + 1, col]) / 1e4 * P
    best, end = E, None
    for i in range(e, x):
        h = M.hm[i]
        S, tg = (best if kind == "trail" else E) - s * d * E, E + s * g * E
        op, worst, good = M.O[i] - s * h, (M.L[i] if s > 0 else M.H[i]) - s * h, (M.H[i] if s > 0 else M.L[i]) - s * h
        if kind == "target" and i > e and s * (op - tg) >= -1e-9:
            end = (i, 2, s * (M.O[i] / E - 1) * P)
        elif s * (worst - S) <= 1e-9:
            end = (i, 1, s * (M.O[i] / E - 1) * P) if i > e and s * (op - S) <= 1e-9 else \
                  (i, 1, s * (best - E) / E * P - (d * P - h / E * P) - more if kind == "trail" else -max(0, d * P - h / E * P) - more)
        elif kind == "target" and s * (good - tg) >= -1e-9 * E:
            end = (i, 2, (g + h / E) * P)
        if end:
            break
        best = max(best, M.H[i]) if s > 0 else min(best, M.L[i])
    i, w, v = end or (x, 0, s * (M.O[x] / E - 1) * P)
    return [e, i, w, v, v - M.h39[e] - M.h39[i], v - M.h28[e] - M.h28[i], t[i] + 1 if w else min(t[i], out)]



def slow_list(M, c, own, v, late):
    """one trade at a time over a channel, plainly: old decision minutes, free minute of the late trade"""
    free, res = -1, []
    for k in sorted(range(len(c["dec"])), key=lambda k: c["dec"][k]):
        if c["dec"][k] >= free:
            a = slow(M, c["kind"], own, int(c["s"][k]) * v, int(c["dec"][k]), int(c["out"][k]), c["hold"], late)
            if a:
                free = a[6]
                res.append((k, a[0], a[1], a[3], a[4], a[5], a[2]))
    return res


rng = np.random.default_rng(1)
slowfirst = 0
why, miss, tot, lt, moved, lbad = {}, 0, 0, 0, 0, 0
for rep in range(6):
    n = 2600
    t = np.sort(rng.choice(3000, n, replace=False)) + START
    for a in rng.choice(np.arange(1300, 2900), 40, replace=False): t = t[(t < START + a) | (t >= START + a + 9)]       # holes of 9 minutes
    n = len(t)
    st = rng.normal(0, .0006, (n, 4))
    C = 1500 * np.exp(np.cumsum(st.sum(1)) * .5)
    O = np.r_[1500, C[:-1]] * np.exp(rng.normal(0, .0003, n))
    H, L = np.maximum(O, C) * np.exp(abs(st[:, 0])), np.minimum(O, C) * np.exp(-abs(st[:, 1]))
    M = B.Market(t, np.array([O, H, L, C]), np.ones(n), rng.uniform(.1, 1, 24), slip)
    k = np.exp(abs(rng.normal(0, .5, n)))
    M.h39, M.h28 = M.h39 * k, M.h28 * k
    M.hm, M.vol = M.h39 * O / P, M.vol * rng.uniform(.1, 1, n)
    for kind, sp in (("plain", None), ("flip", None), ("trail", None), ("target", None), ("target", (.01, .005)), ("target", (.002, .003)), ("limit", None)):
        N = 120
        dec = rng.integers(1300, 2990, N) + START
        out, s = dec + rng.integers(1, 300, N), rng.choice([-1, 1], N)
        r = B.simulate(M, kind, sp, s, dec, dec, out, np.full(N, 45))
        for j in range(N):
            a = slow(M, kind, sp, s[j], dec[j], out[j], 45)
            b = [r[q][j] for q in ("e", "x", "why", "gross", "n39", "n28", "free")] if r["ok"][j] else None
            tot += 1
            slowfirst += kind == "limit" and a is not None and t[np.searchsorted(t, dec[j])] - dec[j] > 5
            q = (kind, sp, None if a is None else a[2])
            why[q] = why.get(q, 0) + 1
            if (a is None) != (b is None) or a is not None and not np.allclose(a, b, atol=1e-8, rtol=0):
                miss += 1
                if miss < 6:
                    print("DIFF", kind, a, b)
    # late entry: whole channels, both sides, 0 1 2 minutes
    for kind, sp in (("plain", None), ("flip", None), ("trail", None), ("target", None), ("target", (.002, .003)), ("limit", None)):
        dec = np.sort(rng.integers(1300, 2990, 60)) + START
        c = dict(kind=kind, dec=dec, s=rng.choice([-1, 1], 60), out=dec + rng.integers(1, 60, 60), hold=45)
        r0 = {v: B.alone(M, c, sp, v) for v in (1, -1)}
        for v in (1, -1):
            for d in (0, 1, 2):
                k0 = B.one_at_a_time(dec, r0[v]["free"], r0[v]["ok"])
                a, b = slow_list(M, c, sp, v, d), B.late_trades(M, c, sp, v, d, k0)
                lt += len(b); moved += d > 0 and [q[:2] for q in b] != [q[:2] for q in B.as_list(r0[v], k0)]
                if len(a) != len(b) or len(a) and not np.allclose(a, b, atol=1e-8, rtol=0):
                    lbad += 1
                    print("DIFF late", kind, v, d, len(a), len(b))
print("late channels: trades", lt, "lists that differ from the on-time ones", moved, "of 144, wrong", lbad)
bad += lbad
print("random orders", tot, "different", miss, why)
bad += miss
print("random waiting orders filled though the first bar came after more than 5 minutes:", slowfirst)
bad = int(bad + (slowfirst == 0))

if "full" in sys.argv:
    base = dt.date(1970, 1, 1)
    days = np.arange((dt.date(2011, 6, 1) - base).days, (dt.date(2016, 2, 1) - base).days)
    days = days[(days + 3) % 7 < 5]
    t = (days[:, None] * 1440 + np.arange(60, 1439, 5)).ravel()               # one bar in five: little memory
    n = len(t)
    C = 1300 * np.exp(np.cumsum(rng.normal(0, .0002, n)))
    O = np.r_[1300, C[:-1]]
    H, L, ch = np.maximum(O, C) * 1.0001, np.minimum(O, C) * .9999, []
    for i in range(24):
        dec = np.sort(rng.choice(t, 6000, replace=False))
        k = np.searchsorted(t, dec)
        fwd = np.where(C[np.minimum(k + 10, n - 1)] > O[k], 1, -1)
        s = np.where(rng.random(6000) < .85, fwd, rng.choice([-1, 1], 6000))
        ch.append(dict(id=f"c{i}", row=300 + i // 2, pool="IO"[i % 2], kind=("plain", "flip", "trail", "target", "limit", "plain")[i % 6],
                       dec=dec, s=s, out=dec + (15, 40, 90)[i % 3], hold=30, first=2012, learn=i < 4, report=i in (5, 11), **({"system": True} if i == 11 else {"system": False} if i == 17 else {})))
    ch[3].update(row=283, stop=.002, goal=.003); ch[9].update(row=295)       # 295 without its distances
    ev = lambda h, k: days[5::k] * 1440 + h
    with open("t_in.pkl", "wb") as f:
        pickle.dump(dict(t=t, P=np.array([O, H, L, C]), sp=rng.uniform(.2, .4, n), hours=np.full(24, .3),
                         news=[ev(930, 11), ev(930, 12), ev(1260, 17)], C=ch, count=dict(I=100, O=100), rnd=rng.uniform(0, 9, (24, 2))), f)
    B.main("t_in.pkl", "t_out.pkl")
    with open("t_out.pkl", "rb") as f:
        Z = pickle.load(f)
    for q, v in Z["system"].items():
        print(q, len(v), np.round(np.mean([a[3:6] for a in v], 0), 3) if v else "")
        for a, b in zip(v, v[1:]):
            assert b[0] >= a[1]
    print(Z["table"]["c0", "ตาม"])
    eqs("row 283 traded, row 295 without distances not", [Z["table"]["c3", "ตาม"]["n"] > 0, Z["table"]["c9", "ตาม"]["n"]], [True, 0])
    eqs("late keys", set(Z["late"]), {(d, c["id"], v) for c in ch for v in (1, -1) for d in ((1, 2) if c["pool"] == "O" else (1,))})
    eqs("late trades exist, 7 fields", [min(len(a) for q, a in Z["late"].items() if q[1] != "c9") > 0, {len(b) for a in Z["late"].values() for b in a}], [True, {7}])
    eqs("weights of report, report+system, system False", [bool(Z["W"][2015][0][i].any()) for i in (5, 11, 17)], [False, True, False])
    eqs("none of the channels outside owns a trade", {a[6] for v in Z["system"].values() for a in v} & {5, 17}, set())
    r = Z["table"]["c1", "ตาม"]; eq("limit of the other rows", r["crit"], B.stats.t.isf(.016 / 100 / 2, r["days"] - 1))
    print(np.round(np.c_[Z["W"][2015]], 2)[:8])
print("checks", cnt, "failed", bad)
sys.exit(bad > 0)
