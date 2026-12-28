"""ไล่ทุกสถานะที่ตัวจัดการไม้ไปถึงได้ และทุกชุดสัญญาณเล็กของ decide · จงใจทำกติกาผิดทีละข้อแล้วต้องจับได้ · usage: enum_core.py [book|decide|mutant [ส่วน/จำนวนส่วน]]"""
import collections, copy, itertools as I, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = open(os.path.join(HERE, "core.py"), encoding="utf-8").read()
def load(src): m = {"__name__": "core"}; exec(compile(src, "core.py", "exec"), m); return m
MOVES = {"นิ่ง": (0, .1, -.1), "กระโดดขึ้น": (5, .1, -.1), "กระโดดลง": (-5, .1, -.1), "แทงลง": (0, .1, -4), "แทงขึ้น": (0, 4, -.1), "แทงสองทาง": (0, 4, -4)}
GAPS, OFFERS = (1, 2, 5, 6, 7, 60), (None, 1, -1, "สองฝั่งเท่ากัน"); HOLDS, DIST, HALF, SLIP = (3, 10), 3., .1, .2   # 3 = หมดเวลาถือก่อนเส้นรอราคา · 10 = เส้นรอราคามาก่อน


class First(collections.Counter):
    """ใช้กับการจงใจทำผิด: หยุดทันทีที่จับได้"""
    def __setitem__(self, k, v):
        if v: raise Caught(k)
        super().__setitem__(k, v)
class Caught(Exception): pass


def book(M, Err=collections.Counter):
    n, s, err = 0, 0, Err()
    for h in HOLDS: a, b = walk(M, h, err); n += a; s += b
    return n, s, err


def walk(M, HOLD, err):
    """เดินจากทุกสถานะที่ต่างกัน ด้วยทุกเหตุการณ์ จนไม่มีสถานะใหม่ → ครอบทุกลำดับทุกความยาว · สถานะ = เวลาเหลือ ระยะถึง stop ธงออก"""
    def key(b, t, px): p, q = b.pos, b.pend; return (None if not p else (p["s"], max(p["end"] - t, 0), round(p["e"] - px, 3), p["out"]), None if not q else (q[1], t - q[0], q[3] - t))
    start = (M["Book"](SLIP), 0, 1000.); seen, todo, n = {key(*start)}, [start], 0
    mir = lambda b: (b.pos and dict(b.pos, s=-b.pos["s"], e=2000 - b.pos["e"]), b.pend and (b.pend[0], -b.pend[1], *b.pend[2:]))
    while todo:
        b, t, px = todo.pop()
        for gap, (mn, (jump, up, dn)), of, lv in I.product(GAPS, MOVES.items(), OFFERS, (False, True)):
            n += 1; x = copy.deepcopy(b); x.done, x.miss, x.offers = [], [], 0; y = copy.deepcopy(x); y.pos, y.pend = copy.deepcopy(mir(x)); had, pend = x.pos and dict(x.pos), x.pend; T, o = t + gap, px + jump
            f = lambda s: of if not isinstance(of, int) else (s * of, DIST, T + 1 + HOLD)
            x.step((T, o, o + up, o + dn, HALF), f(1), lv); y.step((T, 2000 - o, 2000 - o - dn, 2000 - o - up, HALF), f(-1), lv)
            if x.offers + (pend is not None) != len(x.miss) + (x.pend is not None) + (pend is not None and (x.pos is not None or any(d[0] == T for d in x.done))): err["โอกาสไม่ครบ"] += 1
            if len(x.done) > 1 or (x.pos and x.pend): err["ซ้อนไม้"] += 1
            if [(d[0], d[1], -d[2], round(d[3], 6), d[4]) for d in y.done] != [(*d[:3], round(d[3], 6), d[4]) for d in x.done] or x.miss != y.miss: err["ซื้อขายไม่กลับด้านกัน"] += 1
            if pend and gap > 6 and (x.done or x.pos): err["เข้าทั้งที่ไม่มีราคา"] += 1
            if pend and gap <= 6 and T < pend[3] and any(w == "ไม่มีราคา" for _, w in x.miss): err["ยกเลิกทั้งที่มีราคา"] += 1
            if pend and T >= pend[3] and (x.done or x.pos): err["เข้าหลังหมดเวลาถือ"] += 1
            if had and x.pos and T >= had["end"]: err["ถือเกินเวลา"] += 1
            if had and had["out"] and x.pos: err["ไม่ออกตามสัญญาณ"] += 1
            if had and not had["out"] and lv and x.pos and not x.pos["out"]: err["สัญญาณออกหาย"] += 1
            for d in x.done:
                fresh = d[0] == T; e = o if fresh else had["e"]; opened = d[2] * (o - e); low = -(DIST - HALF)
                want = opened if not fresh and (opened <= low or T >= had["end"] or had["out"]) else low - SLIP
                if abs(d[3] - want) > 1e-9: err["ราคาออกผิด"] += 1
                if d[4] == "stop" and d[2] * ((o + dn if d[2] > 0 else o + up) - e) > low: err["stop ทั้งที่ไม่ถึง"] += 1
            q = x.pos
            if q and q["s"] * ((o + dn if q["s"] > 0 else o + up) - q["e"]) <= -(DIST - HALF): err["ชน stop แต่ไม่ออก"] += 1
            if of is not None and x.pos and not any(w == "ถือไม้อยู่" for _, w in x.miss): err["ไม่บันทึกโอกาสขณะถือ"] += 1
            k = key(x, T, o)
            if k not in seen: seen.add(k); todo.append((x, T, o)); assert len(seen) < 5000
    return n, len(seen)


def deciding(M, Err=collections.Counter):
    dec, n, err = M["decide"], 0, Err(); vals = (-1., 0., .5, 1., 3.); rho = lambda a, b: 1. if a == b else .4 if (a + b) % 2 else 1.
    def shape(r): return r if isinstance(r, str) else (r[0], r[1], r[2], round(r[3], 9))
    for v in I.product(vals, repeat=3):
        for sd in I.product((1, -1), repeat=3):
            for ages, hold in I.product(((0, 0, 0), (0, 3, 5), (6, 0, 6), (6, 6, 6)), (60, 15)):
                S = [(i, (0, 0, 1)[i], sd[i], v[i], 100 - ages[i], hold, 4.) for i in range(3)]; r = {}
                for sy in "AB":
                    n += 1; r[sy] = dec(S, 100, rho, .39, sy); x = shape(r[sy])
                    if shape(dec(S[::-1], 100, rho, .39, sy)) != x: err["ขึ้นกับลำดับ"] += 1
                    y = shape(dec([(*q[:2], -q[2], *q[3:]) for q in S], 100, rho, .39, sy))
                    if (y if isinstance(y, str) else (-y[0], *y[1:])) != x: err["ซื้อขายไม่กลับด้านกัน"] += 1
                    if shape(dec([(*q[:2], -q[2], -q[3], *q[4:]) for q in S], 100, rho, .39, sy)) != x: err["กำไรคาดติดลบไม่กลับทิศ"] += 1
                    if shape(dec(S + [(9, 9, 1, 0., 100, hold, 4.)], 100, rho, .39, sy)) != x: err["ช่องศูนย์เปลี่ยนคำตอบ"] += 1
                    if shape(dec(S + [(q[0], q[1], -q[2], 9., 101, *q[5:]) for q in S], 100, rho, .39, sy)) != x: err["ใช้สัญญาณอนาคต"] += 1
                    if shape(dec([(q[0], q[1], -q[2], 9., 90, *q[5:]) for q in S if q[4] > 90] + S, 100, rho, .39, sy)) != x: err["ใช้สัญญาณเก่าแทนล่าสุด"] += 1
                    d = shape(dec(S + [(q[0] + 10, *q[1:]) for q in S], 100, rho, .39, sy))
                    if d != x: err["ช่องซ้ำในครอบครัวเปลี่ยนคำตอบ"] += 1
                    d = dec(S + [(q[0] + 10, q[1] + 10, *q[2:]) for q in S], 100, lambda a, b: rho(a % 10, b % 10), .39, sy)
                    if (d if isinstance(d, str) else round(d[3], 6)) != (x if isinstance(x, str) else round(x[3], 6)): err["ครอบครัวซ้ำสนิทเปลี่ยนคำตอบ"] += 1
                    if all(a > min(5, int(.1 * hold)) or not w for a, w in zip(ages, v)) != (x == "ไม่มีสัญญาณ"): err["อายุสัญญาณผิด"] += 1
                if not isinstance(r["A"], str) and isinstance(r["B"], str): err["A เข้าแต่ B ไม่เข้า"] += 1
    lone = lambda v, sy, sd=4., age=0: dec([(0, 0, 1, v, 100 - age, 60, sd)], 100, rho, .39, sy); A = .39 + .01956 * 16
    for ok, nm in ((isinstance(lone(.389, "B"), str) and not isinstance(lone(.391, "B"), str), "เส้น B"), (isinstance(lone(A - .001, "A"), str) and not isinstance(lone(A + .001, "A"), str), "เส้น A"), (abs(lone(2., "B", age=5)[3] - (2 * 55 / 60 - .39)) < 1e-9, "ลดค่าตามอายุ"),
                   ([M["group"](h) for h in (3, 5, 6, 15, 60, 61, 300, 301)] == [0, 0, 1, 1, 3, 4, 5, 6], "กลุ่มเวลา"), ([M["max_age"](h) for h in (3, 5, 15, 30, 60, 240)] == [0, 0, 1, 3, 5, 5], "อายุสูงสุด")): n += 1; err[nm] += not ok
    two = dec([(0, 0, 1, 1., 100, 15, 1.), (1, 1, -1, 3., 100, 60, 1.)], 100, rho, .39, "B"); n += 1; err["เลือกกลุ่มส่วนเกินมากสุด"] += two[0] != -1
    rng = np.random.default_rng(3); z = rng.standard_normal(400); z[:4] = 7; days = np.full(400, 200); days[3] = 29; per = np.full(400, .3); m = M["shrink"](z, days, per); n += 1
    err["การหัก: ไม้น้อยต้องเป็นศูนย์"] += m[3] != 0; err["การหัก: เกินค่าดิบหรือผิดทิศ"] += bool((np.abs(m) > np.abs(z * per) + 1e-12).any() or (m * z < 0).any()); err["การหัก: ไม่แยกตัวแรงออกจากโชค"] += not (m[0] > .8 * 2.1 and np.abs(m[4:]).max() < .7)
    err["การหัก: ล้นเมื่อ z ใหญ่"] += not np.isfinite(M["shrink"]([60., -60., 0.], [200] * 3, [1.] * 3)).all(); return n, 0, +err


MUT = [("if v < 0: s, v = -s, -v", "if v < 0: continue"), ("q[4] <= now and (", "("), ("q[4] > last[q[0]][4]", "q[4] < last[q[0]][4]"), ("now - t > max_age(hold)", "now - t > AGE"), ("* (1 - (now - t) / hold)", "* 1"), ("tot[1] - tot[-1]", "max(tot[1], tot[-1]) if tot[1] >= tot[-1] else -tot[-1]"),
       ("SURVIVE * sd * sd if", "SURVIVE * sd if"), ("abs(net) - cost -", "abs(net) -"), ("over > pick[3]", "over < pick[3]"), ("(q[0], best[f][1]) > (best[f][0], q[1])", "True"), ("days >= MIN_DAYS", "days >= 0"), ("max(0., rho(x[1], y[1]))", "0."), ("np.searchsorted(GROUPS, hold)", "np.searchsorted(GROUPS, hold, 'right')"),
       ("t - w - 1 > WAIT", "t - w - 1 > 99"), ("t - w - 1 > WAIT", "t - w - 1 > 2"), ('self.miss.append((w, "ไม่มีราคา"))', "pass"), ("elif t >= end:", "elif False:"), ("if gap: self.close(t, o,", 'if gap: self.close(t, p["e"] - p["s"] * p["d"],'), ('t >= p["end"]', 't > p["end"]'), ('elif p["out"]: self.close(t, o, "สัญญาณออก")', ""), ('p["e"] - lo if p["s"] > 0 else hi - p["e"]', 'p["e"] - lo'),
       ("+ self.slip)", ")"), ('if self.pos and leave: self.pos["out"] = True', ""), ('if self.pos: self.miss.append((t, "ถือไม้อยู่"))', "if self.pos: pass"), ('elif isinstance(offer, str): self.miss.append((t, offer))', "elif isinstance(offer, str): pass"), ("        if self.pos:\n            p = self.pos; worst", '        if self.pos and self.pos["t"] != t:\n            p = self.pos; worst')]
if __name__ == "__main__":
    what, fail = sys.argv[1] if len(sys.argv) > 1 else "all", 0
    for nm, f in (("book", book), ("decide", deciding)):
        if what in (nm, "all"): n, s, e = f(load(SRC)); fail += bool(+e); print(f"{nm}: ตรวจ {n:,} กรณี" + (f" จาก {s} สถานะ" if s else "") + (" · ไม่ผ่าน " + str(dict(+e)) if +e else " · ผ่าน"))
    if what in ("mutant", "all"):
        k, n = map(int, sys.argv[2].split("/")) if len(sys.argv) > 2 else (0, 1)
        for i, (a, c) in list(enumerate(MUT))[k::n]:
            assert SRC.count(a) == 1, (i, a, SRC.count(a)); m = load(SRC.replace(a, c)); hit = ""
            try: [f(m, First) for f in ((deciding, book) if i < 13 else (book, deciding))]              # ลองส่วนที่ถูกแก้ก่อน
            except Caught as x: hit = str(x)
            except Exception as x: hit = "ล้ม " + type(x).__name__
            print(f"  {i} {hit or 'จับไม่ได้'} <- {a[:50]!r}"); fail += not hit
        print(f"จงใจทำผิด {len(MUT[k::n])} จาก {len(MUT)} ข้อ · จับไม่ได้ {fail}")
    sys.exit(bool(fail))
