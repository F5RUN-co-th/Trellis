"""r29 คำตัดสินตามเป้าของวินต่อหนึ่งระบบหรือสูตร · แผน ../r29_worth_plan.md · ตัวเดียวที่ทุกจุดใช้ รวมขั้นยืนยัน
ก. กำไรจริง และ จ. เข้าเมื่อเห็นโอกาส รับคำตอบจากของเดิม (run29, goal_measure) · ข. ทุน $100 ค. สม่ำเสมอ ง. คุ้มค่าเครื่อง และสภาวะตลาด คิดที่นี่
เวลาเป็นนาทีนับจาก 1970 · เงินเป็นดอลลาร์ต่อไม้ 0.01 lot · usage: worth.py --selftest"""
import math, os, sys
from datetime import datetime, timedelta
from types import SimpleNamespace
import numpy as np
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "Scripts")]
import goal_measure as G, trades as T
from market import DAY
CASH, LEV = G.START, G.LEV
COST, SHOW, WIN_COST = 15., (5., 10., 15., 25.), None                          # COST = MQL5 VPS รายเดือน (แผน §4.4) ใช้กับคำว่า "ถึงเป้าครบ" เท่านั้น · WIN_COST = ค่าเครื่องจริงต่อเดือนที่วินให้ (ยังไม่ให้)
REAL, ZERO = "มีกำไรจริง", datetime(1970, 1, 1)
STEADY, MIDDLE, UNSTEADY = "สม่ำเสมอ", "ก้ำกึ่ง", "ไม่สม่ำเสมอ"
PAYS, NOTPAY, MAYBE = "คุ้ม", "ไม่คุ้ม", "ยังบอกไม่ได้ว่าคุ้ม"
PLUS, MINUS, LOSES, DARK = "กำไรเฉลี่ยเป็นบวก", "เฉลี่ยติดลบ", "ขาดทุนในสภาวะนี้", "ยังไม่รู้"
VOL, TREND = ("ผันผวนต่ำ", "ผันผวนกลาง", "ผันผวนสูง"), ("ขาลง", "ออกข้าง", "ขาขึ้น"); BACK, EDGE, FEW = 60, .5, 30
UNSEEN, UNSURE = "ยังไม่ได้ตรวจ", "บอกไม่ได้"                                    # UNSEEN = คำตอบเรื่องไม้ที่ข้ามของสูตรเดี่ยว (แผน §11.2)
FULL, PART = "ถึงเป้าครบในปีที่ทดสอบ ยังไม่ได้ตรวจตลาดต่างยุค", "ผ่านทุกข้อที่วัดได้ ยังไม่รู้ในสภาวะ "
ALONE = "ผลเฉพาะราคาทองนี้ ไม่ใช่คำตัดสิน (คำตัดสินดูครบสามราคาใน report.md) · "            # final ที่ไม่ได้รับราคาอื่น ห้ามพิมพ์คำว่าวินเลือกได้หรือถึงเป้าครบ
SPOT = {"ฐาน": "ทองปัจจุบัน", "ต่ำ25": "ทอง −25%", "สูง25": "ทอง +25%"}; NONE = "ยังไม่มีผล"


def stamp(d): return (d - ZERO) / timedelta(minutes=1)
def later(d, years): return d.replace(year=d.year + years)
def months(a, b): return [d for y in range(a.year, b.year + 1) for m in range(1, 13) for d in [datetime(y, m, 1)] if a <= d < b]
def span(a, b): return (b.year - a.year) + (b.month - a.month) / 12


# ---------- ข. ทุน $100 ----------
def walk(entry, exit, pnl, need, starts):
    """เริ่ม $100 ใหม่ที่ทุกจุดใน starts นับเฉพาะไม้ที่เข้าตั้งแต่จุดเริ่ม · need = แย่สุดของไม้ + margin · ตรวจทุกครั้งที่เข้าและปิดไม้ (นาทีเดียวกัน ปิดก่อนเข้า)
    → ต่อจุดเริ่ม: นาทีที่ทุนไม่พอ (nan = ไม่เคย), นาทีที่หมดจากไม้ที่ปิดแล้ว, เงินต่ำสุดจากไม้ที่ปิดแล้ว, เงินต่ำสุดแบบเผื่อ stop · สองค่าหลังหยุดที่จุดที่ทุนไม่พอ"""
    entry, exit, pnl, need = (np.asarray(v, float) for v in (entry, exit, pnl, need)); assert (exit > entry).all() and (need >= 0).all()
    o = np.argsort(entry, kind="stable"); entry, exit, pnl, need = entry[o], exit[o], pnl[o], need[o]; x = np.argsort(exit, kind="stable"); at = np.unique(np.r_[entry, exit]); add = lambda v: np.r_[0., np.cumsum(v)]
    shut = np.searchsorted(exit[x], at, "right"); closed = add(pnl[x])[shut]; held = add(need)[np.searchsorted(entry, at, "right")] - add(need[x])[shut]; out = []
    for s in starts:
        k = np.searchsorted(at, s); u = at[k:]; cash = CASH + closed[k:] - add(pnl[x])[np.searchsorted(exit[x], s)]; hold = held[k:].copy()
        for j in np.flatnonzero((entry < s) & (exit >= s)): cash -= pnl[j] * (u >= exit[j]); hold -= need[j] * (u < exit[j])
        low = cash - hold; dead, broke = np.flatnonzero(low <= 1e-9), np.flatnonzero(cash <= 1e-9); e = dead[0] + 1 if len(dead) else len(u)
        out.append((u[dead[0]] if len(dead) else np.nan, u[broke[0]] if len(broke) else np.nan, cash[:e].min(initial=CASH), low[:e].min(initial=CASH)))
    return np.array(out, float).reshape(-1, 4)


def survive(entry, exit, pnl, need, a, b):
    """จุดเริ่มทุกต้นเดือนของ [a, b) · ตัวหารนับเฉพาะจุดที่มีเวลาเดินครบ · short นับทุกจุดที่ทุนเคยไม่พอ รวมจุดที่เดินไม่ครบ"""
    S = months(a, b); W = walk(entry, exit, pnl, need, [stamp(s) for s in S]); dead = np.isfinite(W[:, 0]); seen = np.zeros(len(S), bool); out = {}
    for y in (1, 5): ok = np.array([later(s, y) <= b for s in S]); hit = ok & dead & (np.nan_to_num(W[:, 0]) < [stamp(later(s, y)) for s in S]); seen |= hit; out[f"y{y}"] = [int(hit.sum()), int(ok.sum())]
    return dict(out, starts=len(S), short=int(dead.sum()), broke=int(np.isfinite(W[:, 1]).sum()), other=[[S[i].strftime("%Y-%m"), (ZERO + timedelta(minutes=float(W[i, 0]))).strftime("%Y-%m")] for i in np.flatnonzero(dead & ~seen)], low_closed=float(W[:, 2].min()), low_stop=float(W[:, 3].min()))


# ---------- ค. สม่ำเสมอ ----------
def yearly(exit, pnl, a, b):
    """→ ({ปี: กำไร}, ปีที่ช่วงทดสอบครอบเต็มปี) · กำไรนับในปีที่ปิดไม้"""
    y = np.array([(ZERO + timedelta(minutes=float(m))).year for m in exit], int); pnl = np.asarray(pnl, float); by = {k: float(pnl[y == k].sum()) for k in range(a.year, b.year + 1) if datetime(k, 1, 1) < b}
    return by, [k for k in by if a <= datetime(k, 1, 1) and datetime(k + 1, 1, 1) <= b]


def steady(by, full):
    n = len(full)
    if not n: return UNSTEADY
    good, rest = sum(by[y] > 0 for y in full), sum(by.values()) - max(by[y] for y in full)
    return UNSTEADY if 3 * good < 2 * n or rest <= 0 else STEADY if good >= -(-4 * n // 5) else MIDDLE


# ---------- ง. รายได้ ----------
def income(n, each, a, b): return 0. if not n else float(each) * n / span(a, b)
def pays(n, lo, hi, month): return NOTPAY if not n or hi <= 12 * month else PAYS if lo > 12 * month else MAYBE


# ---------- สภาวะตลาด ----------
class Tags:
    """สภาวะที่รู้ก่อนเข้า · ผันผวน = market.vol ของแท่งก่อนเข้า จุดแบ่งสามส่วนตรึงจากปี 2012–2014 · แนวโน้ม = การเปลี่ยนราคาปิด 60 วันที่จบก่อนวันนั้น ÷ (ความแกว่งรายวัน × √60) · −1 = ข้อมูลก่อนหน้าไม่พอ"""
    def __init__(self, w):
        t, self.t, self.v, self.day, self.days = w.t, w.t, w.desk.v, w.desk.day, w.desk.days; k = (t >= stamp(datetime(2012, 1, 1))) & (t < stamp(datetime(2015, 1, 1))) & np.isfinite(self.v); assert k.any(), "ไม่มีแท่งปี 2012–2014 ให้ตั้งจุดแบ่งความผันผวน"
        self.cut = np.quantile(self.v[k], (1 / 3, 2 / 3)); c = np.log(w.P[3][np.searchsorted(self.day, self.days, "right") - 1]); r = np.diff(c); z = np.full(len(c), np.nan)
        for d in range(BACK + 1, len(c)): z[d] = (c[d - 1] - c[d - 1 - BACK]) / (r[d - 1 - BACK:d - 1].std(ddof=1) * BACK ** .5)
        self.z = z
    def at(self, i):
        i = np.asarray(i, int); v, z = self.v[i], self.z[np.searchsorted(self.days, self.day[i])]; return np.where(np.isfinite(v), np.searchsorted(self.cut, v), -1), np.where(np.isfinite(z), np.where(z > EDGE, 2, np.where(z < -EDGE, 0, 1)), -1)
    def weeks(self, a, b):
        """สภาวะที่แท่งแรกของแต่ละสัปดาห์ เรียงตรงกับ goal_measure.weeks"""
        i = np.searchsorted(self.t, [stamp(G.monday(a) + k * G.WEEK) for k in range(G.nweeks(a, b))]); return self.at(np.minimum(i, len(self.t) - 1))


def band(day, gross, net, low, k):
    """กำไรต่อไม้ของไม้กลุ่ม k พร้อมสองขอบ 95% (ล่างที่ $0.39 บนที่ $0.28) ความคลาดเป็นกลุ่มรายวันแบบเดียวกับข้อ ก"""
    s = T.tally(SimpleNamespace(day=day), np.arange(len(day)), gross, net, low, k); q = stats.t.ppf(.975, max(s["days"] - 1, 1)) if s["days"] >= FEW else np.nan; e = np.cumsum(net[k]); fall = float((np.maximum.accumulate(np.maximum(e, 0)) - e).max(initial=0))
    r = dict(n=int(s["n"]), days=int(s["days"]), net=float(s["net"]), lo=float(s["net"] - q * s["se"]), hi=float(s["low"] + q * s["se"]), fall=fall); r["said"] = DARK if r["days"] < FEW else LOSES if r["hi"] <= 0 else MINUS if r["net"] <= 0 else PLUS; return r


def stay(pnl, low, k, n=2000):
    """โอกาสทุนหมดใน 1 ปีถ้าสภาวะนั้นอยู่ต่อเนื่อง: สุ่มเฉพาะสัปดาห์ของสภาวะนั้น · น้อยกว่า 52 สัปดาห์ = ไม่แสดง"""
    if k.sum() < 52: return None
    g = np.random.default_rng(G.SEED); p, l = pnl[k], low[k]; return float(max(G.paths(p, l, G.draw(g, len(p), 52, n, x))[0].mean() for x in G.BLK))


# ---------- รวม ----------
def assess(tr, gross, low, day, tag, wtag, real, lo39, hi28, chance, m, a, b, more=True, late=None, skip=UNSEEN, miss=None):
    """ทุกคำตอบของหนึ่งระบบ · tr = ไม้แบบ goal_measure ที่ $0.39 เรียงตามเวลาเข้า · gross low = กำไรก่อนต้นทุนและที่ $0.28 ของไม้เดียวกัน · day = วันที่ใช้จัดกลุ่มความคลาด · tag wtag = สภาวะ (ผันผวน, แนวโน้ม) ต่อไม้และต่อสัปดาห์
    real chance = คำตอบข้อ ก และไม้ในโอกาส (goal_measure.v3) จากของเดิม · skip = ไม้ที่ข้ามมีกำไรไหม (run29.passed) miss = จำนวนไม้ที่ข้าม สองขอบ และขนาดที่จับได้ · late = กำไรเฉลี่ยที่ $0.39 เมื่อเข้าช้า 1 นาที · m = goal_measure.measure · more = รวมรายงานประกอบ"""
    n = len(tr); col = lambda f: np.array([f(t) for t in tr], float); entry, exit, net = col(lambda t: stamp(t["entry"])), col(lambda t: stamp(t["exit"])), col(lambda t: t["pnl"]); assert len(gross) == len(low) == len(day) == n and (np.diff(entry) >= 0).all()
    need = col(lambda t: t["worst"] + t["price"] / LEV * t["lot"] / .01); by, full = yearly(exit, net, a, b); each = float(net.mean()) if n else 0.; I = [income(n, v, a, b) for v in (lo39, each, hi28)]; group = {}
    for names, g in ((VOL, tag[0]), (TREND, tag[1])):
        for j, name in enumerate(names): group[name] = band(day, gross, net, low, np.flatnonzero(np.asarray(g) == j))
    lost = int(((np.asarray(tag[0]) < 0) | (np.asarray(tag[1]) < 0)).sum()) if n else 0; r = dict(n=n, real=real, chance=chance, skip=skip, miss=miss, late=late, days=len(np.unique(day)), week=n / ((b - a).days / 7), years_=span(a, b), cost=float((gross - net).mean()) if n else None, gold=float(tr[0]["price"]) if n else None, **survive(entry, exit, net, need, a, b), years=by, full=full, steady=steady(by, full), income=I, each=each, group=group, untagged=lost, ruin={h: [m[w]["ruin"], m[w]["upper"]] if m else [0., 0.] if not n else None for h, w in (("1", 52), ("5", 260))})
    if more: r["more"] = extra(tr, net, gross, a, b, m, by, day, low, wtag, group)
    return r


def extra(tr, net, gross, a, b, m, by, day, low, wtag, group):
    """รายงานประกอบ ไม่ใช้ตัดสิน"""
    if not tr: return {}
    pnl, dip = G.weeks(tr, a, b); g = np.random.default_rng(G.SEED); held = [(t["exit"] - t["entry"]).total_seconds() / 60 for t in tr]; paid = float((gross - net).mean()); key = np.array([t["exit"].year * 12 + t["exit"].month - 1 for t in tr]); mo = np.bincount(key - (a.year * 12 + a.month - 1), net, len(months(a, b))); e = np.cumsum(net); top = np.sort(net)[::-1][:max(1, math.ceil(.05 * len(net)))].sum(); peak, since, under = 0., stamp(a), 0.
    for t, v in [*zip((stamp(t["exit"]) for t in tr), e), (stamp(b), np.inf)]:
        under = max(under, t - since)
        if v >= peak: peak, since = v, t
    for names, k in ((VOL, wtag[0]), (TREND, wtag[1])):
        for j, name in enumerate(names): group[name]["stay"] = stay(pnl, dip, np.asarray(k) == j)
    fee = {f"{c:g}": [float(max(G.paths(pnl - c * 12 / 52, dip - c * 12 / 52, G.draw(g, len(pnl), h, 2000, x))[0].mean() for x in G.BLK)) for h in (52, 260)] for c in SHOW}
    Y = np.array([t["entry"].year for t in tr]); return dict(fee=fee, grow=m["grow"] if m and "grow" in m else None, cost=paid, ratio=float(net.mean()) / paid if paid else None, hold=float(np.median(held)), week=len(tr) / len(pnl), good_months=float((mo > 0).mean()), worst_month=float(mo.min()), under_days=under / DAY, top=float(top / net.sum()) if net.sum() > 0 else None, each_year={int(y): band(day, gross, net, low, np.flatnonzero(Y == y)) for y in np.unique(Y)})


def spot(n): return SPOT.get(n, n)                                                 # ชื่อราคาที่วินอ่าน · ชื่อโฟลเดอร์คงเดิม


def need(at, v, *K):
    gone = [k for k in K if v.get(k) is None or v[k] == "" or v[k] != v[k]]
    if gone: raise SystemExit(f"STOP {at}ไม่มีข้อมูล {', '.join(gone)} จึงตัดสินไม่ได้")


def other(name, v):
    """กติกาของราคาทองอื่น ต่อตัวที่มีกำไรจริงที่ราคาฐาน ตามลำดับในแผน §11.2 · v = บันทึกของ assess หรือ dict(n, days) เมื่อราคานั้นไม่มีไม้ หรือ None เมื่อยังไม่มีผล → (เหตุที่เลือกไม่ได้, เหตุที่ยังไม่ครบ) · ข้อมูลขาด = หยุด"""
    at = f"ที่ราคา{spot(name)} "
    if v is None: return [at + NONE], []
    need(at, v, "n", "days")
    if v["days"] < FEW: return [at + f"มีไม้น้อยกว่า {FEW} วัน ({v['n']} ไม้)"], []
    need(at, v, "each", "late", "real", "chance", "skip"); sure = v["real"] == REAL
    return [at + x for bad, x in ((v["each"] <= 0, f"กำไรเฉลี่ย ${v['each']:+.2f}"), (v["late"] <= 0, f"กำไรเฉลี่ยเมื่อเข้าช้า 1 นาที ${v['late']:+.2f}"), (not sure and not v["real"].startswith(UNSURE), v["real"]), (v["chance"] == G.NO, "ไม้ในโอกาสไม่ผ่าน"), (v["skip"] == G.NO, "ข้ามโอกาสที่มีกำไรจริง")) if bad], \
        [at + x for bad, x in ((not sure, "ยังพิสูจน์กำไรไม่ได้"), (v["chance"] != G.YES, f"ไม้ในโอกาส: {v['chance']}"), (v["skip"] != G.YES, f"ไม้ที่ข้าม: {v['skip']}")) if bad]


def final(r, others=None, cost=None):
    """สองคำตอบสุดท้าย (แผน §4.3 และ §11.2) · r = บันทึกที่ราคาฐาน · others = {ราคาอื่น: บันทึก} · วินเลือกได้ = กำไรจริงที่ฐาน ไม้ในโอกาสผ่าน ไม่พบว่าข้ามไม้มีกำไร มีไม้ ผ่านกติกาของราคาอื่น และไม่ "ไม่คุ้ม" ที่ค่าเครื่องจริงซึ่งวินให้
    ถึงเป้าครบ = ต้องมีคำตอบว่าผ่านทุกข้อ "บอกไม่ได้" และ "ยังไม่ได้ตรวจ" ไม่นับว่าผ่าน · flip = เหตุที่เลือกไม่ได้เพราะราคาทองอื่น · lack = ทุกข้อที่ขาด
    ไม่ส่ง others = ดูราคาเดียว: ข้อความขึ้นต้นด้วย ALONE และไม่มีคำตัดสิน ผู้เรียกใหม่จึงพิมพ์คำตัดสินผิดไม่ได้ · มีกำไรจริงที่ฐานแต่ค่าใดว่าง = หยุด"""
    if r["real"] == REAL: need("ที่ราคานี้ ", r, "n", "each", "late", "chance", "skip")
    cost = WIN_COST if cost is None else cost; at = COST if cost is None else cost; word = pays(r["n"], r["income"][0], r["income"][2], at); stop = []
    if not r["n"]: stop.append("ไม่มีไม้")
    if r["real"] != REAL: stop.append(f"กำไร: {r['real']}")
    if r["chance"] != G.YES: stop.append(f"เข้าเมื่อเห็นโอกาส: {r['chance']}")
    if r["skip"] == G.NO: stop.append("ข้ามโอกาสที่มีกำไรจริง")
    far = [other(n, v) for n, v in (others or {}).items()] if r["real"] == REAL else []; flip = [x for a, _ in far for x in a]; stop += flip
    if cost is not None and word == NOTPAY: stop.append(f"ไม่คุ้มที่ค่าเครื่องจริง ${cost:g} ต่อเดือน")
    lack = stop + ([f"ไม้ที่ข้าม: {r['skip']}"] if r["skip"] not in (G.YES, G.NO) else []) + [x for _, b in far for x in b] + ([f"ทุน $100 เคยไม่พอ {r['short']} จาก {r['starts']} จุดเริ่ม"] if r["short"] else []) + [f"{k}: {v['said']}" for k, v in r["group"].items() if v["said"] in (LOSES, MINUS)] + ([r["steady"]] if r["steady"] != STEADY else []) + ([f"{word} (${at:g} ต่อเดือน)"] if word != PAYS else [])
    dark = [k for k, v in r["group"].items() if v["said"] == DARK] + ([f"ไม้ {r['untagged']} ไม้ที่ไม่มีข้อมูลก่อนหน้า"] if r["untagged"] else []); pick = not stop
    said = PART + " ".join(dark) if not lack and dark else ("ผ่านทุกข้อ" if others is None else FULL) if not lack else ("ขาด: " if others is None else "วินเลือกได้ แต่ยังขาด: " if pick else "ยังเลือกไม่ได้: ") + " · ".join(lack)
    return dict(pick=pick, full=not lack and not dark, flip=flip, lack=lack + ["ยังไม่รู้ในสภาวะ " + x for x in dark], said=(ALONE if others is None else "") + said)


def label(flip): return "" if not flip else " · **ตกที่ราคาทองอื่น**" if any(not x.endswith(NONE) for x in flip) else " · **ยังไม่มีผลครบสามราคา**"          # ป้ายของระบบและสูตร


def alive(r, cost=COST):
    """คำตอบข้อ ข คู่กับ ง"""
    money = pays(r["n"], r["income"][0], r["income"][2], cost); return f"ทุนเคยไม่พอ และ{money}" if r["short"] else f"รอด แต่{money}" if money != PAYS else "รอด และคุ้ม"


def missed(r):
    """ข้อความเรื่องไม้ที่ข้าม (แผน §11.3)"""
    m, s = r.get("miss") or {}, r["skip"]
    if s == UNSEEN: return "ยังไม่ได้ตรวจกำไรของไม้ที่ข้าม"
    if s == G.NO: return "ข้ามโอกาสที่มีกำไรจริง"
    if s == G.YES: return f"ไม้ที่ข้ามไม่มีกำไรจริง ({m['n']} ไม้)" if m.get("n") else "ไม่มีไม้ที่ข้าม"
    if s != G.UNK: return f"ไม้ที่ข้าม: {s}"
    if not all(np.isfinite(m.get(k, np.nan)) for k in ("lo", "hi", "find")): return f"ยังบอกไม่ได้ว่าไม้ที่ข้ามมีกำไรไหม: ข้าม {m.get('n', 0)} ไม้ · คิดขอบไม่ได้ เพราะไม่ถึง {FEW} วัน"
    return f"ยังบอกไม่ได้ว่าไม้ที่ข้ามมีกำไรไหม: ข้าม {m['n']} ไม้ · กำไรต่อไม้หลังต้นทุนอยู่ระหว่าง ${m['lo']:+.2f} ($0.39) ถึง ${m['hi']:+.2f} ($0.28) · ถ้าเทรดแยก สูงสุดราว ${m['hi'] * m['n'] / r['years_']:,.0f} ต่อปี ไม่ใช่เงินที่ระบบจะได้เพิ่ม · กำไรที่ข้ามต้องถึง ${m['find']:.2f} ต่อไม้จึงจะจับได้ 80%"


def golds(r, others):
    """ผลที่ราคาทองทุกค่า และราคาทองที่กำไรเฉลี่ยหมด (รายงาน ไม่ใช้ตัดสิน)"""
    def one(n, v):
        n = spot(n)
        if v is None: return f"ราคา{n}: {NONE}"
        if not v["n"] or "each" not in v: return f"ราคา{n}: {v['n']} ไม้"
        late = "ไม่รู้" if v["late"] is None or v["late"] != v["late"] else f"${v['late']:+.2f}"; return f"ราคา{n}: กำไรเฉลี่ย ${v['each']:+.2f} (เข้าช้า {late}){' ยังพิสูจน์ไม่ได้' if v['each'] > 0 and v['real'].startswith(UNSURE) else ''} · {v['week']:.1f} ไม้ต่อสัปดาห์ · ${v['income'][1]:+,.0f} ต่อปี · {v['real']} · ไม้ในโอกาส {v['chance']} · ไม้ที่ข้าม {v['skip']}"
    end = f" · กำไรเฉลี่ยหมดเมื่อทองราว ${r['gold'] * r['cost'] / (r['each'] + r['cost']):,.0f} (คิดจากไม้ชุดเดิม)" if r["n"] and r["each"] > 0 else ""; return " | ".join(one(n, v) for n, v in {"ฐาน": r, **others}.items()) + end


def first_line(r, others=None, cost=None):
    """บรรทัดแรก ตอบเป้าทีละคำ"""
    p = lambda h: "ไม่ได้คิด" if r["ruin"][h] is None else f"{r['ruin'][h][0]:.1%} (ขอบบน {r['ruin'][h][1]:.1%})"; bad = [f"{k} {v['said']}" for k, v in r["group"].items() if v["said"] != PLUS]; lo, mid, hi = r["income"]; at = COST if cost is None else cost; f = final(r, others, cost); s = lambda v: f"${v:+,.0f}" if np.isfinite(v) else "ไม่รู้"
    fund = f"ทุน $100 เคยไม่พอเมื่อเผื่อ stop {r['short']} จาก {r['starts']} จุดเริ่ม (ในนั้นหมดจริงจากไม้ที่ปิดแล้ว {r['broke']})" if r["short"] else f"ทุน $100 ไม่เคยหมดบนทองช่วงนี้ {r['starts']} จุดเริ่ม"
    return f"**{f['said']}** · {fund} · โอกาสทุนหมด 1 ปี {p('1')} 5 ปี {p('5')} · สภาวะ: {' , '.join(bad) or 'กำไรเฉลี่ยเป็นบวกทั้งหกกลุ่ม'} · {r['steady']} · รายได้ต่อปี {s(mid)} (ขอบล่าง {s(lo)} ขอบบน {s(hi)}) · {alive(r, at)} ที่ ${at:g} ต่อเดือน · เข้าเมื่อเห็นโอกาส: {r['chance']} · {missed(r)}" + (f" · {golds(r, others)}" if others else "")


def story(r, others=None, cost=None):
    """→ บรรทัดรายงานเต็มของหนึ่งระบบ"""
    q = lambda v, f="{:+.2f}": "ไม่รู้" if v is None or not np.isfinite(v) else f.format(v); lo, mid, hi = r["income"]; L = [first_line(r, others, cost), f"หมดภายใน 1 ปี {r['y1'][0]} จาก {r['y1'][1]} · ภายใน 5 ปี {r['y5'][0]} จาก {r['y5'][1]} · จุดที่หมดนอกสองชุดนี้ (เริ่ม→หมด) {' '.join('→'.join(x) for x in r['other']) or 'ไม่มี'} · เงินต่ำสุด ${r['low_closed']:.0f} จากไม้ที่ปิดแล้ว ${r['low_stop']:.0f} แบบเผื่อ stop"]
    L.append("กำไรรายปี " + " ".join(f"{y}:{v:+.0f}{'' if y in r['full'] else '(ไม่เต็มปี)'}" for y, v in r["years"].items())); L.append(f"ต่อปี = {q(mid, '{:+.0f}')}% ของทุน $100 ก่อนค่าเครื่อง · จ่ายค่าเครื่องไหวสูงสุดเดือนละ ${max(0, mid / 12):.0f} (ขอบล่าง ${max(0, lo / 12) if np.isfinite(lo) else 0:.0f}) · " + " · ".join(f"${c:g}: {pays(r['n'], lo, hi, c)} เหลือ {mid - 12 * c:+.0f} ต่อปี" for c in SHOW))
    L += [f"{k}: {v['said']} · ไม้ {v['n']} · {q(v['net'])} [{q(v['lo'])}, {q(v['hi'])}] ต่อไม้ · ทุนลดมากสุด ${v['fall']:.0f} · โอกาสทุนหมด 1 ปีถ้าอยู่ต่อเนื่อง {'ไม่แสดง (ไม่ถึง 52 สัปดาห์)' if v.get('stay') is None else format(v['stay'], '.1%')}" for k, v in r["group"].items()]; x = r.get("more")
    if x: L += ["รายปี (ต่อไม้) " + " ".join(f"{y}:{v['said'] if v['said'] == DARK else q(v['net']) + '[' + q(v['lo']) + ',' + q(v['hi']) + ']'}" for y, v in x["each_year"].items()), f"รายงานประกอบ: สุทธิ {q(r['each'])} ต้นทุน {q(x['cost'])} ต่อไม้ อัตราส่วน {q(x['ratio'])} · ถือกลาง {x['hold']:.0f} นาที · {x['week']:.1f} ไม้ต่อสัปดาห์ · เดือนกำไร {x['good_months']:.0%} เดือนแย่สุด ${x['worst_month']:+.0f} · ไม่กลับจุดสูงเดิมนานสุด {x['under_days']:.0f} วัน · กำไรจากไม้ดีสุด 5% {q(x['top'], '{:.0%}')} ของกำไรรวม · หักค่าเครื่องจากทุน โอกาสหมด 1/5 ปี " + " ".join(f"${c}: {v[0]:.0%}/{v[1]:.0%}" for c, v in x["fee"].items()) + ("" if not x["grow"] else f" · เพิ่ม lot ตามทุน 5 ปี: ทุนหมด {x['grow'][0]:.0%} ทุนกลาง ${x['grow'][1]:.0f} แย่สุด 5% ${x['grow'][2]:.0f}")]
    return L


# ---------- ไม้ที่คิดเลขมือได้ ----------
def checks(M):
    """→ รายชื่อการตรวจที่ไม่ผ่านของโมดูล M · ทุกคำตอบคิดด้วยมือ ไม่ได้มาจากโค้ด"""
    bad = []; ok = lambda n, c: None if c else bad.append(n); D = datetime
    def T_(d, h, pnl, worst, price=2000., cost=.39): return dict(entry=d, exit=d + timedelta(hours=h), side=1, pnl=pnl, worst=worst, cost=cost, stop=max(worst - cost, .01), price=price, lot=.01)
    def run(tr, a, b, real=REAL, chance=G.YES, lo=1., hi=2., tag=None, day=None, skip=G.YES): n = len(tr); net = np.array([t["pnl"] for t in tr]); return M.assess(tr, net + .39, net + .11, np.arange(n) if day is None else day, tag or (np.arange(n) % 3, np.arange(n) // 3 % 3), (np.zeros(0), np.zeros(0)), real, lo, hi, chance, None, a, b, more=False, late=1., skip=skip)
    A, B = D(2015, 1, 1), D(2017, 1, 1)
    r = run([T_(D(2015, 3, 10), 1, -40, 40), T_(D(2015, 6, 10), 1, 5, 59.5)], A, B); ok("margin อย่างเดียว", r["short"] == 3 and r["broke"] == 0 and r["low_stop"] == -.5 and r["low_closed"] == 60)                         # 60 − 59.5 − 1 = −0.5 · เริ่ม ม.ค.–มี.ค.
    r = run([T_(D(2015, 3, 10), 1, -40, 40), T_(D(2015, 6, 10), 1, 5, 70)], A, B); ok("เงินลอยอย่างเดียว", r["short"] == 3 and r["broke"] == 0 and r["low_stop"] == -11 and r["y1"] == [3, 13] and r["y5"] == [0, 0])
    r = run([T_(D(2015, 3, 10), 1, -99, 99.5), T_(D(2015, 6, 10), 1, 500, 5)], A, B); ok("หมดแล้วกำไรกลับ", r["short"] == 3 and r["low_closed"] == 100 and r["low_stop"] == -.5 and r["years"] == {2015: 401., 2016: 0.})
    r = run([T_(D(2015, 3, 31, 23), 5, -98, 98), T_(D(2015, 4, 2), 1, -50, 50)], A, B); ok("ไม้ค้างข้ามต้นเดือน", r["short"] == 3 and r["broke"] == 3 and r["low_closed"] == 2 and r["low_stop"] == -49)                    # เหลือ 2 ต้องเผื่อ 51 = ไม่พอ หยุดที่ 2 · เริ่ม เม.ย. ไม่รับไม้ที่ค้าง จึงเหลือ 50
    r = run([T_(D(2015, 3, 10, 0), 5, -30, 60), T_(D(2015, 3, 10, 1), 1, 1, 39)], A, B); ok("ไม้ซ้อนกันรวมทุกไม้", r["short"] == 3 and r["low_stop"] == -1)                                                      # 100 − 61 − 40 = −1
    r = run([T_(D(2016, 11, 10), 1, -99.5, 99.5)], A, B); ok("หมดหลังเดือนที่ 12 และจุดที่เดินไม่ครบ", r["short"] == 23 and r["starts"] == 24 and r["y1"] == [2, 13] and r["other"][0] == ["2015-01", "2016-11"] and len(r["other"]) == 21)       # ครบปี: เริ่ม ธ.ค. 2015 และ ม.ค. 2016
    f = M.final(run([T_(D(2015, 1, 5) + timedelta(days=k), 1, 2., 3.) for k in range(700)] + [T_(D(2016, 12, 20), 1, -1600, 1600)] * 1, A, B, 1)); ok("ทุนเคยหมดห้ามถึงเป้าครบ", not f["full"] and "เคยไม่พอ" in f["said"])
    y = lambda *v: M.steady(dict(zip(range(2015, 2030), v)), list(range(2015, 2015 + len(v)))); ok("สม่ำเสมอ", [y(1, 1, 1, 1, 1, -1), y(1, 1, 1, 1, -1, -1), y(1, 1, 1, -1, -1, 9), y(1, 1, 1, 0, 0, 0), y(9, -1, 1, 1, 1, -3), y(9, -1, -1, 1, 1, -3)] == [STEADY, MIDDLE, MIDDLE, UNSTEADY, UNSTEADY, UNSTEADY])
    ok("ปีไม่มีไม้ไม่ใช่ปีกำไร", y(1, 1, 1, 1, 0, 0) == MIDDLE); ok("ตัดปีดีสุด", y(9, 1, 1, 1, 1, -5) == UNSTEADY and y(3, 3, 3, 3, 3, -9) == STEADY)
    r = run([T_(D(2003, 9, 1), 1, 50, 3)] + [T_(D(k, 5, 1), 1, 1 if k < 2010 else -1, 3) for k in range(2004, 2011)], D(2003, 8, 1), D(2011, 1, 1)); ok("ปีไม่เต็ม", r["full"] == list(range(2004, 2011)) and r["steady"] == STEADY and r["years"][2003] == 50 and abs(r["income"][0] - 8 / (7 + 5 / 12)) < 1e-9 and r["starts"] == 89)
    few = [T_(D(2015, 1, 5) + timedelta(days=k), 1, 2., 3.) for k in range(100)]; r = run(few, A, B, lo=1.5, hi=2.5); ok("รายได้ต่อปี", r["income"] == [75., 100., 125.]); w = lambda n, lo, hi, c: M.pays(n, lo, hi, c); ok("คุ้ม", [w(5, 181, 400, 15), w(5, 180, 400, 15), w(5, 50, 180, 15), w(5, 50, 181, 15), w(0, 0, 0, 5)] == [PAYS, MAYBE, NOTPAY, MAYBE, NOTPAY])
    r = run([], A, B, real="ไม่มีระบบรวม (ไม่มีไม้)", chance="ไม่มีไม้", lo=np.nan, hi=np.nan); ok("ไม่มีไม้", M.alive(r) == "รอด แต่ไม่คุ้ม" and r["short"] == 0 and r["income"] == [0., 0., 0.] and not M.final(r)["pick"] and len(M.story(r)) > 8)
    g = np.array([1., -1.] * 40); d = np.arange(80); z = lambda net, k=80: M.band(d, net[:k] + .39, net[:k], net[:k] + .11, np.arange(k))["said"]; e = 80 ** .5 * 1.990 / 79 ** .5 / 80 ** .5                            # ครึ่งช่วง = 1.990 ÷ √79 = 0.2239
    ok("สี่คำตอบของสภาวะ", [z(g + .1), z(g - .05), z(g - .30), z(g + 3, 29)] == [PLUS, MINUS, MINUS, DARK] and z(g - .36) == LOSES); ok("ขอบของสภาวะ", abs(M.band(d, g + .39, g, g + .11, d)["hi"] - .11 - e) < 1e-3 and abs(M.band(d, g + .39, g, g + .11, d)["lo"] + e) < 1e-3)
    tr = [T_(D(2015, 1, 5) + timedelta(hours=8 * k), 1, 2., 3.) for k in range(1800)]; day = np.arange(1800) // 3; tag = np.arange(1800) // 3 % 3, np.arange(1800) // 9 % 3; r = run(tr, A, B, tag=tag, day=day); ok("ถึงเป้าครบ", M.final(r, {}) == dict(pick=True, full=True, flip=[], lack=[], said=FULL) and M.first_line(r, {}).startswith(f"**{FULL}**") and "ต่างยุค" in FULL); ok("ผลราคาเดียวไม่มีคำตัดสิน", all(z.startswith(M.ALONE) and not any(x in z for x in (FULL, "วินเลือกได้", "ยังเลือกไม่ได้")) for z in (M.final(v)["said"] for v in (r, dict(r, chance=G.NO), dict(r, steady=MIDDLE)))))
    def halt(**k):
        try: M.final(dict(r, **k)); return False
        except SystemExit as e: return "ไม่มีข้อมูล" in str(e)
    ok("ค่าว่างที่ราคาฐานต้องหยุด", all(halt(**k) for k in (dict(late=None), dict(late=np.nan), dict(skip=None), dict(chance="")))); ok("ป้าย", [M.label(M.final(r, z)["flip"]) for z in ({}, {"ต่ำ25": None}, {"ต่ำ25": None, "สูง25": dict(r, each=-.1)})] == ["", " · **ยังไม่มีผลครบสามราคา**", " · **ตกที่ราคาทองอื่น**"])
    ok("ตกที่ราคาทองอื่น", not M.final(r, {"ต่ำ25": dict(r, each=-.1)})["pick"] and M.final(r, {"ต่ำ25": r, "สูง25": r})["full"]); z = dict(n=9, lo=-.2, hi=.1, find=.3); ok("ข้อความไม้ที่ข้าม", "สูงสุดราว $0 ต่อปี" in M.missed(dict(r, skip=G.UNK, miss=z)) and "ระหว่าง $-0.20 ($0.39) ถึง $+0.10" in M.missed(dict(r, skip=G.UNK, miss=z)) and "คิดขอบไม่ได้" in M.missed(dict(r, skip=G.UNK, miss=dict(z, lo=np.nan))) and M.missed(dict(r, miss=dict(n=0))) == "ไม่มีไม้ที่ข้าม"); ok("ราคาทองที่กำไรหมด", f"ทองราว ${2000 * .39 / 2.39:,.0f} " in M.golds(r, {})); ok("ค่าเครื่องจริงของวิน", not M.final(dict(r, income=[1, 2, 100]), cost=15.)["pick"] and M.final(dict(r, income=[1, 2, 100]))["pick"] and not M.final(dict(r, income=[1, 2, 100]))["full"])
    for name, x in (("กำไรบอกไม่ได้", dict(real="บอกไม่ได้")), ("โอกาสไม่ผ่าน", dict(chance=G.NO))): ok(name, not M.final(dict(r, **x))["pick"] and not M.final(dict(r, **x))["full"])
    ok("ก้ำกึ่งไม่ถึงเป้าครบ", not M.final(dict(r, steady=MIDDLE))["full"] and M.final(dict(r, steady=MIDDLE))["pick"])
    t0 = np.where(np.arange(1800) < 60, 2, np.arange(1800) // 3 % 2); s = M.final(run(tr, A, B, tag=(t0, tag[1]), day=day)); ok("สภาวะที่ไม้น้อยห้ามถึงเป้าครบ", not s["full"] and s["pick"] and s["said"] == M.ALONE + PART + "ผันผวนสูง")
    t2 = [dict(t, pnl=t["pnl"] - (2.1 + (k % 2 * 8 - 4) if g_ == 2 else 0)) for k, (t, g_) in enumerate(zip(tr, tag[0]))]; q = run(t2, A, B, tag=tag, day=day); s = M.final(q); ok("เฉลี่ยติดลบห้ามถึงเป้าครบ", q["group"]["ผันผวนสูง"]["said"] == MINUS and not s["full"] and s["pick"] and "ผันผวนสูง: เฉลี่ยติดลบ" in s["said"])
    # สภาวะก่อนเข้า: ราคานิ่งแล้วกระโดดที่แท่งเข้า
    n = 1300; days = np.arange(16436 - 1200, 16436 + 100); t = (days[:, None] * 1440 + np.array([60, 61])).ravel(); g = np.random.default_rng(1); c = np.exp(np.cumsum(g.normal(0, .01, n))); c[-1] = c[-2] * 3; P = np.repeat(c, 2); v = g.uniform(1, 2, len(t)); w = SimpleNamespace(t=t, P=np.array([P] * 4), desk=SimpleNamespace(v=v, day=t // 1440, days=days)); x = M.Tags(w); i = len(t) - 2; u = np.diff(np.log(c))[-61:-1]; hand = np.log(c[-2] / c[-62]) / (u.std(ddof=1) * 60 ** .5)
    ok("แนวโน้มไม่ใช้ราคาหลังเข้า", abs(x.z[-1] - hand) < 1e-9 and x.at([i])[1][0] == (2 if hand > .5 else 0 if hand < -.5 else 1)); early = t < stamp(D(2015, 1, 1)); ok("จุดแบ่งจากปี 2012–2014", np.allclose(x.cut, np.quantile(v[early & (t >= stamp(D(2012, 1, 1)))], (1 / 3, 2 / 3))) and x.at([0])[1][0] == -1 and [int(x.at([j])[0][0]) for j in (v.argmin(), v.argmax())] == [0, 2])
    # เทียบ goal_measure: เริ่มวันจันทร์ ไม้ซ้อนและค้างข้ามสัปดาห์ได้
    g = np.random.default_rng(5); a0 = D(2015, 1, 5); same = died = 0
    for _ in range(60):
        at = np.sort(g.uniform(0, 7 * 24 * 100, 300)); tr = [T_(a0 + timedelta(hours=float(h)), float(k), float(p), float(max(8., -p))) for h, k, p in zip(at, g.uniform(.1, 60, 300), g.normal(.1, 5, 300))]; p, l = G.weeks(tr, a0, a0 + timedelta(days=7 * 104)); q = G.START + np.cumsum(p); want = bool((q - p + l <= 0).any()); got = np.isfinite(M.walk([stamp(t["entry"]) for t in tr], [stamp(t["exit"]) for t in tr], [t["pnl"] for t in tr], [t["worst"] + 1 for t in tr], [stamp(a0)])[0, 0]); same += want == got; died += want
    ok("เดินทุนตรงกับ goal_measure", same == 60 and 5 < died < 55); return bad


WRONG = (("ลืมเงินลอยระหว่างถือ", 't["worst"] + t["price"] / LEV', 't["price"] / LEV'), ("ลืม margin", 't["worst"] + t["price"] / LEV * t["lot"] / .01', 't["worst"]'), ("เดินต่อหลังทุนหมด", "e = dead[0] + 1 if len(dead) else len(u)", "e = len(u)"), ("จุดเริ่มใหม่รวมไม้ที่ค้าง", "np.flatnonzero((entry < s) & (exit >= s))", "()"), ("นับจุดที่เดินไม่ครบ", "ok = np.array([later(s, y) <= b for s in S])", "ok = np.ones(len(S), bool)"),
         ("หารด้วยปีที่มีไม้", "* n / span(a, b)", "* n / 1"), ("หัก spread สองครั้ง", 'net = col(lambda t: stamp(t["entry"])), col(lambda t: stamp(t["exit"])), col(lambda t: t["pnl"])', 'net = col(lambda t: stamp(t["entry"])), col(lambda t: stamp(t["exit"])), col(lambda t: t["pnl"] - t["cost"])'), ("ใช้กำไรเฉลี่ยแทนขอบที่หักการเลือก", "for v in (lo39, each, hi28)]", "for v in (each, each, hi28)]"),
         ("แนวโน้มใช้ราคาหลังเข้า", "(c[d - 1] - c[d - 1 - BACK])", "(c[d] - c[d - BACK])"), ("ตัดปีแย่สุด", "- max(by[y] for y in full)", "- min(by[y] for y in full)"), ("ปีไม่มีไม้เป็นปีกำไร", "sum(by[y] > 0 for y in full)", "sum(by[y] >= 0 for y in full)"), ("ขอบบนคิดที่ $0.39", 'hi=float(s["low"]', 'hi=float(s["net"]'), ("สภาวะไม้น้อยได้ถึงเป้าครบ", "full=not lack and not dark", "full=not lack"),
         ("หมดหลังเดือนที่ 12 ไม่ถูกนับ", "short=int(dead.sum())", "short=int(seen.sum())"), ("เฉลี่ยติดลบถึงเป้าครบ", 'in (LOSES, MINUS)]', 'in (LOSES,)]'), ("ปีไม่เต็มนับเป็นปี", "if a <= datetime(k, 1, 1) and", "if"), ("ไม่ดูข้อโอกาส", 'if r["chance"] != G.YES:', "if False:"), ("ผลราคาเดียวพิมพ์คำตัดสิน", '("ผ่านทุกข้อ" if others is None else FULL)', "FULL"), ("ค่าว่างที่ราคาฐานผ่านเงียบ", 'if r["real"] == REAL: need(', "if False: need("))


def selftest():
    src = open(os.path.abspath(__file__), encoding="utf-8").read(); head, tail = src.split("# ---------- ไม้ที่คิดเลขมือได้ ----------")[0], []; bad = checks(sys.modules[__name__]); print("ไม้คิดเลขมือ:", "ผ่านทุกข้อ" if not bad else f"ไม่ผ่าน {bad}")
    for name, a, b in WRONG:
        assert head.count(a) == 1, (name, head.count(a)); M = SimpleNamespace(); D = {"__name__": "wrong", "__file__": os.path.abspath(__file__)}; exec(compile(head.replace(a, b), name, "exec"), D); M.__dict__.update(D)
        try: got = checks(M)
        except Exception as e: got = [f"หยุดด้วย {type(e).__name__}"]
        print(f"โค้ดผิด {name}: {'จับได้โดย ' + ', '.join(got) if got else 'จับไม่ได้'}"); bad += [] if got else [name]
    print("SELFTEST", "FAIL" if bad else "PASS", bad or ""); return not bad


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]: sys.exit(0 if selftest() else 1)
