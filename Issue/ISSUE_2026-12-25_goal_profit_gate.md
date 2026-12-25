# ISSUE 2026-12-25 — งานพิสูจน์ไม่ได้ตัดสินด้วยกำไร (เป้าหมายของวิน)

**เป้าหมายของวิน (ต้นฉบับ `Plan/TRELLIS-010_v3_offensive_reframe.md` หัวไฟล์):** **เริ่มทุน $100 → (1) อยู่รอด (2) ทำกำไรได้มาก (3) เข้าเทรดได้ทุกเมื่อที่เห็นโอกาส** · แก้ที่ **Root Cause ไม่ใช่ Symptom**

> **แก้ 2026-12-25:** ฉบับแรกเขียนเป้าหมายเป็น "กำไรสุทธิหลังต้นทุน" อย่างเดียว ผิด เพราะไม่ได้เปิดต้นฉบับ ขาดเรื่องอยู่รอดจาก $100 และเข้าได้ทุกโอกาส · **§3 และ §4 ข้างล่างจึงใช้เป็นแผนไม่ได้** แผนที่ใช้แทน = `Plan/TRELLIS-010_goal_plan.md` · กฎ `debts` ปิดทางค้นหาใหม่ ขัดข้อ (3) = ถอน

## 1. อาการ
- **S-1** วินชี้ 25 ธ.ค.: งานพิสูจน์ไม่ตอบเป้าหมาย · สี่ใบบนทองปี 2003–2010 (DE-2, DC-2, EV-2, MS-2) ผ่านได้โดยไม่มีกำไร
- **S-2** ใบที่พบสัญญาณหกใบ (FL-1, EV-1, EV-2, DE-1, TD-1, FX-1) ไม่มีใบใดได้คำตัดสินเรื่องกำไรจากเกณฑ์หลัก แต่เปิดใบหาความสัมพันธ์ต่อ
- **S-3** ทองปี 2003–2010 ไม่เคยใช้กับ v4 ซึ่งขาดข้อมูลที่ไม่เคยเห็น (CLAIM-0012 "dual ไม่มี OOS เหลือ") แต่ถูกจองให้สี่ใบใน S-1 · ค้น `v4` คู่กับ "ก่อนปี 2011", "2003", "ก่อน 2011" ใน Plan/, tracker, Issue/ ของ main `7c1d630` และ Plan/ ของ `ev2n` `d9c7302`: ไม่พบบรรทัดที่วางแผนทดสอบ v4 บนช่วงนี้

## 2. ต้นเหตุ
- **RC-1 เป้าหมายไม่ได้อยู่ในตัวตัดสิน:** `Scripts/pre2011_seq.py` `run()` (ev2n) เขียน `VERDICT … PASS` จาก `ok = bool(fn())` ซึ่ง docstring ระบุว่า "คืน True เมื่อเกณฑ์หลักผ่าน" และเกณฑ์หลักคือความสัมพันธ์ (`TRELLIS-010_card_DE2_posrange_confirm.md` §2) · `Scripts/review_gate.py` `schema()` และ `strict()` ตรวจ sha, รอบ review, a–g แต่ไม่มีช่องเป้าหมาย · จึงผ่านทุกด่านได้โดยไม่ตอบเรื่องกำไร
- **RC-2 ขั้นกำไรเลื่อนได้โดยไม่มีอะไรทวง:** card DE-1 §3 กำหนดงานถัดไปเป็นกติกาเทรดหักต้นทุน แล้วเลื่อน (`TRELLIS-010_card_DE1_hourly_direction.md:31`) ไม่มีด่านใดกันการเปิดใบใหม่ขณะยังค้าง
- **RC-0 งานตั้งแต่ 22 ธ.ค. ไม่ได้ผูกกับเอกสารเป้าหมาย:** ค้นชื่อ `v3_offensive_reframe` ใน `Plan/TRELLIS-010_continuous_tracker.md`, `Plan/TRELLIS-010_tracker/`, `Plan/TRELLIS-010_card_*.md` และ skill `trellis-continuous` บน `ba5be65` = 0 ที่ · STATUS.md:9 มีเป้าหมายแต่ไม่มีใบใดถูกเทียบกับมัน
- S-3 เป็นผลของ RC-1: ไม่มีข้อใดบังคับถามว่าข้อมูลใหม่ควรใช้กับใบที่ตอบกำไรก่อนไหม

## 3. ทางแก้
**ก. ด่านเป้าหมาย `Scripts/goal_gate.py` (ภาคผนวก):** predicate เดียว ใช้สามที่
1. `review_gate.check` → `may_test(rec["goal"])` ไม่ผ่าน = ไม่เรียก `test` · ค่า `power`, `breakeven`, `detect` ต้องอ่านจากไฟล์ผลด่านที่บันทึกระบุ ไม่ใช่พิมพ์เอง
2. `pre2011_seq.run` → `fn` คืนทั้งผลความสัมพันธ์และกำไรสุทธิ · `VERDICT` เขียนด้วย `verdict()` · ใบถัดไปเปิดได้ตามเกณฑ์กำไรของใบก่อน
3. `ledger_check` → CLAIM ตั้งแต่ 0046 ต้องมีช่อง `goal:` เป็นคำใน `WORDS` และตรงกับบันทึก · `debts` คำนวณจาก LEDGER ไม่ใช่พิมพ์เอง
- ความไวต่ำกว่า 0.8 ไม่ห้ามเปิดผล แต่ผลที่ไม่ผ่านต้องเขียน UNANSWERED ห้ามเขียนว่าไม่มีกำไร

**ข. ใช้ทองปี 2003–2010 กับกติกาเทรด:** ถอนลำดับเดิมทั้งชุดก่อนเปิดผลใด
| ใบ | หลังต้นทุนบน 2012–2020 (sim) | ข้อเสนอ |
|---|---|---|
| v4 | +477.5 $ ช่วง 95% −92 ถึง 1,070 ใต้ ask ประมาณ (`Research/find/askstop_v4.out`) | **ใบแรก** card ใหม่ PV-1: กติกาและค่าคงที่เดิมทั้งหมด · เกณฑ์หลัก = กำไรสุทธิ > 0 |
| DE-2 | +0.020 ถึง +0.024 R/ไม้ · t 0.98–1.14 ไม่ผ่าน (`de2_compare.out`) | ใบที่สอง · ยกเกณฑ์รองเดิม (สุทธิ > 0 และดีกว่าถือ long) เป็นเกณฑ์หลัก |
| EV-2 | −0.0011 R/ไม้ ช่วง 95% −0.017 ถึง +0.016 (CLAIM-0027) | ถอน |
| DC-2 | −0.0151 R/ไม้ ลบครบ 9 ปี (CLAIM-0026) | ถอน |
| MS-2 | ไม่มีกติกาเทรด | ถอน |

**ข้อจำกัดที่ต้องรู้ก่อน:** ถ้าขนาดจริงเท่าที่เห็นบน 2012–2020 โอกาสที่ช่วง 7.66 ปีจะพบกำไรสุทธิราว 0.44 (v4) และ 0.23–0.28 (DE-2) · ถ้าจริงครึ่งเดียว 0.18 และ 0.12–0.13 [สูตรประมาณแบบ normal จาก t · ยังไม่ใช่การจำลอง · ไม่คิด spread ที่กว้างกว่าของปี 2003–2010] → ผลที่ไม่ผ่านจะแปลว่ายังตอบไม่ได้ · ผลที่ผ่านเป็นหลักฐานในยุคนั้น ยังต้องยืนยันหลังปี 2020 และใน MT5

**สิ่งที่เสีย:** ความรู้ว่าความสัมพันธ์ของ DC-2, EV-2, MS-2 จริงไหมบนข้อมูลใหม่

## 4. ลำดับ
1. Engineer ตรวจ Issue นี้และตัวต้นแบบ → claude-verify
2. ต่อด่านเข้าสามที่ พร้อม selftest ที่พิสูจน์ว่าสี่ใบตามแผนเดิมเปิดผลไม่ได้ → Engineer ตรวจ code
3. ร่าง card PV-1 → วัดความไวด้วยการจำลอง (ไม่เปิดผลจริง) → Engineer → FREEZE
4. เปิดผลใบแรกหลังข้อ 2 และ 3 ผ่านเท่านั้น

ข้อความกฎใน CLAUDE.md, skill หรือ hook ไม่แก้ในแผนนี้ (วินเป็นผู้อนุมัติ)

## ภาคผนวก — ตัวต้นแบบ (ยังไม่อยู่ใน Scripts/ · selftest ผ่าน 12/12 · ไล่ 6,804 กรณี)
```python
# -*- coding: utf-8 -*-
"""goal_gate — เป้าหมาย = กำไรสุทธิหลังต้นทุนของกติกาเทรดที่ตรึงไว้ · ความสัมพันธ์ด้านทิศเป็นด่านคัดเท่านั้น
may_test(g): เปิดผลได้ไหม · verdict(g, rel, net): คำตัดสินที่เขียนได้ · ใช้ในตัวเปิดผล (review_gate, pre2011_seq) และ ledger_check ที่เดียวกัน
g = {role: profit|screen, data: seen|unseen, rule: กติกาเทรดที่ตรึง, power: โอกาสพบกำไรสุทธิ, detect: ขนาดเล็กสุดที่จับได้, breakeven: จุดคุ้มทุนหน่วยเดียวกัน, debts: ใบที่พบสัญญาณแต่ยังไม่มีคำตอบเรื่องกำไรและไม่มีเหตุติดที่อ้างได้}
usage: goal_gate.py --selftest"""
import itertools, sys
NEED = .8; WORDS = ("PROFIT", "NO-PROFIT", "UNANSWERED", "SCREEN-ONLY", "NOT-FOUND")
num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and x == x
RULES = [
    ("role ต้องเป็น profit หรือ screen", lambda g: g.get("role") not in ("profit", "screen")),
    ("data ต้องเป็น seen หรือ unseen", lambda g: g.get("data") not in ("seen", "unseen")),
    ("ข้อมูลที่ไม่เคยเห็นใช้ได้เฉพาะใบที่ตัดสินด้วยกำไรสุทธิ", lambda g: g.get("data") == "unseen" and g.get("role") != "profit"),
    ("ใบกำไรต้องมีกติกาเทรดที่ตรึง", lambda g: g.get("role") == "profit" and not str(g.get("rule") or "").strip()),
    ("ใบกำไรต้องวัดโอกาสพบกำไรสุทธิก่อนเปิดผล", lambda g: g.get("role") == "profit" and not (num(g.get("power")) and 0 < g["power"] <= 1)),
    ("ใบคัดต้องมีจุดคุ้มทุนและขนาดที่จับได้", lambda g: g.get("role") == "screen" and not (num(g.get("breakeven")) and num(g.get("detect")) and g["breakeven"] > 0 and g["detect"] > 0)),
    ("ยังมีใบที่พบสัญญาณแต่ยังไม่ได้ตอบเรื่องกำไร", lambda g: g.get("role") == "screen" and g.get("debts") != []),
]
def may_test(g): return next((w for w, bad in RULES if bad(g)), "")
def verdict(g, rel, net):
    """rel = เกณฑ์ความสัมพันธ์ผ่าน · net = เกณฑ์กำไรสุทธิผ่าน (None = ไม่ได้วัด)"""
    if g["role"] == "profit": return "PROFIT" if net is True else "NO-PROFIT" if net is False and num(g.get("power")) and g["power"] >= NEED else "UNANSWERED"
    return "SCREEN-ONLY" if rel else "NOT-FOUND"
def walk():
    bad, n, opened = set(), 0, 0
    for role, data, rule, pw, det, be, debts in itertools.product(("profit", "screen", None, "tool"), ("seen", "unseen", None), ("กติกา", "", None), (.9, .8, .79, None, "0.9", True, float("nan")), (.02, 0, None), (.03, 0, None), ([], ["DE-1"], None)):
        g = dict(role=role, data=data, rule=rule, power=pw, detect=det, breakeven=be, debts=debts); n += 1
        if may_test(g): continue
        opened += 1
        if data == "unseen" and role != "profit": bad.add("ใช้ข้อมูลใหม่กับใบที่ไม่ตัดสินด้วยกำไร")
        if role == "profit" and (not rule or pw not in (.9, .8, .79) or isinstance(pw, bool)): bad.add("ใบกำไรที่ไม่มีกติกาหรือไม่ได้วัดความไวเปิดผลได้")
        if role == "screen" and (debts != [] or not det or not be): bad.add("ใบคัดที่ไม่มีต้นทุนหรือมีหนี้ค้างเปิดผลได้")
        if role not in ("profit", "screen") or data is None: bad.add("ไม่บอกเป้าหมายแต่เปิดผลได้")
        for rel, net in itertools.product((True, False), (True, False, None)):
            if (verdict(g, rel, net) == "PROFIT") != (role == "profit" and net is True): bad.add("เขียนว่ากำไรทั้งที่กำไรสุทธิไม่ผ่าน")
            if verdict(g, rel, net) == "NO-PROFIT" and not (net is False and pw in (.9, .8)): bad.add("เขียนว่าไม่มีกำไรทั้งที่ไวไม่พอหรือไม่ได้วัด")
    return n, opened, bad
def selftest():
    ok = []
    def t(s, c): ok.append(bool(c)); print("  OK " if c else "  BAD", s)
    n, o, b = walk(); t(f"ไล่ {n} กรณี เปิดผลได้ {o} · ผิดกติกา {sorted(b)}", not b and o)
    for i in range(len(RULES)):
        x = RULES.pop(i); b = walk()[2]; RULES.insert(i, x); t(f"ถอด \"{x[0]}\" แล้วจับได้ {sorted(b)[:1]}", b)
    now = {"DE-2": dict(role="screen", data="unseen"), "DC-2": dict(role="screen", data="unseen"), "EV-2": dict(role="screen", data="unseen"), "MS-2": dict(role="screen", data="unseen")}
    for k, g in now.items(): t(f"{k} ตามแผนเดิมถูกปิดกั้น: {may_test(g)}", may_test(g))
    print(f"[goal_gate] {'ALL PASS' if all(ok) else 'FAIL'} ({sum(ok)}/{len(ok)})"); return 0 if all(ok) else 1
if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else (print(__doc__) or 2))
```
