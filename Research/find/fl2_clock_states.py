"""FL-2: ไล่ทุกลำดับเหตุการณ์ของด่าน direct ด้วย judge_days และ settle ตัวที่ด่านใช้จริง · usage: python fl2_clock_states.py <โฟลเดอร์ Scripts>
สัปดาห์หนึ่ง: ความจริง ok / ผิด / ไม่ชัด × ไฟล์มารอบ 1, มารอบ 2, หรือล้มรอบ 1 แล้วมารอบ 2 · ไม่มีไฟล์เลย · ล้มทุกรอบ · เห็นว่าผิดในรอบ 1 แล้วไฟล์ที่มาเพิ่มทำให้ไม่ชัด = 12 แบบ · 4 สัปดาห์
ต้นทางล่ม (ตั้งแต่สัปดาห์ที่ j ไม่ถูกถาม): ไม่ล่ม · เฉพาะรอบ 1 · ทุกรอบ · หน้าต่างรายชั่วโมง ok / ผิด / ไม่ชัด / ไม่มี · รันวันละรอบ และรันซ้ำวันเดียวกัน · ย่อ MISS = 1, PATIENT = 2, LAST = 4"""
import sys, itertools; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import fl2_confirm as C
C.MISS, C.PATIENT, C.LAST = 1, 2, 4; T = ("ok", "ผิด", "ไม่ชัด"); E = [(x, a) for x in T for a in ("1", "2", "ล้ม2")] + [("ไม่มี", "-"), ("ล้ม", "-"), ("กลับ", "-")]; n = 0; bad = {}
def at(e, k):
    x, a = e
    if x == "กลับ": return "ผิด" if k == 1 else "ไม่ชัด"
    return x if a in ("1", "-") or k > 1 else "ล้ม" if a == "ล้ม2" else "ไม่มี"
def note(k, c):
    if c: bad[k] = bad.get(k, 0) + 1
for D in itertools.product(E, repeat=4):
    raw = {k: [at(e, k) for e in D] for k in (1, 2)}
    for j, always in ((9, 0), (0, 0), (2, 0), (3, 0), (0, 1), (2, 1), (3, 1)):
        for h in ("ok", "ผิด", "ไม่ชัด", "ไม่มี"):
            for days in ((1, 2, 3, 4), (1, 1, 1, 2, 3, 4)):
                n += 1; stop = False; R = []
                for i, k in enumerate(days):
                    s = raw[1 if i == 0 else 2]; s = [("ไม่ถาม" if w >= j and x == "ล้ม" or w >= j and x == "ไม่มี" else x) for w, x in enumerate(s)] if always or i == 0 else s; v = C.settle([C.judge_days(s, [h], k >= C.PATIENT), 0], stop, k); gap = "11" in "".join("0" if x == "ok" else "1" for x in s)
                    note("เห็นว่าผิดแล้วไม่หยุด", ("ผิด" in s or h == "ผิด") and v != 1); note("เคยหยุดแล้วกลับมาผ่าน", stop and v != 1); note("ผ่านทั้งที่มีช่วงขาด วันที่ไม่ถูกถาม หรือชั่วโมงไม่ชัด", v == 0 and (gap or "ok" not in s or "ไม่ถาม" in s or h != "ok")); note("ผ่านก่อนครบกำหนดทั้งที่ยังล้ม", v == 0 and "ล้ม" in s and k < C.PATIENT)
                    note("หยุดโดยไม่มีเหตุ", v == 1 and not stop and "ผิด" not in s and h != "ผิด" and k < C.LAST); note("หลักฐานครบแต่ไม่ผ่าน", v != 0 and not stop and not gap and "ok" in s and not {"ผิด", "ล้ม", "ไม่ถาม"} & {*s} and h == "ok"); note("3 โดยไม่มีเครือข่ายล้ม หรือหลังครบกำหนด", v == 3 and (not {"ล้ม", "ไม่ถาม"} & {*s} or k >= C.PATIENT)); stop |= v == 1; R.append(v)
                note("ค้าง: ครบวันสุดท้ายแล้วยังไม่จบ", R[-1] not in (0, 1))
m = 0
for k in range(5):
    for G in itertools.product(("ok", "ผิด"), repeat=k):
        for Y in ({}, {1: 0}, {1: 2, 2: 9}, {1: 3, 2: 9}): m += 1; v = C.judge_jump(list(G), Y); note("jump", v != (1 if "ผิด" in G else 0 if G and Y and min(Y.values()) >= 3 else 4))
c = 0
for r in itertools.product((0, 1, 3, 4), repeat=2):
    for s in (False, True):
        for k in range(1, 6): c += 1; v = C.settle(list(r), s, k); note("settle สองคู่", v != (1 if s or 1 in r or (max(r) and k >= C.LAST) else 3 if 3 in r else max(r)))
print(f"direct {n} ลำดับ · jump {m} แบบ · settle {c} แบบ · ผิด invariant {bad or 0}\n[states] {'FAIL' if bad else 'PASS'}"); sys.exit(1 if bad else 0)
