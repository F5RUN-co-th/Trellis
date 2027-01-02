"""row_answers.py: drafts the register answer of every row that GA-1 answers, by the rules fixed in r29_math.md sections ง ฉ ช before gold is opened. It never writes the register.
usage: row_answers.py map   <folder of the opening> <new file>        every row: kind of question, where its answer comes from, lines counted and not counted
       row_answers.py draft <folder of the opening> <pairs.csv of real_in.py at the base price> <new file.md>     the answers, and the same in <new file.md>.json
       row_answers.py check <json> <register before> [register after] the register after it was edited must hold exactly the draft; exit 1 on any difference
       row_answers.py --selftest <folder of a rehearsal>              hand-made cases on the real cell names, then the same cases on code made wrong on purpose
The base price decides the word; the other two prices only add labels. Rows a person must write are listed with the text the run gave."""
import collections, csv, glob, hashlib, json, math, os, re, sys, types
HERE = os.path.dirname(os.path.abspath(__file__)); RULES = os.path.join(HERE, "..", "r29_math.md"); BOOK = os.path.join(HERE, "..", "..", "RESEARCH_REGISTER.md"); sys.path[:0] = [HERE, os.path.join(HERE, "..", "r29"), os.path.join(HERE, "..", "..", "..", "Scripts")]
import defs as F, versus_row as V
from pick_note import ASKED, BREAK21, CHOSEN, barred, ease
PRICES = ("ฐาน", "ต่ำ25", "สูง25"); SPOT = {"ต่ำ25": "−25%", "สูง25": "+25%"}; FOUND, NOT, OPEN = "พบแต่ยังไม่ยืนยัน", "ไม่พบ", "ไม่แน่ใจ"; GOLD, WAY = "[วัดจากทองจริง]", "[ไม่ใช่คำถามกำไรของทอง]"
REAL, SAME, NONE, UNK, INS, FEW, REPORT = "real", "same", "none", "unknown", "blunt", "few", "report"
HEADS = (("บอกไม่ได้ (ไม้น้อยกว่า", FEW), ("รายงานแรงอย่างเดียว", REPORT), ("มีกำไรจริง", REAL), ("มีกำไร แต่ใช้ยืนยันไม่ได้", SAME), ("ไม่มีกำไรทิศนี้", NONE), ("บอกไม่ได้", UNK))
RENT, SPLIT = 180., 3.19                                                         # dollars a year of the machine (worth.COST × 12) · factor of the 7 sentences of rule ช 9 (1.0% together)
held = lambda *m: re.compile("· hold (" + "|".join(map(str, m)) + r")(?= ·|$)").search; has = lambda w: re.compile(w).search; CLOSE = has("· clock 16:50$")
PICK = {46: ("ออก 16:50 นิวยอร์ก", CLOSE, 4), 47: ("ถือ 60", held(60), 4), 57: ("ผันผวนสูงกว่าค่ากลาง", has("ผันผวน 20 วันสูงกว่า"), 4), 68: ("แนวโน้มของทอง", has(" ทอง "), 6), 69: ("EURUSD USDJPY", has(" (EURUSD|USDJPY) "), 12), 70: ("หุ้น น้ำมัน", has(" (หุ้น|น้ำมัน) "), 12),
        174: ("ถือ 60 120 240", held(60, 120, 240), 6), 209: ("เวลาเดิมเมื่อวาน", has("เวลาเดิมเมื่อวาน"), 6), 236: ("ถือ 15 30", held(15, 30), 3628), 297: ("แรงสุด 1%", has("แรงสุด 1% ·"), 8), 298: ("Kalman", has(" Kalman "), 8), 320: ("ถือ 3 5", held(3, 5), 16), 325: ("ถือ 15", held(15), 9), 326: ("ถือ 15", held(15), 6)}
TEXT = {20: ("habit",), 105: ("habit",), 283: ("force", "exit"), 295: ("force", "exit"), 301: ("force", "exit"), 310: ("guard40",), 311: ("guard1",), 315: ("hidden",), 333: ("scale",), 294: ("first",), 321: ("slope",)}      # parts of maths.txt
KIND = {**{n: "ต่างกัน" for n in (56, 57, 66, 189)}, **{n: "แรงขึ้นไหม" for n in (251, 290, 299, 300, 304)}, **{n: "แรงเท่าไร" for n in (45, 90, 298, 309, 316, 328)}, **{n: "ดีขึ้น แต่ไม่มีช่องเทียบ" for n in (237, 313)}, **{n: "วิธีใช้สัญญาณ" for n in (340, 341)}}
MODE = {340: "สลับ", 341: "ถือต่อ"}
BESIDE, REST = (297, 314), "ขั้นถัดไป: ทดสอบส่วนที่ยังไม่ทดสอบ"                            # rows whose question is not a comparison but have a compared cell
NOTES = 21                                                                       # lines of table ช 11 of the rules
asked = lambda r: r["same"] == "True" or int(r["row"]) in CHOSEN                    # the question came from gold of the same years (label of defs.py, and kind ข of r29_worth_plan.md section 13.3)
num, size = V.num, lambda r: V.num(r, "gross") / V.num(r, "sd"); stop = lambda t: (_ for _ in ()).throw(SystemExit("STOP " + t)); sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest(); cash = lambda x: f"${x:+.2f}" if x < 0 or abs(x) >= .005 else "$0.00"


def notes(text=None):
    """table ช 11 of the rules: {row: sentences that go with its answer whatever the result}"""
    s = (text or open(RULES, encoding="utf-8").read()).split("11. **ตารางข้อความคู่ผล**")[1]; T = re.findall(r"^\| ([\d, ]+) \| (.+?) \| (.+?) \|\s*$", s, re.M); out = {}
    if len(T) != NOTES: stop(f"ตารางข้อความคู่ผลมี {len(T)} บรรทัด ต้องเป็น {NOTES}")
    for a, t, _ in T: [out.setdefault(int(n), []).append(t) for n in a.split(",")]
    return {n: " · ".join(v) for n, v in out.items()}


NOTE = notes(); SEEN = "ขั้นถัดไป: ใช้เป็นสูตรเดี่ยวในข้อสอบปี 2021–2026 ไม่ได้ เพราะคำถามเคยเห็นทองปี 2021 ขึ้นไป"; BLIND = "อัตราที่โปรแกรมบอกว่ามีกำไรทั้งที่ไม่มี ของวิธีเรียนไม่ได้วัดตรง"
learned = lambda n: any(n in d["rows"] for d in F.B) or any(n in d["rows"] and d.get("side") == "learn" for d in F.A)


def untested(text=None):
    """section จ of the rules, and PART of defs.py: {row: part that this card does not test}"""
    s = (text or open(RULES, encoding="utf-8").read()).split("### จ.")[1].split("\n### ")[0]; out = {}
    for m in re.finditer(r"^\| ([\d, ]+) \| (.+?) \|\s*$", s, re.M): out.update({int(n): m[2] for n in m[1].split(",")})
    for n, (_, _, rest) in F.PART.items(): out[n] = " · ".join(x for x in (out.get(n), rest) if x)
    return out


def book(path):
    """{line number: cells} of every row of the register, and the lines"""
    L = open(path, encoding="utf-8").read().splitlines(); return {i: [c.strip() for c in re.split(r"(?<!\\)\|", x)[1:-1]] for i, x in enumerate(L, 1) if x.startswith("|") and i > 2 and not re.fullmatch(r"\|[\s\-:|]+\|", x)}, L


def family(n):
    """→ (first rows whose cells may answer row n, the rows that share them)"""
    D = [d for d in F.A + F.B if n in d["rows"]]; first = sorted({d["rows"][0] for d in D})
    if any(n not in d["rows"] for d in F.A + F.B if d["rows"][0] in first) and n not in PICK: stop(f"แถว {n} ใช้บางรายการของแถว {first} แต่ไม่มีกติกาเลือกช่อง")
    return first, sorted({m for d in D for m in d["rows"]} - {n})


def word(r):
    k = next((k for h, k in HEADS if r["real"].startswith(h)), None) or stop(f"คำตัดสินที่ไม่รู้จัก: {r['real']} · {r['name']}")
    return INS if k == NONE and (int(r["row"]) in (51, 54) or int(r["row"]) == 232 and held(240)(r["name"])) else k


def chosen(n, R):
    """→ (lines that answer the question of row n, the other lines of the same cells)"""
    L = [r for r in R if int(r["row"]) in family(n)[0]]; yes = [r for r in L if PICK[n][1](r["name"])] if n in PICK else L
    if not yes or n in PICK and (len(yes) != PICK[n][2] or len(yes) == len(L)): stop(f"แถว {n}: เลือกได้ {len(yes)} จาก {len(L)} บรรทัด ไม่ตรงที่คาด")
    k = {id(r) for r in yes}; return yes, [r for r in L if id(r) not in k]


def whole(R):
    """every row of the table has the number of lines defs.py asks for"""
    want, have = {}, {}
    for d in F.A + F.B: n = d["rows"][0]; want[n] = want.get(n, 0) + F.cells(d) * (3 if d.get("side") == "learn" and n != 54 else 2)
    want[285] += 6                                                               # the same cells entered one minute later, for the system only (run29.py:38)
    for r in R: n = int(r["row"]); have[n] = have.get(n, 0) + 1
    if want != have: stop(f"จำนวนบรรทัดต่อแถวไม่ตรง defs.py: {[(n, want.get(n), have.get(n)) for n in sorted({*want, *have}) if want.get(n) != have.get(n)][:8]}")


def holds(vols, name):
    """r29_plan.md: no profit is true while gold moves no more than vol times what was measured · it holds as far as the first of them · used wherever this program says there is no profit (X3-01, X3-07)"""
    far = min(vols)
    if any(math.isnan(v) for v in vols): stop(f"ไม่มีค่าความแกว่งที่ใช้ได้: {name}")
    return f"ใช้ได้เมื่อทองแกว่งไม่เกิน {math.floor(far * 100) / 100:.2f} เท่าของปี 2012–2020 (แกว่งคิดเป็นเปอร์เซ็นต์ ที่ราคาทอง $4,132)" if math.isfinite(far) else "ใช้ได้ไม่ว่าทองแกว่งเท่าไร (ที่ราคาทอง $4,132)"


def profit(L, other=None):
    """table ฉ on the lines L → (word, text, next steps) · other = {price: {(name, way): line}}"""
    K = {}; [K.setdefault(word(r), []).append(r) for r in L]; get = lambda k: K.get(k, []); M = [r for r in L if word(r) != REPORT]; steps, T = [], []
    if not M: return OPEN, "มีแต่บรรทัดรายงานแรง ไม่มีบรรทัดที่ตอบเรื่องกำไร", ["ขั้นถัดไป: ไม่มี ใบนี้รายงานแรงอย่างเดียว"]
    win = get(REAL) or get(SAME)
    if win:
        for r in sorted(win, key=lambda r: -num(r, "lo39"))[:5]: T.append(f"{r['name']} {r['way']}: สุทธิ {cash(num(r, 'net'))} ต่อไม้ที่ต้นทุน $0.39 (ขอบล่าง {cash(num(r, 'lo39'))}) {r['n']} ไม้" + "".join(f" · {x}" for x in edge(r)) + abroad(r, other))
        T.insert(0, f"มีกำไรหลังต้นทุน {len(win)} จาก {len(M)} บรรทัดผล" + (f" · {ASKED}" if all(map(asked, win)) else "")); T += [f"และอีก {len(win) - 5} บรรทัดใน table.csv"] if len(win) > 5 else []
    T.append("นับบรรทัดผล: " + " ".join(f"{w} {len(get(k))}" for w, k in (("มีกำไรจริง", REAL), ("มีกำไรแต่ใช้ยืนยันไม่ได้", SAME), ("ไม่มีกำไร", NONE), ("บอกไม่ได้", UNK), ("วิธีไม่ไวพอ", INS), ("ไม้น้อยกว่า 30 วัน", FEW)) if get(k)) + f" จาก {len(M)}" + (f" · รายงานแรงไม่นับ {len(get(REPORT))}" if get(REPORT) else ""))
    top = max((num(r, "hi28") for r in M if word(r) != FEW), default=None)
    if top is not None and not math.isfinite(top): stop(f"ขอบบนว่าง: {M[0]['name']}")
    if not win and top is not None: T.append(f"ถ้ามีกำไร ไม่เกิน ${math.ceil(top * 100 - 1e-9) / 100:.2f} ต่อไม้ (ขอบบนสูงสุดที่ต้นทุน $0.28)" if top > 0 else "กติกาที่รันไม่มีกำไรที่ต้นทุน $0.28 แต่วิธีนี้ไม่ไวพอ จึงไม่ปิดคำถาม" if get(INS) else "ไม่มีกำไรที่ต้นทุน $0.28")
    if get(FEW): d = [int(r["days"]) for r in get(FEW)]; T.append(f"วัดไม่ได้ {len(d)} บรรทัดเพราะมีไม้ {min(d)}–{max(d)} วัน")
    shut = [r for r in get(REAL) + get(SAME) if barred(r["row"], r["name"], r["way"])]; free = [r for r in get(REAL) if r not in shut]
    if win and shut: steps.append((SEEN if int(M[0]["row"]) in F.SEEN21 else f"ขั้นถัดไป: {BREAK21}") + (f" ({len(shut)} จาก {len(get(REAL) + get(SAME))} บรรทัดที่มีกำไร)" if len(shut) < len(get(REAL) + get(SAME)) else ""))
    if free: steps.append("ขั้นถัดไป: กติกาเลือกระบบ r29_worth_plan.md §12–13 แล้วข้อสอบปี 2021–2026 ที่วินเป็นผู้สั่ง")
    if get(SAME): steps.append("ขั้นถัดไป: ต้องวัดกับปีที่คำถามไม่ได้มาจาก")
    slow = [r for r in get(UNK) if num(r, "lo39") > 0]; dim = [r for r in get(UNK) if not num(r, "lo39") > 0]
    if slow:
        sec = M[0]["row"] == "285"; T.append(f"มีกำไรเมื่อเข้าตรงเวลา แต่หายเมื่อเข้าช้า{' (วินาทีที่ 8 แทนวินาทีที่ 3)' if sec else ' 1 นาที'} {len(slow)} บรรทัด: " + " / ".join(f"{r['name']} {r['way']} ตรงเวลา {cash(num(r, 'net'))} ช้า {cash(num(r, 'late1'))}" + (f" (วินาทีที่ 5 {cash(num(r, 'sec5'))} · ช้า 1 นาที {cash(num(r, 'late2'))})" if sec else "") for r in sorted(slow, key=lambda r: -num(r, "lo39"))[:5])); steps.append("ขั้นถัดไป: วัดความช้าจริงของการส่งคำสั่งของ EA กับ Exness")
    if M[0]["row"] == "275" and dim: steps.append("ขั้นถัดไป: ต้องใช้เกณฑ์ที่นับชั่วโมงแรกของสัปดาห์ พร้อม spread จริงตอนเปิดสัปดาห์"); dim = []
    if dim:
        need = lambda r: RENT / (num(r, "week") * 365.25 / 7); big = max(dim, key=lambda r: int(r["n"])); steps.append(f"ขั้นถัดไป: บรรทัดที่มีไม้มากสุด {big['name']} {big['way']} เห็นกำไรได้เล็กสุด ${num(big, 'find'):.2f} ต่อไม้ · ต้องได้ ${need(big):.2f} ต่อไม้จึงพอค่าเครื่อง $180 ต่อปี · บรรทัดที่เห็นได้ละเอียดพอ {sum(num(r, 'find') <= need(r) for r in dim)} จาก {len(dim)}")
    if get(INS): steps.append("ขั้นถัดไป: เปลี่ยนวิธีเรียนที่เจอแนวโน้มที่ฝังได้ก่อนวัดกับทองอีก (สมุดแถว 344)")
    if get(FEW): steps.append("ขั้นถัดไป: ข้อมูลปี 2012–2020 มีเหตุไม่พอ ต้องใช้ช่วงปีอื่น")
    if len(get(NONE)) == len(M):
        return NOT, " · ".join(["ภายใต้วิธีที่ทดสอบ", *T, holds([num(r, "vol") for r in M], M[0]["name"])]), ["ขั้นถัดไป: ไม่ทำซ้ำด้วยวิธีและข้อมูลเดิม เปิดใหม่เมื่อวิธีหรือข้อมูลต่างจากนี้"]
    return FOUND if win else OPEN, " · ".join(T), steps


def edge(r):
    """labels of a proven line that is close to the edge (r29_before_open.md 12 and 15)"""
    import run29; return V.near(r, run29.SHARE[r["pool"]], run29.PRIOR[r["pool"]])


def abroad(r, other):
    """mean net profit of the same line at the other two prices, and the label of worth.final"""
    if not other: return ""
    k = (r["name"], r["way"]); O = {n: T.get(k) or stop(f"ราคา{n} ไม่มีบรรทัด {k}") for n, T in other.items()}; out = " · ราคา " + " ".join(f"{SPOT[n]} {cash(num(x, 'net')) if int(x['n']) else 'ไม่มีไม้'}" for n, x in O.items())
    if word(r) != REAL: return out
    import ga1_open as G
    return out + fallen(json.loads(G.kept(r)["worth"]), {n: G.single(x) for n, x in O.items()})


def fallen(x, Z):
    """the label of the other prices by section 13.2, the same easing as the list Win chooses from (X6-01)"""
    import worth; return worth.label(worth.final(ease(x), {n: ease(v) for n, v in Z.items()})["flip"]).replace("*", "")


def told(s, d, lo, hi, more, less, same): return "วัดไม่ได้ ไม้น้อยกว่า 30 วัน" if s == V.DARK else f"{more if lo > 0 else less if hi < 0 else same} {d:+.3f} (ขอบ {lo:+.3f} ถึง {hi:+.3f})"
def force(r): return size(r), size(r) - SPLIT * num(r, "se") / num(r, "sd")          # strength before costs, and its lower bound in rule ช 9


def differ(n, R, P):
    """rule ช 9 → (word, sentences) · P = pairs.csv"""
    Z = []
    for label, a, b in V.states()[n]: a, b = V.find(R, *a), V.find(R, *b); s, d, lo, hi, _ = V.compare(a, b, P[label], V.SHARE7, SPLIT); Z.append((label, s, d, lo, hi, a, b, None if s == V.DARK else (lo > 0) - (hi < 0)))
    said = " · ".join(f"{label}: {told(s, d, lo, hi, 'แรงกว่า', 'อ่อนกว่า', 'บอกไม่ได้')}" + ("" if k is None else " · แรงของสองช่อง " + " เทียบ ".join(f"{x:+.3f} (ขอบล่าง {y:+.3f})" for x, y in map(force, (a, b)))) for label, s, d, lo, hi, a, b, k in Z); K = [z[7] for z in Z]
    if n in (56, 66): return (FOUND if any(K) else OPEN), said
    want = -1 if n == 57 else 1; yes = [force(b if n == 57 else a)[1] > 0 for *_, a, b, k in Z if k == want]      # 57: a strength that became smaller must have been there · 189: the cell asked about must have one
    return (FOUND if any(yes) and -want not in K else NOT if all(k == -want for k in K) else OPEN), said + (" · ผลต่างเข้าเกณฑ์ แต่ช่องที่ถามยังไม่รู้ว่ามีแรงไหม" if yes and not any(yes) else "")


def stronger(n, R, P):
    """rows that ask whether the signal becomes stronger · rule ก · P = pairs.csv"""
    tell = lambda s: V.ALONE if s == V.DEEPER and n != 299 else s                 # only row 299 has a cell on the other side; the judgement keeps the word of compare (X6-02)
    if n == 251: name, a, b = V.GROWS; s, d, lo, hi, _ = V.compare(V.find(R, *a), V.find(R, *b), P[name]); return FOUND if s == V.UP else NOT if s != V.DARK and hi <= 0 else OPEN, f"{name}: {tell(s)}" + ("" if s == V.DARK else f" {d:+.3f} (ขอบ {lo:+.3f} ถึง {hi:+.3f})")
    Z = [(name, way, *V.compare(V.find(R, n, w, way), V.find(R, o, its, way), P[f"{name} {way}"])[:4], n != 299 or V.turn_free(R, P, name, way, w, its)) for m, name, w, way, o, its in V.pairs() if m == n] or stop(f"แถว {n} ไม่มีประโยคเทียบ")
    said = " · ".join(f"{name} {way}: {tell(s)}" + ("" if s == V.DARK else f" {d:+.3f} (ขอบ {lo:+.3f} ถึง {hi:+.3f})") + ("" if free or s != V.UP else " แต่ไม่ชนะนาฬิกาฝั่งตรงข้าม") for name, way, s, d, lo, hi, free in Z); G = {}
    for name, way, s, *_ in Z: G.setdefault(name, []).append(s)                     # row 299: the two sides of one clock are one question
    return FOUND if any(z[2] == V.UP and z[6] for z in Z) else NOT if all(any(s in (V.WORSE, V.DEEPER) for s in v) and not any(s in (V.UP, V.MAYBE) for s in v) for v in G.values()) else OPEN, said


def helped(n, S, far=()):
    """rows 340 and 341 from the record of system S · far = the same record at the other prices"""
    v = S["S"]["versus"]; c, mean = v["each"][MODE[n]]; z = v["39"]; good = v["say"] == "ช่วยจริง" and mean is not None and mean > 0
    return FOUND if good else OPEN, f"ระบบ S ได้เงินมากกว่า B ไหม: {v['say']} · ต่างต่อปี {cash(z['total'])} (ขอบ {cash(z['lo'])} ถึง {cash(z['hi'])}) ที่ต้นทุน $0.39 ปี 2015–2020{' · ขึ้นกับราคาทอง' if any(x['S']['versus']['say'] != v['say'] for x in far) else ''} · {MODE[n]}อย่างเดียว {c} ครั้ง " + (f"วัดแยกทีละวิธีแล้วได้เฉลี่ย {cash(mean)} ต่อครั้ง แต่ไม่มีขอบความคลาด" if mean is not None else "ไม่มีครั้งให้วัด")


def answer(n, R, S=None, other=None, more=None, far=(), pairs=None):
    """the whole text of row n"""
    if n in MODE: head, said = helped(n, S, far); return f"{head} · {said} · ขั้นถัดไป: " + ("ยืนยันกับปีอื่นพร้อมระบบ S" if head == FOUND else "วัดทีละวิธีพร้อมขอบความคลาดในใบถัดไป")
    L, rest = chosen(n, R); head, text, steps = profit(L, other); tag = f" {GOLD}" if head == NOT else ""; K = KIND.get(n, "กำไร"); said = ""
    if K in ("ต่างกัน", "แรงขึ้นไหม"): now, said = (differ if K == "ต่างกัน" else stronger)(n, R, pairs); said += f" · {ASKED}" if now == FOUND and any(map(asked, L)) else ""; text = f"{said} · เรื่องกำไร: {head}{tag} {text}"; head, tag = now, f" {WAY}" if now == NOT else ""
    elif K == "แรงเท่าไร" and n != 298: text = "แรงก่อนต้นทุน: " + " · ".join(f"{r['name']} {r['way']} " + (f"{size(r):+.3f} (ขอบ {size(r) - num(r, 'crit') * num(r, 'se') / num(r, 'sd'):+.3f} ถึง {size(r) + num(r, 'crit') * num(r, 'se') / num(r, 'sd'):+.3f})" if int(r["days"]) >= 30 else "วัดไม่ได้") for r in L) + f" · เรื่องกำไร: {head}{tag} {text}"; head, tag = OPEN, ""
    elif n == 298 or K.startswith("ดีขึ้น"): text = ("" if n == 298 else "ยังไม่ทดสอบความต่างจากตัวเทียบ · ") + f"เรื่องกำไร: {head}{tag} {text}"; head, tag = OPEN, ""
    elif n in BESIDE: text = f"เทียบ: {stronger(n, R, pairs)[1]} · เรื่องกำไร: {head}{tag} {text}"; head, tag = (OPEN, "") if n == 297 and head == FOUND else (head, tag)      # rule ช 13 (Y4-02)
    if n == 285: text = f"ใช้เป็นสัญญาณได้ไหม: {head}{tag} {text}"; head, tag = FOUND, ""
    if head == NOT and more and n in more and n != 297: text, head, tag = f"ส่วนที่ทดสอบ: {head}{tag} {text}", OPEN, ""; steps = [x for x in steps if "ไม่ทำซ้ำ" not in x] + [f"ขั้นถัดไป: ดูผลที่แถว {m[1]}" if (m := re.search(r"ผลอยู่ที่แถว (\d+)", more[n])) else REST]      # a part is not tested = the question is still open (rule ช 13, Y4-01)
    also = ["กติกาที่ทดสอบ: " + " / ".join(dict.fromkeys(str(d.get("sig") or d.get("how")).replace("|", "/") for d in F.A + F.B if n in d["rows"]))] + [f"ใช้ช่องร่วมกับแถว {', '.join(map(str, x))}" for x in [family(n)[1]] if x] + ([f"ช่องที่ไม่ได้ใช้ตอบแถวนี้ {len(rest)} บรรทัดผล"] if rest else []) + ([NOTE[n]] if n in NOTE else []) + ([f"ยังไม่ทดสอบ: {more[n]}"] if more and n in more else [])
    if any(word(r) in (REAL, SAME) for r in L) and learned(n): also.append(BLIND)
    import run29
    if n in run29.APART: also.append("เฉพาะปีหลังงานต้นทาง ไม่มีขอบความคลาด: " + " / ".join(f"{r['name']} {r['way']} " + ("ไม่มีไม้" if r["apart"] in ("", "nan") else f"{cash(num(r, 'apart'))} (ราว {int(r['n']) / max(int(r['years']), 1) * (2021 - run29.APART[n]):.0f} ไม้ ประมาณจากไม้ต่อปี)") for r in L))
    return " · ".join([head + tag, text, *also, *steps])


def reached(K, use):
    """words for the lines whose profit reaches the line · K = all of them, use = the ones that may answer "found" """
    tell = lambda L, why: " / ".join(f"{r['name']} {r['way']}{' (' + r['real'] + ')' if why else ''}" for r in L[:10]) + (f" และอีก {len(L) - 10}" if len(L) > 10 else ""); rest = [r for r in K if r not in use]; old = [r for r in use if asked(r)]
    return (f" · ใช้ตอบว่าพบ: {tell(use, False)}" if use else "") + (f" · ถึงเส้นแต่ใช้ตอบไม่ได้: {tell(rest, True)}" if rest else "") + (f" · {ASKED}: {tell(old, False)}" if old else "")


def verdict(n, maths, R, S):
    """table ช 12 → (opening words of a row that a person writes, numbers that go with it) · wording the program does not know = stop"""
    L = {p: [re.sub(r"^\[(?!\$)[^\]]*\] ", "", x) for x in maths.get(p, ())] for p in TEXT.get(n, ())}; gone = [p for p, x in L.items() if not x or "ยังไม่มีคำตอบ" in x[0]]; A = L[TEXT[n][0]] if n in TEXT else []
    if n == 295: return FOUND, "คงคำตอบเดิม: สม่ำเสมอขึ้น 8 จาก 8 ปี" + (f" · ส่วนเพิ่มยังไม่มีคำตอบ: {', '.join(gone)}" if gone else "")
    if n in TEXT and TEXT[n][0] in gone: return OPEN, "ยังไม่มีคำตอบ"
    one = lambda rx: (lambda k: k[0] if len(k) == 1 else stop(f"แถว {n}: อ่านคำตอบไม่ได้ พบ {len(k)} บรรทัด: {rx}"))([m for x in A if (m := re.match(rx, x))])
    if n in (20, 105):
        D = {(int(m[1]), int(m[2])): (m[3][:6], float(m[4] or 0)) for x in A if (m := re.match(r"m (\d+) เว้น ([01]) นาที: (วิ่งต่อ|ย้อน|ไม่พบ ขนาดไม่เกิน \$([\d.]+)) · (?:เกินต้นทุน|ไม่เกินต้นทุน|บอกไม่ได้) · ", x))}; want = ("วิ่งต่อ"[:6], "ย้อน") if n == 20 else ("ย้อน",)
        if set(D) != {(m, k) for m in (1, 5, 15, 60, 240) for k in (0, 1)}: stop(f"แถว {n}: อ่านคำตอบได้ {sorted(D)}")
        hit = [m for m in (1, 5, 15, 60, 240) if D[m, 1][0] in want]; near = [m for m in (1, 5, 15, 60, 240) if D[m, 0][0] in want and m not in hit]; small = all(D[m, 1][0] == "ไม่พบ " and D[m, 1][1] <= .28 or n == 105 and D[m, 1][0] == "วิ่งต่อ"[:6] for m in (1, 5, 15, 60))
        return FOUND if hit else NOT + " " + WAY if small else OPEN, (f"ระยะที่พบ {hit} นาที" if hit else "") + (f" · พบเฉพาะแบบไม่เว้นที่ {near} นาที อาจเป็นผลของราคาเสนอระยะสั้น" if near else "") + (f" · 240 นาที: ขนาดไม่เกิน ${D[240, 1][1]:.3f}" if D[240, 1][0] == "ไม่พบ " else "")
    if n in (283, 301):
        D = {m[1]: m[2] for x in A if (m := re.match(r"\[\$0\.39\] \('(.+?)\): (ใช่|ไม่|ขึ้นกับรูปแรงหรือปี) · ", x))}; k = [v for w, v in D.items() if w.startswith("box'" if n == 283 else "cash'")]
        if len(D) != 7 or len(k) != (4 if n == 283 else 1): stop(f"แถว {n}: อ่านคำตอบได้ {D}")
        return FOUND if "ใช่" in k else NOT + " " + WAY if set(k) == {"ไม่"} else OPEN, f"แบบที่ได้ ใช่ {k.count('ใช่')} จาก {len(k)}" + (" · เรื่องเงินยังไม่มีคำตอบ" if "exit" in gone else "")
    if n in (310, 311):
        tail = "เทียบจากค่ากลาง ไม่มีขอบความคลาด"
        if n == 310 and any(x.startswith("ไม่มีช่องที่คาดว่ามีกำไร") for x in A): return OPEN, "ไม่มีช่องที่คาดว่ามีกำไร · " + tail
        w = one(r"คำตอบ S3" + ("s" if n == 311 else "") + r": ([^·]+?)(?: ·|$)")[1]; good, dark = ("ใช่", "ใช่เฉพาะการกันทุนหมด"), ("ไม่ได้ใช้งาน", "ไม่มีอะไรให้กัน", "ไม่มีสูตรให้วัด")
        if w != "ไม่" and w not in good and not w.startswith(("กันได้ แต่แลกด้วยรายได้ $", *dark)): stop(f"แถว {n}: คำที่ไม่รู้จัก {w}")
        return NOT + " " + WAY if w == "ไม่" else OPEN if w.startswith(dark) else FOUND, f"{w} · {tail}"
    if n == 315:
        out, yes = [], False
        for name, pool in (("แถวอื่น", "O"), ("แถว 235 236", "I")):
            m = one(name + r" ([\d,]+) ช่อง · กำไรสุทธิเกินศูนย์: (?:ประมาณอย่างน้อย ([\d,]+) ช่อง|ยังไม่พบหลักฐานว่ามี)"); K = [r for r in R if r["pool"] == pool and r["report"] != "True" and r["way"] in (V.FOLLOW, V.FADE) and int(r["days"]) >= 30]; k = int((m[2] or "0").replace(",", "")); own = sum(asked(r) and num(r, "net") / num(r, "se") > 1 for r in K)
            if len(K) != int(m[1].replace(",", "")): stop(f"แถว 315 {name}: ตารางมี {len(K)} บรรทัด maths.txt มี {m[1]}")
            yes |= k > own; out.append(f"{name}: อย่างน้อย {k:,} · บรรทัดติดป้ายที่เด่นพอ {own:,}")
        return FOUND if yes else OPEN, " · ".join(out)
    if n == 333:
        a, b = one(r"ก: (เพิ่มแรง|ไม่เพิ่มแรง|บอกไม่ได้) · แรง ([-+][\d.]+) เทียบ"), one(r"ข: ผลต่าง (ได้เงินเพิ่ม|ไม่ได้เงินเพิ่ม|บอกไม่ได้)"); yes = ["ก"] * (a[1] == "เพิ่มแรง" and float(a[2]) > 0) + ["ข"] * (b[1] == "ได้เงินเพิ่ม")
        return FOUND if yes else NOT + " " + WAY if (a[1], b[1]) == ("ไม่เพิ่มแรง", "ไม่ได้เงินเพิ่ม") else OPEN, f"ก {a[1]} · ข {b[1]}" + (f" · พบจากข้อ {' และ '.join(yes)}" if yes else "") + (" · แรงนี้ไม่มีขอบ" if "ก" in yes else "")
    if n == 321:
        B = [(m[1], m[2]) for x in A if (m := re.match(r"(?:การคัด|เวลาถือ) แถว (290|316) [^:]*: (โตขึ้น|ไม่โต|บอกไม่ได้) · ", x))]; K = [(r, *V.reach(r)) for r in R if int(r["row"]) == 290 or int(r["row"]) == 316 and " เรียนน้ำหนัก " in r["name"]]; hits = [r for r, s, _ in K if s == "ถึง"]; grow = {x for x, y in B if y == "โตขึ้น"}; use = [r for r in hits if r["way"] == V.FOLLOW and word(r) in (REAL, SAME) and r["row"] in grow]; fine = [s for r, s, line in K if s != V.DARK and num(r, "crit") * num(r, "se") <= line]
        if len(B) != 9 or len(K) != 40: stop(f"แถว 321: เส้นความชัน {len(B)} ต้องเป็น 9 · บรรทัด {len(K)} ต้องเป็น 40")
        return FOUND if use else NOT + " " + WAY if fine and not hits and set(fine) == {"ไม่ถึง"} else OPEN, "ความชัน " + " ".join(f"{w} {sum(y == w for _, y in B)}" for w in ("โตขึ้น", "ไม่โต", "บอกไม่ได้")) + f" · บรรทัดที่ถึงเส้น {len(hits)} · วัดไม่ละเอียดพอ {len(K) - len(fine)} จาก {len(K)}" + reached(hits, use)
    if n == 294: a = V.year2011("\n".join(A))[1]; m = re.search(r"ใช้เพิ่มหลักฐาน: (ได้|ไม่ได้) ·", a); return (OPEN, "ยังไม่มีคำตอบ") if not m else ("ใช้ได้", "") if m[1] == "ได้" else ("ไม่พบว่าใช้ได้ " + WAY, "")
    if n == 179: k = [r for r in R if word(r) != REPORT and V.reach(r)[0] == "ถึง"]; use = [r for r in k if word(r) in (REAL, SAME)]; return FOUND if use else OPEN, f"บรรทัดที่ถึงเส้น {len(k)}" + reached(k, use)
    if n in (183, 229): k = [m for m in F.PART[n][1] if profit(chosen(m, R)[0])[0] == FOUND]; return FOUND if k else OPEN, f"แถวที่พบเรื่องกำไร {k} เฉพาะส่วนที่ใบนี้ทดสอบ" if k else "แถวที่ชี้ไม่มีคำว่าพบเรื่องกำไร"
    if n == 178:
        import run29
        if set(S) != set(run29.SYSTEMS): stop(f"แถว 178: ระบบรวม {sorted(S)}")
        none = all(z["real"] == "ไม่มีกำไร" for z in S.values()); k = [s for s, z in S.items() if z["real"].startswith("มีกำไร") and z["worth"]["short"] == 0]; return FOUND if k else f"{NOT} {GOLD}" if none else OPEN, f"มีกำไรและทุนไม่เคยขาด: {', '.join(k) or 'ไม่มี'}" + (" · " + holds([float(z["vol"]) for z in S.values()], "ระบบรวม") if none else "") + "".join((f" · {s}: {ASKED} (ไม้จากช่องเหล่านี้ {S[s]['asked']:,} จาก {S[s]['n']:,})" if S[s]["asked"] or S[s]["real"] != "มีกำไรจริง" else "") + (f" · {s}: ไม่ได้นับช่องที่ยืดหรือสลับไม้" if s in ("S", "S0") else "") for s in k)      # a label on a system can come from a cell that only held or turned a trade
    if n == 256: return OPEN, "ต้นทุนต่อไม้ที่ทำให้กำไรเป็นศูนย์: " + " · ".join(f"{s} " + (cash(z["gross"]) if z["n"] and z["gross"] is not None and math.isfinite(z["gross"]) else "คิดไม่ได้" if z["n"] else "ไม่มีไม้") for s, z in S.items())
    if n in ALWAYS: return OPEN, ALWAYS[n]
    stop(f"แถว {n} ไม่อยู่ในตาราง ช 12")


ALWAYS = {**{n: "ผลรุ่น v1 ใช้ไม่ได้" for n in (34, 166)}, **{n: "ใบนี้ไม่ได้ทดสอบคำถามตรง" for n in (43, 139, 152, 171, 182)}}


def texts(n, maths, R, heads, S):
    """what the run gave for a row that a person must write"""
    out = [x for p in TEXT.get(n, ()) for x in maths[p]] + ([NOTE[n]] if n in NOTE else [])
    if n == 294: out = ["\n".join(V.year2011("\n".join(maths["first"])))] + out
    if n == 321: out += ["\n".join(V.strength(R))]
    if n in F.PART: done, by, rest = F.PART[n]; out = [f"ใบนี้ตอบ: {done}", *(f"ดูแถว {m}: {heads[m]}" if m in heads else "ระบบรวม: " + " · ".join(f"{k} {z['n']} ไม้ {z['real']}" for k, z in S.items()) for m in by), f"ยังไม่ทดสอบ: {rest}", *out]
    return "\n".join(out) or stop(f"แถว {n} ไม่มีข้อความคำตอบในผล")


TABLE = sorted({n for d in F.A + F.B for n in d["rows"]}); HUMAN = sorted({*TEXT, *F.PART} - set(TABLE))


def home(out, n):
    return next((d for d in (os.path.join(out, n), *sorted(glob.glob(os.path.join(glob.escape(out), f"redo_*_{n}")))) if os.path.exists(os.path.join(d, "systems.json"))), None) or stop(f"ราคา{n} ยังไม่มีตารางหลัก")
def load(d): return list(csv.DictReader(open(os.path.join(d, "table.csv"), encoding="utf-8-sig")))


def count(d, R, S):
    """puts in every system how many of its trades were opened by a cell asked about after gold was seen (trades.csv keeps the cell that opened the trade)"""
    own = {r["name"] for r in R if asked(r)}; held_ = collections.Counter(); past = collections.Counter()
    for r in csv.DictReader(open(os.path.join(d, "trades.csv"), encoding="utf-8-sig")): held_[r["ระบบ"]] += 1; past[r["ระบบ"]] += r["ช่อง"] in own
    if bad := {k: (held_[k], z["n"]) for k, z in S.items() if held_[k] != (z["n"] or 0)}: stop(f"จำนวนไม้ใน trades.csv ไม่ตรง systems.json: {bad}")
    [z.update(asked=past[k]) for k, z in S.items()]


def build(out, before, two):
    """→ the record: everything the draft says, from the files only"""
    D = {n: home(out, n) for n in PRICES}; T = {n: load(D[n]) for n in PRICES}; [whole(x) for x in T.values()]; R = T["ฐาน"]; pairs = V.paired(two); start = json.load(open(os.path.join(out, "start.json"), encoding="utf-8")); S = json.load(open(os.path.join(D["ฐาน"], "systems.json"), encoding="utf-8"))["systems"]
    count(D["ฐาน"], R, S)
    import ga1_open as G; M = [p for n in PRICES for p in (os.path.join(d, "maths.txt") for d in G.folders(out, n)) if os.path.exists(p)]; far = [json.load(open(os.path.join(D[n], "systems.json"), encoding="utf-8"))["systems"] for n in PRICES[1:]]; field = {r["ที่มา"] for x in T.values() for r in x}; B, _ = book(before); more = untested(); other = {n: {(r["name"], r["way"]): r for r in T[n]} for n in PRICES[1:]}
    if len(field) != 1 or (start["fake"] is None) == any("จำลอง" in x for x in field): stop(f"ที่มาของผลไม่ตรงกัน: {field} {start['fake']}")
    field = field.pop(); mark = "" if start["fake"] is None else "ราคาจำลอง · "; A = {n: mark + answer(n, R, S, other, more, far, pairs) + f" · ที่มา: {field} ปี 2012–2020 ใบ GA-1" for n in (*TABLE, *MODE)}; maths = {p: G.marked(out, p) for p in {p for v in TEXT.values() for p in v}}
    if any("|" in a or "\n" in a for a in A.values()): stop("คำตอบมีอักษรที่ทำให้ตารางสมุดเสีย")
    return dict(field=field, gold=start["fake"] is None, files={os.path.relpath(p, out).replace(os.sep, "/"): sha(p) for p in sorted({*M, os.path.join(out, "start.json"), *(os.path.join(d, x) for d in D.values() for x in ("table.csv", "systems.json")), os.path.join(D["ฐาน"], "trades.csv")})}, register=sha(before), pairs=sha(two), rows={str(n): dict(answer=a, old=B[n][1]) for n, a in A.items()}, human={str(n): (lambda h: dict(head=h[0], text=f"{mark}คำขึ้นต้น: {h[0]}\n{h[1]}\n{texts(n, maths, R, A, S)}", old=B[n][1]))(verdict(n, maths, R, S)) for n in HUMAN})


def draft(out, two, to, before=BOOK):
    J = build(out, before, two); J["out"], J["two"] = os.path.abspath(out), os.path.abspath(two); B, _ = book(before)
    with open(to, "x", encoding="utf-8") as f: f.write("\n".join([f"# ร่างคำตอบ GA-1 · {J['field']}" + ("" if J["gold"] else " · ห้ามใช้กับสมุด"), "", "ทุกแถว: ต้นทุนของไม้ที่เข้า 18:05 นิวยอร์กอาจต่ำกว่าจริง ตัวที่จะสอบต้องวัดกับ Exness ก่อน", "", *(f"## แถว {n}: {B[int(n)][0]}\n{z['answer']} · เดิม: {z['old']}\n" for n, z in J["rows"].items()), "# แถวที่คนเขียนข้อความเองต่อจากคำขึ้นต้นของโปรแกรม และให้ SE ตรวจ", *(f"## แถว {n}: {B[int(n)][0]}\n{z['text']}\n" for n, z in J["human"].items())]))
    json.dump(J, open(to + ".json", "x", encoding="utf-8"), ensure_ascii=False, indent=1); print(f"ร่าง {len(J['rows'])} แถว · คนเขียนเอง {len(J['human'])} แถว · {J['field']}"); return 0


def compare_books(J, before, after):
    """→ (errors, lines for the engineer)"""
    (B, b), (A, a) = book(before), book(after); bad, see = [], []
    if len(a) < len(b): return ["สมุดสั้นลง"], see
    for i, x in enumerate(b, 1):
        y, n = a[i - 1], str(i)
        if n not in J["rows"] and n not in J["human"]: bad += [f"แถว {n} ไม่อยู่ในร่างแต่ถูกแก้"] if x != y else []; continue
        p, q = B[i], A.get(i) or []
        if len(p) != len(q) or p[0] != q[0]: bad.append(f"แถว {n} ช่องหรือคำถามเปลี่ยน"); continue
        bad += [f"แถว {n} ช่อง {k + 1} ข้อความเดิมหาย" for k in range(2, len(p)) if not q[k].startswith(p[k])]
        if n in J["rows"]: bad += [] if q[1] == f"{J['rows'][n]['answer']} · เดิม: {p[1]}" else [f"แถว {n} คำตอบไม่ตรงร่าง"]
        elif q[1] == p[1] or not q[1].endswith(f" · เดิม: {p[1]}"): bad.append(f"แถว {n} ยังไม่เขียนคำตอบ หรือคำตอบเดิมหาย")
        elif not q[1].startswith(J["human"][n]["head"] + " "): bad.append(f"แถว {n} คำขึ้นต้นไม่ตรงตาราง ช 12: ต้องเป็น {J['human'][n]['head']}")
        else: see.append(f"คนเขียนเอง แถว {n}: {q[1][:300]}")
    new = a[len(b):]; bad += [] if all(x.startswith("|") for x in new) else ["บรรทัดใหม่ไม่ใช่แถวของตาราง"]
    return bad, see + [f"บรรทัดใหม่ {i}: {x}" for i, x in enumerate(new, len(b) + 1)]


def check(js, before, after=BOOK):
    J = json.load(open(js, encoding="utf-8")); bad = [] if J["gold"] else ["ผลไม่ใช่ทองจริง ห้ามใช้กับสมุด"]
    if not bad: bad += [] if {**build(J["out"], before, J["two"]), "out": J["out"], "two": J["two"]} == J else ["JSON ไม่ตรงกับผลหรือสมุดก่อนแก้ (ผล ร่าง หรือสมุดก่อนแก้ไม่ใช่ไฟล์ที่ใช้ร่าง)"]; more, see = compare_books(J, before, after); bad += more; print("\n".join(see))
    print("\n".join(["CHECK " + ("DIFFERENT " + str(len(bad)) if bad else "SAME"), *bad])); return bool(bad)


def table(out, to, before=BOOK):
    """the map: one line per row, from the same functions the draft uses"""
    R = load(home(out, "ฐาน")); whole(R); B, _ = book(before); more = untested(); none = {n: w for w, v in F.OUT.items() for n in v}; L = ["| แถว | คำถาม | ชนิด | ที่ตอบหลัก | บรรทัดผลที่นับ | ไม่นับ | ยังไม่ทดสอบ | ข้อความคู่ผล |", "|---|---|---|---|---|---|---|---|"]
    short = lambda L: " / ".join(sorted({re.sub(r"^\d+ · ", "", r["name"]) for r in L})[:12]) + (" …" if len({r["name"] for r in L}) > 12 else "")
    for n in sorted({*TABLE, *MODE, *HUMAN}):
        if n in MODE: a = (KIND[n], "S − B ใน systems.json", MODE[n], "–")
        elif n in HUMAN: a = ("อ่านจากที่อื่น", "maths.txt" if n in TEXT else "PART: " + ", ".join(map(str, F.PART[n][1])), "คนเขียน", "–")
        else: yes, rest = chosen(n, R); a = (KIND.get(n, "กำไร"), f"table.csv แถว {', '.join(map(str, family(n)[0]))}", f"{len(yes)}: {short(yes)}", f"{len(rest)}: {short(rest)}" if rest else "–")
        pair = ([NOTE[n]] if n in NOTE else []) + ["เมื่อพบ: " + ASKED] * (n in TABLE and any(map(asked, chosen(n, R)[0]))); L.append("| " + " | ".join(str(x).replace("|", "/") for x in (n, B[n][0], *a, more.get(n, "–"), " · ".join(pair) or "–")) + " |")
    lost, old = ([n for n, c in B.items() if c[1].startswith(w) and n not in {*TABLE, *MODE, *HUMAN, *none}] for w in ((OPEN, "ยังไม่ทดสอบ"), FOUND))
    if lost: stop(f"แถวค้างที่ไม่มีที่ตอบ {lost}")
    L += ["", f"แถวค้างที่ใบนี้ไม่ตอบ (เหตุใน OUT): {sorted(n for n in none if n not in {*MODE, *HUMAN})}", f"แถวที่มีคำตอบ \"พบแต่ยังไม่ยืนยัน\" อยู่แล้วและใบนี้ไม่ได้ทดสอบ: {old}"]; open(to, "x", encoding="utf-8").write("\n".join(L) + "\n"); print(f"ตาราง {len(TABLE)} · วิธีใช้สัญญาณ {len(MODE)} · คนเขียน {len(HUMAN)} · แถวค้างที่ไม่มีที่ตอบ {len(lost)}"); return 0


# ---- selftest ----
def cases(M, R0, full):
    """names of the cases that fail on module M · R0 = lines of a rehearsal, only their names and ways are used"""
    bad = []; flat = dict(real="ไม่มีกำไรทิศนี้", hi28=-.1, lo39=-1., net=-.5, gross=-.1, se=.02, sd=1., days=900, n=5000, week=10., find=.1, same="", late1="", late2="", sec5="", apart="nan", vol=1.4)
    import run29; from scipy import stats; line = {p: str(stats.t.ppf(1 - run29.SHARE[p] / (run29.PRIOR[p] + k) / 2, 899)) for p, k in (("I", 5442), ("O", 557))}
    def mk(rows, *sets):
        L = [{**r, **{k: str(v) for k, v in flat.items()}, "crit": line[r["pool"]]} for r in R0 if int(r["row"]) in rows]
        for words, way, v in sets:
            k = [r for r in L if all(w in r["name"] + "$" for w in words) and way in (None, r["way"])]; assert k, words; [r.update({a: str(b) for a, b in v.items()}) for r in k]
        return L
    win, tag, dark, few = dict(real="มีกำไรจริง", net=.2, gross=.6, lo39=.05, hi28=.5), dict(real="มีกำไร แต่ใช้ยืนยันไม่ได้ (คำถามมาจากช่วงปีเดียวกัน)", same="True", net=.2, lo39=.05, hi28=.5), dict(real="บอกไม่ได้", hi28=.3, net=-.1), dict(real="บอกไม่ได้ (ไม้น้อยกว่า 30 วัน)", days=12, n=14, hi28="nan", lo39="", find="nan")
    def ok(name, f):
        try: good = f()
        except (SystemExit, Exception) as e: good = False
        if not good: bad.append(name)
    def halt(f):
        try: f(); return False
        except SystemExit: return True
    A = lambda n, R, **k: M.answer(n, R, pairs=V.assume(R, .3), **k); st = lambda n, R, h, *w, no=(), **k: (lambda a: a.startswith(h) and all(x in a for x in w) and not any(x in a for x in no))(A(n, R, **k))
    ok("ไม่พบ", lambda: st(73, mk([73]), NOT + " " + GOLD, "ไม่มีกำไร 2 จาก 2", "ไม่มีกำไรที่ต้นทุน $0.28", "ไม่ทำซ้ำ")); ok("พบมาก่อนบอกไม่ได้", lambda: st(48, mk([48], (["hold" if False else "60 นาที"], "ตาม", win), (["240"], None, dark)), FOUND, "มีกำไรหลังต้นทุน 1 จาก 8", "r29_worth_plan", "บอกไม่ได้ 2"))
    ok("กำไรจริงมาก่อนป้าย", lambda: st(73, mk([73], ([""], "ตาม", win), ([""], "สวน", tag)), FOUND, " ตาม: สุทธิ", no=("ไม่ใช่หลักฐานอิสระ", " สวน: สุทธิ"))); ok("ป้ายที่มีกำไร", lambda: st(73, mk([73], ([""], "ตาม", tag)), FOUND, "ไม่ใช่หลักฐานอิสระ")); ok("ช่องติดป้ายแต่ไม่มีกำไรไม่นับ", lambda: st(73, mk([73], ([""], None, dict(same="True"))), NOT))
    ok("ขอบบนสูงสุดไม่ใช่ของช่องดีสุด", lambda: st(73, mk([73], ([""], "ตาม", dict(dark, net=.1, hi28=.2)), ([""], "สวน", dict(dark, hi28=.431))), OPEN, "ไม่เกิน $0.44")); ok("ไม้น้อยไม่นับขอบบน", lambda: st(73, mk([73], ([""], "ตาม", few)), OPEN, "วัดไม่ได้ 1 บรรทัดเพราะมีไม้ 12–12 วัน", "ต้องใช้ช่วงปีอื่น", no=("nan",)))
    ok("รายงานแรงไม่นับ", lambda: st(285, mk([285], (["เข้านาทีถัดไป"], None, dict(real="รายงานแรงอย่างเดียว"))), FOUND, "ใช้เป็นสัญญาณได้ไหม: ไม่พบ", "ไม่มีกำไร 8 จาก 8", "รายงานแรงไม่นับ 6")); ok("คำที่ไม่รู้จัก", lambda: halt(lambda: A(73, mk([73], ([""], "ตาม", dict(real="ดีมาก"))))))
    ok("แถวร่วม", lambda: st(123, mk([58]), NOT, "ใช้ช่องร่วมกับแถว 58")); ok("ต้นไม้ที่ไม่ไวพอ แถว 52", lambda: st(52, mk([51]), OPEN, "วิธีนี้ไม่ไวพอ จึงไม่ปิดคำถาม", "เปลี่ยนวิธีเรียน")); ok("232 ถือ 240 เท่านั้นที่ไม่ไว", lambda: st(277, mk([232]), OPEN, "วิธีไม่ไวพอ 4", "ไม่มีกำไร 8"))
    ok("68 ไม่ใช้น้ำมัน", lambda: st(68, mk([70], (["น้ำมัน"], None, win)), NOT, "ไม่ได้ใช้ตอบแถวนี้ 24")); ok("70 ใช้น้ำมัน", lambda: st(70, mk([70], (["น้ำมัน 60"], "ตาม", win)), FOUND, more={70: "ดอกเบี้ย"})); ok("47 ไม่ใช้ถึงสิ้นวัน", lambda: st(47, mk([47], (["16:50"], None, win)), NOT)); ok("46 ใช้ถึงสิ้นวัน", lambda: st(46, mk([47], (["16:50"], None, win)), FOUND)); ok("325 ไม่ใช้ 60", lambda: st(325, mk([289], (["hold 60"], None, win)), NOT))
    strong, weak = dict(gross=.5), dict(gross=-.5)
    ok("290 ตอบด้วยแรง ไม่ใช่กำไร", lambda: st(290, mk([290, 251], ([""], None, win)), OPEN, "เรื่องกำไร: พบแต่ยังไม่ยืนยัน")); ok("290 แรงขึ้น", lambda: st(290, mk([290, 251], (["290", "hold 15", "5.0%"], "ตาม", strong)), FOUND, "แรงขึ้น", "เรื่องกำไร: ไม่พบ")); ok("290 แย่ลง", lambda: st(290, mk([290, 251], (["ทั้งหมด"], "ตาม", strong), (["290"], "ตาม", dict(gross=.1))), NOT + " " + WAY)); ok("299 ตามแรงขึ้น", lambda: st(299, mk([299], ([" ความแกว่ง 15 "], "ตาม", strong), ([" ความแกว่ง 15 "], "สวน", weak)), FOUND)); ok("299 แย่ลงทุกนาฬิกา", lambda: st(299, mk([299], ([" นาฬิกา "], "ตาม", strong), ([" นาฬิกา "], "สวน", weak), ([" ความแกว่ง "], "ตาม", dict(gross=.2)), ([" ความแกว่ง "], "สวน", dict(gross=-.2))), NOT + " " + WAY)); ok("299 แย่ลงนาฬิกาเดียว", lambda: st(299, mk([299], ([" นาฬิกา 15 "], "ตาม", strong), ([" นาฬิกา 15 "], "สวน", weak), ([" ความแกว่ง 15 "], "ตาม", dict(gross=.2)), ([" ความแกว่ง 15 "], "สวน", dict(gross=-.2))), OPEN)); ok("299 ชนะฝั่งเดียวกันแต่แพ้ฝั่งตรงข้าม", lambda: st(299, mk([299], ([" นาฬิกา 15 "], "ตาม", weak), ([" นาฬิกา 15 "], "สวน", strong), ([" ความแกว่ง 15 "], "ตาม", dict(gross=.2)), ([" ความแกว่ง 15 "], "สวน", dict(gross=-.2))), OPEN, "แต่ไม่ชนะนาฬิกาฝั่งตรงข้าม"))
    ok("251 แรงโต", lambda: st(251, mk([251], (["ทั้งหมด"], "ตาม", strong)), FOUND, "สอนทุกปีลบสอน 1 ปี: แรงขึ้น")); ok("251 บอกไม่ได้", lambda: st(251, mk([251]), OPEN)); ok("251 ลดลง", lambda: st(251, mk([251], (["251 1 "], "ตาม", strong)), NOT + " " + WAY))
    hi, lo = ["ผันผวน 20 วันสูงกว่า"], ["ผันผวน 20 วันต่ำกว่า"]; ok("57 อ่อนลง", lambda: st(57, mk([57], (lo, "ตาม", strong)), FOUND, "อ่อนกว่า", "เรื่องกำไร: ไม่พบ")); ok("57 แรงขึ้นแม้มีกำไร", lambda: st(57, mk([57], (hi, "ตาม", win)), NOT + " " + WAY, "แรงกว่า", "เรื่องกำไร: พบ")); ok("57 ขัดกันเอง", lambda: st(57, mk([57], (hi + ["hold 60$"], "ตาม", strong), (lo + ["16:50$"], "ตาม", strong)), OPEN)); ok("57 ติดลบทั้งคู่ไม่ใช่อ่อนลง", lambda: st(57, mk([57], (hi, "ตาม", weak)), OPEN, "ยังไม่รู้ว่ามีแรงไหม")); ok("57 เท่ากันแต่มีกำไร", lambda: st(57, mk([57], ([""], None, win)), OPEN))
    ok("56 ใช้แนวโน้มด้วย", lambda: st(56, mk([57], (["แรงแนวโน้ม 20 วันสูงกว่า", "hold 60$"], "ตาม", strong)), FOUND)); ok("56 ไม่ต่าง", lambda: st(56, mk([57]), OPEN)); ok("66 ซื้อทั้งสองช่วง", lambda: st(66, mk([66], (["สหรัฐ"], "ตาม", strong), (["สหรัฐ"], "สวน", weak), (["เอเชีย"], "ตาม", weak), (["เอเชีย"], "สวน", strong)), OPEN)); ok("66 ต่าง", lambda: st(66, mk([66], (["สหรัฐ"], "ตาม", strong), (["สหรัฐ"], "สวน", weak), (["เอเชีย"], "ตาม", strong), (["เอเชีย"], "สวน", weak)), FOUND, "อ่อนกว่า"))
    ok("189 คืนตัวมากกว่า", lambda: st(189, mk([189], (["น้อยกว่า 0.5", "hold 30$"], "ตาม", strong)), FOUND)); ok("189 ติดลบทั้งคู่", lambda: st(189, mk([189], (["ขึ้นไป"], "ตาม", weak)), OPEN, "ยังไม่รู้ว่ามีแรงไหม")); ok("189 น้อยกว่า", lambda: st(189, mk([189], (["ขึ้นไป"], "ตาม", strong)), NOT)); ok("189 ไม้น้อย", lambda: st(189, mk([189], ([""], None, few)), OPEN, "วัดไม่ได้ ไม้น้อยกว่า 30 วัน"))
    ok("ตัวคูณของ 7 ประโยคและขอบจับคู่", lambda: (lambda R, x: f"(ขอบ {x:+.3f} ถึง {-x:+.3f})" in M.differ(66, R, V.assume(R, .3))[1])(mk([66]), -float(stats.t.isf(V.SHARE7 / 2, 899)) * .02 * 1.4 ** .5)); ok("309 บอกแรง", lambda: st(309, mk([309]), OPEN, "แรงก่อนต้นทุน:", "-0.100 (ขอบ -0.190 ถึง -0.010)", "เรื่องกำไร: ไม่พบ")); ok("237 ไม่มีตัวเทียบ", lambda: st(237, mk([237], ([""], None, win)), OPEN, "ยังไม่ทดสอบความต่าง", "เรื่องกำไร: พบ")); ok("298 เฉพาะ Kalman", lambda: st(298, mk([255], (["HMM"], None, win)), OPEN, "เรื่องกำไร: ไม่พบ"))
    part = M.untested(); big = ["แรงสุด 1% ·"]; ok("ส่วนที่ไม่ได้ทดสอบทำให้ยังไม่ปิด", lambda: st(204, mk([204]), OPEN + " · ส่วนที่ทดสอบ: " + NOT, "ทดสอบส่วนที่ยังไม่ทดสอบ", "BOJ", more=part, no=("ไม่ทำซ้ำ",)) and st(213, mk([213]), OPEN + " · ส่วนที่ทดสอบ", "ถือ 5 นาที", more=part) and st(73, mk([73]), NOT, more=part)); ok("คำถามกว้างกว่าที่ทดสอบ", lambda: all(st(n, mk([n]), OPEN + " · ส่วนที่ทดสอบ: " + NOT, t, more=part, no=("ไม่ทำซ้ำ",)) for n, t in ((35, "นอกจุดทะลุกรอบ"), (36, "นอกจุดทะลุกรอบ"), (199, "หลังเที่ยง"), (307, "ตลาดทองเอง"), (196, "คัดวันตามแรงซื้อขาย"), (33, "เป้า 1.5R")))); ok("172 ชี้ไปแถว 174", lambda: st(172, mk([172]), OPEN + " · ส่วนที่ทดสอบ: " + NOT, "ขั้นถัดไป: ดูผลที่แถว 174", more=part, no=("ทดสอบส่วนที่ยังไม่ทดสอบ",)))
    ok("304 ไม่พบเฉพาะส่วนที่ทดสอบ", lambda: st(304, mk([304, 251], (["ทั้งหมด"], "ตาม", strong), (["304"], "ตาม", dict(gross=.1))), OPEN + " · ส่วนที่ทดสอบ: " + NOT + " " + WAY, more=part)); ok("304 พบยังเป็นพบ", lambda: st(304, mk([304, 251], (["304", "hold 15", "5.0%"], "ตาม", strong)), FOUND, more=part, no=("ส่วนที่ทดสอบ:",)))
    ok("297 พิมพ์ผลเทียบ และพบกำไรยังไม่ตอบคำว่าเฉพาะ", lambda: st(297, mk([297], (big, "ตาม", win)), OPEN + " · เทียบ: ", "ช่องว่าง 15 นาที ถือ 60 ตาม", "เรื่องกำไร: " + FOUND, more=part) and st(297, mk([297]), NOT + " " + GOLD + " · เทียบ: ", more=part)); ok("314 พิมพ์ผลเทียบ คำขึ้นต้นตามกำไร", lambda: st(314, mk([314, 251], (["314", "hold 15", "5.0%"], "ตาม", dict(win, gross=.9))), FOUND + " · เทียบ: ", "แรงขึ้น", "เรื่องกำไร: " + FOUND) and st(314, mk([314, 251]), NOT + " " + GOLD + " · เทียบ: "))
    V_ = lambda say, a, b: {"S": {"versus": dict(say=say, each={"ถือต่อ": [9, a], "สลับ": [7, b]}, **{"39": dict(total=3., lo=1., hi=5.)})}}; ok("341 วิธีนี้ติดลบ", lambda: st(341, [], OPEN, "$-0.20 ต่อครั้ง", S=V_("ช่วยจริง", -.2, .3))); ok("340 ช่วย", lambda: st(340, [], FOUND, "7 ครั้ง", S=V_("ช่วยจริง", -.2, .3))); ok("340 ไม่ช่วย", lambda: st(340, [], OPEN, S=V_("ไม่ช่วย", -.2, .3)))
    ok("ขั้นถัดไปใช้บรรทัดไม้มากสุด", lambda: st(73, mk([73], ([""], "ตาม", dict(dark, n=40, week=.1, find=9.)), ([""], "สวน", dict(dark, n=9000, week=20., find=.5))), OPEN, "สวน เห็นกำไรได้เล็กสุด $0.50 ต่อไม้ · ต้องได้ $0.17", "ละเอียดพอ 1 จาก 2")); ok("หลายเหตุพิมพ์ครบ", lambda: st(232, mk([232], (["hold 15", "5.0%"], "ตาม", win), (["hold 15", "1.0%"], "ตาม", dark), (["hold 60", "1.0%"], "ตาม", few)), FOUND, "r29_worth_plan", "เห็นกำไรได้เล็กสุด", "เปลี่ยนวิธีเรียน", "ต้องใช้ช่วงปีอื่น"))
    ok("ช่องหาย", lambda: halt(lambda: M.chosen(68, mk([70])[1:] and [r for r in mk([70]) if "ทอง 20" not in r["name"]]))); ok("จำนวนบรรทัดตรง defs", lambda: M.whole(full) is None and halt(lambda: M.whole(full[1:]))); ok("ส่วนที่ไม่ได้ทดสอบ", lambda: (lambda u: "ถือข้ามวัน" in u[235] and u[79].startswith("EURUSD · ") and "หางร่วม" in u[313] and 73 not in u)(M.untested()))
    P = {"ต่ำ25": {(r["name"], r["way"]): r for r in mk([73], ([""], None, dict(net=-.3)))}, "สูง25": {(r["name"], r["way"]): r for r in mk([73], ([""], None, dict(net=.4)))}}; ok("ไม่พบใช้ได้ถึงความแกว่งน้อยสุดของแถว", lambda: st(73, mk([73], ([""], "สวน", dict(vol=1.239))), NOT, "ไม่เกิน 1.23 เท่า") and st(73, mk([73], ([""], None, dict(vol=math.inf))), NOT, "ไม่ว่าทองแกว่งเท่าไร", no=("เท่าของปี",)) and halt(lambda: A(73, mk([73], ([""], "ตาม", dict(vol="nan")))))); ok("ติดลบมากขึ้นของแถวที่ไม่มีฝั่งตรงข้าม", lambda: st(290, mk([290, 251], (["ทั้งหมด"], "ตาม", dict(gross=-.1)), (["290"], "ตาม", dict(gross=-.9))), NOT + " " + WAY, V.ALONE, no=(V.DEEPER,)))
    import worth; rec = dict(real=worth.REAL, n=900, days=900, each=.4, late=.4, chance=worth.G.YES, skip=worth.G.YES, short=0, starts=72, group={}, steady=worth.STEADY, untagged=0, income=[300., 400., 500.], years_=6.); FELL = "ตกที่ราคาทองอื่น"
    ok("ราคาอื่นใช้กติกา 13.2", lambda: all(FELL not in M.fallen(dict(rec, chance=c), {"ต่ำ25": dict(rec, chance=c, skip=k), "สูง25": rec}) for c in (worth.G.YES, worth.G.NO) for k in (worth.G.YES, worth.G.NO)) and all(FELL in M.fallen(rec, {"ต่ำ25": dict(rec, chance=worth.G.NO, **bad_), "สูง25": rec}) for bad_ in (dict(each=-.1), dict(late=-.1), dict(days=12)))); ok("ราคาอื่นพิมพ์แต่ไม่เปลี่ยนคำ", lambda: st(73, mk([73], ([""], "ตาม", tag)), FOUND, "−25% $-0.30 +25% $+0.40", other=P))
    same = dict(same="True"); ok("57 พบแต่คำถามมาจากปีเดียวกัน", lambda: st(57, mk([57], ([""], None, same), (lo, "ตาม", strong)), FOUND, M.ASKED)); ok("66 ติดป้ายเลือกหลังเห็นผล", lambda: M.ASKED in A(66, mk([66], (["สหรัฐ"], "สวน", strong)))); ok("189 ไม่ติดป้ายเมื่อไม่พบ", lambda: M.ASKED not in A(189, mk([189], (["ขึ้นไป"], "ตาม", strong)))); ok("48 กำไรจริงแต่เป็นช่องที่ควรติดป้าย", lambda: st(48, mk([48], (["60 นาที"], "ตาม", win)), FOUND, M.ASKED))
    ok("275 เกณฑ์นี้ตอบไม่ได้", lambda: st(275, mk([275], ([""], None, dark)), OPEN, "ชั่วโมงแรกของสัปดาห์ซึ่งเกณฑ์ไม่นับ", "ต้องใช้เกณฑ์ที่นับ", no=("เห็นกำไรได้เล็กสุด",))); ok("causal ไม่ใช่ PCMCI เต็ม", lambda: "ไม่ใช่ PCMCI เต็ม" in A(255, mk([255]))); ok("เป้ากำไรเฉียดเส้น", lambda: st(276, mk([276], (["stop 1%"], "ตาม", dict(win, lo39=.01))), FOUND, "เฉียดเส้น: สูตรมีเป้ากำไร")); ok("ไม่เฉียดไม่ติดป้าย", lambda: st(276, mk([276], (["stop 1%"], "ตาม", win)), FOUND, no=("เฉียดเส้น",)))
    ok("หายเมื่อเข้าช้า", lambda: st(73, mk([73], ([""], "ตาม", dict(dark, lo39=.05, net=.2, late1=-.1, n=9999)), ([""], "สวน", dark)), OPEN, "แต่หายเมื่อเข้าช้า 1 นาที 1 บรรทัด", "ตรงเวลา $+0.20 ช้า $-0.10", "ความช้าจริง", "สวน เห็นกำไรได้เล็กสุด", no=("ตาม เห็นกำไรได้เล็กสุด",))); ok("328 ตอบด้วยแรง", lambda: st(328, mk([328], ([""], None, win)), OPEN, "แรงก่อนต้นทุน:", "เรื่องกำไร: พบ")); ok("45 ตอบด้วยแรง", lambda: st(45, mk([45]), OPEN, "ไม่ได้วัดว่า", "เรื่องกำไร: ไม่พบ"))
    ok("285 ช้าเป็นวินาที", lambda: st(285, mk([285], (["hold 5$"], "ตาม", dict(dark, lo39=.05, net=.2, late1=-.1, late2=-.2, sec5=.1))), FOUND, "วินาทีที่ 8 แทนวินาทีที่ 3", "วินาทีที่ 5 $+0.10 · ช้า 1 นาที $-0.20", no=("หายเมื่อเข้าช้า 1 นาที",))); ok("67 33 ใช้ข้อสอบไม่ได้", lambda: all(st(n, mk([n], ([""], "ตาม", win)), FOUND, "เคยเห็นทองปี 2021", no=("กติกาเลือกระบบ",)) for n in (67, 33)) and M.SEEN not in A(67, mk([67]))); ok("35 36 และ 61 กรอบเอเชียฝั่งสวน ใช้ข้อสอบไม่ได้", lambda: all(st(n, mk([n], ([""], "ตาม", win)), FOUND, M.BREAK21, no=("กติกาเลือกระบบ",)) for n in (35, 36)) and st(61, mk([61], (["กรอบเอเชีย"], "สวน", win)), FOUND, M.BREAK21, no=("กติกาเลือกระบบ",)) and st(61, mk([61], (["กรอบเอเชีย"], "ตาม", win)), FOUND, "กติกาเลือกระบบ", no=(M.BREAK21,)) and st(61, mk([61], ([""], "สวน", win)), FOUND, "กติกาเลือกระบบ", M.BREAK21 + " ("))
    ok("51 ไม่รู้ว่าเรียนเป็น", lambda: all("น้อยเกินจะตัดสิน" in A(n, mk([51, 54], ([""], None, dark))) for n in (51, 52, 53, 54, 55))); ok("วิธีเรียนที่พบ", lambda: M.BLIND in A(54, mk([54], ([""], "ตาม", win))) and M.BLIND not in A(54, mk([54])) and M.BLIND not in A(73, mk([73], ([""], "ตาม", win)))); ok("276 ปีหลังงานต้นทาง", lambda: "เฉพาะปีหลังงานต้นทาง" in A(276, mk([276])) and "$+0.30 (ราว 1562 ไม้ ประมาณจากไม้ต่อปี)" in A(276, mk([276], ([""], None, dict(apart=.3, n=5000, years=8)))) and "$+0.30 (ราว 250 ไม้" in A(272, mk([272], ([""], None, dict(apart=.3, n=1000, years=8)))))
    T_ = open(M.RULES, encoding="utf-8").read(); ok("225 มีข้อความคู่ผล", lambda: "วันหยุดธนาคารอังกฤษ" in A(225, mk([225]))); ok("ตารางขาดบรรทัด", lambda: halt(lambda: M.notes(re.sub(r"\n\| 307 \|[^\n]*", "", T_))))
    ok("300 304 297 ส่วนที่ยังไม่ทดสอบ", lambda: (lambda u: "ปริมาณ" in u[300] and "สอนซ้ำ" in u[304] and "ช่องว่างใหญ่" in u[297])(M.untested())); ok("341 ขึ้นกับราคาทอง", lambda: st(341, [], FOUND, "ขึ้นกับราคาทอง", S=V_("ช่วยจริง", .2, .3), far=[V_("ช่วยจริง", .2, .3), V_("ไม่ช่วย", .2, .3)]) and st(341, [], FOUND, no=("ขึ้นกับราคาทอง",), S=V_("ช่วยจริง", .2, .3), far=[V_("ช่วยจริง", .2, .3)])); ok("ชื่อกติกาเต็ม", lambda: "กติกาที่ทดสอบ: เปิดสัปดาห์" in A(275, mk([275])))
    # table ช 12 · lines in the form maths.txt has them, errors of the size the rehearsal showed
    def H(n, L, R=(), S={}): G = {p: [] for v in TEXT.values() for p in v}; G[TEXT[n][0]] = [f"[ทองจริง 2012–2020] {x}" for x in L]; return M.verdict(n, G, R, S)
    def hab(one={}, gap0={}): return ["แถว 20 105 · นิสัยราคา"] + [f"m {m} เว้น {k} นาที: " + ({0: gap0, 1: one}[k].get(m) or f"ไม่พบ ขนาดไม่เกิน ${s} · ไม่เกินต้นทุน") + " · เฉลี่ย $+0.0729 ขอบ -0.0429 ถึง +0.1887 · 45,983 ครั้ง" for m, s in ((1, .005), (5, .057), (15, .145), (60, .183), (240, .772)) for k in (0, 1)]
    head = lambda n, h, *a, **k: (lambda v: v[0] == h)(H(n, *a, **k)); no_ = NOT + " " + WAY; go, back = "วิ่งต่อ · ไม่เกินต้นทุน", "ย้อน · เกินต้นทุน"
    ok("20 ไม่พบที่ความคลาดขนาดจริง", lambda: head(20, no_, hab()) and "240 นาที: ขนาดไม่เกิน $0.772" in H(20, hab())[1]); ok("20 พบ", lambda: head(20, FOUND, hab({15: go})) and head(20, FOUND, hab({240: back}))); ok("20 พบเฉพาะแบบไม่เว้น", lambda: head(20, no_, hab({}, {1: back})) and "ราคาเสนอระยะสั้น" in H(20, hab({}, {1: back}))[1]); ok("20 ขอบกว้างเกินต้นทุน", lambda: head(20, OPEN, hab({60: "ไม่พบ ขนาดไม่เกิน $0.281 · บอกไม่ได้"})))
    ok("105 วิ่งต่อไม่ใช่เด้งกลับ", lambda: head(105, no_, hab({5: go})) and head(105, FOUND, hab({5: back}))); ok("คำตอบขาดหรืออ่านไม่ออก", lambda: H(20, []) == (OPEN, "ยังไม่มีคำตอบ") and M.verdict(20, {"habit": ["ข้อ habit: ยังไม่มีคำตอบที่ราคาฐาน"]}, [], {})[0] == OPEN and halt(lambda: H(20, hab()[:-1])) and halt(lambda: H(20, hab({5: "นิ่ง · บอกไม่ได้"}))))
    def frc(*v): return [f"[$0.{c}] {w}: {x} · ลดแรงรวม หายครึ่ง 15 นาที -21.5%" for c in (39, 28) for w, x in zip(("('box', 4.5, 4.5)", "('box', 3.0, 9.0)", "('box', 9.0, 3.0)", "('box', 2.0, 8.0)", "('var', 15)", "('var', 60)", "('cash',)"), v if c == 39 else ["ใช่"] * 7)]
    N, Y, D_ = "ไม่", "ใช่", "ขึ้นกับรูปแรงหรือปี"; ok("283 301 แยกแบบ และใช้ $0.39", lambda: head(283, no_, frc(N, N, N, N, Y, Y, Y)) and head(301, FOUND, frc(N, N, N, N, N, N, Y)) and head(283, FOUND, frc(N, D_, N, Y, N, N, N)) and head(283, OPEN, frc(N, N, D_, N, Y, Y, Y)) and head(301, OPEN, frc(Y, Y, Y, Y, Y, Y, D_)) and head(301, no_, frc(Y, Y, Y, Y, Y, Y, N)) and halt(lambda: H(283, frc(N, N, N)))); ok("295 คงคำเดิม", lambda: head(295, FOUND, frc(*[N] * 7)) and head(295, FOUND, []))
    say = lambda w, s="s": ["แถว 311", f"คำตอบ S3{s}: {w}", "คำตอบ E1s: ใช่ · เปิดเงินจริง 2 จาก 40 สูตร"]; ok("310 311 ทุกคำ", lambda: all(head(311, h, say(w + " · เปิดเงินจริง 1 จาก 40 สูตร")) for w, h in (("ใช่", FOUND), ("ใช่เฉพาะการกันทุนหมด", FOUND), ("กันได้ แต่แลกด้วยรายได้ $12 ต่อปี", FOUND), ("ไม่", no_), ("ไม่มีอะไรให้กัน บอกไม่ได้", OPEN))) and head(311, OPEN, say("ไม่ได้ใช้งาน เท่ากับไม่เทรด (ไม่เคยเปิดเงินจริงเลยใน 40 สูตร)")) and head(311, OPEN, say("ไม่มีสูตรให้วัด")) and head(310, FOUND, say("ใช่", "")) and head(310, OPEN, ["แถว 310", "ไม่มีช่องที่คาดว่ามีกำไร"]) and halt(lambda: H(311, say("ดี · x"))))
    sc = lambda a, x, b: [f"ก: {a} · แรง {x} เทียบ +0.0784 ผลต่างขอบ -0.0122 ถึง +0.0154", f"ข: ผลต่าง {b} +0.136 ขอบ -0.054"]; dk = "บอกไม่ได้ ต่างไม่เกิน $0.33"; ok("333 แรงไม่มีขอบ", lambda: ["แรงนี้ไม่มีขอบ" in H(333, sc(*x))[1] for x in (("เพิ่มแรง", "+0.08", dk), ("บอกไม่ได้", "+0.08", "ได้เงินเพิ่ม"))] == [True, False]); ok("310 ไม่มีช่อง พร้อมป้ายราคา", lambda: all(head(310, OPEN, ["แถว 310", "ไม่มีช่องที่คาดว่ามีกำไร" + t]) for t in ("", " · **ขึ้นกับราคาทอง**", " · **ยังไม่มีผลครบสามราคา**"))); ok("333", lambda: head(333, FOUND, sc("เพิ่มแรง", "+0.08", dk)) and head(333, OPEN, sc("เพิ่มแรง", "-0.08", dk)) and head(333, FOUND, sc("บอกไม่ได้", "+0.08", "ได้เงินเพิ่ม")) and head(333, no_, sc("ไม่เพิ่มแรง", "+0.08", "ไม่ได้เงินเพิ่ม")) and head(333, OPEN, sc("ไม่เพิ่มแรง", "+0.08", dk)))
    O_ = lambda R, k=None, over=0: [f"แถวอื่น {over + sum(r['way'] in ('ตาม', 'สวน') for r in R):,} ช่อง · กำไรสุทธิเกินศูนย์: " + (f"ประมาณอย่างน้อย {k} ช่อง (1%)" if k else "ยังไม่พบหลักฐานว่ามี (ไม่ได้แปลว่าไม่มี)"), "แถว 235 236 0 ช่อง · กำไรสุทธิเกินศูนย์: ยังไม่พบหลักฐานว่ามี (ไม่ได้แปลว่าไม่มี)"]; Z5 = mk([73, 48], ([""], None, dict(net=.03)), (["73 "], None, dict(same="True"))); own5 = sum(r["way"] in ("ตาม", "สวน") for r in Z5)
    ok("315 ต้องมากกว่าช่องติดป้ายทั้งสองทิศ", lambda: own5 > 8 and head(315, OPEN, O_(Z5, own5), Z5) and head(315, FOUND, O_(Z5, own5 + 1), Z5) and head(315, OPEN, O_(Z5), Z5) and halt(lambda: H(315, O_(Z5, 3, 1), Z5)))
    sl = lambda a, b: [f"การคัด แถว {n} ถือ {h}: {a if n == 290 else b} · ความชัน +0.0086" for n, h in ((290, 15), (290, 60), (316, 5), (316, 15), (316, 60))] + [f"เวลาถือ แถว 316 แรงสุด {x}%: {b} · ความชัน -0.0042" for x in ("20.0", "5.0", "1.0", "0.1")]; R3 = lambda *a: mk([290, 316], ([""], None, dict(sd=4.7, se=.06, gross=.1, net=-.29)), *a); up = dict(net=1.2, gross=1.59, real="มีกำไรจริง"); blunt = dict(se=.9)
    ok("321 ถึงเส้นและโตในแถวเดียวกัน", lambda: head(321, FOUND, sl("โตขึ้น", "ไม่โต"), R3(([""], "ตาม", up))) and head(321, OPEN, sl("โตขึ้น", "ไม่โต"), R3((["316", "เรียนน้ำหนัก"], "ตาม", up))) and head(321, OPEN, sl("โตขึ้น", "ไม่โต"), R3(([""], "สวน", up))) and head(321, OPEN, sl("โตขึ้น", "ไม่โต"), R3(([""], "ตาม", dict(up, real="บอกไม่ได้")))) and "ถึงเส้นแต่ใช้ตอบไม่ได้" in H(321, sl("โตขึ้น", "ไม่โต"), R3(([""], "สวน", up)))[1]); ok("321 ไม่ถึงที่ความคลาดขนาดจริง", lambda: head(321, no_, sl("บอกไม่ได้", "ไม่โต"), R3(([""], "สวน", blunt))) and head(321, OPEN, sl("ไม่โต", "ไม่โต"), R3(([""], None, blunt))) and halt(lambda: H(321, sl("ไม่โต", "ไม่โต")[:-1], R3())))
    f3 = lambda y: [f"ไม่ได้ · ช่องที่ปีเดียวจับกำไร $0.39 ได้ {y} จาก 428 ช่อง (ในนั้น 221 ช่องไม้น้อยเกินคำนวณ นับว่าจับไม่ได้)"]; ok("294", lambda: head(294, "ใช้ได้", f3(115)) and head(294, "ไม่พบว่าใช้ได้ " + WAY, f3(54))); v_ = lambda n, R, S={}: M.verdict(n, {}, R, S)[0]; ok("179", lambda: v_(179, mk([73], ([""], "ตาม", dict(sd=4.7, se=.05, net=1.1, real="มีกำไรจริง")))) == FOUND and v_(179, mk([73], ([""], "ตาม", dict(sd=4.7, se=.05, net=1.1, real="บอกไม่ได้")))) == OPEN and v_(179, mk([73])) == OPEN); ok("179 บอกว่าบรรทัดใดเลือกหลังเห็นผล", lambda: [ASKED in M.verdict(179, {}, mk([n], ([""], "ตาม", dict(sd=4.7, se=.05, net=1.1, real="มีกำไรจริง"))), {})[1] for n in (316, 77)] == [True, False])
    ok("183 229 ใช้เรื่องกำไรของแถวที่ชี้", lambda: v_(183, mk([62, 189], (["น้อยกว่า 0.5"], "ตาม", strong))) == OPEN and v_(183, mk([62, 189], (["น้อยกว่า 0.5"], "ตาม", win))) == FOUND); sy = lambda real, short=0, **o: {k: dict(real=o.get(k, real), n=900, asked=7 * (k == "S"), gross=.41, vol=1.239 if k == "B" else 1.9, worth=dict(short=short)) for k in run29.SYSTEMS}
    ok("178 บอกความแกว่งที่ใช้ได้เมื่อไม่พบ", lambda: (lambda a, b: "ไม่เกิน 1.23 เท่า" in a and "แกว่ง" not in b)(M.verdict(178, {}, [], sy("ไม่มีกำไร"))[1], M.verdict(178, {}, [], sy("ไม่มีกำไร", B="บอกไม่ได้"))[1]))
    ok("178", lambda: v_(178, [], sy("ไม่มีกำไร")) == f"{NOT} {GOLD}" and v_(178, [], sy("ไม่มีกำไร", B="บอกไม่ได้")) == OPEN and v_(178, [], sy("ไม่มีกำไร", B="มีกำไรจริง")) == FOUND and v_(178, [], sy("มีกำไรจริง", 3)) == OPEN and halt(lambda: v_(178, [], {"S": {}}))); ok("178 บอกไม้จากช่องที่เลือกหลังเห็นผล", lambda: [ASKED in M.verdict(178, {}, [], sy("ไม่มีกำไร", **{k: "มีกำไรจริง"}))[1] for k in "SB"] == [True, False]); by = lambda real, k, n: M.verdict(178, {}, [], {s: dict(z, asked=n) for s, z in sy("ไม่มีกำไร", **{k: real}).items()})[1]; ok("178 ป้าย same จากช่องที่แค่ยืดหรือสลับไม้", lambda: [(ASKED in x, "ไม่ได้นับช่องที่ยืดหรือสลับไม้" in x) for x in (by(run29.SAME, "S", 0), by("มีกำไรจริง", "S", 0), by("มีกำไรจริง", "B", 0), by(run29.SAME, "B", 0))] == [(True, True), (False, True), (False, False), (True, False)]); ok("256 คิดไม่ได้", lambda: "คิดไม่ได้" in M.verdict(256, {}, [], {"S": dict(n=1, gross=None)})[1]); ok("256 และแถวที่เสมอ", lambda: "S $+0.41" in M.verdict(256, {}, [], sy("x"))[1].replace("$0.41", "$+0.41") and all(v_(n, []) == OPEN for n in (34, 166, 43, 139, 152, 171, 182, 256) if n != 256)); ok("คนเขียนครบทุกแถวของตาราง ช 12", lambda: M.HUMAN == sorted({294} | {int(n) for a in re.findall(r"^\| ([^|]+) \|", T_.split("12. **แถวที่คนเขียนคำ")[1], re.M) for n in re.findall(r"(?<![$\w])\d{2,3}(?!\w)", a)}))
    return bad


def booked(M, tmp):
    """the register comparison: names of the cases that fail"""
    b, a = os.path.join(tmp, "b.md"), os.path.join(tmp, "a.md"); row = lambda i, x: f"| ถาม{i} | {x} | วิธี | หลักฐาน | ห้ามสรุป | ต่อ |"; old = ["# t", "| ก | ข | ค | ง | จ | ฉ |", "|---|---|---|---|---|---|", row(4, "ไม่แน่ใจ ก"), row(5, "ไม่แน่ใจ ข"), row(6, "ใช้ได้"), row(7, "ไม่แน่ใจ ค")]; J = dict(rows={"4": dict(answer="พบแต่ยังไม่ยืนยัน · X")}, human={"5": dict(text="t", head="ไม่พบ")})
    good = [*old[:3], row(4, "พบแต่ยังไม่ยืนยัน · X · เดิม: ไม่แน่ใจ ก").replace("| วิธี |", "| วิธี · GA-1 |"), row(5, "ไม่พบ Y · เดิม: ไม่แน่ใจ ข"), *old[5:]]
    def w(p, L): open(p, "w", encoding="utf-8").write("\n".join(L) + "\n")
    w(b, old); T = {"ตรง": (good, 0), "แถวใหม่": (good + [row(8, "ใช้ได้")], 0), "พิมพ์ผิด": ([x.replace("· X", "· Z") for x in good], 1), "คำตอบเดิมหาย": ([x.replace(" · เดิม: ไม่แน่ใจ ก", "") for x in good], 1), "คำตอบเดิมของแถวคนเขียนหาย": ([x.replace(" · เดิม: ไม่แน่ใจ ข", "") for x in good], 1), "ห้ามสรุปหาย": ([x.replace("ห้ามสรุป", "") if "ถาม4" in x else x for x in good], 1), "วางผิดแถว": ([*good[:3], old[3], old[4], old[5], row(7, "พบแต่ยังไม่ยืนยัน · X · เดิม: ไม่แน่ใจ ค")], 1), "คำถามเปลี่ยน": ([x.replace("ถาม4", "ถาม9") for x in good], 1), "แถวนอกร่าง": ([x.replace("ใช้ได้", "ไม่พบ") for x in good], 1), "คำขึ้นต้นผิด": ([x.replace("ไม่พบ Y", "ใช้ได้ Y") for x in good], 1), "ยังไม่เขียน": ([*good[:4], old[4], *good[5:]], 1), "แถวหาย": (good[:-1], 1)}; out = []
    for k, (L, want) in T.items():
        w(a, L)
        try: got = bool(M.compare_books(J, b, a)[0])
        except Exception: got = None
        if got != bool(want): out.append("สมุด " + k)
    return out


def whole_path(M, R0, src, tmp):
    """draft and check end to end on made folders, real gold kind and made-up price kind"""
    import shutil; bad = []; two = os.path.join(tmp, "pairs.csv"); V.save(two, list(V.assume(R0, .3).values())); old = os.path.join(tmp, "book.md"); shutil.copy(BOOK, old)
    for kind in ("gold", "fake"):
        out = os.path.join(tmp, kind); os.makedirs(out); json.dump(dict(fake=None if kind == "gold" else [3, .05]), open(os.path.join(out, "start.json"), "w"))
        for n in PRICES:
            os.makedirs(os.path.join(out, n)); L = [{**r, "ที่มา": "ทองจริง" if kind == "gold" else "ราคาจำลอง"} for r in R0]; L = [{**r, "real": "บอกไม่ได้"} if r["real"] == "มีกำไรจริง" else r for r in L]
            with open(os.path.join(out, n, "table.csv"), "w", encoding="utf-8-sig", newline="") as f: w = csv.DictWriter(f, list(L[0])); w.writeheader(); w.writerows(L)
            [shutil.copy(os.path.join(src, x), os.path.join(out, n)) for x in ("systems.json", "maths.txt")]      # src = a price whose maths answers are all there
            if n == "ฐาน":
                with open(os.path.join(out, n, "trades.csv"), "w", encoding="utf-8-sig") as f: f.write("ระบบ,ช่อง\n" + "".join(f"{k},{L[i % len(L)]['name']}\n" for k, z in json.load(open(os.path.join(src, "systems.json"), encoding="utf-8"))["systems"].items() for i in range(z["n"])))
            if kind == "fake" and n != "ต่ำ25":                                     # one answer missing at the base price, another at a higher price
                q = os.path.join(out, n, "maths.txt"); gone = "hidden" if n == "ฐาน" else "habit"; t = open(q, encoding="utf-8").read().replace(f"== จบ {gone}\n", f"[x] == ล้ม {gone}: x\n"); open(q, "w", encoding="utf-8").write(t)
        if kind == "gold":                                                          # the count of trades from cells asked about after gold was seen, against a hand-made file: 2 of kind ข, 1 with the label, 1 plain
            pick = [next(r["name"] for r in R0 if int(r["row"]) == 48), next(r["name"] for r in R0 if int(r["row"]) == 316), next(r["name"] for r in R0 if r["same"] == "True" and int(r["row"]) not in CHOSEN), next(r["name"] for r in R0 if r["same"] != "True" and int(r["row"]) not in CHOSEN)]; few = os.path.join(tmp, "few"); os.makedirs(few); tell = lambda rows: open(os.path.join(few, "trades.csv"), "w", encoding="utf-8-sig").write("ระบบ,ช่อง\n" + "".join(f"S,{x}\n" for x in rows)); tell(pick); z = {"S": dict(n=4), "B": dict(n=0)}; M.count(few, R0, z); bad += [] if (z["S"]["asked"], z["B"]["asked"]) == (3, 0) else [f"นับไม้จากช่องที่เลือกหลังเห็นผล {z}"]; tell(pick[1:])
            try: M.count(few, R0, {"S": dict(n=4)}); bad.append("ไม้หายหนึ่งบรรทัดต้องหยุด")
            except SystemExit: pass
        to = os.path.join(tmp, kind + ".md"); M.draft(out, two, to, old); J = json.load(open(to + ".json", encoding="utf-8")); L = open(old, encoding="utf-8").read().splitlines()
        if kind == "fake": bad += [] if "ยังไม่มีคำตอบ" in J["human"]["315"]["text"] and "ยังไม่มีผลครบสามราคา" in J["human"]["20"]["text"] and "ยังไม่มี" not in J["human"]["311"]["text"] else ["คำตอบคณิตศาสตร์ที่ขาด"]
        for n, z in J["rows"].items(): L[int(n) - 1] = L[int(n) - 1].replace("| " + z["old"] + " |", "| " + z["answer"] + " · เดิม: " + z["old"] + " |", 1)
        for n, z in J["human"].items(): L[int(n) - 1] = L[int(n) - 1].replace("| " + z["old"] + " |", "| " + z["head"] + " · เขียนเอง · เดิม: " + z["old"] + " |", 1)
        new = os.path.join(tmp, kind + "_after.md"); open(new, "w", encoding="utf-8").write("\n".join(L) + "\n"); r = M.check(to + ".json", old, new); bad += [f"ทั้งสาย {kind}"] if r != (kind == "fake") else []; bad += ["ขึ้นต้นราคาจำลอง"] if any(z["answer"].startswith("ราคาจำลอง") != (kind == "fake") for z in J["rows"].values()) else []
        if kind == "gold":
            j = dict(J, rows={**J["rows"], "73": dict(J["rows"]["73"], answer="พบแต่ยังไม่ยืนยัน · แก้มือ")}); p = os.path.join(tmp, "hand.json"); json.dump(j, open(p, "w", encoding="utf-8"), ensure_ascii=False); Z = [x.replace(J["rows"]["73"]["answer"], "พบแต่ยังไม่ยืนยัน · แก้มือ") for x in L]; open(new, "w", encoding="utf-8").write("\n".join(Z) + "\n"); bad += [] if M.check(p, old, new) else ["JSON แก้ด้วยมือ"]; open(new, "w", encoding="utf-8").write("\n".join(L) + "\n"); out_ = [x.replace(" |", " แก้ก่อน |", 1) if i == 13 else x for i, x in enumerate(L)]; was = open(old, encoding="utf-8").read().splitlines(); was[13] = out_[13]; b2, a2 = os.path.join(tmp, "b2.md"), os.path.join(tmp, "a2.md"); [open(p_, "w", encoding="utf-8").write("\n".join(Z_) + "\n") for p_, Z_ in ((b2, was), (a2, out_))]; bad += [] if M.check(to + ".json", b2, a2) and not M.compare_books(J, b2, a2)[0] else ["สมุดก่อนแก้ผิดไฟล์"]; open(os.path.join(out, "ฐาน", "maths.txt"), "a").write("x"); bad += [] if M.check(to + ".json", old, new) else ["ผลเปลี่ยนหลังร่าง"]; q = os.path.join(out, "ฐาน", "maths.txt"); z = open(q, encoding="utf-8").read()[:-1]; open(q, "w", encoding="utf-8").write(z); bad += [] if not M.check(to + ".json", old, new) else ["คืนผลแล้วต้องตรง"]; raw = open(two, "rb").read(); open(two, "ab").write(b"\n"); bad += [] if M.check(to + ".json", old, new) else ["ไฟล์คู่เทียบเปลี่ยนโดยค่าเท่าเดิม"]; open(two, "wb").write(raw); bad += [] if not M.check(to + ".json", old, new) else ["คืนไฟล์คู่เทียบแล้วต้องตรง"]; V.save(two + "2", [dict(x, se=float(x["se"]) * 1.01) for x in csv.DictReader(open(two, encoding="utf-8-sig"))]); os.replace(two + "2", two); bad += [] if M.check(to + ".json", old, new) else ["คู่เทียบเปลี่ยนหลังร่าง"]
    return bad


WRONG = [("172 ไม่ชี้ไปแถว 174", '(m := re.search(r"ผลอยู่ที่แถว', '(m := re.search(r"ไม่มีแถว'), ("ปิดทั้งที่เหลือส่วนไม่ทดสอบ", "if head == NOT and more and n in more and n != 297", "if False"), ("297 พบกำไร = ตอบแล้ว", "if n == 297 and head == FOUND", "if False"), ("ไม่พิมพ์ผลเทียบ", "elif n in BESIDE: text", "elif n in (): text"), ("ความแกว่งใช้ค่ามากสุด", "far = min(vols)", "far = max(vols)"), ("178 ไม่บอกความแกว่ง", "if none else \"\") + ", "if False else \"\") + "), ("ราคาอื่นใช้กติกาเก่า", "{n: ease(v) for n, v in Z.items()}", "Z"), ("ชี้ฝั่งตรงข้ามที่ไม่มี", "if s == V.DEEPER and n != 299 else s", "if False else s"), ("จำนวนไม้หลังปีงานต้นทาง นับทุกปี", "(2021 - run29.APART[n])", "max(int(r['years']), 1)"), ("178 ไม่ดูป้ายของระบบ", """if S[s]["asked"] or S[s]["real"] != "มีกำไรจริง" else""", """if S[s]["asked"] else"""), ("178 ไม่บอกว่าไม่ได้นับช่องที่ยืด", """if s in ("S", "S0") else""", "if False else"), ("ไม่ดูช่องของไม้ แถว 178 นับทุกไม้", 'past[r["ระบบ"]] += r["ช่อง"] in own', 'past[r["ระบบ"]] += 1'), ("มีป้ายมาก่อนกำไรจริง", "win = get(REAL) or get(SAME)", "win = get(SAME) or get(REAL)"), ("ป้ายแทนคำตัดสิน", "    return INS if k == NONE and", "    k = SAME if r.get('same') == 'True' else k\n    return INS if k == NONE and"), ("นับรายงานแรง", "if word(r) != REPORT]; steps", "if True]; steps"), ("ขอบบนของช่องดีสุด", "top = max((num(r, \"hi28\") for r in M if word(r) != FEW), default=None)", "top = num(max((r for r in M if word(r) != FEW), key=lambda r: num(r, 'net')), 'hi28')"), ("ขอบบนนับช่องไม้น้อย", "for r in M if word(r) != FEW), default", "for r in M), default"),
         ("ลืมแถวร่วม", 'n in d["rows"]]; first', 'n == d["rows"][0]]; first'), ("ลืมต้นไม้ 51", "in (51, 54) or", "in (54,) or"), ("ลืมถือ 240", "== 232 and held(240)", "== 232 and held(241)"), ("คำไม่รู้จักผ่าน", 'or stop(f"คำตัดสินที่ไม่รู้จัก', 'or UNK or stop(f"คำตัดสินที่ไม่รู้จัก'), ("68 ใช้ทุกตลาด", 'has(" ทอง "), 6)', 'has("แนวโน้ม"), 30)'), ("47 ใช้ทุกการออก", '47: ("ถือ 60", held(60), 4)', '47: ("ถือ 60", has("47"), 8)'), ("290 ตอบด้วยกำไร", "for n in (251, 290, 299, 300, 304)}", "for n in (251, 299, 300, 304)}"), ("57 ตอบด้วยกำไร", "for n in (56, 57, 66, 189)}", "for n in (56, 66, 189)}"),
         ("57 กลับทิศ", "want = -1 if n == 57 else 1", "want = 1"), ("66 คนละฝั่ง", "a, b = V.find(R, *a), V.find(R, *b); s,", "a, b = V.find(R, *(a if n != 66 else (*a[:2], V.turned(a[2])))), V.find(R, *b); s,"), ("ตัวคูณของ 12 ประโยค", "P[label], V.SHARE7, SPLIT)", "P[label])"), ("57 189 ไม่ดูว่ามีแรง", "FOUND if any(yes) and", "FOUND if yes and"), ("299 กติกาเดิม", "for name, way, s, *_ in Z: G.setdefault(name, [])", "for name, way, s, *_ in Z: G.setdefault(name + way, [])"), ("299 ไม่ดูฝั่งตรงข้าม", "n != 299 or V.turn_free", "True or V.turn_free"), ("315 นับทิศเดียว", "r[\"way\"] in (V.FOLLOW, V.FADE) and int", "r[\"way\"] == V.FOLLOW and int"), ("315 ไม่หักช่องติดป้าย", "yes |= k > own", "yes |= k > 0"), ("20 นับแบบไม่เว้น", "if D[m, 1][0] in want]; near", "if D[m, 0][0] in want]; near"), ("283 ใช้ $0.28", "\\[\\$0\\.39\\] \\('", "\\[\\$0\\.28\\] \\('"), ("321 คนละแถว", 'and r["row"] in grow]', "and grow]"), ("321 รับฝั่งสวน", 'if r["way"] == V.FOLLOW and word(r)', "if word(r)"), ("321 ไม่อ่านคำตัดสิน", 'V.FOLLOW and word(r) in (REAL, SAME) and', "V.FOLLOW and"), ("179 ไม่อ่านคำตัดสิน", "use = [r for r in k if word(r) in (REAL, SAME)]", "use = k"), ("105 นับวิ่งต่อ", 'else ("ย้อน",)', 'else ("ย้อน", "วิ่งต่อ"[:6])'), ("294 กลับคำ", 'if m[1] == "ได้" else', 'if m[1] != "ได้" else'), ("310 เทียบทั้งบรรทัด", 'any(x.startswith("ไม่มีช่องที่คาดว่ามีกำไร") for x in A)', '"ไม่มีช่องที่คาดว่ามีกำไร" in A'), ("178 ไม่บอกว่าเลือกหลังเห็นผล", 'if S[s]["asked"] or S[s]["real"] != "มีกำไรจริง" else', "if False else"), ("321 นับบรรทัดไม่ละเอียด", "<= line]", "<= 1e9]"), ("333 ไม่ดูว่าแรงเป็นบวก", "and float(a[2]) > 0", ""), ("178 ไม่ดูทุน", "and z[\"worth\"][\"short\"] == 0", ""), ("คำขึ้นต้นของคนเขียนไม่ถูกตรวจ", "elif not q[1].startswith(J[\"human\"][n][\"head\"] + \" \")", "elif False"), ("35 36 ไปข้อสอบ", "if barred(r[\"row\"], r[\"name\"], r[\"way\"])]; free", "if int(r[\"row\"]) in F.SEEN21]; free"), ("ไม่ดูไฟล์คู่เทียบ", "pairs=sha(two)", "pairs=\"\""), ("341 ไม่ดูค่าเฉลี่ยของวิธี", "and mean is not None and mean > 0", ""), ("340 ไม่ช่วย = ไม่พบ", "return FOUND if good else OPEN, f\"ระบบ S", "return FOUND if good else NOT if v['say'] == 'ไม่ช่วย' else OPEN, f\"ระบบ S"), ("ใช้บรรทัดไม้น้อยสุด", 'big = max(dim', 'big = min(dim'), ("หยุดที่เหตุแรก", "    if get(INS): steps", "    if get(INS) and not steps: steps"), ("ไม่ตรวจจำนวนบรรทัด", "if want != have: stop", "if False: stop"),
         ("สมุด: ไม่ดูช่องอื่น", "for k in range(2, len(p)) if", "for k in range(0) if"), ("สมุด: ไม่ดูคำตอบเดิม", 'if q[1] == f"{J[\'rows\'][n][\'answer\']} · เดิม: {p[1]}"', 'if q[1].startswith(J["rows"][n]["answer"])'), ("สมุด: ไม่ดูแถวนอกร่าง", "if x != y else []; continue", "if False else []; continue"), ("รับราคาจำลอง", 'bad = [] if J["gold"] else', 'bad = [] if True else'), ("รับ JSON แก้มือ", '== J else ["JSON', '!= 0 else ["JSON'), ("ไม่บอกว่าไม่อิสระในผลต่าง", "if now == FOUND and any(map(asked, L))", "if False"), ("ลืมช่องชนิด ข", ' or int(r["row"]) in CHOSEN  ', "  "), ("ลืมโน้ต 275", 'if M[0]["row"] == "275" and dim', "if False"), ("ลืมเฉียดเส้น", "for x in edge(r)", "for x in ()"), ("เข้าช้าเหมือนข้อมูลน้อย", "    if slow:", "    if False:"), ("45 90 328 ตอบด้วยกำไร", "for n in (45, 90, 298, 309, 316, 328)}", "for n in (298, 309, 316)}"), ("S − B ไม่ดูราคาอื่น", "!= v['say'] for x in far", "!= v['say'] for x in ()"), ("รับคำตอบที่ขาดไม่ได้", "G.marked(out, p) for p in {", "(G.sections(out, 'ฐาน').get(p) or stop(p)) for p in {"), ("ตารางขาดแล้วเดินต่อ", "if len(T) != NOTES", "if False"), ("ไม่พิมพ์ข้อความคู่ผล", "([NOTE[n]] if n in NOTE else []) + ([f\"ยัง", "([NOTE[n]] if n in NOTE and n != 225 else []) + ([f\"ยัง"), ("285 เป็นนาที", 'sec = M[0]["row"] == "285"', "sec = False"), ("67 ไปข้อสอบ", "in F.SEEN21 else", "in () else"), ("ไม่เตือนวิธีเรียน", "and learned(n)", "and False"), ("ไม่ดูสมุดก่อนแก้", "register=sha(before)", 'register=""')]


def tried(z): return TRY(z)


def selftest(src):
    import contextlib, io, tempfile
    R0 = load(home(src, "ฐาน")); src = home(src, "ต่ำ25"); text = open(__file__, encoding="utf-8").read().split("\n# ---- selftest ----")[0]; keep = {int(r["row"]) for r in R0 if r["pool"] == "O"}; few = [r for r in R0 if int(r["row"]) in keep]
    def run(code, far=True):
        M = types.ModuleType("m"); M.__file__ = os.path.abspath(__file__); exec(compile(code, "row_answers", "exec"), M.__dict__)
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            bad = cases(M, few, R0) + booked(M, t)
            try: return bad + (whole_path(M, R0, src, t) if far and not bad else [])
            except (SystemExit, Exception) as e: return bad + [f"ทั้งสายหยุด: {e!r}"]
    bad = run(text); print("เคสที่ตก:", bad); same = {int(n) for n in re.findall(r"\d+", " ".join(re.findall(r"^\| ([\d, ]+) \| [^|]+ \| [^|]+ \|\s*$", open(RULES, encoding="utf-8").read().split("4. **นับเฉพาะช่อง")[1].split("5. **ข้อยกเว้น")[0], re.M)))}
    if same != set(PICK): bad.append(f"ตาราง ช 4 กับโค้ดไม่ตรง {same ^ set(PICK)}")
    lost = [n for n in NOTE if NOTE[n] not in (answer(n, R0, pairs=V.assume(R0, .3)) if n in TABLE else texts(n, {p: [] for v in TEXT.values() for p in v}, R0, {}, {}) if n in HUMAN else "")]; print("แถวในตารางข้อความคู่ผล:", len(NOTE), "· ขาดในคำตอบ:", lost); bad += lost      # every sentence of table ช 11 reaches the answer
    import apart; global TRY
    TRY = lambda z: None if text.count(z[1]) != 1 else run(text.replace(z[1], z[2]), z[0].startswith(("รับ", "ไม่ดู")))      # read by the children, which are copies of this process
    for (name, a, b), got in zip(WRONG, apart.Pool(int(os.environ.get("PROCS", 5))).map(tried, WRONG)):
        if got is None: bad.append(f"โค้ดผิด {name}: พบ {text.count(a)} ที่"); continue
        print("จับได้" if got else "ไม่จับ", name, got[:3], flush=True); bad += [] if got else [name]
    print(f"SELFTEST {'FAIL' if bad else 'PASS'} · โค้ดผิดโดยตั้งใจ {len(WRONG)} แบบ", bad or ""); return bool(bad)


if __name__ == "__main__":
    a = sys.argv[1:]; do = {("map", 3): lambda: table(*a[1:]), ("draft", 4): lambda: draft(*a[1:]), ("check", 3): lambda: check(*a[1:]), ("check", 4): lambda: check(*a[1:]), ("--selftest", 2): lambda: selftest(a[1])}.get((a[0] if a else "", len(a))); sys.exit(do() if do else (print(__doc__), 2)[1])
