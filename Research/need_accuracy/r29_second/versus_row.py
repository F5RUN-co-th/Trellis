"""Answers the GA-1 rows that ask "is it better?", plus rows 294 and 321 and the near-the-line labels, from the saved tables only.
usage: versus_row.py <folder of one price, holding table.csv> [folder whose maths.txt holds row 294] | versus_row.py --selftest
The rule is fixed before gold is opened: Research/need_accuracy/r29_math.md, last section (ก, ข, ค) and r29_before_open.md items 12 and 15.
Nothing here changes an answer of GA-1 or chooses a system. Every printed line names where its numbers come from."""
import csv, math, os, re, sys
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "r29")]
Q, MANY, SEE = 2.87, 12, .84                                                     # 12 sentences, 5% two-sided · .84 = 80% power
LINE, ALL, LATE, MORE, WIDER = math.log(50) / 200, 428, 199, 200, 1.15           # $100 and 2% ruin · cells of row 294 · cells without 2011 · extra tests · factor for cells with a profit target
FOLLOW, FADE = "ตาม", "สวน"
UP, MAYBE, LESS, WORSE, DEEPER, UNKNOWN, DARK, ALONE = "แรงขึ้น", "ดีกว่าช่องเทียบ แต่ยังไม่รู้ว่าช่องนี้มีแรงไหม", "ติดลบน้อยลง ไม่ใช่แรงขึ้น", "แย่ลง", "ติดลบมากขึ้น ดูคำตอบของฝั่งตรงข้าม", "บอกไม่ได้", "วัดไม่ได้ (ไม้น้อยกว่า 30 วัน)", "ติดลบมากขึ้น ฝั่งสวนไม่ได้อยู่ใน 12 ประโยค"
num = lambda r, k: float(r[k]) if r[k] not in ("", "nan", "None") else math.nan


def pairs():
    """(row, label, words of the asked cell, way, row of the other cell, its words): 12 sentences"""
    out = [(n, f"{n} ถือ 15 แรงสุด 5%", ("hold 15 ·", "แรงสุด 5.0%"), FOLLOW, 251, ("251 ทั้งหมด ·", "hold 15 ·", "แรงสุด 5.0%")) for n in (290, 300, 304, 314)]
    out += [(299, f"299 {m} นาที", (f" ความแกว่ง {m} ·",), way, 299, (f" นาฬิกา {m} ·",)) for m in (15, 60) for way in (FOLLOW, FADE)]
    return out + [(297, f"297 ช่องว่าง {m} นาที ถือ {h}", (f" {m} นาที แรงสุด 1% ·", f"hold {h}."), FOLLOW, 297, (f" {m} นาที แรงสุด 5% ·", f"hold {h}.")) for m in (5, 15) for h in (15, 60)]


def find(R, row, words, way):
    """exactly one line, or stop"""
    k = [r for r in R if int(r["row"]) == row and r["way"] == way and all(w in r["name"] + "." for w in words)]
    if len(k) != 1: raise SystemExit(f"STOP แถว {row} {words} {way}: พบ {len(k)} บรรทัด ต้องพบหนึ่ง")
    return k[0]


def compare(a, b):
    """a = asked cell, b = the other → (answer, difference, lower, upper, smallest difference seen 80% of the time)"""
    if min(int(a["days"]), int(b["days"])) < 30 or not all(math.isfinite(num(x, k)) and num(x, "sd") > 0 for x in (a, b) for k in ("gross", "se", "sd")): return DARK, *(math.nan,) * 4
    p, q = (num(x, "gross") / num(x, "sd") for x in (a, b)); ea, eb = (num(x, "se") / num(x, "sd") for x in (a, b)); d, e = p - q, ea + eb; lo, hi = d - Q * e, d + Q * e
    return (UP if p - Q * ea > 0 else MAYBE if p > 0 else LESS) if lo > 0 else (DEEPER if p < 0 else WORSE) if hi < 0 else UNKNOWN, d, lo, hi, (Q + SEE) * e


def better(R):
    P = pairs(); assert len(P) == MANY; L = ["## แถวที่ถามว่าดีขึ้นไหม", "แรง = กำไรก่อนต้นทุนเฉลี่ย ÷ ความแกว่งต่อไม้ · 12 ประโยคนี้อยู่นอกงบ 5% ของใบ ใช้เลือกระบบไม่ได้", "| ช่องที่ถาม | ฝั่ง | คำตอบ | แรง | แรงช่องเทียบ | ผลต่าง (ขอบ) | เล็กสุดที่จับได้ 80% | ต่างเป็นดอลลาร์ | ไม้ | วัน |", "|---|---|---|---|---|---|---|---|---|---|"]; said = []
    for row, name, words, way, other, its in P:
        a, b = find(R, row, words, way), find(R, other, its, way); s, d, lo, hi, least = compare(a, b); s = ALONE if s == DEEPER and row != 299 else s; said.append((name, way, s)); far = f" · ต่างกันไม่เกิน {max(abs(lo), abs(hi)):.3f}" if s == UNKNOWN else ""
        L.append(f"| {name} | {way} | {s}{far} | {num(a, 'gross') / num(a, 'sd'):+.3f} | {num(b, 'gross') / num(b, 'sd'):+.3f} | {d:+.3f} ({lo:+.3f} ถึง {hi:+.3f}) | {least:.3f} | {num(a, 'gross') - num(b, 'gross'):+.2f} | {a['n']} เทียบ {b['n']} | {a['days']} เทียบ {b['days']} |" if s != DARK else f"| {name} | {way} | {s} | | | | | | {a['n']} เทียบ {b['n']} | {a['days']} เทียบ {b['days']} |")
    return L + ["- แถว 303: ยังไม่ทดสอบว่าตรวจทุกนาทีดีกว่าทุก 5 นาทีไหม ไม่มีช่องเทียบ · ตอบได้เฉพาะว่ามีกำไรไหม", "- แถว 299 ถือนานไม่เท่ากัน จึงดูจำนวนไม้และแรงคู่กัน · แถว 297: ช่องว่างเล็กยังไม่ทดสอบ"], said


def year2011(text):
    """row 294 with the cells that could not have 2011 data taken out of the divisor"""
    m = re.search(r"จับกำไร \$0\.39 ได้ (\d+) จาก (\d+) ช่อง \(ในนั้น (\d+) ช่องไม้น้อยเกิน", text)
    if not m: return ["## แถว 294", "- ยังไม่มีคำตอบของแถวนี้ในไฟล์"]
    yes, tot, few = map(int, m.groups())
    if tot != ALL or few < LATE: raise SystemExit(f"STOP แถว 294: ช่องทั้งหมด {tot} (ต้องเป็น {ALL}) ช่องไม้น้อย {few} (ต้องไม่ต่ำกว่า {LATE}) รายการช่องที่ไม่มีข้อมูลปี 2011 ผิด")
    return ["## แถว 294", f"- ปี 2011 ใช้เพิ่มหลักฐาน: {'ได้' if 2 * yes >= tot - LATE else 'ไม่ได้'} · จับกำไร $0.39 ได้ {yes} จาก {tot - LATE} ช่องที่มีข้อมูลปี 2011 · นับทุกช่อง {yes} จาก {tot} · ไม้น้อยเกินคำนวณอีก {few - LATE} ช่อง"]


def reach(r):
    """row 321: does the net profit reach the line for 2% ruin on $100, from this cell's own swing → (answer, line in dollars)"""
    if int(r["days"]) < 30 or not all(math.isfinite(num(r, k)) for k in ("net", "se", "sd", "crit")): return DARK, math.nan
    line, w = LINE * num(r, "sd") ** 2, num(r, "crit") * num(r, "se"); return "ถึง" if num(r, "net") - w >= line else "ไม่ถึง" if num(r, "net") + w < line else UNKNOWN, line


def strength(R):
    L = ["## แถว 321 เทียบกับแรงที่ต้องใช้", "เส้น = 0.01956 × ความแกว่ง² ดอลลาร์สุทธิต่อไม้ (ทุน $100 โอกาสล้าง 2%) · เป็นตัวเลขประกอบ ไม่ตัดสิทธิ์ระบบ · ถือว่าไม้ไม่ขึ้นต่อกันและกระจายแบบปกติ", "| ช่อง | ฝั่ง | ถึงเส้นไหม | แรง | แรงที่เส้นต้องการ | สุทธิ $0.39 | เส้น |", "|---|---|---|---|---|---|---|"]; K = [r for r in R if int(r["row"]) == 290 or int(r["row"]) == 316 and " เรียนน้ำหนัก " in r["name"]]                    # the cells defs.py names as the answer of row 321
    if len(K) != 40: raise SystemExit(f"STOP แถว 290 และ 316 มี {len(K)} บรรทัด ต้องเป็น 40")
    for r in K: s, line = reach(r); L.append(f"| {r['name']} | {r['way']} | {s} | " + (f"{num(r, 'gross') / num(r, 'sd'):+.3f} | {(line + num(r, 'gross') - num(r, 'net')) / num(r, 'sd'):.3f} | {num(r, 'net'):+.2f} | {line:.2f} |" if s != DARK else "| | | |"))
    return L


def target(r): return int(r["row"]) == 276 and " stop 1%" in r["name"] or int(r["row"]) == 259 and " ตลาด" in r["name"]                    # same split as run29.cells


def near(r, share, prior):
    """labels of a cell that has a proven profit: does it fall with 200 more tests (its own days), or with a line 1.15 times as far
    lo39 is the lower of two bounds; the table keeps the error of the first only, and the second is a little wider, so a cell exactly on the edge can be missed"""
    lo, se, q, df = num(r, "lo39"), num(r, "se"), num(r, "crit"), int(r["days"]) - 1; tests = share / (2 * stats.t.sf(q, df)); out = []
    if not lo > 0 or abs(tests - round(tests)) > .01 * max(1, tests / 1000) or round(tests) <= prior: raise SystemExit(f"STOP {r['name']} {r['way']}: ค่าวิกฤตในตารางไม่ตรงกับสูตร")
    if lo - (stats.t.ppf(1 - share / (round(tests) + MORE) / 2, df) - q) * se <= 0: out.append("เฉียดเส้น: ตกเมื่อเพิ่มอีก 200 การทดสอบ")
    if target(r) and lo - (WIDER - 1) * q * se <= 0: out.append("เฉียดเส้น: สูตรมีเป้ากำไร ตกที่ค่าวิกฤต × 1.15")
    return out


def edges(R, real, same):
    import run29
    K = [r for r in R if r["real"] in (real, same)]; L = ["## สูตรที่มีกำไรแบบเฉียดเส้น", f"ตรวจ {len(K)} สูตรที่มีกำไรจริงหรือติดป้ายปีเดียวกัน · ป้ายไม่เปลี่ยนคำตอบ"]
    for r in K: L += [f"- {r['name']} {r['way']}: {x}" for x in near(r, run29.SHARE[r["pool"]], run29.PRIOR[r["pool"]])]
    return L if len(L) > 2 else L + ["- ไม่มีสูตรใดเฉียดเส้น"]


def report(folder, maths=None):
    import run29, worth
    if not os.path.exists(os.path.join(folder, "systems.json")): raise SystemExit("STOP โฟลเดอร์นี้ไม่มี systems.json ตารางหลักยังเขียนไม่ครบ")
    R = list(csv.DictReader(open(os.path.join(folder, "table.csv"), encoding="utf-8-sig"))); field = {r["ที่มา"] for r in R}; p = os.path.join(maths or folder, "maths.txt")
    if len(field) != 1: raise SystemExit(f"STOP ที่มาของตารางไม่ใช่ค่าเดียว: {field}")
    home = os.path.basename(os.path.normpath(folder)); L = [f"ที่มาของทุกเลข: {field.pop()} · {home}", *([] if home.endswith("ฐาน") else ["คำเตือน: ชื่อโฟลเดอร์ไม่ใช่ราคาฐาน กติกาให้ตอบจากราคาฐานเท่านั้น"]), *better(R)[0], *year2011(open(p, encoding="utf-8").read() if os.path.exists(p) else ""), *strength(R), *edges(R, worth.REAL, run29.SAME)]; print("\n".join(L)); return 0


def selftest():
    bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n), bad.extend([] if c else [n]))
    def cell(gross, se=.02, sd=1., days=900, **k): return {**dict(row=1, name="x", way=FOLLOW, gross=gross, net=gross - .39, se=se, sd=sd, days=days, n=5000, crit=4.4, lo39=.1, pool="O"), **k}
    say = lambda a, b: compare(a, b)[0]
    ok("ความแกว่ง +0.10 เทียบนาฬิกา +0.30 = แย่ลง", say(cell(.10), cell(.30)) == WORSE); ok("ฝั่งติดลบ −0.10 เทียบ −0.30 ไม่ใช่แรงขึ้น", say(cell(-.10), cell(-.30)) == LESS); ok("−0.30 เทียบ −0.10 = ติดลบมากขึ้น", say(cell(-.30), cell(-.10)) == DEEPER)
    ok("ดอลลาร์มากขึ้นเพราะความแกว่ง แรงเท่าเดิม = บอกไม่ได้", say(cell(.60, .04, 2.), cell(.30)) == UNKNOWN); ok("แรงขึ้นจริง", say(cell(.50), cell(.30)) == UP); ok("ช่องเทียบติดลบชัด แรง +0.01", say(cell(.01), cell(-.30)) == MAYBE); ok("ไม้น้อยกว่า 30 วัน", say(cell(.5, days=29), cell(.1)) == DARK and say(cell(.5), cell(.1, se="")) == DARK)
    s, d, lo, hi, least = compare(cell(.50), cell(.30)); ok("เลขตรงกับคิดมือ", all(abs(x - y) < 1e-9 for x, y in ((d, .2), (lo, .0852), (hi, .3148), (least, .1484)))); ok("ค่าวิกฤตของ 12 ประโยค", abs(stats.norm.ppf(1 - .05 / 12 / 2) - Q) < .006)
    T = lambda yes, tot, few: year2011(f"ไม่ได้ · ช่องที่ปีเดียวจับกำไร $0.39 ได้ {yes} จาก {tot} ช่อง (ในนั้น {few} ช่องไม้น้อยเกินคำนวณ นับว่าจับไม่ได้)")[1]
    def stops(f, *a):
        try: f(*a); return False
        except SystemExit: return True
    ok("แถว 294: 115 จาก 229 = ได้ 114 = ไม่ได้", ": ได้ ·" in T(115, 428, 210) and ": ไม่ได้ ·" in T(114, 428, 210) and "115 จาก 229" in T(115, 428, 210) and "115 จาก 428" in T(115, 428, 210)); ok("แถว 294: จำนวนช่องผิดต้องหยุด", stops(T, 115, 427, 210) and stops(T, 115, 428, 198)); ok("แถว 294: ยังไม่มีคำตอบ", "ยังไม่มี" in year2011("")[1])
    real = "[ราคาจำลอง seed 3 แรง 0.05] ไม่ได้ · ช่องที่ปีเดียวจับกำไร $0.39 ได้ 54 จาก 428 ช่อง (ในนั้น 221 ช่องไม้น้อยเกินคำนวณ นับว่าจับไม่ได้) · กำไรเล็กสุดที่จับได้ ค่ากลางของช่องที่คำนวณได้ $0.99"; ok("แถว 294: ประโยคที่ GA-1 เขียนจริง (ซ้อม st105 ราคาฐาน)", ": ไม่ได้ ·" in year2011(real)[1] and "54 จาก 229" in year2011(real)[1] and "อีก 22 ช่อง" in year2011(real)[1]); ok("โฟลเดอร์ที่ตารางหลักยังไม่ครบต้องหยุด", stops(report, HERE))
    ok("แถว 321: เส้นของความแกว่ง $4.7 = $0.43", abs(reach(cell(0., sd=4.7))[1] - .4321) < 1e-3); ok("แถว 321 สามคำตอบ", [reach(cell(x, sd=4.7, se=.05))[0] for x in (1.1, .9, .4)] == ["ถึง", UNKNOWN, "ไม่ถึง"])
    n = 5442 + 2867; q = stats.t.ppf(1 - .02 / n / 2, 899); more = stats.t.ppf(1 - .02 / (n + 200) / 2, 899); gap = (more - q) * .02; base = dict(crit=q, pool="I")
    ok("เฉียดที่ +200 การทดสอบ", len(near(cell(1., lo39=gap * .99, **base), .02, 2867)) == 1 and not near(cell(1., lo39=gap * 1.01, **base), .02, 2867)); ok("ค่าวิกฤตไม่ตรงสูตรต้องหยุด", stops(near, cell(1., lo39=1., crit=1., pool="I"), .02, 2867))
    wide = .15 * q * .02; t = dict(base, row=276, name="276 · ก stop 1% เป้า"); ok("สูตรมีเป้ากำไรที่ × 1.15 เฉพาะสูตรที่มีเป้า", len(near(cell(1., lo39=wide * .99, **t), .02, 2867)) == 1 and not near(cell(1., lo39=wide * 1.01, **t), .02, 2867) and not near(cell(1., lo39=wide * .99, **base), .02, 2867))
    P = pairs(); R = [dict(cell(.3), row=r, way=w, name=f"{r} ·" + " ".join(x if x.startswith((" ", "2")) else " " + x for x in y).replace("15.", "15").replace("60.", "60")) for r, y, w in dict.fromkeys(z for p in P for z in ((p[0], p[2], p[3]), (p[4], p[5], p[3])))]
    worse = [dict(r, gross=-.9) if r["row"] in (290, 299) and " นาฬิกา" not in r["name"] else dict(r, gross=-.1) for r in R]; S = better(worse)[1]; ok("ติดลบมากขึ้น: ชี้ฝั่งตรงข้ามเฉพาะแถว 299", {x[2] for x in S if x[0].startswith("299")} == {DEEPER} and {x[2] for x in S if x[0].startswith("290")} == {ALONE})
    L, said = better(R); ok("12 ประโยค คู่ละหนึ่งบรรทัด เท่ากันทุกคู่ = บอกไม่ได้", len(said) == 12 and {x[2] for x in said} == {UNKNOWN}); ok("ช่องหายหรือซ้ำต้องหยุด", stops(better, R[1:]) and stops(better, R + R[:1]))
    g = globals(); old = g["compare"]; g["compare"] = lambda a, b: (UP if num(a, "gross") > num(b, "gross") else WORSE, 0, 0, 0, 0); ok("โค้ดผิด: เทียบดอลลาร์อย่างเดียว ต่างจากที่ควร", compare(cell(-.1), cell(-.3))[0] == UP != old(cell(-.1), cell(-.3))[0]); g["compare"] = old
    print("SELFTEST", "FAIL" if bad else "PASS"); return 1 if bad else 0


if __name__ == "__main__": sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else report(*sys.argv[1:3]) if len(sys.argv) in (2, 3) else (print(__doc__), 2)[1])
