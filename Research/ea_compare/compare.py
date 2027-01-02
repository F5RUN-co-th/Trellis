"""Does the EA make the same trades as Python? (plan.md, layer ก and its second round; criteria = r31_exam_order.md section 10)
usage: compare.py <folder of Python> <folder of the EA> [<folder of the EA, second round: spread from ticks>] [--hand <folder of Python> <folder of the EA>]...
--hand: the same EA and the same Python on bars made by hand, for the rules no trade of the first pair used (EC-35). Every pair must be equal; together they must use every rule.
Each folder: head.json bars.csv signals.csv trades.csv events.csv [detail.csv] [spread.csv: minute,points] and, from Python only, rules.csv. Every csv ends with the line  #end,<number of rows>.
exit 0 = every layer asked for passed · 1 = not passed · 2 = a file is not usable, nothing was compared · 3 = signals differ and detail.csv of the named cells and days is needed · 4 = the differences are rounding: walk Python again with accepted.csv · 5 = everything is equal, but a rule of this system was used by no trade
No trade is ever excused because an earlier one differed (EC-05). Any row from 1 January 2021 on stops everything and no value is shown (EC-08)."""
import collections, csv, json, math, os, sys
LAST_DAY = 18628; LAST = LAST_DAY * 1440                        # 1 January 2021
POINT, TIGHT, LEARNED, SHARE = .01, 1e-6, 1e-4, .10             # section 10: one point, 1e-6 and 1e-4 of the size, 10% of the trades
COLS = dict(bars="symbol day n first last hash hash_spread", signals="cell day n hash", trades="id cell way signal decided in side price_in half_in stop plan out why price_out half_out slip gross net buy sell cost group over left",
            events="id minute kind cell stop until", detail="cell minute cond value line scale above equal below out side learned state", spread="minute points", rules="rule present trades")
DAYS, MINUTES = {"bars": ["day"], "signals": ["day"]}, {"trades": ["signal", "decided", "in", "out"], "events": ["minute"], "detail": ["minute"], "spread": ["minute"], "bars": ["first", "last"]}
TEXT, BLANK = {"symbol", "cell", "kind", "why", "rule", "cond"}, {"group", "buy", "sell", "cost", "over", "left"}       # every other column must hold a finite number (EC-22)
RULES = "short_stop scale cap flip_stop slip trail target_and_stop wait friday extend swap".split()                     # part 3ข of the plan: each is named in rules.csv, used or said not to be in the system (EC-27)
EXACT = "cell way signal decided in side plan out why group".split(); PRICES = "price_in half_in stop price_out half_out slip".split(); VALUES = "buy sell cost over left".split()


class Stop(Exception):
    def __init__(s, text, code=2): super().__init__(text); s.code = code


def fold(numbers, h=14695981039346656037):
    """64-bit hash in order, one whole number at a time; in MQL5: h = (h ^ (ulong)x) * 1099511628211; h ^= h >> 32;   without the second step two signals of one day that turn from 1 to -1 cancel each other in 4% of the days"""
    for x in numbers: h = (h ^ (int(x) & 0xFFFFFFFFFFFFFFFF)) * 1099511628211 & 0xFFFFFFFFFFFFFFFF; h ^= h >> 32
    return h


def table(d, name, must=True):
    p = os.path.join(d, name + ".csv")
    if not os.path.exists(p):
        if must: raise Stop(f"{name}.csv is missing in {os.path.basename(d)}")
        return None
    with open(p, encoding="utf-8-sig", newline="") as f: R = list(csv.reader(f))
    want = COLS[name].split()
    if not R or R[0] != want: raise Stop(f"{name}.csv has other columns in {os.path.basename(d)}")
    if len(R) < 2 or R[-1][0] != "#end" or len(R[-1]) != 2 or R[-1][1] != str(len(R) - 2): raise Stop(f"{name}.csv was not written to its end in {os.path.basename(d)}")
    if any(len(r) != len(want) for r in R[1:-1]): raise Stop(f"{name}.csv has a broken row in {os.path.basename(d)}")
    out = [dict(zip(want, r)) for r in R[1:-1]]
    for r in out:
        for c in want:
            if c in TEXT or r[c] == "" and c in BLANK: continue
            try: good = math.isfinite(float(r[c]))
            except ValueError: good = False
            if not good: raise Stop(f"{name}.csv has no usable number in column {c} in {os.path.basename(d)}")
        if any(float(r[c]) >= LAST_DAY for c in DAYS.get(name, ())) or any(float(r[c]) >= LAST for c in MINUTES.get(name, ())): raise Stop("a row from 2021 or later: the exam may not be seen. No value is shown")
    return out


def load(d, python=False):
    p = os.path.join(d, "head.json")
    if not os.path.exists(p): raise Stop(f"head.json is missing in {os.path.basename(d)}")
    with open(p, encoding="utf-8-sig") as f: H = json.load(f)
    for k in ("const", "files", "symbols", *(("forced",) if python else ("ex5", "inputs", "tester"))):
        if k not in H: raise Stop(f"head.json has no {k} in {os.path.basename(d)}")
    if any(x["last"] >= LAST for x in H["symbols"].values()): raise Stop("a row from 2021 or later: the exam may not be seen. No value is shown")
    return dict(H=H, **{k: table(d, k) for k in ("bars", "signals", "trades", "events")}, detail=table(d, "detail", False), spread=table(d, "spread", False), rules=table(d, "rules", python))


def heads(a, b, keys):
    for k in keys:
        if a["H"].get(k) != b["H"].get(k): raise Stop(f"head.json differs in {k}: {sorted(x for x in {**a['H'].get(k, {}), **b['H'].get(k, {})} if a['H'].get(k, {}).get(x) != b['H'].get(k, {}).get(x)) if isinstance(a['H'].get(k), dict) else ''}")


def keyed(rows, *k):
    out = {}
    for r in rows:
        q = tuple(r[x] for x in k)
        if q in out: raise Stop(f"the same row twice: {q}")
        out[q] = r
    return out


def unlike(A, B, *k, skip=()):
    """keys whose rows differ or exist on one side only, in order of time"""
    a, b = keyed(A, *k), keyed(B, *k); return sorted((q for q in {**a, **b} if q not in a or q not in b or any(a[q][c] != b[q][c] for c in a[q] if c not in skip)), key=lambda q: (float(q[-1]), q))


near = lambda a, b, size, learned=False: abs(a - b) <= (LEARNED if learned else TIGHT) * size
turn = lambda r: int(r["above"] if float(r["value"]) > float(r["line"]) else r["below"] if float(r["value"]) < float(r["line"]) else r["equal"])
ASK = "cell minute cond out side".split()


def flips(P, E, days, say, folder):
    """signals that differ → the conditions that are rounding; anything else is a difference. A signal can rest on several conditions: each has its own row, out = what that condition says, side = the signal they make together"""
    if P["detail"] is None or E["detail"] is None: raise Stop("detail.csv is needed on both sides for: " + ", ".join(f"{c} day {d}" for c, d in days[:20]) + (f" and {len(days) - 20} more" if len(days) > 20 else ""), 3)
    def split(rows):
        out = collections.defaultdict(lambda: collections.defaultdict(dict))
        for q, r in keyed(rows, "cell", "minute", "cond").items(): out[q[0], str(int(float(q[1])) // 1440)][q[1]][q[2]] = r
        return out
    a, b = split(P["detail"]), split(E["detail"]); short = [q for q in days if q not in a or q not in b]
    if short: raise Stop("detail.csv lacks: " + ", ".join(f"{c} day {d}" for c, d in short[:20]), 3)
    took, bad, ask = [], [], []
    for q in days:
        found = 0
        if {m: set(x) for m, x in a[q].items()} != {m: set(x) for m, x in b[q].items()}: bad.append(f"{q[0]} day {q[1]}: the two sides did not look at the same bars or conditions"); continue
        for m in sorted(a[q], key=float):
            x, y = a[q][m], b[q][m]; sx, sy = ({r["side"] for r in z.values()} for z in (x, y)); n = len(took)
            if len(sx) > 1 or any(turn(r) != int(r["out"]) for r in x.values()): raise Stop(f"Python's own detail does not give its own signal: {q[0]} minute {m}")
            if sx == sy: continue
            found += 1
            for k in sorted(x):
                u, v = x[k], y[k]; ux, uy, lx, ly = (float(z) for z in (u["value"], v["value"], u["line"], v["line"])); size, soft = float(u["scale"]), u["learned"] == "1"; name = f"{q[0]} minute {m} condition {k}"
                if turn(v) != int(v["out"]): bad.append(f"{name}: the side of the EA does not follow from its own value (such as >= for >)")
                elif not near(lx, ly, size, soft) or any(u[c] != v[c] for c in ("above", "equal", "below", "learned", "state")): bad.append(f"{name}: another line or rule ({lx} against {ly})")
                elif u["out"] == v["out"]: continue
                elif (ux - lx) * (uy - ly) > 0 or not near(ux, uy, size, soft): bad.append(f"{name}: the values differ by more than rounding ({ux} against {uy})")
                else: took.append((q[0], m, k, v["out"], v["side"], u["out"], u["state"]))
            if len(sy) > 1 or len(took) == n and not bad: bad.append(f"{q[0]} minute {m}: the same conditions make another signal in the EA")
        if not found: bad.append(f"{q[0]} day {q[1]}: the signals differ but the detail does not show where")
    for c in sorted({t[0] for t in took}):
        way = collections.Counter("up" if int(t[3]) > int(t[5]) else "down" for t in took if t[0] == c); say(f"  rounding in {c}: {dict(way)}")
        if max(way.values()) > 1 and len(way) == 1: ask.append(f"{c}: {sum(way.values())} changes, all in one direction: the engineer looks before they are accepted")
        if any(t[0] == c and t[6] == "1" for t in took): ask.append(f"{c}: this formula remembers its state: the engineer looks before it is accepted")
    text = ",".join(ASK) + "\n" + "".join(",".join(t[:5]) + "\n" for t in took)
    if ask and not bad:                                          # approved.csv = ask.csv renamed after the engineer's record; any other change needs a new look (EC-29)
        p = os.path.join(folder, "approved.csv"); same = os.path.exists(p) and open(p, encoding="utf-8").read() == text
        if same: say("  looked at by the engineer: approved.csv names exactly these changes"); ask = []
        else: open(os.path.join(folder, "ask.csv"), "w", encoding="utf-8", newline="").write(text); say("  written for the engineer: ask.csv. After the record of the review it is renamed approved.csv")
    return text if took and not bad and not ask else None, len(took), bad + ask


def column(x, y, price):
    """first column of one trade that differs, in the order of plan 2ค.2, or None · one point is allowed for the two prices only; the size of the stop and of the slip may follow the entry price, money may follow the two prices (EC-23)"""
    for c in EXACT:
        if x[c] != y[c]: return c
    f = lambda r, c: float(r[c] or 0); move = {c: abs(f(x, c) - f(y, c)) for c in ("price_in", "price_out")}; follow = move["price_in"] / f(x, "price_in")
    for c in PRICES:
        if abs(f(x, c) - f(y, c)) > (POINT + 1e-9 if c in move else abs(f(x, c)) * (TIGHT + (follow if c in ("stop", "slip") else 0))): return c
    gain = lambda r: int(r["side"]) * (f(r, "price_out") - f(r, "price_in")) / f(r, "price_in") * price; more = f(y, "gross") - f(x, "gross"); cost = (f(x, "half_in") + f(x, "half_out")) / f(x, "price_in") * price
    if abs(more - (gain(y) - gain(x))) > 1e-6: return "gross"     # each side is paid by its own two prices (EC-34)
    if abs(f(y, "net") - f(x, "net") - more) > cost * (TIGHT + follow + move["price_out"] / f(x, "price_out")) + 1e-6: return "net"
    for c in VALUES:
        if (x[c] == "") != (y[c] == "") or not near(f(x, c), f(y, c), max(abs(f(x, c)), abs(f(x, "cost")))): return c


def why_decision(x, y):
    """a decision of a combined system that differs while every signal is the same (EC-15, EC-30)"""
    r = x or y
    if r["over"] == "": return ""
    f = lambda q, c: float(q[c] or 0); size = max(abs(f(r, "cost")), abs(f(r, "buy")), abs(f(r, "sell"))); even = lambda u, v: abs(u - v) <= TIGHT * size
    alike = bool(x and y) and all(even(f(x, c), f(y, c)) for c in ("buy", "sell", "cost", "over")); edge = (alike or not (x and y)) and any(even(f(q, "over"), 0) or even(f(q, "buy"), f(q, "sell")) or q["left"] != "" and even(f(q, "over"), f(q, "left")) for q in (x, y) if q)
    show = lambda n, q: f"{n}: " + (" ".join(f"{c}={q[c]}" for c in ("cell", "group", *VALUES)) if q else "no trade")
    return " · NOT PASSED: " + ("no way yet to accept a decision turned by rounding" if edge else "the same numbers and another choice, the cause is not known from these files" if alike else "the EA does not calculate the same") + " · " + show("Python", x) + " · " + show("EA", y)


def first(P, E, say, folder):
    """layer ก → (everything is equal, rules no trade used)"""
    for n in ("accepted.csv", "ask.csv"):                        # written by this program in an earlier round (EC-37)
        if os.path.exists(os.path.join(folder, n)): os.remove(os.path.join(folder, n))
    heads(P, E, ("const", "files", "symbols")); ok = True; price = float(P["H"]["const"]["price"])
    d = unlike(P["bars"], E["bars"], "symbol", "day"); say(f"bars: {len(P['bars'])} days, {len(d)} differ" + (f", first {d[0][0]} day {d[0][1]}" if d else "")); ok &= not d
    d = unlike(P["signals"], E["signals"], "cell", "day"); say(f"signals: {len(P['signals'])} cell-days, {len(d)} differ" + (f", first {d[0][0]} day {d[0][1]}" if d else "")); text, turned = None, 0
    if d and ok:                                                 # with other bars every later difference has that cause: it is counted, not explained
        text, turned, bad = flips(P, E, d, say, folder); [say("  " + x) for x in bad]
    ok &= not d; a, b = keyed(P["trades"], "decided"), keyed(E["trades"], "decided"); n = 0; kinds = collections.Counter(); head = []
    for q in sorted({**a, **b}, key=lambda q: float(q[0])):
        x, y = a.get(q), b.get(q); c = "only in Python" if y is None else "only in the EA" if x is None else column(x, y, price)
        if c is None: continue
        n += 1; kinds[c] += 1
        if len(head) < 10: head.append(f"  decided at minute {q[0]}: {c}" + (f" ({x[c]} against {y[c]})" if x and y else "") + ("" if d else why_decision(x, y) if x is None or y is None or c in ("cell", "way", "signal", "side", "group", *VALUES) else ""))
    net = [sum(float(r["net"]) for r in z.values()) for z in (a, b)]; say(f"trades: Python {len(a)}, EA {len(b)}, {n} differ {dict(kinds) if n else ''}"); say(f"net of all trades: Python {net[0]:+.2f}, EA {net[1]:+.2f}, difference {net[1] - net[0]:+.4f}"); [say(x) for x in head]; ok &= not n
    def num(X):                                                  # an event belongs to the trade decided at that minute, whatever number the trade has (EC-33)
        k = {r["id"]: r["decided"] for r in X["trades"]}
        if len(k) != len(X["trades"]) or any(r["id"] not in k for r in X["events"]): raise Stop("an event without its trade, or two trades with one number")
        return keyed([dict(r, id=k[r["id"]]) for r in X["events"]], "id", "minute", "kind")
    a, b = num(P), num(E); g = lambda r: (r["kind"], r["cell"], r["until"]); e = sorted((q for q in {**a, **b} if q not in a or q not in b or g(a[q]) != g(b[q]) or abs(float(a[q]["stop"]) - float(b[q]["stop"])) > POINT + 1e-9), key=lambda q: float(q[1]))
    say(f"events while a trade is open: {len(a)}, {len(e)} differ" + (f", first in the trade decided at {e[0][0]}, minute {e[0][1]}" if e else "")); ok &= not e
    used = {k[0]: r for k, r in keyed(P["rules"], "rule").items()}; lost = [k for k in RULES if k not in used]
    if lost: raise Stop(f"rules.csv of Python does not name: {', '.join(lost)}")
    none = [k for k, r in used.items() if r["present"] == "1" and int(r["trades"]) == 0]; [say(f"rule not in this system: {k}") for k, r in used.items() if r["present"] != "1"]; [say(f"NOT PROVEN, no trade used it: {k}") for k in none]
    f = P["H"]["forced"]; say(f"signals of the EA already put into Python because of rounding: {f['signals']}" + (f" (list {f['sha']}) · they changed {f['trades']} trades and the net by {f['net']:+.2f}" if f["signals"] else ""))
    if not P["trades"]: say("no trade at all: nothing is proven"); ok = False
    if text:
        open(os.path.join(folder, "accepted.csv"), "w", encoding="utf-8", newline="").write(text); say(f"{turned} signals differ only by rounding: walk Python again with them (accepted.csv), then compare again"); raise Stop("walk Python again", 4)
    return ok, none


def second(P, E, F, say):
    """layer ก, second round: the same EA with the spread it takes from ticks"""
    heads(E, F, ("ex5", "const", "files", "symbols", "tester")); i, j = E["H"]["inputs"], F["H"]["inputs"]; other = sorted(k for k in {**i, **j} if i.get(k) != j.get(k))
    if other != ["spread_source"]: raise Stop(f"the two rounds may differ only in spread_source, they differ in {other}")
    if P["spread"] is None or F["spread"] is None: raise Stop("spread.csv is needed from Python and from the second round")
    a, b = ({r["minute"]: int(r["points"]) for r in X["spread"]} for X in (P, F)); far = sorted((m for m in {**a, **b} if m not in a or m not in b or abs(a[m] - b[m]) > 1), key=float); say(f"spread: {len(a)} minutes, {sum(a[m] != b.get(m) for m in a)} differ, {len(far)} by more than one point" + (f", first minute {far[0]}" if far else ""))
    if far: say("the average spread is calculated in another way: find the cause first"); return False
    d = unlike(E["bars"], F["bars"], "symbol", "day", skip=("hash_spread",)); say(f"bars without spread: {len(d)} days differ")
    if d: return False
    k = lambda r: (r["in"], r["side"], r["out"], r["why"]); x, y = ({k(r): r for r in Q["trades"]} for Q in (E, F)); u, v = len(set(x) - set(y)), len(set(y) - set(x)); both = set(x) & set(y); total = lambda q: sum(float(r["net"]) for r in q.values())
    say(f"trades: first round {len(x)}, second round {len(y)} · changed {u} and {v} · net {total(x):+.2f} against {total(y):+.2f} · the same trade with other money: {sum(x[q]['net'] != y[q]['net'] for q in both)}"); return bool(x) and bool(y) and u <= SHARE * len(x) and v <= SHARE * len(y)


def run(py, ea, two=None, say=print, hand=()):
    try:
        P, E = load(py, True), load(ea); a, none = first(P, E, say, py)
        for n, (p, e) in enumerate(hand, 1):
            say(f"bars made by hand, pair {n}:"); p2, e2 = load(p, True), load(e)
            for k, u, v in (("ex5", E, e2), ("inputs", E, e2), ("const", P, p2)):
                if u["H"][k] != v["H"][k]: raise Stop(f"bars made by hand, pair {n}: another {k}")
            if [r["rule"] for r in p2["rules"] if r["present"] == "1"] != [r["rule"] for r in P["rules"] if r["present"] == "1"]: raise Stop(f"bars made by hand, pair {n}: a system with other rules")
            b, left = first(p2, e2, say, p); a = a and b; none = [k for k in none if k in left]
        if hand: say("rules not proven by any pair: " + (", ".join(none) or "none"))
        say("LAYER ก " + ("NOT PASSED" if not a else f"EQUAL, NOT YET PASSED: {len(none)} rules not proven, compare bars made by hand for them" if none else "PASSED")); b = True
        if two and not a: say("LAYER ก second round: not compared, the first has not passed"); b = False
        elif two: b = second(P, E, load(two), say); say("LAYER ก second round " + ("PASSED" if b else "NOT PASSED"))
        else: say("LAYER ก second round: not compared yet")
        say("LAYER ข (real orders in the tester): not compared, this is not the whole of section 10"); return 1 if not (a and b) else 5 if none else 0
    except Stop as e: say(f"STOP {e}"); return e.code


def command(a):
    k = a.index("--hand") if "--hand" in a else len(a); main, rest = a[:k], a[k:]
    if len(main) not in (2, 3) or len(rest) % 3 or any(x != "--hand" for x in rest[::3]): print(__doc__); return 2
    return run(*main, hand=list(zip(rest[1::3], rest[2::3])))


if __name__ == "__main__": sys.exit(command(sys.argv[1:]))
