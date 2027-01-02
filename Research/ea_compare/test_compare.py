"""Tests of compare.py (plan.md part 3). A small trading rule is walked on made bars; the false EA walks the same bars with one rule really wrong, so no column is edited by hand for the rules of part 3ข.
usage: test_compare.py            every case · test_compare.py wrong      compare.py with one line changed at a time: each must be caught · wrong <k> <m> = every m-th of them from k
Made prices only. The small rule is not one of the systems of GA-1; it has one trade rule of each kind named in the plan."""
import csv, json, math, os, random, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import compare as C
DAY, START, PRICE = 1440, 18200, 4132.477; RULES = [*C.RULES, "limit_order"]; CELLS = ("flip", "trail", "target", "plain"); NEWS = 15 / PRICE


def world(seed=1, days=54):
    """minutes, bid in cents (O H L C), average and smallest spread in points, ticks · gaps of 1 to 9 minutes, weekends, days from 01:00 to 23:54"""
    g = random.Random(seed); B, p = [], 140000
    for d in range(START, START + days):
        if (d + 3) % 7 > 4: continue
        m = 60
        while m < 1435:
            if g.random() < .004: m += g.randint(1, 9); continue
            w = 14 if g.random() < .9 else 130; o = p; c = o + round(g.gauss(0, w)); z = 900 if g.random() < .006 else 0; h, l = max(o, c) + abs(round(g.gauss(0, w / 2))) + z, min(o, c) - abs(round(g.gauss(0, w / 2))) - z; s = 20 + g.randint(0, 12) + (40 if g.random() < .02 else 0); B.append((d * DAY + m, o, h, l, c, s, s - g.randint(2, 9), g.randint(5, 300))); p = c; m += 1
    return B


def signals(B, wrong, nudge):
    """5-minute closes → {cell: [(minute, value, side)]}; side = sign of the value, 0 = none"""
    K = {}; seq = []
    for i, b in enumerate(B): K.setdefault(b[0] // 5, []).append(i)
    for k in sorted(K):
        i = K[k][-1]; seq.append(((k + 1) * 5, B[min(i + (wrong == "open_bar"), len(B) - 1)][4]))
    out = {c: [] for c in CELLS}; x = [p for _, p in seq]
    for i, (m, p) in enumerate(seq):
        for c, n in zip(CELLS, (6, 15, 30, 60)):
            v = (p - sum(x[i - n + 1:i + 1]) / n) / 100 if i >= n else 0.
            if abs(v) < (.25 if c != "flip" else 0): v = 0.
            if (c, m) in nudge: v = nudge[c, m]
            out[c].append((m, v, (v > 0) - (v < 0)))
    return out


def walk(B, wrong="", nudge={}, spread=None, force={}, tilt={}, gate={}):
    """the small rule → everything a folder needs · spread: points per minute used for the costs · tilt: {minute: how far over the line the decision is} · gate: {minute: value of the second condition of the cell plain, line .5}"""
    sp = spread or {b[0]: b[5] for b in B}; S = signals(B, wrong, nudge); T, E, used = [], [], dict.fromkeys(RULES, 0); at = {b[0]: i for i, b in enumerate(B)}; n = len(B)
    for (c, m), s in force.items(): S[c] = [(q, v, s) if q == m else (q, v, z) for q, v, z in S[c]]
    last = {c: 0 for c in CELLS}; new = {}
    for c in CELLS:
        for m, v, s in S[c]:
            if s and s != last[c]: new.setdefault(m, []).append((c, s))
            last[c] = s or last[c]
    back = {m: s for m, L in new.items() for c, s in L if c == "flip"}; turns = sorted(back); free = 0; end = lambda m: m // DAY * DAY + (1380 - 60 * ((m // DAY + 3) % 7 == 4) + (7 if wrong == "friday" and (m // DAY + 3) % 7 == 4 else 0)); half = lambda i: sp[B[i][0]] / 200
    mid = lambda i, k: B[i][k] / 100 + half(i)
    def decide(q):
        L = new[q]; late = q // DAY - START >= 27 and wrong != "weights"; v = lambda c: .35 + .1 * (3 - CELLS.index(c)) if late else .3 + .1 * CELLS.index(c); buy, sell = (sum(v(c) for c, s in L if s == z) for z in (1, -1)); net = buy - sell; cost = abs(net) - tilt[q] if q in tilt else .2 + (q // 60 % 24 == 1) * .15
        if abs(net) < 1e-9 or abs(net) - cost < 0: return None
        side = 1 if net > 0 else -1; return side, next(c for c in (CELLS if wrong == "owner" else reversed(CELLS)) if (c, side) in L), buy, sell, cost, abs(net) - cost
    for q in sorted(new):
        z = decide(q) if q >= free else None
        if not z: continue
        side, c, buy, sell, cost, over = z; m = q
        while m not in at and m < q + (12 if wrong == "wait" else 5): m += 1
        if m not in at:
            used["wait"] += 1; continue
        i = at[m]; close = end(q)
        if i < 60 or m >= close - 5: continue
        e = mid(i, 1); vol = math.sqrt(sum(math.log(B[j][4] / B[j - 1][4]) ** 2 for j in range(i - 59, i)) / 59); turn = next((x for x in turns if x > q and back[x] != side), close); plan = min(turn if c == "flip" else q + 90 + 30 * CELLS.index(c), close); long = (plan if wrong == "flip_stop" and c == "flip" else close if c == "flip" else plan) - m; far = 2 * vol * math.sqrt(max(long, 1)); dist = min(far, 1 if wrong == "cap" else 15 / e if wrong == "scale" else NEWS); used["cap"] += far > NEWS; used["scale"] += far > NEWS; used["flip_stop"] += c == "flip" and plan < close; used["friday"] += plan == close and (m // DAY + 3) % 7 == 4
        u = ((m - (120 if wrong == "slip" else 0)) * 2654435761 % 2 ** 32) / 2 ** 32; u = u - 1 if wrong == "overflow" and u >= .5 else u; slip = round(u * .3, 6); level = e * (1 - side * dist); goal = e * (1 + side * dist * .8) if c == "target" else None; best = e; j = i; why = None; more = False; stop = level; moved = False
        while True:
            b = B[j]; h = half(j); lo, hi = b[3] / 100, b[2] / 100 + (0 if wrong == "short_stop" else 2 * h)
            if b[0] >= plan and j > i or j == n - 1: why, out = "time", mid(j, 1); break
            if c == "trail" and wrong == "trail": best = max(best, mid(j, 2)) if side > 0 else min(best, mid(j, 3)); stop = best * (1 - side * dist) if side * (best - e) > 0 else stop
            if c == "plain" and wrong != "swap" and j > i and b[0] in new and (x := decide(b[0])) and x[0] == -side and x[1] in ("trail", "target"): why, out = "swap", mid(j, 1); used["swap"] += 1; E.append((len(T), b[0], "swap", x[1], stop, plan)); break
            hit = lo <= stop if side > 0 else hi >= stop; won = goal is not None and (b[2] / 100 >= goal if side > 0 else b[3] / 100 + 2 * h <= goal)
            used["target_and_stop"] += bool(hit and won); used["short_stop"] += side < 0 and hit and b[2] / 100 < stop
            if won and (not hit or wrong == "target_and_stop"): why, out = "target", goal + side * h; break
            if hit: why, out = ("trail" if moved else "stop"), stop + side * h - side * slip; used["slip"] += 1; used["trail"] += moved; break
            if c == "trail" and wrong != "trail":
                best = max(best, mid(j, 2)) if side > 0 else min(best, mid(j, 3)); z = best * (1 - side * dist)
                if side * (z - stop) > 0: stop = z; moved = True
            if not more and c == "plain" and b[0] > m and any(x == "flip" and y == side for x, y in new.get(b[0], ())) and b[0] + 120 < close:
                more = True; used["extend"] += 1
                if wrong != "extend": plan = max(plan, b[0] + 120); E.append((len(T), b[0], "extend", "flip", stop, plan))
            j += 1
        if c == "trail" and moved: E.append((len(T), B[j][0], "trail", c, stop, plan))
        gross = side * (out - e) / e * PRICE; cash = gross - (half(i) + half(j)) / e * PRICE; T.append((len(T), c, 1, q, q, m, side, e, half(i), dist * e, end(q) if c == "flip" else plan, B[j][0], why, out, half(j), slip if why in ("stop", "trail") else 0, gross, cash, buy, sell, cost, 1, over, "")); free = B[j][0] + (why != "swap")
    return dict(B=B, S=S, T=T, E=E, used=used, sp=sp, gate=gate)


def put(d, name, rows):
    with open(os.path.join(d, name + ".csv"), "w", encoding="utf-8", newline="") as f: w = csv.writer(f); w.writerow(C.COLS[name].split()); w.writerows(rows); w.writerow(["#end", len(rows)])


def save(d, W, python=False, detail=(), other=0, **head):
    """detail: cells and days written in full · other = minutes the second market is late"""
    os.makedirs(d); days = {}
    for b in W["B"]: days.setdefault(b[0] // DAY, []).append(b)
    bars = [("XAU", k, len(v), v[0][0], v[-1][0], C.fold(x for b in v for x in (b[0], *b[1:5], b[7])), C.fold(W["sp"][b[0]] for b in v)) for k, v in days.items()] + [("EUR", k, len(v), v[0][0] + other, v[-1][0] + other, C.fold(x for b in v for x in (b[0] + other, b[4] // 7)), 0) for k, v in days.items()]; put(d, "bars", bars); sig = {}
    for c in CELLS:
        for m, v, s in W["S"][c]:
            if s: sig.setdefault((c, m // DAY), []).append((m, s))
    put(d, "signals", [(c, k, len(v), C.fold(x for y in v for x in y)) for (c, k), v in sig.items()]); put(d, "trades", W["T"]); put(d, "events", W["E"])
    if detail: put(d, "detail", [x for c in CELLS for m, v, s in W["S"][c] if (c, m // DAY) in detail for x in [(c, m, "way", repr(v), 0., 1400., 1, W.get("equal", 0), -1, (v > 0) - (v < 0) if (c, m) not in W.get("says", {}) else W["says"][c, m], s, 0, int(c == "trail"))] + ([(c, m, "gate", repr(W["gate"].get(m, 1.)), .5, 1, 1, 1, 0, int(W["gate"].get(m, 1.) >= .5), s, 0, 0)] if c == "plain" else [])])
    put(d, "spread", sorted(W["sp"].items()))
    if python: put(d, "rules", [(k, int(k != "limit_order"), v) for k, v in W["used"].items()])
    H = dict(const=dict(price=PRICE, cost=.39), files=dict(weights="aa"), forced=dict(signals=0, sha="", trades=0, net=0.), symbols={s: dict(first=W["B"][0][0], last=W["B"][-1][0]) for s in ("XAU", "EUR")}, **({} if python else dict(ex5="e1", inputs=dict(spread_source="file", risk="test"), tester=dict(model="real ticks"))))
    for k, v in head.items(): H[k] = {**H[k], **v} if isinstance(v, dict) else v
    json.dump(H, open(os.path.join(d, "head.json"), "w", encoding="utf-8")); return d


class Caught(Exception): pass


BASE = {}; HASH = 15361475825941416149


def cases(loud=True, M=C):
    bad = []; T = tempfile.mkdtemp(); num = [0]
    def ok(t, c):
        if not c: bad.append(t)
        if not c and not loud: raise Caught                      # a changed program is caught by its first failed case
        if loud: print("  ok  " if c else "  FAIL", t)
    def go(p, e, f=None, hand=()):
        text = []
        try: r = M.run(p, e, f, text.append, hand)
        except Exception as x: r = f"crash {x!r}"
        return r, "\n".join(map(str, text))
    def new(): num[0] += 1; return os.path.join(T, str(num[0]))
    def alter(src, name, change):
        d = new(); shutil.copytree(src, d); p = os.path.join(d, name); s = open(p, encoding="utf-8").read(); z = change(s); assert z != s, name; open(p, "w", encoding="utf-8", newline="").write(z); return d
    def rows(f):
        def g(s): L = [x.split(",") for x in s.strip().split("\r\n" if "\r\n" in s else "\n")]; b = f(L[1:-1]); return "\r\n".join(",".join(x) for x in [L[0], *b, ["#end", str(len(b))]]) + "\r\n"
        return g
    if not BASE: B = world(); BASE.update(B=B, W=walk(B))
    B, W = BASE["B"], BASE["W"]; P, E = save(new(), W, True), save(new(), W)
    try:
        r, t = go(P, E); ok(f"the same walk passes ({len(W['T'])} trades, {len(W['E'])} events)", r == 0 and "LAYER ก PASSED" in t and "0 differ" in t); ok("it always says what was not compared", "LAYER ข (real orders in the tester): not compared" in t and "second round: not compared yet" in t)
        ok(f"a rule this system does not have is named, every other rule was used {W['used']}", "rule not in this system: limit_order" in t and "NOT PROVEN" not in t and "already put into Python because of rounding: 0" in t and all(v for k, v in W["used"].items() if k != "limit_order")); z = alter(P, "rules.csv", lambda s: s.replace(f"extend,1,{W['used']['extend']}", "extend,1,0")); r, t = go(z, E); ok("a rule no trade used is said, and is not a pass", r == 5 and "NOT PROVEN, no trade used it: extend" in t and "NOT YET PASSED" in t); z = alter(P, "rules.csv", rows(lambda R: [x for x in R if x[0] != "swap"])); r, t = go(z, E); ok("a rule missing from the list stops", r == 2 and "swap" in t)
        none = dict(W, T=[], E=[]); r, t = go(save(new(), none, True), save(new(), none)); ok("no trade at all is not a pass", r == 1 and "no trade at all" in t); f = dict(signals=3, sha="ab12", trades=4, net=-1.25); r, t = go(save(new(), W, True, forced=f), E); ok("the last result says what rounding changed", r == 0 and "rounding: 3 (list ab12) · they changed 4 trades and the net by -1.25" in t)
        g = random.Random(3); same = 0
        for k in range(6000):
            m = START * DAY + g.randint(0, 99999); D = [(m := m + 5 * g.randint(1, 9), g.choice((1, -1))) for _ in range(12)]; t = set(g.sample(range(12), 1 + k % 3)); same += M.fold(x for y in D for x in y) == M.fold(x for i, y in enumerate(D) for x in (y[0], -y[1] if i in t else y[1]))
        ok(f"one, two or three turned signals in a day always change the hash of the day ({same} of 6000 missed)", same == 0); ok("the hash has its written value, for the MQL5 side", M.fold((26216705, 1, 26216710, -1)) == HASH)
        want = dict(open_bar="more than rounding", short_stop="'why'|'out'|only in", cap="'stop'", flip_stop="'stop'", slip="'price_out'", overflow="'price_out'", scale="'stop'", weights="'buy'|'sell'|only in", owner="'cell'", swap="'why'|'out'", trail="'why'|'out'|'price_out'", target_and_stop="'why'", wait="only in the EA", friday="'plan'", extend="'plan'|'out'|'why'")
        ALL = {(c, d) for c in CELLS for d in range(START, START + 60)}; PD = save(new(), W, True, ALL)
        for k, v in want.items():
            if k not in BASE: BASE[k] = walk(B, k)
            r, t = go(PD if k == "open_bar" else P, save(new(), BASE[k], detail=ALL if k == "open_bar" else ())); line = next((x for x in t.split("\n") if x.startswith("trades:")), ""); ok(f"wrong rule {k}: {line[:150]}", r == 1 and (any(x in (t if k == "open_bar" else line) for x in v.split("|"))) and (k != "open_bar" or "more than rounding" in t and "0 differ" not in t.split("\n")[1]) and "PASSED" not in t.replace("NOT PASSED", "") and (k == "open_bar" or "signals: " in t and " 0 differ" in t.split("\n")[1]))
            if k in ("extend", "swap", "trail"): ok("  and the events differ", "events" in t and ", 0 differ" not in t[t.index("events"):])
        week = [(b[0] + 60, *b[1:]) if 7 <= b[0] // DAY - START < 14 else b for b in B]; BASE.setdefault("hour", walk(week)); r, t = go(P, save(new(), BASE["hour"])); ok("one week an hour late: the bars, with the first day", r == 1 and (f"first EUR day {START + 7}" in t or f"first XAU day {START + 7}" in t)); ok("  signals are then counted, not explained", r == 1 and "detail" not in t)
        r, t = go(P, save(new(), W, other=60)); ok("another market late, gold not", r == 1 and "first EUR" in t and "trades" in t)
        r, t = go(P, save(new(), W, symbols=dict(XAU=dict(first=B[0][0], last=B[-1][0] - DAY)))); ok("history that ends early stops at the head", r == 2 and "symbols" in t and "trades" not in t); r, t = go(P, save(new(), W, symbols=dict(XAU=dict(first=B[0][0] + DAY, last=B[-1][0])))); ok("history that starts late stops at the head", r == 2 and "symbols" in t)
        r, t = go(P, save(new(), W, files=dict(weights="bb"))); ok("weights of another year stop at the head", r == 2 and "weights" in t); r, t = go(P, save(new(), W, const=dict(cost=.28))); ok("another constant stops at the head", r == 2 and "cost" in t)
        r, t = go(P, alter(E, "trades.csv", rows(lambda R: R[:9] + R[10:]))); ok("one trade missing", r == 1 and "only in Python" in t); r, t = go(alter(P, "trades.csv", rows(lambda R: R[:9] + R[10:])), E); ok("one trade too many", r == 1 and "only in the EA" in t)
        def swap(R): a, b = R[3], R[7]; a[16], b[16] = str(float(a[16]) + 1), str(float(b[16]) - 1); return R
        r, t = go(P, alter(E, "trades.csv", rows(swap))); ok("two trades whose errors cancel", r == 1 and "'gross': 2" in t); r, t = go(P, alter(E, "trades.csv", lambda s: s[:s.index("#end")])); ok("a file without its end", r == 2 and "not written to its end" in t); r, t = go(P, alter(E, "trades.csv", lambda s: s.replace("#end", "9999"))); ok("another word in the place of the end", r == 2 and "not written to its end" in t)
        def cent(R): R[4][7] = str(float(R[4][7]) + .009); return R
        def two(R): R[4][7] = str(float(R[4][7]) + .02); return R
        def net(R): R[4][17] = str(float(R[4][17]) + .001); return R
        r, t = go(P, alter(E, "trades.csv", rows(cent))); ok("under one point of price without the money that follows does not pass", r == 1 and "'gross'" in t); ok("two points do not", go(P, alter(E, "trades.csv", rows(two)))[0] == 1); ok("other money with the same prices does not", go(P, alter(E, "trades.csv", rows(net)))[0] == 1)
        def exam(R): R[-1][11] = str(C.LAST + 5); return R
        r, t = go(P, alter(E, "trades.csv", rows(exam))); ok("one row from 2021: stop, no number shown", r == 2 and "2021" in t and len(t.splitlines()) == 1); r, t = go(P, alter(E, "bars.csv", rows(lambda R: R + [["XAU", str(C.LAST_DAY), "1", "0", "0", "1", "1"]]))); ok("one day from 2021: the same", r == 2 and len(t.splitlines()) == 1); r, t = go(P, save(new(), W, symbols=dict(XAU=dict(first=0, last=C.LAST)))); ok("a head that reaches 2021: the same, and for that reason", r == 2 and len(t.splitlines()) == 1 and "2021" in t)
        # rounding: the value of one bar lies at the line, the two sides fall on other sides of it
        m = next(x[3] for x in W["T"] if x[1] == "plain" and x[0] > 5); up = next(x[2] for x in W["S"]["plain"] if x[0] == m); day = {("plain", m // DAY)}; key = ("plain", m); mk = lambda v, w="", **k: walk(B, w, {key: v}, **k)
        if "r1" not in BASE: BASE.update(r1=mk(1e-9 * up), r2=mk(-1e-9 * up), r3=mk(.01 * up), r4=mk(-.01 * up), r5=mk(0.), r6=mk(0., force={key: 1}), r7=mk(-1e-9 * up, "short_stop")); BASE["r6"]["says"] = {key: 1}
        q = save(new(), BASE["r1"], True); r, t = go(q, save(new(), BASE["r2"])); ok("signals differ without detail: says which cell and day", r == 3 and f"plain day {m // DAY}" in t); q = save(new(), BASE["r1"], True, day); e = save(new(), BASE["r2"], detail=day); r, t = go(q, e); got = open(os.path.join(q, "accepted.csv"), encoding="utf-8").read() if os.path.exists(os.path.join(q, "accepted.csv")) else ""; ok("rounding: asks for a new walk and names the signal", r == 4 and f"plain,{m},way,{-up},{-up}" in got and "PASSED" not in t)
        e2 = save(new(), BASE["r2"]); shutil.copy(os.path.join(q, "detail.csv"), e2); r, t = go(q, e2); ok("signals differ but the detail of the EA hides it", r == 1 and "does not show where" in t)
        again = lambda: walk(B, "", {key: 1e-9 * up}, force={("plain", m): -up}); BASE.setdefault("r8", again()); p2 = save(new(), BASE["r8"], True); ok("after the new walk every trade is equal", go(p2, e)[0] == 0); r, t = go(p2, save(new(), BASE["r7"])); ok("rounding and a wrong stop in later trades: the stop is found", r == 1 and "signals:" in t and " 0 differ" in t.splitlines()[1] and ("'why'" in t or "'out'" in t))
        r, t = go(save(new(), BASE["r3"], True, day), save(new(), BASE["r4"], detail=day)); ok("values that differ by more than rounding", r == 1 and "more than rounding" in t); r, t = go(save(new(), BASE["r5"], True, day), save(new(), BASE["r6"], detail=day)); ok(">= in place of >", r == 1 and "does not follow from its own value" in t)
        L = [x for x in W["S"]["plain"] if x[2] == 1 and x[0] // DAY == m // DAY][:2]; one = lambda s: walk(B, "", {("plain", x[0]): s * 1e-9 for x in L})
        if len(L) == 2: BASE.setdefault("s1", one(1)); BASE.setdefault("s2", one(-1)); r, t = go(save(new(), BASE["s1"], True, day), save(new(), BASE["s2"], detail=day)); ok("two changes in one direction: the engineer looks first" + ("" if "all in one direction" in t else f" {r} {L} {t}"), r == 1 and "all in one direction" in t)
        else: ok("two changes in one direction: no bars for the case", False)
        mt = next(x[0] for x in W["S"]["trail"] if x[2] and x[0] > m); dt = {("trail", mt // DAY)}; BASE.setdefault("t1", walk(B, "", {("trail", mt): 1e-9})); BASE.setdefault("t2", walk(B, "", {("trail", mt): -1e-9})); r, t = go(save(new(), BASE["t1"], True, dt), save(new(), BASE["t2"], detail=dt)); ok("a formula that remembers its state: the engineer looks first", r == 1 and "remembers its state" in t)
        d = os.path.join(T, str(num[0] - 1)); os.rename(os.path.join(d, "ask.csv"), os.path.join(d, "approved.csv")); r, t2 = go(d, os.path.join(T, str(num[0]))); ok("after the engineer's look exactly these changes are accepted", r == 4 and "looked at by the engineer" in t2); open(os.path.join(d, "approved.csv"), "a").write("trail,1,way,1,1\n"); ok("another list than the one looked at is not", go(d, os.path.join(T, str(num[0])))[0] == 1)
        r, t = go(q, alter(e, "detail.csv", lambda s: "\n".join(",".join([*y[:4], str(.5 * up), *y[5:]]) if (y := x.split(","))[:2] == ["plain", str(m)] else x for x in s.split("\n")))); ok("another line of decision is not rounding", r == 1 and "another line or rule" in t); r, t = go(q, alter(e, "detail.csv", lambda s: "\n".join(",".join([*y[:4], "1e-13", *y[5:]]) if (y := x.split(","))[:3] == ["plain", str(m), "way"] else x for x in s.split("\n")))); ok("a calculated line that differs in its last digit is rounding", r == 4)
        r, t = go(q, alter(e, "detail.csv", rows(lambda R: R + [[*R[0][:3], "7", *R[0][4:]]]))); ok("the same condition twice stops", r == 2 and "the same row twice" in t)
        low, high = (walk(B, gate={m: .5 + z}, force={key: int(up * (z > 0))}) for z in (-1e-10, 1e-10)); r, t = go(save(new(), high, True, day), save(new(), low, detail=day)); ok("a second condition at its line: rounding, named", r == 4 and "gate" in open(os.path.join(T, str(num[0] - 1), "accepted.csv"), encoding="utf-8").read())
        r, t = go(save(new(), high, True, day), save(new(), walk(B, gate={m: .4}, force={key: 0}), detail=day)); ok("a second condition far from its line", r == 1 and "more than rounding" in t); r, t = go(save(new(), high, True, day), save(new(), walk(B, gate={m: .5 + 1e-10}, force={key: 0}), detail=day)); ok("the same conditions put together in another way", r == 1 and "make another signal" in t)
        # decisions of a combined system
        t5 = W["T"][5][4]; drop = lambda R: R[:5] + R[6:]; over, under, far = (walk(B, tilt={t5: z}) for z in (1e-9, -1e-9, -.1)); r, t = go(save(new(), over, True), save(new(), under)); ok("a decision at the edge: its own sentence", r == 1 and "no way yet to accept a decision turned by rounding" in t); r, t = go(P, save(new(), far)); ok("a decision far from the edge: the EA is wrong", r == 1 and "the EA does not calculate the same" in t)
        def votes(R): R[5][18] = str(float(R[5][18]) + .001); return R
        r, t = go(P, alter(E, "trades.csv", rows(votes))); ok("votes that differ while the trade is the same", r == 1 and "'buy': 1" in t)
        def other_cell(R): R[5][1] = "flip" if R[5][1] != "flip" else "plain"; return R
        r, t = go(P, alter(E, "trades.csv", rows(other_cell))); ok("another cell with the same votes: the cause is not claimed", r == 1 and "the cause is not known" in t)
        # numbers that cannot be used, and tolerances
        def put_(i, v, name="trades.csv"): return alter(E, name, rows(lambda R: [[*x[:i], v, *x[i + 1:]] for x in R]))
        for i, v in ((7, "nan"), (16, "inf"), (9, ""), (18, "nan")): r, t = go(P, put_(i, v)); ok(f"{v or 'nothing'!r} in column {C.COLS['trades'].split()[i]} stops", r == 2 and "no usable number" in t)
        r, t = go(P, put_(4, "nan", "events.csv")); ok("nan in an event stops", r == 2); ok("an event without a stop stops, it does not crash", go(P, put_(4, "", "events.csv"))[0] == 2)
        def less(k, v, money=0): return dict(W, T=[tuple(y + v if i in k else y - 2 * v / t[7] * PRICE * money if i == 17 else y for i, y in enumerate(t)) for t in W["T"]])
        ok("half of the cost a little too low in every trade", "'half_in'" in go(P, save(new(), less((8, 14), -.0099, 1)))[1]); ok("a stop nearly one point too far", "'stop'" in go(P, save(new(), less((9,), .0099)))[1]); r, t = go(P, save(new(), less((17,), .05))); ok("five cents more in every trade", r == 1 and "'net'" in t)
        def paid(di, do):
            def one(t): e, x, s = t[7], t[13], t[6]; E_, X = e + di * s, x + do * s; z = s * ((X - E_) / E_ - (x - e) / e) * PRICE; return (*t[:7], E_, t[8], t[9] * E_ / e, *t[10:13], X, t[14], t[15] * E_ / e, t[16] + z, t[17] + z, *t[18:])
            return dict(W, T=[one(t) for t in W["T"]])
        r, t = go(P, save(new(), paid(.005, 0))); ok("half a point in the entry price with the money that follows passes", r == 0); r, t = go(P, save(new(), paid(-.009, .009))); ok("nearly a point in favour in every trade: passes by section 10, the difference is printed", r == 0 and "difference +" in t)
        r, t = go(P, save(new(), less((16, 17), .002))); ok("money without a price behind it, a fifth of a cent", r == 1 and "'gross'" in t)
        old = os.path.join(P, "accepted.csv"); open(old, "w").write("old"); go(P, E); ok("a list of an earlier round is taken away", not os.path.exists(old))
        # bars made by hand for the rules no trade used
        part = lambda *k: dict(W, used={x: int(x not in k) for x in RULES}); a = save(new(), part("extend", "swap"), True); h1, h2 = (save(new(), part(*k), True) for k in (("swap",), ("extend",))); r, t = go(a, E, hand=[(h1, E)]); ok("one rule is still not proven", r == 5 and "by any pair: swap" in t); r, t = go(a, E, hand=[(h1, E), (h2, E)]); ok("together every rule is used: passed", r == 0 and "by any pair: none" in t and "LAYER ก PASSED" in t)
        ok("a pair made by hand that differs is not a pass", go(a, E, hand=[(h1, E), (h2, save(new(), BASE["cap"]))])[0] == 1); r, t = go(a, E, hand=[(h1, save(new(), W, ex5="e2"))]); ok("bars made by hand with another EA file", r == 2 and "another ex5" in t); r, t = go(a, E, hand=[(h1, save(new(), W, inputs=dict(risk="x")))]); ok("or with another input", r == 2 and "another inputs" in t); r, t = go(a, E, hand=[(save(new(), W, True, const=dict(cost=.28)), E)]); ok("or with another constant", r == 2 and "another const" in t)
        z = alter(h1, "rules.csv", lambda s: s.replace("trail,1,", "trail,0,")); r, t = go(a, E, hand=[(z, E)]); ok("or another system", r == 2 and "other rules" in t)
        five = lambda R: [[*x[:18], str(float(x[18]) * 5), str(float(x[19]) * 5), *x[20:]] if n == 5 else x for n, x in enumerate(R)]; r, t = go(save(new(), over, True), alter(save(new(), over), "trades.csv", rows(five))); ok("votes five times as large are not rounding, also at the edge", r == 1 and "the EA does not calculate the same" in t)
        k = {str(x[0]): str(x[0] + 100) for x in W["T"]}; shift = lambda R: [[k[x[0]], *x[1:]] for x in R]; ok("trades numbered from another start", go(P, alter(alter(E, "trades.csv", rows(shift)), "events.csv", rows(shift)))[0] == 0)
        # second round
        g = random.Random(5); s1 = {b[0]: b[5] + (g.random() < .01) for b in B}; s0 = {b[0]: b[6] for b in B}; tick = dict(inputs=dict(spread_source="ticks")); BASE.setdefault("w1", walk(B, spread=s1)); BASE.setdefault("w0", walk(B, spread=s0)); r, t = go(P, E, save(new(), BASE["w1"], **tick)); ok(f"second round, one point in some minutes: {[x for x in t.splitlines() if 'changed' in x]}", r == 0 and "second round PASSED" in t)
        r, t = go(P, E, save(new(), BASE["w0"], **tick)); ok("the smallest spread of the minute stops at the spread", r == 1 and "calculated in another way" in t and "changed" not in t); r, t = go(P, E, save(new(), BASE["w1"], inputs=dict(spread_source="ticks", risk="x"))); ok("another input also differs", r == 2 and "risk" in t); r, t = go(P, E, save(new(), BASE["w1"], ex5="e2", **tick)); ok("another EA file", r == 2 and "ex5" in t); r, t = go(P, E, save(new(), BASE["w1"], tester=dict(model="1 minute"), **tick)); ok("another setting of the tester", r == 2 and "tester" in t)
        k = len(W["T"]); f = save(new(), W, **tick); lose = lambda n: alter(f, "trades.csv", rows(lambda R: R[:-n])); edge = int(k * .1); ok(f"{edge} of {k} trades changed passes, {edge + 1} does not", go(P, E, lose(edge))[0] == 0 and go(P, E, lose(edge + 1))[0] == 1)
        r, t = go(P, save(new(), BASE["cap"]), f); ok("the second round is not compared before the first has passed", r == 1 and "first has not passed" in t); ok("bars that differ in the second round", go(P, E, alter(f, "bars.csv", rows(lambda R: [[*R[0][:5], "1", R[0][6]], *R[1:]])))[0] == 1)
        ok("the same row twice stops", go(P, alter(E, "trades.csv", rows(lambda R: R + [R[-1]])))[0] == 2); ok("a missing file stops", go(P, T)[0] == 2)
    finally: shutil.rmtree(T, True)
    if loud: print("TEST", "FAIL" if bad else "PASS", len(bad)); [print("   ", x) for x in bad]
    return bad


WRONG = [("; h ^= h >> 32\n", "\n"), ("R[-1][0] != \"#end\" or", ""), (">= LAST_DAY for c", ">= 1e9 for c"), (">= LAST for c", ">= 1e12 for c"), ("x[\"last\"] >= LAST", "False"), ("good = math.isfinite(float(r[c]))", "good = float(r[c]) is not None"), ("except ValueError: good = False", "except ValueError: good = True"), ("if a[\"H\"].get(k) != b[\"H\"].get(k): raise", "if False: raise"), ("if q in out: raise", "if False: raise"),
         ("ok &= not d\n    d = unlike(P[\"signals\"]", "d = unlike(P[\"signals\"]"), ("    ok &= not d; a, b = keyed", "    a, b = keyed"), ("if d and ok:", "if d:"), ("if turn(v) != int(v[\"out\"])", "if False"), ("elif not near(lx, ly, size, soft) or", "elif lx != ly or"), ("elif not near(lx, ly, size, soft) or", "elif"), ("(ux - lx) * (uy - ly) > 0 or not near(ux, uy, size, soft)", "(ux - lx) * (uy - ly) > 0"), ("if len(sy) > 1 or len(took) == n and not bad", "if len(sy) > 1"), ("if max(way.values()) > 1 and len(way) == 1", "if False"), ("t[6] == \"1\"", "t[6] == \"9\""), ("open(p, encoding=\"utf-8\").read() == text", "True"), ("if not found: bad.append", "if False: bad.append"),
         ("if x[c] != y[c]: return c", "if x[c] != y[c] and c != \"why\" and c != \"plan\": return c"), ("(POINT + 1e-9 if c in move else", "(9 if c in move else"), ("abs(f(x, c)) * (TIGHT + (follow if c in (\"stop\", \"slip\") else 0))", "POINT"), ("if abs(more - (gain(y) - gain(x))) > 1e-6", "if abs(more - (gain(y) - gain(x))) > .06"), ("if abs(more - (gain(y) - gain(x))) > 1e-6", "if abs(more) > 1e-6"), ("    if abs(f(y, \"net\") - f(x, \"net\") - more) >", "    if False and abs(f(y, \"net\") - f(x, \"net\") - more) >"), ("os.remove(os.path.join(folder, n))", "None"), ("a = a and b; none", "none"), ("none = [k for k in none if k in left]", "none = left"), ("if u[\"H\"][k] != v[\"H\"][k]: raise", "if False: raise"), ("if [r[\"rule\"] for r in p2[\"rules\"]", "if False and [r[\"rule\"] for r in p2[\"rules\"]"), ("edge = (alike or not (x and y)) and any(", "edge = any("), (" {net[1] - net[0]:+.4f}", " {0:.4f}"), ("if (x[c] == \"\") != (y[c] == \"\") or not near(", "if False and not near("), ("edge = (alike or not (x and y)) and any(", "edge = not any("), ("if alike else", "if False else"), ("    say(f\"events while a trade is open: {len(a)}, {len(e)} differ\"", "    e = []; say(f\"events while a trade is open: {len(a)}, {len(e)} differ\""), ("dict(r, id=k[r[\"id\"]])", "r"),
         ("if lost: raise", "if False: raise"), ("and int(r[\"trades\"]) == 0", "and int(r[\"trades\"]) < 0"), ("if not P[\"trades\"]: say", "if False: say"), ("if f[\"signals\"] else \"\")", "if False else \"\")"), ("raise Stop(\"walk Python again\", 4)", "return True, []"), ("5 if none else 0", "0"), ("if other != [\"spread_source\"]", "if False"), ("(\"ex5\", \"const\"", "(\"const\""), ("\"symbols\", \"tester\")); i", "\"symbols\")); i"), ("abs(a[m] - b[m]) > 1)", "abs(a[m] - b[m]) > 99)"), ("    if d: return False\n    k = lambda", "    k = lambda"), ("SHARE = .01, 1e-6, 1e-4, .10", "SHARE = .01, 1e-6, 1e-4, .12"), ("if two and not a: say", "if False: say"), ("say(\"LAYER ข (real orders in the tester): not compared, this is not the whole of section 10\")", "say(\"all passed\")"), ("return 1 if not (a and b)", "return 1 if not (a or b)")]


def tried(M):
    try: return bool(cases(False, M))
    except Caught: return True


def wrong(k=0, m=1):
    import types; s = open(os.path.join(HERE, "compare.py"), encoding="utf-8").read(); n = 0; missed = []
    for a, b in (todo := [("", ""), *WRONG][k::m]):
        assert not a or s.count(a) == 1, (s.count(a), a); M = types.ModuleType("m"); M.__file__ = C.__file__; exec(compile(s.replace(a, b) if a else s, "compare", "exec"), M.__dict__); r = tried(M); good = r == bool(a); n += good; missed += [] if good else [(a or "unchanged")[:90]]
    print("WRONG", "PASS" if not missed else "FAIL", n, "of", len(todo)); [print("   not caught:", x) for x in missed]; return bool(missed)


if __name__ == "__main__": sys.exit(int(wrong(*map(int, sys.argv[2:])) if sys.argv[1:2] == ["wrong"] else bool(cases())))
