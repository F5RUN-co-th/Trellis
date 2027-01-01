"""Answers the GA-1 rows that ask "is it better?", plus rows 294 and 321 and the near-the-line labels, from the saved tables only.
usage: versus_row.py <folder of the base price, holding table.csv> <pairs.csv written by real_in.py at the base price> [folder whose maths.txt holds row 294] | versus_row.py --selftest
The rule is fixed before gold is opened: Research/need_accuracy/r29_math.md, last section (ก, ข, ค) and r29_before_open.md items 12 and 15.
Nothing here changes an answer of GA-1 or chooses a system. Every printed line names where its numbers come from."""
import csv, math, os, re, sys
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "r29")]
Q, MANY, SEE = 2.87, 12, .84                                                     # 12 sentences, 5% two-sided · .84 = 80% power
SHARE, SHARE7 = .0041047, .0014227                                               # two-sided chance of 2.87 and of 3.19 (7 sentences of rule ช 9): the bound of a difference uses the t value of its own number of days
LINE, ALL, LATE, MORE, WIDER = math.log(50) / 200, 428, 199, 1170, 1.15           # $100 and 2% ruin · cells of row 294 · cells without 2011 · extra tests (200, and 970 of cards GT-1 and JT-1 the code does not count) · factor for cells with a profit target
FOLLOW, FADE = "ตาม", "สวน"
UP, MAYBE, LESS, WORSE, DEEPER, UNKNOWN, DARK, ALONE = "แรงขึ้น", "ดีกว่าช่องเทียบ แต่ยังไม่รู้ว่าช่องนี้มีแรงไหม", "ติดลบน้อยลง ไม่ใช่แรงขึ้น", "แย่ลง", "ติดลบมากขึ้น ดูคำตอบของฝั่งตรงข้าม", "บอกไม่ได้", "วัดไม่ได้ (ไม้น้อยกว่า 30 วัน)", "ติดลบมากขึ้น ฝั่งสวนไม่ได้อยู่ใน 12 ประโยค"
num = lambda r, k: float(r[k]) if r[k] not in ("", "nan", "None") else math.nan


def pairs():
    """(row, label, words of the asked cell, way, row of the other cell, its words): 12 sentences"""
    out = [(n, f"{n} ถือ 15 แรงสุด 5%", ("hold 15 ·", "แรงสุด 5.0%"), FOLLOW, 251, ("251 ทั้งหมด ·", "hold 15 ·", "แรงสุด 5.0%")) for n in (290, 300, 304, 314)]
    out += [(299, f"299 {m} นาที", (f" ความแกว่ง {m} ·",), way, 299, (f" นาฬิกา {m} ·",)) for m in (15, 60) for way in (FOLLOW, FADE)]
    return out + [(297, f"297 ช่องว่าง {m} นาที ถือ {h}", (f" {m} นาที แรงสุด 1% ·", f"hold {h}."), FOLLOW, 297, (f" {m} นาที แรงสุด 5% ·", f"hold {h}.")) for m in (5, 15) for h in (15, 60)]


def states():
    """{row: [(label, asked cell, other cell)]}, a cell = (row of the table, words, way): the 7 sentences of rule ช 9 (row 56 repeats the two of row 57)"""
    out = {n: [(f"{label} {h}", (57, (f"{w} 20 วันสูงกว่า", e), FOLLOW), (57, (f"{w} 20 วันต่ำกว่า", e), FOLLOW)) for h, e in (("ถือ 60", "· hold 60."), ("ถึง 16:50", "· clock 16:50."))] for n, label, w in ((57, "ผันผวนสูงลบต่ำ", " ผันผวน"), (56, "แนวโน้มแรงลบอ่อน", " แรงแนวโน้ม"))}
    out[56] = out[57] + out[56]; out[66] = [("ซื้อช่วงสหรัฐลบซื้อช่วงเอเชีย", (66, ("ช่วงสหรัฐ",), FADE), (66, ("ช่วงเอเชีย",), FOLLOW))]
    out[189] = [(f"ทองวิ่งคนเดียวลบวิ่งพร้อมดอลลาร์ ถือ {h}", (189, ("ดอลลาร์ขยับน้อยกว่า", f"hold {h}."), FOLLOW), (189, ("ความแกว่งขึ้นไป", f"hold {h}."), FOLLOW)) for h in (15, 30)]; return out


GROWS = ("สอนทุกปีลบสอน 1 ปี", (251, ("251 ทั้งหมด ·", "hold 15 ·", "แรงสุด 5.0%"), FOLLOW), (251, ("251 1 ·", "hold 15 ·", "แรงสุด 5.0%"), FOLLOW))      # the 13th sentence
turned = lambda way: FADE if way == FOLLOW else FOLLOW


def every():
    """{key: (asked cell, other cell)}: every difference that is judged, 20 sentences, and the 4 of row 299 against the clock on the opposite side"""
    out = {f"{name} {way}": ((row, words, way), (other, its, way)) for row, name, words, way, other, its in pairs()}
    out.update({f"{name} {way} เทียบฝั่งตรงข้าม": ((row, words, way), (other, its, turned(way))) for row, name, words, way, other, its in pairs() if row == 299})
    out.update({z[0]: z[1:] for z in [GROWS, *(z for n in (56, 66, 189) for z in states()[n])]}); return out


def find(R, row, words, way):
    """exactly one line, or stop"""
    k = [r for r in R if int(r["row"]) == row and r["way"] == way and all(w in r["name"] + "." for w in words)]
    if len(k) != 1: raise SystemExit(f"STOP แถว {row} {words} {way}: พบ {len(k)} บรรทัด ต้องพบหนึ่ง")
    return k[0]


def paired(path):
    """pairs.csv of real_in.py → {key: line}, all of them or stop"""
    P = {r["key"]: r for r in csv.DictReader(open(path, encoding="utf-8-sig"))}
    if set(P) != set(every()): raise SystemExit(f"STOP {path}: คู่เทียบไม่ครบหรือเกิน {sorted(set(P) ^ set(every()))[:4]}")
    return P


def save(path, L):
    with open(path, "x", encoding="utf-8-sig", newline="") as f: w = csv.DictWriter(f, list(L[0])); w.writeheader(); w.writerows(L)


def assume(R, rho=0.):
    """for tests only: the pairs file as it would be if the two cells of every pair moved together by rho"""
    P = {}
    for k, (a, b) in every().items():
        try: a, b = find(R, *a), find(R, *b)
        except SystemExit: continue
        try: e = [num(x, "se") / num(x, "sd") for x in (a, b)]; d = num(a, "gross") / num(a, "sd") - num(b, "gross") / num(b, "sd")
        except ZeroDivisionError: e, d = [math.nan] * 2, math.nan
        P[k] = dict(key=k, diff=d, se=math.sqrt(max(e[0] ** 2 + e[1] ** 2 - 2 * rho * e[0] * e[1], 0)) if all(map(math.isfinite, e)) else math.nan, days=max(int(a["days"]), int(b["days"])))
    return P


def compare(a, b, pair, share=SHARE, own=Q):
    """a = asked cell, b = the other, pair = their line in pairs.csv → (answer, difference, lower, upper, smallest difference seen 80% of the time)
    the error of the difference comes from the daily sums of both cells together; own = factor of the bound of the asked cell's own strength"""
    if min(int(a["days"]), int(b["days"])) < 30 or not all(math.isfinite(num(x, k)) and num(x, "sd") > 0 for x in (a, b) for k in ("gross", "se", "sd")): return DARK, *(math.nan,) * 4
    p, q = (num(x, "gross") / num(x, "sd") for x in (a, b)); d, se, days = p - q, num(pair, "se"), int(pair["days"])
    if not abs(num(pair, "diff") - d) <= 1e-6 or not math.isfinite(se) or days < max(int(a["days"]), int(b["days"])): raise SystemExit(f"STOP {a['name']} {a['way']}: คู่เทียบของโปรแกรมที่สอง ({pair['diff']}, {pair['se']}, {pair['days']} วัน) ไม่ตรงกับตาราง {d}")
    k = float(stats.t.isf(share / 2, days - 1)); lo, hi = d - k * se, d + k * se
    return (UP if p - own * num(a, "se") / num(a, "sd") > 0 else MAYBE if p > 0 else LESS) if lo > 0 else (DEEPER if p < 0 else WORSE) if hi < 0 else UNKNOWN, d, lo, hi, (k + SEE) * se


def added(a, b): return Q * sum(num(x, "se") / num(x, "sd") for x in (a, b))          # half width when both errors are simply added: printed beside, decides nothing


def turn_free(R, P, name, way, words, its):
    """row 299: is the asked side also stronger than the clock on the opposite side"""
    return compare(find(R, 299, words, way), find(R, 299, its, turned(way)), P[f"{name} {way} เทียบฝั่งตรงข้าม"])[2] > 0


def better(R, P):
    L0 = pairs(); assert len(L0) == MANY; L = ["## แถวที่ถามว่าดีขึ้นไหม", "แรง = กำไรก่อนต้นทุนเฉลี่ย ÷ ความแกว่งต่อไม้ · ขอบคิดจากผลรวมรายวันของสองช่องพร้อมกัน (pairs.csv) · ขอบเดิมบวกความคลาดตรงๆ พิมพ์ประกอบ ไม่ใช้ตัดสิน · 12 ประโยคนี้อยู่นอกงบ 5% ของใบ ใช้เลือกระบบไม่ได้", "| ช่องที่ถาม | ฝั่ง | คำตอบ | แรง | แรงช่องเทียบ | ผลต่าง (ขอบ) | เล็กสุดที่จับได้ 80% | ขอบเดิม ± | ต่างเป็นดอลลาร์ | ไม้ | วัน |", "|---|---|---|---|---|---|---|---|---|---|---|"]; said = []
    for row, name, words, way, other, its in L0:
        a, b = find(R, row, words, way), find(R, other, its, way); s, d, lo, hi, least = compare(a, b, P[f"{name} {way}"]); s = ALONE if s == DEEPER and row != 299 else s; said.append((name, way, s)); far = f" · ต่างกันไม่เกิน {max(abs(lo), abs(hi)):.3f}" if s == UNKNOWN else " · แต่ไม่ชนะนาฬิกาฝั่งตรงข้าม จึงยังไม่นับว่าพบ" if s == UP and row == 299 and not turn_free(R, P, name, way, words, its) else ""
        L.append(f"| {name} | {way} | {s}{far} | {num(a, 'gross') / num(a, 'sd'):+.3f} | {num(b, 'gross') / num(b, 'sd'):+.3f} | {d:+.3f} ({lo:+.3f} ถึง {hi:+.3f}) | {least:.3f} | {added(a, b):.3f} | {num(a, 'gross') - num(b, 'gross'):+.2f} | {a['n']} เทียบ {b['n']} | {a['days']} เทียบ {b['days']} |" if s != DARK else f"| {name} | {way} | {s} | | | | | | | {a['n']} เทียบ {b['n']} | {a['days']} เทียบ {b['days']} |")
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
    """labels of a cell that has a proven profit: does it fall with 1,170 more tests (its own days), or with a line 1.15 times as far
    lo39 is the lower of two bounds; the table keeps the error of the first only, and the second is a little wider, so a cell exactly on the edge can be missed"""
    lo, se, q, df = num(r, "lo39"), num(r, "se"), num(r, "crit"), int(r["days"]) - 1; tests = share / (2 * stats.t.sf(q, df)); out = []
    if not lo > 0 or abs(tests - round(tests)) > .01 * max(1, tests / 1000) or round(tests) <= prior: raise SystemExit(f"STOP {r['name']} {r['way']}: ค่าวิกฤตในตารางไม่ตรงกับสูตร")
    if lo - (stats.t.ppf(1 - share / (round(tests) + MORE) / 2, df) - q) * se <= 0: out.append("เฉียดเส้น: ตกเมื่อเพิ่มอีก 1,170 การทดสอบ")
    if target(r) and lo - (WIDER - 1) * q * se <= 0: out.append("เฉียดเส้น: สูตรมีเป้ากำไร ตกที่ค่าวิกฤต × 1.15")
    return out


def edges(R, real, same):
    import run29
    K = [r for r in R if r["real"] in (real, same)]; L = ["## สูตรที่มีกำไรแบบเฉียดเส้น", f"ตรวจ {len(K)} สูตรที่มีกำไรจริงหรือติดป้ายปีเดียวกัน · ป้ายไม่เปลี่ยนคำตอบ"]
    for r in K: L += [f"- {r['name']} {r['way']}: {x}" for x in near(r, run29.SHARE[r["pool"]], run29.PRIOR[r["pool"]])]
    return L if len(L) > 2 else L + ["- ไม่มีสูตรใดเฉียดเส้น"]


def report(folder, two, maths=None):
    import run29, worth
    if not os.path.exists(os.path.join(folder, "systems.json")): raise SystemExit("STOP โฟลเดอร์นี้ไม่มี systems.json ตารางหลักยังเขียนไม่ครบ")
    R = list(csv.DictReader(open(os.path.join(folder, "table.csv"), encoding="utf-8-sig"))); field = {r["ที่มา"] for r in R}; p = os.path.join(maths or folder, "maths.txt")
    if len(field) != 1: raise SystemExit(f"STOP ที่มาของตารางไม่ใช่ค่าเดียว: {field}")
    home = os.path.basename(os.path.normpath(folder)); L = [f"ที่มาของทุกเลข: {field.pop()} · {home}", *([] if home.endswith("ฐาน") else ["คำเตือน: ชื่อโฟลเดอร์ไม่ใช่ราคาฐาน กติกาให้ตอบจากราคาฐานเท่านั้น"]), *better(R, paired(two))[0], *year2011(open(p, encoding="utf-8").read() if os.path.exists(p) else ""), *strength(R), *edges(R, worth.REAL, run29.SAME)]; print("\n".join(L)); return 0


def selftest():
    bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n), bad.extend([] if c else [n]))
    def cell(gross, se=.02, sd=1., days=900, **k): return {**dict(row=1, name="x", way=FOLLOW, gross=gross, net=gross - .39, se=se, sd=sd, days=days, n=5000, crit=4.4, lo39=.1, pool="O"), **k}
    def both(a, b, rho=-1., **k): e = [num(x, "se") / num(x, "sd") for x in (a, b)] if a["se"] != "" and b["se"] != "" else [0, 0]; return compare(a, b, dict(diff=num(a, "gross") / num(a, "sd") - num(b, "gross") / num(b, "sd"), se=math.sqrt(e[0] ** 2 + e[1] ** 2 - 2 * rho * e[0] * e[1]), days=max(a["days"], b["days"])), **k)
    say = lambda a, b: both(a, b)[0]
    ok("ความแกว่ง +0.10 เทียบนาฬิกา +0.30 = แย่ลง", say(cell(.10), cell(.30)) == WORSE); ok("ฝั่งติดลบ −0.10 เทียบ −0.30 ไม่ใช่แรงขึ้น", say(cell(-.10), cell(-.30)) == LESS); ok("−0.30 เทียบ −0.10 = ติดลบมากขึ้น", say(cell(-.30), cell(-.10)) == DEEPER)
    ok("ดอลลาร์มากขึ้นเพราะความแกว่ง แรงเท่าเดิม = บอกไม่ได้", say(cell(.60, .04, 2.), cell(.30)) == UNKNOWN); ok("แรงขึ้นจริง", say(cell(.50), cell(.30)) == UP); ok("ช่องเทียบติดลบชัด แรง +0.01", say(cell(.01), cell(-.30)) == MAYBE); ok("ไม้น้อยกว่า 30 วัน", say(cell(.5, days=29), cell(.1)) == DARK and say(cell(.5), cell(.1, se="")) == DARK)
    s, d, lo, hi, least = both(cell(.50), cell(.30)); k = float(stats.t.isf(SHARE / 2, 899)); ok("เลขตรงกับคิดมือ", 2.87 < k < 2.89 and all(abs(x - y) < 1e-9 for x, y in ((d, .2), (lo, .2 - .04 * k), (hi, .2 + .04 * k), (least, .04 * (k + .84)))))
    ok("ค่า t ตามจำนวนวัน", all(abs(stats.t.isf(h / 2, n - 1) - x) < 6e-4 for h, L in ((SHARE, (3.116, 2.987, 2.897, 2.874)), (SHARE7, (3.526, 3.348, 3.226, 3.196))) for n, x in zip((30, 60, 251, 1501), L))); ok("สองช่องไปด้วยกัน ขอบแคบลง", both(cell(.35), cell(.30), .5)[0] == UNKNOWN and both(cell(.37), cell(.30), .5)[0] == UP and both(cell(.37), cell(.30))[0] == UNKNOWN); ok("ค่าวิกฤตของ 12 ประโยค", abs(stats.norm.ppf(1 - .05 / 12 / 2) - Q) < .006)
    def stops(f, *a):
        try: f(*a); return False
        except SystemExit: return True
    ok("คู่เทียบไม่ตรงตารางต้องหยุด", stops(compare, cell(.5), cell(.3), dict(diff=.2 + 2e-6, se=.02, days=900)) and stops(compare, cell(.5), cell(.3), dict(diff=.2, se="nan", days=900)) and stops(compare, cell(.5), cell(.3), dict(diff=.2, se=.02, days=899)) and not stops(compare, cell(.5), cell(.3), dict(diff=.2, se=.02, days=900)))
    T = lambda yes, tot, few: year2011(f"ไม่ได้ · ช่องที่ปีเดียวจับกำไร $0.39 ได้ {yes} จาก {tot} ช่อง (ในนั้น {few} ช่องไม้น้อยเกินคำนวณ นับว่าจับไม่ได้)")[1]
    ok("แถว 294: 115 จาก 229 = ได้ 114 = ไม่ได้", ": ได้ ·" in T(115, 428, 210) and ": ไม่ได้ ·" in T(114, 428, 210) and "115 จาก 229" in T(115, 428, 210) and "115 จาก 428" in T(115, 428, 210)); ok("แถว 294: จำนวนช่องผิดต้องหยุด", stops(T, 115, 427, 210) and stops(T, 115, 428, 198)); ok("แถว 294: ยังไม่มีคำตอบ", "ยังไม่มี" in year2011("")[1])
    real = "[ราคาจำลอง seed 3 แรง 0.05] ไม่ได้ · ช่องที่ปีเดียวจับกำไร $0.39 ได้ 54 จาก 428 ช่อง (ในนั้น 221 ช่องไม้น้อยเกินคำนวณ นับว่าจับไม่ได้) · กำไรเล็กสุดที่จับได้ ค่ากลางของช่องที่คำนวณได้ $0.99"; ok("แถว 294: ประโยคที่ GA-1 เขียนจริง (ซ้อม st105 ราคาฐาน)", ": ไม่ได้ ·" in year2011(real)[1] and "54 จาก 229" in year2011(real)[1] and "อีก 22 ช่อง" in year2011(real)[1]); ok("โฟลเดอร์ที่ตารางหลักยังไม่ครบต้องหยุด", stops(report, HERE, HERE))
    ok("แถว 321: เส้นของความแกว่ง $4.7 = $0.43", abs(reach(cell(0., sd=4.7))[1] - .4321) < 1e-3); ok("แถว 321 สามคำตอบ", [reach(cell(x, sd=4.7, se=.05))[0] for x in (1.1, .9, .4)] == ["ถึง", UNKNOWN, "ไม่ถึง"])
    n = 5442 + 2867; q = stats.t.ppf(1 - .02 / n / 2, 899); more = stats.t.ppf(1 - .02 / (n + 1170) / 2, 899); gap = (more - q) * .02; base = dict(crit=q, pool="I")
    ok("เฉียดที่ +1,170 การทดสอบ", len(near(cell(1., lo39=gap * .99, **base), .02, 2867)) == 1 and not near(cell(1., lo39=gap * 1.01, **base), .02, 2867)); ok("ค่าวิกฤตไม่ตรงสูตรต้องหยุด", stops(near, cell(1., lo39=1., crit=1., pool="I"), .02, 2867))
    wide = .15 * q * .02; t = dict(base, row=276, name="276 · ก stop 1% เป้า"); ok("สูตรมีเป้ากำไรที่ × 1.15 เฉพาะสูตรที่มีเป้า", len(near(cell(1., lo39=wide * .99, **t), .02, 2867)) == 1 and not near(cell(1., lo39=wide * 1.01, **t), .02, 2867) and not near(cell(1., lo39=wide * .99, **base), .02, 2867))
    def saved(R, less):
        import tempfile
        with tempfile.TemporaryDirectory() as T: p = os.path.join(T, "pairs.csv"); save(p, list(assume(R).values())[less:]); return paired(p)
    E = every(); R = [dict(cell(.3), row=r, way=w, name=f"{r} ·" + " ".join(x if x.startswith((" ", "2")) else " " + x for x in y).replace("15.", "15").replace("60.", "60").replace("50.", "50")) for r, y, w in dict.fromkeys(c for z in E.values() for c in z)]; ok("20 ประโยคกับ 4 คู่ฝั่งตรงข้าม", len(E) == 24 and len(assume(R)) == 24 and sum(len(v) for n, v in states().items() if n != 57) == 7)
    full = lambda R: better(R, assume(R)); worse = [dict(r, gross=-.9) if r["row"] in (290, 299) and " นาฬิกา" not in r["name"] else dict(r, gross=-.1) for r in R]; S = full(worse)[1]; ok("ติดลบมากขึ้น: ชี้ฝั่งตรงข้ามเฉพาะแถว 299", {x[2] for x in S if x[0].startswith("299")} == {DEEPER} and {x[2] for x in S if x[0].startswith("290")} == {ALONE})
    L, said = full(R); ok("12 ประโยค คู่ละหนึ่งบรรทัด เท่ากันทุกคู่ = บอกไม่ได้", len(said) == 12 and {x[2] for x in said} == {UNKNOWN}); ok("ช่องหายหรือซ้ำต้องหยุด", stops(full, R[1:]) and stops(full, R + R[:1])); ok("คู่เทียบหายต้องหยุด", stops(saved, R, 1) and not stops(saved, R, 0))
    flip = [dict(r, gross=(.1 if r["way"] == FOLLOW else -.1) * (1 if " ความแกว่ง" in r["name"] else -3)) if r["row"] == 299 else r for r in R]; L, said = full(flip); ok("299 แรงน้อยกว่านาฬิกาฝั่งตรงข้าม = ไม่นับว่าพบ", ("299 15 นาที", FOLLOW, UP) in said and sum("ไม่ชนะนาฬิกาฝั่งตรงข้าม" in x for x in L) == 2)
    A = [dict(cell(-.1), name="a"), dict(cell(-.3), name="b")]; ok("โค้ดผิด: เทียบดอลลาร์อย่างเดียว ต่างจากที่ควร", num(A[0], "gross") > num(A[1], "gross") and both(*A)[0] != UP)
    print("SELFTEST", "FAIL" if bad else "PASS"); return 1 if bad else 0


if __name__ == "__main__": sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else report(*sys.argv[1:]) if len(sys.argv) in (3, 4) else (print(__doc__), 2)[1])
