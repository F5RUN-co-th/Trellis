"""System S (r30_stronger_plan.md section 4) for the second, independent calculator. Written from the rule text only.
usage: blind_s.py <in.pkl> <out.pkl>    (blind.py and slip.csv next to this file, or env SLIP)
trade = (entry bar, exit bar, side, gross, net .39, net .28, channel that opened it,
         furthest stop from the entry price in $ at PRICE, [channels that opened or extended it, in order], channel whose signal closed it by a switch or None)
channels are positions in the input list C, as in blind.py's system; result["ids"] turns them into ids
env ALT="name=value,..." takes the names of blind.OPT and of OPT below. ALT="extend=0,switch=0" gives system B."""
import os, sys, math, pickle

OPT = dict(extend=1, switch=1,   # 0 = turned off
           limitext=1,    # row "both leave by time": 1 = only channels of kind plain (rule), 0 = a filled waiting order counts as leaving by time
           extwait=0,     # extending with no bar for 5 minutes: 0 = not extended, 1 = extended at the first bar, however late
           extgone=0,     # the planned exit falls on the very open where extending takes effect: 0 = the trade has left, 1 = it is extended
           gapfirst=0,    # switch bar opens beyond the old stop or target: 0 = the old trade has left, nothing opens, 1 = switch
           pendopen=1,    # offer in the minute an extension takes effect: 1 = not heard, heard from the next minute (rule), 0 = heard
           nopwait=0,     # no price for 5 minutes after deciding: 0 = offers heard from the minute after the decision (rule), 1 = only after the 5 minutes
           cannot=1,      # the price came but the offer itself cannot be entered: offers heard 1 = from the minute after the decision (rule), 0 = from the minute of that bar
           leftwait=0,    # the held trade left before the switch or extension: offers heard 0 = from the minute after the decision (rule), 1 = only once it has left
           slipspan=0,    # slippage column after extending: hold = 0 from the bar the stop is moved to the exit, 1 = expected hold h of the offer
           slipu=0,       # slippage row after extending: 0 = minute of the true entry bar, 1 = minute of the bar the stop is moved
           cap15=0)       # 15 dollars from the entry: 0 = at PRICE (15/PRICE of the entry), 1 = market dollars
rest = []
for kv in filter(None, os.environ.get("ALT", "").split(",")):
    k, v = kv.split("=")
    if k in OPT:
        OPT[k] = int(v)
    else:
        rest.append(kv)
os.environ["ALT"] = ",".join(rest)
import numpy as np
import blind as B
from blind import PRICE, WAIT, EPS, CAPS, ymin, say

SUB = ("extend_capped_15", "extended_left_by_moved_stop",      # parts of "extend", not further outcomes of a minute
       "limit_not_extended")                                   # part of "same_side_other": would be extended if the held trade were plain, but it came from a waiting order
WHY = ("no_offer", "limit_offer", "same_side_other", "opposite_not_better", "before_entry", "waiting_for_price",
       "no_price_switch", "no_price_extend", "old_left_before_switch", "old_left_before_extend", "offer_cannot_enter",
       "turned_off", "limit_order_waiting", "flat_no_offer", "flat_not_entered", "flat_limit_not_filled")


class Voices:
    """what system B would do at minute m: the best offer at or above the line, or None"""
    def __init__(s, M, C, W, hold, fuse, swing, fix):
        s.M, s.C, s.hold, s.fuse, s.swing, s.fix = M, C, hold, fuse, swing, fix
        s.pick = np.where(W[:, 1] > W[:, 0], 1, 0)
        s.w = W[np.arange(len(C)), s.pick]
        s.live = [c for c in range(len(C)) if s.w[c] > 0 and B.in_system(C[c])
                  and (C[c]["kind"] == "plain" or np.isfinite(hold[c, s.pick[c]]))]

    def __call__(s, m, new):
        M, C, box = s.M, s.C, {}
        for c in sorted(new):
            (sg, k), q = new[c], C[c]
            age, avg = m - sg, float(s.hold[c, s.pick[c]])
            H = max(1., float(q["out"][k] - sg) if q["kind"] == "plain" else avg)
            if age > min(5, math.floor(H / 10)):
                continue
            val, sw = s.w[c] * (1 - age / H), s.swing(sg, H)
            if np.isfinite(sw):
                i = min(int(np.searchsorted(M.t, sg)), M.n - 1)
                at = int(M.t[i]) if B.OPT["farbar"] else sg
                far = M.next_ny(np.array([sg]))[0] - at if q["kind"] in ("flip", "trail") else B.hold_of(q, k) if q["kind"] == "limit" else H
                if c in s.fix and (str(q["row"]) == "276" or B.OPT["ownroom"]):
                    room = s.fix[c][0] * PRICE
                else:
                    room = min(2 * M.vol[i] * math.sqrt(max(far, 1)) * PRICE, 15.) if np.isfinite(M.vol[i]) else np.nan
                sw = B.cut_by_stop(sw, room)                 # system B has no term in it; only "cannot be used" matters
            if not val > 0 or not np.isfinite(sw):
                continue
            b = int(np.searchsorted(CAPS, avg if B.OPT["avggroup"] else H))
            d = int(q["s"][k]) * (1 if s.pick[c] == 0 else -1)
            fam, r = box.setdefault((b, d), {}), str(q["row"])
            if r not in fam or val > fam[r][0]:
                fam[r] = (val, c, sg, k, H)
        last = int(np.searchsorted(M.t, m)) - 1
        if not box or last < 0:
            return None
        hr = (int(M.t[last]) if B.OPT["barhour"] else m) // 60 % 24
        cost, top = max(.39, M.hours[hr]) * M.mult[last], None
        for b in sorted({b for b, _ in box}):
            f = {d: s.fuse([(a[0], a[1]) for a in box.get((b, d), {}).values()]) for d in (1, -1)}
            net = f[1] - f[-1]
            if net == 0:
                continue
            d = 1 if net > 0 else -1
            over = abs(net) - cost
            if over >= 0 and (top is None or over > top["over"]):
                a = min(box[b, d].values(), key=lambda a: (-a[0], a[1]))
                top = dict(over=over, g=over + cost, d=d, c=a[1], sg=a[2], k=a[3], H=a[4])
        return top


class Trade:
    """the trade now held, with its plan worked out to the end; e, x = entry and exit bar, why 0 time 1 stop 2 target"""
    def __init__(s, M, q, r, o, m):
        s.M, s.kind, s.side, s.c = M, q["kind"], o["d"], o["c"]
        s.e, s.x, s.why, s.free = (int(r[a][0]) for a in ("e", "x", "why", "free"))
        s.gross = float(r["gross"][0])
        s.E = float(M.O[s.e])                                # a waiting order: replaced by entry()
        s.chans, s.end, s.wait = [o["c"]], ("time", "stop", "target")[s.why], -1
        s.far, s.closer, s.moved, s.capped = 0., None, False, False
        s.over = False                                       # an attempt has found that it leaves at or before the open of its bar
        s.remember(o, m)

    def remember(s, o, m):
        s.g, s.t0, s.X = o["g"], m, o["sg"] + o["H"]

    def left(s, m):
        """expected gain still to come at minute m, before cost"""
        return max(0., s.g * (s.X - m) / (s.X - s.t0))

    def at_open(s, i):
        return s.side * (s.M.O[i] - s.E) / s.E * PRICE

    def gone(s, i):
        """has the trade left at or before the open of bar i"""
        return s.x < i or s.x == i and (s.why == 0 or abs(s.gross - s.at_open(i)) < 1e-8)

    def close_at(s, i, c):
        s.closer = c
        s.x, s.gross, s.end = i, float(s.at_open(i)), "switch"

    def extend(s, i, share, span, out, o, m):
        """new exit minute out; stop moved at the open of bar i to share of that open, before the stop is looked at in bar i"""
        M, v, E = s.M, s.side, s.E
        ref = v * M.O[i]
        stop = max(ref - share * M.O[i], v * E - (15. if OPT["cap15"] else 15 / PRICE * E))
        s.moved, s.capped = True, stop > ref - share * M.O[i]
        s.far = max(s.far, float((v * E - stop) / E * PRICE))
        x = int(np.searchsorted(M.t, out))
        b = int(M.first_le(("w", v), np.array([i]), np.array([stop + EPS]), np.array([x - i]))[0])
        if b < x:
            if v * M.O[b] - M.hm[b] <= stop + EPS:
                g = v * (M.O[b] - E)
            else:
                slip = float(M.through(np.array([i if OPT["slipu"] else s.e]), np.array([o["H"] if OPT["slipspan"] else span]))[0])
                g = stop + M.hm[b] - v * E - slip * E                 # no floor at zero here: r29_rules.md, moving stop
            s.x, s.why, s.free = b, 1, int(M.t[b]) + 1
        else:
            g = v * (M.O[x] - E)
            s.x, s.why, s.free = x, 0, int(min(M.t[x], out))
        s.gross, s.end = float(g / E * PRICE), ("time", "stop")[s.why]
        s.kind, s.out = "plain", out
        s.chans.append(o["c"])
        s.remember(o, m)

    def row(s):
        M = s.M
        return (s.e, s.x, s.side, s.gross, float(s.gross - M.h39[s.e] - M.h39[s.x]), float(s.gross - M.h28[s.e] - M.h28[s.x]), s.c,
                s.far, list(s.chans), s.closer)


def entry(M, q, o, h, e):
    """entry price and planned exit minute of a filled waiting order"""
    es = int(np.searchsorted(M.t, o["sg"]))
    v = o["d"]
    lim = float(M.L[es - 60:es].min() if v > 0 else M.H[es - 60:es].max())
    E = float(M.O[e]) if v * M.O[e] + M.hm[e] <= v * lim + EPS else lim - v * float(M.hm[e])
    return E, int(min(M.t[e] + math.floor(h), M.next_ny(np.array([o["sg"]]))[0]))


def run_s(M, C, W, hold, fuse, swing, fix, delay=0, Y=2015, tell="", offer=None, log=None):
    """returns trades, counts, notes per trade (channels that opened or extended it, how it ended).
    offer = replacement of Voices for tests; log = list that receives (minute, what was done)"""
    voices = Voices(M, C, W, hold, fuse, swing, fix)
    offer = offer or voices
    ev = [np.zeros((0, 3), np.int64)]
    for c in voices.live:
        dec = np.asarray(C[c]["dec"], np.int64)
        k = np.flatnonzero((dec >= ymin(Y) - 5) & (dec < ymin(Y + 1)))
        ev.append(np.c_[dec[k], np.full(len(k), c), k])
    ev = np.concatenate(ev)
    ev = ev[np.lexsort((ev[:, 2], ev[:, 1], ev[:, 0]))]
    blocks = np.split(ev, np.flatnonzero(np.diff(ev[:, 0])) + 1) if len(ev) else []
    new, trades, count = {}, [], dict(extend=0, switch=0, **dict.fromkeys(SUB + WHY, 0))
    pos, free = None, -1                                     # pos = last trade opened; free = first minute of a new decision when flat

    def note(m, what):
        if what != "enter":
            count[what] += 1
        if log is not None:
            log.append((m, what))

    def order(o, m):
        q = C[o["c"]]
        h = B.hold_of(q, o["k"]) if q["kind"] == "limit" else 0
        return q, h, B.simulate(M, q["kind"], fix.get(o["c"]), [o["d"]], [m + delay], [o["sg"]], [q["out"][o["k"]]], [h])

    def start(q, h, r, o, m):
        p = Trade(M, q, r, o, m)
        p.out = int(q["out"][o["k"]])
        if q["kind"] == "limit":
            p.E, p.out = entry(M, q, o, h, p.e)
        span = h if q["kind"] == "limit" else (int(M.next_ny(np.array([o["sg"]]))[0]) if q["kind"] == "flip" else p.out) - int(M.t[p.e])
        p.far = PRICE * (float(fix[o["c"]][0]) if fix.get(o["c"]) else min(2 * float(M.vol[p.e]) * math.sqrt(max(span, 0)), 15 / PRICE))
        trades.append(p)
        return p

    for seen, blk in enumerate(blocks, 1):
        m = int(blk[0, 0])
        for _, c, k in blk.tolist():
            new[c] = (m, k)
        for c in [c for c, a in new.items() if m - a[0] > 5]:
            del new[c]
        if seen % 50000 == 0:
            say(tell, "minute", seen, "of", len(blocks), "trades", len(trades))
        if m < ymin(Y):
            continue
        held = pos is not None and m < pos.free
        if held and m <= M.t[pos.e]:
            note(m, "limit_order_waiting" if pos.kind == "limit" else "before_entry")
            continue
        if held and m <= pos.wait:
            note(m, "waiting_for_price")
            continue
        if not held and m < free:
            note(m, "limit_order_waiting")
            continue
        o = offer(m, new)
        if not held:                                         # flat: system B
            if o is None:
                note(m, "flat_no_offer")
                continue
            q, h, r = order(o, m)
            if r["ok"][0]:
                pos = start(q, h, r, o, m)
                note(m, "enter")
            elif q["kind"] == "limit":
                free = o["sg"] + 15
                note(m, "flat_limit_not_filled")
            else:
                note(m, "flat_not_entered")
            continue
        if o is None:
            note(m, "no_offer")
            continue
        q = C[o["c"]]
        if q["kind"] == "limit":
            note(m, "limit_offer")
            continue
        if o["d"] == pos.side:
            timed = q["kind"] == "plain" and pos.kind in (("plain",) if OPT["limitext"] else ("plain", "limit"))
            later = int(q["out"][o["k"]]) > pos.out
            act = "extend" if timed and later else "same_side_other"
            count["limit_not_extended"] += bool(OPT["extend"] and not timed and later and q["kind"] == "plain" and pos.kind == "limit")
        else:
            act = "switch" if o["over"] > pos.left(m) else "opposite_not_better"
        if act in ("extend", "switch") and not OPT[act]:
            act = "turned_off"
        if act not in ("extend", "switch"):
            note(m, act)
            continue
        now = m + delay
        i = int(np.searchsorted(M.t, now))
        none = i >= M.n or M.t[i] - now > WAIT and not (act == "extend" and OPT["extwait"])
        until = now + WAIT if none else int(M.t[i])
        if none and not OPT["nopwait"]:                      # held on, and the next minute may decide again
            note(m, "no_price_" + act)
            continue
        if none:
            gone = M.t[pos.x] <= until
        elif act == "switch":
            gone = pos.gone(i) if not OPT["gapfirst"] else pos.x < i or pos.x == i and pos.why == 0
        else:
            gone = pos.x < i or pos.x == i and pos.why == 0 and not OPT["extgone"]
        if gone or pos.over:                                 # a later extension cannot bring back a trade that has left
            pos.over = True
            pos.wait = 1 << 60 if OPT["leftwait"] else -1
            note(m, "old_left_before_" + act)
            continue
        if none:
            pos.wait = until
            note(m, "no_price_" + act)
            continue
        r = B.simulate(M, q["kind"], fix.get(o["c"]), [o["d"]], [int(M.t[i])], [o["sg"]], [q["out"][o["k"]]], [0])
        if not r["ok"][0]:
            pos.wait = -1 if OPT["cannot"] else until - 1
            note(m, "offer_cannot_enter")
            continue
        if act == "switch":
            pos.close_at(i, o["c"])
            pos = start(q, 0, r, o, m)
        else:
            out, vol = int(q["out"][o["k"]]), M.vol[i]
            span = out - int(M.t[i])
            share = min(2 * vol * math.sqrt(span), 15 / PRICE)
            if fix.get(o["c"]):
                share = float(fix[o["c"]][0])
                span = (share / (2 * vol)) ** 2 if vol > 0 else math.inf
            pos.extend(i, share, span, out, o, m)
            count["extend_capped_15"] += bool(pos.capped)
            pos.wait = until if OPT["pendopen"] else until - 1
        note(m, act)
    count["extended_left_by_moved_stop"] = sum(p.moved and p.end == "stop" for p in trades)
    say(tell, "minutes", len(blocks), "trades", len(trades), {k: v for k, v in count.items() if v})
    return [p.row() for p in trades], count, [(tuple(p.chans), p.end) for p in trades]


def main(src, dst):
    with open(src, "rb") as f:
        Z = pickle.load(f)
    here = os.path.dirname(os.path.abspath(__file__))
    M = B.Market(Z["t"], Z["P"], Z["sp"], Z["hours"], B.load_slip(os.environ.get("SLIP", os.path.join(here, "slip.csv"))))
    C = Z["C"]
    say("bars", M.n, "channels", len(C), "options", B.OPT, OPT)
    fix, own = B.own_distances(C), []
    for i, c in enumerate(C):
        s, dec, mine = np.asarray(c["s"], np.int64), np.asarray(c["dec"], np.int64), []
        for v in (1, -1):
            r = B.alone(M, c, fix.get(i), v)
            k = B.one_at_a_time(dec, r["free"], r["ok"])
            mine.append(dict(side=s[k] * v, **{a: r[a][k] for a in ("e", "x", "why", "gross")}))
        own.append(mine)
    W, H = B.weights(M, C, own, 2015)
    rnd = np.asarray(Z["rnd"], float)
    assert rnd.shape == W.shape, rnd.shape
    swing, res = B.Swing(M, Z["news"]), dict(system={}, count={}, notes={}, ids=[c["id"] for c in C])
    for tag, w in (("จริง", W), ("สุ่ม", rnd)):
        fuse = B.Fuse(B.overlap(M, own, np.where(w[:, 1] > w[:, 0], 1, 0), 2015))
        for d in (0, 1, 2):
            res["system"][tag, "S", d], res["count"][tag, d], res["notes"][tag, d] = run_s(M, C, w, H, fuse, swing, fix, d, tell=f"S{d}")
    with open(dst, "wb") as f:
        pickle.dump(res, f)
    say("written", dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
