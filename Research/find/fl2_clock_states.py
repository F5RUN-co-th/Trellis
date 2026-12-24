"""FL-2: ไล่ทุกลำดับเหตุการณ์ของ judge_days และ judge_jump (predicate ตัวที่ด่านใช้จริง) · usage: python fl2_clock_states.py <โฟลเดอร์ Scripts>
วันหนึ่ง: ความจริง ok / ผิด / ไม่ชัด และไฟล์มาในรอบ 1, รอบ 2, เครือข่ายล้มรอบ 1 แล้วมารอบ 2 หรือไม่มาเลย = 10 แบบ · 5 วัน · 2 รอบ · รวมทั้งปีต่อชั่วโมง 3 แบบ · MISS = 2"""
import sys, itertools; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import fl2_confirm as C
C.MISS = 2; T = ("ok", "ผิด", "ไม่ชัด"); E = [(x, a) for x in T for a in ("1", "2", "ล้ม")] + [("ไม่มี", "ไม่เลย")]; n = 0; bad = {}
def at(e, k): x, a = e; return x if a == "1" or (k == 2 and a != "ไม่เลย") else "ล้ม" if a == "ล้ม" else "ไม่มี"
def note(k, c):
    if c: bad[k] = bad.get(k, 0) + 1
for D in itertools.product(E, repeat=5):
    for h in T:
        n += 1; S = [[at(e, k) for e in D] for k in (1, 2)]; r = [C.judge_days(s, [h]) for s in S]; gap = ["1" * 3 in "".join("0" if x == "ok" else "1" for x in s) for s in S]
        note("เห็นวันที่ผิดแล้วไม่ได้ผล 1", any(("ผิด" in s or h == "ผิด") != (v == 1) for s, v in zip(S, r)))
        note("เคยผิดแล้วรอบหลังไม่ผิด", r[0] == 1 and r[1] != 1)
        note("ผ่านทั้งที่ขาดเกิน MISS หรือไม่มีวันชี้ชัด", any(v == 0 and (g or "ok" not in s) for v, g, s in zip(r, gap, S)))
        note("ผ่านทั้งที่ยังมีเครือข่ายล้ม", any(v == 0 and "ล้ม" in s for v, s in zip(r, S)))
        note("ผ่านแล้วรอบหลังตกโดยไม่มีวันผิดใหม่", r[0] == 0 and r[1] != 0 and "ผิด" not in S[1])
        note("ไม่มีเหตุแต่ไม่ผ่าน", any(v != 0 and not g and "ok" in s and "ผิด" not in s and "ล้ม" not in s and h != "ผิด" for v, g, s in zip(r, gap, S)))
        note("ไฟล์มาครบแล้วยังค้างที่ 3", r[1] == 3)
        note("ผลขึ้นกับลำดับเวลาเมื่อไม่ใช่เรื่องช่วงขาด", any(C.judge_days(s[::-1], [h]) != v for s, v in zip(S, r)))
m = 0
for k in range(5):
    for G in itertools.product(T, repeat=k):
        for Y in ({}, {1: 0}, {1: 2, 2: 9}, {1: 3, 2: 9}): m += 1; v = C.judge_jump(list(G), Y); note("jump", v != (1 if "ผิด" in G else 0 if G and all(x == "ok" for x in G) and Y and min(Y.values()) >= 3 else 4))
print(f"judge_days {n} ลำดับ · judge_jump {m} แบบ · ผิด invariant {bad or 0}\n[states] {'FAIL' if bad else 'PASS'}"); sys.exit(1 if bad else 0)
