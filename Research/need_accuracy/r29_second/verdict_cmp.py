"""verdict_cmp.py runs <โฟลเดอร์รวมที่มี start.json> <ฐาน|ต่ำ25|สูง25> <ระบบที่เลื่อนกำไร เช่น S,A0> <slip.csv> <5 data paths>   (รันใน r29/ · R29_PRICE = ราคาของโฟลเดอร์นั้น · ทองจริงหรือราคาจำลองอ่านจาก start.json)
verdict_cmp.py extra <slip.csv> <5 data paths>      กรณีที่เพิ่มหลัง MB-306–309 · ไม้สุ่ม ไม่ต้องมีผลซ้อม
verdict_cmp.py stored <slip.csv>      runs บนโฟลเดอร์ที่ทำเอง: ระบบที่มี 0 ไม้, 1 ไม้, ไม่ถึง 30 วัน และไม้มาก (MB-385) · แก้ไฟล์ผลให้ผิดแล้วต้องถูกจับ
verdict_cmp.py final [ไฟล์เก็บผลดิบทุกแบบ]      แผน 8.20: คำตัดสินของโค้ดหลัก (run29.judge, worth, goal_measure) เทียบโปรแกรมแยก judge_s.py บนไม้ชุดเดียวกัน
ไม้จากการซ้อม: หกระบบ + สูตรเดี่ยวใน keep/ · แล้วเลื่อนกำไรให้ทุกเส้นถูกข้าม · C จริงไม่ถูกเก็บ จึงใช้ไม้ของอีกระบบแทนในส่วนไม้ที่ข้าม · ตัวย่อการสุ่มโอกาสทุนหมดถูกลดรอบ เพราะไม่ได้เทียบ"""
import collections, csv, glob, itertools, json, os, shutil, sys, tempfile, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.getcwd(), HERE]; os.environ["ALT"] = "brokefull=1,why=1,soloday=1"
import run29 as U, worth as V, judge_s as J
G = U.GOAL; TOL, BAD, SEEN = 1e-6, [], collections.Counter(); PAIR = dict(S="A", B="A", A="S", S0="A0", B0="A0", A0="S0")
WORD = {V.REAL: J.REAL, U.SAME: J.SAME, "ไม่มีกำไร": J.LOSS, "ไม่มีระบบรวม (ไม่มีไม้)": J.NONE, G.YES: J.PASS, G.NO: J.FAIL, G.UNK: J.UNKNOWN, "ไม่มีไม้": J.NOTRADE, V.UNSEEN: J.UNCHECKED}
word = lambda x: J.UNKNOWN if str(x).startswith("บอกไม่ได้") else WORD.get(x, x); NAMES = dict(zip((*V.VOL, *V.TREND), J.GROUPS))
mins = lambda s: int(np.datetime64(s, "m").astype(int))


def near(a, b, tol=TOL):
    if isinstance(a, (dict, list, tuple, str)) or isinstance(b, (dict, list, tuple, str)): return False      # ฝั่งหนึ่งมีคำตอบ อีกฝั่งไม่มี = ต่าง ไม่ใช่ล้ม
    a, b = (np.nan if x is None else float(x) for x in (a, b)); return a == b or np.isnan(a) and np.isnan(b) or np.isfinite(a) and np.isfinite(b) and abs(a - b) <= tol * max(1, abs(a))


def check(name, pairs, tol=TOL):
    d = [(k, a, b) for k, a, b in pairs if not (near(a, b, tol) if isinstance(a, (int, float, np.number, type(None))) and not isinstance(a, bool) else a == b)]; SEEN["ชุด"] += 1; SEEN["ค่า"] += len(pairs)
    if d: BAD.append(name); print("ต่าง", name, d[:6], flush=True)
    return not d


def table(p, price=None):
    r = list(csv.DictReader(open(p, encoding="utf-8"))); return np.array([(mins(x["entry"]), mins(x["exit"]), int(x["side"]), *(float(x[c]) for c in ("pnl", "worst", "cost", "stop", "price", "lot"))) for x in r], float).reshape(-1, 9)


def opps(p): return [(mins(x["start"]), mins(x["end"]), 1 if x["why"].strip() else 0) for x in csv.DictReader(open(p, encoding="utf-8"))]


def whys(p): return [(mins(x["start"]), mins(x["end"]), x["why"]) for x in csv.DictReader(open(p, encoding="utf-8")) if x["why"].strip()]


def money(w, r, first):
    """ค่าของ worth.assess → คู่เทียบ"""
    k = [(x, w[x], r[x]) for x in ("starts", "short", "broke", "low_closed", "low_stop", "steady", "each", "untagged")] + [("y1", list(w["y1"]), list(r["y1"])), ("y5", list(w["y5"]), list(r["y5"])), ("other", [tuple(x) for x in w["other"]], [tuple(x) for x in r["other"]]), ("full", len(w["full"]), r["full"]), ("pays", V.pays(w["n"], w["income"][0], w["income"][2], 15), {J.PAYS: V.PAYS, J.PAYSNOT: V.NOTPAY, J.PAYSUNKNOWN: V.MAYBE}[r["pays"]])]
    k += [(f"ปี {y}", v, r["years"][int(y)]) for y, v in w["years"].items()] + [(f"รายได้ {i}", a, b) for i, (a, b) in enumerate(zip(w["income"], r["income"]))]
    for g, v in w["group"].items(): q = r["group"][NAMES[g]]; k += [(f"{g} {x}", v[y], q[x]) for x, y in (("n", "n"), ("days", "days"), ("said", "said"))] + ([(f"{g} {x}", v[x], q[x]) for x in ("net", "lo", "hi")] if v["days"] >= 30 else []); SEEN[f"สภาวะ {v['said']}"] += 1
    for x in ("steady",): SEEN[w[x]] += 1
    SEEN[V.pays(w["n"], w["income"][0], w["income"][2], 15)] += 1; SEEN["ทุนเคยหมด" if w["short"] else "ทุนไม่เคยหมด"] += 1; return k


class Main:
    """คำตอบของโค้ดหลักสำหรับไม้ชุดหนึ่ง พร้อมค่าภายในที่ judge ไม่ได้คืน"""
    def __init__(self, w, slip):
        self.w, self.fill, self.tags = w, U.Fill(w), V.Tags(w); real, cap, edge = G.measure, G.capture, U.edge; self.caps, self.edges = [], []
        G.measure = lambda p, l, *a, **k: real(p, l, n=4, outer=2, inner=2)
        G.capture = lambda *a: self.caps.append(cap(*a)) or self.caps[-1]
        U.edge = lambda *a: self.edges.append(edge(*a)) or self.edges[-1]
    def __call__(self, tr, late, same, shadow, unsaid=False, miss=None, asked=None, part=None):
        import in1_system as I
        w, d = self.w, tempfile.mkdtemp(); self.caps.clear(); self.edges.clear(); real = I.chances
        def blank(*a, **k): op = real(*a, **k); i = next(i for i, x in enumerate(op) if x[3]); return [(*x[:3], "") if j == i else x for j, x in enumerate(op)]
        if unsaid: I.chances = blank
        if part: I.chances = lambda *a, **k: part(real(*a, **k))
        try: s = dict(U.score(w, tr), late=[late]); r = U.judge(w, tr, miss or {}, s, asked=asked, shadow=shadow, fill=self.fill, C=[dict(same=same)], folder=os.path.join(d, "k_"), tags=self.tags)
        finally: I.chances = real
        f = [table(os.path.join(d, "k_" + n, "trades.csv")) if tr else np.zeros((0, 9)) for n in ("39", "28")]; op = opps(os.path.join(d, "k_39", "opps.csv")) if tr else []; self.why = whys(os.path.join(d, "k_39", "opps.csv")) if tr else []; shutil.rmtree(d); return s, r, f, op, list(self.caps), list(self.edges)


def one(M, D, name, tr, late, same, shadow, own=False, unsaid=False, miss=None, asked=None, part=None):
    s, r, (f39, f28), op, caps, edges = M(tr, late, same, shadow, unsaid, miss, asked, part); w = r["worth"]; T = M.w.t; six = lambda q: np.array([(T[y[0]], T[y[1]], *y[2:6]) for y in q], float).reshape(-1, 6)
    run = dict(name=name, tr=six(tr), file39=f39, file28=f28, opp=op, late=late, same=int(same), shadow=six(shadow), unseen=None); run["unseen"], rows = J.not_seen(f39, [x[:2] for x in op], miss or {}, asked); run["unseen"] = [m for m in run["unseen"] if m in {x[0] for x in M.why}] if unsaid else run["unseen"]; q = J.judge(D, run, own=own); k = [("real", word(r["real"]), q["real"]), ("n", w["n"], q["n"]), ("days", w["days"], q["days"])]
    if not unsaid: k += [("เหตุของทุกโอกาสที่ไม่เข้า", M.why, rows)]
    if len(tr) > 1: k += [(x, s[x], q[x]) for x in ("gross", "net", "low", "se")]
    if len(tr) > 1 and s["days"] >= 30: k += [(x, r[x], q[x]) for x in ("lo39", "hi28", "find")]
    k += money(w, q, 2015) + [("chance", word(w["chance"]), q["chance"]["said"]), ("skip", word(w["skip"]), q["skip"]["said"])]
    for c, z in zip(caps, ("39", "28")): k += [(f"โอกาส {z} {x}", c[y], q["chance"][z][x]) for x, y in (("entered", "entered"), ("unsaid", "unsaid"), ("weeks", "weeks"), ("lo", "lo"), ("hi", "hi"), ("trades", "used"))][:5] + [(f"โอกาส {z} ไม้", len(c["used"]), q["chance"][z]["trades"])]
    if own and caps:
        for c, z in zip(caps, ("39", "28")):
            a, b = q["chance"][z]["own"]; far = .3 * (c["hi"] - c["lo"]) / 3.29; print(name, z, "สุ่มเอง", round(a - c["lo"], 4), round(b - c["hi"], 4), "ยอมได้", round(far, 4), flush=True); k += [(f"สุ่มเอง {z}", True, abs(a - c["lo"]) <= far and abs(b - c["hi"]) <= far)]
    m = w.get("miss") or {}; k += [("ไม้ที่ข้าม", m.get("n", 0), q["skip"]["n"] or 0)] + ([(f"ข้าม {x}", m[x], q["skip"][x]) for x in ("lo", "hi", "find") if np.isfinite(m[x])] if m.get("n") else [])
    if len(edges) == bool(m.get("n")) + 2:
        for z, e in zip(("with_", "against"), edges[-2:]): k += [(f"ลอง {z} n", e[0], q["skip"][z]["n"])] + ([(f"ลอง {z} {x}", e[i], q["skip"][z][x]) for i, x in ((1, "lo39"), (2, "hi28"), (3, "find"))] if np.isfinite(e[1]) else []); SEEN["ลองตามและสวน"] += bool(np.isfinite(e[1])); SEEN[f"ลองแล้วขอบล่างเกินศูนย์ {z}"] += bool(e[1] > 0)
    else: SEEN["ไม่ลอง"] += 1; k += [("ไม่ลอง", None, q["skip"]["with_"])]
    for a, b in (("กำไรจริง", word(r["real"])), ("โอกาส", word(w["chance"])), ("ข้าม", word(w["skip"]))): SEEN[f"{a}: {b}"] += 1
    check(name, k); return run, r


def kept(src, k, n, many):
    """ไม้ที่เก็บใน keep/ · โค้ดหลักไม่เขียนโฟลเดอร์ให้ระบบที่ไม่มีไม้ แต่ระบบที่มีไม้ต้องมีไฟล์"""
    p = os.path.join(src, "keep", f"{k}_{n}", "trades.csv")
    if not many and not os.path.exists(p): return np.zeros((0, 9))
    return table(p)


def runs(out, price, moved, slip, *data, w=None):
    import real
    start = json.load(open(os.path.join(out, "start.json"), encoding="utf-8")); src = next((d for d in (os.path.join(out, price), *sorted(glob.glob(os.path.join(glob.escape(out), f"redo_*_{price}")))) if os.path.exists(os.path.join(d, "systems.json"))), None)
    if src is None: raise SystemExit(f"STOP ไม่มีตารางหลักของราคา {price}")
    print("ที่มา:", start["field"], "·", os.path.basename(src), flush=True)
    os.environ["SLIP"] = os.path.abspath(slip); z = time.time(); say = lambda *a: print(*a, round(time.time() - z), "วินาที", flush=True); w = w or real.world(*data, fake=start["fake"]); M = Main(w, slip); got = json.load(open(os.path.join(src, "systems.json"), encoding="utf-8")); assert got["field"] == start["field"] and abs(got["price"] - U.PRICE) < 1e-9, "ราคาหรือที่มาไม่ตรงโฟลเดอร์"
    D = J.Data(dict(t=w.t, P=w.P, price=U.PRICE, years=(2015, 2021), sp=w.sp, hours=w.hours)); say("โลกพร้อม", len(w.t), "แท่ง ราคา", U.PRICE); S = {k: [] for k in U.SYSTEMS}
    for r in csv.reader(open(os.path.join(src, "trades.csv"), encoding="utf-8-sig")):
        if r[1] in S: S[r[1]].append((int(r[2]), int(r[3]), int(r[4]), float(r[5]), float(r[6]), float(r[7])))
    for k, v in S.items():
        a = np.array(v, float).reshape(-1, 6); i, x = (np.searchsorted(w.t, a[:, c].astype(np.int64)) for c in (0, 1)); assert (w.t[i] == a[:, 0]).all() and (w.t[x] == a[:, 1]).all(); stop = kept(src, k, "39", len(a))[:, 6]; assert len(stop) == len(a), f"จำนวนไม้ของระบบ {k} ใน keep ไม่เท่า trades.csv"; assert got["systems"][k]["n"] == len(a), f"จำนวนไม้ของระบบ {k} ใน systems.json ไม่เท่า trades.csv"
        S[k] = [(int(p), int(q), int(b[2]), *b[3:], 0, 0., 0., 0., float(h)) for p, q, b, h in zip(i, x, v, stop)]
    move = lambda tr, d: [(*y[:3], y[3] + d, y[4] + d, y[5] + d, *y[6:]) for y in tr]
    for k, tr in S.items():
        old = got["systems"][k]; late, sh = old["late"][0], S[PAIR[k]]; run, r = one(M, D, k, tr, late, False, sh, own=True); a, b = old["worth"], r["worth"]                            # ค่าที่คิดใหม่ต้องเท่ากับที่การซ้อมเก็บไว้
        check(k + " เทียบผลซ้อมที่เก็บไว้", [(x, old[x], r[x]) for x in ("n", "days", "net", "lo39", "hi28", "find") if x in old and x in r] + [("มีขอบล่าง", "lo39" in old, "lo39" in r)] + [("กำไรจริง (ถือ same เท่ากับกำไรจริง)", word(V.REAL if old["real"] == U.SAME else old["real"]), word(r["real"])), ("lo39", old.get("lo39"), r.get("lo39")), ("chance", a["chance"], b["chance"])] + [(x, str(a[x]), str(json.loads(json.dumps(b[x])))) for x in ("y1", "y5", "short", "broke", "other", "steady", "full")] + [(x, a[x], b[x]) for x in ("low_closed", "low_stop", "each")] + [(g, a["group"][g]["lo"], b["group"][g]["lo"]) for g in a["group"]])
        for n, q in (("39", run["file39"]), ("28", run["file28"])): old_ = kept(src, k, n, len(tr)); far = np.abs(q - old_).max(0, initial=0.) if q.shape == old_.shape else np.full(9, np.inf); print(k, "ไฟล์", n, "ต่างสุดต่อช่อง", far.tolist(), flush=True); check(f"{k} ไฟล์ {n}", [("ไม้", True, bool((far <= 2e-6).all()))])                    # stop ที่เก็บไว้มีหกตำแหน่ง แย่สุดจึงปัดต่างได้หลักสุดท้าย
        say("ระบบ", k, r["real"])
        if k not in moved: continue
        E = J.edges(D, run); say("เส้น", len(E)); up = max(-r["lo39"], 0) + 1
        for e, (lo, hi) in E.items():
            for s, d in (("ใต้", lo), ("เหนือ", hi)): one(M, D, f"{k} {e} {s}", move(tr, d), late + d, False, sh)
        say("เลื่อนครบ"); m = r["worth"]["miss"]
        for n, d in (("ล่าง", m.get("lo")), ("บน", m.get("hi"))):
            if d is not None and np.isfinite(d): [one(M, D, f"{k} ไม้ที่ข้าม ขอบ{n} {s:+g}", tr, late, False, move(sh, -d + s)) for s in (-1e-6, 1e-6)]
        one(M, D, k + " ไม่มีไม้ที่ข้าม", tr, late, False, []); one(M, D, k + " ช่อง same", move(tr, up), late + up, True, sh); one(M, D, k + " เข้าช้าไม่กำไร", move(tr, up), -.001, False, sh); one(M, D, k + " ไม่บอกเหตุ", tr, late, False, sh, unsaid=True)
        for step in (10, 100): one(M, D, f"{k} หนึ่งใน {step} ไม้", tr[::step], late, False, sh); one(M, D, f"{k} หนึ่งใน {step} ไม้ กำไร", move(tr[::step], 12), late, False, move(sh, 12))
        day = [int(w.t[y[1]]) // 1440 for y in tr]; far = {v: i for i, v in enumerate(dict.fromkeys(day))}
        for n in (29, 30): one(M, D, f"{k} {n} วัน", move([y for y, v in zip(tr, day) if far[v] < n], 5), late, False, sh)
        for n in (0, 1, 2): one(M, D, f"{k} {n} ไม้", tr[:n], late, False, sh)
        say("กรณีพิเศษครบ")
    n = 0; csv.field_size_limit(10 ** 9)
    for r in csv.DictReader(open(os.path.join(src, "table.csv"), encoding="utf-8-sig")):
        if not r["worth"]: continue
        a = json.loads(r["worth"]); d = os.path.join(src, "keep", f"{r['id']}_{r['way']}_"); f39, f28 = (table(d + x + "/trades.csv") for x in ("39", "28")); first = 2021 - int(float(r["years"])); g = f39[:, 3] + f39[:, 5]; bar = np.searchsorted(w.t, f39[:, 1]); t = np.c_[f39[:, :3], g, f39[:, 3], f28[:, 3]]
        q = J.judge(D, dict(name=r["name"], tr=t, file39=f39, file28=f28, opp=opps(d + "39/opps.csv"), late=a["late"], same=0, shadow=None, unseen=None, solo=dict(first=first, lo39=float(r["lo39"]), hi28=float(r["hi28"]), real=word(r["real"]))), own=False); n += 1
        check(f"สูตรเดี่ยว {r['name']} {r['way']}", [("n", a["n"], q["n"]), ("skip", word(a["skip"]), q["skip"]["said"]), ("chance", word(a["chance"]), q["chance"]["said"]), *money(a, q, first)], 2e-6)                # ไฟล์ไม้เก็บหกตำแหน่ง
    say("สูตรเดี่ยว", n, "ชุด"); print("ไม่ได้เทียบ: ป้าย same และกำไรเมื่อเข้าช้า รับจากผลที่เก็บไว้ · จำนวน same", {k: x.get("same") for k, x in got["systems"].items()}); print("ไม่ได้เทียบ: ไม้ที่ข้ามของทุกระบบ เพราะผลไม่ได้เก็บไม้ของตัวเทียบ C จึงใช้ไม้ของระบบอื่นทดสอบการคำนวณเท่านั้น · จำนวนไม้ที่ข้ามในผล", {k: (x["worth"].get("miss") or {}).get("n", 0) for k, x in got["systems"].items()}); done()


def extra(slip, *data):
    """ไม้สุ่มบนราคาจำลอง: เหตุหลายชนิดหลายนาที · การลองที่ชนะ · 29 และ 30 ของวัน โอกาส และโอกาสที่ไม่เห็น"""
    import real, in1_system as I
    os.environ["SLIP"] = os.path.abspath(slip); w = real.world(*data, fake=(3, .05)); M = Main(w, slip); D = J.Data(dict(t=w.t, P=w.P, price=U.PRICE, years=(2015, 2021), sp=w.sp, hours=w.hours)); g = np.random.default_rng(2027); T = w.t
    def trades(step):
        q = np.arange(U.year0(2015) + int(g.integers(1, step)), U.year0(2021), step); q = q[np.isin(q, T) & w.cap.open(q)]; q = q[q + 60 <= w.cap.next(q)]; M.fill.fixed = False; ok, i, R, _, d = M.fill.raw(q, q + 60, "plain"); v = g.choice([-1, 1], len(i)); a, b = R[1], R[-1]; m = lambda c: np.where(v > 0, a[c], b[c])
        return [(int(p), int(x), int(y), float(u), float(n), float(l), 0, 0., 0., 0., float(h)) for p, x, y, u, n, l, h in zip(i, m(3), v, m(0), m(1), m(2), d)]
    tr, sh = trades(187), trades(211); move = lambda tr, d: [(*y[:3], y[3] + d, y[4] + d, y[5] + d, *y[6:]) for y in tr]; TEXT = ["ไม่มีสัญญาณ", "มีสัญญาณแต่ไม่มีหลักฐานกำไรจากปีก่อน", "ถือไม้อยู่", "กำไรคาดไม่ถึงต้นทุน", "ไม่มีราคาหรือไม่ได้ไม้"]; SEE = TEXT[2]
    one(M, D, "ไม่ส่งเหตุ", tr, .1, False, sh); gone = [x[:2] for x in M.why]
    for seed in range(3):
        h = np.random.default_rng(seed); miss = {}
        for a, z in gone:
            for t in h.choice([a - 1, a, a + 1, a + 20, z - 1, z, z + 1], h.integers(0, 4), replace=False): miss[int(t)] = TEXT[int(h.integers(5))]
        one(M, D, f"เหตุสุ่ม {seed}", tr, .1, False, sh, miss=miss, asked=np.unique(h.integers(gone[0][0], gone[-1][1], len(gone) * 6)))
    a = np.array([x[0] for x in gone]); a = a[a + 60 <= w.cap.next(a)]; b = np.searchsorted(T, a) - 1; c = np.searchsorted(T, T[b] - 4); way = np.where(w.P[3][b] >= w.P[0][c], 1, -1); M.fill.fixed = False; ok, _, R, _, _ = M.fill.raw(a, a + 60, "plain"); f = np.where(way[ok] > 0, R[1][1], R[-1][1]); n = np.where(way[ok] > 0, R[-1][1], R[1][1]); a = a[ok]
    only = lambda keep: {int(x[0]): SEE for x in gone if x[0] not in keep}
    for name, x in (("ตาม", f), ("สวน", n)): one(M, D, f"ลอง{name}แล้วชนะ", tr, .1, False, sh, miss=only(set(a[x > np.quantile(x, .5)].tolist())))
    for m in (29, 30, 31): one(M, D, f"ไม่เห็น {m} โอกาส", tr, .1, False, sh, miss=only(set(a[:: len(a) // m][:m].tolist())))
    def few(m):
        def part(op): k = [i for i, x in enumerate(op) if not x[3]]; k = k[:: len(k) // m][:m]; return [x for i, x in enumerate(op) if x[3] or i in set(k)]
        return part
    say = [one(M, D, f"เข้า {m} โอกาส", move(tr, 12), 12., False, sh, part=few(m))[1]["worth"]["chance"] for m in (29, 30)]; print("29 และ 30 โอกาส", [word(x) for x in say], flush=True); assert [word(x) for x in say] == [J.UNKNOWN, J.PASS], "กรณีนี้ไม่ได้อยู่คนละฝั่งของเส้น 30 โอกาส"
    real_ = {}; day = np.array([T[y[1]] // 1440 for y in tr]); fresh = np.array([bool(w.fresh[y[0]]) for y in tr]); alone = np.unique(day[fresh])[:: 40][:3]; use = fresh | ~np.isin(day, alone); main = np.setdiff1d(day, alone); print("ไม้ชั่วโมงแรก", int(fresh.sum()), "วันที่เหลือเฉพาะไม้ชั่วโมงแรก", len(alone), flush=True); assert len(alone) == 3; main = np.setdiff1d(main, day[fresh])
    for m in (29, 30): keep = set(main[:: len(main) // m][:m].tolist()) | set(alone.tolist()); real_[m] = word(one(M, D, f"ตัดชั่วโมงแรกเหลือ {m} วัน", move([y for y, v, u in zip(tr, day, use) if v in keep and u], 5), 5., False, sh)[1]["real"])
    print("ตัดชั่วโมงแรกเหลือ 29 และ 30 วัน", real_, flush=True); assert real_ == {29: J.UNKNOWN, 30: J.REAL}, "กรณีนี้ไม่ได้อยู่คนละฝั่งของเส้น 30 วัน"
    done(["ลองตามและสวน", "ลองแล้วขอบล่างเกินศูนย์ with_", "ลองแล้วขอบล่างเกินศูนย์ against", "ข้าม: ไม่ผ่าน", "โอกาส: ผ่าน", "ไม่ลอง"], True)


def stored(slip):
    """โฟลเดอร์ผลที่เขียนแบบเดียวกับ ga1_open.one จากไม้สุ่มบนราคาจำลอง แล้วเรียก runs ตัวจริง"""
    fake = [3, .05]; w = U.fake_world(385, span=1900); g = np.random.default_rng(385); T = w.t; fill = U.Fill(w); tags = V.Tags(w)
    def trades(step):
        q = np.arange(U.year0(2015) + int(g.integers(1, step)), U.year0(2021), step); q = q[np.isin(q, T) & w.cap.open(q)]; q = q[q + 60 <= w.cap.next(q)]; fill.fixed = False; ok, i, R, _, d = fill.raw(q, q + 60, "plain"); v = g.choice([-1, 1], len(i)); a, b = R[1], R[-1]; m = lambda c: np.where(v > 0, a[c], b[c])
        return [(int(p), int(x), int(y), float(u), float(n), float(l), 0, 0., 0., 0., float(h)) for p, x, y, u, n, l, h in zip(i, m(3), v, m(0), m(1), m(2), d)]
    many, other = trades(1871), trades(2111); first = []
    for y in many:
        if len({int(T[z[1]]) // 1440 for z in (*first, y)}) > 20: break
        first.append(y)
    tr = dict(S=many, B=[], A=many[:1], S0=first, B0=[], A0=other); print("ไม้", {k: len(v) for k, v in tr.items()}, flush=True)
    with tempfile.TemporaryDirectory() as top:
        out = os.path.join(top, "out"); src = os.path.join(out, "ฐาน"); os.makedirs(src); field = "ราคาจำลอง ทำเอง"; json.dump(dict(field=field, fake=fake), open(os.path.join(out, "start.json"), "w", encoding="utf-8")); keep = {}
        for k, x in tr.items(): z = U.score(w, x); z.update(late=[.1 if x else float("nan")] * 2); z.update(U.judge(w, x, {}, z, shadow=tr[PAIR[k]], fill=fill, C=[dict(same=False)], folder=os.path.join(src, "keep", k + "_"), tags=tags)); keep[k] = {a: b for a, b in z.items() if a != "text"}
        open(os.path.join(src, "table.csv"), "w", encoding="utf-8-sig").write("worth\n"); sheet = lambda d: csv.writer(open(d, "w", encoding="utf-8-sig", newline="")).writerows([("ที่มา", "ระบบ", "นาทีเข้า", "นาทีออก", "ฝั่ง", "ก่อนต้นทุน", "สุทธิ 0.39", "สุทธิ 0.28", "ช่อง"), *((field, k, int(T[y[0]]), int(T[y[1]]), *y[2:6], "ช่อง") for k, x in tr.items() for y in x)]); sheet(os.path.join(src, "trades.csv"))
        put = lambda q: json.dump(dict(field=field, price=U.PRICE, systems=q), open(os.path.join(src, "systems.json"), "w", encoding="utf-8"), ensure_ascii=False, default=lambda x: x.item() if hasattr(x, "item") else str(x))
        def go(change=None):
            q = json.loads(json.dumps(keep, default=lambda x: x.item() if hasattr(x, "item") else str(x))); change and change(q); put(q); BAD.clear(); SEEN.clear(); real_ = (G.measure, G.capture, U.edge)
            try: runs(out, "ฐาน", [""], slip, w=w)
            except SystemExit as e: return e.code
            except AssertionError as e: print("หยุด", e, flush=True); return "หยุด"
            finally: G.measure, G.capture, U.edge = real_
        def false(k, n): return lambda q: q[k].update(n)
        R = {"ผลถูกต้อง": (go(), 0), "ระบบ 0 ไม้ถูกเขียนว่าไม่มีกำไร": (go(false("B", dict(real="ไม่มีกำไร"))), 1), "ระบบ 0 ไม้ถูกเขียนว่ามี 5 ไม้": (go(false("B0", dict(n=5))), "หยุด"), "ระบบ 1 ไม้ถูกเขียนว่ามีกำไรจริง": (go(false("A", dict(real=V.REAL))), 1), "ระบบไม่ถึง 30 วันมีขอบล่าง": (go(false("S0", dict(lo39=.1))), 1)}
        shutil.move(os.path.join(src, "keep", "A_39"), os.path.join(top, "gone"))
        try: R["ไฟล์ไม้ของระบบที่มีไม้หาย"] = (go(), "หยุด")
        except FileNotFoundError: R["ไฟล์ไม้ของระบบที่มีไม้หาย"] = ("หยุด", "หยุด")
    for k, (a, b) in R.items(): print("  OK " if a == b and type(a) is not type(None) else "  BAD", k, a, b)
    good = all(a == b for a, b in R.values()); print("STORED", "PASS" if good else "FAIL", sum(a == b for a, b in R.values()), "จาก", len(R)); sys.exit(not good)


def done(want=None, need=False):
    want = want or ["ลองตามและสวน", "ทุนเคยหมด", "ทุนไม่เคยหมด", *(f"กำไรจริง: {x}" for x in (J.REAL, J.LOSS, J.UNKNOWN, J.SAME, J.NONE)), *(f"{a}: {x}" for a in ("โอกาส", "ข้าม") for x in (J.PASS, J.FAIL, J.UNKNOWN)), V.STEADY, V.MIDDLE, V.UNSTEADY, V.PAYS, V.NOTPAY, V.MAYBE, *(f"สภาวะ {x}" for x in (V.PLUS, V.MINUS, V.LOSES, V.DARK))]
    print("คำตอบที่เกิด", dict(SEEN)); print("ยังไม่ได้ตรวจ", [x for x in want if not SEEN[x]]); print("COMPARE", f"DIFFERENT {len(BAD)}" if BAD else "SAME", "ชุด", SEEN["ชุด"], "ค่า", SEEN["ค่า"]); sys.exit(bool(BAD or need and [x for x in want if not SEEN[x]]))


# ---------- คำตอบสุดท้ายจากสามราคา ----------
def codes(lack):
    out = set()
    for x in lack:
        p = "base"
        for k, v in V.SPOT.items():
            if x.startswith(f"ที่ราคา{v} "): p, x = {"ต่ำ25": "-25", "สูง25": "+25"}[k], x[len(f"ที่ราคา{v} "):]
        x = x.removeprefix("ยังไม่รู้ในสภาวะ "); c = next((c for a, c in (("มีไม้น้อยกว่า", "no_trades" if "(0 ไม้)" in x else "days"), ("กำไรเฉลี่ยเมื่อเข้าช้า", "late"), ("กำไรเฉลี่ย $", "net"), ("ยังพิสูจน์กำไรไม่ได้", "real"), (U.SAME, "same"), ("ไม่มีกำไร", "real"), ("ไม่มีระบบรวม", "no_trades"), ("ไม้ในโอกาส", "chance"), ("เข้าเมื่อเห็นโอกาส", "chance"), ("ข้ามโอกาสที่มีกำไรจริง", "skip"), ("ไม้ที่ข้าม", "skip"), ("ทุน $100", "money"), (V.UNSTEADY, "steady"), (V.MIDDLE, "steady"), (V.NOTPAY, "pays"), (V.MAYBE, "pays"), *NAMES.items(), ("ไม้ ", "untagged")) if x.startswith(a)), None); assert c, x; out.add((p, c))
    return {(p, c) for p, c in out if not (c == "real" and {(p, "same"), (p, "no_trades")} & out)}      # โค้ดหลักบอกเหตุเดียวกันสองข้อความ นับเป็นรหัสเดียว


def final(raw=None):
    n = 0; raw = open(raw, "w", encoding="utf-8") if raw else None; R = {J.REAL: V.REAL, J.SAME: U.SAME, J.LOSS: "ไม่มีกำไร", J.UNKNOWN: "บอกไม่ได้", J.NONE: "ไม่มีระบบรวม (ไม่มีไม้)"}; Q = {J.PASS: G.YES, J.FAIL: G.NO, J.UNKNOWN: G.UNK, J.UNCHECKED: V.UNSEEN}; I = dict(pay=[200., 300., 400.], no=[-100., 50., 150.], may=[100., 200., 300.], tie=[180., 200., 300.], tie2=[1., 2., 180.]); T = {b: a for a, b in NAMES.items()}
    def make(real=J.REAL, chance=J.PASS, skip=J.PASS, short=0, steady=V.STEADY, untagged=0, income="pay", days=900, n=5000, each=.5, late=.4, group=None):
        g = {k: V.PLUS for k in J.GROUPS}; g.update(group or {}); same = dict(n=n, days=days, late=late, short=short, starts=72, steady=steady, untagged=untagged, income=I[income]); return dict(same, real=R[real], chance=Q[chance], skip=Q[skip], each=each, group={T[k]: dict(said=v) for k, v in g.items()}), dict(same, real=real, chance=dict(said=chance), skip=dict(said=skip), net=each, group={k: dict(said=v) for k, v in g.items()})
    def go(base, a, b, cost=None):
        nonlocal n; x, y = make(**base); u, v = make(**a), make(**b); m = V.final(x, {"ต่ำ25": u[0], "สูง25": v[0]}, cost); p, f, why = J.final(y, {"-25": u[1], "+25": v[1]}, cost); n += 1; SEEN[f"เลือกได้ {bool(m['pick'])} ครบ {bool(m['full'])}"] += 1
        k = [("เลือกได้", bool(m["pick"]), bool(p)), ("ครบ", bool(m["full"]), bool(f))] + ([("เหตุ", codes(m["lack"]), set(why))] if x["real"] == V.REAL else []); d = [z for z in k if z[1] != z[2]]
        if raw: raw.write(json.dumps([base, a, b, cost, [[z[0], sorted(z[1]) if isinstance(z[1], set) else z[1], sorted(z[2]) if isinstance(z[2], set) else z[2]] for z in k]], ensure_ascii=False) + "\n")
        if d: BAD.append((base, a, b, cost)); print("ต่าง", base, a, b, cost, d) if len(BAD) <= 10 else None
    P = (J.PASS, J.FAIL, J.UNKNOWN)
    for real, chance, skip, short, steady, un, inc, cost in itertools.product(R, P, (*P, J.UNCHECKED), (0, 3), (V.STEADY, V.MIDDLE, V.UNSTEADY), (0, 2), I, (None, 5., 15., 1000.)): go(dict(real=real, chance=chance, skip=skip, short=short, steady=steady, untagged=un, income=inc), {}, {}, cost)
    for g, said in itertools.product(J.GROUPS, (V.MINUS, V.LOSES, V.DARK)):
        for more in ({}, dict(short=1), dict(untagged=1), dict(skip=J.UNKNOWN), dict(steady=V.MIDDLE)): go(dict(group={g: said}, **more), {}, {})
    far = [dict(days=d, n=c) for d, c in ((0, 0), (29, 40), (30, 40))] + [dict(real=r, chance=c, skip=s, each=e, late=l) for r, c, s, e, l in itertools.product(R, P, (*P, J.UNCHECKED), (.5, 0., -.1), (.4, 0., -.1))]
    for a in far: go({}, a, {}); go({}, {}, a); go(dict(skip=J.UNKNOWN), a, {})
    bad = [dict(days=29, n=40), dict(days=0, n=0), dict(each=-.1), dict(late=-.1), dict(real=J.LOSS), dict(real=J.SAME), dict(real=J.UNKNOWN), dict(chance=J.FAIL), dict(chance=J.UNKNOWN), dict(skip=J.FAIL), dict(skip=J.UNKNOWN), dict(short=5), dict(steady=V.UNSTEADY), dict(untagged=1), dict(income="no"), dict(group=dict(up=V.LOSES))]
    for a, b in itertools.product(bad, bad): go({}, a, b)
    print("แบบ", n, dict(SEEN)); print("COMPARE", f"DIFFERENT {len(BAD)}" if BAD else "SAME"); sys.exit(bool(BAD))


if __name__ == "__main__": final(*sys.argv[2:3]) if sys.argv[1] == "final" else extra(*sys.argv[2:]) if sys.argv[1] == "extra" else stored(*sys.argv[2:]) if sys.argv[1] == "stored" else runs(sys.argv[2], sys.argv[3], sys.argv[4].split(","), *sys.argv[5:])
