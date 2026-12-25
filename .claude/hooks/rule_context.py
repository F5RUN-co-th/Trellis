#!/usr/bin/env python3
"""rule_context.py — SubagentStart: ใส่เป้าหมายของวินและกฎค้นก่อนหาให้ทุก subagent ก่อนเริ่ม (ไม่ขึ้นกับว่าใครจะเปิดไฟล์)"""
import json
GOAL = "เป้าหมายของวิน (ห้ามแปล ห้ามย่อ): เริ่มทุน $100 → (1) อยู่รอด (2) ทำกำไรได้มาก (3) เข้าเทรดได้ทุกเมื่อที่เห็นโอกาส · แก้ที่ Root Cause ไม่ใช่ Symptom"
RULE = "ค้นก่อนหา บันทึกหลังจบ (วินสั่ง 2026-12-26): งานวิจัยทุกชนิดต้องอ่านคำถามในสมุดก่อน (python Scripts/register_find.py --questions แล้วค้นด้วยคำค้น) · เคยตอบแล้ว = ใช้คำตอบเดิม หรือบอกว่าครั้งนี้ต่างตรงไหน · จบแล้วบันทึกทุกครั้ง รวมที่ไม่พบหรือหยุดกลางทาง (agent ที่ห้ามแก้ไฟล์: ส่งแถวที่ควรบันทึกมาในรายงาน) · ไม่มี = SE ให้ FAIL"
print(json.dumps({"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": GOAL + " || " + RULE}}, ensure_ascii=True))
