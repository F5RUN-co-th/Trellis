"""r29 กติการวมสูตรและตัวจัดการไม้ ทำงานทีละแท่ง M1 (โครงเดียวกับที่จะเขียนใน EA) · หน่วย: นาที และดอลลาร์ต่อ 0.01 lot ที่ PRICE
น้ำหนัก: shrink = กำไรคาดหลังหักโชคของปีก่อนหน้า · decide = รวมเสียงแล้วบอกว่าเข้าไหม · Book = ไม้เดียว ไม่มีไม้หรือโอกาสหายเงียบ"""
import math
import numpy as np
from voices import combine
GROUPS, SURVIVE, AGE, SHARE, MIN_DAYS, WAIT, TOUCH = (5, 15, 30, 60, 120, 300), .01956, 5, .10, 30, 5, 1e-9   # TOUCH = แตะเส้นพอดีนับว่าถึง ไม่ให้เศษทศนิยมตัดสิน · SURVIVE = −ln(2%) ÷ (2 × $100) · AGE Claude ตั้ง · SHARE และ MIN_DAYS Engineer ตั้ง
PI, TAU = (.001, .003, .01, .03, .1, .3), (1, 2, 3, 5, 8)
def after_stop(sd, d):
    """ความแกว่งของผลไม้เมื่อมี stop ห่าง d (ดอลลาร์ทั้งคู่) · ราคาเดินสุ่มไม่มีแนวโน้ม: ความแปรปรวน = sd² × เวลาเฉลี่ยที่ยังไม่ชน stop ÷ เวลาถือ"""
    if not 0 < sd < math.inf: return sd
    a = d / sd; return sd * math.sqrt(max(math.erf(a / 2 ** .5) + a * (2 / math.pi) ** .5 * math.exp(-a * a / 2) - a * a * math.erfc(a / 2 ** .5), 0.))


group = lambda hold: int(np.searchsorted(GROUPS, hold))
max_age = lambda hold: min(AGE, int(SHARE * hold + 1e-9))


def shrink(z, days, per):
    """z = กำไรก่อนต้นทุน ÷ ความคลาดรายวัน ของทุกช่องในกลุ่มเวลาและชุดแถวเดียวกันจากปีก่อนหน้า · per = ความคลาดเป็นดอลลาร์ต่อไม้ → กำไรคาดต่อไม้
    เรียกแยกสองครั้ง: ไม้ตามสัญญาณ และไม้สวนสัญญาณ (คิด stop ของฝั่งนั้นเอง) · แถว 235 และ 236 เป็นชุดของตัวเอง"""
    z, days, per = map(np.asarray, (z, days, per)); ok = (days >= MIN_DAYS) & np.isfinite(z) & np.isfinite(per); out = np.zeros(len(z)); x = z[ok]
    if not len(x): return out
    def bits(p, s): v = 1 + s * s; return np.log(1 - p), np.log(p) - np.log(v) / 2 + x * x / 2 * (s * s / v), s * s / v      # หารด้วยความหนาแน่นของศูนย์แล้ว
    p, s = max(((p, s) for p in PI for s in TAU), key=lambda q: np.logaddexp(*bits(*q)[:2]).sum()); n, y, k = bits(p, s); out[ok] = np.exp(y - np.logaddexp(n, y)) * x * k * per[ok]; return out


def decide(sig, now, rho, cost, system):
    """sig = [(ช่อง, ครอบครัว, ทิศ ±1, กำไรคาดเมื่อตาม, กำไรคาดเมื่อสวน, นาทีที่ออกสัญญาณ, เวลาถือคาด, ความแกว่งหลังมี stop)] · rho(ช่อง, ทิศ, ช่อง, ทิศ) → (ทิศ, ช่องเจ้าของไม้, กลุ่ม, ส่วนเกิน) หรือเหตุที่ไม่เข้า"""
    last = {}
    for q in sig:
        if q[5] <= now and (q[0] not in last or q[5] > last[q[0]][5]): last[q[0]] = q
    side = {}
    for c, f, s, v, w, t, hold, sd in last.values():
        if w > v: s, v = -s, w
        if now - t > max_age(hold) or v <= 0: continue
        k = (group(hold), s); q = (v * (1 - (now - t) / hold), c, sd); best = side.setdefault(k, {})
        if f not in best or (q[0], best[f][1]) > (best[f][0], q[1]): best[f] = q                                  # เท่ากัน = เลขช่องน้อยกว่า
    if not side: return "ไม่มีสัญญาณ"
    pick, tie = None, False
    for g in sorted({k[0] for k in side}):
        tot = {}
        for s in (1, -1):
            b = [side.get((g, s), {})[f] for f in sorted(side.get((g, s), {}))]; tot[s] = combine([x[0] for x in b], [[1. if i == j else max(0., rho(x[1], s, y[1], s)) for j, y in enumerate(b)] for i, x in enumerate(b)]) if b else 0.
        net = tot[1] - tot[-1]
        if abs(net) < 1e-9: tie = True; continue
        s = 1 if net > 0 else -1; v, c, sd = max(side[g, s].values(), key=lambda x: (x[0], -x[1])); over = abs(net) - cost - (SURVIVE * sd * sd if system == "A" else 0.)
        if over >= 0 and (pick is None or over > pick[3]): pick = (s, c, g, over)
    return pick or ("สองฝั่งเท่ากัน" if tie else "กำไรคาดไม่ถึงเส้น")


class Book:
    """ไม้เดียว · step(แท่ง, ข้อเสนอ, สัญญาณออก) · แท่ง = (นาที, เปิด, สูง, ต่ำ, ครึ่ง spread) ราคากลาง
    ข้อเสนอ = (ทิศ, ระยะ stop, นาทีที่ต้องออก[, แบบ]) เหตุที่ไม่เข้า หรือ None · แบบ: target = ระยะเป้า · trail = stop เลื่อน · limit = ราคาคำสั่งรอ until = นาทีสุดท้าย hold = นาทีถือหลังได้ไม้
    turn = คำสั่งระหว่างถือไม้ (นาที, ทิศ, ระยะ stop, นาทีที่ต้องออก, แบบ): ทิศเดิม = เลื่อนเวลาออกและย้าย stop ไปที่ราคา level · ทิศตรงข้าม = ปิดแล้วเปิดไม้ใหม่ · slip ในแบบ = ระยะทะลุ stop ของไม้นั้น
    ลำดับในแท่ง: ไม้เดิมออกที่ราคาเปิด → ถือต่อหรือสลับ → ไม้ที่รอเข้า → stop → เป้า → เลื่อน stop (มีผลแท่งถัดไป) → รับข้อเสนอใหม่
    stop และเป้านับจาก bid ของไม้ซื้อหรือ ask ของไม้ขาย · ได้ไม้จากคำสั่งรอกลางแท่ง: แท่งนั้นชน stop ได้แต่ไม่นับเป้า
    done = (เข้า, ออก, ทิศ, กำไรก่อนต้นทุน, เหตุออก) · miss = โอกาสที่ไม่ได้เข้าพร้อมเหตุ"""
    def __init__(self, slip=0.): self.pos = self.pend = self.turn = None; self.done, self.miss, self.offers, self.slip = [], [], 0, slip

    def close(self, t, price, why): p = self.pos; self.done.append((p["t"], t, p["s"], p["s"] * (price - p["e"]), why)); self.pos = None

    def step(self, bar, offer=None, leave=False):
        t, o, hi, lo, half = bar; p = self.pos; inside = False
        if p:
            gain = p["s"] * (o - p["e"]) - half                                                                  # กำไรที่ bid/ask
            if gain <= -p["d"] + TOUCH: self.close(t, o, "ราคาเปิดข้าม stop")
            elif t >= p["end"]: self.close(t, o, "ครบเวลา")
            elif p["out"]: self.close(t, o, "สัญญาณออก")
            elif p["tp"] is not None and gain >= p["tp"] - TOUCH: self.close(t, o, "ถึงเป้า")
        if self.turn:
            w, s, dist, end, k = self.turn; self.turn = None; p = self.pos
            if t - w > WAIT + 1 or end <= t: self.miss.append((w, "ไม่มีราคาให้เปลี่ยน"))
            elif not p: self.miss.append((w, "ไม้เดิมออกก่อนสลับ"))
            elif s == p["s"]: p.update(d=s * (p["e"] - k["level"]), end=end, moved=True, slip=k.get("slip", p["slip"]))
            else: self.close(t, o, "สลับ"); self.pend = (w, s, dist, end, k)
        if self.pend:
            w, s, dist, end, k = self.pend; e = None
            if "limit" in k:
                if t > k["until"] or t >= end: self.miss.append((w, "ราคาไม่ถึงคำสั่งรอ")); self.pend = None
                elif s * (k["limit"] - o) - half >= -TOUCH: e = o
                elif s * (k["limit"] - (lo if s > 0 else hi)) - half >= -TOUCH: e, inside = k["limit"] - s * half, True
            elif t - w - 1 > WAIT: self.miss.append((w, "ไม่มีราคา")); self.pend = None
            elif t >= end: self.miss.append((w, "หมดเวลาถือก่อนเข้า")); self.pend = None
            else: e = o
            if e is not None: self.pend = None; self.pos = dict(t=t, s=s, e=e, d=dist, end=min(end, t + k.get("hold", 10 ** 9)), out=False, tp=k.get("target"), trail=dist if k.get("trail") else None, slip=k.get("slip", self.slip), moved=False)
        p = self.pos
        if p:
            worst, best = (lo, hi) if p["s"] > 0 else (hi, lo)
            if p["s"] * (worst - p["e"]) - half <= -p["d"] + TOUCH: self.close(t, p["e"] - p["s"] * (max(p["d"] - half, 0.) if p["trail"] is None and not p["moved"] else p["d"] - half) - p["s"] * p["slip"], "stop")
            elif p["tp"] is not None and not inside and p["s"] * (best - p["e"]) - half >= p["tp"] - TOUCH: self.close(t, p["e"] + p["s"] * (p["tp"] + half), "ถึงเป้า")
            elif p["trail"] is not None and not inside: p["d"] = min(p["d"], p["trail"] - p["s"] * (best - p["e"]))
        p = self.pos
        if p and leave: p["out"] = True
        if offer is not None:
            self.offers += 1
            if p and not (p["out"] or t + 1 >= p["end"]): self.miss.append((t, "ถือไม้อยู่"))                       # ไม้เดิมออกแน่ที่ราคาเปิดแท่งถัดไป = รับไม้ใหม่ได้
            elif self.pend: self.miss.append((t, "มีคำสั่งรออยู่"))
            elif isinstance(offer, str): self.miss.append((t, offer))
            else: self.pend = (t, *offer[:3], offer[3] if len(offer) > 3 else {})

    def end(self, t, price):
        """ข้อมูลจบ: ปิดทุกอย่างพร้อมเหตุ"""
        if self.pend: self.miss.append((self.pend[0], "ข้อมูลจบ")); self.pend = None
        if self.pos: self.close(t, price, "ข้อมูลจบ")
