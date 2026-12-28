"""r29 กติการวมสูตรและตัวจัดการไม้ ทำงานทีละแท่ง M1 (โครงเดียวกับที่จะเขียนใน EA) · หน่วย: นาที และดอลลาร์ต่อ 0.01 lot ที่ PRICE
น้ำหนัก: shrink = กำไรคาดหลังหักโชคของปีก่อนหน้า · decide = รวมเสียงแล้วบอกว่าเข้าไหม · Book = ไม้เดียว ไม่มีไม้หายเงียบ"""
import numpy as np
from voices import combine
GROUPS, SURVIVE, AGE, SHARE, MIN_DAYS, WAIT = (5, 15, 30, 60, 120, 300), .01956, 5, .10, 30, 5   # SURVIVE = −ln(2%) ÷ (2 × $100) · AGE Claude ตั้ง · SHARE และ MIN_DAYS Engineer ตั้ง
PI, TAU = (.001, .003, .01, .03, .1, .3), (1, 2, 3, 5, 8)
group = lambda hold: int(np.searchsorted(GROUPS, hold))
max_age = lambda hold: min(AGE, int(SHARE * hold + 1e-9))


def shrink(z, days, per):
    """z = กำไรก่อนต้นทุน ÷ ความคลาดรายวัน ของทุกช่องในกลุ่มเดียวกันจากปีก่อนหน้า · per = ความคลาดเป็นดอลลาร์ต่อไม้ → กำไรคาดต่อไม้"""
    z, days, per = map(np.asarray, (z, days, per)); ok = (days >= MIN_DAYS) & np.isfinite(z) & np.isfinite(per); out = np.zeros(len(z)); x = z[ok]
    if not len(x): return out
    def bits(p, s): v = 1 + s * s; return np.log(1 - p), np.log(p) - np.log(v) / 2 + x * x / 2 * (s * s / v), s * s / v      # หารด้วยความหนาแน่นของศูนย์แล้ว
    p, s = max(((p, s) for p in PI for s in TAU), key=lambda q: np.logaddexp(*bits(*q)[:2]).sum()); n, y, k = bits(p, s); out[ok] = np.exp(y - np.logaddexp(n, y)) * x * k * per[ok]; return out


def decide(sig, now, rho, cost, system):
    """sig = [(ช่อง, ครอบครัว, ทิศ ±1, กำไรคาด, นาทีที่ออกสัญญาณ, เวลาถือคาด, ความแกว่ง)] · rho(ช่อง, ช่อง) → (ทิศ, ช่องเจ้าของไม้, กลุ่ม, ส่วนเกิน) หรือเหตุที่ไม่เข้า"""
    last = {}
    for q in sig:
        if q[4] <= now and (q[0] not in last or q[4] > last[q[0]][4]): last[q[0]] = q
    side = {}
    for c, f, s, v, t, hold, sd in last.values():
        if now - t > max_age(hold) or v == 0: continue
        if v < 0: s, v = -s, -v
        k = (group(hold), s); q = (v * (1 - (now - t) / hold), c, sd); best = side.setdefault(k, {})
        if f not in best or (q[0], best[f][1]) > (best[f][0], q[1]): best[f] = q                                  # เท่ากัน = เลขช่องน้อยกว่า
    if not side: return "ไม่มีสัญญาณ"
    pick, tie = None, False
    for g in sorted({k[0] for k in side}):
        tot = {}
        for s in (1, -1):
            b = [side.get((g, s), {})[f] for f in sorted(side.get((g, s), {}))]; tot[s] = combine([x[0] for x in b], [[1. if i == j else max(0., rho(x[1], y[1])) for j, y in enumerate(b)] for i, x in enumerate(b)]) if b else 0.
        net = tot[1] - tot[-1]
        if abs(net) < 1e-9: tie = True; continue
        s = 1 if net > 0 else -1; v, c, sd = max(side[g, s].values(), key=lambda x: (x[0], -x[1])); over = abs(net) - cost - (SURVIVE * sd * sd if system == "A" else 0.)
        if over >= 0 and (pick is None or over > pick[3]): pick = (s, c, g, over)
    return pick or ("สองฝั่งเท่ากัน" if tie else "กำไรคาดไม่ถึงเส้น")


class Book:
    """ไม้เดียว · step(แท่ง, ข้อเสนอ, สัญญาณออก) · แท่ง = (นาที, เปิด, สูง, ต่ำ, ครึ่ง spread) ราคากลาง · ข้อเสนอ = (ทิศ, ระยะ stop, นาทีที่ต้องออก) เหตุที่ไม่เข้า หรือ None
    done = ไม้ที่จบ (เข้า, ออก, ทิศ, กำไรก่อนต้นทุน, เหตุออก) · miss = โอกาสที่ไม่ได้เข้าพร้อมเหตุ"""
    def __init__(self, slip=0.): self.pos = self.pend = None; self.done, self.miss, self.offers, self.slip = [], [], 0, slip

    def close(self, t, price, why): p = self.pos; self.done.append((p["t"], t, p["s"], p["s"] * (price - p["e"]), why)); self.pos = None

    def step(self, bar, offer=None, leave=False):
        t, o, hi, lo, half = bar
        if self.pend:
            w, s, dist, end = self.pend; self.pend = None
            if t - w - 1 > WAIT: self.miss.append((w, "ไม่มีราคา"))
            elif t >= end: self.miss.append((w, "หมดเวลาถือก่อนเข้า"))
            else: self.pos = dict(t=t, s=s, e=o, d=dist, end=end, out=False)
        elif self.pos:
            p = self.pos; gap = -p["s"] * (o - p["e"]) >= p["d"] - half
            if gap: self.close(t, o, "ราคาเปิดข้าม stop")
            elif t >= p["end"]: self.close(t, o, "ครบเวลา")
            elif p["out"]: self.close(t, o, "สัญญาณออก")
        if self.pos:
            p = self.pos; worst = p["e"] - lo if p["s"] > 0 else hi - p["e"]
            if worst >= p["d"] - half: self.close(t, p["e"] - p["s"] * (max(p["d"] - half, 0.) + self.slip), "stop")
        if self.pos and leave: self.pos["out"] = True
        if offer is not None:
            self.offers += 1
            if self.pos: self.miss.append((t, "ถือไม้อยู่"))
            elif isinstance(offer, str): self.miss.append((t, offer))
            else: self.pend = (t, *offer)

    def end(self, t, price):
        """ข้อมูลจบ: ปิดทุกอย่างพร้อมเหตุ"""
        if self.pend: self.miss.append((self.pend[0], "ข้อมูลจบ")); self.pend = None
        if self.pos: self.close(t, price, "ข้อมูลจบ")
