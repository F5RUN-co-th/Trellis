#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_hold2 — ทดสอบระบบ S กับราคาที่รู้คำตอบ (r30_stronger_plan.md §5 ข้อ 2, 4–8) · ราคาสร้างเองทั้งหมด ไม่ใช้ทอง
usage: test_hold2.py hand | future | fault | cost | lie | plant <switch|extend> | read"""
import inspect, os, sys, time
from types import SimpleNamespace
import numpy as np
from scipy import stats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run29 as R, hold as HO, test_hold as TH
from run29 import DAY, PRICE, year0
import market


def cell(k, dec, s, hold, kind="plain", **o): dec = np.asarray(dec, np.int32); return dict(id=k, row=900 + k, name=f"ช่อง {k}", pool="O", dec=dec, s=np.asarray(s, np.int8), out=dec + hold, kind=kind, first=2012, hold=hold, **o)


def plan(C, mu, years): z = np.zeros((len(C), 2)); z[:, 0] = mu; h = np.array([[c["hold"]] * 2 for c in C], float); return {y: (z, h) for y in years}


def go(w, C, W, delay=0, which="S", system=None, **k): f = R.Fill(w); log = []; tr, miss = (system or R.system)(w, C, W, which, f, R.Swing(w), R.Overlap(w, C, f), delay, log, **k); return tr, miss, log


# ---------- ข้อ 2: คิดมือ ----------
T0 = int(np.datetime64("2015-01-07T10:00", "m").astype(int)); COST = .39


def flat(change=(), gone=()):
    """ราคานิ่ง 1,500 ตั้งแต่ T0 · change = (นาทีหลัง T0, ราคาเปิดใหม่ตั้งแต่นาทีนั้น, ราคาต่ำสุดเฉพาะแท่งนั้น) · gone = นาทีที่ไม่มีแท่ง"""
    t = np.arange(T0 - 2 * DAY - 600, T0 + 600); c = np.where(np.arange(len(t)) % 2, 1500.3, 1500.); c[t >= T0 - 1] = 1500.; low = np.full(len(t), np.inf)
    for m, p, z in change: c[t >= T0 + m] = p; low[t == T0 + m] = z
    o = np.r_[c[0], c[:-1]]; o[t >= T0] = c[t >= T0]; P = np.stack([o, np.maximum(o, c), np.minimum(np.minimum(o, c), low), c]); k = ~np.isin(t - T0, list(gone)); t, P = t[k], P[:, k]
    return R.World(t, P, np.ones(len(t)), np.full(len(t), .3), np.full(24, .39), None, dict(news=[]))


def hand():
    X = lambda: cell(0, [T0], [1], 60); up = lambda a, b: (b - a) / a * PRICE; bad = []
    def case(name, others, mu, want, change=(), gone=(), delay=0, miss=None, ch=None):
        """want = [(นาทีเข้า, นาทีออก, ทิศ, ก่อนต้นทุน)] · ต้นทุน $0.39 ต่อไม้พอดีทุกไม้"""
        w = flat(change, gone); C = [X(), *others]; tr, why, log = go(w, C, plan(C, [2., *mu], [2015]), delay); got = [(int(w.t[y[0]]) - T0, int(w.t[y[1]]) - T0, y[2], y[3]) for y in tr]; want = want(w) if callable(want) else want
        ok = len(got) == len(want) and all(a[:3] == b[:3] and abs(a[3] - b[3]) < 1e-6 for a, b in zip(got, want)) and all(abs(y[3] - y[4] - COST) < 1e-6 for y in tr) and all(why.get(T0 + t) == r for t, r in (miss or {}).items()) and (ch is None or [z["ch"] for z in log] == ch)
        print("ok  " if ok else "FAIL", name, got, {t - T0: r for t, r in why.items()}, [z["ch"] for z in log], flush=True); bad.extend([] if ok else [(name, want)])
    Y = lambda side, hold=60, at=30, **k: cell(1, [T0 + at], [side], hold, **k); one = [(0, 60, 1, 0.)]
    case("ไม่ถึงเส้น ถือต่อ", [Y(-1)], [.3], one, miss={30: HO.BUSY})
    case("สองฝั่งเท่ากัน ถือต่อ", [Y(-1), cell(2, [T0 + 30], [1], 60)], [5., 5.], one, miss={30: HO.BUSY})
    case("ข้อเสนอเป็นคำสั่งรอ ถือต่อ", [Y(-1, kind="limit")], [5.], one, miss={30: HO.LIMIT})
    case("ฝั่งเดียวกันออกช้ากว่า: เลื่อนเวลาออก จ่ายต้นทุนครั้งเดียว", [Y(1)], [1.], [(0, 90, 1, up(1500, 1502))], change=[(75, 1502., np.inf)], ch=[[0, 1]])
    case("ฝั่งเดียวกันออกเร็วกว่า ถือตามเดิม", [Y(1, 15)], [5.], one, miss={30: HO.SIDE})
    case("ฝั่งตรงข้ามสุทธิ 0.99 น้อยกว่าที่เหลือ 1.00", [Y(-1)], [1.38], one, miss={30: HO.LESS})
    case("ฝั่งตรงข้ามสุทธิ 1.01 มากกว่าที่เหลือ 1.00: สลับ", [Y(-1)], [1.40], [(0, 30, 1, up(1500, 1501)), (30, 90, -1, 0.)], change=[(10, 1501., np.inf)], ch=[[0, 1], [1]])
    case("หลังถือต่อ กำไรที่เหลือเป็นของข้อเสนอใหม่", [Y(1), cell(2, [T0 + 60], [-1], 60)], [4., 2.38], [(0, 90, 1, 0.)], miss={60: HO.LESS})
    case("หลังถือต่อ แล้วสลับเมื่อมากกว่า", [Y(1), cell(2, [T0 + 60], [-1], 60)], [4., 2.40], [(0, 60, 1, 0.), (60, 120, -1, 0.)], ch=[[0, 1, 2], [2]])
    case("ไม่มีแท่งให้สลับ ถือต่อ", [Y(-1)], [5.], one, gone=range(30, 41), miss={30: HO.NONE})
    case("ไม่มีแท่งให้ถือต่อ ถือตามเดิม", [Y(1)], [5.], one, gone=range(30, 41), miss={30: HO.NONE}, ch=[[0]])
    case("ไม้เดิมชน stop ก่อนราคาที่จะถือต่อ", [Y(1)], [5.], [(2, 31, 1, up(1500, 1480))], change=[(31, 1480., np.inf)], delay=2, miss={30: HO.GONE}, ch=[[0]])
    case("รอราคา 3 นาทีแล้วสลับ", [Y(-1)], [5.], [(0, 33, 1, 0.), (33, 90, -1, 0.)], gone=range(30, 33))
    case("เข้าช้า 1 นาที เลื่อนทั้งขาปิดและขาเปิด", [Y(-1)], [5.], [(1, 31, 1, 0.), (31, 90, -1, 0.)], delay=1)
    case("ไม้เดิมชน stop ก่อนราคาที่จะสลับ", [Y(-1)], [5.], [(2, 31, 1, up(1500, 1480))], change=[(31, 1480., np.inf)], delay=2, miss={30: HO.GONE})
    case("ไม้เดิมออกที่ราคาเปิดของแท่งที่จะสลับ", [Y(-1)], [5.], [(0, 30, 1, up(1500, 1480))], change=[(30, 1480., np.inf)], miss={30: HO.GONE})
    case("สลับที่ราคาเปิดก่อนดู stop ของแท่งนั้น", [Y(-1)], [5.], [(0, 30, 1, 0.), (30, 90, -1, 0.)], change=[(30, 1500., 1480.)])
    case("นาทีเดียวกับแท่งที่เข้าจริง ยังสลับไม่ได้", [Y(-1, at=3)], [5.], [(3, 60, 1, 0.)], gone=range(0, 3), miss={3: HO.BUSY})
    none, wait = "ไม่มีราคาหรือไม่ได้ไม้", "มีคำสั่งรออยู่"                                                # รอราคาตอนแท่งหาย: EA ต้องทำเหมือนสามกรณีนี้ (แผน §9)
    case("ข้อแรกหมดเวลาถือก่อนแท่งมา ใช้ข้อถัดไป", [Y(-1, 5, 70), cell(2, [T0 + 72], [-1], 60)], [5., 5.], [*one, (75, 132, -1, 0.)], gone=range(70, 75), miss={70: none})
    case("คำสั่งรอกันข้ออื่น 15 นาทีแม้ไม่มีแท่ง", [Y(-1, at=70, kind="limit"), cell(2, [T0 + 76], [-1], 60)], [5., 5.], one, gone=range(70, 78), miss={70: none, 76: wait})
    case("ไม้เดิมครบเวลาระหว่างไม่มีแท่ง ข้อถัดไปเข้าเป็นไม้ใหม่", [Y(-1, at=58), cell(2, [T0 + 61], [-1], 60)], [5., 6.], [(0, 62, 1, 0.), (62, 121, -1, 0.)], gone=range(58, 62), miss={58: HO.GONE})
    case("ไม้เดิมครบเวลาระหว่างไม่มีแท่ง ข้อถือต่อตก", [Y(1, at=58), cell(2, [T0 + 61], [-1], 60)], [5., 6.], [(0, 62, 1, 0.), (62, 121, -1, 0.)], gone=range(58, 62), miss={58: HO.GONE})
    def moved(w):
        i, k, x = (int(np.searchsorted(w.t, T0 + m)) for m in (0, 30, 70)); level = 1503 * (1 - min(2 * w.desk.v[k] * 60 ** .5, 15 / PRICE)); assert level > 1500 * (1 - min(2 * w.desk.v[i] * 60 ** .5, 15 / PRICE)) + 1
        return [(0, 70, 1, (level + w.desk.path.hf[x] - w.desk.slide(np.array([i]), np.array([60]))[0] * 1500 - 1500) / 1500 * PRICE)]
    case("ถือต่อ: stop ย้ายตามราคาตอนข้อเสนอ", [Y(1)], [1.], moved, change=[(10, 1503., np.inf), (70, 1503., 1480.)])
    w = flat(); C = [X()]; f = R.Fill(w); d = R.enter_one(w, C, f, 0, 0, T0, T0 + 60, 1, 1, T0); h = HO.Held(w, "plain", d, 0, 60., 1500., T0, T0, 60., T0 + 60, 2.); left = [h.left(T0 + m) for m in (0, 30, 60, 90)]; print("กำไรคาดที่เหลือ", left); bad += [] if left == [2., 1., 0., 0.] else ["กำไรคาดที่เหลือ"]
    print("HAND", "FAIL " + str(bad) if bad else "PASS"); return not bad


# ---------- ราคาที่ฝังแรงไว้ ----------
def made(seed, kind, power, lie=False, years=range(2015, 2021), cut=None):
    """switch: ช่อง 0 ถือ 240 นาที คาด $1 · ช่อง 1 ถือ 60 นาที คาด power ทิศสุ่ม มาระหว่างถือ · extend: ช่อง 0 ถือ 240 นาที ทิศเดิมนานๆ ออกสัญญาณซ้ำก่อนครบ · both: รวมสองแบบ
    ราคาเดินตามที่คาดจริงทุกช่อง · lie = ช่อง 1 ไม่มีแรงจริง แต่ระบบเชื่อว่ามี · cut = ตั้งแต่นาทีนี้ราคาเป็นคนละชุด สัญญาณเหมือนเดิม"""
    g = np.random.default_rng([seed, 30]); t = np.arange(year0(years[0]) - 40 * DAY, year0(years[-1] + 1) + 2 * DAY); t = t[((t // DAY + 3) % 7 < 5) & (t % DAY >= 60) & (g.random(len(t)) > .01)]; cap = R.sig_bars.Cap(t); C, mu = [], []
    def add(gap, hold, value, true, stay=.5):
        q = np.cumsum(g.integers(gap // 2, gap * 3 // 2, int((t[-1] - t[0]) / gap) + 9)) + year0(years[0]); q = q[q < t[-1] - 500]; s = np.cumprod(np.where(g.random(len(q)) < stay, 1, -1)); k = cap.open(q) & (q + hold <= cap.next(q)) & np.isin(q, t); C.append(cell(len(C), q[k], s[k], hold)); mu.append(value); return q[k], s[k], hold, true
    if kind in ("switch", "both"): add(400, 240, 1., 1.); add(180, 60, power, 0. if lie else power)
    if kind in ("extend", "both"): add(150, 240, power, power, .97)
    v = 2e-4; r = g.normal(0, v, len(t)); drift = np.zeros(len(t) + 1)
    for c, value in zip(C, mu):
        true = 0. if lie and c["id"] == 1 else value; a, z = np.searchsorted(t, c["dec"]), np.searchsorted(t, c["out"])
        if kind == "extend" or c["hold"] == 240 and c["id"] > 0: z = np.minimum(z, np.r_[a[1:], len(t)])                                  # สัญญาณซ้ำไม่เพิ่มแรง: แรงของนาทีหนึ่งมาจากสัญญาณล่าสุด
        x = c["s"] * true / PRICE / c["hold"]; np.add.at(drift, a, x); np.add.at(drift, z, -x)
    r += np.cumsum(drift)[:-1]
    if cut is not None: k = t >= cut; r[k] = np.random.default_rng([seed, 31]).normal(0, 1.5 * v, int(k.sum()))
    c = np.log(1500) + np.cumsum(r) - .5 * v * v * np.arange(len(r)); o = np.r_[c[0], c[:-1]]; P = np.exp(np.stack([o, *market.bridge(o, c, np.full(len(t), v), seed), c]))
    if cut is not None: k = t < cut; P0 = made(seed, kind, power, lie, years)[0].P; P[:, k] = P0[:, k]
    return R.World(t, P, np.ones(len(t)), np.full(len(t), .3), np.full(24, .39), None, dict(news=[])), C, plan(C, mu, years)


# ---------- ข้อ 8: โค้ดผิดโดยตั้งใจ ----------
def twist(hold=(), system=()):
    """โค้ดที่แก้ข้อความแล้ว → (system, โมดูล hold) · ข้อความที่ไม่เจอ = หยุด"""
    def change(src, edits):
        for a, b in edits: assert src.count(a) == 1, (src.count(a), a); src = src.replace(a, b)
        return src
    ns = dict(HO.__dict__); exec(change(inspect.getsource(HO), hold), ns); M = SimpleNamespace(**ns); g = dict(R.__dict__, HO=M); exec(change(inspect.getsource(R.system), system), g); return g["system"], M


FREE = dict(system=[("                    done[-1] = own.close(d[0], c, t)\n", "                    done[-1] = own.close(d[0], c, t); d = (*d[:4], d[3], d[3], *d[6:])\n")], hold=[("net, low = g - self.pay[0] - float(D.hf[x]), g - self.pay[1] - float(D.low[x])", "net, low = (g, g) if y[4] == y[3] else (g - self.pay[0] - float(D.hf[x]), g - self.pay[1] - float(D.low[x]))")])
WRONG = {
    "ลืมต้นทุนไม้ใหม่": FREE,
    "เก็บต้นทุนตอนถือต่อ": dict(hold=[("        x = int(D.path.hit(", "        self.pay = tuple(z + .39 for z in self.pay); x = int(D.path.hit(")]),
    "ใช้กำไรจริงแทนกำไรคาด": dict(hold=[("return max(self.gain * (self.till - t) / (self.till - self.t0), 0.)", "return max(self.at(int(np.searchsorted(self.w.t, t))), 0.)")]),
    "ใช้กำไรคาดหลังต้นทุนของไม้เดิม": dict(system=[("x[3] + float(cost[p]); no = None", "x[3]; no = None")]),
    "ไม่สน stop ของไม้เดิม": dict(system=[("if d is None or own.gone(d[0])", "if d is None")]),
    "คิดต้นทุนขาออกไม้เดิมสองครั้ง": dict(hold=[("g - self.pay[0] - float(D.hf[x])", "g - self.pay[0] - 2 * float(D.hf[x])")]),
    "สลับไปฝั่งเดิม": dict(system=[("elif x[0] == own.side:", "elif False:")]),
    "ถือต่อแล้วไม่อัปเดต g t0 h": dict(hold=[("self.expect(t, q, h, gain); self.log[\"ch\"]", "self.log[\"ch\"]")]),
    "ยืดเวลาแต่ไม่ย้าย stop": dict(hold=[("level = s * max(s * level, s * e * (1 - s * market.CAP / PRICE))", "level = e * (1 - s * self.trade[10] / PRICE)")]),
    "สลับในแท่งเดียวกับที่ไม้เดิมเข้า": dict(system=[("own and t > own.lock", "own")]),
    "ไม่จดช่องที่ทำให้ยืด": dict(hold=[("self.expect(t, q, h, gain); self.log[\"ch\"].append(c)", "self.expect(t, q, h, gain)")]),
}


def fault():
    """เทียบกับตัวเดินทีละนาที: โค้ดถูกต้องตรงทุกไม้ โค้ดผิดต้องต่าง · สองข้อเกี่ยวกับผลต่างและกำไรที่เหลือติดลบ ใช้ค่าที่คิดมือ"""
    bad = []; base = []
    for seed in (1, 2):
        w, C, W = made(seed, "both", 2.5, years=[2015, 2016]); f = R.Fill(w); ch = []; ref = TH.walk(w, C, W, f, R.Swing(w), R.Overlap(w, C, f), 2, ch=ch); base.append((w, C, W, *ref, ch))
    def seen(system):
        for w, C, W, b, why, ch in base:
            a, miss, log = go(w, C, W, 2, system=system)
            if not TH.same([y[:7] + y[10:] for y in a], b): return "ไม้"
            if [z["ch"] for z in log] != ch: return "รายการช่อง"
            if any(miss.get(k) != why.get(k) and not (miss.get(k) == "กำไรคาดไม่ถึงเส้น" and why.get(k) in ("สองฝั่งเท่ากัน", "ไม่มีสัญญาณ")) for k in set(miss) | set(why)): return "เหตุ"
        return ""
    got = seen(None); print("โค้ดถูก:", "ตรงทุกไม้ทุกเหตุ" if not got else "ต่างที่ " + got, [len(x[3]) for x in base], "ไม้", flush=True); bad += [("โค้ดถูก", got)] if got else []
    for name, edits in WRONG.items():
        try: got = seen(twist(**edits)[0])
        except AssertionError as z: raise SystemExit(f"FAULT FAIL {name}: {z}")
        print("จับได้จาก" if got else "จับไม่ได้", got, "·", name, flush=True); bad += [] if got else [name]
    day = np.arange(4000); row = lambda i, a, b: (0, i, 1, 0., a, b); d = [row(7 * k, 1. + k % 2, 1.1 + k % 2) for k in range(40)]; z = [row(7 * k + 3, 5., 5.) for k in range(300)]; one = [row(7 * k, -.02, .09) for k in range(40)]
    def judge(M): a, b = M.versus(day, d, [], 1, .05), M.versus(day, d + z, z, 1, .05); return a == b, M.versus(day, d, d, 1, .05)["say"], M.versus(day, one, [], 1, .05)["say"]
    want = True, "บอกไม่ได้", "บอกไม่ได้"; w = flat(); C = [cell(0, [T0], [1], 60)]; en = R.enter_one(w, C, R.Fill(w), 0, 0, T0, T0 + 60, 1, 1, T0); left = lambda M: M.Held(w, "plain", en, 0, 60., 1500., T0, T0, 60., T0 + 60, 2.).left(T0 + 90)
    for name, edits, read, right in (("นับเฉพาะเงินของไม้ใหม่ ไม่หักไม้ของ B ที่หายไป", [("-np.ones(len(B))", "np.zeros(len(B))")], judge, want), ("คิดผลต่างที่ต้นทุนเดียว", [('min(z["lo"] for z in r.values()) > 0', 'r["28"]["lo"] > 0')], judge, want), ("ใช้ทุกวันเป็นองศาอิสระ", [("d = d[np.abs(d) > 1e-6]; ", "")], judge, want), ("กำไรคาดที่เหลือติดลบได้", [("return max(self.gain * (self.till - t) / (self.till - self.t0), 0.)", "return self.gain * (self.till - t) / (self.till - self.t0)")], left, 0.)):
        ok, got = read(HO) == right, read(twist(hold=edits)[1]); print("จับได้จากค่าคิดมือ" if ok and got != right else "จับไม่ได้", got, "·", name, flush=True); bad += [] if ok and got != right else [name]
    print("FAULT", "FAIL " + str(bad) if bad else f"PASS {len(WRONG) + 4} แบบ"); return not bad


def cost():
    """ข้อ 6ข: โค้ดที่ลืมต้นทุนไม้ใหม่ เทียบโค้ดถูกบนโลกเดียวกัน ต่างกันเท่าต้นทุนของไม้ที่เปิดจากการสลับพอดี"""
    w, C, W = made(5, "both", 2.5, years=[2015, 2016]); a, _, log = go(w, C, W); b, _, log2 = go(w, C, W, system=twist(**FREE)[0]); new = [k for k in range(1, len(a)) if log[k - 1]["moves"] and log[k - 1]["moves"][-1][1] == "สลับ"]; assert log == log2 and [y[:4] for y in a] == [y[:4] for y in b] and len(new) > 100
    gap = [sum(y[c] for y in b) - sum(y[c] for y in a) - sum(a[k][3] - a[k][c] for k in new) for c in (4, 5)]; print("ไม้", len(a), "จากการสลับ", len(new), "เงินต่างจากต้นทุนพอดี", gap); ok = max(map(abs, gap)) <= 1e-6; print("COST", "PASS" if ok else "FAIL"); return ok


def future():
    """ข้อ 4: เปลี่ยนราคาตั้งแต่นาที cut การเข้า ถือต่อ สลับ และเหตุก่อนหน้าต้องเหมือนเดิม · จุดตัด = 11 นาทีหลังการถือต่อ การสลับ และการไม่สลับ อย่างละ 4 จุด เพราะเฉพาะการตัดสินใจของไม้ที่ยังไม่จบเท่านั้นที่เผยการเห็นอนาคต · โค้ดผิดที่เห็นกำไรตอนจบต้องถูกจับ"""
    def view(w, z, cut): tr, miss, log = z; return [(int(w.t[y[0]]), y[2], y[6]) for y in tr if w.t[y[0]] < cut], [m for l in log for m in l["moves"] if m[0] < cut - 10], {t: r for t, r in miss.items() if t < cut - 10}
    peek = twist(hold=[("return max(self.gain * (self.till - t) / (self.till - self.t0), 0.)", "return max(self.trade[3], 0.)")])[0]; w, C, W = made(7, "both", 2.5, years=[2015]); a, p = go(w, C, W), go(w, C, W, system=peek); g = np.random.default_rng(7); kinds = [m[0] for l in a[2] for m in l["moves"] if m[1] == "ถือต่อ"], [m[0] for l in a[2] for m in l["moves"] if m[1] == "สลับ"], [t for t, r in a[1].items() if r == HO.LESS]; cuts = [int(x) + 11 for k in kinds for x in g.choice(k, 4, replace=False)]; bad, caught, n = 0, 0, 0
    for cut in cuts: b, C2, W2 = made(7, "both", 2.5, years=[2015], cut=cut); x, y = view(w, a, cut), view(b, go(b, C2, W2), cut); bad += x != y; n += len(x[0]); caught += view(w, p, cut) != view(b, go(b, C2, W2, system=peek), cut); print("จุดตัด", cut, "ไม้ก่อนหน้า", len(x[0]), "เปลี่ยน", len(x[1]), "ต่าง" if x != y else "เหมือนเดิม", flush=True)
    ok = not bad and caught and n > 300; print("FUTURE", "PASS" if ok else "FAIL", "โค้ดที่เห็นอนาคตถูกจับ", caught, "จาก", len(cuts)); return bool(ok)


def pair(seed, kind, power, lie=False):
    w, C, W = made(seed, kind, power, lie); a, _, log = go(w, C, W); b, _, _ = go(w, C, W, which="B"); r = HO.versus(w.desk.day, a, b, 6); return r, sum(m[1] == "สลับ" for l in log for m in l["moves"]), sum(m[1] == "ถือต่อ" for l in log for m in l["moves"]), len(a), len(b)


def plant(kind, n=24):
    """ข้อ 5: หาแรงจากโลกนำร่องคนละเลขสุ่มจนโอกาสเจอตามสูตรถึง 90% ตรึง แล้วทดสอบกับโลกใหม่ ต้องเจออย่างน้อย 80%"""
    q = stats.t.ppf(1 - HO.SHARE / HO.CLAIMS / 2, 300)
    for power in (.8, 1., 1.25, 1.6, 2., 2.5, 3.2, 4., 5.):
        r = [pair(9000 + s, kind, power) for s in range(6)]; m = min(np.mean([x[0][k]["total"] for x in r]) / np.mean([x[0][k]["wide"] for x in r]) * q for k in ("39", "28")); chance = float(stats.norm.sf(q - m)); print(f"นำร่อง {kind} แรง ${power} · S − B ต่อปี {np.mean([x[0]['39']['total'] for x in r]):+.0f} · สลับ {np.mean([x[1] for x in r]):.0f} ถือต่อ {np.mean([x[2] for x in r]):.0f} · โอกาสเจอตามสูตร {chance:.0%}", flush=True)
        if chance >= .9: break
    else: print("PLANT FAIL ไม่มีแรงที่ถึง 90%"); return False
    hit = 0
    for s in range(n): r = pair(100 + s, kind, power); hit += r[0]["say"] == "ช่วยจริง"; print(s, r[0]["say"], round(r[0]["39"]["total"]), flush=True)
    print("PLANT", kind, "PASS" if hit >= .8 * n else "FAIL", f"แรง ${power} เจอ {hit} จาก {n}"); return hit >= .8 * n


def lie(n=12):
    """ข้อ 7: ไม้เดิมกำไรจริง ไม้ใหม่ไม่มีแรงจริง: ผลต่างเฉลี่ยต้องติดลบชัด และไม่มีโลกใดแจ้งว่าช่วย"""
    r = [pair(300 + s, "switch", 2.5, True) for s in range(n)]; x = np.array([z[0]["39"]["total"] for z in r]); t = x.mean() / (x.std(ddof=1) / n ** .5); say = [z[0]["say"] for z in r]; print("S − B ต่อปี", x.round().tolist(), "t", round(float(t), 2), {k: say.count(k) for k in set(say)}, "สลับ", [z[1] for z in r]); ok = t < -3 and "ช่วยจริง" not in say; print("LIE", "PASS" if ok else "FAIL"); return bool(ok)


def read():
    """ตารางอ่านผล r30 §3: แถวละหนึ่งชุดเลขคิดมือ (ขอบล่างที่ $0.39, ขอบล่างก่อนต้นทุน, คำตัดสิน, ขอบบนที่ $0.28, คุ้มไหม) · โค้ดผิดที่ดูต้นทุนก่อนเข้าช้า หรือดูแรงก่อนต้นทุน ต้องถูกจับ"""
    P = R.V_; no = "บอกไม่ได้"; T = [((.2, .6, "มีกำไรจริง", .9, P.PAYS), "มีกำไรและคุ้ม"), ((.2, .6, "มีกำไรจริง", .9, P.MAYBE), "มีกำไร แต่ไม่คุ้มหรือยังบอกไม่ได้ว่าคุ้ม"), ((.2, .6, R.SAME, .9, P.PAYS), "มีกำไร แต่ใช้ยืนยันไม่ได้"), ((.2, .6, no, .9, P.MAYBE), "กำไรหายเมื่อเข้าช้า หรืออยู่แค่ชั่วโมงแรกของสัปดาห์"),
        ((-.3, .1, "ไม่มีกำไร", -.05, P.NOTPAY), "มีแรง แต่ไม่พอจ่ายต้นทุน"), ((-.5, -.1, "ไม่มีกำไร", 0., P.NOTPAY), "ไม่เห็นแรงที่พอจ่ายต้นทุน"), ((-.2, .2, no, .4, P.MAYBE), "มีแรง ยังบอกไม่ได้ว่าพอจ่ายต้นทุนไหม"), ((-.5, 0., no, .3, P.MAYBE), no)]
    miss = lambda f: [w for x, w in T if f(*x) != w]; src = inspect.getsource(R.lost); L = src.split("\n"); a, b, c = (next(k for k, l in enumerate(L) if l.strip().startswith(z)) for z in ("if all39", "if hi", "if real == SAME")); caught = []
    for x, y in ((a, len(L) - 2), (c, a)): Q = L[:]; Q[x], Q[y] = Q[y], Q[x]; g = dict(vars(R)); exec("\n".join(Q), g); caught.append(bool(miss(g["lost"])))
    day = np.repeat(np.arange(80), 2); early = np.tile([True, False], 80); tr = [(k, k, 1, g, g - .39, g - .28) for k, g in enumerate(np.where(early, 3., .5) + np.tile([.1, .1, -.1, -.1], 40))]; w = SimpleNamespace(desk=SimpleNamespace(day=day), fresh=early); sc = lambda k: R.T.tally(w.desk, np.arange(160), *(np.array(tr)[:, c] for c in (3, 4, 5)), k); s = sc(np.arange(160)); rest = sc(np.flatnonzero(~early)); q = R.crit("S", len(R.SYSTEMS), 79)
    low = [abs(R.low39(w, tr, s) - (rest["net"] - q * rest["se"])) < 1e-9 and R.low39(w, tr, s) < s["net"] - q * s["se"] - .5, R.low39(SimpleNamespace(desk=w.desk, fresh=np.arange(160) >= 40), tr, s) == -np.inf, abs(R.low39(SimpleNamespace(desk=w.desk, fresh=~early & False), tr, s) - (s["net"] - q * s["se"])) < 1e-9]; print("ขอบล่างไม่รวมชั่วโมงแรก: กำไรอยู่ในชั่วโมงแรก / เหลือ 20 วัน / ไม่มีไม้ชั่วโมงแรก", low)
    bad = miss(R.lost) + [k for k, z in enumerate(low) if not z]; print("READ", "PASS" if not bad and all(caught) else "FAIL", len(T), "แถว ผิด", bad, "โค้ดผิดถูกจับ", caught); return not bad and all(caught)


if __name__ == "__main__":
    R.limit_memory(); s = time.time(); a = sys.argv[1:]; ok = {"hand": hand, "future": future, "fault": fault, "cost": cost, "lie": lie, "plant": plant, "read": read}[a[0]](*a[1:]); print(f"{time.time() - s:.0f} วินาที"); sys.exit(0 if ok else 1)
