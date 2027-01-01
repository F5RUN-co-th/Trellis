"""The list Win chooses from, by the rules of r29_worth_plan.md section 12 (fixed before gold is opened). It replaces the list of report.md, of cost_note.py and of `ga1_open.py chance`.
usage: pick_note.py list <folder of the opening> <M1 folder> [dollars per month]      the list, or why there is none
       pick_note.py thin <5 data paths> <folder of the opening> <round 1-5> <model bars 2003-2010>
       pick_note.py chance <folder of the opening> <M1 folder>
       pick_note.py --selftest
Changes no frozen file. Three functions of the frozen code are wrapped in memory: ga1_open.verdict (the only place that knows the name) writes the labels into the record,
worth.final reads them, ga1_open.candidates sorts by group. Groups: 1 no label, 2 only "trades inside opportunities not known yet", 3 the question came from gold of 2012-2020.
Must run from the clone of the opening day (ga1_open.started stops otherwise). On real gold it also stops when a file used after the opening differs from Plan/reviews/GA-1.json."""
import collections, contextlib, csv, io, itertools, json, os, sys, tempfile
from types import SimpleNamespace as NS
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, ".."); sys.path[:0] = [os.path.join(R, "r29"), os.path.join(R, "..", "..", "Scripts")]
import ga1_open as G, run29, worth
YES, NO, UNK = G.G5.YES, G.G5.NO, G.G5.UNK; REAL, SAME, FEW = worth.REAL, run29.SAME, worth.FEW
FORTY = {45: 16, 48: 4, 50: 4, 51: 1, 54: 1, 61: 8, 63: 2, 81: 2, 197: 1, 279: 1}                              # cells that should carry the label "same" and do not (section 12.2)
DOCS = ["r29_worth_plan.md", "r29_math.md", "r29_before_open.md", "r29_plan.md", "r30_stronger_plan.md", "r31_exam_order.md", *("r29_second/" + x for x in ("pick_note.py", "versus_row.py", "row_answers.py", "verdict_cmp.py", "judge_s.py", "row33_note.py", "open_day.sh", "blind.py", "real_in.py", "blind_s.py", "years_blind.py"))]
ASKED, DIM, NEVER = "คำถามมาจากทองปี 2012–2020 ผลนี้ไม่ใช่หลักฐานอิสระ", "ยังไม่รู้ว่าไม้ในโอกาสมีกำไรไหม", "ไม่มีไม้ในโอกาสเลย"
GROUP = "กลุ่ม 1 = กำไรไม่ได้พึ่งสูตรที่คำถามมาจากปีเดียวกัน · กลุ่ม 2 = เหมือนกลุ่ม 1 แต่ยังไม่รู้เรื่องไม้ในโอกาส · กลุ่ม 3 = คำถามมาจากปีเดียวกัน"
part = lambda a, b: f"{a:,} จาก {b:,}" + (f" = {a / b:.2%}" if b else "")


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


class Marks:
    """what the labels need, read once from the saved tables"""
    def __init__(self, out, m1, times=minutes):
        self.T = {n: G.table_of(G.home(out, n)) for n, _ in G.PRICES if G.home(out, n)}
        if len(self.T) != len(G.PRICES): raise SystemExit("STOP ตารางหลักยังไม่ครบสามราคา ใช้ redo ก่อน")
        home = G.home(out, "ฐาน"); self.S = json.load(open(os.path.join(home, "systems.json"), encoding="utf-8"))["systems"]; got = collections.Counter(row for row, _ in {(int(r["row"]), r["id"]) for r in self.T["ฐาน"]} if row in FORTY)
        if dict(got) != FORTY: raise SystemExit(f"STOP ช่องที่ควรติดป้ายนับได้ {dict(got)} ต้องเป็น {FORTY}")
        self.at = {n: {f"สูตรเดี่ยว {r['name']} {r['way']}": r for r in x} for n, x in self.T.items()}; L = collections.defaultdict(list)
        for r in csv.DictReader(open(os.path.join(home, "trades.csv"), encoding="utf-8-sig")): L[r["ระบบ"]].append((int(r["นาทีเข้า"]), int(r["นาทีออก"]), int(r["ฝั่ง"]), float(r["ก่อนต้นทุน"]), float(r["สุทธิ 0.39"]), float(r["สุทธิ 0.28"]), int(r["ช่อง"].split(" ")[0]) in FORTY))
        self.forty, self.left = {k: sum(x[6] for x in L[k]) for k in self.S}, {}; t = None
        for k, x in self.S.items():
            if len(L[k]) != (x.get("n") or 0): raise SystemExit(f"STOP ระบบ {k}: trades.csv มี {len(L[k])} ไม้ แต่ systems.json บอก {x.get('n')}")
            if not self.forty[k]: continue
            t = times(m1) if t is None else t; all_, said = bound(L[k], t), x.get("lo39"); said = -np.inf if said is None else said
            if not (all_ == said or abs(all_ - said) <= 1e-9 * max(1, abs(said))): raise SystemExit(f"STOP ระบบ {k}: คิดขอบล่างซ้ำได้ {all_} แต่บันทึกไว้ {said} (แท่งหรือไม้ไม่ใช่ชุดเดียวกัน)")
            self.left[k] = bound([y for y in L[k] if not y[6]], t)
        self.home = home

    def hits(self, name):
        """(opportunities entered, all opportunities), or None when no file was kept"""
        r = self.at["ฐาน"].get(name); p = os.path.join(self.home, "keep", f"{r['id']}_{r['way']}_39" if r else name.split(" ")[1] + "_39", "opps.csv")
        if not os.path.exists(p): return None
        z = [x["why"] == "" for x in csv.DictReader(open(p, encoding="utf-8"))]; return sum(z), len(z)

    def of(self, name, x, z):
        """the labels of one candidate, as a dict put into its record"""
        r = self.at["ฐาน"].get(name); k = None if r else name.split(" ")[1]; forty = (x["n"] if int(r["row"]) in FORTY else 0) if r else self.forty[k]; left = -np.inf if r else self.left.get(k, -np.inf); far = [worth.spot(n) for n, v in z.items() if v and v.get("real") == SAME]; why = []
        if x["real"] == SAME: why.append("ทั้งสูตร" if r else f"ช่องเหล่านี้เปิด ยืด หรือสลับไม้ {self.S[k].get('same') or 0:,} ครั้ง · ทั้งระบบมี {x['n']:,} ไม้" if k[0] == "S" else "ไม้จากช่องเหล่านี้ " + part(self.S[k].get("same") or 0, x["n"]))
        if x["real"] == REAL and forty: why.append("ทั้งสูตร" if r else f"ไม้จากช่องเหล่านี้ {part(forty, x['n'])} · ตัดออกแล้วขอบล่าง " + (f"${left:+.2f} " if np.isfinite(left) else "คิดไม่ได้ ") + ("ยังมีกำไร" if left > 0 else "ไม่เหลือกำไรที่พิสูจน์ได้") + (" · ไม่ได้นับช่องที่ยืดหรือสลับไม้" if k[0] == "S" else ""))
        if far and x["real"] == REAL: why.append("ติดป้ายที่" + " และ ".join(far))
        dim = x["chance"] == UNK; hit = self.hits(name) if dim else None
        return dict(asked=ASKED + " (" + " · ".join(why) + ")" if why else "", dim=DIM + (f" (เข้า {part(*hit)} โอกาส)" if hit else "") if not hit or hit[0] else NEVER, group=3 if x["real"] == SAME or far or forty and not left > 0 else 2 if dim else 1, table={n: self.at[n][name]["real"] for n in self.at if name in self.at[n]})


@contextlib.contextmanager
def rules(marks):
    """the three wrapped functions; everything is put back at the end"""
    final, verdict, candidates = worth.final, G.verdict, G.candidates
    def wider(r, others=None, cost=None):
        m, won = r.get("_") or {}, r["real"] in (REAL, SAME); same = r["real"] == SAME; asked = won and (same or bool(m.get("asked")) or any(v and v.get("real") == SAME for v in (others or {}).values())); dim = won and r["chance"] == UNK
        if not (asked or dim): return final(r, others, cost)
        gone = [n for n, v in (others or {}).items() if same and v is not None and "real" not in v and (v.get("days") or 0) >= FEW]                # the frozen code keeps no record there for a labelled formula (MB-351)
        z = None if others is None else {n: None if n in gone else dict(v, real=REAL) if v and v.get("real") == SAME else v for n, v in others.items()}; f = final(dict(r, real=REAL, chance=YES if dim else r["chance"]), z, cost); lost = {f"ที่ราคา{worth.spot(n)} {worth.NONE}": f"ยังขาดผลที่ราคา{worth.spot(n)} ยังเลือกไม่ได้ (คำตอบในตาราง: {m.get('table', {}).get(n, 'ไม่มี')} · ไม่มีผลเข้าช้า)" for n in gone}
        lack = ([m.get("asked") or ASKED] if asked else []) + ([m.get("dim") or DIM] if dim else []) + [lost.get(x, x) for x in f["lack"]]
        return dict(f, full=False, lack=lack, said=("" if others is not None else worth.ALONE) + ("ขาด: " if others is None else "วินเลือกได้ แต่ยังขาด: " if f["pick"] else "ยังเลือกไม่ได้: ") + " · ".join(lack))
    def named(name, x, z): x["_"] = marks.of(name, x, z); return verdict(name, x, z)
    def grouped(out, no=None): return sorted(candidates(out, no), key=lambda y: y[5]["_"]["group"])
    worth.final, G.verdict, G.candidates = wider, named, grouped
    try: yield
    finally: worth.final, G.verdict, G.candidates = final, verdict, candidates


def reviewed(j, root=None):
    """on real gold: every file used after the opening is the one that was reviewed"""
    if j["fake"] is not None: return
    import review_gate; root = root or G.ROOT; p = os.path.join(root, "Plan", "reviews", "GA-1.json")
    if not os.path.exists(p): raise SystemExit("STOP ไม่มี Plan/reviews/GA-1.json")
    last = review_gate.rounds(json.load(open(p, encoding="utf-8")))[-1]; F = {**(last.get("files") or {}), **{f: c.get("sha") if isinstance(c, dict) else None for f, c in (last.get("changed") or {}).items()}}; bad = [x for x in ("Research/need_accuracy/" + y for y in DOCS) if F.get(x) is None or not os.path.exists(os.path.join(root, x)) or review_gate.sha(os.path.join(root, x)) != F[x]]
    if bad: raise SystemExit(f"STOP ไฟล์ที่ใช้หลังเปิดไม่อยู่ในรายการที่ตรวจ หรือเปลี่ยนหลังตรวจ: {bad}")


def nothing(marks):
    """no candidate: what was close, and how many years of a new exam would prove it (80%), against the six there are"""
    L = ["ไม่มีตัวที่เลือกได้ = ค่าตั้งต้นไม่เปิดข้อสอบ วินสั่งเปิดยกเว้นได้ ใช้สิทธิ์ครั้งเดียวเหมือนกันและต้องจดก่อนเปิด"]
    for k in G.ordered(marks.S):
        x = marks.S[k]
        if not str(x.get("real")).startswith(worth.UNSURE) or not x.get("n") or not x["net"] > 0: continue
        few = x["days"] < FEW; sure = not few and x["net"] - run29.crit("S", len(run29.SYSTEMS), x["days"] - 1) * x["se"] > 0
        L.append(f"- ระบบ {k}: กำไรเฉลี่ย ${x['net']:+.2f} ต่อไม้ที่ต้นทุน $0.39 ยังบอกไม่ได้ · " + (f"มีไม้น้อยกว่า {FEW} วัน" if few else "กำไรหายเมื่อเข้าช้า 1 นาที หรือไม่นับชั่วโมงแรกของสัปดาห์" if sure else f"ความแม่นไม่พอ · ต้องใช้ข้อสอบ {x['worth']['years_'] * ((1.645 + .84) * x['se'] / x['net']) ** 2:.1f} ปีเพื่อโอกาสยืนยัน 80% (มีหกปี · กำไรที่วัดได้มักสูงเกินจริง จำนวนปีจริงจึงมักมากกว่า)"))
    dim = [r for r in marks.T["ฐาน"] if r["real"].startswith(worth.UNSURE)]; return L + [f"- สูตรเดี่ยวที่ยังบอกไม่ได้และเฉลี่ยเป็นบวก {sum(r['net'] not in ('', 'nan') and float(r['net']) > 0 for r in dim)} จาก {len(dim)} บรรทัด (ทั้งตาราง {len(marks.T['ฐาน'])})"]


def listing(out, m1, cost=None, times=minutes):
    """prints the list and returns [(name, group)]"""
    if cost is not None and not (cost > 0 and worth.WIN_COST is None): raise SystemExit("STOP ค่าเครื่องต้องมากกว่าศูนย์ และโค้ดที่ตรึงต้องไม่มีค่าเครื่องอยู่ก่อน")
    j = G.started(out); reviewed(j); marks, no = Marks(out, m1, times), []; worth.WIN_COST = cost
    try:
        with rules(marks): L = G.candidates(out, no); text = [f"{i}. (กลุ่ม {y[5]['_']['group']}) {y[0]}: {worth.first_line(y[5], y[7], cost)}{y[6]}" for i, y in enumerate(L, 1)]
    finally: worth.WIN_COST = None
    head = [f"รายชื่อที่วินเลือกได้ {len(L)} ตัว · ค่าตั้งต้นคือตัวแรก · ค่าเครื่อง " + (f"${cost:g} ต่อเดือน (ใช้ลำดับนี้แทนลำดับในตาราง chance ซึ่งไม่รู้ค่าเครื่อง)" if cost else "ยังไม่ได้ใช้ตัดสิน"), *([GROUP] if L else [])] + text + ([] if L else nothing(marks)) + (["ตัวที่มีกำไรแต่เลือกไม่ได้ และเหตุ:", *(f"- {x}" for x in no)] if no else [])
    print("\n".join(f"[{j['field']}] {x}" for x in head)); return [(y[0], y[5]["_"]["group"]) for y in L]


def thin(args, out, k, target, times=minutes):
    """one round of thin bars for the same list; the list is written beside the round"""
    run29.limit_memory(G.GB); j = G.started(out); reviewed(j)
    with rules(Marks(out, args[0], times)):
        names = [y[0] for y in G.candidates(out)]; d = os.path.join(out, f"thin_{k}_{len([x for x in os.listdir(out) if x.startswith(f'thin_{k}_')]) + 1:02d}"); json.dump(names, open(os.path.join(out, f"pick_{os.path.basename(d)}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); r = G.thin(args, out, k, target)
    if r == 0 and G.rounds(out).get(k) != d: raise SystemExit(f"STOP รอบ {k} ไม่ได้อยู่ที่ {d}")
    return r


def chance(out, m1, times=minutes):
    j = G.started(out); reviewed(j); marks = Marks(out, m1, times)
    with rules(marks):
        names = {y[0] for y in G.candidates(out)}
        for k, d in G.rounds(out).items():
            p = os.path.join(out, f"pick_{os.path.basename(d)}.json"); had = set(json.load(open(p, encoding="utf-8"))) if os.path.exists(p) else set()
            if names - had: raise SystemExit(f"STOP รอบ {k} ไม่ได้เก็บไม้ของ {sorted(names - had)}")
        r = G.chances(out, int(os.environ.get("GA1_REPS", 0)))
    if not names: print("\n".join(nothing(marks)))
    return r


def selftest():
    """the expected answers below are written from section 12.2, not taken from the code"""
    z = np.zeros(0); base = worth.assess([], z, z, z, ([], []), ([], []), REAL, 1., 2., YES, None, G.G5.datetime(2015, 1, 1), G.G5.datetime(2021, 1, 1), more=False); bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n, flush=True), bad.extend([] if c else [n]))
    good = dict(base, n=7000, days=1500, each=.4, late=.4, skip=YES, real=REAL, chance=YES, short=0, broke=0, starts=72, group={}, steady=worth.STEADY, untagged=0, cost=.39, gold=G.BASE, income=[300., 400., 500.], years_=6.); rec = lambda **k: dict(good, **k); low, high = "ต่ำ25", "สูง25"; plain = NS(of=lambda *a: {}); old = worth.final
    def stops(f, *a):
        try: f(*a); return ""
        except SystemExit as e: return str(e) or "STOP"
    far = {"มีกำไร": good, "ไม่มีกำไร": rec(real="ไม่มีกำไรทิศนี้"), "บอกไม่ได้": rec(real="บอกไม่ได้"), "ไม้น้อย": dict(n=40, days=20), "เฉลี่ยลบ": rec(each=-.1), "ช้าลบ": rec(late=-.1), "ไม่มีผล": None, "โอกาสไม่ผ่าน": rec(chance=NO), "โอกาสไม่รู้": rec(chance=UNK), "ข้ามกำไร": rec(skip=NO)}; can = {"มีกำไร", "บอกไม่ได้", "โอกาสไม่รู้", "same"}
    with rules(plain):
        n = d = 0
        for real, ch, sk, far_, cost, more in itertools.product((REAL, "บอกไม่ได้", "ไม่มีกำไร"), (YES, NO), (YES, NO, UNK, worth.UNSEEN), (None, *far), (None, 10., 200.), ({}, dict(short=3), dict(steady=worth.MIDDLE), dict(n=0))):
            x = rec(real=real, chance=ch, skip=sk, **more); o = None if far_ is None else {low: far[far_], high: good}; n += 1; d += worth.final(x, o, cost) != old(x, o, cost)
        ok(f"ไม่มีป้าย: เท่าโค้ดเดิมทุกช่อง {n} กรณี", d == 0); ok("กำไรยังไม่รู้และโอกาสยังไม่รู้: ส่งต่อไม่แตะ", worth.final(rec(real="บอกไม่ได้", chance=UNK), {low: good, high: good}) == old(rec(real="บอกไม่ได้", chance=UNK), {low: good, high: good}))
        def table(fin):
            out = []
            for name, x in {**far, "same": rec(real=SAME)}.items():
                for tag, r in (("same", rec(real=SAME)), ("โอกาส", rec(chance=UNK)), ("สองป้าย", rec(real=SAME, chance=UNK))):
                    f = fin(r, {low: x, high: good}); t = f["said"]; want = name in can
                    if f["pick"] != want or f["full"] or "ถึงเป้าครบ" in t or (ASKED in t) != (tag != "โอกาส" or name == "same") or (DIM in t) != (tag != "same") or t.startswith("วินเลือกได้") != want or t.startswith("ยังเลือกไม่ได้") == want or not want and "−25%" not in t: out.append((name, tag, f["pick"], t))
            return out
        b = table(worth.final); ok(f"ราคาอื่น 11 คำตอบ × ป้าย 3 แบบ {b[:2]}", not b)
        ok("ฐานไม่ติดป้าย ราคาอื่นติด = เลือกได้ ไม่ครบ มีป้าย", (f := worth.final(good, {low: rec(real=SAME), high: good}))["pick"] and not f["full"] and ASKED in f["said"]); ok("ไม้ในโอกาสไม่ผ่าน ยังกันแม้ติดป้าย", not worth.final(rec(real=SAME, chance=NO), {low: good, high: good})["pick"]); ok("ติดป้ายและเข้าช้าว่าง ต้องหยุด", "late" in stops(worth.final, rec(real=SAME, late=None), {low: good, high: good}))
        f = worth.final(rec(real=SAME), {low: dict(n=900, days=400), high: good}); ok("ติดป้ายแต่ไม่มีบันทึกที่ −25% = บอกว่าขาด ไม่หยุด", not f["pick"] and "ยังขาดผลที่ราคาทอง −25%" in f["said"] and worth.label(f["flip"]).endswith("ครบสามราคา**")); ok("ไม่ติดป้ายและขาดบันทึก ยังหยุด", bool(stops(worth.final, good, {low: dict(n=900, days=400), high: good})))
        f = worth.final(rec(real=SAME, short=3), {low: good, high: good}, 200.); ok("ค่าเครื่องกันตัวติดป้าย และเหตุอื่นยังอยู่", not f["pick"] and "ไม่คุ้มที่ค่าเครื่องจริง" in f["said"] and "เคยไม่พอ 3" in f["said"]); ok("ดูราคาเดียว: ไม่มีคำตัดสิน", (t := worth.final(rec(real=SAME))["said"]).startswith(worth.ALONE) and "เลือก" not in t.replace(worth.ALONE, ""))
        ok("โค้ดผิด: ตัดเหตุกำไรทิ้งโดยไม่ดูราคาอื่น", bool(table(lambda r, o, c=None: dict(worth.final(r, {low: good, high: good}), full=False)))); ok("โค้ดผิด: แปลงเฉพาะราคาฐาน", bool(table(lambda r, o, c=None: old(dict(r, real=REAL, chance=YES), o)))); ok("โค้ดผิด: ปล่อยให้ได้คำว่าถึงเป้าครบ", bool(table(lambda r, o, c=None: old(dict(r, real=REAL, chance=YES), {n: v and dict(v, real=REAL) if v and v.get("real") == SAME else v for n, v in o.items()}))))
    ok("คืนฟังก์ชันเดิมเมื่อจบ", worth.final is old)
    t = np.concatenate([np.arange(8 * 60) + 1440 * (16436 + 7 * w + d) + 480 for w in range(60) for d in range(5)]); ALL = [(row, i) for row, m in FORTY.items() for i in range(m)]; cols = ["ที่มา", *G.COLS, "late1", "late2", "sec5", "goal", "worth"]; clock = lambda m1: t; g = np.random.default_rng(4)
    def trades(n, mean, forty=0, gain=0.):
        """n trades, one entry an hour; the last `forty` come from row 45 and carry `gain` each"""
        at = t[30::60][np.linspace(0, len(t[30::60]) - 1, n).astype(int)] if n else []; x = g.normal(0, .5, n); x = x - x.mean() + mean + .39 if n else x; return [(int(a), int(a) + 10, 1, v + (gain if i >= n - forty else 0), v + (gain if i >= n - forty else 0) - .39, v + (gain if i >= n - forty else 0) - .28, "45 · ก" if i >= n - forty else "84 · ข") for i, (a, v) in enumerate(zip(at, x))]
    def make(D, S, F=(), far={}, hit={}, says=None):
        """S = {system: (record, trades)} · F = [(row, way, n, record)] · far = {(price, name): record or ''} · hit = {file: (entered, all)}"""
        for n, _ in G.PRICES:
            d = os.path.join(D, n); os.makedirs(os.path.join(d, "keep")); rows = [dict(id=i, row=row, name=f"{row} · ช่อง {k}", way="ตาม", n=0, days=0, years=6, real="บอกไม่ได้ (ไม้น้อยกว่า 30 วัน)") for i, (row, k) in enumerate(ALL)]
            for i, (row, way, m, x) in enumerate(F): x = far.get((n, f"F{i}"), x); own = rows.pop(next(j for j, y in enumerate(rows) if y["row"] == row))["id"] if row in FORTY else 900 + i; rows.append(dict(id=own, row=row, name=f"{row} · สูตร {i}", way=way, n=m, days=1500, years=6, net=.4, lo39=.1, real=x["real"] if x else SAME, worth=json.dumps(x, ensure_ascii=False) if x else ""))
            with open(os.path.join(d, "table.csv"), "w", encoding="utf-8-sig", newline="") as f: w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)
            Z = {}; lines = [("ที่มา", "ระบบ", "นาทีเข้า", "นาทีออก", "ฝั่ง", "ก่อนต้นทุน", "สุทธิ 0.39", "สุทธิ 0.28", "ช่อง")]
            for k in run29.SYSTEMS: x, L = S.get(k, (rec(real="ไม่มีกำไร"), [])); x = far.get((n, k), x); x = dict(x, n=len(L)); lo = bound(L, t); s = run29.score(NS(desk=NS(day=np.array([y[1] for y in L]) // 1440)), [(i, i, *y[2:6]) for i, y in enumerate(L)]) if len(L) > 1 else {}; Z[k] = dict(s, n=len(L), same=len(L) if x["real"] == SAME else 0, net=float(s.get("net", 0)), se=float(s.get("se", 0)), gross=0, low=0, sd=0, days=s.get("days", 0), lo39=lo if np.isfinite(lo) else None, real=x["real"], worth=x, versus=dict(say=says) if k in ("S", "S0") and says else {}); lines += [("x", k, *y) for y in L]
            json.dump(dict(systems=Z, rows=3), open(os.path.join(d, "systems.json"), "w", encoding="utf-8")); csv.writer(f := open(os.path.join(d, "trades.csv"), "w", encoding="utf-8-sig", newline="")).writerows(lines); f.close()
            for k, (a, b) in hit.items(): os.makedirs(p := os.path.join(d, "keep", k)); open(os.path.join(p, "opps.csv"), "w", encoding="utf-8").write("start,end,side,why\n" + "x,x,1,\n" * a + "x,x,1,ถือไม้อื่น\n" * (b - a))
        json.dump(dict(field="ทำเอง", fake=[0, 0], quick=True, state=G.ours()), open(os.path.join(D, "start.json"), "w", encoding="utf-8"))
    def run(*a, cost=None, then=None, **k):
        with tempfile.TemporaryDirectory() as D:
            make(D, *a, **k); f = io.StringIO()
            with contextlib.redirect_stdout(f): r = listing(D, "", cost, clock)
            return (r, f.getvalue()) if then is None else then(D, r)
    lone = rec(skip=worth.UNSEEN); mid = rec(steady=worth.MIDDLE); Tr = lambda *a: (good, trades(600, *a)); tag = lambda *a: (rec(real=SAME), trades(600, *a)); line = lambda text, name: next(x for x in text.splitlines() if f") {name}:" in x)
    r, x = run({"S": tag(.4), "S0": Tr(.4, 1), "B0": Tr(.4), "A0": Tr(.01, 60, 3.)}, [(84, "ตาม", 900, lone), (45, "ตาม", 9000, lone)]); print("   ", r)
    ok("ลำดับ: S0 ที่ตัดไม้แล้วยังมีกำไร กับ B0 ก่อน แล้วสูตรไม่ติดป้าย แล้ว S, A0, แถว 45", [y[0] for y in r] == ["ระบบ B0", "ระบบ S0", "สูตรเดี่ยว 84 · สูตร 0 ตาม", "ระบบ S", "ระบบ A0", "สูตรเดี่ยว 45 · สูตร 1 ตาม"] and [y[1] for y in r] == [1, 1, 1, 3, 3, 3])
    ok("ป้ายและจำนวน", "1 จาก 600 = 0.17%" in line(x, "ระบบ S0") and "ยังมีกำไร" in line(x, "ระบบ S0") and "60 จาก 600 = 10.00%" in line(x, "ระบบ A0") and "ไม่เหลือกำไร" in line(x, "ระบบ A0") and ASKED not in line(x, "ระบบ B0") and "600 ครั้ง · ทั้งระบบมี 600 ไม้" in line(x, "ระบบ S") and "ทั้งสูตร" in line(x, "สูตรเดี่ยว 45 · สูตร 1 ตาม")); ok("คำว่าถึงเป้าครบมีเฉพาะตัวไม่ติดป้าย", all((worth.FULL in y) == (") ระบบ B0:" in y) for y in x.splitlines() if "] " in y and ". (" in y))
    half = {(low, k): rec(income=[10., 20., 30.]) for k in ("S0", "B0")}; r, x = run({"S0": Tr(.4, 1), "B0": Tr(.4)}, far=half); ok("ครบที่ฐานไม่ครบที่ราคาอื่น: S0 ไม่มีคำว่าถึงเป้าครบ", "ถึงเป้าครบ" not in line(x, "ระบบ S0"))
    r, x = run({"S": (rec(real=SAME, chance=UNK), trades(600, .4)), "B": (rec(chance=UNK), trades(600, .4)), "A": (rec(chance=UNK), trades(600, .4))}, [(84, "ตาม", 900, good)], hit=dict(S_39=(7, 90), B_39=(0, 50), A_39=(12, 40))); ok("สองป้ายพร้อมกัน จำนวนโอกาส และไม่เข้าเลย", [y[1] for y in r] == [1, 2, 2, 3] and "เข้า 7 จาก 90" in line(x, "ระบบ S") and ASKED in line(x, "ระบบ S") and NEVER in line(x, "ระบบ B") and "เข้า 12 จาก 40" in line(x, "ระบบ A"))
    r, x = run({"S": tag(.4), "B": tag(.4)}, says="ไม่ช่วย"); ok("มีแต่ตัวติดป้าย และ S ไม่ช่วย = B ก่อน S", r == [("ระบบ B", 3), ("ระบบ S", 3)]); r, x = run({"S": tag(.4)}, cost=200.); ok("ค่าเครื่องจริงกัน และคืนค่าเดิม", r == [] and "ไม่คุ้มที่ค่าเครื่องจริง" in x and worth.WIN_COST is None)
    r, x = run({}, [(45, "ตาม", 900, rec(real=SAME)), (67, "ตาม", 900, good), (33, "สวน", 900, good)], far={(low, "F0"): ""}); ok("สูตรติดป้ายขาดผลที่ −25% · แถว 67 และ 33 เลือกไม่ได้", r == [] and "ยังขาดผลที่ราคาทอง −25%" in x and x.count("ใช้สิทธิ์ข้อสอบหลักไม่ได้") == 2)
    q = run29.crit("S", 6, 1499); dim = lambda ratio: NS(S={**{k: {} for k in run29.SYSTEMS}, "S": dict(real="บอกไม่ได้", n=9, days=1500, se=1., net=ratio * (3.14 + .84), worth=dict(years_=6.))}, T={"ฐาน": [dict(real="บอกไม่ได้", net="0.1"), dict(real="บอกไม่ได้", net=""), dict(real=REAL, net="1")]}); got = [float(nothing(dim(v))[1].split("ข้อสอบ ")[1].split(" ปี")[0]) for v in (.5, .7)]; ok(f"จำนวนปี {got} ต้องเป็น 9.36 4.77", abs(got[0] - 9.36) < .06 and abs(got[1] - 4.77) < .06); ok("ใกล้เส้นมาก 0.78 ของค่าที่จับได้ = 3.8 ปี", "ข้อสอบ 3.8 ปี" in nothing(dim(.78))[1] and "1 จาก 2 บรรทัด" in nothing(dim(.5))[2])
    y = dim(.5); y.S["S"].update(net=q * 1.01); ok("ขอบล่างรวมเกินศูนย์แต่ยังบอกไม่ได้ = กำไรหายเมื่อเข้าช้า", "กำไรหายเมื่อเข้าช้า" in nothing(y)[1]); y.S["S"].update(days=20); ok("ไม้น้อยกว่า 30 วัน", "น้อยกว่า 30 วัน" in nothing(y)[1]); r, x = run({"S": (rec(real="บอกไม่ได้"), trades(600, .01))}); ok("ไม่มีตัวใดเลย: พิมพ์รายชื่อและจำนวนปี", r == [] and "ปีเพื่อโอกาสยืนยัน 80%" in x and "ไม่เปิดข้อสอบ" in x)
    def both(D, r):
        """thin and chance see the same list in the same order; a round without one of the names stops; result files stay as they were"""
        sha = lambda: {p: G.digest(os.path.join(a, p)) for a, _, fs in os.walk(D) for p in fs if p in ("table.csv", "trades.csv", "systems.json", "start.json")}; before = sha(); seen = []; keep = G.thin, G.chances, run29.limit_memory; run29.limit_memory = lambda *a: None
        def one(args, out, k, target): seen.append([y[0] for y in G.candidates(out)]); d = os.path.join(out, f"thin_{k}_01"); os.mkdir(d); open(os.path.join(d, "thin.json"), "w").write("{}"); return 0
        G.thin, G.chances = one, lambda out, reps: seen.append([y[0] for y in G.candidates(out)]) or 0
        try: thin([""] * 5, D, 1, "", clock); chance(D, "", clock); p = os.path.join(D, "pick_thin_1_01.json"); z = json.load(open(p, encoding="utf-8")); json.dump(z + ["อื่น"], open(p, "w", encoding="utf-8")); chance(D, "", clock); json.dump(z[1:], open(p, "w", encoding="utf-8")); return [seen == [[y[0] for y in r]] * 3, z == [y[0] for y in r], bool(stops(chance, D, "", clock)), before == sha()]
        finally: G.thin, G.chances, run29.limit_memory = keep
    got = run({"S": tag(.4), "B0": Tr(.4)}, [(84, "ตาม", 900, good)], then=both); ok(f"list thin chance รายชื่อเดียวกัน รอบที่ขาดชื่อต้องหยุด ไฟล์ผลไม่เปลี่ยน {got}", all(got))
    sorted_ = G.candidates
    def alone(D, r):
        with rules(Marks(D, "", clock)): G.candidates = sorted_; return [y[0] for y in G.candidates(D)] != [y[0] for y in r]
    ok("โค้ดผิด: ครอบเฉพาะ worth.final ลำดับต่างจากที่ควร", run({"S": tag(.4), "B0": (mid, trades(600, .4))}, then=alone)); k = Marks.__init__
    def uncut(self, *a): k(self, *a); self.left = {n: self.S[n]["lo39"] for n in self.left}
    Marks.__init__ = uncut; r, _ = run({"A0": Tr(.01, 60, 3.)}); Marks.__init__ = k; ok("โค้ดผิด: ไม่ตัดไม้ของช่องที่ควรติดป้าย A0 ไปอยู่ผิดกลุ่ม", r == [("ระบบ A0", 1)] and run({"A0": Tr(.01, 60, 3.)})[0] == [("ระบบ A0", 3)])
    def broken(D, r):
        p = os.path.join(D, "ฐาน", "systems.json"); j = json.load(open(p, encoding="utf-8")); j["systems"]["S0"]["lo39"] += 1e-4; json.dump(j, open(p, "w", encoding="utf-8")); return "คิดขอบล่างซ้ำ" in stops(listing, D, "", None, clock)
    ok("ขอบล่างที่คิดซ้ำไม่ตรงต้องหยุด", run({"S0": Tr(.4, 1)}, then=broken))
    def gold(D, r):
        p = os.path.join(D, "start.json"); j = json.load(open(p, encoding="utf-8")); j["fake"] = None; json.dump(j, open(p, "w", encoding="utf-8")); return "STOP" in stops(listing, D, "", None, clock)
    if not os.path.exists(os.path.join(G.ROOT, "Plan", "reviews", "GA-1.json")): ok("ทองจริงที่ยังไม่มีบันทึกตรวจต้องหยุด", run({"S0": Tr(.4)}, then=gold))
    import review_gate
    with tempfile.TemporaryDirectory() as D:
        F = {}; real_ = dict(fake=None); p = os.path.join(D, "Plan", "reviews", "GA-1.json"); os.makedirs(os.path.dirname(p))
        for x in DOCS: q = os.path.join(D, "Research", "need_accuracy", x); os.makedirs(os.path.dirname(q), exist_ok=True); open(q, "w").write(x); F["Research/need_accuracy/" + x] = review_gate.sha(q)
        put = lambda *R: json.dump(dict(rounds=list(R)), open(p, "w")); first, z = list(F)[0], dict(F); none = stops(reviewed, real_, D); put(dict(files=F)); fine = stops(reviewed, real_, D); z.pop(first); put(dict(files=z)); gone = stops(reviewed, real_, D); put(dict(files=F), dict(files=z, changed={first: dict(sha=F[first])})); again = stops(reviewed, real_, D); open(q, "a").write("เปลี่ยน"); edited = stops(reviewed, real_, D)
        ok("ด่านไฟล์หลังเปิด: ครบ = เดินต่อ ขาด เปลี่ยน หรือไม่มีบันทึก = หยุด", not fine and not again and first in gone and os.path.basename(q) in edited and "ไม่มี Plan" in none)
    r, x = run({"B0": Tr(.4), "A0": Tr(.4)}, far={(low, "B0"): rec(real=SAME)}); ok("ฐานไม่ติดป้ายแต่ราคาอื่นติด อยู่กลุ่ม 3 หลังตัวไม่ติดป้าย", r == [("ระบบ A0", 1), ("ระบบ B0", 3)] and "ติดป้ายที่ทอง −25%" in line(x, "ระบบ B0"))
    r, x = run({"S": Tr(.4, 1), "S0": (rec(chance=UNK), trades(600, .4, 1))}); ok("S ที่มีกำไรจริงและมีไม้ 40 ช่อง = กลุ่ม 1 · S0 แบบเดียวกันที่โอกาสยังไม่รู้ = กลุ่ม 2", r == [("ระบบ S", 1), ("ระบบ S0", 2)] and all(ASKED in line(x, k) for k in ("ระบบ S", "ระบบ S0")) and DIM in line(x, "ระบบ S0"))
    print("SELFTEST", "FAIL" if bad else "PASS"); return 1 if bad else 0


def main(a):
    if a == ["--selftest"]: return selftest()
    if a[:1] == ["list"] and len(a) in (3, 4): listing(a[1], a[2], float(a[3]) if a[3:] else None); return 0
    if a[:1] == ["thin"] and len(a) == 9: return thin(a[1:6], a[6], int(a[7]), a[8])
    if a[:1] == ["chance"] and len(a) == 3: return chance(a[1], a[2])
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
