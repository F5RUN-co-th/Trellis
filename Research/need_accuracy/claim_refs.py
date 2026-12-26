# ค้นทุกที่ที่อ้าง claim ซึ่ง LEDGER มีหมายเหตุแก้ แต่ที่นั้นยังไม่มีหมายเหตุ · python -X utf8 Research/need_accuracy/claim_refs.py [วันที่ 2026-12-27] · ทุกแถวที่พิมพ์ต้องเปิดอ่านและแก้ หรือเขียนเหตุที่ไม่ต้องแก้ใน .out
import re, sys
day = sys.argv[1] if len(sys.argv) > 1 else "2026-12-27"; short = f"{int(day[8:])} ธ.ค."; L = open("Plan/TRELLIS-010_LEDGER.md", encoding="utf-8").read().split("\n"); cur, fixed, top = None, set(), next(i for i, l in enumerate(L) if re.match(r"#+ .*CLAIM-\d{4}", l))
for l in L[top:]:
    m = re.match(r"#+ .*CLAIM-(\d{4})", l); cur = m[1] if m else cur
    if f"แก้ {day}" in l: fixed.add(cur)
print("claim ที่แก้", len(fixed), " ".join(sorted(fixed))); n = 0
for f, rows in (("LEDGER ส่วนสรุป", L[:top]), *((p, open(p, encoding="utf-8").read().split("\n")) for p in ("Research/RESEARCH_REGISTER.md", "Plan/TRELLIS-010_goal_system.md", "Plan/TRELLIS-010_continuous_tracker.md", "Plan/TRELLIS-010_card_IN2_combo.md", "Research/need_accuracy/r11_plan.md"))):
    for i, l in enumerate(rows, 1):
        hit = sorted(c for c in fixed if re.search(rf"(?<!\d){c}(?!\d)", l))
        if hit and day not in l and short not in l: n += 1; print(f"{f}:{i} [{' '.join(hit)}] {l[:170]}")
print("ที่อ้างแต่ยังไม่มีหมายเหตุ", n)
