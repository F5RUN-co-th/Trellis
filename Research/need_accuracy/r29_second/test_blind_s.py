"""system S worked out by hand, every row of 4.2 and every bullet of 4.3, plus a bar-by-bar copy on random prices
usage: test_blind_s.py [mutants]     (mutants = also break blind_s on purpose and name the checks that notice)"""
import sys, math, types
import numpy as np
import blind as B
import blind_s as S

P = B.PRICE
SL = B.load_slip("slip.csv")
START = B.ymin(2015) + 14 * 1440
QUIET = "mutants" in sys.argv
B.say = S.say = lambda *a: None


def market(n=2200, gone=(), vol3=9., slip=0.):
    """flat price P; ordinary stop = vol3 dollars * sqrt(minutes), at most 15; half cost .195 and .14; slippage slip/10,000 of the entry"""
    k = np.array([i for i in range(n) if i not in gone])
    M = B.Market(k + START, np.full((4, len(k)), P), np.ones(len(k)), np.zeros(24), (SL[0], SL[1] * 0 + slip))
    M.vol[:] = vol3 / P / 2
    return M


def ch(d, o, s, kind="plain", **k):
    """one signal, its own row"""
    return dict(pool="O", kind=kind, dec=np.array([d]) + START, s=np.array([s]), out=np.array([o]) + START, hold=60, **k)


def play(S, M, chs, w, delay=0, avg=60., **opt):
    """trades as [entry minute, exit minute, side, gross, net39, net28, channel], counts"""
    M.hm, M.tabs = M.h39 * M.O / P, {}
    C = [dict(c, id=i, row=c.get("row", i + 1)) for i, c in enumerate(chs)]
    old = dict(S.OPT); S.OPT.update(opt)
    a, n, notes = S.run_s(M, C, np.c_[np.array(w, float), np.zeros(len(C))], np.full((len(C), 2), avg), B.Fuse(np.eye(len(C))),
                          lambda a, b: 1., {}, delay)
    S.OPT.update(old)
    play.more = [r[7:] for r in a]
    return [[int(M.t[r[0]]) - START, int(M.t[r[1]]) - START, *r[2:7]] for r in a], {k: v for k, v in n.items() if v}, notes


def tests(S):
    bad, cnt = [], [0]

    def eq(name, a, b):
        cnt[0] += 1
        try:
            ok = np.shape(a) == np.shape(b) and np.allclose(np.asarray(a, float), np.asarray(b, float), atol=1e-7, rtol=0)
        except (TypeError, ValueError):
            ok = a == b
        if not ok:
            bad.append(name)
        if not QUIET:
            print("ok  " if ok else "FAIL", name, "" if ok else (a, b))

    buy = ch(1500, 1560, 1)                                  # voice .6: g = .6, over the .39 line; leaves at 1560
    base = [1500, 1560, 1, 0, -.39, -.28, 0]                 # it alone on a flat price

    # ---- 4.2 row 1: below the line, or both sides equal
    a, n, _ = play(S, market(), [buy, ch(1530, 1590, -1)], [.6, .38])
    eq("4.2/1 below the line: held", a, [base]); eq("4.2/1 reason", n, dict(no_offer=1))
    a, n, _ = play(S, market(), [buy, ch(1530, 1590, -1), ch(1530, 1590, 1)], [.6, 3, 3])
    eq("4.2/1 both sides equal: held", a, [base]); eq("4.2/1 equal, reason", n, dict(no_offer=1))
    # ---- 4.2 row 2: waiting order
    a, n, _ = play(S, market(), [buy, ch(1530, 0, -1, "limit")], [.6, 3])
    eq("4.2/2 waiting order: held", a, [base]); eq("4.2/2 counted", n, dict(limit_offer=1))
    # ---- 4.2 row 3: extend. first stop .5*sqrt(60) = 3.87; at 1530 the price is P+5, the offer leaves at 1594: stop .5*sqrt(64) = 4 (times (P+5)/P)
    def up(low=None, **k):
        M = market(vol3=.5, **k)
        for q in (M.O, M.H, M.L, M.C): q[1530:] = P + 5
        if low is not None: M.L[1540] = low
        return M
    longer = ch(1530, 1594, 1)
    a, n, z = play(S, up(), [buy, longer], [.6, .5])
    eq("4.2/3 later exit, one round trip of cost", a, [[1500, 1594, 1, 5, 4.61, 4.72, 0]]); eq("4.2/3 counted", n, dict(extend=1))
    eq("4.2/3 both channels remembered", z, [((0, 1), "time")])
    # stop = P+5-4(P+5)/P; bid low = low - .195(P+5)/P... bar half cost .195*(P+5)/P. mid gain at the stop = 5 - (4-.195)(P+5)/P - slip 2/10,000*P
    f = (P + 5) / P
    a, n, _ = play(S, up(P + 5 - 3.8051 * f, slip=2.), [buy, longer], [.6, .5])
    g = 5 - 3.805 * f - 2e-4 * P
    eq("4.2/3 stop moved to the distance of the offer", a, [[1500, 1540, 1, g, g - .39, g - .28, 0]])
    a, n, _ = play(S, up(P + 5 - 3.8049 * f), [buy, longer], [.6, .5])
    eq("4.2/3 a hair above the moved stop: held", a[0][1], 1594)
    # bar 1530: open P-3, low P-4: the old stop (bid P-3.87) would be hit, the new one (P-3-4) is in force first
    M = market(vol3=.5); M.O[1530] = P - 3; M.L[1530] = P - 4
    eq("4.2/3 in force before the stop of that bar", play(S, M, [buy, longer], [.6, .5])[0], [[1500, 1594, 1, 0, -.39, -.28, 0]])
    # never more than 15 from the first entry: open P-10, distance of the offer 15 -> would be P-25, is P-15. bid low P-15.001 stops, at mid P-14.805
    M = market(); M.O[1530] = P - 10; M.L[1530] = P - 10; M.L[1540] = P - 14.806
    a = play(S, M, [buy, longer], [.6, .5])[0]
    eq("4.2/3 at most 15 from the entry", a, [[1500, 1540, 1, -14.805, -15.195, -15.085, 0]])
    M.L[1540] = P - 14.804
    eq("4.2/3 just inside 15", play(S, M, [buy, longer], [.6, .5])[0][0][1], 1594)
    # g, t0, h renewed at 1530: .9, 1530, exit 1594. at 1562 half is left = .45: a sell of net .44 does not switch, .46 does.
    # (old g .6 would be left with 0 after 1560)
    for x, k in ((.44, 0), (.46, 1)):
        n = play(S, market(), [buy, longer, ch(1562, 1622, -1)], [.6, .9, .39 + x])[1]
        eq(f"4.2/3 expected gain renewed, offer {x}", n.get("switch", 0), k)
    # twice in a row, the second one from a signal 3 minutes old is the same rule: 1530 -> 1594, 1580 -> 1700
    a, n, z = play(S, market(), [buy, longer, ch(1580, 1700, 1)], [.6, .5, .5])
    eq("4.2/3 extended twice", a, [[1500, 1700, 1, 0, -.39, -.28, 0]]); eq("4.2/3 three channels", z, [((0, 1, 2), "time")])
    # slippage column of the offer (64 minutes -> 120 = column 6), first order 60 -> column 5; table filled with 1..9
    M = up(P - 50); M.slip = np.tile(np.arange(1., 10), (1001, 1))
    eq("4.2/3 slippage by the hold of the offer", play(S, M, [buy, longer], [.6, .5])[0][0][3], 5 - 3.805 * f - 6e-4 * P)
    # ---- 4.2 row 4: same side, other cases
    for name, second, first in (("same exit", ch(1530, 1560, 1), buy), ("earlier exit", ch(1530, 1550, 1), buy),
                                ("offer with a target", ch(1530, 1594, 1, "target"), buy), ("offer that leaves by signal", ch(1530, 1594, 1, "flip"), buy),
                                ("offer with a trailing stop", ch(1530, 1594, 1, "trail"), buy)):
        a, n, _ = play(S, market(), [first, second], [.6, 3])
        eq(f"4.2/4 {name}: held", a, [base]); eq(f"4.2/4 {name}, reason", n, dict(same_side_other=1))
    for kind in ("target", "flip", "trail"):
        n = play(S, market(), [ch(1500, 1560, 1, kind), longer], [.6, 3])[1]
        eq(f"4.2/4 held trade is {kind}", n, dict(same_side_other=1))
    # ---- 4.2 rows 5 and 6: at 1530 half of .6 is left = .3; net offer .31 switches, .29 and exactly less do not
    sell = ch(1530, 1590, -1)
    def two(M): M.O[1530:] = P + 2; M.H[1530:] = P + 2; M.L[1530:] = P + 2; M.H[1529] = P + 2; return M
    a, n, z = play(S, two(market()), [buy, sell], [.6, .70])
    eq("4.2/5 switch", a, [[1500, 1530, 1, 2, 1.61, 1.72, 0], [1530, 1590, -1, 0, -.39, -.28, 1]])
    eq("4.2/5 counted", n, dict(switch=1)); eq("4.2/5 how each ended", z, [((0,), "switch"), ((1,), "time")])
    a, n, _ = play(S, two(market()), [buy, sell], [.6, .68])
    eq("4.2/6 less than what is left: held", a, [[1500, 1560, 1, 2, 1.61, 1.72, 0]]); eq("4.2/6 reason", n, dict(opposite_not_better=1))
    # 0.5 at half way leaves exactly .25; net .64 - .39 = .25 in exact numbers is not more. binary: .75-.5 with cost .5
    M = market(); M.hours[:] = .5
    eq("4.2/6 exactly equal: held", play(S, M, [ch(1500, 1564, 1), ch(1532, 1592, -1)], [.5, .75])[1], dict(opposite_not_better=1))
    # what is left never goes below zero: leaves by signal, average hold 60, still held at 1700: 0 left, net .01 switches, net -.01 is no offer
    for w, k in ((.40, dict(switch=1)), (.38, dict(no_offer=1))):
        eq(f"4.1 nothing left, offer {w}", play(S, market(), [ch(1500, 1900, 1, "flip"), ch(1700, 1760, -1)], [.6, w])[1], k)
    # cost .5 and voice .5: net offer exactly 0, nothing left (0): 0 is not more than 0 -> held
    M = market(); M.hours[:] = .5
    eq("4.1 nothing left, net offer exactly zero: held", play(S, M, [ch(1500, 1900, 1, "flip"), ch(1700, 1760, -1)], [.6, .5])[1], dict(opposite_not_better=1))
    # age of the voice: two rows .3 of 1500 and .3 of 1503 -> decided 1503, g = .3*(1-3/60)+.3 = .585; lead is the row of 1503, exit 1563
    # half way (1533) .2925 is left
    for x, k in ((.29, 0), (.295, 1)):
        eq(f"4.1 counted from the decision, offer {x}", play(S, market(), [ch(1500, 1560, 1), ch(1503, 1563, 1), ch(1533, 1593, -1)], [.3, .3, .39 + x])[1].get("switch", 0), k)
    # lead is the older voice: .5 of 1500 (exit 1560) and .1 of 1503... g = .475+.1 = .575 at 1503, expected exit 1560 -> at 1530 .575*30/57 = .30263
    M = market(); M.hours[:] = .5
    for x, k in ((.302, 0), (.303, 1)):
        eq(f"4.1 expected exit from the signal minute, offer {x}", play(S, M, [ch(1500, 1560, 1), ch(1503, 1563, 1), ch(1530, 1590, -1)], [.49, .1, .5 + x])[1].get("switch", 0),
           int(x > (.49 * .95 + .1) * 30 / 57))

    # held on from 1530 (stop 15 under the open); bar 1540 opens 5 up with half a spread of 16: bid opens above the stop, then reaches it -> out at -15 + 16
    M = market(); M.h39[1540] = 16; M.O[1540] = M.H[1540] = P + 5; M.L[1540] = P - 2
    eq("moved stop, half spread wider than the stop", [q[:4] for q in play(S, M, [buy, longer], [.6, 3])[0]], [[1500, 1540, 1, -15 + 16 * (P + 5) / P]])

    # ---- 4.3 bullet 1: open of the first bar, at most 5 minutes
    a, n, _ = play(S, two(market(gone=range(1530, 1535))), [buy, sell], [.6, 3])
    eq("4.3/1 bar 5 minutes later", [q[:2] for q in a], [[1500, 1535], [1535, 1590]])
    a, n, _ = play(S, market(gone=range(1530, 1536)), [buy, sell], [.6, 3])
    eq("4.3/1 bar 6 minutes later: held", a, [base]); eq("4.3/1 reason", n, dict(no_price_switch=1))
    a, n, _ = play(S, market(gone=range(1530, 1536)), [buy, longer], [.6, 3])
    eq("4.3/1 extending, bar 6 minutes later: held", (a, n), ([base], dict(no_price_extend=1)))
    eq("4.3/1 extending, other reading", play(S, market(gone=range(1530, 1536)), [buy, longer], [.6, 3], extwait=1)[0][0][1], 1594)
    # ---- bullet 2: old trade left at or before that open: nothing opens, next signal by the rules of B
    late = ch(1570, 1630, -1)
    a, n, _ = play(S, market(), [buy, ch(1559, 1619, -1), late], [.6, 3, 3], delay=1)
    eq("4.3/2 left by time at that open", [q[:3] for q in a], [[1501, 1560, 1], [1571, 1630, -1]])
    eq("4.3/2 reason", n, dict(old_left_before_switch=1))
    M = market(); M.L[1530] = P - 20                          # stop 15 in bar 1530, switch decided 1530, bar 1531
    a, n, _ = play(S, M, [buy, sell, ch(1536, 1596, -1)], [.6, 3, 3], delay=1)
    eq("4.3/2 stop one bar before", [q[:4] for q in a], [[1501, 1530, 1, -14.805], [1537, 1596, -1, 0]])
    eq("4.3/2 stop, reason", n, dict(old_left_before_switch=1))
    M = market(); M.O[1530] = M.L[1530] = P - 20
    a, n, _ = play(S, M, [buy, sell], [.6, 3])
    eq("4.3/2 open beyond the stop", (a, n), ([[1500, 1530, 1, -20, -20.39, -20.28, 0]], dict(old_left_before_switch=1)))
    eq("4.3/2 other reading", play(S, M, [buy, sell], [.6, 3], gapfirst=1)[1], dict(switch=1))
    M = market(); M.O[1530] = M.H[1530] = P + 20              # target 15
    eq("4.3/2 open beyond the target", play(S, M, [ch(1500, 1560, 1, "target"), sell], [.6, 3])[1], dict(old_left_before_switch=1))
    a, n, _ = play(S, market(), [buy, ch(1559, 1650, 1)], [.6, 3], delay=1)
    eq("4.3/2 extending at the planned exit: left", ([q[:2] for q in a], n), ([[1501, 1560]], dict(old_left_before_extend=1)))
    # ---- bullet 3: only after the bar of the real entry. delay 2: entry bar 1502; offers of 1501 1502 are not heard, 1503 is
    for m, k in ((1501, dict(before_entry=1)), (1502, dict(before_entry=1)), (1503, dict(switch=1))):
        eq(f"4.3/3 offer at {m}", play(S, market(), [buy, ch(m, m + 60, -1)], [.6, 5], delay=2)[1], k)
    # waiting for the price: switch decided 1530, done at 1532; the offers of 1531 and 1532 are not heard (1532 = bar of the new entry)
    a, n, _ = play(S, market(), [buy, ch(1530, 1590, -1), ch(1531, 1700, 1), ch(1532, 1700, 1)], [.6, 3, 9, 9], delay=2)
    eq("4.3/3 no other offer while waiting to switch", ([q[:2] for q in a], n), ([[1502, 1532], [1532, 1590]], dict(switch=1, before_entry=2)))
    # extending decided 1530, done 1532: the offers of 1531 and 1532 are not heard, 1533 is (other reading: 1532 too)
    c = [buy, longer, ch(1531, 1700, 1), ch(1532, 1800, 1)]
    a, n, _ = play(S, market(), c, [.6, 3, 9, 9], delay=2)
    eq("4.3/3 no other offer while waiting to extend, nor in the minute it takes effect", ([q[:2] for q in a], n), ([[1502, 1594]], dict(extend=1, waiting_for_price=2)))
    eq("4.3/3 other reading", play(S, market(), c, [.6, 3, 9, 9], delay=2, pendopen=0)[1], dict(extend=2, waiting_for_price=1))
    a, n, _ = play(S, market(), [buy, longer, ch(1533, 1800, 1)], [.6, 3, 9], delay=2)
    eq("4.3/3 heard one minute later", ([q[:2] for q in a], n), ([[1502, 1800]], dict(extend=2)))
    # no bars 1530..1537. decided 1530: no price until 1535, nothing done. the offer of 1533 is heard and carried out at 1538 (5 minutes)
    for name, far, x2, new_, old_ in (("switch", sell, ch(1533, 1593, -1), [[1500, 1538], [1538, 1593]], [[1500, 1560]]),
                                      ("extend", longer, ch(1533, 1700, 1), [[1500, 1700]], [[1500, 1560]])):
        c = [buy, far, x2]
        a, n, _ = play(S, market(gone=range(1530, 1538)), c, [.6, 3, 9])
        eq(f"4.3/1 no price, {name}: next minutes decide again", ([q[:2] for q in a], n), (new_, {name: 1, "no_price_" + name: 1}))
        a, n, _ = play(S, market(gone=range(1530, 1538)), c, [.6, 3, 9], nopwait=1)
        eq(f"4.3/1 no price, {name}: other reading", ([q[:2] for q in a], n), (old_, {"no_price_" + name: 1, "waiting_for_price": 1}))
        # the very next minute is heard as well, and finds no price itself (1531 + 5 = 1536)
        a, n, _ = play(S, market(gone=range(1530, 1538)), [buy, far, dict(x2, dec=x2["dec"] - 2)], [.6, 3, 9])
        eq(f"4.3/1 no price, {name}: the minute after is heard", ([q[:2] for q in a], n), ([[1500, 1560]], {"no_price_" + name: 2}))
    # after the failed switch the other way round: extended; g t0 h of the held trade were not touched by the failed one
    a, n, _ = play(S, market(gone=range(1530, 1538)), [buy, sell, ch(1536, 1700, 1)], [.6, 3, 9])
    eq("4.3/1 failed switch, then extended", ([q[:2] for q in a], n), ([[1500, 1700]], dict(no_price_switch=1, extend=1)))
    # delay 2, no bars 1530..1538: decided 1528 -> 1530..1535 no price; decided 1532 -> 1534..1539 done at 1539
    c = [buy, ch(1528, 1588, -1), ch(1532, 1592, -1)]
    a, n, _ = play(S, market(gone=range(1530, 1539)), c, [.6, 3, 9], delay=2)
    eq("4.3/1 no price with delay", ([q[:2] for q in a], n), ([[1502, 1539], [1539, 1592]], dict(no_price_switch=1, switch=1)))
    # same, but the held trade is stopped at 1529 while the switch waits: noted as no price; the offer of 1532 enters by the rules of B
    M = market(gone=range(1530, 1539)); M.L[1529] = P - 20
    a, n, _ = play(S, M, c, [.6, 3, 9], delay=2)
    eq("4.3/1 no price, old trade stopped meanwhile", ([q[:2] for q in a], n), ([[1502, 1529], [1539, 1592]], dict(no_price_switch=1)))
    # ---- a failed switch or extension, whatever the reason: offers are heard from the minute after the decision
    # the price comes at 1534, but the first offer leaves at 1534 itself: cannot be entered. the offer of 1532 is carried out at 1534
    c, hole = [buy, ch(1530, 1534, -1), ch(1532, 1592, -1)], range(1530, 1534)
    a, n, _ = play(S, market(gone=hole), c, [.6, 3, 9])
    eq("4.3 offer cannot enter, switch: next minutes decide again", ([q[:2] for q in a], n), ([[1500, 1534], [1534, 1592]], dict(offer_cannot_enter=1, switch=1)))
    a, n, _ = play(S, market(gone=hole), c, [.6, 3, 9], cannot=0)
    eq("4.3 offer cannot enter, switch: other reading", ([q[:2] for q in a], n), ([[1500, 1560]], dict(offer_cannot_enter=1, waiting_for_price=1)))
    # delay 2, no volatility known at bar 1532: the offer of 1530 cannot be entered, that of 1531 (bar 1533) can
    for name, far, x2, new_ in (("switch", sell, ch(1531, 1591, -1), [[1502, 1533], [1533, 1591]]), ("extend", longer, ch(1531, 1700, 1), [[1502, 1700]])):
        M = market(); M.vol[1532] = np.nan
        a, n, _ = play(S, M, [buy, far, x2], [.6, 3, 9], delay=2)
        eq(f"4.3 offer cannot enter, delay, {name}", ([q[:2] for q in a], n), (new_, {name: 1, "offer_cannot_enter": 1}))
        a, n, _ = play(S, M, [buy, far, x2], [.6, 3, 9], delay=2, cannot=0)
        eq(f"4.3 offer cannot enter, delay, {name}: other reading", ([q[:2] for q in a], n), ([[1502, 1560]], dict(offer_cannot_enter=1, waiting_for_price=1)))
    # delay 2, stop in bar 1531, switch decided 1530 for bar 1532. 1531 is heard (its own switch also comes too late), 1532 enters by the rules of B
    M = market(); M.L[1531] = P - 20
    c = [buy, sell, ch(1531, 1591, -1), ch(1532, 1592, -1)]
    for o, k in ((0, dict(old_left_before_switch=2)), (1, dict(old_left_before_switch=1, waiting_for_price=1))):
        a, n, _ = play(S, M, c, [.6, 3, 9, 27], delay=2, leftwait=o)
        eq(f"4.3 old trade left first, reading {o}", ([q[:2] for q in a], n), ([[1502, 1531], [1534, 1592]], k))
    # held trade planned out at 1560, delay 2: extension decided 1558 comes too late, 1559 is heard and comes too late as well
    a, n, _ = play(S, market(), [buy, ch(1558, 1650, 1), ch(1559, 1650, 1)], [.6, 3, 9], delay=2)
    eq("4.3 old trade left first, extending", ([q[:2] for q in a], n), ([[1502, 1560]], dict(old_left_before_extend=2)))
    # both decided for the same bar 1533, which opens beyond the stop: it has left for the switch of 1530, so the extension of 1531 cannot bring it back
    M = market(gone=range(1530, 1533)); M.O[1530] = M.L[1530] = P - 20        # position 1530 = minute 1533
    a, n, _ = play(S, M, [buy, sell, ch(1531, 1594, 1)], [.6, 3, 9])
    eq("4.3 a trade that has left stays left", ([q[:4] for q in a], n), ([[1500, 1533, 1, -20]], dict(old_left_before_switch=1, old_left_before_extend=1)))
    # ---- bullet 4: switch at the open before the stop of that bar
    M = market(); M.L[1530] = P - 50
    a, n, _ = play(S, M, [buy, sell], [.6, 3])
    eq("4.3/4 switch before the stop inside the bar", (a, n), ([[1500, 1530, 1, 0, -.39, -.28, 0], [1530, 1590, -1, 0, -.39, -.28, 1]], dict(switch=1)))
    # ---- bullet 5: half costs of the real minutes: entry .195, switch minute 3 times .195, exit of the new trade 2 times
    M = market(); M.h39[1530] *= 3; M.h28[1530] *= 3; M.h39[1590] *= 2; M.h28[1590] *= 2
    a = play(S, M, [buy, sell], [.6, 3])[0]
    eq("4.3/5 costs", [q[4:6] for q in a], [[-.195 - .585, -.14 - .42], [-.585 - .39, -.42 - .28]])
    # stop of the new trade counted anew: .5*sqrt(60) = 3.87298 above the entry P+2 (times (P+2)/P)
    f = (P + 2) / P; d = .5 * math.sqrt(60)
    for x, k in ((-1e-4, 1590), (1e-4, 1540)):
        M = two(market(vol3=.5)); M.H[1540] = P + 2 + (d - .195 + x) * f
        eq(f"4.3/5 stop of the new trade {x}", play(S, M, [buy, sell], [.6, 3])[0][1][1], k)
    # ---- bullet 6: delay moves the closing and the opening
    M = market()
    for i in (1530, 1531, 1532): M.O[i] = M.H[i] = P + i - 1529
    for d in (0, 1, 2):
        a = play(S, M, [buy, sell], [.6, 3], delay=d)[0]
        g = (1 + d) / (P + 1 + d) * P                         # the new sell is closed at P
        eq(f"4.3/6 delay {d}", [q[:4] for q in a], [[1500 + d, 1530 + d, 1, 1 + d], [1530 + d, 1590, -1, g]])
    # ---- bullet 7: waiting order not yet filled is not a held trade. order low P-1, filled in bar 1508, held 60 minutes
    M = market(); M.L[1450] = P - 1; M.L[1508] = P - 2
    lim = ch(1500, 0, 1, "limit")
    e = P - 1.195
    for m, k in ((1505, dict(limit_order_waiting=1)), (1508, dict(limit_order_waiting=1)), (1509, dict(switch=1))):
        a, n, _ = play(S, M, [lim, ch(m, m + 60, -1)], [.6, 5])
        eq(f"4.3/7 offer at {m}", n, k)
    eq("4.3/7 filled order closed by the switch", a[0], [1508, 1509, 1, 1.195 / e * P, 1.195 / e * P - .39, 1.195 / e * P - .28, 0])
    a, n, _ = play(S, M, [lim, ch(1530, 1594, 1)], [.6, 5])
    eq("4.3/7 filled order cannot be extended", (a[0][:2], n), ([1508, 1568], dict(same_side_other=1, limit_not_extended=1)))
    # filled in 1508, planned out 1568: 1569 is later, 1568 and 1567 are not; an offer that is not plain does not count; nor does a held flip
    for o, kind, k in ((1569, "plain", 1), (1568, "plain", 0), (1567, "plain", 0), (1594, "target", 0), (1594, "flip", 0), (1594, "trail", 0)):
        n = play(S, M, [lim, ch(1530, o, 1, kind)], [.6, 5])[1]
        eq(f"limit_not_extended, {kind} offer out {o}", n, dict(same_side_other=1, **(dict(limit_not_extended=1) if k else {})))
    eq("limit_not_extended, held flip", play(S, market(), [ch(1500, 1560, 1, "flip"), ch(1530, 1594, 1)], [.6, 5])[1], dict(same_side_other=1))
    eq("limit_not_extended, opposite side", play(S, M, [lim, ch(1530, 1594, -1)], [.6, .4])[1], dict(opposite_not_better=1))
    eq("limit_not_extended, twice", play(S, M, [lim, ch(1530, 1594, 1), ch(1540, 1700, 1)], [.6, 5, 5])[1], dict(same_side_other=2, limit_not_extended=2))
    a, n, _ = play(S, M, [lim, ch(1530, 1594, 1)], [.6, 5], limitext=0)
    eq("4.3/7 other reading", (a[0][:2], n), ([1508, 1594], dict(extend=1)))
    a, n, _ = play(S, M, [lim, ch(1530, 1594, 1), ch(1540, 1600, -1)], [.6, 5, 5])
    eq("4.3/7 filled order can still be switched", ([q[:2] for q in a], n), ([[1508, 1540], [1540, 1600]], dict(same_side_other=1, limit_not_extended=1, switch=1)))
    # the first bar comes 7, 13, 14 minutes after the signal, delays 0 and 2: held from that bar, or never filled
    for d in (0, 2):
        for k, there in ((7, 1), (13, 1), (14, 0)):
            M7 = market(gone=range(1500, 1500 + k)); M7.L[1450] = P - 1; M7.L[1500] = P - 2          # position 1500 = first bar after the hole
            a, n, _ = play(S, M7, [lim], [.6], delay=d)
            eq(f"4.3/7 first bar {k} minutes after the signal, delay {d}", ([q[:2] for q in a], n), ([[1500 + k, 1560 + k]], {}) if there else ([], dict(flat_limit_not_filled=1)))
    a, n, _ = play(S, market(), [lim, ch(1514, 1574, 1), ch(1515, 1575, 1)], [.6, .5, .5])
    eq("4.3/7 never filled: busy 15 minutes, as in B", ([q[:2] for q in a], n), ([[1515, 1575]], dict(flat_limit_not_filled=1, limit_order_waiting=1)))
    # ---- bullet 8: channels that opened, extended or replaced are listed (checked above); bullet 9: every minute has a reason
    c = [buy, longer, ch(1540, 1600, -1), ch(1550, 1610, -1), ch(1570, 1580, 1)]
    a, n, z = play(S, market(), c, [.6, .6, .5, 3, .2])
    eq("4.3/8 channels", z, [((0, 1), "switch"), ((3,), "time")])
    eq("4.3/9 every minute has one outcome", n, dict(extend=1, opposite_not_better=1, switch=1, no_offer=1))
    # ---- the added fields. first stop .5*sqrt(60) = 3.87298; offer .5*sqrt(64) = 4 from the open of 1530
    play(S, market(vol3=.5), [buy], [.6]); eq("furthest stop, plain trade", play.more[0][0], .5 * math.sqrt(60)); eq("channels, plain trade", play.more[0][1:], ([0], None))
    play(S, up(), [buy, longer], [.6, .5]); eq("furthest stop, moved closer: the first one", play.more[0][0], .5 * math.sqrt(60))
    M = market(vol3=.5); M.O[1530] = P - 3; M.L[1530] = P - 3                 # moved to P-3-4(P-3)/P
    play(S, M, [buy, longer], [.6, .5]); eq("furthest stop, moved further", play.more[0][0], 3 + 4 * (P - 3) / P); eq("channels, extended", play.more[0][1:], ([0, 1], None))
    M = market(); M.O[1530] = P - 10; M.L[1530] = P - 10; M.L[1540] = P - 14.806
    n = play(S, M, [buy, longer], [.6, .5])[1]
    eq("furthest stop, held at 15", play.more[0][0], 15); eq("counts: capped, left by the moved stop", n, dict(extend=1, extend_capped_15=1, extended_left_by_moved_stop=1))
    n = play(S, up(P - 50), [buy, longer], [.6, .5])[1]; eq("counts: left by the moved stop, not capped", n, dict(extend=1, extended_left_by_moved_stop=1))
    play(S, market(), [buy, longer, ch(1550, 1610, -1), ch(1570, 1650, -1)], [.6, .6, 3, 3])
    eq("channels, extended then switched, then extended", [q[1:] for q in play.more], [([0, 1], 2), ([2, 3], None)])
    # by signal: stop time runs to 23:50 server = minute 2870: 2870-1500 = 1370 minutes. waiting order: 60 minutes held
    play(S, market(vol3=.1), [ch(1500, 1560, 1, "flip")], [.6]); eq("furthest stop, leaves by signal", play.more[0][0], .1 * math.sqrt(1370))
    M = market(vol3=.5); M.L[1450] = P - 1; M.L[1508] = P - 2
    play(S, M, [lim], [.6]); eq("furthest stop, waiting order", play.more[0][0], .5 * math.sqrt(60))
    # both turned off = B
    a, n, _ = play(S, market(), [buy, longer, sell], [.6, 3, .1], extend=0, switch=0)
    eq("turned off", (a, n), ([base], dict(turned_off=1)))
    rnd(S, eq)
    return bad, cnt[0]


def world(rng, n=6000):
    t = np.sort(rng.choice(int(n * 1.12), n, replace=False)) + START
    for a in rng.choice(np.arange(1700, int(n * 1.12) - 50), 60, replace=False): t = t[(t < START + a) | (t >= START + a + 9)]   # holes of 9 minutes
    span, n = int(n * 1.12), len(t)
    st = rng.normal(0, .0005, (n, 3))
    C = 1500 * np.exp(np.cumsum(st[:, 0]))
    O = np.r_[1500, C[:-1]] * np.exp(rng.normal(0, .0003, n))
    H, L = np.maximum(O, C) * np.exp(abs(st[:, 1])), np.minimum(O, C) * np.exp(-abs(st[:, 2]))
    M = B.Market(t, np.array([O, H, L, C]), rng.uniform(.2, .4, n), rng.uniform(.1, .6, 24), SL)
    M.vol = M.vol * rng.uniform(.1, .6, n)
    ch = []
    for i in range(12):
        k = 45
        dec = np.sort(rng.choice(np.arange(1450, span - 10), k, replace=False)) + START
        ch.append(dict(id=i, row=i // 2, pool="O", kind=("plain", "plain", "plain", "flip", "target", "limit", "trail", "plain")[i % 8], dec=dec,
                       s=rng.choice([-1, 1], k), out=dec + rng.integers(20, 240, k), hold=45))
    return M, ch, np.c_[rng.uniform(.4, 3, 12), np.zeros(12)], np.full((12, 2), 60.)


def replica(M, C, W, hold, fuse, delay, V):
    """system S again, one bar at a time, no look ahead: state changes only when the bar arrives.
    a fresh trade that is not of kind plain keeps its planned end from blind.simulate; plain trades are walked here"""
    t, n = M.t, M.n
    sig = {}
    for c, q in enumerate(C):
        for k, a in enumerate(q["dec"].tolist()): sig.setdefault(a, []).append((c, k))
    def comes(T): return any(a in bar for a in range(T + delay, T + delay + 6))
    minutes, new, done, pos, todo, quiet, free = sorted(sig), {}, [], None, None, -1, -1
    bar = {int(a): i for i, a in enumerate(t)}
    def slipof(e, span): return float(M.through(np.array([e]), np.array([span]))[0])
    def finish(i, g, w):
        nonlocal pos
        g = g / pos["E"] * P
        done.append((pos["e"], i, pos["s"], g, g - M.h39[pos["e"]] - M.h39[i], g - M.h28[pos["e"]] - M.h28[i], pos["c"],
                     pos.get("far"), bool(pos.get("moved") and w == 1))); pos = None
    def begin(o, m, i):
        nonlocal pos, free
        q = C[o["c"]]
        r = B.simulate(M, q["kind"], None, [o["d"]], [m + delay], [o["sg"]], [q["out"][o["k"]]], [45])
        if not r["ok"][0]:
            if q["kind"] == "limit": free = o["sg"] + 15
            return
        e = int(r["e"][0]); E = M.O[e]; out = int(q["out"][o["k"]])
        pos = dict(e=e, E=E, s=o["d"], c=o["c"], kind=q["kind"], out=out, o=o, m=m, ref=E)
        if q["kind"] == "plain":
            sp = out - int(t[e]); pos["stop"] = E * (1 - o["d"] * min(2 * M.vol[e] * sp ** .5, 15 / P)); pos["slip"] = slipof(e, sp); pos["far"] = o["d"] * (E - pos["stop"]) / E * P
        else:
            pos["plan"] = int(r["x"][0]), float(r["gross"][0]), int(r["why"][0])
            if q["kind"] == "limit":
                z = [j for j in range(e + 1) if t[j] < o["sg"]][-60:]
                l = min(M.L[z]) if o["d"] > 0 else max(M.H[z])
                pos["E"] = M.O[e] if o["d"] * (M.O[e] + o["d"] * M.hm[e] - l) <= 1e-9 else l - o["d"] * M.hm[e]
                pos["out"] = min(int(t[e]) + 45, min(a for a in M.ny if a > o["sg"]))
    def move(i, T):
        """carry out an extension at the open of bar i"""
        nonlocal todo, quiet
        _, o, m = todo; todo = None
        q, s = C[o["c"]], pos["s"]; out = int(q["out"][o["k"]])
        if T - m - delay <= 5 and out > T and B.simulate(M, "plain", None, [s], [m + delay], [o["sg"]], [out], [45])["ok"][0]:
            sp = out - T; stop = M.O[i] * (1 - s * min(2 * M.vol[i] * sp ** .5, 15 / P)); far = pos["E"] * (1 - s * 15 / P)
            pos.update(kind="plain", out=out, o=o, m=m, ref=M.O[i], stop=max(stop, far) if s > 0 else min(stop, far), slip=slipof(pos["e"], sp), moved=True); quiet = max(quiet, T)     # this minute hears nothing more
            if "far" in pos: pos["far"] = max(pos["far"], s * (pos["E"] - pos["stop"]) / pos["E"] * P)
    for T in range(int(t[0]), int(t[-1]) + 1):
        i = bar.get(T)
        decided = []
        if T in sig:
            for c, k in sig[T]: new[c] = (T, k)
            for c in [c for c in new if T - new[c][0] > 5]: del new[c]
            decided = [0]
        if todo and pos and T >= pos["out"]: todo = None        # the held trade leaves at this minute: what waited for it is void
        # a switch decided earlier whose own order cannot be entered at this open is void before this minute is decided
        if i is not None and todo and todo[0] == "switch" and T >= todo[2] + delay:
            _, o, m = todo; q = C[o["c"]]
            if not B.simulate(M, q["kind"], None, [o["d"]], [m + delay], [o["sg"]], [q["out"][o["k"]]], [45])["ok"][0]: todo = None
        # an extension decided earlier takes effect at this open, before this minute is decided (not when the planned exit is here)
        if i is not None and todo and todo[0] == "extend" and T >= todo[2] + delay and pos and i > pos["e"] and T < pos["out"] and not ("plan" in pos and pos["plan"][0] == i and pos["plan"][2] == 0):
            move(i, T)
        # orders of this minute are decided first (they use closed bars only) and carried out at the first bar from T + delay
        if decided and T >= free and not (pos and "planned" in pos) and todo is None and T > quiet and not (pos and T <= t[pos["e"]]):
            busy = pos is not None and not (T >= pos["out"])
            o = V(T, dict(new))
            was = todo
            if o and busy:
                q = C[o["c"]]
                if q["kind"] != "limit":
                    if o["d"] == pos["s"]:
                        if q["kind"] == "plain" and pos["kind"] == "plain" and q["out"][o["k"]] > pos["out"]: todo = ("extend", o, T)
                    else:
                        z = pos["o"]; X = z["sg"] + z["H"]
                        if o["over"] > max(0, z["g"] * (X - T) / (X - pos["m"])): todo = ("switch", o, T)
                if todo is not was and (not comes(T) or not B.simulate(M, C[o["c"]]["kind"], None, [o["d"]], [T + delay], [o["sg"]], [C[o["c"]]["out"][o["k"]]], [45])["ok"][0]):
                    todo = None                              # no price, or an offer that cannot be entered: as if nothing had been decided
            elif o and pos is None:
                begin(o, T, i)
            elif o:
                pos["next"] = (o, T)                         # planned minute has come, no bar yet: B may already take the next one
        if i is None:
            if todo and T >= todo[2] + delay + 5: todo = None
            continue
        if pos and i < pos["e"]: continue
        s = pos["s"] if pos else 0
        go = todo is not None and T >= todo[2] + delay
        if pos and i > pos["e"]:
            nxt = pos.get("next")
            if pos["kind"] == "plain":
                if T >= pos["out"]: finish(i, s * (M.O[i] - pos["E"]), 0)
                elif go and todo[0] == "extend" and pos: pass
                elif s * (M.O[i] - s * M.hm[i] - pos["stop"]) <= 1e-9: finish(i, s * (M.O[i] - pos["E"]), 1); quiet = T
            elif pos["plan"][0] == i:
                x, g, w = pos["plan"]
                if w == 0 or abs(g - s * (M.O[i] / pos["E"] - 1) * P) < 1e-8: finish(i, g / P * pos["E"], w); quiet = T if w else quiet
            if nxt and pos is None: begin(*nxt, i)
        if go:
            what, o, m = todo; q = C[o["c"]]; todo = None
            out = int(q["out"][o["k"]])
            if pos and i > pos["e"] and T - m - delay <= 5:
                if what == "switch":
                    if B.simulate(M, q["kind"], None, [o["d"]], [m + delay], [o["sg"]], [out], [45])["ok"][0]:
                        finish(i, s * (M.O[i] - pos["E"]), 3); begin(o, m, i)
                elif T < pos["out"]:
                    todo = (what, o, m); move(i, T)
                    if "stop" in pos and s * (M.O[i] - s * M.hm[i] - pos["stop"]) <= 1e-9: finish(i, s * (M.O[i] - pos["E"]), 1); quiet = T
        if pos and i >= pos["e"]:
            s = pos["s"]
            if pos["kind"] == "plain":
                worst = (M.L[i] if s > 0 else M.H[i]) - s * M.hm[i]
                if s * (worst - pos["stop"]) <= 1e-9:
                    a = s * (pos["ref"] - pos["stop"]) - M.hm[i]; finish(i, s * (pos["ref"] - pos["E"]) - (a if pos.get("moved") else max(0, a)) - pos["slip"] * pos["E"], 1); quiet = T
            elif pos["plan"][0] == i:
                finish(i, pos["plan"][1] / P * pos["E"], 1); quiet = T
        if pos is None and todo and todo[2] <= T: todo = None
    return done


def rnd(S, eq):
    rng = np.random.default_rng(3)
    same = late = diff = total = most = links = fars = stops = limits = 0
    acts = {}
    ahead = 0
    for rep in range(6):
        M, C, W, H = world(rng)
        fuse, sw = B.Fuse(np.eye(len(C))), lambda a, b: 1.
        for d in (0, 1, 2):
            S.OPT.update(extend=0, switch=0)
            off = S.run_s(M, C, W, H, fuse, sw, {}, d)[0]
            S.OPT.update(extend=1, switch=1)
            sim = B.simulate                                 # B entered late: the same function with a later first minute
            B.simulate = lambda M, k, o, s, now, *a: sim(M, k, o, s, np.asarray(now) + d, *a)
            ref = B.run_system(M, C, W, H, fuse, sw, {}, False)
            B.simulate = sim
            same += [r[:7] for r in off] != ref
            late += len(ref)
            log = []
            a, n, _ = S.run_s(M, C, W, H, fuse, sw, {}, d, log=log)
            # the added count from the finished lists: every "same_side_other" minute, the trade held then, and the offer of that minute
            seen, V, new = 0, S.Voices(M, C, W, H, fuse, sw, {}), {}
            sig = sorted((int(x), c, k) for c, q in enumerate(C) for k, x in enumerate(q["dec"]))
            for m in [m for m, w in log if w == "same_side_other"]:
                new = {}
                for x, c, k in sig:
                    if m - 5 <= x <= m: new[c] = (x, k)
                o = V(m, new)
                r = [r for r in a if M.t[r[0]] < m][-1]
                ny = min(z for z in M.ny if z > max(x for x, c, k in sig if c == r[6] and x <= M.t[r[0]]))
                seen += C[r[6]]["kind"] == "limit" and C[o["c"]]["kind"] == "plain" and C[o["c"]]["out"][o["k"]] > min(M.t[r[0]] + 45, ny)
            limits += seen != n["limit_not_extended"]
            for k, v in n.items(): acts[k] = acts.get(k, 0) + v
            total += len(a)
            most += sum(r[7] > 15 + 1e-9 for r in a)
            links += sum(p[9] is not None for p in a) != n["switch"] or any(p[9] is not None and (q[6] != p[9] or q[0] != p[1]) for p, q in zip(a, a[1:]))
            links += any(p[8][0] != p[6] for p in a) or sum(len(p[8]) - 1 for p in a) != n["extend"]
            far = [r[7] for r in a]
            a = [r[:7] for r in a]
            b = replica(M, C, W, H, fuse, d, S.Voices(M, C, W, H, fuse, sw, {}))
            fars += len(b) != len(far) or any(q[7] is not None and abs(q[7] - f) > 1e-6 for q, f in zip(b, far))
            stops += n["extended_left_by_moved_stop"] != sum(q[8] for q in b)
            b = [q[:7] for q in b]
            if len(a) != len(b) or not np.allclose(a, b, atol=1e-6, rtol=0):
                diff += 1
                if not QUIET:
                    j = next((j for j, (x, y) in enumerate(zip(a, b)) if not np.allclose(x, y, atol=1e-6, rtol=0)), min(len(a), len(b)))
                    print("DIFF world", rep, "delay", d, len(a), len(b), "first", j, a[j:j + 2], b[j:j + 2])
            # prices from bar c on replaced: everything decided and carried out before must stay
            c = 3500
            P2 = np.array([M.O, M.H, M.L, M.C]); P2[:, c:] *= 1.03
            M2 = B.Market(M.t, P2, np.ones(M.n), M.hours, SL)
            M2.vol = np.where(np.arange(M.n) <= c, M.vol, M.vol * 1.7); M2.mult = np.where(np.arange(M.n) < c, M.mult, 1.)
            for q in ("h39", "h28"): setattr(M2, q, np.where(np.arange(M.n) < c, getattr(M, q), getattr(M2, q)))
            M2.hm = M2.h39 * M2.O / P
            log2 = []
            S.run_s(M2, C, W, H, fuse, sw, {}, d, log=log2)
            cut = lambda z: [q for q in z if q[0] + d + 14 < M.t[c]]
            ahead += cut(log) != cut(log2) or log == log2
    eq("random worlds: turned off = B, delays 0 1 2, lists that differ", same, 0)
    eq("random worlds: furthest stop, bar-by-bar copy, lists that differ", fars, 0)
    eq("random worlds: left by the moved stop, bar-by-bar copy, lists that differ", stops, 0)
    eq("random worlds: stop beyond 15, broken lists of channels", [most, links], [0, 0])
    eq("random worlds: limit_not_extended counted again from the lists, runs that differ", limits, 0)
    eq("random worlds: B trades compared", late > 500, True)
    eq("random worlds: later prices change an earlier decision", ahead, 0)
    eq("random worlds: bar-by-bar copy, lists that differ of 18", diff, 0)
    if not QUIET:
        print("     trades of S", total, "of B", late, acts)


if not QUIET:
    bad, cnt = tests(S)
    print("checks", cnt, "failed", len(bad))
    sys.exit(len(bad) > 0)

src = open("blind_s.py", encoding="utf8").read()
MUT = {
    "nothing broken": ("", ""),
    "new trade pays no entry cost": ("return (s.e, s.x, s.side, s.gross, float(s.gross - M.h39[s.e] -", "return (s.e, s.x, s.side, s.gross, float(s.gross - (M.h39[s.e] if s.e == s.ent else 0) -"),
    "cost taken when extending": ('s.gross, s.end = float(g / E * PRICE), ("time"', 's.gross, s.end = float(g / E * PRICE) - .39, ("time"'),
    "real gain instead of expected": ('o["over"] > pos.left(m)', 'o["over"] > pos.at_open(int(np.searchsorted(M.t, m)))'),
    "old trade after cost": ("s.g, s.t0, s.X = o[\"g\"]", "s.g, s.t0, s.X = o[\"over\"]"),
    "left can be negative": ("return max(0., s.g", "return min(1e9, s.g"),
    "old stop ignored": ("return s.x < i or s.x == i and", "return s.x == i and"),
    "old exit cost twice": ('s.x, s.gross, s.end = i, float(s.at_open(i)), "switch"', 's.x, s.gross, s.end = i, float(s.at_open(i)) - s.M.h39[i], "switch"'),
    "switch to the same side": ('if o["d"] == pos.side:', "if False:"),
    "g t0 h not renewed": ('        s.chans.append(o["c"])\n        s.remember(o, m)', '        s.chans.append(o["c"])'),
    "stop not moved": ("stop = max(ref - share * M.O[i],", "stop = max(v * E - share * E,"),
    "switch in the entry bar": ("if held and m <= M.t[pos.e]:", "if held and m < M.t[pos.e]:"),
    "extending channel not listed": ('        s.chans.append(o["c"])\n', ""),
    "furthest stop not kept": ("s.far = max(s.far, float(", "s.far = max(0, float("),
    "closing channel in the list": ("        s.closer = c\n", "        s.closer = c; s.chans.append(c)\n"),
    "offers heard in the minute an extension takes effect": ('pos.wait = until if OPT["pendopen"] else until - 1', "pos.wait = until - 1"),
    "deaf for 5 minutes after no price": ('if none and not OPT["nopwait"]:', "if False:"),
    "no price kills the held trade": ('note(m, "no_price_" + act)\n            continue\n        if none:', 'note(m, "no_price_" + act); pos.free = m + 1\n            continue\n        if none:'),
    "failed offer renews g t0 h": ('note(m, "no_price_" + act)\n            continue\n        if none:', 'note(m, "no_price_" + act); pos.remember(o, m)\n            continue\n        if none:'),
    "deaf after an offer that cannot enter": ('pos.wait = -1 if OPT["cannot"] else until - 1', "pos.wait = until - 1"),
    "deaf after the old trade left": ('pos.wait = 1 << 60 if OPT["leftwait"] else -1', "pos.wait = 1 << 60"),
    "extension brings back a trade that has left": ("if gone or pos.over:", "if gone:"),
    "offer that cannot enter closes the held trade": ('            pos.wait = -1 if OPT["cannot"] else until - 1\n', '            pos.wait = -1; pos.free = m + 1\n'),
    "limit_not_extended also for the same exit": ('later = int(q["out"][o["k"]]) > pos.out', 'later = int(q["out"][o["k"]]) >= pos.out'),
    "limit_not_extended for every held kind": ('q["kind"] == "plain" and pos.kind == "limit")', 'q["kind"] == "plain")'),
    "limit_not_extended for every offer": ('later and q["kind"] == "plain" and pos.kind', 'later and pos.kind'),
    "limit_not_extended without looking at the exit": ('not timed and later and', 'not timed and'),
    "filled waiting order extended": ('("plain",) if OPT["limitext"] else ("plain", "limit")', '("plain", "limit")'),
    "filled waiting order never switched": ('act = "switch" if o["over"] > pos.left(m) else', 'act = "switch" if o["over"] > pos.left(m) and pos.kind != "limit" else'),
    "15 dollar limit dropped": ("stop = max(ref - share * M.O[i], v * E -", "stop = max(ref - share * M.O[i], -1e9 + v * E -"),
}
missed, fell = [], []
for name, (a, b) in MUT.items():
    assert not a or src.count(a) == 1, name
    m = types.ModuleType("m"); m.__file__ = "blind_s.py"
    text = src.replace(a, b) if a else src
    if "s.ent" in b: text = text.replace("trades.append(p)", "p.ent = p.e if not trades or trades[-1].x != p.e else -1; trades.append(p)")
    exec(compile(text, "mutant", "exec"), m.__dict__)
    m.say = lambda *a: None
    try:
        bad, cnt = tests(m)
    except Exception as e:
        bad, cnt = [f"stopped: {type(e).__name__}"], 0
    fell += [name] if bad and bad[0].startswith("stopped: ") else []
    print(f"{name}: {len(bad)} failed", bad[:4], flush=True)
    missed += [name] if bool(bad) != bool(a) else []                                # the unchanged code must pass, every changed one must fail
print("noticed only because the program stopped:", len(fell), fell)
print("MUTANTS", "FAIL" if missed else "PASS", missed or "")
sys.exit(len(missed) > 0)
