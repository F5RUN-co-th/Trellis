"""alarm_size.py : D4 before gold: how often the alarm (0.5, 5) comes within 250 days with a trade, when the daily result of the model falls by so many SD. Made-up daily results, mean and SD taken from the 20, 40 or 60 guard days with a trade as in D4. Writes alarm_size.md
The same random numbers for every drop, so the share cannot fall when the drop grows; drop 0 = false alarms"""
import os, sys
import numpy as np
import more as M
DROPS, RUNS, LONG = (0, .05, .1, .2, .5, 1), 2000, 250


def share(draw, guard, runs=RUNS, seed=11):
    g = np.random.default_rng(seed); first = {d: [] for d in DROPS}
    for _ in range(runs):
        a, x = draw(g, guard), draw(g, LONG)
        for d in DROPS: k = M.cusum(x - d, a.mean(), a.std()); first[d].append(None if k < 0 else k + 1)          # every made-up day has a trade: the place counts from 0, the day from 1
    return {d: M.seen(f, LONG) for d, f in first.items()}


def main():
    sd3 = 3 ** .5; L = ["# D4: สัญญาณเตือนไวแค่ไหน (ตัวเลขสุ่ม ไม่ใช่ทองจริง)", "", f"สัดส่วนที่เตือนภายใน {LONG} วันที่มีไม้ · {RUNS} รอบต่อช่อง · ลดลง 0 = เตือนผิด · เกณฑ์ 0.5 และ 5 ตั้งก่อนเห็นตารางนี้และไม่เปลี่ยน", "", "| ผลรายวัน | วันที่มีไม้ในช่วงกัน | " + " | ".join(f"ลด {d:g} SD" for d in DROPS) + " | เล็กสุดที่เตือนครบ 80% |", "|---|---|" + "---|" * (len(DROPS) + 1)]; bad = 0
    for name, draw in (("ปกติ", lambda g, n: g.normal(0, 1, n)), ("มีวันสุดโต่งบ่อย (Student t 3)", lambda g, n: g.standard_t(3, n) / sd3)):
        for guard in (20, 40, 60): r = share(draw, guard); v = list(r.values()); bad += v != sorted(v); L.append(f"| {name} | {guard} | " + " | ".join(f"{x:.0%}" for x in v) + f" | {M.smallest({d: x for d, x in r.items() if d})} |")
    L += ["", "**อ่านผล D4:** ถ้าทองไม่พบว่าสอนใหม่เมื่อเตือนดีกว่า คำตอบใช้ได้เฉพาะการเปลี่ยนตั้งแต่ขนาดในช่องสุดท้าย · สัญญาณเตือนผิดบ่อยแม้ไม่มีอะไรเปลี่ยน จึงห้ามอ่านจำนวนครั้งที่เตือนว่าเป็นจำนวนครั้งที่ตลาดเปลี่ยน"]
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "alarm_size.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n"); print("\n".join(L[6:12])); print("ALARM", "FAIL: a share falls when the drop grows" if bad else "PASS"); return bool(bad)


if __name__ == "__main__": sys.exit(int(main()))
