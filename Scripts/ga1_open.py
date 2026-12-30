#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ga1_open — ใบ GA-1: เปิดผลของทุกข้อค้างกับทองจริงปี 2012–2020 ในครั้งเดียว (สูตร = Research/need_accuracy/r29/defs.py)
usage: ga1_open.py freeze <ข้อมูล 5 ช่อง> <freeze.json>            จด sha ของข้อมูล โค้ด ตาราง และรุ่นไลบรารี · ไม่คำนวณผล
       ga1_open.py fake <ข้อมูล 5 ช่อง> <โฟลเดอร์ผล> <seed> <แรงที่ฝัง> [quick]    ซ้อมทั้งสายด้วยราคาจำลอง ทุกไฟล์ติดป้าย "ราคาจำลอง"
       ga1_open.py power <ข้อมูล 5 ช่อง> <ไฟล์.md>                ก่อนเปิดผล: กำไรเล็กสุดที่จับได้ของทุกแถวบนทองจริง · ไม่พิมพ์กำไรหรือทิศ
       ga1_open.py test <ข้อมูล 5 ช่อง> <โฟลเดอร์ผล>              เปิดทองจริง · เรียกผ่าน review_gate.py run เท่านั้น
หลังเปิดผล (จริงหรือซ้อม อ่านจาก start.json ในโฟลเดอร์ผลเท่านั้น สั่งเองไม่ได้ · โค้ด ข้อมูล หรือตารางไม่ตรงวันเปิด = หยุดก่อนอ่านราคา):
       ga1_open.py redo <ข้อมูล 5 ช่อง> <โฟลเดอร์ผล> <ฐาน|ต่ำ25|สูง25> <ตารางหลัก|ข้อ,ข้อ>    ทำต่อเฉพาะสิ่งที่ล้ม · สิ่งที่มีคำตอบแล้วทำซ้ำไม่ได้ · ไม้และตารางไม่ตรงครั้งเดิม = หยุดโดยไม่เขียนผล
       ga1_open.py thin <ข้อมูล 5 ช่อง> <โฟลเดอร์ผล> <รอบ 1-5> <แท่งต้นแบบ 2003-2010>    ตัดแท่งบางเองตามเลขรอบ แล้วเดินกติกาเดิม
       ga1_open.py chance <โฟลเดอร์ผล>                          โอกาสผ่านขั้นยืนยันสองค่า ให้วินใช้เลือก
       ga1_open.py --selftest | --table | --flow | --path | --together        ตรวจการนับโอกาส | ตารางโอกาสจากไฟล์ไม้ | ไล่ทุกลำดับ เริ่ม ล้ม ทำต่อ ครบ | สูตรและระบบทุกตัวไปถึงตารางให้วินเลือก
ข้อมูล 5 ช่อง = <M1> <data> <fx.npz> <ag.npz> <cot_gold.csv>
test หยุดก่อนอ่านราคาเมื่อข้อมูล ตาราง หรือไลบรารีไม่ตรง freeze.json · คิดที่ราคาทองสามค่า (ฐาน, −25%, +25%) · เขียนผลทุกช่องลงไฟล์ก่อนพิมพ์
คำตอบใช้ราคาฐาน · ที่ −25% และ +25% ใช้กติกาของ r29_worth_plan.md §11.2 (worth.final) · ราคาอื่นเริ่มได้เมื่อราคาฐานมีตารางหลักครบ เพราะต้องรู้ว่าสูตรใดมีกำไรจริงที่ฐาน"""
import ast, contextlib, csv, glob, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R29 = os.path.join(ROOT, "Research", "need_accuracy", "r29"); sys.path[:0] = [R29, os.path.dirname(R29), os.path.join(ROOT, "Scripts")]
import apart, defs, core, learn, maths, market, quick, real, run29, worth
import goal_measure as G5, step5_sim as S5, thin_bars
CARD = "Plan/TRELLIS-010_card_GA1_all_open_rows.md"
FREEZE = "Research/need_accuracy/r29/freeze.json"
NEEDS = (FREEZE, "Research/need_accuracy/r29_plan.md", "Research/need_accuracy/r29_rules.md", "Research/need_accuracy/r29/slip.csv", "Research/need_accuracy/r29/in1_names.txt", "Research/need_accuracy/db1_cost.csv")                                                                                           # ไฟล์ที่ไม่ใช่ .py ซึ่ง review_gate ต้องเห็นในรายการที่ตรวจ
GB = 20                                                                                                      # เพดานหน่วยความจำต่อ process: ซ้อมเต็มขนาดใช้ถึง 13.6 GB ก่อนเดินหกระบบ (ฑ6.360)
PRICES = (("ฐาน", 1.), ("ต่ำ25", .75), ("สูง25", 1.25)); BASE = 4132.477
COLS = ("id", "row", "name", "way", "pool", "signals", "none", "n", "days", "years", "week", "gross", "net", "low", "se", "sd", "crit", "lo39", "hi28", "find", "half", "ruin", "stops", "nostop", "waited", "waited_max", "chance", "vol", "same", "report", "real", "apart")


def digest(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def closure():
    """โค้ดทุกไฟล์ใน repo ที่ใบนี้เรียกได้ รวมที่เรียกข้างในฟังก์ชัน"""
    D, seen, todo = (os.path.join(ROOT, "Scripts"), os.path.dirname(R29), R29), set(), [os.path.abspath(__file__), *glob.glob(os.path.join(R29, "*.py"))]
    while todo:
        p = todo.pop()
        if p in seen: continue
        seen.add(p); names = [m for n in ast.walk(ast.parse(open(p, encoding="utf-8").read())) for m in ([a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and n.module else [])]; todo += [f for m in names for d in D for f in [os.path.join(d, m.split(".")[0] + ".py")] if os.path.exists(f)]
    return sorted(seen)


def ours():
    """→ sha ของโค้ดและตาราง รุ่นไลบรารี และค่าคงที่ (ไม่ต้องใช้ไฟล์ข้อมูล)"""
    import lightgbm, numpy, scipy, talib; T = [*glob.glob(os.path.join(R29, "*.csv")), os.path.join(R29, "in1_names.txt"), os.path.join(R29, "..", "db1_cost.csv")]; plain = lambda p: hashlib.sha256(open(p, "rb").read().replace(b"\r\n", b"\n")).hexdigest()
    return dict(code={os.path.relpath(p, ROOT).replace("\\", "/"): plain(p) for p in closure()}, tables={os.path.basename(p): plain(p) for p in sorted(T)}, libs=dict(python=sys.version.split()[0], numpy=numpy.__version__, scipy=scipy.__version__, lightgbm=lightgbm.__version__, talib=talib.__version__), cells=sum(map(defs.cells, defs.A + defs.B)), price=BASE)


def state(args):
    """→ ours() + sha ของข้อมูลทุกไฟล์ที่ใช้"""
    m1, data, fx, ag, cot = args; D = {f"M1/{y}": digest(os.path.join(m1, f"XAUUSD_M1_{y}.csv")) for y in range(2011, 2021)}; D.update(fx=digest(fx), ag=digest(ag), cot=digest(cot))
    for d, _, fs in os.walk(data): D.update({"data/" + os.path.relpath(os.path.join(d, f), data).replace("\\", "/"): digest(os.path.join(d, f)) for f in fs})
    return dict(data=dict(sorted(D.items())), **ours())


def dollars(x): return "" if x is None or x != x else f"{x:+.2f}"


def parts_of(quick): return [x for x in maths.PARTS if not quick or x not in ("force", "slope", "scale")]


def answers(w, C, rows, G, N, S, field, path, say, parts):
    """คำตอบทีละข้อ · ข้อที่ล้มจดเหตุแล้วทำข้อถัดไป · ท้ายข้อที่จบมีบรรทัด "== จบ <ข้อ>" ให้โปรแกรมแม่เทียบรายชื่อ → รายชื่อข้อที่ล้ม"""
    import resource, traceback; bad = []
    with open(path, "x", encoding="utf-8") as f:
        for p in parts:
            try:
                for _, lines, z in maths.study(w, C, rows, G, N, S["B"][1], [p], system=S["B"][0].get("real", "")): f.write("\n".join([f"[{field}] {x}" for x in lines]) + f"\n== จบ {p}\n\n"); say(f"คำตอบ {p} · {z:.0f} วินาที · หน่วยความจำสูงสุด {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20:.1f} GB")
            except Exception as e: bad.append(p); f.write(f"[{field}] == ล้ม {p}: {type(e).__name__}: {e}\n\n"); say(f"ล้ม {p}\n{traceback.format_exc()}")
            f.flush()
    return bad


def begin(out, args, fake=None, quick=False, st=None):
    """ไฟล์เดียวที่บอกว่าการเปิดครั้งนี้จริงหรือซ้อม ใช้โค้ดและข้อมูลใด · เขียนก่อนอ่านราคา · มีโฟลเดอร์อยู่แล้ว = หยุด"""
    os.makedirs(out); json.dump(dict(field="ทองจริง" if fake is None else f"ราคาจำลอง seed {fake[0]} แรง {fake[1]}", fake=fake, quick=quick, at=time.strftime("%Y-%m-%d %H:%M:%S"), state=st or state(args)), open(os.path.join(out, "start.json"), "x", encoding="utf-8"), ensure_ascii=False, indent=1)


def started(out, args=None):
    """อ่านไฟล์เริ่มงาน · โค้ดและตารางต้องตรงวันเปิดเสมอ · ให้ args = ตรวจข้อมูลด้วย (ทองจริงต้องตรง freeze.json ด้วย)"""
    p = os.path.join(out, "start.json")
    if not os.path.exists(p): raise SystemExit(f"STOP ไม่มี {p}: ไม่รู้ว่าเป็นการเปิดครั้งไหน")
    j = json.load(open(p, encoding="utf-8"))
    if any(j["state"].get(k) != v for k, v in ours().items()): raise SystemExit("STOP โค้ดหรือตารางไม่ตรงวันเปิด")
    if args is not None:
        now, f = state(args), os.path.join(ROOT, FREEZE)
        if now != j["state"] or j["fake"] is None and (not os.path.exists(f) or now != json.load(open(f, encoding="utf-8"))): raise SystemExit("STOP โค้ด ข้อมูล หรือตารางไม่ตรงวันเปิด")
    return j


def folders(out, n): return [os.path.join(out, n), *sorted(glob.glob(os.path.join(glob.escape(out), f"redo_*_{n}")))]


def home(out, n): return next((d for d in folders(out, n) if os.path.exists(os.path.join(d, "systems.json"))), None)                # โฟลเดอร์ที่มีตารางหลักครบของราคานั้น


def compute(args, fake, quick, say, keep, also=()):
    w = real.world(*args, fake=fake)
    with together(os.path.dirname(keep), check=fake is not None and market.PRICE == BASE): return w, *run29.whole(w, () if quick else tuple(learn.RUN), say, keep, also)[:4]


def walkers(old=0):
    """เดินพร้อมกันได้กี่ process ตาม RAM ที่ว่างตอนนี้ · old = งานเทียบที่เดินด้วยโค้ดเดิม ซึ่งเก็บสถานะถือไม้ 1,500 ช่องในหน่วยความจำของตัวเอง (r29_false_find_plan.md §8.12 ข้อ 9)"""
    free = next(int(x.split()[1]) // 1024 for x in open("/proc/meminfo") if x.startswith("MemAvailable")); return int(os.environ.get("GA1_WALKS", 0)) or min(8, max(1, (free - 4200 - 2200 * old) // 2500))


def alike(a, b):
    """ผลของ run29.system สองชุด (ไม้, เหตุ, log) เท่ากันทุกตัวเลขและชนิด · เหตุเป็น dict ที่ผู้ใช้เรียงหรือนับก่อนใช้ จึงไม่เทียบลำดับ"""
    return all(x == y if isinstance(x, dict) else len(x) == len(y) and all(repr(p) == repr(q) for p, q in zip(x, y)) for x, y in zip(a, b))


@contextlib.contextmanager
def together(home, thin=False, check=False):
    """ระหว่างอยู่ใน with run29.whole เดินระบบรวมทุกรอบพร้อมกันหลาย process แล้วรับผลตามลำดับเดิม (r29_false_find_plan.md §8.8–8.9) · ทุกรอบไม่ขึ้นต่อกัน จึงได้ไม้เดิม
    ชุดแรก = C, หกระบบที่เข้าช้า 0 1 2 นาที และ versus (thin ไม่มี versus) · ชุดสอง = หกระบบแบบปิดช่อง · รอบที่ไม่ได้เตรียม หรือเตรียมแล้วไม่ถูกเรียก = หยุด
    ลูกใช้ทางลัดของ quick.py (§8.12) · check = เดิน S และ A0 ซ้ำด้วยโค้ดเดิมที่ไม่มีทางลัดเป็นสองงานแรก แล้วเทียบทุกค่า (เฉพาะการซ้อม · ครอบน้ำหนักทั้งสองชุด การถือต่อและสลับ และทางของ A) · เวลาและหน่วยความจำของทุกรอบอยู่ใน walks.txt"""
    keep = run29.weights, run29.system; W, box, both = [], [None, {}, None, 0], (True, True); names = sorted(run29.SYSTEMS, key=lambda k: "SBA".index(k[0])); note = lambda x: open(os.path.join(home, "walks.txt"), "a", encoding="utf-8").write(f"{time.strftime('%H:%M:%S', time.gmtime())} {x}\n")
    def weights(G, N, H, days, C, clean=False, shut=(), *a, **k): r = keep[0](G, N, H, days, C, clean, shut, *a, **k); W.append((r, bool(clean), bool(shut))); return r
    def start(w, C, fill, swing, over):
        close(True); side = W[box[3]:]; box[3] = len(W); first = len(W) == 2
        if [y[1:] for y in side] != [(False, not first), (True, not first)]: raise RuntimeError(f"ลำดับของน้ำหนักไม่ตรงที่เตรียมไว้ {[y[1:] for y in W]}")
        jobs = [(k[0], k.endswith("0"), z, both) for k in names for z in ((0, 1, 2) if first else (0,))]
        if first: jobs = [("C", c, 0, both) for c in (False, True)] + sorted(jobs + ([] if thin else [("S", c, 0, m) for c in (False, True) for m in ((True, False), (False, True))]), key=lambda y: "SBA".index(y[0]))
        twice = [("S", False, 0, both, "เดิม"), ("A", True, 0, both, "เดิม")] if check and first else []; jobs = twice + jobs; q = box[2] = box[2] or quick.Quick(home, C)
        for c in {c["key"]: c for c in C if c["pool"] == "I" and c["kind"] != "flip" and len(c["dec"]) > 1}.values() if first else (): fill(dict(c, dec=c["dec"][:2], s=c["s"][:2], out=c["out"][:2]))      # ตารางร่วมของ Fill สร้างก่อนแยกลูก ลูกทุกตัวใช้ชุดเดียวกัน
        def walk(j):
            s = time.time(); log = []; old = len(j) > 4; q.on(not old); f = run29.Fill(w) if old else fill; sw, ov = run29.Swing(w), run29.Overlap(w, C, f)      # ค่าที่จำเริ่มว่างทุกงาน: งานเทียบไม่เห็นของที่ทางลัดเก็บ และหน่วยความจำไม่สะสมข้ามงาน
            tr, miss = keep[1](w, C if old else q.C, side[j[1]][0], j[0], f, sw, ov, j[2], log, j[3]); u = q.used()
            if any(u) if old else tr and not (u[0] and u[2]): raise RuntimeError(f"งานเทียบใช้ทางลัด หรืองานปกติไม่ได้ใช้ {j} {u}")
            return tr, miss, log, time.time() - s, apart.private()
        n = walkers(len(twice)); note(f"เริ่ม {len(jobs)} รอบ · {n} process" + (" · สองรอบแรกเดินด้วยโค้ดเดิม" if twice else "")); box[1] = {j: k for k, j in enumerate(jobs)}; box[0] = apart.Walks(jobs, walk, n, run29, home)
    def take(j): tr, miss, lines, z, mb = box[0].get(box[1][j]); note(f"{j[0]}{'0' if j[1] else ''} ช้า {j[2]} {'' if j[3] == both else j[3]}{' ปิดช่อง' if len(W) > 2 else ''}{' โค้ดเดิม' if len(j) > 4 else ''} · {len(tr)} ไม้ · {z:.0f} วินาที · ใช้เอง {mb} MB"); return tr, miss, lines
    def close(good):
        if box[0] is not None: x, box[0] = box[0], None; x.__exit__(None if good else True)
    def system(w, C, x, which, fill, swing, over, delay=0, log=None, moves=both):
        if len(W) != box[3]: start(w, C, fill, swing, over)
        c = [y[0] is x for y in W[-2:]]
        if sum(c) != 1 or (j := (which[0], c[1], delay, tuple(moves))) not in box[1]: raise RuntimeError(f"ระบบที่ไม่ได้เตรียมไว้ {which} ช้า {delay} {moves}")
        tr, miss, lines = r = take(j)
        if (*j, "เดิม") in box[1]:
            if not alike(take((*j, "เดิม")), r): raise RuntimeError(f"ผลของทางลัดไม่ตรงกับโค้ดเดิม {j}")
            note(f"{which} ตรงกับโค้ดเดิมทุกค่า")
        if log is not None: log.extend(lines)
        return tr, miss
    run29.weights, run29.system = weights, system; good = False
    try:
        yield; good = True
        if len(W) != 4 or box[3] != 4: raise RuntimeError(f"เดินไม่ครบสองชุด น้ำหนัก {len(W)}")
    finally:
        run29.weights, run29.system = keep
        try: close(good and sys.exc_info()[0] is None)
        finally: box[2] and box[2].close()


def sources(w, C, G, N, H):
    """น้ำหนักที่ระบบเรียนจากปี 2012–2020 (ชุดเดียวกับที่ข้อสอบเสริมใช้) ต่อช่อง พร้อมชื่อข้อมูลอื่นที่ช่องนั้นใช้ → แถวของ weights.csv"""
    import numpy as np
    out = [("ชุด", "ช่อง", "แถว", "ทิศ", "กำไรคาดต่อไม้", "ครั้ง", "ข้อมูลอื่น")]
    for name, clean in (("S B A", False), ("S0 B0 A0", True)):
        mu = run29.weights(G, N, H, w.desk.days, C, clean, years=(2021,))[2021][0]; tot = N.sum(0)
        out += [(name, C[k]["name"], C[k]["row"], ("ตาม", "สวน")[v], repr(float(mu[k, v])), int(tot[k, v]), " ".join(defs.NEEDS.get(C[k]["row"], ()))) for k, v in zip(*np.nonzero(mu))]
    return out


def lean(tr, C):
    """ไม้ของระบบมาจากช่องที่ใช้ข้อมูลอื่นกี่ไม้ → {ข้อมูล: ไม้} · "" = แท่งราคาทองอย่างเดียว · ช่องของไม้ = ช่องที่แรงสุดตอนเข้า"""
    out = {}
    for y in tr:
        for x in defs.NEEDS.get(C[y[6]]["row"], ("",)): out[x] = out.get(x, 0) + 1
    return out


def leaning(systems):
    """บรรทัดบอกว่าแต่ละระบบพึ่งข้อมูลอื่นกี่ส่วนของไม้จริง (r31_exam_order.md §3)"""
    L = ["ไม้ของแต่ละระบบใช้ข้อมูลอะไร (ไม้ปี 2015–2020 · นับตามช่องที่แรงสุดตอนเข้า ไม่นับช่องที่มาถือต่อ · ไม้ที่ใช้ข้อมูลหลายอย่างนับซ้ำ รวมจึงเกิน 100% ได้ · ไม่เห็นเสียงรองที่ช่วยให้ไม้ผ่านเส้น):"]
    for k, x in systems.items(): n, q = x.get("n") or 0, x.get("lean") or {}; L.append(f"- ระบบ {k}: " + (f"แท่งราคาทองอย่างเดียว {q.get('', 0) / n:.0%}" + "".join(f" · {a} {v / n:.0%}" for a, v in sorted(q.items(), key=lambda z: (-z[1], z[0])) if a) if n else "ไม่มีไม้"))
    return L


def table_of(d): return list(csv.DictReader(open(os.path.join(d, "table.csv"), encoding="utf-8-sig")))


def proven(out, n):
    """สูตรเดี่ยวที่มีกำไรจริงที่ราคาฐาน ซึ่งราคาอื่นต้องคิดให้ครบ (r29_worth_plan.md §11.6) · ราคาฐานเอง = ไม่มี · ฐานยังไม่มีตารางหลัก = หยุดก่อนอ่านราคา"""
    if n == "ฐาน": return ()
    if home(out, "ฐาน") is None: raise SystemExit(f"STOP ราคา{n} ต้องรอตารางหลักของราคาฐาน ทำราคาฐานก่อน")
    return tuple((r["name"], r["way"]) for r in table_of(home(out, "ฐาน")) if r["real"] == worth.REAL)


def sheet(rows): f = io.StringIO(newline=""); csv.writer(f).writerows(rows); return f.getvalue().encode("utf-8-sig")


def one(args, out, j, before=(), parts=None, also=()):
    """คิดทั้งสายที่ราคาทองค่าเดียว แล้วเขียนไฟล์ · ไม่พิมพ์ผล · before = โฟลเดอร์เดิมของราคานี้: ตารางและไม้ต้องตรงทุกตัว (ไฟล์ที่ค้างครึ่งทางต้องเป็นส่วนต้นของไฟล์ใหม่) จึงนับเป็นการเปิดครั้งเดียวกัน → รายชื่อสิ่งที่ล้ม"""
    field, quick = j["field"], j["quick"]; log = open(os.path.join(out, "log.txt"), "x", encoding="utf-8"); say = lambda x: (log.write(f"[{field}] {x}\n"), log.flush()); say(worth.ALONE); w, C, rows, S, (G, N, H, _) = compute(args, j["fake"], quick, (lambda x: say(x)) if not before else (lambda x: None), os.path.join(out, "keep"), also)
    files = {"table.csv": sheet([("ที่มา", *COLS, "late1", "late2", "sec5", "goal", "worth"), *((field, *(r.get(k) for k in COLS), *((r["late"] or [None, None])[:2]), r.get("sec5"), *(json.dumps(r[k], ensure_ascii=False) if r.get(k) else "" for k in ("goal", "worth"))) for r in rows)]),
             "trades.csv": sheet([("ที่มา", "ระบบ", "นาทีเข้า", "นาทีออก", "ฝั่ง", "ก่อนต้นทุน", "สุทธิ 0.39", "สุทธิ 0.28", "ช่อง"), *((field, k, int(w.t[y[0]]), int(w.t[y[1]]), *y[2:6], C[y[6]]["name"]) for k, (_, tr, _m) in S.items() for y in tr)]), "weights.csv": sheet(sources(w, C, G, N, H))}
    for d in before:
        for f, new in files.items():
            p = os.path.join(d, f); was = open(p, "rb").read() if os.path.exists(p) else b""
            if (was != new) if os.path.exists(os.path.join(d, "systems.json")) else not new.startswith(was): say(f"STOP {f} ไม่ตรงการเปิดครั้งเดิม"); log.close(); shutil.rmtree(os.path.join(out, "keep"), True); return ["ไม่ตรงการเปิดครั้งเดิม"]
    for f, new in files.items(): open(os.path.join(out, f), "xb").write(new)
    with open(os.path.join(out, "goal.txt"), "x", encoding="utf-8") as f: f.write("\n\n".join(["\n".join([f"[{field}] ระบบ {k}", *worth.story(s[0]["worth"]), s[0].get("text", "")]) for k, s in S.items()] + [f"[{field}] {r['name']} {r['way']}\n{r['goal_text']}" for r in rows if r.get("goal_text")]))
    keep = {k: {a: b for a, b in dict(s[0], lean=lean(s[1], C)).items() if a not in ("text",)} for k, s in S.items()}; p = os.path.join(out, "systems.json")
    with open(p + ".part", "x", encoding="utf-8") as f: json.dump(dict(field=field, price=market.PRICE, cells=len(C), rows=len(rows), systems=keep), f, ensure_ascii=False, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x))
    os.replace(p + ".part", p)                                                                               # มีไฟล์นี้ = ตารางหลักครบ
    bad = answers(w, C, rows, G, N, S, field, os.path.join(out, "maths.txt"), say, parts or parts_of(quick)); log.close(); return bad


def sections(out, n):
    """→ {ข้อ: บรรทัดคำตอบ} เฉพาะข้อที่เขียนจบ จากทุกโฟลเดอร์ของราคานั้น"""
    D = {}
    for d in folders(out, n):
        p, buf = os.path.join(d, "maths.txt"), []
        for x in open(p, encoding="utf-8").read().split("\n") if os.path.exists(p) else ():
            if x.startswith("== จบ "): D.setdefault(x[6:].strip(), [y for y in buf if y]); buf = []
            elif "] == ล้ม " in x: buf = []
            else: buf.append(x)
    return D


def missing(out, quick=False):
    """→ [(ราคา, สิ่งที่ขาด)] เทียบกับรายชื่อที่ต้องมี · โปรแกรมที่ถูกระบบปิดเขียนเหตุเองไม่ได้ จึงตรวจจากไฟล์"""
    return [(n, "ตารางหลัก") for n, _ in PRICES if home(out, n) is None] + [(n, x) for n, _ in PRICES for x in parts_of(quick) if x not in sections(out, n)]


def words(lines):
    """→ {(หัวบรรทัด, ลำดับที่ซ้ำ): ข้อความที่ตัดตัวเลขออก} ใช้ดูว่าคำตอบ (ไม่ใช่ตัวเลข) เปลี่ยนไหม"""
    D, bare = {}, lambda x: re.sub(r"[-+−]?\$?\d[\d,.]*[%$]?", "#", x)
    for x in lines: k = bare(x.split(":")[0]); n = sum(y[0] == k for y in D); D[k, n] = bare(x)
    return D


def marked(out, p):
    """บรรทัดคำตอบข้อ p ที่ราคาฐาน · ติดป้ายเมื่อคำตอบเปลี่ยนที่ −25% หรือ +25% · ราคาใดไม่มีคำตอบใช้อีกป้าย"""
    A = [sections(out, n).get(p) for n, _ in PRICES]
    if A[0] is None: return [f"ข้อ {p}: ยังไม่มีคำตอบที่ราคาฐาน"]
    W = [words(a) if a is not None else None for a in A]; return [x + (" · **ขึ้นกับราคาทอง**" if any(v is not None and v.get(k) != t for v in W) else " · **ยังไม่มีผลครบสามราคา**" if None in W else "") for x, (k, t) in zip(A[0], W[0].items())]


def single(r):
    """บันทึกของสูตรเดี่ยวหนึ่งบรรทัดของ table.csv ให้ worth.final ใช้ · ไม่มีบันทึก (ไม่มีไม้) = จำนวนไม้และวันเท่านั้น · ไม่มีบรรทัด = หยุดใน worth.other"""
    num = lambda v: None if v in (None, "") else int(float(v)); return {} if r is None else json.loads(r["worth"]) if r["worth"] else dict(n=num(r["n"]), days=num(r["days"]))


def kept(r):
    """บรรทัดของราคาฐาน: มีกำไรจริงแต่ไม่มีบันทึก = หยุด ห้ามข้ามเงียบ"""
    if r["real"] == worth.REAL and not r["worth"]: raise SystemExit(f"STOP {r['name']} {r['way']} มีกำไรจริงที่ราคาฐานแต่ไม่มีข้อมูลบันทึก")
    return r


def others(get): return {n: get(n) for n, _ in PRICES if n != "ฐาน"}                                            # {ราคาอื่น: บันทึก} · get คืน None = ราคานั้นยังไม่มีผล


def verdict(name, x, z):
    """worth.final ที่บอกชื่อตัวที่ข้อมูลขาดเมื่อหยุด"""
    try: return worth.final(x, z)
    except SystemExit as e: raise SystemExit(f"{e} · {name}")


def only_base(base, by):
    """ข้อความต่อท้ายเมื่อถึงเป้าครบที่ราคาฐานแต่ไม่ครบที่ราคาอื่น · by = {ราคา: บันทึกของ worth หรือ None} · ไม่ตัดสิทธิ์และไม่เปลี่ยนลำดับ (r29_worth_plan.md §4.3)"""
    if not worth.final(base, {n: x for n, x in by.items() if n != "ฐาน"})["full"]: return ""
    bad = [f"ที่ราคา{worth.spot(n)} ขาด: {', '.join(worth.final(x)['lack'])}" for n, x in by.items() if n != "ฐาน" and not worth.final(x)["full"]]; return " · **ถึงเป้าครบเฉพาะที่ราคาฐาน** · " + " · ".join(bad) if bad else ""


UNMEASURED = "อัตราที่โปรแกรมบอกว่ามีกำไรทั้งที่ไม่มี วัดด้วยราคาจำลองเฉพาะสูตรที่กติกาตายตัว (r29_false_find_plan.md) · ของแถวที่ทิศมาจากการเรียน และของระบบรวมทุกตัว ไม่ได้วัดตรง · แถวที่ทิศมาจากการเรียน ตรวจแทนด้วยการทดสอบว่าไม่เห็นข้อมูลอนาคต · ระบบรวม ตรวจแทนด้วยการทดสอบว่าไม่เห็นข้อมูลอนาคตและการทดสอบเส้นตัด"
OVERLAP = 73, 90, 201                                                                                # แถวที่งานต้นทางช่วงปีทับกัน (นอกเหนือจาก run29.APART)


def apart_lines(base):
    """ผลเฉพาะปีที่ไม่ทับกับงานที่ใช้เลือกทิศ (run29.APART) · ไม่เปลี่ยนคำตอบ · ไม่มีไม้ก็ต้องบอก ไม่ทิ้งแถวเงียบ"""
    out = []
    for r in base:
        if int(r["row"]) not in run29.APART or not int(r["n"] or 0): continue
        cut = run29.APART[int(r["row"])]; when = f"{'กลาง' if cut % 1 else ''}ปี {int(cut)}"; about = int(r["n"]) / max(int(r["years"]), 1) * (2021 - cut)
        out.append(f"- แถว {r['row']} {r['name']} {r['way']}: ทุกปี {dollars(float(r['net']))} ({r['n']} ไม้) · ตั้งแต่{when} " + ("ไม่มีไม้" if r["apart"] in ("", "nan") else f"{dollars(float(r['apart']))} (ราว {about:.0f} ไม้ ประมาณจากไม้ต่อปี)"))
    left = [str(x) for x in OVERLAP if x not in run29.APART]
    return (["", "กำไรสุทธิเฉลี่ยต่อไม้ที่ $0.39 เฉพาะปีหลังงานวิจัยที่ใช้เลือกทิศ (ไม้น้อยและไม่มีขอบความคลาด เลขบวกไม่ได้ยืนยันกำไร):", *out] if out else []) + ([f"- แถว {', '.join(left)} มาจากงานที่ช่วงปีทับกันเช่นกัน แต่ยังไม่ได้แยกปี"] if left else [])


def report(out, say=print, quick=False, to=None):
    """ตารางคำตอบต่อแถวสมุด รวมสามราคา · อ่านจากไฟล์ที่เขียนแล้วเท่านั้น"""
    H = {n: home(out, n) for n, _ in PRICES if home(out, n)}; T = {n: table_of(d) for n, d in H.items()}; lost = missing(out, quick)
    if "ฐาน" not in T: say(f"ยังไม่ครบ: ไม่มีผลที่ราคาฐาน · ขาด {lost}"); return lost
    base = T["ฐาน"]; S = {n: json.load(open(os.path.join(d, "systems.json"), encoding="utf-8")) for n, d in H.items()}; key = lambda r: (r["name"], r["way"]); rows = {n: {key(r): r for r in x} for n, x in T.items()}; far = lambda r: others(lambda n: single(rows[n].get(key(r))) if n in rows else None); sys_ = lambda k: others(lambda n: S[n]["systems"][k]["worth"] if n in S else None); by = {}
    for r in base: r["flip"] = worth.label(verdict(f"สูตรเดี่ยว {r['name']} {r['way']}", single(kept(r)), far(r))["flip"]) if r["real"] == worth.REAL else ""; by.setdefault(int(r["row"]), []).append(r)
    L = ([f"**ยังไม่ครบ** ขาด: {', '.join(f'{x} (ราคา{worth.spot(n)})' for n, x in lost)}", ""] if lost else []) + [f"ที่มาของทุกเลข: {base[0]['ที่มา']} · ราคาทองที่ใช้คิดเงิน ${BASE:,.2f} · ทอง −25% = ${BASE * .75:,.0f} · ทอง +25% = ${BASE * 1.25:,.0f} · จำนวนราคาที่คิด {len(T)}", "| แถวสมุด | บรรทัดผล | มีกำไรจริง | มีกำไรแต่ใช้ยืนยันไม่ได้ | ไม่มีกำไรทิศนั้น | บอกไม่ได้ หรือรายงานแรงอย่างเดียว | มีกำไรจริงแต่ตกที่ราคาทองอื่น | สุทธิต่อไม้ดีสุด ($0.39) | ขอบล่าง | ขอบบน ($0.28) | กำไรเล็กสุดที่จับได้ 80% |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in sorted(by):
        q = by[n]; c = lambda s: sum(r["real"].startswith(s) for r in q); f = lambda r, k: float(r[k]) if r[k] not in ("", "nan") else float("nan"); ok = [r for r in q if r["days"] and int(r["days"]) >= 30]; b = max(ok, key=lambda r: f(r, "net")) if ok else None
        L.append(f"| {n} | {len(q)} | {c('มีกำไรจริง')} | {c('มีกำไร แต่')} | {c('ไม่มีกำไร')} | {c('บอกไม่ได้') + c('รายงาน')} | {sum('ตก' in r['flip'] for r in q)} | " + (" | ".join(dollars(f(b, k)) for k in ("net", "lo39", "hi28", "find")) if b else "ไม้น้อยกว่า 30 วัน | | |") + " |")
    L += ["", UNMEASURED, *apart_lines(base), ""]
    for k in S["ฐาน"]["systems"]: x = S["ฐาน"]["systems"][k]; z = sys_(k); flip = verdict(f"ระบบ {k}", x["worth"], z)["flip"]; L.append(f"- ระบบ {k}: {x.get('real')}{within(x)} · ไม้ {x.get('n')}{active(x)} · สุทธิ {dollars(x.get('net'))} · {worth.first_line(x['worth'], z)}" + (" · ไม้ที่พลาดระหว่างถือดูที่ผลต่าง S − B" if k in ("S", "S0") else "") + (worth.label(flip) or only_base(x["worth"], z)) + "".join(f" · ไม้ที่ข้ามที่ราคา{worth.spot(n)}: {S[n]['systems'][k].get('skip')}" for n in S if S[n]["systems"][k].get("skip") and (n == "ฐาน" or S[n]["systems"][k]["worth"]["skip"] == G5.NO)) + f" · กำไรหายที่ไหน (คำว่าคุ้มคิดที่ ${worth.COST:g} ต่อเดือน): {x.get('where', 'บอกไม่ได้')} · กำไรต่อไม้เล็กสุดที่จับได้ 80%: {dollars(x.get('find')) or 'ไม้น้อยเกินคำนวณ'}")
    big = lambda v: f"${v:+,.0f}" if v is not None and abs(v) < 1e300 else "ไม่รู้"
    for k in ("S", "S0"):
        v = [S[n]["systems"].get(k, {}).get("versus") for n in S]
        if not v[0]: continue
        a = v[0]; flip = " · **ขึ้นกับราคาทอง**" if any(x and x["say"] != a["say"] for x in v) else " · **ยังไม่มีผลครบสามราคา**" if len(v) < len(PRICES) or not all(v) else ""; L.append(f"- {k} ได้เงินมากกว่า {k.replace('S', 'B')} ไหม: {a['say']}" + flip + f" · ต่างต่อปี {big(a['39']['total'])} (ขอบ {big(a['39']['lo'])} ถึง {big(a['39']['hi'])} ที่ต้นทุน $0.39 · {big(a['28']['lo'])} ถึง {big(a['28']['hi'])} ที่ $0.28) · เล็กสุดที่จับได้ 80% {big(a['find'])} ต่อปี · " + " · ".join(f"{m} {a['moves'][m]} ครั้ง เปิดใช้อย่างเดียวได้ {dollars(a['each'][m][1]) or 'ไม่รู้'} ต่อครั้ง" for m in a["moves"]) + f" · คำสั่งรอที่ไม่รับระหว่างถือไม้ {a['limit']} ครั้ง · กำไรที่เหลือของไม้เดิม คาด {dollars(a['left'][1]) or 'ไม่รู้'} ได้จริง {dollars(a['left'][2]) or 'ไม่รู้'} ({a['left'][0]} ครั้ง)")
    L += ["", *leaning(S["ฐาน"]["systems"]), "", "ก่อนเปิดข้อสอบเสริมปี 2003–2010 ทุกระบบและทุกสูตร: ยังไม่ได้ตรวจตลาดต่างยุค · คำว่าไม่มีกำไรของสูตรเดี่ยวใช้ได้เมื่อความแกว่งของทองไม่เกินช่อง vol ใน table.csv เท่าของช่วงที่วัด", "", "สูตรเดี่ยวที่มีกำไร (ดูป้ายว่าใช้ยืนยันได้ไหม · คำตอบตามเป้าของวิน · ยังไม่ได้ตรวจกำไรของไม้ที่ข้าม):"] + ([f"- {r['name']} {r['way']} (แถว {r['row']}{' · เคยเห็นปี 2021+ ใช้สิทธิ์ข้อสอบหลักไม่ได้' if int(r['row']) in defs.SEEN21 else ''} · {r['n']} ไม้ · สุทธิ {dollars(float(r['net']))}): {worth.first_line(json.loads(r['worth']), far(r))}{r['flip']}{quick285(r)}" for r in sorted((r for r in base if r["worth"]), key=yearly)] or ["- ไม่มี"]) + ["- สูตรเดี่ยวที่เริ่มวัดปี 2012 ใช้จุดแบ่งความผันผวนจากปี 2012–2014 ซึ่งทับกับช่วงที่วัด", "", "ผลที่ราคาทองอื่น ทีละราคา:"] + [f"- ราคา{worth.spot(n)} · {name}: {worth.first_line(q)}" for n in S if n != "ฐาน" for name, q in [*((f"ระบบ {k}", x["worth"]) for k, x in S[n]["systems"].items()), *((f"{r['name']} {r['way']}", json.loads(r["worth"])) for r in T[n] if r["worth"])]]
    L += ["", "| แถวที่ตอบได้บางส่วน | ส่วนที่ใบนี้ตอบ | อ่านคำตอบที่ | ยังเหลือ |", "|---|---|---|---|"] + [f"| {r} | {x} | {', '.join(map(str, v))} | {y} |" for r, (x, v, y) in sorted(defs.PART.items())]
    L += ["", "## คำตอบของแถวคณิตศาสตร์ (ราคาฐาน · ป้ายดูจากคำตอบทั้งสามราคา)", ""] + [x for p in parts_of(quick) for x in [*marked(out, p), ""]]
    open(to or os.path.join(out, "report.md"), "x", encoding="utf-8").write("\n".join(L) + "\n"); [say(x) for x in L]; return lost


def within(x): import numpy as np; v = x.get("vol"); return "" if not str(x.get("real")).startswith("ไม่มีกำไร") or v is None else f" (ใช้ได้เมื่อความแกว่งของทองไม่เกิน {v:.1f} เท่าของช่วงที่วัด)" if np.isfinite(v) else " (ใช้ได้ทุกความแกว่ง)"


def active(x):
    """ไม้ต่อสัปดาห์ สัดส่วนโอกาสที่เข้า และข้อมูลประกอบ (r29_plan.md) · ระบบที่ไม้น้อยกว่า 30 วันไม่มีบางค่า"""
    import numpy as np
    side = " ".join(f"{n} {v[0]} ไม้ {dollars(v[1]) or 'ไม่รู้'}" for n, v in (x.get("side") or {}).items()); p = x.get("chance"); num = lambda v: v is not None and np.isfinite(v)
    return (f" ({x['week']:.1f} ต่อสัปดาห์)" if num(x.get("week")) else "") + (f" · เข้า {x['entered']:.0%} ของโอกาสทั้งหมด" if num(x.get("entered")) else "") + (f" · แยกฝั่ง {side}" if side else "") + (f" · สุ่มสลับฝั่งแล้วได้ไม่น้อยกว่านี้ {p:.1%} ของรอบ (ไม่ใช้ตัดสิน)" if num(p) else "")


def quick285(r): return f" · สูตรนี้เข้าวินาทีที่ 3 คำว่าเข้าช้าจึงหมายถึงวินาทีที่ 8 · เข้าวินาทีที่ 5 ได้เฉลี่ย {dollars(float(r['sec5']))}" if r.get("sec5") not in (None, "") else ""


def yearly(r): return -int(r["n"] or 0) / max(int(r["years"] or 1), 1)


def ordered(S):
    """ลำดับระบบที่ตรึง · S − B ตอบว่า "ไม่ช่วย" ที่ราคาฐาน = B มาก่อน S ของคู่นั้น (r30_stronger_plan.md §4.4)"""
    L = list(run29.SYSTEMS)
    for s, b in (("S", "B"), ("S0", "B0")):
        if s in L and S[s].get("versus", {}).get("say") == "ไม่ช่วย": i, j = L.index(s), L.index(b); L[i], L[j] = b, s
    return L


def candidates(out, no=None):
    """ตัวที่วินเลือกได้ (worth.final · r29_worth_plan.md §4.3 และ §11.2) เรียงตามลำดับที่ตรึง: ถึงเป้าครบก่อน แล้วระบบตาม run29.SYSTEMS แล้วสูตรเดี่ยวตามจำนวนไม้ต่อปี → [(ชื่อ, ชื่อไฟล์, หักต่อไม้ถึงขอบล่าง, ปีแรก, (ชื่อช่อง, ทิศ) หรือ None, บันทึกของ worth, ข้อความเมื่อถึงเป้าครบเฉพาะราคาฐาน, {ราคาอื่น: บันทึก})] · no = รายการที่ให้เติมตัวที่มีกำไรที่ราคาฐานแต่ไม่อยู่ในรายชื่อ พร้อมเหตุ"""
    no = [] if no is None else no; out_ = lambda name, x, why: no.append(f"{name}: {why}") if x["real"].startswith("มีกำไร") else None
    if any(home(out, n) is None for n, _ in PRICES): raise SystemExit("STOP ตารางหลักยังไม่ครบสามราคา ใช้ redo ก่อน")
    T = {n: {(r["name"], r["way"]): r for r in table_of(home(out, n))} for n, _ in PRICES}; S = {n: json.load(open(os.path.join(home(out, n), "systems.json"), encoding="utf-8"))["systems"] for n in T}; L = []
    for k in ordered(S["ฐาน"]):
        x = S["ฐาน"][k]; z = others(lambda n: S[n][k]["worth"])
        if (y := verdict(f"ระบบ {k}", x["worth"], z))["pick"]: L.append((f"ระบบ {k}", f"{k}_39", x["net"] - x["lo39"], 2015, None, x["worth"], only_base(x["worth"], z), z))
        else: out_(f"ระบบ {k}", x["worth"], y["said"])
    for q, r in sorted(T["ฐาน"].items(), key=lambda y: yearly(y[1])):
        kept(r)
        if not r["worth"]: continue
        if int(r["row"]) in defs.SEEN21: out_(f"สูตรเดี่ยว {q[0]} {q[1]}", r, "คำถามเคยเห็นทองปี 2021+ ใช้สิทธิ์ข้อสอบหลักไม่ได้"); continue                                                           # เคยเห็นปี 2021+ ใช้สิทธิ์ข้อสอบหลักไม่ได้ (ยังอยู่ในรายงาน)
        x = json.loads(r["worth"]); z = others(lambda n: single(T[n].get(q)))
        if (y := verdict(f"สูตรเดี่ยว {q[0]} {q[1]}", x, z))["pick"]: L.append((f"สูตรเดี่ยว {q[0]} {q[1]}", f"{r['id']}_{q[1]}_39", float(r["net"]) - float(r["lo39"]), 2021 - int(r["years"]), q, x, f" · **ใช้ข้อมูล {' '.join(need)} ด้วย · ก่อนเลือกต้องตรวจว่ามีข้อมูลปี 2021–2026 (ข้อสอบหลัก) ปี 2003–2010 (ข้อสอบเสริม) และ EA อ่านสดได้**" if (need := defs.NEEDS.get(int(r["row"]))) else "", z))
        else: out_(f"สูตรเดี่ยว {q[0]} {q[1]}", x, y["said"])
    return sorted(L, key=lambda y: not worth.final(y[5], y[7])["full"])


def rounds(out): return {k: d for k in range(1, S5.ROUNDS + 1) for d in sorted(glob.glob(os.path.join(glob.escape(out), f"thin_{k}_*"))) if os.path.exists(os.path.join(d, "thin.json"))}            # รอบที่ครบแล้ว


def thinned(args, d, k, target, j, more):
    """ตัดแท่งแล้วเดินกติกาเดิมทั้งสาย → sha ของแท่งที่ตัด"""
    m1 = os.path.join(d, "M1"); src = lambda y: os.path.join(args[0], f"XAUUSD_M1_{y}.csv")
    if thin_bars.main([target, m1, str(k), *map(src, range(2012, 2021))]): raise SystemExit("STOP แท่งบางไม่ตรงเป้า")
    shutil.copy(src(2011), m1)
    with open(os.path.join(d, "log.txt"), "x", encoding="utf-8") as log, together(d, thin=True): run29.whole(real.world(m1, *args[1:], fake=j["fake"]), () if j["quick"] else tuple(learn.RUN), lambda x: (log.write(f"[{j['field']}] {x}\n"), log.flush()), os.path.join(d, "keep"), more, True)
    return {y: digest(os.path.join(m1, f"XAUUSD_M1_{y}.csv")) for y in range(2012, 2021)}


def thin(args, out, k, target):
    """ชุดแท่งบางรอบ k: ตัดแท่งของวันเปิดด้วย thin_bars.py แล้วเดินกติกาเดิมทั้งสาย · เก็บเฉพาะไม้และโอกาสของตัวที่ส่งให้วินได้ · รอบที่ล้มทำใหม่ได้ในโฟลเดอร์ถัดไป รอบที่ครบแล้วทำซ้ำไม่ได้"""
    if k not in range(1, S5.ROUNDS + 1): raise SystemExit(f"STOP รอบต้องเป็น 1–{S5.ROUNDS}")
    if market.PRICE != BASE: raise SystemExit("STOP แท่งบางคิดที่ราคาฐานเท่านั้น")
    j, want = started(out, args), candidates(out)
    if k in rounds(out): raise SystemExit(f"STOP รอบ {k} ครบแล้ว")
    if not want: print("ไม่มีตัวที่ส่งให้วินได้ จึงไม่ต้องทำชุดแท่งบาง"); return 1
    d = os.path.join(out, f"thin_{k}_{len(glob.glob(os.path.join(glob.escape(out), f'thin_{k}_*'))) + 1:02d}"); os.mkdir(d); bars = thinned(args, d, k, target, j, [y[4] for y in want if y[4]]); p = os.path.join(d, "thin.json")
    with open(p + ".part", "x", encoding="utf-8") as f: json.dump(dict(round=k, target=digest(target), bars=bars), f, indent=1)
    os.replace(p + ".part", p); return 0                                                                     # มีไฟล์นี้ = รอบนี้ครบ


MAIN = G5.nweeks(S5.datetime(2021, 1, 1), S5.datetime(2027, 1, 1))                                             # ข้อสอบหลักหกปีเต็ม (r31_exam_order.md §3) · ข้อสอบเสริม = S5.W5


def confirm(v, low):
    """คำตอบขั้นยืนยัน (r29_worth_plan.md §6) · v = (อยู่รอด, กำไร, โอกาส) ของ goal_measure ที่ $0.39 · low = คำตอบข้อกำไรที่ $0.28: ยืนยันกำไร = ขอบล่างที่ $0.39 เกินศูนย์และข้อโอกาสผ่าน · ไม่ยืนยัน = ขอบบนที่ $0.28 ไม่เกินศูนย์ · ข้ออยู่รอดไม่ใช้"""
    return G5.YES if v[1] == v[2] == G5.YES else G5.NO if low == G5.NO else G5.UNK


def _two(z):
    """หนึ่งชุดสุ่ม: สัปดาห์ชุดเดียวกันทั้งสองต้นทุน · สุ่มแบบเดียวกับ step5_sim._one แต่รับความยาวเอง · ต้นทุนสูงยังไม่ถึง "ไม่ผ่าน" = ต้นทุนต่ำก็ไม่ถึง เพราะกำไรทุกสัปดาห์สูงกว่าหรือเท่ากันและสุ่มชุดเดียวกัน จึงไม่ต้องคิดซ้ำ"""
    import numpy as np
    x, y, blk, s, weeks = z; k = G5.draw(np.random.default_rng([S5.SEED, blk, s]), len(x[0]), weeks, 1, blk)[0]; v = S5.judge(x, k)
    return confirm(v, S5.judge(y, k)[1] if v[1] == G5.NO else G5.UNK)


def odds(x, y, pool, reps, weeks=MAIN):
    """x, y = S5.arrays ของไม้ชุด $0.39 และ $0.28 → {ขนาดก้อน: ส่วนของชุดสุ่มที่ (ยืนยันกำไร, ไม่ยืนยัน, บอกไม่ได้)}"""
    import numpy as np
    if len(x[0]) != len(y[0]) or (y[0] < x[0] - 1e-9).any(): raise SystemExit("STOP ไม้ชุด $0.28 ต้องมีสัปดาห์เท่ากันและกำไรไม่ต่ำกว่าชุด $0.39")
    r = {}
    for b in G5.BLK: v = list(pool.map(_two, [(x, y, b, s, weeks) for s in range(reps)], chunksize=5)); r[b] = np.array([v.count(G5.YES), v.count(G5.NO), reps - v.count(G5.YES) - v.count(G5.NO)]) / reps
    return r


def pick(full, thins):
    """ชุดที่โอกาสผ่านต่ำที่สุดในทุกขนาดก้อน ระหว่างแท่งเต็มกับแท่งบาง (เฉลี่ยทุกรอบ) → (ผ่าน, ไม่ผ่าน, บอกไม่ได้, ชุดไหน) · ทั้งสามช่องมาจากชุดเดียวกัน"""
    Z = [(v, f"แท่งเต็ม ก้อน {b} สัปดาห์") for b, v in full.items()] + ([(sum(t[b] for t in thins) / len(thins), f"แท่งบาง ก้อน {b} สัปดาห์") for b in full] if thins else []); v, n = min(Z, key=lambda z: z[0][0]); return (*map(float, v), n)


def chances(out, reps=None):
    """ตารางให้วินเลือก (goal_system.md §1 ข้อ 2–3) · ไม่ตัดใครออก · ระบบที่ไม่มีไม้บนแท่งบาง = ไม่ผ่านทุกชุด"""
    import numpy as np
    no = []; j, want = started(out), candidates(out, no); reps = reps or S5.REPS; thins = list(rounds(out).values()); full = len(thins) == S5.ROUNDS and reps == S5.REPS; base = {json.load(open(os.path.join(d, "thin.json"), encoding="utf-8"))["target"] for d in thins}
    if len(base) > 1: raise SystemExit("STOP แต่ละรอบใช้แท่งต้นแบบคนละไฟล์")
    info = json.load(open(os.path.join(home(out, "ฐาน"), "systems.json"), encoding="utf-8")); L = [f"ที่มาของทุกเลข: {j['field']} · ลองทั้งหมด {info['rows']} สูตร และ {len(run29.SYSTEMS)} ระบบรวม · โอกาสยืนยันกำไรไม่ใช้ตัดสิทธิ์ · ค่าตั้งต้นคือตัวแรก · ไม่แสดงโอกาสได้ \"ถึงเป้าครบ\" เพราะการสุ่มรายสัปดาห์ไม่รักษาลำดับปีและสภาวะ" + ("" if full else f" · **ห้ามใช้ขอเปิดขั้นยืนยัน: ชุดแท่งบาง {len(thins)} จาก {S5.ROUNDS} รอบ สุ่ม {reps} จาก {S5.REPS} ชุด**"), "ยังไม่เผื่อตลาดที่เปลี่ยนนิสัย จำนวนไม้ที่ต่างไป และช่วงที่ข้อมูลขาด · ข้อสอบเสริมรวมแท่งบาง แท่งต้นแบบ sha " + (next(iter(base))[:12] if base else "ไม่มี"), "", *[f"{i}. {y[0]}: {worth.first_line(y[5], y[7])}{y[6]}" for i, y in enumerate(want, 1)], "", "| ลำดับ | ระบบ | ข้อสอบ | คิดแบบ | หักต่อไม้ | ยืนยันกำไร | ไม่ยืนยัน | บอกไม่ได้ | จากชุด |", "|---|---|---|---|---|---|---|---|---|"]
    with apart.Pool(3) as pool:
        for i, (name, f, least, first, cell, *_) in enumerate(want, 1):
            a, b = S5.datetime(first, 1, 1), S5.datetime(2021, 1, 1); shut = info.get("systems", {}).get(f[:-3], {}).get("closed") if not cell else None
            def get(d, f):
                """→ (ไม้ชุด $0.39, ไม้ชุด $0.28, โอกาส)"""
                at = lambda d, cost, n: os.path.join(d, "keep", f[:-2] + cost, n + ".csv")
                if not os.path.exists(at(d, "39", "trades")): return [], [], []
                tr, op = S5.load(at(d, "39", "trades"), at(d, "39", "opps"), a, b, BASE); return tr, S5.load(at(d, "28", "trades"), at(d, "39", "opps"), a, b, BASE)[0], op
            ways = [(name + (" · ยังไม่ได้ตรวจกำไรของไม้ที่ข้าม" if cell else ""), f, least, ("หลัก", "เสริม"))]
            if shut: ways.append((f"{name} แบบปิดช่องแถว {', '.join(map(str, defs.SEEN21))} ({shut['own']} ไม้ของตัวหลักมาจากช่องนี้)", f"{f[:-3]}x_39", shut["net"] - shut["lo39"] if shut["lo39"] is not None and np.isfinite(shut["lo39"]) else None, ("หลัก",)))
            for title, file, least, only in ways:
                sets = [get(d, file) for d in (home(out, "ฐาน"), *thins)]; d = None if least is None else max(S5.haircut(sets[0][0], a, b)[0], least) if sets[0][0] else least
                for exam, weeks, use in (("หลัก 2021–2026", MAIN, sets[:1]), *([("หลัก 2021–2026 ถ้าแท่งบาง", MAIN, sets)] if thins else []), ("เสริม 2003–2010", S5.W5, sets)):
                    if not exam.startswith(only): continue
                    for how, c in (("หักถึงขอบล่างที่นับการเลือกจากหลายสูตรแล้ว", d), ("เท่าที่วัดได้ มักสูงเกินจริง", 0.)):
                        if c is None: L.append(f"| {i} | {title} | {exam} | {how} | คิดไม่ได้ | 0% | 0% | 100% | ยืนยันไม่ได้: ไม้น้อยกว่า 30 วัน หรือเหลือน้อยกว่า 30 วันเมื่อไม่รวมชั่วโมงแรกของสัปดาห์ |"); continue
                        r = [odds(*(S5.arrays(S5.cut(t, c), op, a, b) for t in (tr, lo)), pool, reps, weeks) if tr else {k: np.array([0., 1., 0.]) for k in G5.BLK} for tr, lo, op in use]; y, n, u, w = pick(r[0], r[1:]); L.append(f"| {i} | {title} | {exam} | {how} | ${c:.2f} | {y:.0%} | {n:.0%} | {u:.0%} | {w} |")
    L += ["", "- แถว \"ถ้าแท่งบาง\" ใช้แทนแถวข้อสอบหลักเมื่อแท่งต่อวันของปีใดในปี 2021–2026 น้อยกว่าค่าเฉลี่ยปี 2012–2020 เกิน 5% (r31_exam_order.md §4) · แท่งบางเลียนแบบปี 2003–2010 ซึ่งบางกว่าเกณฑ์นี้ได้มาก เลขจึงมักต่ำกว่าจริงถ้าปี 2021+ ขาดเพียงเล็กน้อย", "- ระบบรวมในตารางนี้และข้อสอบหลักปรับน้ำหนักทุกปี · ข้อสอบเสริมใช้น้ำหนักที่ตรึงจากปี 2012–2020 และช่องที่ไม่มีข้อมูลในปี 2003–2010 จะเงียบ · ก่อนเลือกตัวใดต้องตรวจว่าข้อมูลที่ตัวนั้นใช้มีปี 2003–2010 และปี 2021–2026 และ EA อ่านสดได้", "- ข้อสอบหลัก: คำถามของแถว " + ", ".join(map(str, defs.SEEN21)) + " เคยเห็นทองปี 2021+ · ระบบที่ผ่านแต่แบบปิดช่องไม่ผ่าน = คำตอบเป็น \"บอกไม่ได้\" จึงอ่านโอกาสยืนยันกำไรจากค่าที่ต่ำกว่า เมื่อเทียบตัวหลักกับแบบปิดช่องในแถวข้อสอบและวิธีหักเดียวกัน", "- สิทธิ์เปิดปี 2021–2026 มีครั้งเดียวทั้งโครงการสำหรับหนึ่งระบบ · เก็บไว้ก่อนได้จนกว่าจะเห็นรุ่นถัดไป · ใช้แล้วรุ่นถัดไปต้องรอราคาใหม่", "- ทุกตัวในตาราง: ยังไม่ได้ตรวจตลาดต่างยุค", *leaning(info.get("systems", {})), "- เลขแบบหักต่ำกว่าจริงมากสำหรับระบบที่ดีจริง ดูแถว 293 (ไม้สมมติ)"] if want else ["", "ไม่มีตัวที่วินเลือกได้ = ไม่เปิดขั้นยืนยัน", *([] if no else ["", "ไม่มีระบบหรือสูตรใดที่พิสูจน์กำไรได้"])]
    L += ["", "ตัวที่มีกำไรที่ราคาทองปัจจุบันแต่เลือกไม่ได้ และเหตุ:", *(f"- {x}" for x in no)] if no else []; open(os.path.join(out, f"chance_{len(thins)}_{reps}.md"), "x", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L)); return 0


def selftest():
    """ส่วนที่เลือกและนับของโอกาสผ่านขั้น 5 · ต้องตรงกับ step5_sim.chance เมื่อนับเฉพาะผ่าน"""
    import numpy as np
    bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n, flush=True), bad.extend([] if c else [n]))
    with apart.Pool(3) as pool:
        for p in (.50, .60, .70):
            tr, op, a, b = S5.fake(p, 1, 4., 3); x = S5.arrays(tr, op, a, b); r = odds(x, x, pool, 15, S5.W5); old = {k: list(pool.map(S5._one, [(x, k, s, False) for s in range(15)])) for k in G5.BLK}
            ok(f"ไม้สมมติชนะ {p:.0%}: ความยาวเดิมต้นทุนเดียว สามช่องตรงกับ step5_sim ทุกขนาดก้อน {[tuple(v.round(2)) for v in r.values()]}", all(np.allclose(r[k], [np.mean([v[1] == v[2] == G5.YES for v in old[k]]), np.mean([v[1] == G5.NO for v in old[k]]), np.mean([v[1] != G5.NO and not v[1] == v[2] == G5.YES for v in old[k]])]) for k in r))
        tr, op, a, b = S5.fake(.50, 1, 4., 3); lo = [dict(t, pnl=t["pnl"] + .11, worst=t["worst"] - .11, cost=t["cost"] - .11) for t in tr]; x, y = (S5.arrays(t, op, a, b) for t in (tr, lo)); same = []
        for s in range(8): k = G5.draw(np.random.default_rng([S5.SEED, 4, s]), len(x[0]), MAIN, 1, 4)[0]; same.append(_two((x, y, 4, s, MAIN)) == confirm(S5.judge(x, k), S5.judge(y, k)[1]))
        ok("ทางลัดไม่คิดต้นทุนต่ำซ้ำ ให้คำตอบเท่ากับคิดครบทั้งสองต้นทุน", all(same)); g = np.random.default_rng(5).normal(0, .5, len(x[0])); flat = lambda m: (g - g.mean() + m, *x[1:])
        ok("ขอบบนไม่เกินศูนย์ที่ $0.39 แต่เกินที่ $0.28 = บอกไม่ได้ทุกชุด", all(np.allclose(v, (0, 0, 1)) for v in odds(flat(-.3), flat(.3), pool, 15).values())); ok("ไม่เกินศูนย์ทั้งสองต้นทุน = ไม่ยืนยันทุกชุด", all(np.allclose(v, (0, 1, 0)) for v in odds(flat(-.3), flat(-.2), pool, 15).values()))
    try: odds(x, tuple(np.asarray(v) - 1 if n == 0 else v for n, v in enumerate(x)), None, 1); ok("ไม้สองชุดสลับกันต้องหยุด", False)
    except SystemExit: ok("ไม้สองชุดสลับกันต้องหยุด", True)
    z = lambda c: (0,) * 6 + (c,); q = lean([z(0), z(0), z(1), z(2)], [dict(row=235), dict(row=84), dict(row=83)]); ok("สัดส่วนไม้ที่ใช้ข้อมูลอื่นไม่ตรงกับที่นับมือ", q == {"": 2, "silver": 2, "eurusd": 1, "usdjpy": 1} and leaning({"B": dict(n=4, lean=q), "A": dict(n=0)})[1:] == ["- ระบบ B: แท่งราคาทองอย่างเดียว 50% · silver 50% · eurusd 25% · usdjpy 25%", "- ระบบ A: ไม่มีไม้"])
    ok("ข้อสอบหลักยาวหกปี", MAIN in (313, 314)); ok("คำตอบเหลือสามแบบ", [confirm(("", *v), w) for v, w in (((G5.YES, G5.YES), G5.UNK), ((G5.YES, G5.NO), G5.UNK), ((G5.NO, G5.YES), G5.UNK), ((G5.NO, G5.YES), G5.NO))] == [G5.YES, G5.UNK, G5.UNK, G5.NO])
    v = lambda *z: np.array(z); full, t1, t2 = {1: v(.9, 0, .1), 4: v(.8, .1, .1)}, {1: v(.7, .2, .1), 4: v(.9, 0, .1)}, {1: v(.3, .1, .6), 4: v(.9, 0, .1)}
    ok("เลือกชุดต่ำสุดหลังเฉลี่ยรอบแท่งบาง และใช้สามช่องของชุดนั้น", np.allclose(pick(full, [t1, t2])[:3], (.5, .15, .35)) and "บาง ก้อน 1" in pick(full, [t1, t2])[3]); ok("ไม่มีแท่งบาง = ใช้แท่งเต็มที่ต่ำสุด", np.allclose(pick(full, [])[:3], (.8, .1, .1)))
    whole_goal = dict(n=7176, days=1500, each=.43, late=.4, skip=G5.YES, real=worth.REAL, chance=G5.YES, short=0, starts=72, group={}, steady=worth.STEADY, untagged=0, income=[306., 514., 722.]); cheap = dict(whole_goal, income=[113., 269., 425.])      # 23 ไม้ต่อสัปดาห์ กำไร $0.43 ที่ราคาฐาน (ฑ6.321)
    ok("ถึงเป้าครบที่ฐานแต่ไม่คุ้มที่ −25% ต้องบอก", "เฉพาะที่ราคาฐาน" in (z := only_base(whole_goal, {"ฐาน": whole_goal, "ต่ำ25": cheap, "สูง25": whole_goal})) and "ทอง −25%" in z and worth.MAYBE in z and "+25%" not in z and "วินเลือกได้" not in z); ok("ครบทุกราคา หรือฐานไม่ครบ = ไม่ต้องบอก", only_base(whole_goal, {"ฐาน": whole_goal, "ต่ำ25": whole_goal}) == only_base(cheap, {"ฐาน": cheap, "ต่ำ25": whole_goal}) == ""); ok("ราคาอื่นพิสูจน์กำไรไม่ได้ = ไม่ใช่ถึงเป้าครบตั้งแต่แรก", only_base(whole_goal, {"ต่ำ25": dict(whole_goal, real="บอกไม่ได้")}) == "")
    print("SELFTEST", "FAIL" if bad else "PASS"); return 1 if bad else 0


def table_test():
    """chances ทั้งสายจากไฟล์ไม้ ตัวจริงทุกอย่างยกเว้นรายชื่อระบบและไฟล์เริ่มงาน · ก = ขาดทุนที่ $0.39 แต่กำไรที่ $0.28 · ข = กำไรบนแท่งเต็ม ขาดทุนบนแท่งบาง · โค้ดผิดโดยตั้งใจสองแบบต้องได้ตารางต่าง"""
    import numpy as np
    g = globals(); keep = {k: g[k] for k in ("started", "candidates")}; line, load = worth.first_line, S5.load; bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n, flush=True), bad.extend([] if c else [n])); want = [(f"ระบบ {k}", f"{k}_39", 0., 2015, None, None, "", None) for k in "กข"]
    def put(d, k, mean):
        r = np.random.default_rng(7); T0 = S5.datetime(2015, 1, 5, 8); at = [T0 + S5.timedelta(days=7 * w + q) for w in range(300) for q in range(4)]; z = r.normal(0, .3, len(at)); z = z - z.mean() + mean
        for cost in (.39, .28):
            p = os.path.join(d, "keep", f"{k}_{round(cost * 100)}"); os.makedirs(p); csv.writer(t := open(os.path.join(p, "trades.csv"), "w", encoding="utf-8", newline="")).writerows([G5.COLS, *[(a.isoformat(), (a + S5.timedelta(hours=2)).isoformat(), 1, x + .39 - cost, max(cost, .39 - x) + 1, cost, 5., BASE, .01) for a, x in zip(at, z)]]); t.close()
            csv.writer(t := open(os.path.join(p, "opps.csv"), "w", encoding="utf-8", newline="")).writerows([("start", "end", "side", "why"), *([((a - S5.timedelta(minutes=1)).isoformat(), (a + S5.timedelta(hours=1)).isoformat(), 1, "") for a in at] if cost == .39 else [])]); t.close()
    def look(T, n):
        with contextlib.redirect_stdout(io.StringIO()): chances(T, n)
        p, = glob.glob(os.path.join(glob.escape(T), f"chance_*_{n}.md")); return {(c[1], "หลักบาง" if "ถ้าแท่งบาง" in c[2] else c[2][:4], c[3][:3]): tuple(c[5:9]) for c in ([y.strip() for y in x.strip("|").split("|")] for x in open(p, encoding="utf-8").read().splitlines() if x.startswith("| ")) if c[0].isdigit()}
    with tempfile.TemporaryDirectory() as T:
        d = os.path.join(T, "ฐาน"); os.makedirs(d); json.dump(dict(rows=2, systems={"ข": dict(closed=dict(net=-.5, lo39=-.6, own=9))}), open(os.path.join(d, "systems.json"), "w")); put(d, "ก", -.05); put(d, "ข", .5); put(d, "ขx", -.5)
        for k in range(1, S5.ROUNDS + 1): e = os.path.join(T, f"thin_{k}_01"); put(e, "ก", -.05); put(e, "ข", -.5); put(e, "ขx", -.5); json.dump(dict(target="ต้นแบบ"), open(os.path.join(e, "thin.json"), "w"))
        try:
            g.update(started=lambda *a: dict(field="ไม้สมมติ"), candidates=lambda o, no=None: want); worth.first_line = lambda x, z: ""; r = look(T, 6); [print(k, v) for k, v in r.items()]
            z = {k: r.pop(k) for k in [*r] if "ปิดช่อง" in k[0]}; ok("แบบปิดช่องมีเฉพาะข้อสอบหลักของระบบที่มีไฟล์ และใช้ไม้ของตัวเอง", len(z) == 4 and all("ข" in k[0] and k[1] in ("หลัก", "หลักบาง") and v[1] == "100%" for k, v in z.items())); ok("สองระบบ สองข้อสอบกับข้อสอบหลักแบบแท่งบาง สองวิธีหัก = 12 แถว", len(r) == 12); ok("ก: ขาดทุนที่ $0.39 กำไรที่ $0.28 = บอกไม่ได้ทั้งสองข้อสอบ", all(v[:3] == ("0%", "0%", "100%") for k, v in r.items() if k[0] == "ระบบ ก"))
            ok("ข: ข้อสอบหลักใช้แท่งเต็มอย่างเดียว", all(v[0] == "100%" and "แท่งเต็ม" in v[3] for k, v in r.items() if k[:2] == ("ระบบ ข", "หลัก"))); ok("ข: ข้อสอบเสริมใช้แท่งบางที่แย่กว่า", all(v[:2] == ("0%", "100%") and "แท่งบาง" in v[3] for k, v in r.items() if k[:2] == ("ระบบ ข", "เสริ"))); ok("ข: ข้อสอบหลักแบบแท่งบางใช้แท่งบางที่แย่กว่า", all(v[:2] == ("0%", "100%") and "แท่งบาง" in v[3] for k, v in r.items() if k[:2] == ("ระบบ ข", "หลักบาง")))
            for n, none in ((3, None), (2, -float("inf"))): json.dump(dict(rows=2, systems={"ข": dict(closed=dict(net=.5, lo39=none, own=9))}), open(os.path.join(d, "systems.json"), "w")); q = {k: v for k, v in look(T, n).items() if "ปิดช่อง" in k[0] and k[2] == "หัก"}; ok(f"แบบปิดช่องที่ขอบล่างคิดไม่ได้ ({none}) = ยืนยันไม่ได้", len(q) == 2 and all(v[:3] == ("0%", "0%", "100%") and "ยืนยันไม่ได้" in v[3] for v in q.values()))
            S5.load = lambda p, *a: load(p.replace("_28", "_39"), *a); q = look(T, 5); ok("โค้ดผิด: อ่านไฟล์ $0.39 แทน $0.28 ถูกจับ", all(q[k][1] == "100%" for k in q if k[0] == "ระบบ ก"))
            S5.load = lambda p, *a: load(p.replace("_28", "_x").replace("_39", "_28").replace("_x", "_39"), *a)
            try: look(T, 4); ok("โค้ดผิด: สลับไฟล์สองต้นทุนต้องหยุด", False)
            except SystemExit: ok("โค้ดผิด: สลับไฟล์สองต้นทุนต้องหยุด", True)
        finally: g.update(keep); worth.first_line, S5.load = line, load
    print("TABLE", "FAIL" if bad else "PASS"); return 1 if bad else 0


def flow():
    """ไล่ทุกลำดับด้วยตัวเปิดผลจริง เปลี่ยนเฉพาะตัวคำนวณ · การเปิด: แต่ละราคาจบได้เก้าแบบ (END) × สามราคา · ทำต่อครั้งแรกสำเร็จ หรือล้มซ้ำสี่แบบ แล้วทำต่อจนครบ · แท่งบาง: ห้ารอบ แต่ละรอบล้มก่อนหรือไม่ก็ได้
    ต้องจริงเสมอ: ทุกสถานะที่ยังไม่ครบมีคำสั่งไปต่อจนครบ · ของที่มีคำตอบแล้วทำซ้ำไม่ได้และไม่เปลี่ยน · ผลหรือไฟล์ค้างที่ไม่ตรงครั้งเดิม = หยุดโดยไม่เขียนผล · ไม่มีไฟล์เริ่มงาน โค้ดเปลี่ยน หรือต้นแบบคนละไฟล์ = หยุดก่อนคำนวณ
    ไม่ครอบ: โมเดลจริงให้ผลตรงเดิมทุกตัว หน่วยความจำ และ sha ของไฟล์จริง → ต้องซ้อม redo, thin, chance จริง"""
    import itertools
    g = globals(); keep = {k: g[k] for k in ("compute", "sources", "spawn", "state", "ours", "thinned", "odds")}; study, limit = maths.study, run29.limit_memory; bad = []; now = dict(how="ครบ", net=1., calls=0, state={"a": 1}, price="ฐาน", also=[], twist={}); TABLE = ("ครบ", "ข้อหนึ่งล้ม", "ปิดกลางข้อ", "ปิดก่อนเริ่มข้อแรก"); ok = lambda n, c: bad.append(n) if not c else None; P = parts_of(True); X = ["x"] * 5
    END = ("ครบ", "ล้มก่อนตาราง", "ปิดก่อนสร้างโฟลเดอร์", "ปิดระหว่างเขียนตาราง", "ปิดระหว่างเขียนไม้", "ปิดก่อนสลับชื่อ", "ข้อหนึ่งล้ม", "ปิดกลางข้อ", "ปิดก่อนเริ่มข้อแรก"); AGAIN = ("ครบ", "ล้มก่อนตาราง", "ปิดระหว่างเขียนไม้", "ข้อหนึ่งล้ม", "ปิดกลางข้อ")
    fake_worth = lambda real: worth.assess([], *(__import__("numpy").zeros(0),) * 3, ([], []), ([], []), real, 1., 2., G5.YES, None, G5.datetime(2015, 1, 1), G5.datetime(2021, 1, 1), more=False) | dict(n=10, days=50, each=1., late=1., cost=.39, gold=BASE)
    row = lambda: {**{k: 1 for k in COLS}, "name": "c", "way": "ตาม", "row": 1, "real": "มีกำไรจริง", "n": 10, "years": 6, "days": 50, "net": now["net"], "apart": -.25, "lo39": .5, "late": None, "goal": {**{k: G5.YES for k in "23"}, "1": G5.NO}, "worth": fake_worth("มีกำไรจริง"), **now["twist"].get(now["price"], {})}
    import hold; day = __import__("numpy").arange(4000); more = dict(moves={"ถือต่อ": 3, "สลับ": 4}, limit=5); versus = {"S": dict(where="บอกไม่ได้", find=.5, versus=dict(hold.versus(day, [(0, 7 * n, 1, 0., 1. + n % 2, 1.1 + n % 2) for n in range(40)], [], 6., .05), each={"ถือต่อ": [3, .1], "สลับ": [4, -.1]}, left=[9, 1., .5], **more)), "S0": dict(versus=dict(hold.versus(day, [], [], 6., .05), each={"ถือต่อ": [0, None], "สลับ": [0, None]}, left=[0, None, None], **more))}
    def fake_compute(args, fake, quick, say, d, also=()):
        now["calls"] += 1; os.makedirs(d); now["also"].append((now["price"], also))
        if now["how"] == "ล้มก่อนตาราง": raise MemoryError("ทดสอบ")
        return type("W", (), dict(t=[0, 1]))(), [dict(name="c", row=1)], [row()], {k: ({"real": "บอกไม่ได้", "goal": None, "worth": fake_worth("บอกไม่ได้"), "n": 0, "net": 0., "lo39": 0., **versus.get(k, {}), **now["twist"].get((now["price"], k), {})}, [(0, 1, 1, now["net"], .1, .2, 0)], {}) for k in run29.SYSTEMS}, (None,) * 4
    def fake_study(w, C, rows, G, N, tr, parts, system=""):
        for p in parts:
            if p == P[1] and now["how"] == "ข้อหนึ่งล้ม": raise ValueError("ทดสอบ")
            if p == P[2] and now["how"] == "ปิดกลางข้อ" or now["how"] == "ปิดก่อนเริ่มข้อแรก": raise KeyboardInterrupt
            now["said"] = now.get("said", 0) + 1; yield p, [f"{p} จาก {1 if now['price'] == 'ฐาน' else 2} สูตร: ใช่ ${1 if now['price'] == 'ฐาน' else 2}", f"{p}: {'ใช่' if now['price'] != 'ต่ำ25' or p != P[0] else 'ไม่'} 5"], 0.
    def fake_spawn(k, *a):
        now["price"] = next(n for n, v in PRICES if v == k)
        try: r = main(list(a))
        except (Exception, KeyboardInterrupt, SystemExit): r = 137
        d, h = (a[8] if a[0] == "_redo" else os.path.join(a[6], a[7])), now["how"]; cut = {"ปิดระหว่างเขียนตาราง": ("table.csv", ("trades.csv",)), "ปิดระหว่างเขียนไม้": ("trades.csv", ())}.get(h)
        if cut and r != 137:                                                                                 # ย้อนโฟลเดอร์ให้เหมือนถูกปิดระหว่างเขียนไฟล์นั้น
            q = open(os.path.join(d, cut[0]), "rb").read(); open(os.path.join(d, cut[0]), "wb").write(q[:len(q) // 2]); [os.remove(os.path.join(d, x)) for x in ("systems.json", "maths.txt", "goal.txt", *cut[1])]; r = 137
        if h == "ปิดก่อนสลับชื่อ" and r != 137: os.rename(os.path.join(d, "systems.json"), os.path.join(d, "systems.json.part")); os.remove(os.path.join(d, "maths.txt")); r = 137
        return r
    def fake_thinned(args, d, k, target, j, more):
        now["calls"] += 1
        if now["how"] != "ครบ": raise MemoryError("ทดสอบ")
        f = os.path.join(d, "keep", "c1_ตาม"); os.makedirs(f); return {}
    g.update(compute=fake_compute, sources=lambda *_: [("ชุด", "ช่อง", "แถว", "ทิศ", "กำไรคาดต่อไม้", "ครั้ง", "ข้อมูลอื่น"), ("S B A", "c", 1, "ตาม", ".5", 30, ""), ("S B A", "d", 2, "ตาม", ".1", 50, "silver usdjpy")], spawn=fake_spawn, state=lambda args: dict(now["state"]), ours=lambda: dict(now["state"]), thinned=fake_thinned); maths.study = fake_study; run29.limit_memory = lambda *_: None; total = 0
    def opened(out, H):
        now["how"] = "ครบ"; begin(out, X, [1, 0.], True)
        for (p, k), h in zip(PRICES, H):
            if h == "ปิดก่อนสร้างโฟลเดอร์": continue
            os.mkdir(os.path.join(out, p)); now["how"] = h; spawn(k, "_one", *X, out, p); now["how"] = "ครบ"
    def quiet(a):
        try: return main(a)
        except SystemExit: return 1
    def redo_(out, p): mine = [x for q, x in missing(out, True) if q == p]; return main(["redo", *X, out, p, "ตารางหลัก" if "ตารางหลัก" in mine else ",".join(mine)])
    try:
        with tempfile.TemporaryDirectory() as T, contextlib.redirect_stdout(io.StringIO()):
            cases = [(H, "ครบ") for H in itertools.product(END, repeat=3)] + [((h, "ครบ", "ครบ"), a) for h in END[1:] for a in AGAIN[1:]]
            for n, (H, again) in enumerate(cases):
                out = os.path.join(T, str(n)); total += 1; opened(out, H); lost = missing(out, True); had = {(p, x): v for p, _ in PRICES for x, v in sections(out, p).items()}; ok(f"{H} รายชื่อที่ขาดไม่ตรง", {p for p, _ in lost} == {p for (p, _), h in zip(PRICES, H) if h != "ครบ" or H[0] not in TABLE})
                if H[0] not in TABLE: c = now["calls"]; D = set(os.listdir(out)); r = quiet(["redo", *X, out, "สูง25", "ตารางหลัก"]); ok(f"{H} ทำราคาอื่นก่อนฐานได้", r != 0 and now["calls"] == c and set(os.listdir(out)) == D)
                if home(out, "ฐาน"): ok(f"{H} หัวรายงานไม่บอกว่ายังไม่ครบ", bool(report(out, lambda x: None, True)) == bool(lost))
                if again != "ครบ": now["how"] = again; redo_(out, "ฐาน"); now["how"] = "ครบ"
                for _ in range(4):
                    lost = missing(out, True)
                    if not lost: break
                    r = redo_(out, lost[0][0]); ok(f"{H} {again} ทำต่อแล้วไม่จบ {r}", r == 0)
                ok(f"{H} {again} ทำต่อแล้วยังขาด", not missing(out, True)); ok(f"{H} {again} คำตอบเดิมเปลี่ยน", all(sections(out, p).get(x) == v for (p, x), v in had.items())); ok(f"{H} ตัวที่ส่งให้วินไม่ออก", len(candidates(out)) == 1); c = now["calls"]; ok(f"{H} ทำซ้ำของที่มีแล้วได้", main(["redo", *X, out, "ฐาน", P[0]]) != 0 and main(["redo", *X, out, "ฐาน", "ตารางหลัก"]) != 0 and now["calls"] == c)
            m = marked(out, P[0]); ok("ป้ายราคาทองของคำตอบ: ตัวเลขเปลี่ยนไม่ติด คำเปลี่ยนต้องติด", "ขึ้นกับ" not in m[0] and "ขึ้นกับ" in m[1]); ok("ข้ออื่นไม่ติดป้าย", not any("ขึ้นกับ" in x for x in marked(out, P[1])))
            keep = dict(run29.APART); run29.APART[1] = 2018.5
            try: L = []; report(out, L.append, True, os.path.join(T, "read.md")); L = [str(x) for x in L]; none = apart_lines([dict(row="1", name="c", way="ตาม", n="10", years="6", net="1", apart="nan")]); run29.APART[73] = 2018; part = apart_lines([]); run29.APART.update({90: 2017, 201: 2019}); gone = apart_lines([])
            finally: run29.APART.clear(); run29.APART.update(keep)
            ok("รายงานขาดผลเฉพาะปีที่ไม่ทับ", "- แถว 1 c ตาม: ทุกปี +1.00 (10 ไม้) · ตั้งแต่กลางปี 2018 -0.25 (ราว 4 ไม้ ประมาณจากไม้ต่อปี)" in L); ok("ปีที่ไม่ทับไม่มีไม้แล้วหายเงียบ", any(x.endswith("ตั้งแต่กลางปี 2018 ไม่มีไม้") for x in none)); ok("รายชื่อแถวที่ยังไม่ได้แยกปีไม่ตรงกับ APART", any(x.startswith("- แถว 73, 90, 201 มาจาก") for x in L) and part == ["- แถว 90, 201 มาจากงานที่ช่วงปีทับกันเช่นกัน แต่ยังไม่ได้แยกปี"] and gone == [] and run29.APART == keep and 1 not in keep); ok("รายงานขาดข้อความเรื่องอัตราที่ไม่ได้วัดตรง", UNMEASURED in L and "ระบบรวมทุกตัว ไม่ได้วัดตรง" in UNMEASURED and "การเรียน" in UNMEASURED); ok("รายงานมีผลต่าง S − B และ S0 − B0 กรณีมีไม้และไม่มีไม้", any("S ได้เงินมากกว่า B ไหม: ช่วยจริง · ต่างต่อปี $+10" in x for x in L) and any("S0 ได้เงินมากกว่า B0 ไหม: บอกไม่ได้" in x and "ไม่รู้" in x for x in L)); ok("รายงานบอกว่ากำไรหายที่ไหนและราคาอื่น", sum("กำไรหายที่ไหน" in x for x in L) == len(run29.SYSTEMS) and sum(x.startswith("- ราคา") for x in L) == 2 * (len(run29.SYSTEMS) + 1))
            ok("รายชื่อสูตรที่ส่งให้ราคาอื่นไม่ตรงตารางฐาน", {x for x in now["also"]} == {("ฐาน", ()), ("ต่ำ25", (("c", "ตาม"),)), ("สูง25", (("c", "ตาม"),))})
            alone = dict(fake_worth(worth.REAL), skip=worth.UNSEEN); few = lambda n: dict(n=n, days=n, worth=dict(alone, n=n, days=n) if n else None); full = dict(fake_worth(worth.REAL), skip=G5.YES, group={}, steady=worth.STEADY, short=0, starts=72, income=[306., 514., 722.]); sys_ = lambda x: dict(real=x["real"], worth=x, net=1., lo39=.5)
            def alone_(out, name):
                """ผลราคาเดียว (goal.txt และหัวข้อราคาอื่น) ต้องไม่มีคำตัดสิน → ข้อความทั้งรายงาน"""
                p = os.path.join(out, "again.md"); report(out, lambda x: None, True, p); s = open(p, encoding="utf-8").read(); one_ = [x for x in s.split("\n") if x.startswith("- ราคา")] + [open(os.path.join(home(out, n), "goal.txt"), encoding="utf-8").read() for n, _ in PRICES if home(out, n)]
                ok(f"{name}: ผลราคาเดียวมีคำตัดสิน", len(one_) > 3 and not any(x in y for y in one_ for x in ("ถึงเป้าครบ", "วินเลือกได้", "ยังเลือกไม่ได้")) and all(worth.ALONE in y for y in one_)); return s
            def none_(out): p = os.path.join(out, "chance_0_1.md"); chances(out, 1); return open(p, encoding="utf-8").read()
            for name, twist, want in (("ฐานบอกไม่ได้แต่ +25% พิสูจน์ได้", {"ฐาน": dict(real="บอกไม่ได้", worth=dict(alone, real="บอกไม่ได้"))}, 0), ("บอกไม่ได้แต่เฉลี่ยบวกที่ −25%", {"ต่ำ25": dict(real="บอกไม่ได้", worth=dict(alone, real="บอกไม่ได้", each=.1))}, 1), ("เฉลี่ยติดลบที่ +25%", {"สูง25": dict(worth=dict(alone, each=-.1))}, 0), ("0 ไม้ที่ −25%", {"ต่ำ25": few(0)}, 0), ("1 ไม้ที่ −25%", {"ต่ำ25": few(1)}, 0), ("5 ไม้ที่ +25%", {"สูง25": few(5)}, 0), ("ไม้ครบแต่ไม่มีผลเข้าช้า", {"ต่ำ25": dict(worth=dict(alone, late=None))}, "หยุด"), ("ไม้ครบแต่ไม่มีบันทึก", {"ต่ำ25": dict(worth=None)}, "หยุด"), ("มีกำไรจริงที่ฐานแต่ไม่มีบันทึก", {"ฐาน": dict(worth=None)}, "หยุด")):
                out = os.path.join(T, name); now["twist"] = twist; opened(out, ("ครบ",) * 3); now["twist"] = {}; ok(f"{name}: ตารางจำลองไม่ครบ", not missing(out, True))
                try: r = len(candidates(out))
                except SystemExit as e: r = "หยุด" if "ไม่มีข้อมูล" in str(e) and "c ตาม" in str(e) else str(e)
                ok(f"{name}: ได้ {r} ต้อง {want}", r == want)
                if want != "หยุด": s = alone_(out, name)
                if name.startswith("เฉลี่ยติดลบ"): c = none_(out); ok("ตัวที่มีกำไรแต่ถูกกันไม่บอกเหตุ", "ไม่มีตัวที่วินเลือกได้" in c and "c ตาม: ยังเลือกไม่ได้: ที่ราคาทอง +25% กำไรเฉลี่ย $-0.10" in c and "พิสูจน์กำไรได้" not in c and "**ตกที่ราคาทองอื่น**" in s)
                if name.startswith("ฐานบอกไม่ได้"): ok("ไม่มีตัวที่มีกำไรเลยต้องบอกตรงๆ", "ไม่มีระบบหรือสูตรใดที่พิสูจน์กำไรได้" in none_(out))
            out = os.path.join(T, "seen"); now["twist"] = {n: dict(row=defs.SEEN21[0]) for n, _ in PRICES}; opened(out, ("ครบ",) * 3); now["twist"] = {}; ok("แถวที่เคยเห็นปี 2021+ ไม่บอกเหตุ", "เคยเห็นทองปี 2021+" in none_(out)); out = os.path.join(T, "lost"); opened(out, ("ครบ", "ล้มก่อนตาราง", "ครบ")); s = alone_(out, "ราคาหนึ่งล้ม"); ok("ราคาที่ยังไม่มีผลได้ป้ายผิด", "**ยังไม่มีผลครบสามราคา**" in s and "**ตกที่ราคาทองอื่น**" not in s and "**ขึ้นกับราคาทอง**" not in s)
            out = os.path.join(T, "skip"); now["twist"] = {("ฐาน", "B"): dict(sys_(dict(full, skip=G5.NO)), skip="ข้าม 9 ไม้ ขอบล่าง +0.10")}; opened(out, ("ครบ",) * 3); now["twist"] = {}; ok("ระบบที่ข้ามไม้มีกำไรไม่บอกเลข", "ไม้ที่ข้ามที่ราคาทองปัจจุบัน: ข้าม 9 ไม้ ขอบล่าง +0.10" in alone_(out, "ข้ามไม้")); c = none_(out); ok("ตารางให้วินเลือกขาดข้อความที่แผนบังคับ", all(x in c for x in ("มีครั้งเดียวทั้งโครงการ", "ยังไม่ได้ตรวจตลาดต่างยุค", "ไม้ของแต่ละระบบใช้ข้อมูลอะไร"))); ok("มีตัวเลือกได้แล้วไม่บอกตัวที่ถูกกัน", "1. สูตรเดี่ยว c ตาม" in c and "- ระบบ B: ยังเลือกไม่ได้: ข้ามโอกาสที่มีกำไรจริง" in c and "ไม่มีตัวที่วินเลือกได้" not in c)
            out = os.path.join(T, "order"); now["twist"] = {(p, k): sys_(dict(full, **({"real": "บอกไม่ได้"} if (p, k) == ("ต่ำ25", "S") else {}))) for p, _ in PRICES for k in ("S", "B")}; now["twist"] = {q: dict(v, **versus.get(q[1], {})) if q[1] == "S" else v for q, v in now["twist"].items()}; opened(out, ("ครบ",) * 3); now["twist"] = {}; L = candidates(out); one_ = [worth.first_line(y[5], y[7]) for y in L]; ok(f"ครบที่ฐานแต่ไม่ครบที่ −25% ต้องอยู่หลังตัวที่ครบจริง {[y[0] for y in L]}", [y[0] for y in L] == ["ระบบ B", "ระบบ S", "สูตรเดี่ยว c ตาม"] and one_[0].startswith(f"**{worth.FULL}**") and not one_[1].startswith("**ถึงเป้าครบ") and "ที่ราคาทอง −25% ยังพิสูจน์กำไรไม่ได้" in one_[1]); alone_(out, "ลำดับ")
            for h in ("ปิดระหว่างเขียนตาราง", "ปิดระหว่างเขียนไม้", "ปิดก่อนสลับชื่อ", "ข้อหนึ่งล้ม", "ปิดกลางข้อ"):
                out = os.path.join(T, "diff" + h); opened(out, (h, "ครบ", "ครบ")); now["net"] = 22.; r = redo_(out, "ฐาน"); now["net"] = 1.; d = glob.glob(os.path.join(out, "redo_*")); same = h == "ปิดระหว่างเขียนตาราง" and r == 0      # ตารางขาดก่อนถึงช่องที่ต่าง = ไม่มีผลเดิมให้ขัด
                ok(f"{h}: ผลไม่ตรงครั้งเดิมต้องหยุดและไม่เขียนผล", same or r != 0 and len(d) == 1 and not any(os.path.exists(os.path.join(d[0], x)) for x in ("table.csv", "trades.csv", "systems.json", "maths.txt", "keep")))
            def stops(what, a):
                c = now["calls"]
                try: r = main(a)
                except SystemExit as e: r = str(e)
                ok(f"{what}: ต้องหยุดก่อนคำนวณ", r != 0 and now["calls"] == c)
            tg = [os.path.join(T, x) for x in ("t1", "t2")]; [open(x, "w").write(x) for x in tg]
            def thin_(out, k, t=tg[0]):
                try: return main(["thin", *X, out, str(k), t])
                except (MemoryError, SystemExit): return 137
            for n, F in enumerate(itertools.product((False, True), repeat=S5.ROUNDS)):                        # แต่ละรอบล้มก่อนหนึ่งครั้งหรือไม่
                out = os.path.join(T, f"thin{n}"); total += 1; opened(out, ("ครบ",) * 3)
                for k, fail in enumerate(F, 1):
                    if fail: now["how"] = "ล้ม"; ok("แท่งบางล้มต้องไม่นับว่าครบ", thin_(out, k) != 0 and k not in rounds(out)); now["how"] = "ครบ"
                    ok(f"{F} รอบ {k} ทำต่อไม่ได้", thin_(out, k) == 0 and k in rounds(out)); stops(f"{F} รอบ {k} ที่ครบแล้ว", ["thin", *X, out, str(k), tg[0]])
                ok(f"{F} ไม่ครบห้ารอบ", len(rounds(out)) == S5.ROUNDS)
            thin_out = out; naked = os.path.join(T, "naked"); os.makedirs(os.path.join(naked, "ฐาน")); [stops(f"ไม่มีไฟล์เริ่มงาน {a[0]}", a) for a in (["_one", *X, naked, "ฐาน"], ["_redo", *X, naked, "ฐาน", naked, ""], ["redo", *X, naked, "ฐาน", "ตารางหลัก"], ["thin", *X, naked, "1", tg[0]], ["chance", naked])]
            done = os.path.join(T, "0"); now["state"] = {"a": 2}; [stops(f"โค้ดเปลี่ยน {a[0]}", a) for a in (["redo", *X, done, "ฐาน", P[0]], ["thin", *X, done, "1", tg[0]], ["chance", thin_out], ["_one", *X, done, "ฐาน"], ["_redo", *X, done, "ฐาน", done, ""])]; now["state"] = {"a": 1}
            thin_(done, 1); thin_(done, 2, tg[1]); stops("แท่งต้นแบบคนละไฟล์", ["chance", done]); [stops(f"รอบแท่งบาง {k}", ["thin", *X, done, k, tg[0]]) for k in ("0", "6")]
            true = os.path.join(T, "true"); begin(true, X); stops("ทองจริงไม่ตรง freeze.json", ["redo", *X, true, "ฐาน", "ตารางหลัก"]); stops("ตารางยังไม่ครบสามราคา", ["thin", *X, true, "1", tg[0]])
    finally: g.update(keep); maths.study, run29.limit_memory = study, limit
    print(f"ไล่ {total} แบบ · คำนวณ {now['calls']} ครั้ง"); [print("FAIL", x) for x in bad[:20]]; print("FLOW", "FAIL" if bad else "PASS", len(bad)); return 1 if bad else 0


def path():
    """ทั้งสายจริง run29.whole → ไฟล์ผล → candidates บนราคาจำลองชุดเล็ก (r29_worth_plan.md §8 ข้อ 10): ตั้งให้สองสูตรมีกำไรจริงแต่ต่ำกว่าเส้นล้าง 2% เดิม → ต้องอยู่ในตารางและวินเลือกได้ · ทุกระบบรวมที่ไม่มีไม้ต้องมีคำตอบครบ
    โค้ดผิดโดยตั้งใจ (ใส่เงื่อนไขเดิมกลับ) ต้องทำให้ตก · ที่แทนด้วยของปลอม: ราคา ผลข้อ ก ของสองสูตร และคำตอบข้อ จ"""
    import inspect
    names = set(sorted(run29.sig_in1.NAMES)[::60]); w = run29.fake_world(3, span=1500); keep = {k: getattr(run29, k) for k in ("table", "late", "goal", "whole", "cells", "solo")}; low = [False]; few = {}; g = globals(); mine = {k: g[k] for k in ("compute", "candidates", "answers")}; bad = []; picked = []
    def table(w, C, extra=True):
        rows, *z = keep["table"](w, C, extra); picked[:] = [r for r in rows if r["way"] == "ตาม" and r["days"] >= 60 and r["net"] > 0 and not r["same"] and not r["report"]][:2]
        for r in picked: r.update(lo39=-.01 if low[0] else .01, hi28=5.)
        for r, m in zip(picked, few.values()): r.update(n=m, days=m)
        return (rows, *z)
    def solo(w, c, r, f): tr = keep["solo"](w, c, r, f); return tr[:r["n"]] if few else tr
    def goal(*a, **k): text, op, three, got = keep["goal"](*a, **k); return text, op, {"1": G5.NO, "2": three["2"], "3": G5.YES}, got
    def wrong(fn, a, b, space): src = inspect.getsource(fn); assert src.count(a) == 1, (a, src.count(a)); D = dict(space); exec(src.replace(a, b), D); return D[fn.__name__]
    def tried(whole=None, also=(), apart=False, less=()):
        """เดินทั้งสายหนึ่งครั้ง เขียนเป็นผลของทั้งสามราคา · apart = ราคาอื่นเดินแยก และสองสูตรนั้นพิสูจน์กำไรไม่ได้แต่เฉลี่ยบวก · less = จำนวนไม้ที่เหลือของสองสูตรนั้นที่ราคาอื่น → (รายชื่อจาก candidates ตัวจริงและตัวใน also), ระบบรวม, ข้อความ"""
        run29.table, run29.goal, run29.late, run29.cells = table, goal, lambda *a, **k: [1., 1., 1.], lambda w, learners=(), n=None: keep["cells"](w, learners, names); run29.whole = whole or keep["whole"]; run29.solo = solo; g["answers"] = lambda *a: []; once = {}
        def compute(args, fake, quick, say, d, more=()):
            k = apart and bool(more); low[0] = k; few.clear(); few.update(enumerate(less) if k else ())
            if k not in once: once[k] = (w, *run29.whole(w, (), say, d, more if k else ())[:4])
            return once[k]
        g["compute"] = compute
        with tempfile.TemporaryDirectory() as T:
            for n, _ in PRICES: os.mkdir(os.path.join(T, n)); one([], os.path.join(T, n), dict(field="ราคาจำลอง", quick=True, fake=[3, 0.]), also=proven(T, n))
            L = [{y[4] for y in f(T) if y[4]} for f in (mine["candidates"], *also)]; report(T, lambda x: None, True); told = open(os.path.join(home(T, "ฐาน"), "goal.txt"), encoding="utf-8").read(); bad.extend(["ข้อความตัววัดเดิมยังมีคำตัดสิน หรือไม่ได้ตรวจข้อความจริง"] if "ตัววัดเดิม ใช้ดูประกอบ" not in told or any(x in told for x in ("อยู่รอด: ", "รวม: ", "(ใช้ตัดสิน)")) else []); S = json.load(open(os.path.join(home(T, "ฐาน"), "systems.json"), encoding="utf-8"))["systems"]; text = open(os.path.join(home(T, "ฐาน"), "goal.txt"), encoding="utf-8").read(); return L, S, text, table_of(home(T, "ต่ำ25"))
    try:
        (got, loose), S, text, _ = tried(also=[wrong(mine["candidates"], 'if not r["worth"]: continue', 'if not r["worth"] or json.loads(r["goal"])["1"] != G5.YES: continue', g)]); want = {(r["name"], r["way"]) for r in picked}; low = [r["lo39"] < core.SURVIVE * r["sd"] ** 2 for r in picked]; print("ตั้งไว้", sorted(want), "ต่ำกว่าเส้นเดิม", low, "\nได้", sorted(got)); bad += [] if len(want) == 2 and all(low) else ["ตั้งสูตรทดสอบไม่ได้"]; bad += [] if got == want else ["สูตรที่กำไรจริงหายจากตาราง"]
        for k in run29.SYSTEMS: r = S[k]["worth"]; print(k, "ไม้", r["n"], worth.first_line(r)[:200]); bad += [] if set(r) >= {"n", "real", "chance", "short", "starts", "steady", "income", "group", "ruin"} and f"ระบบ {k}\n**" in text else [f"ระบบ {k} ไม่มีคำตอบครบ"]
        bad += [] if any(S[k]["worth"]["n"] == 0 for k in run29.SYSTEMS) else ["ไม่มีระบบที่ไม่มีไม้ให้ตรวจ"]
        try: tight = tried(wrong(keep["whole"], "    for r in good:\n", "    for r in [r for r in good if r['lo39'] >= core.SURVIVE * r['sd'] ** 2]:\n", vars(run29)))[0][0]
        except SystemExit as e: tight = f"หยุด {e}"
        apart = tried(apart=True); far = json.loads(next(r for r in apart[3] if (r["name"], r["way"]) in want)["worth"]); print("ราคาอื่นพิสูจน์กำไรไม่ได้: ได้", sorted(apart[0][0]), far["real"], far["late"], far["skip"]); bad += [] if apart[0][0] == want and far["real"] == "บอกไม่ได้" and far["late"] == 1. and far["skip"] == worth.UNSEEN else ["สูตรที่ราคาอื่นพิสูจน์ไม่ได้หายจากตาราง"]
        thin_ = tried(apart=True, less=(1, 5)); left = [(int(r["n"]), json.loads(r["worth"])["days"] < 30) for r in thin_[3] if (r["name"], r["way"]) in want]; print("ราคาอื่นเหลือ 1 และ 5 ไม้: ได้", sorted(thin_[0][0]), left); bad += [] if thin_[0][0] == set() and sorted(left) == [(1, True), (5, True)] else ["สูตรที่เหลือไม้น้อยที่ราคาอื่น"]
        try: blind = tried(wrong(keep["whole"], '        elif (r["name"], r["way"]) in also and r["n"]: r["late"]', '        elif False: r["late"]', vars(run29)), apart=True)[0][0]
        except (SystemExit, TypeError) as e: blind = f"หยุด {e}"
        for name, x in (("whole ไม่คิดเข้าช้าของสูตรใน also", blind), ("whole กรองด้วยเส้นเดิม", tight), ("candidates ต้องผ่านข้อ 1", loose)): print("โค้ดผิด", name, "จับได้" if x != want else "จับไม่ได้"); bad += [] if x != want else [name]
    finally: [setattr(run29, k, v) for k, v in keep.items()]; g.update(mine)
    print("PATH", "FAIL" if bad else "PASS", bad or ""); return 1 if bad else 0


def together_test(part=""):
    """เดินพร้อมกันต้องได้ผลเท่าเดินทีละรอบทุกค่า บนราคาจำลองชุดเล็กและช่องส่วนหนึ่ง · ผลที่สลับรอบหรือสลับน้ำหนัก ลูกที่ล้ม และไฟล์ stop ต้องถูกจับ · ข้อที่ลูกล้มใน answers ต้องถูกจดแล้วทำข้อถัดไป
    part = same | thin | swap | quick | fail แยกรันพร้อมกันได้ · ว่าง = ทั้งหมด"""
    import copy
    t0 = time.time(); bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n, f"· {time.time() - t0:.0f} วินาที", flush=True), bad.extend([] if c else [n])); w = run29.fake_world(1, effect=.15, span=1150); keep = {k: getattr(run29, k) for k in ("cells", "table", "weights", "system")}; get = apart.Walks.get; back = os.getcwd(); old = os.environ.get("GA1_WALKS"); seen = defs.SEEN21
    A = keep["cells"](w, (), set(sorted(run29.sig_in1.NAMES)[::60])); few = [c for k, c in enumerate(A) if k % 9 == 0 or c["row"] in seen]; few = [dict(c, id=k, **({"same": True} if k % 3 == 0 else {})) for k, c in enumerate(few)]; made = keep["table"](w, few); defs.SEEN21 = (*seen, 235)      # ช่อง same และช่องที่ปิดมีมากพอให้น้ำหนักสี่ชุดต่างกันจริง
    run29.cells = lambda *a, **k: [dict(c) for c in few]; run29.table = lambda *a, **k: (copy.deepcopy(made[0]), *made[1:]); intact = lambda: run29.system is keep["system"] and run29.weights is keep["weights"]; print("ช่อง", len(few), "จาก", len(A), f"· {time.time() - t0:.0f} วินาที", flush=True)
    def deep(x): return [deep(y) for y in (sorted(x.items(), key=repr) if isinstance(x, dict) else x)] if isinstance(x, (dict, list, tuple)) else x.tobytes() if hasattr(x, "tobytes") and getattr(x, "ndim", 0) else repr(x)
    def go(d, thin=False, n=0, check=False):
        """→ (ผลของ whole, บรรทัดที่พิมพ์ไม่รวมเวลา, ไฟล์ใน keep)"""
        os.mkdir(d); say = []; os.environ["GA1_WALKS"] = str(n)
        with together(d, thin, check) if n else contextlib.nullcontext(): r = run29.whole(w, (), lambda x: say.append(re.sub(r"\d+ วินาที", "", x)), os.path.join(d, "keep"), (), thin)
        return deep(r), say, {os.path.relpath(os.path.join(a, f), d): open(os.path.join(a, f), "rb").read() for a, _, F in os.walk(os.path.join(d, "keep")) for f in F}
    def fails(name, kind, word, **k):
        try: go(os.path.join(T, name), **k); ok(f"{name}: ต้องหยุด", False)
        except (Exception, SystemExit) as e: ok(f"{name}: {type(e).__name__} {str(e)[:160]}", type(e) is kind and word in str(e))
        ok(f"{name}: คืนฟังก์ชันเดิมและไม่มีโฟลเดอร์ค้าง", intact() and not glob.glob(os.path.join(T, name, "walks_*")))
    def swapped(f): return lambda self, k: get(self, self.jobs.index(z) if (z := f(self.jobs[k])) in self.jobs else k)
    with tempfile.TemporaryDirectory(dir=back) as T:
        try:
            for thin, total in ((False, 30), (True, 26)):
                if part not in ("", "thin" if thin else "same"): continue
                all_ = {}; run29.system = lambda w, C, x, which, *a: all_.setdefault((which, len(all_)), keep["system"](w, C, x, which, *a)); a = go(os.path.join(T, f"one{thin}"), thin); run29.system = keep["system"]; R = [repr(v[0]) for v in all_.values()]; print("ไม้ต่อรอบ", [(k[0], len(v[0])) for k, v in all_.items()], "ไฟล์", len(a[2]), flush=True)
                ok(f"ทุกรอบมีไม้ และไม้ต่างกันทุกรอบ จึงจับการสลับได้ทุกคู่ (thin={thin}) {len(set(R))} จาก {len(R)}", len(R) == len(set(R)) == total and all(v[0] for v in all_.values()))
                for n, check in ((1, True), (4, True), (30, False)):                                          # 1 = ลูกตัวเดียวรับทุกงาน · 30 = ลูกส่วนใหญ่ได้รอบเดียว จึงเริ่มจาก cache ว่าง
                    d = os.path.join(T, f"many{thin}{n}"); most = quick.MOST, quick.KEEP; quick.MOST, quick.KEEP = (5, 3) if n == 4 else most; b = go(d, thin, n, check); quick.MOST, quick.KEEP = most; lines = open(os.path.join(d, "walks.txt"), encoding="utf-8").read(); ok(f"thin={thin} {n} process ตรงทุกค่า: ผล {a[0] == b[0]} บรรทัด {a[1] == b[1]} ไฟล์ {a[2] == b[2]}", a == b); ok(f"เดิน {total} รอบ และเทียบ {2 * check} รอบ", lines.count(" ไม้ · ") == total + 2 * check and lines.count("ตรงกับโค้ดเดิม") == 2 * check and intact())
            if part in ("", "swap"):
                base = go(os.path.join(T, "base")); both = (True, True); kinds = {"ช้า 1 กับ 2 นาที": lambda j: (*j[:2], {1: 2, 2: 1}.get(j[2], j[2]), j[3]), "ถือต่อกับสลับ": lambda j: j if j[3] == both else (*j[:3], j[3][::-1]), "น้ำหนักสองชุดของรอบที่ไม่ได้เดินเทียบ": lambda j: j if j[2] == 0 else (j[0], not j[1], *j[2:]), "น้ำหนักสองชุดของรอบปิดช่อง A": lambda j: j if j[0] != "A" or j[2] else (j[0], not j[1], *j[2:])}
                for name, f in kinds.items(): apart.Walks.get = swapped(f); c = go(os.path.join(T, name), n=6); ok(f"สลับ{name} ต้องเห็นว่าต่าง", base[0] != c[0])
                apart.Walks.get = lambda self, k: (lambda z: (*z[:2], [], *z[3:]))(get(self, k)); ok("ไม่ส่ง log ของ S กลับ ต้องเห็นว่าต่าง", base[0] != go(os.path.join(T, "log"), n=6)[0])
                apart.Walks.get = swapped(lambda j: (j[0], not j[1], *j[2:]) if j[2] == 0 and j[3] == both else j); fails("สลับน้ำหนักสองชุด", RuntimeError, "ไม่ตรงกับโค้ดเดิม", n=6, check=True)
                apart.Walks.get = swapped(lambda j: ({"S": "B", "B": "S"}.get(j[0], j[0]), *j[1:])); fails("สลับ S กับ B", RuntimeError, "ไม่ตรงกับโค้ดเดิม", n=6, check=True); apart.Walks.get = get
            if part in ("", "quick"):
                run29.weights = lambda *a, **k: {y: (m * 0, h) for y, (m, h) in keep["weights"](*a, **k).items()}
                a = go(os.path.join(T, "none1")); b = go(os.path.join(T, "none4"), n=4, check=True); run29.weights = keep["weights"]; lines = open(os.path.join(T, "none4", "walks.txt"), encoding="utf-8").read(); ok(f"ไม่มีช่องใดมีกำไรคาด ทุกรอบไม่มีไม้ ต้องจบตามปกติและตรงกับโค้ดเดิม {lines.count(' · 0 ไม้ · ')}", a == b and lines.count(" · 0 ไม้ · ") == 32)
                for name, k, v in (("คีย์ของเมทริกซ์มีแค่จำนวนเสียง", "key", len), ("สองช่องใช้ไฟล์สถานะเดียวกัน", "name", lambda c, v: f"{c // 2}_{v}")):
                    good = getattr(quick, k); setattr(quick, k, v)
                    try: fails(name, RuntimeError, "ไม่ตรงกับโค้ดเดิม", n=6, check=True)
                    finally: setattr(quick, k, good)
                on = quick.Quick.on; quick.Quick.on = lambda self, fast: on(self, True)
                try: fails("งานเทียบที่ยังใช้ทางลัด", RuntimeError, "งานเทียบใช้ทางลัด", n=1, check=True)
                finally: quick.Quick.on = on
            if part in ("", "fail"):
                def broken(how):
                    def system(w, C, x, which, *a):
                        if which == "B": os._exit(9) if how == "exit" else open("stop", "w").close() if how == "stop" else (_ for _ in ()).throw(ValueError("ตั้งใจ"))
                        return keep["system"](w, C, x, which, *a)
                    return system
                os.chdir(T)
                for how, kind, word in (("exit", RuntimeError, "exit [9"), ("raise", RuntimeError, "ValueError: ตั้งใจ"), ("stop", SystemExit, "stop")):
                    run29.system = mine = broken(how); intact = lambda: run29.system is mine and run29.weights is keep["weights"]; fails(f"ลูกล้มแบบ {how}", kind, word, n=9)
                os.chdir(back); run29.system = keep["system"]; study = maths.study; maths.study = lambda w, C, rows, G, N, S, p, system="": [(p[0], [str(apart.Pool(3).map(lambda x: os._exit(9) if p[0] == "force" and x == 2 else x, range(4)))], 0.)]
                try: r = answers(None, None, None, None, None, {"B": ({}, [])}, "ทดสอบ", os.path.join(T, "maths.txt"), lambda x: None, ["habit", "force", "exit"])
                finally: maths.study = study
                text = open(os.path.join(T, "maths.txt"), encoding="utf-8").read(); ok("ลูกของข้อหนึ่งล้ม: จดข้อนั้นแล้วทำข้อถัดไป", r == ["force"] and "== จบ exit" in text and "== ล้ม force" in text)
        finally: apart.Walks.get = get; [setattr(run29, k, v) for k, v in keep.items()]; defs.SEEN21 = seen; os.chdir(back); os.environ.pop("GA1_WALKS", None); os.environ.update({"GA1_WALKS": old} if old else {})
    print("TOGETHER", part or "ครบ", "FAIL" if bad else "PASS", bad or ""); return 1 if bad else 0


def power(args, out):
    import numpy as np
    w = real.world(*args); by = {}; C = run29.cells(w, tuple(learn.RUN)); [by.setdefault(r["row"], []).append(r) for r in run29.power(w, C)]
    L = ["ที่มาของทุกเลข: จำนวนไม้และความแกว่งของทองจริงปี 2012–2020 เฉลี่ยสองฝั่ง · ไม่มีกำไรหรือทิศ · หน่วยดอลลาร์ต่อไม้ 0.01 lot", "กำไรเล็กสุดที่จับได้ = กำไรสุทธิจริงที่ใบนี้จะเห็นว่ามีกำไรใน 80% ของครั้ง · เล็กกว่านี้มีโอกาสสูงที่จะได้คำตอบ \"บอกไม่ได้\" · ห้ามใช้ตารางนี้ตัดแถวออก", "", "| แถวสมุด | ช่อง | ไม้ต่อปี (ค่ากลาง) | จับได้เล็กสุดของช่องที่ดีสุด | ค่ากลางของช่อง | รายได้ต่อปีที่กำไรเล็กสุดนั้น (ค่ากลาง $) | ช่องที่ไม้น้อยกว่า 30 วัน |", "|---|---|---|---|---|---|---|"]
    for k in sorted(by):
        q = by[k]; ok = [r for r in q if r["days"] >= 30 and np.isfinite(r["find"])]; m = lambda n: float(np.median([r[n] for r in ok])); L.append(f"| {k} | {len(q)} | " + (f"{np.median([r['n'] / r['years'] for r in ok]):.0f} | {min(r['find'] for r in ok):.2f} | {m('find'):.2f} | {np.median([r['find'] * r['n'] / r['years'] for r in ok]):.0f}" if ok else " | | | ") + f" | {len(q) - len(ok)} |")
    maths.FIND.clear(); [None for _ in maths.study(w, C, None, None, None, (), ("slope", "exit", "scale"), exit=dict(groups=(False,)))]; L += ["", "## คำถามเปรียบเทียบ (321 283 295 301 333): ขนาดเล็กสุดที่จับได้ 80% · ไม่พิมพ์ผลหรือทิศ", "", "| คำถาม | ขนาดเล็กสุด |", "|---|---|"] + [f"| {n} | {v:.3f} |" for n, v in maths.FIND] + ["", "กลุ่ม \"เฉพาะช่องที่ปีก่อนหน้าคาดว่าได้เกินต้นทุน\" (283 295 301) คัดจากกำไร จึงบอกขนาดหลังเปิดผลเท่านั้น"]
    open(out, "x", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L)); return 0


def spawn(k, *a): return subprocess.run([sys.executable, "-B", os.path.abspath(__file__), *a], env=dict(os.environ, R29_PRICE=repr(BASE * k), PYTHONUTF8="1")).returncode


def run(args, out, fake=None, quick=False, st=None):
    begin(out, args, fake, quick, st)
    for n, k in PRICES: os.mkdir(os.path.join(out, n)); s = time.time(); r = spawn(k, "_one", *args, out, n); print(f"ราคา {n} exit {r} · {time.time() - s:.0f} วินาที", flush=True)
    return 3 if report(out, quick=quick) else 0                                                              # 3 = มีสิ่งที่ยังไม่ได้คำตอบ · ราคาอื่นและข้ออื่นทำต่อแล้ว


def redo(args, out, n, what):
    j = started(out, args); proven(out, n); lost = [x for m, x in missing(out, j["quick"]) if m == n]; want = what.split(","); table = "ตารางหลัก" in lost
    if n not in dict(PRICES) or (want != ["ตารางหลัก"] if table else not set(want) <= set(lost)): print(f"STOP ทำต่อได้เฉพาะสิ่งที่ขาดของราคา {n}: {'ตารางหลัก' if table else lost}"); return 1
    d = os.path.join(out, f"redo_{len(glob.glob(os.path.join(glob.escape(out), 'redo_*'))) + 1:02d}_{n}"); os.mkdir(d); r = spawn(dict(PRICES)[n], "_redo", *args, out, n, d, "" if table else what); print(f"ทำต่อราคา {n} exit {r}", flush=True); report(out, lambda x: None, j["quick"], os.path.join(d, "report.md")); return r


def main(a):
    if a[:1] == ["freeze"] and len(a) == 7: json.dump(state(a[1:6]), open(a[6], "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1); print("จดแล้ว", a[6]); return 0
    if a[:1] == ["power"] and len(a) == 7: run29.limit_memory(GB); return power(a[1:6], a[6])
    if a[:1] == ["fake"] and len(a) in (9, 10) and a[9:] in ([], ["quick"]): return run(a[1:6], a[6], [int(a[7]), float(a[8])], bool(a[9:]))
    if a[:1] == ["_one"] and len(a) == 8: j = started(a[6]); run29.limit_memory(GB); return 3 if one(a[1:6], os.path.join(a[6], a[7]), j, also=proven(a[6], a[7])) else 0
    if a[:1] == ["_redo"] and len(a) == 10: j = started(a[6]); run29.limit_memory(GB); return 3 if one(a[1:6], a[8], j, [d for d in folders(a[6], a[7]) if d != a[8]], a[9].split(",") if a[9] else None, proven(a[6], a[7])) else 0
    if a[:1] == ["redo"] and len(a) == 9: return redo(a[1:6], *a[6:])
    if a[:1] == ["thin"] and len(a) == 9: run29.limit_memory(GB); return thin(a[1:6], a[6], int(a[7]), a[8])
    if a[:1] == ["chance"] and len(a) == 2: return chances(a[1], int(os.environ.get("GA1_REPS", 0)))
    if a == ["--selftest"]: return selftest()
    if a == ["--table"]: return table_test()
    if a == ["--flow"]: return flow()
    if a == ["--path"]: return path()
    if a[:1] == ["--together"] and a[1:] in ([], ["same"], ["thin"], ["swap"], ["quick"], ["fail"]): return together_test(*a[1:])
    if a[:1] == ["test"] and len(a) == 7:
        want, got = json.load(open(os.path.join(ROOT, FREEZE), encoding="utf-8")), state(a[1:6]); bad = [f"{k}: {x}" for k in want for x in (sorted(set(want[k].items()) ^ set(got[k].items())) if isinstance(want[k], dict) else [(want[k], got[k])] if want[k] != got[k] else [])]
        if bad or set(want) != set(got) or market.PRICE != BASE: print("STOP ไม่ตรง freeze.json", bad[:10]); return 1
        return run(a[1:6], a[6], st=got)
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
