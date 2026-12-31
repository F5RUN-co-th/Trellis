"""ไล่ทุกแบบของกติกาสามราคา (r29_worth_plan.md §11.2) เทียบกับตารางที่เขียนแยกจาก worth.py · ไม่ใช้ราคาทอง · usage: test_prices.py
1. worth.final: ฐาน 4 × 3 × 4 แบบ คูณราคาอื่นทุกแบบ รวมไม้น้อย ค่าว่าง และ nan   2. run29.judge → worth.final: ไม้ในโอกาส × ไม้ที่ข้าม   3. run29.passed   4. โค้ดผิดโดยตั้งใจต้องถูกจับทุกตัว"""
import itertools, os, sys
from types import SimpleNamespace as NS
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run29 as R, worth as V
Y, N, U, NAN = V.G.YES, V.G.NO, V.G.UNK, float("nan")
PROVEN, UNSURE, LOSS, SAME, NEVER = "มีกำไรจริง", "บอกไม่ได้", "ไม่มีกำไร", R.SAME, "ยังไม่ได้ตรวจ"
BASE = dict(n=7000, days=1500, each=.5, late=.5, miss=None, short=0, starts=72, group={}, steady=V.STEADY, untagged=0, income=[300., 500., 700.])
REST = [*itertools.product((30, 900), (PROVEN, UNSURE, LOSS, SAME), (Y, N, U), (Y, N, U, NEVER), (.2, 0., -.2, NAN), (.2, 0., -.2, NAN, None)), *itertools.product((0, 1, 29, None), (PROVEN, None), (Y, None), (Y, None), (.2, NAN), (.2, None))]
KEYS = ("days", "real", "chance", "skip", "each", "late")
FIX = ((900, PROVEN, Y, Y, .2, .2), (900, UNSURE, Y, U, .1, .1), (5, PROVEN, Y, Y, .2, .2), (900, LOSS, Y, Y, .2, .2))              # คำตอบของอีกราคาหนึ่ง: ครบ ยังพิสูจน์ไม่ได้ ไม้น้อย ไม่มีกำไร


def table(base, rest):
    """คำตอบที่ถูกตามตาราง §11.2 เขียนจากแผน ไม่ได้มาจากโค้ด → "หยุด" หรือ (วินเลือกได้, ถึงเป้าครบ)"""
    real, chance, skip = base
    if real != PROVEN: return False, False
    pick, full = chance == Y and skip != N, chance == Y and skip == Y
    for days, real, chance, skip, each, late in rest:
        if days is None: return "หยุด"
        if days < 30: pick = False; continue
        if any(x is None or x != x for x in (real, chance, skip, each, late)): return "หยุด"
        if not (each > 0 and late > 0 and real in (PROVEN, UNSURE) and chance != N and skip != N): pick = False
        if not (real == PROVEN and chance == Y and skip == Y): full = False
    return pick, pick and full


def got(M, base, rest):
    try: f = M.final(dict(BASE, **dict(zip(("real", "chance", "skip"), base))), {n: dict(zip(KEYS, x), n=x[0]) for n, x in zip(("ต่ำ25", "สูง25"), rest)})
    except SystemExit: return "หยุด"
    return f["pick"], f["full"]


def every(M, bases, rest=REST, first=False):
    """→ (จำนวนแบบ, แบบที่ไม่ตรงตาราง) · ราคาอื่นหนึ่งค่าไล่ทุกแบบ อีกค่าใช้สี่แบบใน FIX สลับที่กัน"""
    n, bad = 0, []
    for b in bases:
        for x in rest:
            for y in FIX:
                for z in ((x, y), (y, x)):
                    n += 1; w, g = table(b, z), got(M, b, z)
                    if w != g:
                        bad.append((b, z, "ตาราง", w, "โค้ด", g))
                        if first: return n, bad
    return n, bad


WRONG = (("ยุบสองช่องเป็นช่องเดียว", 'if r["skip"] == G.NO: stop', 'if r["skip"] != G.YES: stop'), ("ผ่อนไม้ในโอกาสแทนไม้ที่ข้าม", 'if r["chance"] != G.YES:', 'if r["chance"] == G.NO:'), ("ไม้ที่ข้ามบอกไม่ได้แต่ถึงเป้าครบ", 'if r["skip"] not in (G.YES, G.NO)', 'if r["skip"] not in (G.YES, G.NO, G.UNK)'), ("สูตรเดี่ยวถึงเป้าครบ", 'if r["skip"] not in (G.YES, G.NO)', 'if r["skip"] not in (G.YES, G.NO, UNSEEN)'), ("ไม่ดูว่าข้ามไม้มีกำไรจริง", 'if r["skip"] == G.NO: stop', 'if False: stop'),
         ("ป้ายราคาแบบเดิม", '(not sure and not v["real"].startswith(UNSURE), v["real"])', '(not sure, v["real"])'), ("ไม่ตรวจกำไรเฉลี่ย", '(v["each"] <= 0,', '(False,'), ("ไม่ตรวจเข้าช้า", '(v["late"] <= 0,', '(False,'), ("ไม่ตรวจราคา +25%", "(others or {}).items()]", "[*(others or {}).items()][:1]]"), ("ไม่ตรวจราคา −25%", "(others or {}).items()]", "[*(others or {}).items()][1:]]"), ("ไม่ตรวจ 30 วัน", 'if v["days"] < FEW: return', "if False: return"), ("ค่าว่างนับว่าผ่าน", "if gone: raise", "if False: raise"),
         ("ถึงเป้าครบดูราคาฐานอย่างเดียว", "[x for _, b in far for x in b]", "[]"), ("ราคาอื่นข้ามไม้มีกำไรแล้วยังเลือกได้", '(v["skip"] == G.NO,', "(False,"), ("ราคาอื่นไม้ในโอกาสไม่ผ่านแล้วยังเลือกได้", '(v["chance"] == G.NO,', "(False,"), ("ดูราคาอื่นทั้งที่ฐานไม่มีกำไรจริง", 'if r["real"] == REAL else []; flip', "if True else []; flip"), ("30 วันนับ 30 เป็นไม่ถึง", 'v["days"] < FEW', 'v["days"] <= FEW'))


def judge():
    """ไม้ในโอกาสสามคำตอบ × ไม้ที่ข้ามสี่คำตอบ เดินผ่าน run29.judge ตัวจริงถึง worth.final"""
    keep = {k: getattr(R, k) for k in ("goal", "passed", "record")}; bad = []; m = 60; tr = [[k, k, 1, .5, .11 + .01 * (k % 2), .22 + .01 * (k % 2), 0, 0, 0, 0, 1.] for k in range(m)]; w = NS(desk=NS(day=np.arange(m)), fresh=np.zeros(m, bool)); s = dict(R.score(w, tr), late=[1., 1.])
    try:
        for c, k in itertools.product((Y, N, U), (Y, N, U, NEVER)):
            R.goal = lambda *a, **z: ("", [], {"1": U, "2": Y, "3": c}, None); R.passed = lambda *a: (k, "", dict(n=3)); R.record = lambda w, tags, tr, first, real, lo, hi, chance, got, late, skip, miss: dict(BASE, real=real, chance=chance, skip=skip, miss=miss, late=late)
            j = R.judge(w, tr, {}, dict(s), C=[{}], tags=1); f = V.final(j["worth"]); g = f["pick"], f["full"]; want = table((PROVEN, c, k), ()); bad += [] if g == want and j["goal"]["3"] == c and j["worth"]["late"] == 1. else [("judge", c, k, want, g)]
    finally: [setattr(R, k, v) for k, v in keep.items()]
    return bad


def skipped():
    """run29.passed: ไม่มีไม้ที่ข้าม · ไม้น้อย · ข้ามไม้มีกำไร · ข้ามไม้ขาดทุน · โอกาสที่ไม่เห็นมีกำไรจริงจากการลองตามแท่ง 5 นาที"""
    n = 400; w = NS(desk=NS(day=np.arange(n)), t=np.arange(n), P=np.ones((4, n)), cap=NS(next=lambda q: q + 10 ** 6)); bad = []; row = lambda k, g: [k, k, 1, g, g - .39, g - .28, 0]; rec = lambda s, m: V.missed(dict(skip=s, miss=m, years_=6.))
    def fill(up): return NS(raw=lambda q, z, kind: (np.ones(len(q), bool), None, {v: tuple(np.full(len(q), x) for x in (v * up, v * up - .39, v * up - .28)) + (q.astype(int), None) for v in (1, -1)}, None, None))
    for name, shadow, op, want, text in (("ไม่มีไม้ที่ข้าม", [], [], Y, "ไม่มีไม้ที่ข้าม"), ("ข้าม 5 ไม้", [row(k, 1.) for k in range(5, 10)], [], U, "คิดขอบไม่ได้"), ("ข้ามไม้มีกำไร", [row(k, 1. + k % 2 * .1) for k in range(5, 105)], [], N, "มีกำไรจริง"), ("ข้ามไม้ขาดทุน", [row(k, -1. + k % 2 * .1) for k in range(5, 105)], [], Y, "ไม่มีกำไรจริง (100"), ("ข้ามไม้ก้ำกึ่ง", [row(k, .3 + k % 2 * 2 - 1) for k in range(5, 105)], [], U, "จึงจะจับได้ 80%"), ("ลองแท่ง 5 นาทีมีกำไร", [], [(k, k + 1, 1, "ไม่มีสัญญาณ") for k in range(100, 200)], N, "มีกำไรจริง"), ("ลองแท่ง 5 นาทีขาดทุน", [], [(k, k + 1, 1, "ไม่มีสัญญาณ") for k in range(100, 200)], Y, "ไม่มีไม้ที่ข้าม")):
        say, long, m = R.passed(w, fill(.1 if "ขาดทุน" in name else 1.), [row(0, 1.)], shadow, op); t = rec(say, m); bad += [] if say == want and text in t and "nan" not in t + long and m["n"] == len(shadow) else [("passed", name, want, say, m, t)]
    for name, tr, want in (("ชน stop ในแท่งเข้าเดียวกับ C", [[20, 20]], 0), ("ออกก่อนแท่งเข้าของ C", [[10, 15]], 1), ("ออกในแท่งเข้าของ C", [[10, 20]], 1), ("ถืออยู่", [[10, 30]], 0), ("ยังไม่มีไม้", [], 1), ("ออกแล้วเข้าใหม่ในแท่งเดียวกับ C", [[10, 20], [20, 20]], 0)):
        m = R.passed(w, fill(1.), [[a, b, 1, 1., .61, .72, 0] for a, b in tr], [row(20, 1.)], [])[2]; bad += [] if m["n"] == want else [("passed แท่งเดียวกัน", name, want, m)]
    return bad


if __name__ == "__main__":
    src = open(V.__file__, encoding="utf-8").read().split("# ---------- ไม้ที่คิดเลขมือได้ ----------")[0]; n, bad = every(V, itertools.product((PROVEN, UNSURE, LOSS, SAME), (Y, N, U), (Y, N, U, NEVER))); print(f"ไล่ {n} แบบ ไม่ตรงตาราง {len(bad)}", *bad[:5], sep="\n", flush=True)
    a, b = judge(), skipped(); print(f"judge → final 12 แบบ ไม่ตรง {a} · passed 13 กรณี ไม่ตรง {b}", flush=True); bad += a + b
    for name, x, y in WRONG:
        assert src.count(x) == 1, (name, src.count(x)); D = {"__name__": "wrong", "__file__": V.__file__}; exec(compile(src.replace(x, y), name, "exec"), D); _, z = every(NS(**D), itertools.product((PROVEN, UNSURE), (Y, U, N), (Y, U, NEVER, N)), REST, True); print("โค้ดผิด", name, "จับได้" if z else "จับไม่ได้", flush=True); bad += [] if z else [name]
    print("PRICES", "FAIL" if bad else "PASS"); sys.exit(1 if bad else 0)
