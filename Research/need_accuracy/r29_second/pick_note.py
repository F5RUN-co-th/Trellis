"""The list Win chooses from, and the work that follows from every result, by the rules of r29_worth_plan.md section 13 (fixed before gold is opened). It replaces the list of report.md, of cost_note.py and of `ga1_open.py chance`.
usage: pick_note.py list <folder of the opening> <M1 folder> [dollars per month]      the list, or why there is none, and what to do next
       pick_note.py thin <5 data paths> <folder of the opening> <round 1-5> <model bars 2003-2010>
       pick_note.py chance <folder of the opening> <M1 folder> [dollars per month]
       pick_note.py table                                                             every result the code can give and the work it leads to
       pick_note.py --selftest [1-4]: all parts, or one · --selftest wrong: this file unchanged (must pass), then with one change at a time (must fail)
Changes no frozen file. Four functions of the frozen code are wrapped in memory: ga1_open.verdict (the only place that knows the name) writes the labels into the record,
worth.final reads them, ga1_open.candidates sorts by one key, ga1_open.confirm counts the profit question alone.
Groups: 1 no label, 2 only "trades inside opportunities not known yet", 3 the question was chosen after gold of 2012-2020 was seen, 4 trades inside opportunities have no profit.
Must run from the clone of the opening day (ga1_open.started stops otherwise). On real gold it also stops when a file used after the opening differs from Plan/reviews/GA-1.json."""
import collections, contextlib, csv, io, itertools, json, math, os, re, sys, tempfile
from types import SimpleNamespace as NS
import numpy as np
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, ".."); sys.path[:0] = [os.path.join(R, "r29"), os.path.join(R, "..", "..", "Scripts"), HERE]
import ga1_open as G, run29, worth, versus_row as V
YES, NO, UNK = G.G5.YES, G.G5.NO, G.G5.UNK; REAL, SAME, FEW = worth.REAL, run29.SAME, worth.FEW; BASE = "ฐาน"
# section 13.3, cells of each row of the table. CHOSEN (ข) = chosen after the result of those years was seen, or seen and not counted · OPENED (ก) = seen and counted, not chosen by it
CHOSEN = {30: 2, 33: 1, 35: 8, 36: 8, 45: 16, 48: 4, 50: 4, 51: 1, 54: 1, 63: 2, 66: 2, 70: 15, 72: 12, 74: 6, 75: 1, 81: 2, 180: 1, 197: 1, 216: 6, 279: 1, 299: 4, 84: 1, 309: 4, 316: 18}
OPENED = {61: 8, 62: 4, 64: 2, 65: 2, 82: 6, 83: 12, 235: 2721, 236: 2721}
FREE = (59, 67, 76, 77, 85, 86, 175, 181, 196, 199, 202, 204, 208, 213, 220, 221, 223, 225, 227, 232, 237, 240, 246, 250, 251, 255, 259, 261, 268, 270, 271, 273, 281, 282, 285, 286, 290, 296, 300, 304, 305, 307, 308, 313, 314, 328, 329, 332)          # rows without a label, each with its reason in the second table of section 13.3
SHUT = (67, 33, 35, 36); ASIA = re.compile(r"^61 · .* กรอบเอเชีย · ").search                                 # rows whose single formulas may not use the main exam, and the cells of row 61 that may not on the side of the break (ฝั่งสวน)
barred = lambda row, name, way: int(row) in SHUT or bool(ASIA(name)) and way == "สวน"
solo = lambda row, name: int(row) == 285 and "เข้านาทีถัดไป" not in name                                       # the tick cells: one program only
DOCS = ["r29_worth_plan.md", "r29_math.md", "r29_before_open.md", "r29_plan.md", "r30_stronger_plan.md", "r31_exam_order.md", "r10_capital_fn.py", *("r29_second/" + x for x in ("pick_note.py", "versus_row.py", "row_answers.py", "verdict_cmp.py", "judge_s.py", "row33_note.py", "open_day.sh", "rehearsal_check.py", "blind.py", "real_in.py", "blind_s.py", "years_blind.py", "versus_s.py", "s_minus_b.py", "fill_note.py", "beside_note.py"))]
ASKED, DIM, NEVER = "คำถามถูกเลือกหลังเห็นทองปี 2012–2020 หรือไม่มีหลักฐานว่าตั้งก่อนเห็น ผลนี้ไม่ใช่หลักฐานอิสระ", "ยังไม่รู้ว่าไม้ในโอกาสมีกำไรไหม", "ไม่มีไม้ในโอกาสเลย"
SEEN, OUT, SKIPPED, ONE = "คำถามเคยเปิดกับทองปี 2012–2020 แล้ว จำนวนครั้งนับในค่าวิกฤตแล้ว", "ไม้ในโอกาสไม่มีกำไร", "ยังข้ามโอกาสที่มีกำไรจริง", "ไม้คำนวณด้วยโปรแกรมเดียว"
LATE21, BREAK21 = "คำถามเคยเห็นทองปี 2021+ ใช้สิทธิ์ข้อสอบหลักไม่ได้", "เข้าตามการทะลุกรอบแบบ v4 ซึ่งแบบมาจากทองปี 2021–2024 ใช้สิทธิ์ข้อสอบหลักไม่ได้"
GROUP = "กลุ่ม 1 = กำไรไม่ได้พึ่งสูตรที่เลือกหลังเห็นผลปีเดียวกัน · กลุ่ม 2 = เหมือนกลุ่ม 1 แต่ยังไม่รู้เรื่องไม้ในโอกาส · กลุ่ม 3 = เลือกหลังเห็นผลปีเดียวกัน · กลุ่ม 4 = กำไรไม่ได้มาจากโอกาสตามนิยาม · ตัวที่ไม่คุ้มค่าเครื่องอยู่ท้ายสุดทุกกลุ่ม"
TWICE = "ทุกตัวที่ไม่มีคำว่า \"" + ONE + "\": โปรแกรมที่สองตรวจไม้และเงินจากสัญญาณชุดเดียวกัน ไม่ได้ตรวจสัญญาณบนทองของแถวใด (บนราคาจำลองมีโปรแกรมสัญญาณแยก 83 จาก 105 แถว) · กำไรเมื่อเข้าช้าของระบบรวม โอกาสทุนหมด และจำนวนจุดเริ่มที่ทุนไม่พอเมื่อ leverage 1:200 คำนวณด้วยโปรแกรมเดียว"
COUNTED = "ช่อง \"ยืนยันกำไร\" นับข้อกำไรอย่างเดียว คือโอกาสได้หนึ่งในสามคำตอบ \"ยืนยันกำไร\" รวมกัน (ไม้ในโอกาสผ่าน ยังไม่รู้ หรือไม่ผ่าน) · \"ไม่ยืนยัน\" = กำไรที่ต้นทุน $0.28 ไม่ผ่าน · ใช้กับแถวข้อสอบเสริมด้วย · r29_worth_plan.md §13.2"
part = lambda a, b: f"{a:,} จาก {b:,}" + (f" = {a / b:.2%}" if b else ""); poor = lambda x: worth.pays(x["n"], x["income"][0], x["income"][2], worth.COST if worth.WIN_COST is None else worth.WIN_COST) == worth.NOTPAY


lab = lambda v: bool(v) and v.get("real") == SAME
# section 13.2 for one record: a label counts as a profit, and "trades inside opportunities: no" and "skipped a profit" do not stop the choice · row_answers.py uses the same line
ease = lambda v: dict(v, **({"real": REAL} if lab(v) else {}), **{k: YES for k in ("chance", "skip") if v.get(k) == NO}) if v else v


def minutes(m1, years=range(2011, 2021)):
    """minute of every bar, same rows as market.load, without the prices"""
    out, day = [], {}
    for y in years:
        with open(os.path.join(m1, f"XAUUSD_M1_{y}.csv"), newline="") as f:
            for r in csv.reader(f, delimiter="\t"):
                if not r or not r[0][:4].isdigit(): continue
                if r[0] not in day: day[r[0]] = int(np.datetime64(r[0].replace(".", "-"), "D").astype(int)) * 1440
                out.append(day[r[0]] + int(r[1][:2]) * 60 + int(r[1][3:5]))
    t = np.array(out); assert (np.diff(t) > 0).all(); return t


def bound(tr, t):
    """lower bound at $0.39 by the frozen formula (run29.low39) for trades (entry minute, exit minute, side, gross, $0.39, $0.28); under 30 days = minus infinity"""
    if len(tr) < 2: return -np.inf
    first = t[np.r_[0, np.flatnonzero(np.diff(t) >= 1440) + 1]]; a = np.array([x[:6] for x in tr], float); k = np.arange(len(a)); open_ = first[np.searchsorted(first, a[:, 0], "right") - 1]
    w = NS(desk=NS(day=a[:, 1].astype(int) // 1440), fresh=a[:, 0] - open_ < 60); L = [(j, j, *x[2:]) for j, x in zip(k, a)]; s = run29.score(w, L); return run29.low39(w, L, s) if s["days"] >= FEW else -np.inf


DAYS = "เคยเห็นกำไรของการตามการทะลุแยกตามวันมาก่อน (พุธติดลบ จันทร์และพฤหัสแข็ง) วันนี้จึงไม่ใช่คำถามที่อิสระเต็มที่"      # r29_worth_plan.md section 13.3, row 76


class Marks:
    """what the labels need, read once from the saved tables"""
    def __init__(self, out, m1, times=minutes):
        self.homes = {n: G.home(out, n) for n, _ in G.PRICES}
        if not all(self.homes.values()): raise SystemExit("STOP ตารางหลักยังไม่ครบสามราคา ใช้ redo ก่อน")
        self.T = {n: G.table_of(d) for n, d in self.homes.items()}; self.Z = {n: json.load(open(os.path.join(d, "systems.json"), encoding="utf-8"))["systems"] for n, d in self.homes.items()}; self.S = self.Z[BASE]; self.why, self.held = {}, {}
        cell = {(int(r["row"]), r["id"]): r["same"] == "True" for r in self.T[BASE]}; got = collections.Counter(row for row, _ in cell); listed = {**CHOSEN, **OPENED}
        if {k: got[k] for k in listed} != listed: raise SystemExit(f"STOP จำนวนช่องของแถวที่ติดป้ายไม่ตรง §13.3: { {k: (got[k], n) for k, n in listed.items() if got[k] != n} }")
        if twice := [k for k in listed if all(s for (row, _), s in cell.items() if row == k)]: raise SystemExit(f"STOP แถว {twice} โค้ดติดป้าย same ครบทุกช่องแล้ว ห้ามอยู่ในตาราง §13.3")
        if new := sorted(k for k in got if k not in listed and k not in FREE and not all(s for (row, _), s in cell.items() if row == k)): raise SystemExit(f"STOP แถว {new} ไม่มีป้ายและไม่มีเหตุที่ไม่ติดป้ายใน §13.3")
        self.at = {n: {f"สูตรเดี่ยว {r['name']} {r['way']}": r for r in x} for n, x in self.T.items()}; L = collections.defaultdict(list)
        for r in csv.DictReader(open(os.path.join(self.homes[BASE], "trades.csv"), encoding="utf-8-sig")): L[r["ระบบ"]].append((int(r["นาทีเข้า"]), int(r["นาทีออก"]), int(r["ฝั่ง"]), float(r["ก่อนต้นทุน"]), float(r["สุทธิ 0.39"]), float(r["สุทธิ 0.28"]), int(r["ช่อง"].split(" ")[0]), r["ช่อง"]))
        tally = lambda f: {k: sum(map(f, L[k])) for k in self.S}; self.chosen, self.opened, self.open21, self.left = tally(lambda x: x[6] in CHOSEN), tally(lambda x: x[6] in OPENED), tally(lambda x: x[6] in (35, 36) or bool(ASIA(x[7]))), {}; t = None
        for k, x in self.S.items():
            if len(L[k]) != (x.get("n") or 0): raise SystemExit(f"STOP ระบบ {k}: trades.csv มี {len(L[k])} ไม้ แต่ systems.json บอก {x.get('n')}")
            if not self.chosen[k]: continue
            t = times(m1) if t is None else t; all_, said = bound(L[k], t), x.get("lo39"); said = -np.inf if said is None else said
            if not (all_ == said or abs(all_ - said) <= 1e-9 * max(1, abs(said))): raise SystemExit(f"STOP ระบบ {k}: คิดขอบล่างซ้ำได้ {all_} แต่บันทึกไว้ {said} (แท่งหรือไม้ไม่ใช่ชุดเดียวกัน)")
            self.left[k] = bound([y for y in L[k] if y[6] not in CHOSEN], t)

    def row(self, name): return self.at[BASE].get(name)
    def kept(self, n, name, what):
        r = self.row(name); return os.path.join(self.homes[n], "keep", f"{r['id']}_{r['way']}_39" if r else name.split(" ")[1] + "_39", what + ".csv")
    def first(self, name): r = self.row(name); return G.S5.datetime(2021 - int(r["years"]) if r else 2015, 1, 1)

    def hits(self, name):
        """(opportunities entered, all opportunities) at the base price, or None when no file was kept · an empty reason = entered"""
        p = self.kept(BASE, name, "opps")
        if not os.path.exists(p): return None
        z = [x["why"] == "" for x in csv.DictReader(open(p, encoding="utf-8"))]; return sum(z), len(z)

    def trades(self, n, name):
        if (n, name) not in self.held: self.held[n, name] = G.G5.trades(G.G5.read(self.kept(n, name, "trades"), G.G5.COLS), self.first(name), G.S5.datetime(2021, 1, 1))
        return self.held[n, name]

    def lost(self, n, name):
        """the sentence for "trades inside opportunities: no" at price n, from the files of that price and the frozen measure"""
        when = G.S5.datetime.fromisoformat; op = [(when(r["start"]), when(r["end"]), int(r["side"]), r["why"].strip()) for r in csv.DictReader(open(self.kept(n, name, "opps"), encoding="utf-8"))]; c = G.G5.capture(self.trades(n, name), op, self.first(name), G.S5.datetime(2021, 1, 1))
        if c["unsaid"]: raise SystemExit(f"STOP {name} ที่ราคา{worth.spot(n)}: ข้าม {c['unsaid']} โอกาสโดยไม่บอกเหตุ โค้ดต้องบันทึกเหตุทุกครั้ง")
        if G.G5.v3(c) != NO: raise SystemExit(f"STOP {name} ที่ราคา{worth.spot(n)}: บันทึกว่าไม้ในโอกาสไม่ผ่าน แต่คิดซ้ำได้ {G.G5.v3(c)}")
        return ("" if n == BASE else f"ที่ราคา{worth.spot(n)} ") + f"{OUT} (เข้า {part(c['entered'], c['n'])} โอกาส" + (f" · น้อยกว่า {FEW} โอกาส" if c["entered"] < FEW else "") + ")"

    def capital(self, name, x, z):
        """start months (of 72) whose $100 was not enough, at leverage 1:2000 as recorded and at 1:200, base price and +25% · report only"""
        said = []
        for n, v in ((BASE, x), ("สูง25", z["สูง25"])):
            T = self.trades(n, name); ent, out, pnl = (np.array([f(t) for t in T]) for f in (lambda t: worth.stamp(t["entry"]), lambda t: worth.stamp(t["exit"]), lambda t: t["pnl"])); short = {lev: worth.survive(ent, out, pnl, np.array([t["worst"] + t["price"] / lev * t["lot"] / .01 for t in T]), self.first(name), G.S5.datetime(2021, 1, 1))["short"] for lev in (worth.LEV, 200)}
            if short[worth.LEV] != v["short"]: raise SystemExit(f"STOP {name} ที่ราคา{worth.spot(n)}: นับจุดเริ่มที่ทุนไม่พอซ้ำได้ {short[worth.LEV]} แต่บันทึกไว้ {v['short']}")
            said.append(f"{worth.spot(n)} {short[worth.LEV]} → {short[200]}")
        return f"จุดเริ่มที่ทุน $100 ไม่พอ จาก {x['starts']} เมื่อ leverage ลดจาก 1:{worth.LEV:g} เป็น 1:200: " + " · ".join(said)

    def slack(self, name):
        """what one trade may lose more than the $0.39 of the test, and for a single formula how near it is to the line (r29_before_open.md items 12, 15, 19) · report only"""
        r = self.row(name); x = r or self.S[name.split(" ")[1]]; return f"กำไรต่อไม้ที่ต้นทุน $0.39 เฉลี่ย ${float(x['net']):+.2f} ขอบล่าง ${float(x['lo39']):+.2f} = ราคาลื่นเพิ่มต่อไม้ที่ยังรับได้" + "".join(f" · **{t}**" for t in (V.near(r, run29.SHARE[r["pool"]], run29.PRIOR[r["pool"]]) if r else ()))

    def more(self, name):
        """labels that change neither the answer nor the group"""
        r, k = self.row(name), name.split(" ")[1]; out = []
        if r and int(r["row"]) in OPENED: out.append(f"{SEEN} (ทั้งสูตร)")
        if r and int(r["row"]) == 76 and any(f" {d} · " in r["name"] for d in ("จันทร์", "พุธ", "พฤหัส")): out.append(DAYS)
        if not r and self.opened[k]: out.append(f"{SEEN} (ไม้จากช่องเหล่านี้ {part(self.opened[k], self.S[k]['n'])})")
        if not r and self.open21[k]: out.append(f"ไม้จากแถว 35, 36 และแถว 61 กรอบเอเชียทั้งสองฝั่ง {part(self.open21[k], self.S[k]['n'])}: ข้อสอบหลักปิดแถว 35, 36 และแถว 61 เฉพาะฝั่งที่เข้าไปทางทะลุ (ไฟล์ไม่บอกฝั่ง จำนวนที่ถูกปิดจริงจึงไม่เกินเลขนี้) แต่ตัวเดินซ้ำของใบนี้ไม่ได้ปิด")
        return out + ([HELD] if not r and k[0] == "S" else []) + ([ONE] if (solo(r["row"], r["name"]) if r else k[0] == "A") else [])

    def fell(self, name):
        """{price: sentence} where the table of another price already says this formula does not pass there"""
        v = lambda q, k: float(q[k]) if q.get(k) not in (None, "", "nan") else None; out = {}
        for n in self.at:
            if n == BASE or not (q := self.at[n].get(name)): continue
            net, late = v(q, "net"), v(q, "late1")
            if q["real"].startswith("ไม่มีกำไร") or net is not None and net <= 0 or late is not None and late <= 0: out[n] = f"ที่ราคา{worth.spot(n)} กำไรไม่เหลือ ({q['real']} · กำไรเฉลี่ย ${net:+.2f} ต่อไม้" + (f" · เข้าช้า ${late:+.2f})" if late is not None else ")")
        return out

    def of(self, name, x, z):
        """the labels of one candidate, as a dict put into its record"""
        r = self.row(name); k = None if r else name.split(" ")[1]; chosen = (x["n"] if int(r["row"]) in CHOSEN else 0) if r else self.chosen[k]; left = -np.inf if r else self.left.get(k, -np.inf); far = [worth.spot(n) for n, v in z.items() if v and v.get("real") == SAME]; why = []
        if x["real"] == SAME: why.append("ทั้งสูตร" if r else f"ช่องเหล่านี้เปิด ยืด หรือสลับไม้ {self.S[k].get('same') or 0:,} ครั้ง · ทั้งระบบมี {x['n']:,} ไม้" if k[0] == "S" else "ไม้จากช่องเหล่านี้ " + part(self.S[k].get("same") or 0, x["n"]))
        if x["real"] == REAL and chosen: why.append("ทั้งสูตร" if r else f"ไม้จากช่องเหล่านี้ {part(chosen, x['n'])} · ตัดออกแล้วขอบล่าง " + (f"${left:+.2f} " if np.isfinite(left) else "คิดไม่ได้ ") + ("ยังมีกำไร" if left > 0 else "ไม่เหลือกำไรที่พิสูจน์ได้"))
        if far and x["real"] == REAL: why.append("ติดป้ายที่" + " และ ".join(far))
        won = x["real"] in (REAL, SAME); dim = x["chance"] == UNK; hit = self.hits(name) if dim and won else None
        return dict(asked=ASKED + " (" + " · ".join(why) + ")" if why else "", dim=DIM + (f" (เข้า {part(*hit)} โอกาส)" if hit else "") if not hit or hit[0] else NEVER, out={n: self.lost(n, name) for n, v in ((BASE, x), *z.items()) if won and v and v.get("chance") == NO},
                    group=4 if x["chance"] == NO else 3 if x["real"] == SAME or far or chosen and not left > 0 else 2 if dim else 1, table={n: self.at[n][name]["real"] for n in self.at if name in self.at[n]}, fell=self.fell(name))


def sure(v, low):
    """ga1_open.confirm with the profit question alone: v = three answers at $0.39, low = the profit answer at $0.28"""
    return YES if v[1] == YES else NO if low == NO else UNK


@contextlib.contextmanager
def rules(marks):
    """the four wrapped functions; everything is put back at the end, also after a stop"""
    final, verdict, candidates, confirm, first = worth.final, G.verdict, G.candidates, G.confirm, worth.first_line
    def wider(r, others=None, cost=None):
        m, same, O = r.get("_") or {}, r["real"] == SAME, others or {}; won = same or r["real"] == REAL
        asked, dim, hop = same or bool(m.get("asked")) or any(map(lab, O.values())), r["chance"] == UNK, [worth.spot(n) for n, v in ((BASE, r), *O.items()) if v and v.get("skip") == NO]; out = [n for n, v in ((BASE, r), *O.items()) if v and v.get("chance") == NO]
        if not won or not (asked or dim or hop or out): return final(r, others, cost)
        gone = [n for n, v in O.items() if same and v is not None and "real" not in v and (v.get("days") or 0) >= FEW]                # the frozen code keeps no record there for a labelled formula (MB-351)
        z = None if others is None else {n: None if n in gone else ease(v) for n, v in others.items()}; base = ease(r); f = final(dict(base, chance=YES if dim else base["chance"]), z, cost); fell = {f"ที่ราคา{worth.spot(n)} {worth.NONE}": m["fell"][n] for n in gone if n in m.get("fell", {})}; gone = [n for n in gone if n not in m.get("fell", {})]; f = dict(f, flip=[fell.get(x, x) for x in f["flip"]], lack=[fell.get(x, x) for x in f["lack"]]); lost = {f"ที่ราคา{worth.spot(n)} {worth.NONE}": f"ยังขาดผลที่ราคา{worth.spot(n)} ยังเลือกไม่ได้ (คำตอบในตาราง: {m.get('table', {}).get(n, 'ไม่มี')} · ไม่มีผลเข้าช้า)" for n in gone}
        lack = ([m.get("asked") or ASKED] if asked else []) + ([m.get("dim") or DIM] if dim else []) + [m.get("out", {}).get(n) or ("" if n == BASE else f"ที่ราคา{worth.spot(n)} ") + OUT for n in out] + ([f"{SKIPPED} ({', '.join(hop)})"] if hop else []) + [lost.get(x, x) for x in f["lack"]]
        return dict(f, full=False, lack=lack, gone=gone, said=("" if others is not None else worth.ALONE) + ("ขาด: " if others is None else "วินเลือกได้ แต่ยังขาด: " if f["pick"] else "ยังเลือกไม่ได้: ") + " · ".join(lack))
    def named(name, x, z):
        x["_"] = marks.of(name, x, z); f = verdict(name, x, z)
        if x["real"] in (REAL, SAME) and not f["pick"]: marks.why[name] = causes(f)
        return f
    def grouped(out, no=None):
        no = [] if no is None else no; L = candidates(out, no)
        for y in L:
            if (r := marks.row(y[0])) and barred(r["row"], r["name"], r["way"]): no.append(f"{y[0]}: {LATE21 if int(r['row']) in (67, 33) else BREAK21}")
        L = [y for y in L if not ((r := marks.row(y[0])) and barred(r["row"], r["name"], r["way"]))]
        no[:] = [x + (f" · {ONE}" if x.startswith(("ระบบ A: ", "ระบบ A0: ")) or x.startswith("สูตรเดี่ยว ") and solo(x.split(" ")[1], x) else f" · {HELD}" if x.startswith(("ระบบ S: ", "ระบบ S0: ")) else "") for x in no]
        return [(*y[:6], y[6] + "".join(f" · **{t}**" for t in marks.more(y[0])), *y[7:]) for y in sorted(L, key=lambda y: (poor(y[5]), y[5]["_"]["group"], not worth.final(y[5], y[7])["full"]))]
    worth.final, G.verdict, G.candidates, G.confirm, worth.first_line = wider, named, grouped, sure, lambda x, others=None, cost=None: first(x, others, worth.WIN_COST if cost is None else cost)
    try: yield
    finally: worth.final, G.verdict, G.candidates, G.confirm, worth.first_line = final, verdict, candidates, confirm, first


@contextlib.contextmanager
def rent(cost):
    """the true cost of the machine given by Win, for the time of one command"""
    if cost is not None and not cost > 0 or worth.WIN_COST is not None: raise SystemExit("STOP ค่าเครื่องต้องมากกว่าศูนย์ และโค้ดที่ตรึงต้องไม่มีค่าเครื่องอยู่ก่อน")
    worth.WIN_COST = cost
    try: yield
    finally: worth.WIN_COST = None


def reviewed(j, root=None):
    """on real gold: every file used after the opening is the one that was reviewed"""
    if j["fake"] is not None: return
    import review_gate; root = root or G.ROOT; p = os.path.join(root, "Plan", "reviews", "GA-1.json")
    if not os.path.exists(p): raise SystemExit("STOP ไม่มี Plan/reviews/GA-1.json")
    last = review_gate.rounds(json.load(open(p, encoding="utf-8")))[-1]; F = {**(last.get("files") or {}), **{f: c.get("sha") if isinstance(c, dict) else None for f, c in (last.get("changed") or {}).items()}}; bad = [x for x in ("Research/need_accuracy/" + y for y in DOCS) if F.get(x) is None or not os.path.exists(os.path.join(root, x)) or review_gate.sha(os.path.join(root, x)) != F[x]]
    if bad: raise SystemExit(f"STOP ไฟล์ที่ใช้หลังเปิดไม่อยู่ในรายการที่ตรวจ หรือเปลี่ยนหลังตรวจ: {bad}")


# ---------- section 13.4: what each result leads to ----------
CAUSE = {"far": "ตกที่ราคาทองอื่น = ใบใหม่เรื่องต้นทุนต่อขนาดการเคลื่อน", "cost": "ไม่คุ้มที่ค่าเครื่องของวิน = แนวคิด 1 ของ r30_stronger_plan.md", "late21": "คำถามเคยเห็นทองปี 2021+ = รอราคาหลังวันเปิดข้อสอบ", "redo": "ขาดผลบางราคา = ทำส่วนที่ขาดด้วย open_day.sh after redo", "late": "สูตรติดป้ายที่ราคานั้นไม่มีบันทึกผลเข้าช้า = redo ทำให้ไม่ได้ ต้องเขียนโค้ดคิดผลเข้าช้าของราคานั้นแยก ยังเลือกไม่ได้จนมี"}
ROAD = "คิดไม้ของทุกตัวที่เลือกได้ซ้ำด้วย spread ของ tick แรกหลังแท่งปิดที่ระดับต้นทุนเดิม ตามลำดับรายชื่อ ตัวที่ยังไม่คิดติดป้าย → แสดงผลคู่รายชื่อ กำไรเฉลี่ยไม่เกินศูนย์ = บอกวินว่ากำไรมาจากราคาที่เข้าไม่ได้จริง → แสดงตารางแหล่งข้อมูลของทุกช่องที่ระบบใช้ และ symbol ที่มีในบัญชีของวิน (r31_exam_order.md §5) → วินเลือกหนึ่งตัว (ตัวที่ยังติดป้าย = คิดตัวนั้นก่อน) → ถ้าใช้ตลาดอื่น: วินสั่งเตรียมข้อมูลแล้วตรวจ → ถ้าเป็นระบบรวม: วัดเวลาและ RAM ด้วย EA ทดลอง (r31_exam_order.md §10) → ปิดแหล่งที่ขาดและตัดช่องรวมในครั้งเดียวให้จบก่อน → เขียน EA แล้วเทียบกับ Python ปี 2012–2020 ใน MT5 จนผ่านเกณฑ์ของ r31_exam_order.md §10 → ตรวจกับ Exness ตาม r29_plan.md หัวข้อตรวจตัวชนะ เมื่อวินอนุญาตอ่าน tick และสั่งเตรียมข้อมูลแล้ว: กำไรของไม้ปี 2012–2020 ยังมากกว่าศูนย์เมื่อใช้ความกว้าง spread ของ Exness ตามนาทีของวันที่เข้าและออก · สัญญาณตรงกัน 90% ถ้าใช้ช่องที่อ่าน tick หรือ spread (ไม่มี tick ก่อนปี 2021 = ตรวจหลังวินสั่งเปิดผล ก่อนคำนวณผลไม้) · ก่อนเห็นผลข้อสอบ ห้ามคิดกำไรของไม้จาก tick ปี 2021 ขึ้นไป → ข้อสอบปี 2021–2026 เมื่อวินสั่ง → demo"          # r29_worth_plan.md section 13.4 row 1: every way to the exam goes through all of it (X1-12, X1-13, X1-18, X1-19)
ODD = "วินสั่งเปิดยกเว้นได้ แต่ต้องทำครบเหมือนข้อ 1 ก่อนใช้สิทธิ์: " + ROAD          # an exception changes who may be examined, not what comes before the exam (X1-20)
CAUSE["far"] += " · ด่านนี้ Claude ตั้ง ไม่ใช่วิน · " + ODD          # Win can lift the rule on the other gold prices (Y1-04)
WORK = {0: "ขอค่าเครื่องจริงจากวินก่อนใช้สิทธิ์ข้อสอบ ตัวแรกไม่คุ้มที่ $15 ต่อเดือน · ไม่ตัดสิทธิ์ตัวใด", 1: "นับช่องที่มีน้ำหนักซึ่ง EA ต้องคำนวณ → " + ROAD,
        2: "ทุน $100 ของตัวแรกเคยขาด ให้วินเลือกสองทาง: สอบตัวนี้ก่อน (สิทธิ์หมดไปกับตัวที่ทุนเคยขาด) หรือออกแบบให้รอดก่อน (สิทธิ์ยังอยู่ แต่ตัวใหม่ต้องพิสูจน์กำไรใหม่) · ใบใหม่หาเหตุว่ามาจาก stop กว้าง แพ้ติดกัน หรือ margin · ห้ามเพิ่มทุน เปลี่ยนบัญชี หรือลด lot · ถ้าสอบตัวนี้ ต้องทำครบเหมือนข้อ 1: " + ROAD, 3: "มีกำไรแต่เลือกไม่ได้",
        4: "ความแม่นไม่พอ แต่หกปีอาจพอ: แสดงจำนวนปีและโอกาสผ่านให้วินเห็น กำไรที่วัดมักสูงเกินจริง · ค่าตั้งต้นไม่เปิดข้อสอบ " + ODD, 5: "ความแม่นไม่พอ และหกปีไม่พอ: ใบใหม่ เพิ่มสัญญาณที่เสียงไม่ซ้ำกัน (แนวคิด 1 ของ r30_stronger_plan.md)", 6: "กำไรหายเมื่อเข้าช้า 1 นาทีหรือเมื่อไม่นับชั่วโมงแรกของสัปดาห์: ตรวจการส่งคำสั่งและ spread จริงก่อน (r30_stronger_plan.md §3)",
        7: f"ไม่มีไม้ หรือไม้น้อยกว่า {FEW} วัน: นับเหตุที่ไม่เข้า แล้วแนวคิด 1", 8: "บอกไม่ได้และกำไรเฉลี่ยไม่เกินศูนย์: ตาราง r30_stronger_plan.md §3", 9: "สูตรเดี่ยวที่บอกไม่ได้และเฉลี่ยเป็นบวก: เก็บเป็นรายชื่อสำหรับแนวคิด 1 ไม่ใช้เลือกสูตร", 10: "ไม่มีกำไร: ตาราง r30_stronger_plan.md §3"}
EXAM = {"ยืนยันกำไร": "EA ที่เขียนและเทียบแล้วก่อนสอบ → MT5 ปี 2021–2026 โดยวิน → demo · ข้อสอบเสริมเมื่อวินสั่ง", "ยืนยันกำไร แต่ยังไม่รู้เรื่องโอกาส": "เหมือนยืนยันกำไร", "ยืนยันกำไร แต่ไม้ในโอกาสไม่ผ่าน": "เหมือนยืนยันกำไร · บรรทัดแรกเขียนว่ากำไรไม่ได้มาจากโอกาสตามนิยาม", "บอกไม่ได้": "แถว \"บอกไม่ได้\" ของ r31_exam_order.md §3", "ไม่ยืนยัน": "ระบบนั้นจบ · ระบบถัดไปใช้ราคาตาม r31_exam_order.md §3 · ระยะรอคิดจากสูตรจำนวนปี"}


def causes(f):
    """why a profit cannot be chosen, from the answer of worth.final"""
    gone = {f"ที่ราคา{worth.spot(n)} {worth.NONE}" for n in f.get("gone", ())}; out = {"late" if x in gone else "redo" if x.endswith(worth.NONE) else "far" for x in f["flip"]} | ({"cost"} if any(x.startswith("ไม่คุ้มที่ค่าเครื่องจริง") for x in f["lack"]) else set())
    if not out: raise SystemExit(f"STOP มีกำไรแต่เลือกไม่ได้โดยไม่รู้เหตุ: {f['said']}")
    return out


def ahead(x):
    """(years of exam for an 80% chance to prove the measured profit, chance to prove it in six years) of a system"""
    y = x["worth"]["years_"]; return y * ((1.645 + .84) * x["se"] / x["net"]) ** 2, .5 * math.erfc(-(x["net"] / (x["se"] * math.sqrt(y / 6)) - 1.645) / math.sqrt(2))


def state(x):
    """one system → 0 when it has a profit, else its row in section 13.4"""
    real = str(x.get("real"))
    if real.startswith("มีกำไร"): return 0
    if not x.get("n") or x["days"] < FEW: return 7
    if real == "ไม่มีกำไร": return 10
    if not real.startswith(worth.UNSURE): raise SystemExit(f"STOP คำตัดสินระบบรวมที่ไม่รู้จัก: {real}")
    lo = x.get("lo39"); sure_ = x["net"] - run29.crit("S", len(run29.SYSTEMS), x["days"] - 1) * x["se"] > 0
    if lo is None or not np.isfinite(lo): return 7                                 # under 30 days are left without the first hour of the week
    return 6 if sure_ else 8 if not x["net"] > 0 else 4 if ahead(x)[0] <= 6 else 5


def after(S, picks, why, dim):
    """→ [(row of section 13.4, main work or not, text)] · S = systems of the base price, picks = records of the list in order, why = {name: causes} of every profit that cannot be chosen, dim = single formulas not known yet with a mean above zero"""
    out = []
    if picks: out += [(0, WORK[0])] * (worth.WIN_COST is None and poor(picks[0])) + [(2, WORK[2]) if picks[0]["short"] else (1, WORK[1])]
    if why: out.append((3, WORK[3] + ": " + " / ".join(f"{t} ({sum(k in v for v in why.values())} ตัว: {', '.join([n for n, v in why.items() if k in v][:3])}{' …' if sum(k in v for v in why.values()) > 3 else ''})" for k, t in CAUSE.items() if any(k in v for v in why.values()))))
    at = collections.defaultdict(list); [at[state(S[k])].append(k) for k in G.ordered(S)]
    for row in (4, 5, 6, 7, 8, 10):
        if at[row]: out.append((row, WORK[row] + " · ระบบ " + ", ".join(k + (" (กำไรเฉลี่ย ${:+.2f} ต่อไม้ที่ต้นทุน $0.39 · ต้องใช้ข้อสอบ {:.1f} ปีเพื่อโอกาสยืนยัน 80% · โอกาสผ่านในหกปี {:.0%})".format(S[k]["net"], *ahead(S[k])) if row in (4, 5) else "") + (f" ({ONE})" if k[0] == "A" else "") for k in at[row])))
    if dim: out.append((9, WORK[9] + f" · {dim} บรรทัด"))
    out.sort(key=lambda y: y[0]); main_ = next((r for r, _ in out if r != 9), None)
    if main_ is None: raise SystemExit("STOP ผลนี้ไม่มีงานถัดไป")
    return [(r, r == main_, t) for r, t in out]


def follow(marks, L, no):
    """the lines of section 13.4 for a finished list"""
    rich = [f"ระบบ {k}" for k, x in marks.S.items() if str(x.get("real")).startswith("มีกำไร")] + [k for k, x in marks.at[BASE].items() if x["real"].startswith("มีกำไร")]; known = {f"ระบบ {k}" for k in marks.S} | set(marks.at[BASE]); left = {}
    for x in no:                                                                 # the name ends at one of the ": " of the line; formula names hold ": " themselves
        k = [x[:m.start()] for m in re.finditer(": ", x) if x[:m.start()] in known]
        if len(k) != 1 or k[0] in left: raise SystemExit(f"STOP อ่านชื่อไม่ได้ หรือชื่อซ้ำ: {x[:200]}")
        left[k[0]] = x
    have = collections.Counter([*(y[0] for y in L), *left])
    if lost := [k for k in rich if have[k] != 1] + [k for k in have if k not in rich]: raise SystemExit(f"STOP มีกำไรแต่หายจากรายชื่อ อยู่สองที่ หรืออยู่ในรายชื่อโดยไม่มีกำไร: {lost[:5]}")
    why = {n: marks.why.get(n) or ({"late21"} if LATE21 in x or BREAK21 in x else None) for n, x in left.items()}
    if None in why.values(): raise SystemExit(f"STOP มีกำไรแต่เลือกไม่ได้โดยไม่รู้เหตุ: {[n for n, v in why.items() if v is None]}")
    dim = sum(r["real"].startswith(worth.UNSURE) and r["net"] not in ("", "nan") and float(r["net"]) > 0 for r in marks.T[BASE]); return ["ขั้นถัดไป (ตรึงไว้ก่อนเห็นผล r29_worth_plan.md §13.4):", *(f"- {'งานหลัก' if m else 'งานเสริม'} ข้อ {r}: {t}" for r, m, t in after(marks.S, [y[5] for y in L], why, dim))]


def listing(out, m1, cost=None, times=minutes):
    """prints the list and returns [(name, group)]"""
    j = G.started(out); reviewed(j); marks, no = Marks(out, m1, times), []
    with rent(cost), rules(marks): L = G.candidates(out, no); text = [f"{i}. (กลุ่ม {y[5]['_']['group']}{' · ไม่คุ้ม' if poor(y[5]) else ''}) {y[0]}: {worth.first_line(y[5], y[7], cost)}{y[6]} · {marks.slack(y[0])} · {marks.capital(y[0], y[5], y[7])}" for i, y in enumerate(L, 1)]; work = follow(marks, L, no)
    head = [f"รายชื่อที่วินเลือกได้ {len(L)} ตัว · ค่าตั้งต้นคือตัวแรก · ค่าเครื่อง " + (f"${cost:g} ต่อเดือน" if cost else "จริงยังไม่รู้ ใช้ $15 ต่อเดือนเรียงลำดับเท่านั้น"), *([GROUP] if L else ["ไม่มีตัวที่เลือกได้ = ค่าตั้งต้นไม่เปิดข้อสอบ ใช้สิทธิ์ครั้งเดียวเหมือนกันและต้องจดก่อนเปิด · " + ODD]), TWICE] + text + (["ตัวที่มีกำไรแต่เลือกไม่ได้ และเหตุ:", *(f"- {x}" for x in no)] if no else []) + work
    print("\n".join(f"[{j['field']}] {x}" for x in head)); return [(y[0], y[5]["_"]["group"]) for y in L]


def thin(args, out, k, target, times=minutes):
    """one round of thin bars for every name that can be chosen before Win gives a cost; the names are written beside the round"""
    run29.limit_memory(G.GB); j = G.started(out); reviewed(j)
    with rent(None), rules(Marks(out, args[0], times)):
        names = [y[0] for y in G.candidates(out)]; d = os.path.join(out, f"thin_{k}_{len([x for x in os.listdir(out) if x.startswith(f'thin_{k}_')]) + 1:02d}"); json.dump(names, open(os.path.join(out, f"pick_{os.path.basename(d)}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); r = G.thin(args, out, k, target)
    if r == 0 and G.rounds(out).get(k) != d: raise SystemExit(f"STOP รอบ {k} ไม่ได้อยู่ที่ {d}")
    return r


def chance(out, m1, cost=None, times=minutes):
    """the chance table for the same list and order as `list` · a later cost of the machine only takes names away or reorders them, so the rounds of thin bars stay usable"""
    j = G.started(out); reviewed(j); reps = int(os.environ.get("GA1_REPS", 0)); marks, no = Marks(out, m1, times), []; plain = os.path.join(out, f"chance_{len(G.rounds(out))}_{reps or G.S5.REPS}.md"); to = plain[:-3] + f"_{'rent' + format(cost, 'g') if cost else 'norent'}.md"
    if os.path.exists(plain) or os.path.exists(to): raise SystemExit(f"STOP มีตารางนี้แล้ว: {to}")
    with rent(cost), rules(marks):
        L = G.candidates(out, no); names = {y[0] for y in L}
        for k, d in G.rounds(out).items():
            p = os.path.join(out, f"pick_{os.path.basename(d)}.json"); had = set(json.load(open(p, encoding="utf-8"))) if os.path.exists(p) else set()
            if names - had: raise SystemExit(f"STOP รอบ {k} ไม่ได้เก็บไม้ของ {sorted(names - had)}")
        work = follow(marks, L, no); print(COUNTED); r = G.chances(out, reps)
    if os.path.exists(plain): os.replace(plain, to)
    open(to[:-3] + "_note.md", "x", encoding="utf-8").write("\n".join(["ค่าเครื่องที่ใช้เรียงและพิมพ์: " + (f"${cost:g} ต่อเดือน" if cost else "ยังไม่รู้ ใช้ $15 ต่อเดือน"), COUNTED, GROUP, TWICE, *work]) + "\n"); print("\n".join(work)); return r


def every(size=3, first=None):
    """every result that section 13.4 can meet: three systems of the same kind stand for six, because the order of systems changes only names · yields (inputs, answer of after)"""
    z = dict(n=900, days=900, worth=dict(years_=6.), se=.1, lo39=-.1); q = run29.crit("S", len(run29.SYSTEMS), 899); S = {0: dict(z, real=REAL), "0s": dict(z, real=SAME), 4: dict(z, real="บอกไม่ได้", net=.3), 5: dict(z, real="บอกไม่ได้", net=.05), 6: dict(z, real="บอกไม่ได้", net=.1 * q * 1.01), "7n": dict(z, n=0, days=0, real="ไม่มีระบบรวม (ไม่มีไม้)", se=None, net=None), "7f": dict(z, days=29, real="บอกไม่ได้ (ไม้น้อยกว่า 30 วัน)", lo39=None, net=.3), "7h": dict(z, real="บอกไม่ได้", net=.5, lo39=None), 8: dict(z, real="บอกไม่ได้", net=-.01), 10: dict(z, real="ไม่มีกำไร", net=-.3)}
    for kinds in itertools.product([x for x in S if first is None or str(x) == first], *[S] * (size - 1)):
        won = sum(str(k).startswith("0") for k in kinds)
        for single, pick, short, rich, cost, dim in itertools.product((0, 1), (0, 1, 2), (0, 3), (True, False), (None, 200.), (0, 7)):
            if pick > won + single or not pick and (short or not rich) or cost and not rich and pick: continue      # a name that does not pay the cost given by Win is never on the list
            rest = won + single - pick
            for why in (set(c) for m in range(1, 3) for c in itertools.combinations(CAUSE, m)) if rest else (None,):
                if why and "cost" in why and cost is None: continue
                yield kinds, [S[k] for k in kinds], pick, short, rich, cost, dim, why, rest


def answer(z):
    """after() for one result of every()"""
    kinds, S, pick, short, rich, cost, dim, why, rest = z; picks = [dict(n=900, income=[5000.] * 3 if rich else [10.] * 3, short=short)] * pick
    with rent(cost): return after({k: dict(x) for k, x in zip(run29.SYSTEMS, itertools.cycle(S))}, picks, {f"ตัว {i}": why for i in range(rest)}, dim)


def expected(z):
    """the rows of section 13.4, written from the text of the plan and not from after() → (main row, all rows)"""
    kinds, _, pick, short, rich, cost, dim, why, rest = z; rows = set()
    if pick: rows |= {2 if short else 1} | ({0} if not rich and cost is None else set())
    if rest: rows.add(3)
    rows |= {int(re.sub(r"\D", "", str(k))) for k in kinds if not str(k).startswith("0")} | ({9} if dim else set()); return min(rows - {9}), rows


def show():
    """the table for the reviewer: how many results reach each row, and one example of each"""
    n, first, total = collections.Counter(), {}, 0
    for z in every():
        total += 1; a = answer(z); m = next(r for r, main_, _ in a if main_)
        for r, main_, _ in a: n[r, main_] += 1; first.setdefault((r, main_), z)
    print(f"ผลทุกแบบ {total:,} แบบ (สามระบบแทนหก)\n| ข้อ §13.4 | เป็นงานหลัก | เป็นงานเสริม | ตัวอย่างผลที่มาถึง: ระบบ S B A · เลือกได้ · มีกำไรแต่เลือกไม่ได้ เพราะ | งาน |\n|---|---|---|---|---|")
    for r in WORK: z = first.get((r, True)) or first[r, False]; print(f"| {r} | {n[r, True]:,} | {n[r, False]:,} | {' '.join(str(x['real'])[:14] + (' ข้อ ' + re.sub(chr(92) + 'D', '', str(k)) if not str(k).startswith('0') else '') for k, x in zip(z[0], z[1]))} · {z[2]} · {z[8]} {sorted(z[7]) if z[7] else ''} | {WORK[r]} |")
    print("\n| คำตอบของข้อสอบปี 2021–2026 | งาน |\n|---|---|\n" + "\n".join(f"| {k} | {v} |" for k, v in EXAM.items())); return 0


# ---------- test: the expected answers are written from sections 12.2 and 13, not taken from the code ----------
def sweep(z):
    """every result that starts with one kind of system → (how many, the wrong ones, the rows reached)"""
    n, wrong, hit = 0, [], set()
    for z in every(*z):
        a = answer(z); n += 1; rows = [r for r, _, _ in a]; head = [r for r, m, _ in a if m]; want = expected(z); text = " ".join(x for _, _, x in a); lost = [k for k, s in zip(run29.SYSTEMS, itertools.cycle(z[1])) if not s["real"].startswith("มีกำไร") and not re.search(rf"ระบบ (\w+( \([^)]*\))*, )*{k}\b", text)]; hit |= {(r, m) for r, m, _ in a}
        if head != [want[0]] or rows != sorted(want[1]) or lost: wrong.append((z[0], z[2:], rows, head, want, lost))
    return n, wrong[:2], hit


def selftest(parts=(1, 2, 3, 4), loud=True):
    """parts: 1 the rules, 2 and 3 the whole command on small folders, 4 the work that follows · loud = False stops at the first failure"""
    def ok(n, c):
        if loud or not c: print("ok  " if c else "FAIL", n, flush=True)
        if not c: bad.append(n)
        if not c and not loud: raise SystemExit(n)
    bad = []; low, high = "ต่ำ25", "สูง25"; z = np.zeros(0); D15, D21 = G.S5.datetime(2015, 1, 1), G.S5.datetime(2021, 1, 1)
    base = worth.assess([], z, z, z, ([], []), ([], []), REAL, 1., 2., YES, None, D15, D21, more=False); good = dict(base, n=7000, days=1500, each=.4, late=.4, skip=YES, real=REAL, chance=YES, short=0, broke=0, starts=72, group={}, steady=worth.STEADY, untagged=0, cost=.39, gold=G.BASE, income=[300., 400., 500.], years_=6.); rec = lambda **k: dict(good, **k); old = worth.final, G.verdict, G.candidates, G.confirm
    def stops(f, *a, **k):
        try: f(*a, **k); return ""
        except SystemExit as e: return str(e) or "STOP"
    # 1. worth.final with the labels, one price at a time and all three together
    far = {"มีกำไร": good, "ไม่มีกำไร": rec(real="ไม่มีกำไรทิศนี้"), "บอกไม่ได้": rec(real="บอกไม่ได้"), "ไม้น้อย": dict(n=40, days=20), "เฉลี่ยลบ": rec(each=-.1), "ช้าลบ": rec(late=-.1), "ไม่มีผล": None, "โอกาสไม่ผ่าน": rec(chance=NO), "โอกาสไม่รู้": rec(chance=UNK), "ข้ามกำไร": rec(skip=NO), "ไม่ผ่านและเฉลี่ยลบ": rec(chance=NO, skip=NO, each=-.1), "ไม่ผ่านและช้าลบ": rec(chance=NO, late=-.1)}; can = {"มีกำไร", "บอกไม่ได้", "โอกาสไม่ผ่าน", "โอกาสไม่รู้", "ข้ามกำไร", "same"}
    name61 = "61 · ทะลุแล้วปิด  กรอบ{} · แท่ง M5 ปิดกลับ · hold 15".format
    if 1 in parts:
        with rules(NS(of=lambda *a: {}, row=lambda n: None, more=lambda n: [], why={})):
            n = d = 0
            for real, ch, sk, far_, cost, more in itertools.product((REAL, "บอกไม่ได้", "ไม่มีกำไร"), (YES, NO, UNK), (YES, NO, UNK, worth.UNSEEN), (None, *far), (None, 10., 200.), ({}, dict(short=3), dict(steady=worth.MIDDLE), dict(n=0))):
                x = rec(real=real, chance=ch, skip=sk, **more); o = None if far_ is None else {low: far[far_], high: good}
                if real == REAL and (ch != YES or sk == NO or (far[far_] or {}).get("chance") == NO or (far[far_] or {}).get("skip") == NO if far_ else ch != YES or sk == NO): continue
                n += 1; d += worth.final(x, o, cost) != old[0](x, o, cost)
            ok(f"ไม่เข้ากรณีใด: เท่าโค้ดเดิมทุกช่อง {n} กรณี", d == 0 and n > 1000)
            def table(fin):
                out = []
                for name, x in {**far, "same": rec(real=SAME)}.items():
                    for tag, r in (("same", rec(real=SAME)), ("โอกาส", rec(chance=UNK)), ("สองป้าย", rec(real=SAME, chance=UNK)), ("ไม่ผ่าน", rec(chance=NO)), ("ข้าม", rec(skip=NO))):
                        f = fin(r, {low: x, high: good}); t = f["said"]; want = name in can; both_ = name.startswith("ไม่ผ่านและ")
                        if f["pick"] != want or f["full"] or "ถึงเป้าครบ" in t or (ASKED in t) != (r["real"] == SAME or name == "same") or (DIM in t) != (r["chance"] == UNK) or t.startswith("วินเลือกได้") != want or t.startswith("ยังเลือกไม่ได้") == want or not want and "−25%" not in t or both_ and not any(k in t for k in ("กำไรเฉลี่ย $-0.10", "เข้าช้า 1 นาที $-0.10")) or ("ที่ราคาทอง −25% " + OUT in t) != (name == "โอกาสไม่ผ่าน" or both_) or (f" · {OUT}" in " · " + t.split(": ", 1)[1]) != (r["chance"] == NO): out.append((name, tag, f["pick"], t))
                return out
            b = table(worth.final); ok(f"ราคาอื่น 13 คำตอบ × ป้าย 5 แบบ {b[:2]}", not b); hop = lambda r, o: re.findall(re.escape(SKIPPED) + r" \(([^)]*)\)", worth.final(r, o)["said"])
            ok("ป้ายข้ามโอกาสบอกราคาที่พบ", hop(rec(skip=NO), {low: good, high: good}) == ["ทองปัจจุบัน"] and hop(good, {low: good, high: rec(skip=NO)}) == ["ทอง +25%"] and hop(rec(skip=NO), {low: rec(skip=NO), high: rec(skip=NO)}) == ["ทองปัจจุบัน, ทอง −25%, ทอง +25%"])
            n, wrong = 0, []
            for ch, sk, lab, pays, c1, s1, c2, s2 in itertools.product((YES, NO, UNK), (YES, NO, UNK, worth.UNSEEN), ("ไม่มี", "ข", "same"), (None, True, False), (YES, NO, UNK), (YES, NO, UNK), (YES, NO), (YES, NO)):
                x = rec(chance=ch, skip=sk, real=SAME if lab == "same" else REAL, _=dict(asked=ASKED if lab != "ไม่มี" else "", dim=DIM, out={}), income=[300., 400., 500.] if pays is not False else [10., 20., 30.]); f = worth.final(x, {low: rec(chance=c1, skip=s1), high: rec(chance=c2, skip=s2)}, None if pays is None else 15.); n += 1
                if f["pick"] != (pays is not False) or f["full"] != (pays is not False and lab == "ไม่มี" and {ch, sk, c1, s1, c2, s2} == {YES}) or f["full"] != (worth.FULL in f["said"]): wrong.append((ch, sk, lab, pays, c1, s1, c2, s2, f["said"]))
            ok(f"โอกาส × ข้าม × ป้าย × คุ้ม × สามราคา {n} กรณี {wrong[:1]}", not wrong)
            ok("ติดป้ายและเข้าช้าว่าง ต้องหยุด", "late" in stops(worth.final, rec(real=SAME, late=None), {low: good, high: good})); f = worth.final(rec(real=SAME), {low: dict(n=900, days=400), high: good}); ok("ติดป้ายแต่ไม่มีบันทึกที่ −25% = บอกว่าขาด ไม่หยุด และเหตุคือไม่มีผลเข้าช้า", not f["pick"] and "ยังขาดผลที่ราคาทอง −25%" in f["said"] and worth.label(f["flip"]).endswith("ครบสามราคา**") and causes(f) == {"late"}); ok("ไม่ติดป้ายและขาดบันทึก ยังหยุด", bool(stops(worth.final, good, {low: dict(n=900, days=400), high: good})))
            ok("เหตุที่เลือกไม่ได้", [causes(worth.final(rec(income=[1., 2., 3.]), {low: far[k], high: good}, c)) for k, c in (("เฉลี่ยลบ", None), ("ไม่มีผล", None), ("มีกำไร", 200.), ("ไม่มีผล", 200.))] == [{"far"}, {"redo"}, {"cost"}, {"redo", "cost"}])
            f = worth.final(rec(real=SAME, short=3), {low: good, high: good}, 200.); ok("ค่าเครื่องกันตัวติดป้าย และเหตุอื่นยังอยู่", not f["pick"] and "ไม่คุ้มที่ค่าเครื่องจริง" in f["said"] and "เคยไม่พอ 3" in f["said"]); ok("ดูราคาเดียว: ไม่มีคำตัดสิน", (t := worth.final(rec(real=SAME))["said"]).startswith(worth.ALONE) and not re.search("วินเลือก|เลือกได้|เลือกไม่ได้", t.replace(worth.ALONE, "")))
            conf = {(p, c, lo): G.confirm((YES, p, c), lo) for p in (YES, NO, UNK) for c in (YES, NO, UNK) for lo in (YES, NO, UNK)}; ok("ยืนยันกำไรไม่ขึ้นกับข้อโอกาส และไม่ยืนยันใช้ต้นทุน $0.28", all(v == (YES if p == YES else NO if lo == NO else UNK) for (p, c, lo), v in conf.items()))
        ok("คืนฟังก์ชันเดิมเมื่อจบ", (worth.final, G.verdict, G.candidates, G.confirm) == old)
        with contextlib.suppress(ZeroDivisionError), rules(NS(of=None, why={})): 1 / 0
        ok("คืนฟังก์ชันเดิมเมื่อล้ม", (worth.final, G.verdict, G.candidates, G.confirm) == old)
        # 2. the table of section 13.3, its totals written from the plan
        ok("ตาราง §13.3: ข 121 ช่อง ก 34 และ 5,442", (sum(CHOSEN.values()), sum(v for k, v in OPENED.items() if k < 235), OPENED[235] + OPENED[236]) == (121, 34, 5442) and not set(CHOSEN) & set(OPENED))
        seen76 = [DAYS in Marks.more(NS(row=lambda n: dict(row="76", name=f"76 · แยก 5 วันและ {d} · 18:05 · clock 16:50"), opened={}, open21={}), "สูตรเดี่ยว 76 · x ตาม") for d in ("จันทร์", "อังคาร", "พุธ", "พฤหัส", "ศุกร์", "เดือน 1")]; ok("แถว 76: บอกว่าเคยเห็นผลของวันจันทร์ พุธ พฤหัส", seen76 == [True, False, True, True, False, False])
        import defs; real_n = collections.Counter(); [real_n.update({d["rows"][0]: defs.cells(d)}) for d in defs.A + defs.B]; ok("จำนวนช่องในตารางตรง defs.py ทุกแถว", {k: real_n[k] for k in {**CHOSEN, **OPENED}} == {**CHOSEN, **OPENED}); part_same = {d["rows"][0] for d in defs.A + defs.B if d.get("tag") != "same"}; ok("ทุกแถวแรกของ defs.py มีป้าย มีเหตุ หรือโค้ดติด same ครบ (241, 265 ติดใน run29.py)", part_same - {*CHOSEN, *OPENED, *FREE} == {241, 265})
        firsts = {d["rows"][0] for d in defs.A + defs.B} | {235, 236}; text = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "r29_worth_plan.md"), encoding="utf-8").read().split("**แถวที่ไม่ติดป้าย และเหตุ")[1].split("\n### ")[0]; why_ = [int(x) for x in re.findall(r"^\| (\d+) \| [^|]+ \| [^|]+ \|", text, re.M)]
        ok("ทุกแถวที่ไม่ติดป้ายมีเหตุหนึ่งบรรทัดในแผน", sorted(why_) == sorted(FREE) and len(set(FREE)) == 48 and not set(FREE) & {*CHOSEN, *OPENED} and {*FREE, *CHOSEN, *OPENED} <= firsts); ok("ปีแรกของสูตรมาจากตาราง", (Marks.first(NS(row=lambda n: dict(years="9")), "").year, Marks.first(NS(row=lambda n: None), "").year) == (2012, 2015))
        names_ = list(dict.fromkeys(f"สูตรเดี่ยว {d['rows'][0]} · {d['sig'][:12]} {v} · x · hold 15 {w}" for d in defs.A for v in d["var"] for w in ("ตาม", "สวน"))); real_ = {n: dict(real=REAL, net="1") for n in names_}; got = follow(NS(S={k: dict(real="ไม่มีกำไร", n=600, days=300, net=-.1, se=.1, lo39=-.5, worth={}) for k in run29.SYSTEMS}, at={BASE: real_}, T={BASE: []}, why={n: {"far"} for n in names_}), [], [f"{n}: ยังเลือกไม่ได้: ที่ราคาทอง −25%: ตก" for n in names_]); ok(f"ชื่อจริงทุกชื่อจาก defs.py ({len(names_)}) อ่านได้", f"({len(names_)} ตัว" in " ".join(got) and sum(": " in n for n in names_) > 20)
        ok("สูตรเดี่ยวที่กันข้อสอบหลัก", [barred(*x) for x in ((35, "35 · ก", "ตาม"), (36, "36 · ก", "สวน"), (67, "", "ตาม"), (33, "", "ตาม"), (61, name61("เอเชีย"), "สวน"), (61, name61("เอเชีย"), "ตาม"), (61, name61("วันก่อน"), "สวน"), (60, "60 · กรอบเอเชีย · x", "สวน"), (85, "85 · ก", "ตาม"))] == [True] * 5 + [False] * 4)
    # 3. the whole command on small folders
    t = np.concatenate([np.arange(8 * 60) + 1440 * (16436 + 7 * w + d) + 480 for w in range(60) for d in range(5)]); ALL = [(row, i) for row, m in {**CHOSEN, **OPENED}.items() for i in range(m)]; cols = ["ที่มา", *G.COLS, "late1", "late2", "sec5", "goal", "worth"]; line_ = dict(pool="O", se=.05, sd=1., crit=float(stats.t.isf(run29.SHARE["O"] / (run29.PRIOR["O"] + 557) / 2, 1499))); clock = lambda m1: t; g = np.random.default_rng(4); iso = lambda m: str(np.datetime64(int(m), "m")) + ":00"
    def trades(n, mean, mark=0, gain=0., row="45 · ก"):
        """n trades, one entry an hour; the last `mark` come from `row` and carry `gain` each"""
        at = t[30::60][np.linspace(0, len(t[30::60]) - 1, n).astype(int)] if n else []; x = g.normal(0, .5, n); x = x - x.mean() + mean + .39 if n else x; return [(int(a), int(a) + 10, 1, v + (gain if i >= n - mark else 0), v + (gain if i >= n - mark else 0) - .39, v + (gain if i >= n - mark else 0) - .28, row if i >= n - mark else "85 · ข") for i, (a, v) in enumerate(zip(at, x))]
    usual = trades(600, .4)
    def keep(d, n, L, hit, stop, two):
        """trades.csv and opps.csv of one name; the opportunities entered are losing trades → start months without enough money, counted here trade by trade"""
        os.makedirs(d); price = G.BASE * dict(G.PRICES)[n]; L = sorted(L + [(a + 1, x + 1, *r) for a, x, *r in L] if two else L); csv.writer(f := open(os.path.join(d, "trades.csv"), "w", encoding="utf-8", newline="")).writerows([G.G5.COLS, *((iso(y[0]), iso(y[1]), y[2], f"{y[4]:.6f}", f"{max(stop + .39, -y[4]):.6f}", "0.390000", f"{stop:.6f}", f"{price:.6f}", "0.01") for y in L)]); f.close(); a, b = hit
        lose = [y for y in L if y[4] < 0][:a]; rows = [(iso(y[0] - 1), iso(y[0] + 1), 1, "") for y in lose] + [(iso(1440 * (16436 + i) + 120), iso(1440 * (16436 + i) + 130), 1, "ถือไม้อื่น") for i in range(b - a)]; csv.writer(f := open(os.path.join(d, "opps.csv"), "w", encoding="utf-8", newline="")).writerows([("start", "end", "side", "why"), *sorted(rows)]); f.close(); short = 0
        for s in worth.months(D15, D21):
            s, cash, live = worth.stamp(s), 100., []
            for y in L:
                if y[0] < s: continue
                cash += sum(q[4] for q in live if q[1] <= y[0]); live = [q for q in live if q[1] > y[0]] + [y]
                if cash - len(live) * (stop + .39 + price / 2000) <= 1e-9: short += 1; break
        return short
    def make(D, S, F=(), far={}, hit={}, says=None, stop=15., two=False):
        """S = {system: (record, trades)} · F = [(row, way, n, record[, name])] · far = {(price, name): record, '' = no record, or (answer, mean) of a line without a record} · hit = {file or (price, file): (entered, all)}"""
        for n, _ in G.PRICES:
            d = os.path.join(D, n); os.makedirs(os.path.join(d, "keep")); rows = [dict(id=i, row=row, name=f"{row} · ช่อง {k}", way="ตาม", n=0, days=0, years=6, same=False, real="บอกไม่ได้ (ไม้น้อยกว่า 30 วัน)") for i, (row, k) in enumerate(ALL)]; hits = lambda f: hit.get((n, f), hit.get(f, (40, 50)))
            for i, (row, way, m, x, *name) in enumerate(F):
                x = far.get((n, f"F{i}"), x); note = x if isinstance(x, tuple) else None; x = "" if note else x; own = rows.pop(next(j for j, y in enumerate(rows) if y["row"] == row))["id"] if row in CHOSEN or row in OPENED else 90000 + i; x = x and dict(x, short=keep(os.path.join(d, "keep", f"{own}_{way}_39"), n, usual, hits(f"F{i}"), stop, two)); rows.append(dict(id=own, row=row, name=name[0] if name else f"{row} · ก: สูตร {i}", way=way, n=m, days=1500, years=6, **line_, same=bool(x) and x["real"] == SAME, net=note[1] if note else .4, lo39=.1, real=x["real"] if x else note[0] if note else "บอกไม่ได้", worth=json.dumps(x, ensure_ascii=False) if x else ""))
            with open(os.path.join(d, "table.csv"), "w", encoding="utf-8-sig", newline="") as f: w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)
            Z = {}; lines = [("ที่มา", "ระบบ", "นาทีเข้า", "นาทีออก", "ฝั่ง", "ก่อนต้นทุน", "สุทธิ 0.39", "สุทธิ 0.28", "ช่อง")]
            for k in run29.SYSTEMS:
                x, L = S.get(k, (rec(real="ไม่มีกำไร"), [])); x = far.get((n, k), x); x = dict(x, n=len(L), short=keep(os.path.join(d, "keep", k + "_39"), n, L, hits(k + "_39"), stop, two) if L else 0); lo = bound(L, t); s = run29.score(NS(desk=NS(day=np.array([y[1] for y in L]) // 1440)), [(i, i, *y[2:6]) for i, y in enumerate(L)]) if len(L) > 1 else {}
                Z[k] = dict(s, n=len(L), same=len(L) if x["real"] == SAME else 0, net=float(s.get("net", 0)), se=float(s.get("se", 0)), gross=0, low=0, sd=0, days=s.get("days", 0), lo39=lo if np.isfinite(lo) else None, real=x["real"], worth=x, versus=dict(say=says) if k in ("S", "S0") and says else {}); lines += [("x", k, *y) for y in L]
            json.dump(dict(systems=Z, rows=3), open(os.path.join(d, "systems.json"), "w", encoding="utf-8")); csv.writer(f := open(os.path.join(d, "trades.csv"), "w", encoding="utf-8-sig", newline="")).writerows(lines); f.close()
        json.dump(dict(field="ทำเอง", fake=[0, 0], quick=True, state=G.ours()), open(os.path.join(D, "start.json"), "w", encoding="utf-8"))
    def run(*a, cost=None, then=None, **k):
        with tempfile.TemporaryDirectory() as D:
            make(D, *a, **k); f = io.StringIO()
            with contextlib.redirect_stdout(f): r = listing(D, "", cost, clock)
            return (r, f.getvalue()) if then is None else then(D, r)
    def spoil(what, *a, **k):
        """a folder made wrong on purpose → the text of the stop"""
        with tempfile.TemporaryDirectory() as D: make(D, *a, **k); what(D); return stops(listing, D, "", None, clock)
    lone = rec(skip=worth.UNSEEN); Tr = lambda *a, **k: (good, trades(600, *a, **k)); tag = lambda *a: (rec(real=SAME), trades(600, *a)); line = lambda text, name: next(x for x in text.splitlines() if f") {name}: " in x or f") {name}: " in x.replace(" · ไม่คุ้ม", "")); main_ = lambda x: [y.split("งานหลัก ข้อ ")[1].split(":")[0] for y in x.splitlines() if "- งานหลัก ข้อ" in y]
    poor_ = rec(income=[10., 20., 30.])
    if 2 in parts:
        r, x = run({"S": tag(.4), "S0": Tr(.4, 1), "B0": Tr(.4), "A0": Tr(.01, 60, 3.)}, [(85, "ตาม", 900, lone), (45, "ตาม", 9000, lone)])
        ok(f"ลำดับ: S0 ที่ตัดไม้แล้วยังมีกำไร กับ B0 ก่อน แล้วสูตรไม่ติดป้าย แล้ว S, A0, แถว 45 {r}", r == [("ระบบ B0", 1), ("ระบบ S0", 1), ("สูตรเดี่ยว 85 · ก: สูตร 0 ตาม", 1), ("ระบบ S", 3), ("ระบบ A0", 3), ("สูตรเดี่ยว 45 · ก: สูตร 1 ตาม", 3)])
        ok("ป้ายและจำนวน", "1 จาก 600 = 0.17%" in line(x, "ระบบ S0") and "ยังมีกำไร" in line(x, "ระบบ S0") and "60 จาก 600 = 10.00%" in line(x, "ระบบ A0") and "ไม่เหลือกำไร" in line(x, "ระบบ A0") and ASKED not in line(x, "ระบบ B0") and "600 ครั้ง · ทั้งระบบมี 600 ไม้" in line(x, "ระบบ S") and "ทั้งสูตร" in line(x, "สูตรเดี่ยว 45 · ก: สูตร 1 ตาม")); ok("คำว่าถึงเป้าครบมีเฉพาะตัวไม่ติดป้าย", all((worth.FULL in y) == (") ระบบ B0:" in y) for y in x.splitlines() if ". (กลุ่ม" in y))
        ok("ป้ายโปรแกรมเดียวอยู่ที่ A0 เท่านั้น และหัวรายชื่อบอกขอบเขต", [ONE in y.split("]", 1)[1] for y in x.splitlines() if ". (กลุ่ม" in y] == [False] * 4 + [True, False] and "83 จาก 105" in x); ok("งานหลัก = ข้อ 1 และระบบที่ไม่มีไม้มีงานข้อ 7", main_(x) == ["1"] and any("งานเสริม ข้อ 7" in y and y.endswith(f"ระบบ B, A ({ONE})") for y in x.splitlines()))
        r, x = run({"B0": Tr(.4, 60, 3., row="235 · ก"), "S0": Tr(.01, 60, 3., row="235 · ก"), "S": Tr(.4, 9, 0., row=name61("เอเชีย"))}, [(82, "ตาม", 900, lone)]); ok(f"ชนิด ก: พิมพ์ป้าย ไม่ย้ายกลุ่ม ไม่ตัดไม้ {r}", {y[1] for y in r} == {1} and len(r) == 4 and all(SEEN in line(x, y[0]) and ASKED not in line(x, y[0]) for y in r) and "60 จาก 600 = 10.00%" in line(x, "ระบบ S0") and "กรอบเอเชียทั้งสองฝั่ง 9 จาก 600" in line(x, "ระบบ S"))
        r, x = run({"S0": Tr(.4), "B0": Tr(.4)}); r, z = run({"S0": (rec(each=-.1, late=-.1, real="บอกไม่ได้"), trades(600, .4)), "S": Tr(.4), "B0": Tr(.4)}, far={(high, "S"): rec(real="ไม่มีกำไร", each=-.1, late=-.1)}); ok("ตัวที่เลือกไม่ได้ก็บอก", "ระบบ S" not in [y[0] for y in r] and any("ระบบ S: " in y and HELD in y for y in z.splitlines())); ok("S0 บอกว่าไม่นับช่องที่ยืดไม้แม้นับได้ 0", HELD in line(x, "ระบบ S0") and ASKED not in line(x, "ระบบ S0") and HELD not in line(x, "ระบบ B0"))
        half = {(low, k): rec(income=[10., 20., 30.]) for k in ("S0", "B0")}; r, x = run({"S0": Tr(.4, 1), "B0": Tr(.4)}, far=half); ok("ครบที่ฐานไม่ครบที่ราคาอื่น: S0 ไม่มีคำว่าถึงเป้าครบ", "ถึงเป้าครบ" not in line(x, "ระบบ S0"))
        r, x = run({"S": (rec(real=SAME, chance=UNK), trades(600, .4)), "B": (rec(chance=UNK), trades(600, .4)), "A": (rec(chance=UNK), trades(600, .4))}, [(85, "ตาม", 900, good)], hit=dict(S_39=(7, 90), B_39=(0, 50), A_39=(12, 40))); ok("สองป้ายพร้อมกัน จำนวนโอกาส และไม่เข้าเลย", [y[1] for y in r] == [1, 2, 2, 3] and "เข้า 7 จาก 90" in line(x, "ระบบ S") and ASKED in line(x, "ระบบ S") and NEVER in line(x, "ระบบ B") and "เข้า 12 จาก 40" in line(x, "ระบบ A"))
        miss = rec(chance=NO); r, x = run({"S": (rec(real=SAME, chance=NO), trades(600, .4)), "B": (good, trades(600, .4)), "S0": (miss, trades(600, .4)), "A0": (rec(chance=UNK, skip=NO), trades(600, .4))}, [(45, "ตาม", 900, miss), (85, "ตาม", 900, rec(real=SAME))], far={(high, "B"): miss}, hit={"S_39": (35, 70), "S0_39": (12, 90), (BASE, "B_39"): (5, 9), (high, "B_39"): (31, 77), "F0": (33, 44)})
        ok(f"ไม่ผ่านที่ฐาน = กลุ่ม 4 แม้ติดป้าย · ไม่ผ่านที่ราคาอื่น = กลุ่มไม่เปลี่ยน {r}", r == [("ระบบ B", 1), ("ระบบ A0", 2), ("สูตรเดี่ยว 85 · ก: สูตร 1 ตาม", 3), ("ระบบ S", 4), ("ระบบ S0", 4), ("สูตรเดี่ยว 45 · ก: สูตร 0 ตาม", 4)]); ok("จำนวนโอกาสของราคานั้น", f"ที่ราคาทอง +25% {OUT} (เข้า 31 จาก 77 = 40.26% โอกาส)" in line(x, "ระบบ B") and "น้อยกว่า 30 โอกาส" not in line(x, "ระบบ B") and "เข้า 12 จาก 90 = 13.33% โอกาส · น้อยกว่า 30 โอกาส)" in line(x, "ระบบ S0") and "เข้า 35 จาก 70" in line(x, "ระบบ S") and ASKED in line(x, "ระบบ S") and SKIPPED + " (ทองปัจจุบัน, ทอง −25%, ทอง +25%)" in line(x, "ระบบ A0") and worth.FULL not in x)
        def silent(D): p = os.path.join(D, BASE, "keep", "S0_39", "opps.csv"); s = open(p, encoding="utf-8").read(); open(p, "w", encoding="utf-8").write(s.replace("ถือไม้อื่น", "", 1))
        ok("ข้ามโดยไม่บอกเหตุต้องหยุด", "ไม่บอกเหตุ" in spoil(silent, {"S0": (miss, trades(600, .4))}))
    if 3 in parts:
        r, x = run({"S": (poor_, trades(600, .4)), "B": (rec(real=SAME), trades(600, .4)), "A": (rec(chance=NO), trades(600, .4)), "S0": (rec(income=[100., 200., 300.], real=SAME), trades(600, .4)), "B0": (poor_, trades(600, .4))}, hit={"A_39": (35, 70)}); ok(f"ไม่คุ้มที่ $15 อยู่ท้ายทุกกลุ่ม · ยังไม่รู้ว่าคุ้มไม่ถูกดัน {r}", [y[0] for y in r] == ["ระบบ B", "ระบบ S0", "ระบบ A", "ระบบ S", "ระบบ B0"] and " · ไม่คุ้ม)" in line(x, "ระบบ S") and " · ไม่คุ้ม)" not in line(x, "ระบบ S0")); r, x = run({"S": (poor_, trades(600, .4))}); ok("ตัวแรกไม่คุ้มและยังไม่รู้ค่าเครื่อง = ขอค่าเครื่องก่อน", main_(x) == ["0"])
        r, x = run({"S": (poor_, trades(600, .4)), "B": (rec(real=SAME), trades(600, .4))}, cost=2.); ok(f"วินให้ $2: S คุ้มหรือยังไม่รู้ จึงนำ {r}", r == [("ระบบ S", 1), ("ระบบ B", 3)] and main_(x) == ["1"]); r, x = run({"S": tag(.4)}, cost=200.); ok("ค่าเครื่องจริงกัน และคืนค่าเดิม", r == [] and "ไม่คุ้มที่ค่าเครื่องจริง" in x and worth.WIN_COST is None and main_(x) == ["3"] and CAUSE["cost"] in x)
        r, x = run({"S": tag(.4), "B": tag(.4)}, says="ไม่ช่วย"); ok("มีแต่ตัวติดป้าย และ S ไม่ช่วย = B ก่อน S", r == [("ระบบ B", 3), ("ระบบ S", 3)])
        r, x = run({}, [(45, "ตาม", 900, rec(real=SAME)), (67, "ตาม", 900, good), (33, "สวน", 900, good), (35, "ตาม", 900, good), (61, "สวน", 900, good, name61("เอเชีย")), (61, "ตาม", 900, good, name61("เอเชีย")), (285, "ตาม", 900, rec(chance=NO, each=-.1), "285 · ต้นนาที · hold 1")], far={(low, "F0"): "", (low, "F6"): rec(each=-.1)}); ok(f"แถว 67 33 35 และ 61 กรอบเอเชียฝั่งสวนเลือกไม่ได้ ฝั่งตามเลือกได้ {r}", r == [(f"สูตรเดี่ยว {name61('เอเชีย')} ตาม", 1)] and "ยังขาดผลที่ราคาทอง −25%" in x and (x.count(LATE21), x.count(BREAK21)) == (2, 2)); ok("สูตร tick ที่เลือกไม่ได้ยังมีป้ายโปรแกรมเดียว และงานบอกครบสามเหตุ", any(y.split("] - ")[-1].startswith("สูตรเดี่ยว 285") and y.endswith(ONE) for y in x.splitlines()) and all(CAUSE[k] in x for k in ("late21", "late", "far")))
        r, x = run({}, [(85, "ตาม", 900, rec(real=SAME)), (59, "ตาม", 900, rec(real=SAME)), (76, "ตาม", 900, rec(real=SAME))], far={(low, "F0"): ("ไม่มีกำไรทิศนี้", -.3), (high, "F1"): ("บอกไม่ได้", -.1), (low, "F2"): ("บอกไม่ได้", .2)}); w = next(y for y in x.splitlines() if "งานหลัก ข้อ 3" in y); ok("สูตรติดป้ายที่ตารางราคาอื่นบอกแล้วว่าตก = ตก ไม่ใช่ขาดผล", r == [] and CAUSE["far"] + " (2 ตัว" in w and CAUSE["late"] + " (1 ตัว" in w and "กำไรไม่เหลือ (ไม่มีกำไรทิศนี้ · กำไรเฉลี่ย $-0.30" in x)
        def edge_(D):
            for n, _ in G.PRICES: p = os.path.join(D, n, "table.csv"); L = list(csv.DictReader(open(p, encoding="utf-8-sig"))); [y.update(lo39=.0001) for y in L if y["name"] == "59 · ก: สูตร 1"]; w = csv.DictWriter(f := open(p, "w", encoding="utf-8-sig", newline=""), cols); w.writeheader(); w.writerows(L); f.close()
        with tempfile.TemporaryDirectory() as D:
            make(D, {"B": Tr(.4)}, [(85, "ตาม", 900, good), (59, "ตาม", 900, good)]); edge_(D); f = io.StringIO()
            with contextlib.redirect_stdout(f): listing(D, "", None, clock)
        x = f.getvalue(); ok("กำไรต่อไม้ ขอบล่าง และป้ายเฉียดเส้น", "เฉลี่ย $+0.40 ขอบล่าง $+0.10 =" in line(x, "สูตรเดี่ยว 85 · ก: สูตร 0 ตาม") and "เฉียดเส้น" not in line(x, "สูตรเดี่ยว 85 · ก: สูตร 0 ตาม") and "ขอบล่าง $+0.00 =" in line(x, "สูตรเดี่ยว 59 · ก: สูตร 1 ตาม") and "เฉียดเส้น: ตกเมื่อเพิ่มอีก 1,170" in line(x, "สูตรเดี่ยว 59 · ก: สูตร 1 ตาม") and "เฉลี่ย $+0.40 ขอบล่าง" in line(x, "ระบบ B") and "โอกาสทุนหมด และจำนวนจุดเริ่ม" in x)
        r, x = run({"S": tag(.4)}, cost=2.); ok("ค่าเครื่องในบรรทัดเดียวมีค่าเดียว", "ที่ $2 ต่อเดือน" in line(x, "ระบบ S") and "$15" not in line(x, "ระบบ S"))
        # 4. capital at 1:200
        months = sum(worth.stamp(s) <= usual[-1][0] for s in worth.months(D15, D21)); text = "1:2000 เป็น 1:200: ทองปัจจุบัน {} → {} · ทอง +25% {} → {}".format; r, x = run({"B0": (good, usual)}, stop=75.); ok(f"stop $75: 1:200 ไม่พอเฉพาะที่ +25% ทุกจุดเริ่มที่มีไม้ ({months})", text(0, 0, 0, months) in line(x, "ระบบ B0")); r, x = run({"B0": (good, usual)}, stop=45., two=True); ok("สองไม้ซ้อน stop $45: 1:200 ไม่พอทั้งสองราคา", text(0, months, 0, months) in line(x, "ระบบ B0")); r, x = run({"B0": (good, usual)}, stop=99.); ok("stop $99: ทุนเคยขาด งานหลัก = ข้อ 2", text(months, months, months, months) in line(x, "ระบบ B0") and main_(x) == ["2"])
        def count(D): p = os.path.join(D, BASE, "systems.json"); j = json.load(open(p, encoding="utf-8")); j["systems"]["B0"]["worth"]["short"] = 1; json.dump(j, open(p, "w", encoding="utf-8"))
        ok("นับทุนซ้ำไม่ตรงกับที่บันทึกต้องหยุด", "นับจุดเริ่มที่ทุนไม่พอซ้ำ" in spoil(count, {"B0": (good, usual)}))
        # 5. thin and chance
        def both(D, r):
            """list, thin and chance see the same list in the same order; a cost given after thin does not stop chance; a round without one of the names does; result files stay as they were"""
            sha = lambda: {p: G.digest(os.path.join(a, p)) for a, _, fs in os.walk(D) for p in fs if p in ("table.csv", "trades.csv", "systems.json", "start.json")}; before = sha(); seen = []; keep_ = G.thin, G.chances, run29.limit_memory; run29.limit_memory = lambda *a: None
            def one(args, out, k, target): seen.append([y[0] for y in G.candidates(out)]); d = os.path.join(out, f"thin_{k}_01"); os.mkdir(d); open(os.path.join(d, "thin.json"), "w").write("{}"); return 0
            def table_(out, reps): seen.append([y[0] for y in G.candidates(out)]); open(os.path.join(out, f"chance_{len(G.rounds(out))}_{reps or G.S5.REPS}.md"), "x", encoding="utf-8").write(f"{G.confirm((YES, YES, NO), YES) == YES} " + worth.first_line(poor_)); return 0
            G.thin, G.chances = one, table_
            try:
                with contextlib.redirect_stdout(io.StringIO()): thin([""] * 5, D, 1, "", clock); chance(D, "", None, clock); chance(D, "", 20., clock); twice = bool(stops(chance, D, "", None, clock)); notes = sorted(x for x in os.listdir(D) if x.startswith("chance_")); said = open(os.path.join(D, notes[0]), encoding="utf-8").read(), open(os.path.join(D, notes[1]), encoding="utf-8").read(); p = os.path.join(D, "pick_thin_1_01.json"); z = json.load(open(p, encoding="utf-8")); json.dump(z[1:], open(p, "w", encoding="utf-8")); return [seen[:2] == [[y[0] for y in r]] * 2, seen[2] == [y for y in seen[0] if y != "ระบบ A"], z == [y[0] for y in r], twice, len(notes) == 4, said[0].startswith("True") and "ที่ $15 ต่อเดือน" in said[0] and COUNTED in said[1], [f"ที่ ${c} ต่อเดือน" in open(os.path.join(D, next(x for x in notes if x.endswith(e))), encoding="utf-8").read() for c, e in ((20, "rent20.md"), (15, "norent.md"))] == [True, True], bool(stops(chance, D, "", 30., clock)), before == sha()]
            finally: G.thin, G.chances, run29.limit_memory = keep_
        got = run({"S": tag(.4), "B0": Tr(.4), "A": (poor_, trades(600, .4))}, [(85, "ตาม", 900, good)], then=both); ok(f"list thin chance รายชื่อและลำดับเดียวกัน {got}", all(got))
        # 6. things that must stop
        def lo_(D): p = os.path.join(D, BASE, "systems.json"); j = json.load(open(p, encoding="utf-8")); j["systems"]["S0"]["lo39"] += 1e-4; json.dump(j, open(p, "w", encoding="utf-8"))
        def drop(D): p = os.path.join(D, BASE, "table.csv"); s = open(p, encoding="utf-8-sig").read().splitlines(); s.pop(next(i for i, y in enumerate(s) if ",48 · " in y)); open(p, "w", encoding="utf-8-sig").write("\n".join(s))
        def same_(D):
            p = os.path.join(D, BASE, "table.csv"); R_ = list(csv.DictReader(open(p, encoding="utf-8-sig")))
            for y in R_: y["same"] = y["same"] if y["row"] != "54" else "True"
            with open(p, "w", encoding="utf-8-sig", newline="") as f: w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(R_)
        def gold(D): p = os.path.join(D, "start.json"); j = json.load(open(p, encoding="utf-8")); j["fake"] = None; json.dump(j, open(p, "w", encoding="utf-8"))
        ok("หยุด: ขอบล่างไม่ตรง · ช่องหายจากตาราง · แถวที่โค้ดติดป้ายครบแล้ว", "คิดขอบล่างซ้ำ" in spoil(lo_, {"S0": Tr(.4, 1)}) and "48" in spoil(drop, {"S0": Tr(.4)}) and "[54]" in spoil(same_, {"S0": Tr(.4)}))
        root_ = G.ROOT
        with tempfile.TemporaryDirectory() as none_:                                # a project folder without the review record, whatever the real one holds
            def each(D, r): gold(D); return ["ไม่มี Plan" in stops(*f) for f in ((chance, D, "", None, clock), (thin, [""] * 5, D, 1, "", clock))]
            G.ROOT = none_
            try: ok("ทองจริงที่ยังไม่มีบันทึกตรวจต้องหยุด ทั้ง list chance thin", "ไม่มี Plan" in spoil(gold, {"S0": Tr(.4)}) and all(run({"S0": Tr(.4)}, then=each)))
            finally: G.ROOT = root_
        import review_gate
        with tempfile.TemporaryDirectory() as D:
            F = {}; real_ = dict(fake=None); p = os.path.join(D, "Plan", "reviews", "GA-1.json"); os.makedirs(os.path.dirname(p))
            for x in DOCS: q = os.path.join(D, "Research", "need_accuracy", x); os.makedirs(os.path.dirname(q), exist_ok=True); open(q, "w").write(x); F["Research/need_accuracy/" + x] = review_gate.sha(q)
            put = lambda *R_: json.dump(dict(rounds=list(R_)), open(p, "w")); first, z = list(F)[0], dict(F); none = stops(reviewed, real_, D); put(dict(files=F)); fine = stops(reviewed, real_, D); z.pop(first); put(dict(files=z)); gone = stops(reviewed, real_, D); put(dict(files=F), dict(files=z, changed={first: dict(sha=F[first])})); again = stops(reviewed, real_, D); open(q, "a").write("เปลี่ยน"); edited = stops(reviewed, real_, D)
            ok("ด่านไฟล์หลังเปิด: ครบ = เดินต่อ ขาด เปลี่ยน หรือไม่มีบันทึก = หยุด", not fine and not again and first in gone and os.path.basename(q) in edited and "ไม่มี Plan" in none)
        r, x = run({"B0": Tr(.4), "A0": Tr(.4)}, far={(low, "B0"): rec(real=SAME)}); ok("ฐานไม่ติดป้ายแต่ราคาอื่นติด อยู่กลุ่ม 3 หลังตัวไม่ติดป้าย", r == [("ระบบ A0", 1), ("ระบบ B0", 3)] and "ติดป้ายที่ทอง −25%" in line(x, "ระบบ B0"))
    if 4 in parts:
        # 7. section 13.4
        y = dict(n=900, days=1500, se=1., worth=dict(years_=6.)); q = [round(ahead(dict(y, net=v * 3.984))[0], 2) for v in (.5, .7, .78)]; ok(f"จำนวนปีข้อสอบ {q}", np.allclose(q, [9.34, 4.76, 3.84], atol=.02)); ok("โอกาสผ่านในหกปี: กำไร 1.645 เท่าของความคลาด = 50% · 2.485 เท่า = 80%", np.allclose([ahead(dict(y, net=v))[1] for v in (1.645, 2.485)], [.5, .8], atol=1e-3)); ok("ปีที่มีสามปี ข้อสอบหกปีแม่นขึ้น", abs(ahead(dict(y, net=1.645 / 2 ** .5, worth=dict(years_=3.)))[1] - .5) < 1e-3)
        r, x = run({"S": (rec(real="บอกไม่ได้"), trades(600, .01)), "B": (rec(real="บอกไม่ได้"), trades(20, .4)), "A": (rec(real="บอกไม่ได้"), trades(600, -.01))}); ok("ไม่มีตัวที่เลือกได้: งานหลักข้อ 5 มีจำนวนปี และ 7, 8 ตาม", r == [] and main_(x) == ["5"] and "ปีเพื่อโอกาสยืนยัน 80%" in x and "ไม่เปิดข้อสอบ" in x and [y.split("งานเสริม ข้อ ")[1].split(":")[0] for y in x.splitlines() if "- งานเสริม" in y] == ["7", "8"]); ok("มีกำไรแต่หายจากรายชื่อต้องหยุด", "หายจากรายชื่อ" in stops(follow, NS(S={"S": dict(real=REAL)}, at={BASE: {}}, why={}, T={BASE: []}), [], []))
        import apart; kinds = ("0", "0s", "4", "5", "6", "7n", "7f", "7h", "8", "10"); Z = apart.Pool(5).map(sweep, [(3, k) for k in kinds]) if loud else [sweep((2, None))]; n, wrong, hit_ = sum(z[0] for z in Z), [x for z in Z for x in z[1]], set().union(*(z[2] for z in Z))
        ok("ทุกงานที่ไปถึงข้อสอบต้องคิด spread ของ tick แรก ก่อนวินเลือก และเทียบ EA ก่อนสอบ", all("spread ของ tick แรก" in t and t.index("spread ของ tick แรก") < t.index("ตารางแหล่งข้อมูล") < t.index("วินเลือกหนึ่งตัว") < t.index("วัดเวลาและ RAM") < t.index("ปิดแหล่งที่ขาด") < t.index("เขียน EA") < t.index("Exness") < t.index("ข้อสอบปี") for t in (*WORK.values(), CAUSE["far"]) if "สอบตัวนี้" in t or "ข้อสอบปี" in t or "ยกเว้น" in t) and [r for r, t in WORK.items() if "ข้อสอบปี" in t] == [1, 2, 4] and "1:200" in TWICE)
        ok(f"งานหลังเปิดทอง {n:,} ผล: งานหลักหนึ่งข้อพอดี ทุกข้อไปถึงได้ ระบบที่ไม่มีกำไรมีงานครบ {wrong[:1]}", not wrong and {r for r, _ in hit_} == set(WORK) and (9, True) not in hit_ and {r for r, m in hit_ if m} == set(WORK) - {9})
    print(f"SELFTEST part {parts}", "FAIL" if bad else "PASS") if loud else None; return 1 if bad else 0


HELD = "จำนวนไม้จากแถวในตาราง §13.3 ไม่นับช่องที่ยืดหรือสลับไม้ (ไฟล์ไม่เก็บ) ส่วนจำนวนครั้งของป้ายที่โค้ดติดเองนับแล้ว"                    # printed for S and S0 whatever the count is (Y6-05)
WRONG = [("ตัวที่เลือกไม่ได้เงียบ", 'else f" · {HELD}" if x.startswith((', 'else "" if x.startswith(('), ("เงียบเรื่องช่องที่ยืดไม้เมื่อนับได้ 0", '[HELD] if not r and k[0] == "S" else []', '[HELD] if not r and k[0] == "S" and self.chosen[k] else []'), ("ตัวมีป้าย ข และโอกาสไม่ผ่านได้กลุ่ม 3", "group=4 if x[\"chance\"] == NO else 3 if", "group=3 if x[\"real\"] == SAME else 4 if x[\"chance\"] == NO else 3 if"), ("ราคาอื่นไม่ผ่านย้ายไปกลุ่ม 4", "group=4 if x[\"chance\"] == NO", "group=4 if NO in [x[\"chance\"], *((v or {}).get(\"chance\") for v in z.values())]"), ("ยังได้ถึงเป้าครบ", "return dict(f, full=False,", "return dict(f, full=f[\"pick\"] and not f[\"lack\"],"),
         ("ล้างเหตุอื่นของราคาเดียวกัน", "else ease(v) for n, v in others.items()}", "else good_ if v and v.get(\"chance\") == NO and (good_ := dict(ease(v), each=1., late=1.)) else ease(v) for n, v in others.items()}"), ("ดันด้วย $15 เมื่อวินให้ค่าอื่น", "worth.COST if worth.WIN_COST is None else worth.WIN_COST", "worth.COST"), ("ดันแค่ท้ายกลุ่ม", "(poor(y[5]), y[5][\"_\"][\"group\"],", "(y[5][\"_\"][\"group\"], poor(y[5]),"), ("ดันตัวที่ยังไม่รู้ว่าคุ้ม", "worth.WIN_COST) == worth.NOTPAY", "worth.WIN_COST) != worth.PAYS"),
         ("thin ใส่ค่าเครื่อง", "with rent(None), rules(Marks(out, args[0], times)):", "with rent(15.), rules(Marks(out, args[0], times)):"), ("margin ที่ +25% ใช้ราคาฐาน", "t[\"worst\"] + t[\"price\"] / lev * t[\"lot\"]", "t[\"worst\"] + G.BASE / lev * t[\"lot\"]"), ("เปลี่ยนเลข 1:2000", "for lev in (worth.LEV, 200)}", "for lev in (worth.LEV, 400)}"), ("margin ไม้ซ้อนนับครั้งเดียว", "lambda t: worth.stamp(t[\"exit\"]), lambda t: t[\"pnl\"])", "lambda t: worth.stamp(t[\"entry\"]) + .5, lambda t: t[\"pnl\"])"), ("ป้ายข้ามบอกราคาผิด", "[worth.spot(n) for n, v in ((BASE, r), *O.items()) if v and v.get(\"skip\") == NO]", "[worth.spot(BASE) for n, v in ((BASE, r), *O.items()) if v and v.get(\"skip\") == NO]"),
         ("แถว 235 ย้ายกลุ่ม", "tally(lambda x: x[6] in CHOSEN)", "tally(lambda x: x[6] in CHOSEN or x[6] == 235)"), ("แถวหายจากตาราง 13.3", " 48: 4,", ""), ("แถว 35 เลือกได้", "SHUT = (67, 33, 35, 36)", "SHUT = (67, 33, 36)"), ("แถว 61 กันทั้งสองฝั่ง", "bool(ASIA(name)) and way == \"สวน\"", "bool(ASIA(name))"), ("ตารางโอกาสยังต้องผ่านข้อโอกาส", "return YES if v[1] == YES else", "return YES if v[1] == v[2] == YES else"), ("ไม่ยืนยันใช้ต้นทุน $0.39", "else NO if low == NO else UNK", "else NO if v[1] == NO else UNK"), ("นับโอกาสที่เข้าแล้วเป็นการข้าม", "part(c['entered'], c['n'])", "part(c['n'] - c['entered'], c['n'])"), ("ใช้จำนวนโอกาสของราคาฐาน", "open(self.kept(n, name, \"opps\")", "open(self.kept(BASE, name, \"opps\")"),
         ("ไม่คืน confirm เมื่อล้ม", "finally: worth.final, G.verdict, G.candidates, G.confirm, worth.first_line = final, verdict, candidates, confirm, first", "finally: worth.final, G.verdict, G.candidates, worth.first_line = final, verdict, candidates, first"), ("แถว 9 บังแถว 10", "if r != 9), None)", "), None)"), ("จำนวนปีผิด", "return y * ((1.645 + .84)", "return 6.3 * ((1.645 + .84)"), ("โอกาสผ่านไม่ปรับจำนวนปี", "math.sqrt(y / 6)) - 1.645", "1) - 1.645"), ("ไม่ตัดไม้ของช่องเลือกหลังเห็นผล", "if y[6] not in CHOSEN], t)", "], t)"), ("ป้ายโปรแกรมเดียวหายเมื่อเลือกไม่ได้", "no[:] = [x + (f\" · {ONE}\" if", "no[:] = [x + (\"\" if"), ("ทุนเคยขาดแต่ให้ข้อ 1", "if picks[0][\"short\"] else", "if False else"), ("ไม่ขอค่าเครื่อง", "[(0, WORK[0])] * (worth.WIN_COST is None and poor(picks[0]))", "[]"), ("ตัดชื่อที่จุดแรก", "if x[:m.start()] in known]", "][:1]"), ("ตกที่ราคาอื่นแต่บอกว่าขาดผล", "fell=self.fell(name))", "fell={})"), ("พิมพ์ $15 เมื่อวินให้ค่าอื่น", "first(x, others, worth.WIN_COST if cost is None else cost)", "first(x, others, cost)"), ("chance ไม่ดูไฟล์ที่ตรวจ", "j = G.started(out); reviewed(j); reps =", "j = G.started(out); reps ="), ("thin ไม่ดูไฟล์ที่ตรวจ", "run29.limit_memory(G.GB); j = G.started(out); reviewed(j)", "run29.limit_memory(G.GB); j = G.started(out)"), ("ปีแรก 2015 ทุกสูตร", "datetime(2021 - int(r[\"years\"]) if r else 2015", "datetime(2015"), ("แถวใหม่ไม่มีเหตุ", " 332)          #", ")          #"), ("กลุ่มไม่ถูกเรียง", "y[5][\"_\"][\"group\"], not worth.final", "0, not worth.final"), ("ไม่พิมพ์ป้ายเฉียดเส้น", "run29.PRIOR[r[\"pool\"]]) if r else ())", "run29.PRIOR[r[\"pool\"]]) if False else ())"), ("ไม่พิมพ์กำไรต่อไม้", " · {marks.slack(y[0])} · ", " · ")]


def wrong(k):
    """the quick test on this file with one change → True when the test catches it"""
    name, a, b = WRONG[k] if k >= 0 else ("ไฟล์ที่ไม่ได้แก้ต้องผ่าน", "def wrong", "def wrong"); cut = (src := open(os.path.abspath(__file__), encoding="utf-8").read()).index("\nWRONG = ["); head = src[:cut]
    if k >= 0 and head.count(a) != 1: return f"{name}: ข้อความที่จะเปลี่ยนพบ {head.count(a)} ครั้ง"
    n = dict(__name__="wrong", __file__=os.path.abspath(__file__)); exec(compile(head.replace(a, b), "wrong", "exec"), n)
    why_ = "ตก"
    try:
        with contextlib.redirect_stdout(io.StringIO()): r = n["selftest"]((1, 4, 2, 3), False)
    except (Exception, SystemExit) as e: r, why_ = 1, repr(e)                                          # a stop is a catch as well
    return (f"{name}: {why_}" if r else "") if k < 0 else "" if r else f"{name}: ไม่ถูกจับ"


def main(a):
    if a[:1] == ["--selftest"]: mine = G.ours(); G.ours = lambda: mine                  # the code does not change during the test; read once
    if a[:1] == ["--selftest"] and a[1:] != ["wrong"]: return selftest(tuple(map(int, a[1:])) or (1, 2, 3, 4))
    if a == ["--selftest", "wrong"]: import apart; w = [x for x in apart.Pool(int(os.environ.get("PROCS", 6))).map(wrong, range(-1, len(WRONG))) if x]; print("\n".join(w), f"โค้ดผิดโดยตั้งใจ {len(WRONG)} แบบ ถูกจับ {len(WRONG) - len([x for x in w if not x.startswith('ไฟล์ที่ไม่ได้แก้')])}", "FAIL" if w else "PASS"); return 1 if w else 0
    if a == ["table"]: return show()
    if a[:1] == ["list"] and len(a) in (3, 4): listing(a[1], a[2], float(a[3]) if a[3:] else None); return 0
    if a[:1] == ["thin"] and len(a) == 9: return thin(a[1:6], a[6], int(a[7]), a[8])
    if a[:1] == ["chance"] and len(a) in (3, 4): return chance(a[1], a[2], float(a[3]) if a[3:] else None)
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
