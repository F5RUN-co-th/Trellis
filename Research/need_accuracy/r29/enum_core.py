"""เทียบ core.py กับคำตอบอ้างอิงที่เขียนแยกอีกวิธี ทุกสถานะที่ตัวจัดการไม้ไปถึงได้ และทุกชุดสัญญาณเล็กของ decide/shrink · จงใจทำกติกาผิดทีละข้อแล้วต้องจับได้
usage: enum_core.py book <plain|orders|trail> [k/n] | decide <k/n> | shrink | mutant <k/n>"""
import collections, copy, itertools as I, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = open(os.path.join(HERE, "core.py"), encoding="utf-8").read().replace("\r\n", "\n")
def load(src): m = {"__name__": "core"}; exec(compile(src, "core.py", "exec"), m); return m
class Caught(Exception): pass
def wrong(what): raise Caught(what)
HALF, SLIP, DIST, EPS, DEEP = .1, .2, 3., .01, 4


def ref_step(st, bar, offer, leave):
    """คำตอบอ้างอิง คิดเป็นระดับราคาที่ bid/ask · st = (ไม้, คำสั่งรอ) → (ไม้ใหม่, คำสั่งใหม่, จบ, เหตุ) · ไม้ = (เข้า, ทิศ, ราคา, SL, TP, หมดเวลา, ธงออก, ระยะเลื่อน)"""
    T, o, hi, lo, h = bar; pos, pend = st; done, miss = [], []
    if pos:
        a, s, e, sl, tp, end, out, tr = pos; quote = o - s * h; why = None
        if (quote - sl) * s <= 1e-9: why = "ราคาเปิดข้าม stop"
        elif T >= end: why = "ครบเวลา"
        elif out: why = "สัญญาณออก"
        elif tp is not None and (quote - tp) * s >= -1e-9: why = "ถึงเป้า"
        if why: done.append((a, T, s, (o - e) * s, why)); pos = None
    mid_bar = False
    if pend:
        w, s, d, end, k = pend; fill = None
        if "limit" in k:
            L = k["limit"]; ask = lambda x: x + s * h                                                              # ราคาที่ต้องจ่ายจริงของฝั่งนั้น
            if T > k["until"] or T >= end: miss.append((w, "ราคาไม่ถึงคำสั่งรอ")); pend = None
            elif (ask(o) - L) * s <= 1e-9: fill = o
            elif (ask(lo if s > 0 else hi) - L) * s <= 1e-9: fill = L - s * h; mid_bar = True
        elif T > w + 6: miss.append((w, "ไม่มีราคา")); pend = None
        elif T >= end: miss.append((w, "หมดเวลาถือก่อนเข้า")); pend = None
        else: fill = o
        if fill is not None: pend = None; pos = (T, s, fill, fill - s * d, None if "target" not in k else fill + s * k["target"], min(end, T + k["hold"]) if "hold" in k else end, False, d if "trail" in k else None)
    if pos:
        a, s, e, sl, tp, end, out, tr = pos; bad, good = (lo, hi) if s > 0 else (hi, lo)
        if (bad - s * h - sl) * s <= 1e-9: done.append((a, T, s, (sl + s * h - e) * s - SLIP, "stop")); pos = None
        elif tp is not None and not mid_bar and (good - s * h - tp) * s >= -1e-9: done.append((a, T, s, (tp + s * h - e) * s, "ถึงเป้า")); pos = None
        else:
            if tr is not None and not mid_bar: sl = max(sl, good - tr) if s > 0 else min(sl, good + tr)
            pos = (a, s, e, sl, tp, end, out or leave, tr)
    if offer is not None:
        if pos and not pos[6] and pos[5] > T + 1: miss.append((T, "ถือไม้อยู่"))
        elif pend: miss.append((T, "มีคำสั่งรออยู่"))
        elif isinstance(offer, str): miss.append((T, offer))
        else: pend = (T, *offer[:3], offer[3] if len(offer) > 3 else {})
    return pos, pend, done, miss


def view(b):
    """สถานะของ Book ในรูปเดียวกับตัวอ้างอิง"""
    p = b.pos; return (p and (p["t"], p["s"], p["e"], p["e"] - p["s"] * p["d"], None if p["tp"] is None else p["e"] + p["s"] * p["tp"], p["end"], p["out"], p["trail"])), b.pend


def flat(x): return [flat(y) for y in x] if isinstance(x, (tuple, list)) else sorted((k, flat(v)) for k, v in x.items()) if isinstance(x, dict) else round(float(x), 6) if isinstance(x, (float, np.floating)) else x


def lines(st):
    """ราคากลางที่ทำให้ bid/ask แตะเส้นพอดี"""
    pos, pend = st; L = []
    if pos: L += [x + pos[1] * HALF for x in (pos[3], pos[4]) if x is not None]
    if pend and "limit" in pend[4]: L.append(pend[4]["limit"] - pend[1] * HALF)
    return L


def book(M, kind, most=10 ** 9, which=0, parts=1):
    """เดินจากทุกสถานะที่ต่างกัน ด้วยทุกเหตุการณ์ · plain = จนไม่มีสถานะใหม่ (ทุกความยาว) · orders trail = ทุกลำดับยาว DEEP แท่ง · แบ่งส่วนที่แท่งแรก ทุกส่วนรวมกันครบ"""
    HOLD = 10 if kind == "plain" else 3; opt = {"plain": [{}], "orders": [dict(target=2.), dict(limit=-1., hold=3), dict(limit=-1., hold=3, target=2.)], "trail": [dict(trail=True)]}[kind]
    gaps = (1, 2, 5, 6, 7, 60) if kind == "plain" else (1, 2, 5); base = [(0, .05, -.05), (5, .05, -.05), (-5, .05, -.05), (0, .05, -4), (0, 4, -.05), (0, 4, -4)]
    if kind == "trail": base = [(0, .05, -.05), (1, .05, -.05), (-5, .05, -.05), (0, .05, -4), (0, 1, -.05), (0, 4, -4)]

    def key(b, t, px):
        p, q = b.pos, b.pend; r = lambda x: None if x is None else round(x, 3)
        return (None if not p else (p["s"], max(p["end"] - t, 0), r(p["e"] - px), r(p["d"]), r(p["tp"]), p["out"], p["trail"]), None if not q else (q[1], t - q[0], q[3] - t, *(r(v - px) if k == "limit" else v - t if k == "until" else v for k, v in sorted(q[4].items()))))
    first = (M["Book"](SLIP), 0, 1000.); seen, todo, n, lim = {key(*first)}, collections.deque([(*first, 0)]), 0, 10 ** 9 if kind == "plain" else DEEP
    while todo:
        b, t, px, deep = todo.popleft(); st = view(b); near = [x for L in lines(st) for x in (L - EPS, L + EPS)]; moves = [(px + a, px + a + u, px + a + d) for a, u, d in base] + [(x, x + .05, x - .05) for x in near] + [(px, max(px, x) + .001, min(px, x) - .001) for x in near]
        for gap, (o, hi, lo), of, lv in I.product(gaps, moves, [None, "สองฝั่งเท่ากัน"] + [(s, k) for s in (1, -1) for k in opt], (False, True)):
            n += 1; T = t + gap; offer = of
            if isinstance(of, tuple): s, k = of; k = {**k, **({"limit": o + s * k["limit"], "until": T + 4} if "limit" in k else {})}; offer = (s, DIST, T + 1 + HOLD + (5 if "limit" in k else 0), k) if k else (s, DIST, T + 1 + HOLD)
            x = copy.copy(b); x.pos, x.pend, x.done, x.miss, x.offers = b.pos and dict(b.pos), b.pend, [], [], 0; x.step((T, o, hi, lo, HALF), offer, lv); pos, pend, done, miss = ref_step(st, (T, o, hi, lo, HALF), offer, lv)
            if flat(x.done) != flat(done): wrong(f"ไม้ที่จบ {x.done} / {done}")
            if x.miss != miss: wrong(f"เหตุที่ไม่เข้า {x.miss} / {miss}")
            if flat(view(x)) != flat((pos, pend)): wrong("สถานะหลังแท่ง")
            born = sum(d[0] == T for d in x.done) + bool(x.pos and x.pos["t"] == T)
            if x.offers + (b.pend is not None) != len(x.miss) + (x.pend is not None) + born: wrong("โอกาสไม่ครบ")
            q = key(x, T, o)
            if q not in seen:
                seen.add(q); deep + 1 < lim and (deep or len(seen) % parts == which) and todo.append((x, T, o, deep + 1)); y = copy.copy(x); y.done, y.miss = [], []; had = (x.pos is not None) + (x.pend is not None); y.end(T + 1, o)
                if y.pos or y.pend or len(y.done) != (x.pos is not None) or len(y.done) + len(y.miss) != had: wrong("ข้อมูลจบแล้วไม้หรือโอกาสหาย")
                if y.done and abs(y.done[0][3] - x.pos["s"] * (o - x.pos["e"])) > 1e-9: wrong("ราคาตอนข้อมูลจบ")
            if n >= most: return n, len(seen)
    return n, len(seen)


def ref_free(R):
    """จำนวนเสียงอิสระแบบไล่ทุกกลุ่มย่อย"""
    best = 0.
    for k in range(1, len(R) + 1):
        for S in I.combinations(range(len(R)), k):
            A = np.array([[R[i][j] for j in S] for i in S])
            if abs(np.linalg.det(A)) < 1e-9: continue
            x = np.linalg.solve(A, np.ones(k)); best = max(best, x.sum() if (x >= -1e-12).all() else 0)
    return best


def ref_decide(S, now, rho, cost, system):
    new = {}
    for q in sorted((q for q in S if q[5] <= now), key=lambda q: q[5]): new[q[0]] = q
    votes = []
    for c, f, s, v, w, t, hold, sd in new.values():
        d, val = (s, v) if v >= w else (-s, w); age = now - t; cap = 0 if hold < 10 else 1 if hold < 20 else 2 if hold < 30 else 3 if hold < 40 else 4 if hold < 50 else 5
        if val > 0 and age <= cap: votes.append((next((i for i, h in enumerate((5, 15, 30, 60, 120, 300)) if hold <= h), 6), d, f, val * (hold - age) / hold, c, sd))
    if not votes: return "ไม่มีสัญญาณ"
    found, even = [], False
    for g in {x[0] for x in votes}:
        t = {}
        for d in (1, -1):
            one = {}
            for x in sorted((x for x in votes if x[:2] == (g, d)), key=lambda x: (x[3], -x[4])): one[x[2]] = x
            o = sorted(one.values(), key=lambda x: -x[3]); lev = [x[3] for x in o] + [0.]; t[d] = (sum((lev[i] - lev[i + 1]) * ref_free([[1. if a is b else rho(a[4], d, b[4], d) for b in o[:i + 1]] for a in o[:i + 1]]) for i in range(len(o))), min(o, key=lambda x: (-x[3], x[4])) if o else None)
        net = t[1][0] - t[-1][0]
        if abs(net) < 1e-7: even = True; continue
        d = 1 if net > 0 else -1; own = t[d][1]; bar = cost + (own[5] ** 2 * .01956 if system == "A" else 0)
        if abs(net) - bar >= 0: found.append((abs(net) - bar, -g, d, own[4], g))
    if found: over, _, d, c, g = max(found); return d, c, g, over
    return "สองฝั่งเท่ากัน" if even else "กำไรคาดไม่ถึงเส้น"


def deciding(M, k=0, n=1):
    dec, m = M["decide"], 0; pair = ((.5, -1.), (1., -.5), (3., -4.), (-2., 1.5), (0., 0.)); rho = lambda a, s, b, u: 1. if a % 10 == b % 10 else (.4 if (a + b) % 2 else .9) if s > 0 else .2
    show = lambda r: r if isinstance(r, str) else (r[0], r[1], r[2], round(r[3], 5)); cases = list(I.product(I.product(pair, repeat=3), I.product((1, -1), repeat=3), ((0, 0, 0), (0, 3, 5), (6, 0, 1), (6, 6, 6)), ((60, 60, 60), (15, 60, 60), (15, 15, 300)), ((0, 0, 1), (0, 1, 2)), "AB"))
    for v, sd, age, hold, fam, sy in cases[k::n]:
        m += 1; S = [(i, fam[i], sd[i], *v[i], 100 - age[i], hold[i], (4., 3., 5.)[i]) for i in range(3)]; r = show(dec(S, 100, rho, .39, sy)); w = show(ref_decide(S, 100, rho, .39, sy))
        if r != w: wrong(f"decide {r} / {w}")
        late = [(*q[:2], -q[2], 9., -9., 101, *q[6:]) for q in S]; old = [(*q[:2], -q[2], 9., -9., 90, *q[6:]) for q in S if q[5] > 90]
        if show(dec(old + S[::-1] + late, 100, rho, .39, sy)) != r: wrong("ขึ้นกับลำดับ อนาคต หรือสัญญาณเก่า")
        d = show(dec(S + [(q[0] + 10, q[1] + 10, *q[2:]) for q in S], 100, rho, .39, sy))
        if (d if isinstance(d, str) else (d[0], *d[2:])) != (r if isinstance(r, str) else (r[0], *r[2:])): wrong("ครอบครัวซ้ำสนิทเปลี่ยนคำตอบ")
    one = lambda v, sy, sd=4., age=0, h=60: dec([(0, 0, 1, v, -v, 100 - age, h, sd)], 100, rho, .39, sy); A = .39 + .01956 * 16
    for v, sy, go in ((.3899, "B", 0), (.3901, "B", 1), (A - 1e-4, "A", 0), (A + 1e-4, "A", 1)): m += 1; (isinstance(one(v, sy), str) == bool(go)) and wrong("เส้น " + sy)
    for h in range(3, 400):
        for a in range(8): m += 1; q = [(0, 0, 1, 99., -99., 100 - a, h, 1.)]; show(dec(q, 100, rho, .39, "B")) != show(ref_decide(q, 100, rho, .39, "B")) and wrong(f"เวลาถือ {h} อายุ {a}")
    return m


def shrinking(M):
    th = np.arange(-40, 40.001, .02); n = 0
    for seed in range(12):
        g = np.random.default_rng(seed); k = (5, 40, 300)[seed % 3]; z = g.standard_normal(k) + (g.random(k) < .1) * g.normal(0, 4, k); per = g.uniform(.05, 1, k); days = np.full(k, 200); days[0], days[1] = 30, 29; z[0] = 5.; use = days >= 30; best = None; f = np.exp(-(z[use][:, None] - th) ** 2 / 2)
        for tau in (1, 2, 3, 5, 8):
            pri = np.exp(-th ** 2 / 2 / tau ** 2) / tau * .02 / np.sqrt(2 * np.pi); a, b, c = f @ pri, f @ (pri * th), np.exp(-z[use] ** 2 / 2)
            for p in (.001, .003, .01, .03, .1, .3):
                L = np.log(p * a + (1 - p) * c).sum()
                if best is None or L > best[0] + 1e-9: best = (L, p * b / (p * a + (1 - p) * c))
        want = np.zeros(k); want[use] = best[1] * per[use]; got = M["shrink"](z, days, per); n += k
        if np.abs(got - want).max() > 1e-3: wrong(f"shrink ต่าง {np.abs(got - want).max():.4f}")
    if not np.isfinite(M["shrink"]([60., -60., 0.], [200] * 3, [1.] * 3)).all(): wrong("shrink ล้น")
    return n


D, B, Z = "decide", "book", "shrink"
MUT = [(D, "if w > v: s, v = -s, w", "pass"), (D, "s, v = -s, w", "s, v = -s, -v"), (D, "q[5] <= now and (", "("), (D, "q[5] > last[q[0]][5]", "q[5] < last[q[0]][5]"), (D, "now - t > max_age(hold)", "now - t > AGE"), (D, "* (1 - (now - t) / hold)", "* 1"), (D, "tot[1] - tot[-1]", "max(tot[1], tot[-1]) if tot[1] >= tot[-1] else -tot[-1]"),
       (D, "SURVIVE * sd * sd if", "SURVIVE * sd if"), (D, "abs(net) - cost -", "abs(net) -"), (D, "over > pick[3]", "over < pick[3]"), (D, "(q[0], best[f][1]) > (best[f][0], q[1])", "True"), (D, "rho(x[1], s, y[1], s)", "0."), (D, "rho(x[1], s, y[1], s)", "rho(x[1], 1, y[1], 1)"), (D, "np.searchsorted(GROUPS, hold)", "np.searchsorted(GROUPS, hold, 'right')"),
       (D, "k = (group(hold), s)", "k = (0, s)"), (D, "best = side.setdefault(k, {})", "f = 0; best = side.setdefault(k, {})"), (D, "tot[s] = combine(", "tot[s] = (lambda a, r: max(a))("), (D, "pick = (s, c, g, over)", "pick = (s, c, 0, over)"), (D, "tie = True; continue", "continue"), (D, "v, c, sd = max(", "v, c, sd = min("), (D, 'if system == "A"', 'if system == "B"'), (D, "min(AGE, int(", "max(0, int("),
       (Z, "days >= MIN_DAYS", "days > MIN_DAYS"), (Z, "days >= MIN_DAYS", "days >= 0"), (Z, "* x * k * per[ok]", "* x * per[ok]"), (Z, "np.log(v) / 2", "np.log(v)"), (Z, "x * k * per[ok]", "x * k"),
       (B, "t - w - 1 > WAIT", "t - w - 1 > 99"), (B, "t - w - 1 > WAIT", "t - w > WAIT"), (B, 'self.miss.append((w, "ไม่มีราคา"));', ""), (B, 'elif t >= end: self.miss.append((w, "หมดเวลาถือก่อนเข้า")); self.pend = None', "elif False: pass"), (B, 'if gain <= -p["d"] + TOUCH: self.close(t, o,', 'if gain <= -p["d"] + TOUCH: self.close(t, p["e"] - p["s"] * p["d"],'), (B, 'if gain <= -p["d"]', 'if gain + half <= -p["d"]'),
       (B, 'elif t >= p["end"]', 'elif t > p["end"]'), (B, 'elif p["out"]: self.close(t, o, "สัญญาณออก")', "elif False: pass"), (B, "(lo, hi) if p", "(lo, hi) if 1 or p"), (B, '- p["s"] * self.slip', ""), (B, 'p["s"] * (worst - p["e"]) - half <=', 'p["s"] * (worst - p["e"]) + half <='), (B, 'if p and leave: p["out"] = True', "pass"), (B, 'if p and not (p["out"] or t + 1 >= p["end"])', "if p"), (B, 'if p and not (p["out"] or t + 1 >= p["end"])', "if False"),
       (B, "elif isinstance(offer, str): self.miss.append((t, offer))", "elif isinstance(offer, str): pass"), (B, 'elif p["tp"] is not None and gain >= p["tp"]', "elif False"), (B, 'elif p["tp"] is not None and not inside and', 'elif p["tp"] is not None and'), (B, '(p["tp"] + half)', 'p["tp"]'), (B, 'min(p["d"], p["trail"]', '(p["trail"]'), (B, 'if t > k["until"] or t >= end', "if t >= end"), (B, 'k["limit"] - s * half, True', 'k["limit"], True'),
       (B, 'elif s * (k["limit"] - o) - half >= -TOUCH: e = o', 'elif s * (k["limit"] - o) - half >= -TOUCH: e = k["limit"]'), (B, 'elif self.pend: self.miss.append((t, "มีคำสั่งรออยู่"))', "elif self.pend: pass"), (B, "min(end, t + k.get(", "(t + k.get("), (B, 'if self.pend: self.miss.append((self.pend[0], "ข้อมูลจบ")); self.pend = None', "self.pend = None"), (B, 'if self.pos: self.close(t, price, "ข้อมูลจบ")', "self.pos = None")]
part = lambda s: tuple(map(int, s.split("/")))
if __name__ == "__main__":
    a = sys.argv[1:]; M = load(SRC)
    try:
        if a[0] == "book": print("book", a[1], "ตรวจ %s กรณี จาก %s สถานะ · ตรงกับคำตอบอ้างอิงทุกกรณี" % tuple(f"{x:,}" for x in book(M, a[1], 10 ** 9, *(part(a[2]) if len(a) > 2 else (0, 1)))))
        if a[0] == "decide": print(f"decide ส่วน {a[1]} ตรวจ {deciding(M, *part(a[1])):,} กรณี · ตรงทุกกรณี")
        if a[0] == "shrink": print(f"shrink ตรวจ {shrinking(M):,} ค่า · ตรงทุกค่า")
    except Caught as x: print("ไม่ผ่าน", a, x); sys.exit(1)
    if a[0] == "mutant":
        k, n = part(a[1]); miss = 0
        for i, (w, x, y) in list(enumerate(MUT))[k::n]:
            assert SRC.count(x) == 1, (i, x, SRC.count(x)); m = load(SRC.replace(x, y)); hit = ""
            try: deciding(m, 1, 3) if w == D else shrinking(m) if w == Z else [book(m, q, 60000) for q in ("trail", "orders", "plain")]
            except Caught as e: hit = str(e)
            except Exception as e: hit = "ล้ม " + type(e).__name__
            miss += not hit; print(f"  {i} {(hit or 'จับไม่ได้')[:70]} <- {x[:46]!r}")
        print(f"จงใจทำผิด {len(MUT[k::n])} จาก {len(MUT)} ข้อ · จับไม่ได้ {miss}"); sys.exit(bool(miss))
