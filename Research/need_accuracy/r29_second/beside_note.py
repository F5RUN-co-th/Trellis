"""Two numbers Win sees beside the list (YD-05, rows Y1-01 and Y1-05 of the open items). Report only: no answer, order or label changes.
usage: beside_note.py list <folder of the opening>      after second and counts agree, from the clone of the opening day
       beside_note.py try <folder with systems.json and table.csv of a rehearsal>      made prices
       beside_note.py --selftest [wrong]
(1) every system that is "cannot tell" at $0.39: mean and lower bound at $0.28. lower bound = the one at $0.39 + (mean at $0.28 - mean at $0.39); the error comes from the profit before costs, so the distance is the same.
    When the bound at $0.39 is the one without the first hour of the week, the two means still come from all trades (small difference, written in the output).
(2) the money each system, and each single formula with a real profit, needs: capital() of r10_capital_fn.py, at most 2% chance to lose it all within 5 years at 0.01 lot, trades taken as independent. Not a reason to drop anything."""
import csv, json, math, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "r29"), os.path.join(HERE, "..", "..", "..", "Scripts")]
from r10_capital_fn import capital, ruin
UNSURE, WON = "บอกไม่ได้", "มีกำไร"


def money(m, s, per):
    if not (math.isfinite(m) and math.isfinite(s) and s > 0): return "คิดไม่ได้ (ไม้น้อยเกินไป)"
    c = capital(m, s, per); return "ไม่มีทุนใดพอ (กำไรเฉลี่ยไม่เกินศูนย์)" if math.isinf(c) else "เกิน $100,000" if c > 1e5 else f"${c:,.0f}"


def lines(S, T):
    """S = systems of systems.json · T = rows of table.csv, both at the base price"""
    out = ["กำไรเฉลี่ยและขอบล่างที่ $0.28 ของระบบที่บอกไม่ได้ · ต่อไม้ 0.01 lot ปี 2015–2020 หลังต้นทุน ยังไม่หักค่าเครื่อง · ไม่เปลี่ยนคำตอบ:"]; n = 0
    for k, x in S.items():
        if not x["real"].startswith(UNSURE) or x["n"] == 0: continue
        n += 1; b = x.get("lo39")                                # a system with trades on fewer than 30 days has no lo39 at all (run29.judge), one with a single trade has no mean
        if not math.isfinite(x["net"]): out.append(f"- ระบบ {k}: {x['n']} ไม้ น้อยเกินกว่าจะคิดค่าเฉลี่ย · ยังไม่ผ่านที่ $0.39"); continue
        out.append(f"- ระบบ {k}: ที่ $0.39 เฉลี่ย ${x['net']:+.3f} · ที่ $0.28 เฉลี่ย ${x['low']:+.3f}" + (f" ขอบล่าง ${b + x['low'] - x['net']:+.3f}" if b is not None and math.isfinite(b) else " ขอบล่างไม่มี (ไม้ไม่พอ)") + " · ยังไม่ผ่านที่ $0.39")
    if not n: out.append("- ไม่มีระบบที่บอกไม่ได้")
    out.append("  ขอบล่างที่ $0.39 บางตัวมาจากชุดที่ไม่นับชั่วโมงแรกของสัปดาห์ แต่ส่วนต่างกำไรเฉลี่ยคิดจากไม้ทั้งหมด เลขจึงคลาดได้เล็กน้อย")
    out.append("ทุนที่ต้องมีต่อ 0.01 lot ให้โอกาสหมดใน 5 ปีไม่เกิน 2% · ถือว่าไม้ไม่ขึ้นต่อกัน ไม้ที่แพ้ติดกันจริงต้องใช้มากกว่านี้ · ยังไม่หักค่าเครื่อง · คิดจากกำไรเฉลี่ยที่วัดได้ ซึ่งมักสูงกว่าจริงในตัวที่ถูกเลือกเพราะกำไร ทุนจริงจึงอาจต้องมากกว่า · ไม่ใช้ตัดสิทธิ์:"); rows = [(f"ระบบ {k} ({x['real']})", x, x["n"] / x["worth"]["years_"]) for k, x in S.items() if x["n"]]
    for r in T:
        if r["real"].startswith(WON): rows.append((f"{r['name']} {r['way']} ({r['real']})", {k: float(r[k]) for k in ("net", "low", "sd")}, float(r["n"]) / float(r["years"])))
    wide = lambda v: f" แกว่ง ${v:.2f} ต่อไม้" if math.isfinite(v) else ""
    for name, x, per in rows: out.append(f"- {name}: {per:,.0f} ไม้ต่อปี{wide(x['sd'])} · ที่ $0.39 {money(x['net'], x['sd'], per)} · ที่ $0.28 {money(x['low'], x['sd'], per)}")
    return out


def read(d):
    with open(os.path.join(d, "systems.json"), encoding="utf-8") as f: S = json.load(f)
    with open(os.path.join(d, "table.csv"), encoding="utf-8-sig", newline="") as f: return S["field"], S["systems"], list(csv.DictReader(f))


def listing(out):
    import ga1_open as G, pick_note as N
    j = G.started(out); N.reviewed(j); after = os.path.join(os.path.dirname(os.path.abspath(out)), "ga1_after")
    for k in ("second", "counts"):
        if not os.path.exists(os.path.join(after, k + ".ok")): raise SystemExit(f"STOP {k} has not agreed yet")
    return show(G.home(out, "ฐาน"))


def show(d): field, S, T = read(d); print("\n".join(f"[{field}] {x}" for x in lines(S, T))); return 0


def selftest(loud=True):
    bad = []; ok = lambda t, c: (None if c else bad.append(t), print("  ok " if c else "  FAIL", t) if loud else None); x = lambda real, net, low, lo, n=600: dict(real=real, n=n, net=net, low=low, lo39=lo, sd=5., worth=dict(years_=6.))
    S = {"S": x("บอกไม่ได้", .10, .21, -.05), "B": x("มีกำไรจริง", .4, .5, .1), "A": x("ไม่มีกำไร", -.2, -.1, -.5), "S0": x("บอกไม่ได้", .02, .12, None), "B0": x("บอกไม่ได้ (ไม่มีไม้)", 0, 0, None, 0), "FEW": x("บอกไม่ได้ (ไม้น้อยกว่า 30 วัน)", .3, .4, None, 20), "ONE": x("บอกไม่ได้ (ไม้น้อยกว่า 30 วัน)", math.nan, math.nan, None, 1)}; S["ONE"]["sd"] = math.nan; del S["FEW"]["lo39"], S["ONE"]["lo39"]; T = [dict(name="F1", way="ตาม", real="มีกำไรจริง", n="900", years="9", net=".5", low=".6", sd="4"), dict(name="F2", way="สวน", real="บอกไม่ได้", n="900", years="9", net=".5", low=".6", sd="4")]
    try: L = lines(S, T)
    except Exception as e: L = [repr(e)]
    one = lambda a, b="": [y for y in L if (y.startswith(f"- {a}:") or y.startswith(f"- {a} (")) and b in y]
    ok("bound at $0.28 moves by the difference of the means", len(one("ระบบ S", "ขอบล่าง")) == 1 and "เฉลี่ย $+0.100" in one("ระบบ S", "ขอบล่าง")[0] and "เฉลี่ย $+0.210 ขอบล่าง $+0.060" in one("ระบบ S", "ขอบล่าง")[0]); ok("the sentence says it does not pass at $0.39", all("ยังไม่ผ่านที่ $0.39" in y for y in one("ระบบ S", "ขอบล่าง") + one("ระบบ S0", "ขอบล่าง")) and one("ระบบ S0", "ขอบล่างไม่มี"))
    ok("only systems that cannot tell are in the first part", not one("ระบบ B", "ขอบล่าง") and not one("ระบบ A", "ขอบล่าง")); ok("no trades: no line", not one("ระบบ B0")); ok("single formulas: only with a profit", len(one("F1 ตาม")) == 1 and not one("F2 สวน"))
    ok("a system on fewer than 30 days has no bound and does not stop the list", len(one("ระบบ FEW", "ขอบล่างไม่มี")) == 1 and len(one("ระบบ FEW", "ไม้ต่อปี")) == 1); ok("one trade: no mean and no capital of $0", len(one("ระบบ ONE", "น้อยเกินกว่าจะคิดค่าเฉลี่ย")) == 1 and "คิดไม่ได้" in "".join(one("ระบบ ONE", "ไม้ต่อปี")) and "nan" not in "".join(L) and "ที่ $0.39 $0" not in "".join(L))
    ok("each capital carries the answer, and the warnings are there", "(มีกำไรจริง)" in "".join(one("F1 ตาม")) and "(มีกำไรจริง)" in "".join(one("ระบบ B", "ไม้ต่อปี")) and "มักสูงกว่าจริง" in "".join(L) and "ชั่วโมงแรกของสัปดาห์" in "".join(L))
    c = capital(.4, 5., 100.); ok("the capital has 2% at five years of trades, by the written formula", abs(ruin(.4, 5., 500., c) - .02) < 1e-6 and any(f"ที่ $0.39 ${c:,.0f} " in y for y in one("ระบบ B", "ทุน") + one("ระบบ B", "ไม้ต่อปี"))); ok("trades per year come from the years of the cell", "100 ไม้ต่อปี" in "".join(one("F1 ตาม")) and "100 ไม้ต่อปี" in "".join(one("ระบบ B")))
    import random; g = random.Random(7); C = capital(.9, 5., 40.); dead = 0
    for _ in range(4000):
        m = C
        for _ in range(200):
            m += g.gauss(.9, 5.)
            if m <= 0: dead += 1; break
    ok(f"drawn trades end at nothing about as often as the formula says ({dead / 4000:.4f}, at most .02)", .008 < dead / 4000 <= .024)
    ok("a loss has no capital that is enough", "ไม่มีทุนใดพอ" in "".join(one("ระบบ A", "ไม้ต่อปี"))); ok("no system in doubt is said", any("ไม่มีระบบที่บอกไม่ได้" in y for y in lines({"B": S["B"]}, [])))
    with tempfile.TemporaryDirectory() as d:
        json.dump(dict(field="ราคาจำลอง", systems=S), open(os.path.join(d, "systems.json"), "w", encoding="utf-8")); w = csv.DictWriter(f := open(os.path.join(d, "table.csv"), "w", encoding="utf-8", newline=""), T[0]); w.writeheader(); w.writerows(T); f.close(); q = read(d); ok("the files give the same lines, with the source on them", q[0] == "ราคาจำลอง" and lines(q[1], q[2]) == L)
    if loud: print("SELFTEST", "FAIL" if bad else "PASS")
    return bad


def wrong():
    s = open(os.path.abspath(__file__), encoding="utf-8").read(); cut = s.index("def selftest"); body, rest = s[:cut], s[cut:]; n = 0
    M = [("b + x['low'] - x['net']", "b"), ("b + x['low'] - x['net']", "b - x['low'] + x['net']"), ('x.get("lo39")', 'x["lo39"]'), ("if not (math.isfinite(m) and math.isfinite(s) and s > 0)", "if False"), ("if not math.isfinite(x[\"net\"])", "if False"), (" ({r['real']})\"", "\""), ("not x[\"real\"].startswith(UNSURE)", "x[\"real\"].startswith(WON)"), ("r[\"real\"].startswith(WON)", "True"), ("or x[\"n\"] == 0", ""), ("{money(x['net'], x['sd'], per)}", "{money(x['low'], x['sd'], per)}"), ("x[\"n\"] / x[\"worth\"][\"years_\"]", "x[\"n\"] / 9"), ("/ float(r[\"years\"])", "/ 6"), (") + \" · ยังไม่ผ่านที่ $0.39\"", ") + \"\""), ("if math.isinf(c)", "if False")]
    for a, b in [("", ""), *M]:
        assert not a or body.count(a) == 1, (body.count(a), a); g = dict(__name__="x", __file__=os.path.abspath(__file__)); exec(compile((body.replace(a, b) if a else body) + rest, "beside_note", "exec"), g)
        try: r = bool(g["selftest"](False))
        except Exception: r = True
        good = r == bool(a); n += good; print("  ok " if good else "  FAIL", "unchanged" if not a else f"{a!r} -> {b!r}")
    print("WRONG", "PASS" if n == len(M) + 1 else "FAIL", n, "of", len(M) + 1); return n != len(M) + 1


if __name__ == "__main__":
    a = sys.argv[1:]; sys.exit(int(bool(selftest())) if a == ["--selftest"] else int(wrong()) if a == ["--selftest", "wrong"] else listing(a[1]) if a[:1] == ["list"] and len(a) == 2 else show(a[1]) if a[:1] == ["try"] and len(a) == 2 else (print(__doc__), 2)[1])
