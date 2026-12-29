#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hold — ไม้ที่ระบบ S ถืออยู่: ถือต่อหรือสลับไม้ระหว่างถือ (r30_stronger_plan.md §4) · ใช้เฉพาะราคาถึงแท่งที่ทำจริง การหาแท่งออกหลังจากนั้นเป็นผลของไม้ ไม่ใช่ข้อมูลที่ใช้ตัดสินใจ
ไม้ = รูปเดียวกับ run29.system: (แท่งเข้า, แท่งออก, ทิศ, ก่อนต้นทุน, $0.39, $0.28, ช่อง, ผลสามค่าของฝั่งตรงข้าม, stop, นาทีถือตามแผนตอนเข้า)"""
import numpy as np
import market, trades as T
from scipy.stats import t as TD
from habit import CLAIMS, SHARE
from market import PRICE
TIMED = ("plain", "tick")                                                                              # ออกตามเวลา: ถือต่อได้เฉพาะแบบนี้ · tick ยังไม่ถูกใช้ เพราะระบบรวมใช้แถว 285 แบบเข้านาทีถัดไป (run29.py ช่อง system)
BUSY, SIDE, LESS, LIMIT, NONE, GONE = "ถือไม้อยู่", "ถือไม้อยู่ · ข้อเสนอฝั่งเดียวกันไม่ช้ากว่า", "ถือไม้อยู่ · ไม้เดิมคาดได้มากกว่า", "ถือไม้อยู่ · ข้อเสนอเป็นคำสั่งรอ", "ถือไม้อยู่ · ไม่มีราคาให้เปลี่ยน", "ไม้เดิมออกก่อนสลับ"


class Held:
    def __init__(self, w, kind, d, c, plan, entry, t, q, h, out, gain):
        """d = ผลของ run29.enter_one · entry = ราคากลางตอนเข้า · t = นาทีตัดสินใจ · q = นาทีของสัญญาณ · h = เวลาถือที่ใช้คิดกำไรคาด · out = นาทีที่ต้องออก · gain = กำไรคาดก่อนต้นทุน"""
        D = w.desk; self.w, self.D, self.kind, self.e, self.out = w, D, kind, float(entry), int(out); self.i, x, self.side, g, net, low, self.free = d[:7]; self.trade = (*d[:6], c, *d[7:], float(plan))
        self.pay = g - net - float(D.hf[x]), g - low - float(D.low[x]); self.lock = int(w.t[self.i]); self.expect(t, q, h, gain); self.log = dict(ch=[c], moves=[], left=[])

    def expect(self, t, q, h, gain): self.gain, self.t0, self.till = float(gain), t, q + h

    def left(self, t):
        """กำไรคาดที่เหลือของไม้เดิม (ก่อนต้นทุน เพราะต้นทุนเข้าจ่ายไปแล้ว และขาออกต้องจ่ายไม่ว่าออกเมื่อไร)"""
        return max(self.gain * (self.till - t) / (self.till - self.t0), 0.)

    def note(self, t):
        """รายงานอย่างเดียว ไม่ใช้ตัดสินใจ: กำไรที่เหลือที่คาด เทียบกับที่ได้จริงถ้าถือตามแผน (ก่อนต้นทุน)"""
        k = int(np.searchsorted(self.w.t, t)); self.log["left"].append((self.left(t), float(self.trade[3] - self.at(k)))) if k <= self.trade[1] else None

    def gone(self, k):
        """ไม้เดิมออกไปแล้วที่หรือก่อนราคาเปิดของแท่ง k ไหม · ออกที่ราคาเปิด = กำไรเท่ากับที่ราคาเปิดพอดี (stop กลางแท่งได้น้อยกว่าราคาเปิดเสมอ เป้ากลางแท่งได้มากกว่าเสมอ)"""
        x = self.trade[1]; return x < k or x == k and abs(self.trade[3] - self.at(k)) < 1e-6

    def at(self, k): return self.side * (float(self.D.P[0][k]) - self.e) / self.e * PRICE

    def book(self, x, g, free, stop):
        """บันทึกผลใหม่ของไม้ · ฝั่งตรงข้าม (รายงานอย่างเดียว) เข้าแท่งเดียวกัน ออกราคาเปิดแท่งเดียวกับไม้จริงหรือ stop ของฝั่งนั้น"""
        D, y = self.D, self.trade; net, low = g - self.pay[0] - float(D.hf[x]), g - self.pay[1] - float(D.low[x])
        if self.kind in ("limit", "tick"): o = -g, -g - (g - net), -g - (g - low)
        else: _, v, z, _ = D.path.result(np.array([self.i]), np.array([x]), np.array([stop / PRICE]), -self.side, D.slide(np.array([self.i]), np.array([y[11]]))); v, z = float(v[0]), int(z[0]); o = v, v - float(D.hf[self.i] + D.hf[z]), v - float(D.low[self.i] + D.low[z])
        self.trade = (self.i, int(x), self.side, float(g), net, low, y[6], *o, float(stop), y[11]); self.free = int(free)

    def close(self, k, c, t):
        """ปิดที่ราคาเปิดของแท่ง k เพื่อสลับไปช่อง c"""
        self.book(k, self.at(k), int(self.w.t[k]), self.trade[10]); self.log["ch"].append(c); self.log["moves"].append((t, "สลับ")); return self.trade

    def extend(self, t, delay, c, q, h, out, gain):
        """เลื่อนเวลาออกและย้าย stop ไปที่ระยะของข้อเสนอ นับจากราคาเปิดแท่งแรกตั้งแต่นาทีตัดสินใจ ไม่ห่างราคาเข้าเดิมเกินเพดาน $15 · คืนเหตุถ้าทำไม่ได้"""
        D, s, e = self.D, self.side, self.e; m = D.t; k, ok = market.enter(m, np.array([t + delay])); k = int(k[0]); j = int(np.searchsorted(m, out))
        if not ok[0] or j <= k or j >= len(m) or not D.v[k] > 0: return NONE
        if self.gone(k): return GONE
        plan = np.array([out - m[k]]); level = float(D.P[0][k]) * (1 - s * float(market.distance(D.v[k:k + 1], plan)[0])); level = s * max(s * level, s * e * (1 - s * market.CAP / PRICE))
        x = int(D.path.hit(np.array([k]), np.array([j]), level, s)[0]); st = x < j; O, hf = float(D.P[0][x]), float(D.path.hf[x])
        mv = s * (O - e) if not st or s * (O - level) <= hf else s * (level - e) + hf - float(D.slide(np.array([self.i]), plan)[0]) * e
        self.book(x, mv / e * PRICE, m[x] + 1 if st else min(int(m[x]), int(out)), max(self.trade[10], s * (e - level) / e * PRICE)); self.out, self.lock = int(out), int(m[k]); self.expect(t, q, h, gain); self.log["ch"].append(c); self.log["moves"].append((t, "ถือต่อ")); return None


# ---------- S ช่วยให้ได้เงินมากกว่า B ไหม (แผน §4.4) ----------
LEAST = 30                                                                                             # วันและสัปดาห์ที่ต่างกันอย่างน้อย ต่ำกว่านี้ = บอกไม่ได้


def spread(day, x, share):
    """day = วันที่ปิดไม้ x = เงิน (S เป็นบวก B เป็นลบ) → เงินรวมที่ต่างกัน และขอบจากช่วงที่กว้างกว่าของผลรวมรายวันกับรายสัปดาห์
    ความคลาดของเงินรวม = √(ผลรวมกำลังสองของช่วงที่ต่างกัน × n ÷ (n − 1)) ไม่ลบค่าเฉลี่ย เพราะจำนวนช่วงที่ต่างกันก็เป็นเรื่องบังเอิญ · องศาอิสระ = จำนวนช่วงที่ต่างกัน − 1"""
    total = float(np.sum(x)); out = []
    for unit in (day, (day + 3) // 7):                                                                 # สัปดาห์เริ่มวันจันทร์ เหมือน habit.reading
        d = np.bincount(np.unique(unit, return_inverse=True)[1], x) if len(x) else np.zeros(0); d = d[np.abs(d) > 1e-6]; n = len(d)
        out.append((n, float(np.sqrt((d * d).sum() * n / (n - 1)) * TD.ppf(1 - share / 2, n - 1)) if n >= LEAST else np.inf))
    wide = max(z[1] for z in out); return dict(total=total, days=out[0][0], weeks=out[1][0], wide=wide, lo=total - wide, hi=total + wide)


def versus(day, S, B, years, share=SHARE / CLAIMS):
    """S B = ไม้ของสองระบบ รูปเดียวกับ run29.system · day = วันของแต่ละแท่ง → คำตอบ และขอบเป็นดอลลาร์ต่อปีที่สองต้นทุน"""
    at = np.array([y[1] for y in (*S, *B)], int); sign = np.r_[np.ones(len(S)), -np.ones(len(B))]; r = {k: spread(day[at], sign * np.array([y[c] for y in (*S, *B)], float), share) for k, c in (("39", 4), ("28", 5))}
    say = "ช่วยจริง" if min(z["lo"] for z in r.values()) > 0 else "ไม่ช่วย" if max(z["hi"] for z in r.values()) <= 0 else "บอกไม่ได้"
    return dict(say=say, find=(r["39"]["wide"] + .84 * r["39"]["wide"] / TD.ppf(1 - share / 2, max(min(r["39"]["days"], r["39"]["weeks"]) - 1, 1))) / years, **{k: {a: b / years if a in ("total", "wide", "lo", "hi") else b for a, b in z.items()} for k, z in r.items()})
