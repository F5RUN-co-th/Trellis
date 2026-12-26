"""db1_step5.py — ทางเดินขั้น 5 ของใบ DB-1: แปลงข้อมูลปี 2003–2010 ให้อยู่รูปเดียวกับปี 2012–2020 แล้วใช้กติกาตัวเดิมใน db1_drift_fade.py · ตัดสินด้วย goal_measure.py
usage: ticks <โฟลเดอร์ raw bi5> <โฟลเดอร์ผล>          tick → CSV เวลา server (ไม่คำนวณสัญญาณ)
       fx <โฟลเดอร์ HistData> <out.npz>                ค่าเงิน 2003–2010 → นาที server (ไม่เปิดทอง)
       agree <fx.npz ของ FXCM> <โฟลเดอร์ HistData>      สองแหล่งบอก "ทองวิ่งคนเดียว" ตรงกันไหม ปี 2012–2018 (ค่าเงินอย่างเดียว)
       run <โฟลเดอร์ tick> <cost.csv> <PRICE> <fx5.npz> <pick.json> <out.npz ของขั้น 4> <โฟลเดอร์ผล>   เปิดขั้น 5 ครั้งเดียว · ต้องมีคำสั่งวินใน tracker
       --selftest
เกณฑ์ของ agree (เขียนก่อนรัน 26 ธ.ค. 2026 · ดุลพินิจ): ทุก 5 นาที 09–23 ของครั้งที่ FXCM ว่า "ค่าเงินนิ่ง" HistData ต้องว่าเหมือนกัน ≥ 90% และของครั้งที่ FXCM ว่า "ขยับ" ≥ 90% · ไม่ถึง = ช่อง (ข) ในขั้น 5 เป็นคนละนิยาม ต้องตัดสินใหม่ก่อน FREEZE · ไม่ใช้ปี 2019–2020 เพราะป้าย HistData สองปีนั้นปรับตามวันของยุโรป
ตัวล็อก: อยู่ที่ LOCK ที่เดียว ไม่ขึ้นกับโฟลเดอร์ที่ส่งเข้ามา · ไม่มี = เริ่มได้ · "เริ่ม" และทุกค่าตรงเดิม = ทำต่อได้ นับเป็นครั้งเดียวกัน · "เสร็จ" หรือค่าใดต่าง = หยุด"""
import contextlib, csv, datetime as D, hashlib, io, itertools, json, lzma, os, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import db1_drift_fade as F, n1_fxcover as X
G, N = F.G, F.N; A5, B5, YEARS = D.datetime(2003, 8, 1), D.datetime(2011, 1, 1), range(2003, 2011); HOLE = (D.date(2006, 3, 26), D.date(2006, 3, 31))          # นาฬิกาค่าเงินไม่ชัด = วัดไม่ได้
RAW = np.dtype([("ms", ">u4"), ("ask", ">u4"), ("bid", ">u4"), ("va", ">f4"), ("vb", ">f4")]); TRACK = os.path.join(F.ROOT, "Plan", "TRELLIS-010_continuous_tracker.md"); ORDER = "- **คำสั่งวินเปิดขั้น 5"; LOCK = "/home/dev-ai/trellis-test/step5_data/OPENED"
SHA = dict(ticks="39025493bceb11b933121d9aa4ce67b8e4b82f69a84b743af697e2ecf0b6a270", fx="f022903dff4c7bf058d81e504ffff6a77c61f52bb12ae17aa3591600fec3c713")          # ตรึงหลังแปลงข้อมูล ก่อน FREEZE
name = lambda y: f"XAUUSD_ticks_eet_{y}.csv"
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
def bundle(folder): return hashlib.sha256("".join(sha(os.path.join(folder, name(y))) for y in YEARS).encode()).hexdigest()

def ticks_year(a):
    """tick ของปี server y ตั้งแต่ A5 → CSV (ms server · bid · ask) · คืนจำนวน tick และช่อง 5 วินาที"""
    import pandas as pd
    raw, out, y = a; n = slots = 0; last = -1; epoch = F.EPOCH
    with open(os.path.join(out, name(y)), "w", newline="") as h:
        for d in (y - 1, y):
            p = os.path.join(raw, str(d))
            for f in sorted(os.listdir(p)) if os.path.isdir(p) else ():
                if not f.endswith(".bi5") or (d < y and f[:4] != "1231"): continue
                b = open(os.path.join(p, f), "rb").read()
                if not b: continue
                u = D.datetime(d, int(f[:2]), int(f[2:4]), int(f[5:7])); t0 = u + D.timedelta(hours=F.eet(u)); r = np.frombuffer(lzma.decompress(b), RAW); ms = r["ms"].astype(np.int64)
                if t0.year != y or t0 < A5: continue
                t = int((t0 - epoch).total_seconds() * 1000) + ms
                if ms.max() >= 3_600_000 or (np.diff(t) < 0).any() or t[0] < last or (r["bid"] == 0).any() or (r["ask"] < r["bid"]).any(): raise SystemExit(f"STOP {f}: ค่าเสียหรือเวลาไม่เรียง")
                pd.DataFrame(dict(t=t, b=r["bid"] / 1000, a=r["ask"] / 1000)).to_csv(h, sep="\t", header=False, index=False, float_format="%.3f"); n += len(t); slots += len(np.unique(t // 5000)); last = int(t[-1])
    return y, n, slots

def bars(path):
    """HistData → (นาที server ต้นแท่ง, log ราคาปิด) · ป้าย = เวลานิวยอร์กที่ปรับฤดูร้อนตามกฎสหรัฐ"""
    R = [x.split(";") for x in open(path).read().split("\n") if x.strip()]; t = np.array([f"{x[0][:4]}-{x[0][4:6]}-{x[0][6:8]}T{x[0][9:11]}:{x[0][11:13]}" for x in R], "M8[m]").astype(np.int64); p = np.array([float(x[4]) for x in R])
    if (p <= 0).any(): raise SystemExit(f"STOP {path}: ราคาเสีย")
    h, i = np.unique(t // 60, return_inverse=True); u = t - np.array([int((X.EPOCH + D.timedelta(hours=int(x))).replace(tzinfo=X.NY).utcoffset().total_seconds()) // 60 for x in h])[i]; u, j = np.unique(X.server(u), return_index=True); return u, np.log(p[j])

def fx_load(root, years):
    o = {}
    for c in N.FXS:
        Z = [bars(os.path.join(root, f"DAT_ASCII_{c}_M1_{y}.csv")) for y in years]; t, p = (np.concatenate([z[i] for z in Z]) for i in (0, 1))
        if (np.diff(t) <= 0).any(): raise SystemExit(f"STOP {c}: เวลาซ้ำข้ามไฟล์")
        d = t // 1440 + F.EPOCH.toordinal(); w = (d < HOLE[0].toordinal()) | (d > HOLE[1].toordinal()); o[c + "_t"], o[c + "_p"] = t[w], p[w]
    return o

def agree(A, B, lo, hi):
    """(ส่วนที่ B ว่านิ่งเมื่อ A ว่านิ่ง, ส่วนที่ B ว่าขยับเมื่อ A ว่าขยับ, จำนวนทั้งสอง, ส่วนที่ B วัดไม่ได้)"""
    q = np.arange(lo, hi, 5); q = q[(q // 60 % 24 >= 9)]; a, b = N.zmax(A, q), N.zmax(B, q); k = np.isfinite(a); un = np.isnan(b[k]).mean(); k &= np.isfinite(b); s, v = k & (a < N.ZC), k & (a >= N.ZC); return (b[s] < N.ZC).mean(), (b[v] >= N.ZC).mean(), int(s.sum()), int(v.sum()), un

def may(lock, key):
    """None = ยังไม่เคยเปิด · "เริ่ม" = ทำต่อได้ · นอกนั้นหยุด (ทั้งตอนเริ่มและตอนบันทึกใช้ตัวนี้ตัวเดียว)"""
    if not os.path.isdir(os.path.dirname(lock)): raise SystemExit("STOP เครื่องนี้ไม่มีที่เก็บตัวล็อกของขั้น 5")
    if not os.path.exists(lock): return None
    s = json.load(open(lock, encoding="utf-8"))
    if s["state"] != "เริ่ม": raise SystemExit("STOP ขั้น 5 เปิดเสร็จแล้ว เปิดได้ครั้งเดียวทั้ง project")
    if s["key"] != key: raise SystemExit("STOP ขั้น 5 เริ่มไปแล้วด้วยข้อมูล กติกา หรือ code อีกชุด · รายงานวิน")
    return s["state"]

def once(lock, key, work, at=lambda p: None):
    """จด "เริ่ม" → work (บันทึกและพิมพ์ผล) → จด "เสร็จ" · ทุกครั้งเขียนไฟล์ชั่วคราวชื่อไม่ซ้ำแล้วจึงย้ายเข้าที่ ไม่มีการเขียนใดแตะตัวล็อกโดยตรง · at = จุดที่ selftest แทรกเหตุการณ์"""
    def put(state, place):
        fd, q = tempfile.mkstemp(prefix="OPENED.", dir=os.path.dirname(lock))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as h: at("เปิดไฟล์ " + state); json.dump(dict(state=state, key=key, at=D.datetime.now().isoformat()), h, ensure_ascii=False); h.flush(); os.fsync(h.fileno())
            at("เขียน " + state); place(q, lock); at("เข้าที่ " + state)
        finally:
            if os.path.exists(q): os.unlink(q)
    first = may(lock, key) is None; at("ตรวจแล้ว")
    if first:
        try: put("เริ่ม", os.link)
        except FileExistsError: may(lock, key)          # มีคนเริ่มก่อนในจังหวะเดียวกัน
    at("ก่อนเผยแพร่"); work(); at("หลังเผยแพร่"); put("เสร็จ", os.replace)

POINTS = ("ตรวจแล้ว", "เปิดไฟล์ เริ่ม", "เขียน เริ่ม", "เข้าที่ เริ่ม", "ก่อนเผยแพร่", "หลังเผยแพร่", "เปิดไฟล์ เสร็จ", "เขียน เสร็จ", "เข้าที่ เสร็จ")

def lockcheck(td, size=3):
    """ไล่ทุกลำดับยาวไม่เกิน size ที่ล้มได้ทุกจุด และทุกการแทรกของอีก process ณ ทุกจุด → (จำนวน, ลำดับที่ผิด)
    กติกา: เผยแพร่ได้ชุดเดียว · เสร็จแล้วไม่เผยแพร่อีก · ตัวล็อกอ่านได้เสมอ · ชุดที่เริ่มไว้จบได้เสมอ · ไม่มีไฟล์ชั่วคราวค้าง"""
    n = 0; wrong = []
    def go(lk, k, seen, die=None, cut=None):
        """k = ชุดข้อมูล · die = จุดที่ล้ม · cut = (จุด, สิ่งที่อีก process ทำ ณ จุดนั้น)"""
        def at(p):
            if cut and p == cut[0]: cut[1]()
            if p == die: raise OSError(p)
        try: once(lk, dict(k=k), lambda: seen.append(k), at); return "จบ"
        except OSError: return "ล้ม"
        except SystemExit: return "หยุด"
        except ValueError: seen.append("อ่านตัวล็อกไม่ได้"); return "พัง"          # ไม่ตรงกับชุดใด bad() จึงนับว่าผิดเสมอ
    def bad(lk, seen):
        d = os.path.dirname(lk)
        if len(set(seen)) > 1 or set(os.listdir(d)) - {"OPENED"}: return True
        if not os.path.exists(lk): return bool(seen)
        try: s = json.load(open(lk, encoding="utf-8"))
        except ValueError: return True
        if seen and s["key"]["k"] != seen[0]: return True
        if s["state"] == "เริ่ม" and go(lk, s["key"]["k"], seen) != "จบ": return True
        m = len(seen); return any(go(lk, k, seen) != "หยุด" for k in "AB") or len(seen) != m
    def new():
        nonlocal n
        n += 1; d = os.path.join(td, f"{n}"); os.mkdir(d); return os.path.join(d, "OPENED")
    EV = [(k, p) for k in "AB" for p in (None,) + POINTS]
    for r in range(1, size + 1):
        for seq in itertools.product(EV, repeat=r):
            lk, seen = new(), []
            for k, p in seq: go(lk, k, seen, p)
            if bad(lk, seen): wrong.append(seq)
    for (k, die), (k2, die2), p in itertools.product(EV, EV, POINTS):          # k2 ทำทั้งรอบขณะที่ k อยู่ ณ จุด p
        lk, seen = new(), []; go(lk, k, seen, die, (p, lambda: go(lk, k2, seen, die2)))
        if bad(lk, seen): wrong.append(((k, die), p, (k2, die2)))
    return n, wrong

def code_sha():
    """sha256 รวมของทุกไฟล์ใน repo ที่โหลดอยู่"""
    return hashlib.sha256("".join(sha(f) for f in sorted({os.path.abspath(m.__file__) for m in list(sys.modules.values()) if getattr(m, "__file__", None) and os.path.abspath(m.__file__).startswith(F.ROOT + os.sep)})).encode()).hexdigest()

def run(tick, cost, price, fx, pick, step4, out, years=YEARS, card=F.CARD, track=TRACK, pin=SHA, lock=LOCK, a=A5, b=B5):
    o5 = [x for x in open(track, encoding="utf-8") if x.startswith(ORDER)]
    if not o5: raise SystemExit("STOP ไม่มีคำสั่งวินที่ระบุขั้น 5 ใน tracker")
    if not any(sha(pick) in x for x in o5): raise SystemExit("STOP pick.json ไม่ใช่ไฟล์ที่จดไว้กับคำสั่งวิน")
    if os.path.exists(out): raise SystemExit("STOP มีโฟลเดอร์ผลแล้ว ใช้ชื่อใหม่")
    key = dict(ticks=pin["ticks"], fx=pin["fx"], pick=sha(pick), step4=sha(step4), cost=sha(cost), price=price, code=code_sha()); may(lock, key)
    if not pin["fx"] or sha(fx) != pin["fx"] or bundle(tick) != pin["ticks"]: raise SystemExit("STOP ข้อมูลขั้น 5 ไม่ตรงกับ sha256 ที่ตรึง")
    z = np.load(step4); c = F.costs(cost); j = json.load(open(pick, encoding="utf-8"))
    if float(z["price"]) != price or not np.array_equal(z["cost"], c): raise SystemExit("STOP PRICE หรือต้นทุนไม่ตรงกับขั้น 4")
    with tempfile.TemporaryDirectory() as td: o = F.extract(tick, c, price, os.path.join(td, "e.npz"), years, card, fx=dict(np.load(fx)))
    F.B0 = b; ev = o["ev"]; why, tr, on = F.system(ev, j["hold"], j["names"], price, c); op, _, note = F.chances(o, ev, why, tr, on, F.HOLD[j["hold"]]); buf = io.StringIO()
    with contextlib.redirect_stdout(buf):          # คำนวณให้เสร็จก่อนล็อก หลังล็อกเหลือแค่เขียนไฟล์กับพิมพ์
        print(f"ขั้น 5 · {', '.join(j['names'])} ถือ {F.HOLD[j['hold']] * 5 // 60} นาที · {a:%Y-%m-%d} ถึง {b:%Y-%m-%d}"); final = G.UNK
        if tr: final, v, t5 = F.verdict(tr, op, price, a, b); G.report(t5, a, b, price, op); print("ตัดสินด้วยฟังก์ชันเดียวกับขั้น 4:", v)
        print(f"ผลขั้น 5: {final}")
    def publish():
        F.save(out, tr, op, note, (j["hold"], j["names"]), None)
        with open(os.path.join(out, "report.txt"), "w", encoding="utf-8") as h: h.write(buf.getvalue())
        print(buf.getvalue(), end="", flush=True)
    once(lock, key, publish); return o, tr, op

def selftest():
    bad = []
    def ok(n, c, x=""): print("ok  " if c else "FAIL", n, x); bad.append(n) if not c else None
    def stops(f):
        try: f(); return ""
        except SystemExit as e: return str(e)
    g = np.random.default_rng(5); K0 = D.datetime(2007, 1, 29); days = 45; n = days * 17280; r = g.normal(size=n) * .02; at = np.arange(26 * 17280 + 7300, n - 2000, 2880)
    for i, k in enumerate(at): r[k:k + 60] += .06 * (-1) ** i
    x = np.round(700 + np.cumsum(r), 2); t = int((K0 - F.EPOCH).total_seconds() * 1000) + np.arange(n) * 5000 + 1000          # เวลา server
    with tempfile.TemporaryDirectory() as td:
        raw, tick = os.path.join(td, "raw"), os.path.join(td, "tick"); os.makedirs(os.path.join(raw, "2007")); os.mkdir(tick); H = t // 3_600_000
        for h in np.unique(H):
            s = F.EPOCH + D.timedelta(hours=int(h)); u = next(s - D.timedelta(hours=q) for q in (2, 3) if F.eet(s - D.timedelta(hours=q)) == q); w = H == h; b = np.zeros(w.sum(), RAW); b["ms"], b["bid"], b["ask"] = t[w] % 3_600_000, np.round((x[w] - .15) * 1000), np.round((x[w] + .15) * 1000); open(os.path.join(raw, "2007", f"{u:%m%d}_{u:%H}.bi5"), "wb").write(lzma.compress(b.tobytes(), lzma.FORMAT_ALONE))
        res = ticks_year((raw, tick, 2007)); ref = os.path.join(td, name(2007)); open(ref, "w").write("".join(f"{a}\t{b - .15:.3f}\t{b + .15:.3f}\n" for a, b in zip(t, x))); ok("bi5 → CSV ตรงกับ tick ต้นทางทุกตัว", res == (2007, n, n) and open(ref).read() == open(os.path.join(tick, name(2007))).read(), res)
        lab = os.path.join(td, "l.csv"); open(lab, "w").write("".join(f"{a} 083000;1;1;1;{b};0\n" for a, b in (("20070115", 1.1), ("20070320", 1.2), ("20070716", 1.3), ("20040330", 1.4)))); v = sorted(str(np.datetime64(int(q), "m")) for q in bars(lab)[0]); ok("ป้ายนิวยอร์ก 08:30 → server หนาว ร้อน และสัปดาห์ที่ปรับไม่พร้อมกัน", v == ["2004-03-30T16:30", "2007-01-15T15:30", "2007-03-20T14:30", "2007-07-16T15:30"], v)
        hist = os.path.join(td, "hist"); os.mkdir(hist); mm = np.arange(0, (days + 40) * 1440); q0 = D.datetime(2007, 1, 5); L = [(q0 + D.timedelta(minutes=int(i))).strftime("%Y%m%d %H%M%S") for i in mm]; q6 = D.datetime(2006, 3, 20); L6 = [(q6 + D.timedelta(minutes=int(i))).strftime("%Y%m%d %H%M%S") for i in range(20 * 1440)]
        for c in N.FXS:
            for y, S in ((2006, L6), (2007, L)): open(os.path.join(hist, f"DAT_ASCII_{c}_M1_{y}.csv"), "w").write("".join(f"{a};1;1;1;{b:.6f};0\n" for a, b in zip(S, np.exp(np.cumsum(g.normal(size=len(S)) * 1e-4)))))
        fx = fx_load(hist, (2006, 2007)); dd = {str(D.date.fromordinal(int(z) + F.EPOCH.toordinal())) for z in np.unique(fx["EURUSD_t"] // 1440)}; ok("26–31 มี.ค. 2006 ไม่มีค่าเงิน วันข้างเคียงมี", not dd & {f"2006-03-{q}" for q in range(26, 32)} and {"2006-03-25", "2006-04-01"} <= dd)
        lo, hi = int(fx["EURUSD_t"][-1]) - 20 * 1440, int(fx["EURUSD_t"][-1]); s = agree(fx, fx, lo, hi); f2 = {k: (g.permutation(v) if k.endswith("_p") else v) for k, v in fx.items()}; s2 = agree(fx, f2, lo, hi); ok("แหล่งเดียวกัน = ตรง 100% · แหล่งที่ไม่เกี่ยวกัน = ไม่ถึงเกณฑ์", s[:2] == (1, 1) and min(s2[:2]) < .9 and s[3] > 50, (s, [round(float(z), 2) for z in s2[:2]]))
        fp = os.path.join(td, "fx5.npz"); np.savez(fp, **fx); cp = os.path.join(td, "cost.csv"); open(cp, "w").write("hour,spread\n" + "".join(f"{i},0.3\n" for i in range(24))); s4 = os.path.join(td, "s4.npz"); np.savez(s4, price=1400., cost=F.costs(cp)); pk = os.path.join(td, "pick.json"); json.dump(dict(hold=1, names=[F.ALONE]), open(pk, "w", encoding="utf-8")); card, tr0, tr1 = (os.path.join(td, q) for q in ("card.md", "t0.md", "t1.md")); open(card, "w", encoding="utf-8").write("**สถานะ:** FREEZE x\n"); open(tr0, "w", encoding="utf-8").write("ไม่มี\n"); open(tr1, "w", encoding="utf-8").write(ORDER + f" (สมมติ) {sha(pk)}\n"); out = os.path.join(td, "out")
        for y in YEARS: open(os.path.join(tick, name(y)), "a").close()
        pin = dict(fx=sha(fp), ticks=bundle(tick)); lk = os.path.join(td, "lock", "OPENED"); os.mkdir(os.path.dirname(lk)); go = lambda tr=tr1, pin=pin, price=1400., years=(2007,), tick=tick, out=out, lock=lk, pk=pk: run(tick, cp, price, fp, pk, s4, out, years, card, tr, pin, lock)
        ok("ไม่มีคำสั่งวิน · sha ไม่ตรง · PRICE ไม่ตรงขั้น 4 = หยุด และยังไม่นับว่าเปิด", "คำสั่งวิน" in stops(lambda: go(tr0)) and "sha256" in stops(lambda: go(pin=dict(pin, fx="0"))) and "sha256" in stops(lambda: go(pin=SHA)) and "PRICE" in stops(lambda: go(price=1500.)) and "ตัวล็อก" in stops(lambda: go(lock=os.path.join(td, "ไม่มี", "OPENED"))) and not os.path.exists(lk))
        p2 = os.path.join(td, "p2.json"); json.dump(dict(hold=0, names=[F.ALONE]), open(p2, "w", encoding="utf-8")); tr2 = os.path.join(td, "t2.md"); open(tr2, "w", encoding="utf-8").write(ORDER + f" {sha(p2)}\n"); real = F.save
        def full(*z): raise OSError("ดิสก์เต็ม")
        F.save = full
        try: go(out=out + "0"); died = False
        except OSError: died = True
        finally: F.save = real
        ok("pick.json ที่วินไม่ได้สั่ง = หยุด · ล้มตอนบันทึก = เริ่มแล้ว เปลี่ยนช่องหรือราคาไม่ได้", "จดไว้กับคำสั่งวิน" in stops(lambda: go(pk=p2)) and died and json.load(open(lk, encoding="utf-8"))["state"] == "เริ่ม" and "อีกชุด" in stops(lambda: go(tr=tr2, pk=p2)) and "อีกชุด" in stops(lambda: go(price=1500.)))
        o, tr, op = go(); E = F.year((ref, F.costs(cp), 1400., fx))[0]; al = E[(E[:, 1] >= 9) & (E[:, 8] < N.ZC)]; ok("ผลขั้น 5 = กติกาเดียวกับขั้น 4 บน tick ชุดเดียวกัน และเข้าเฉพาะทองวิ่งคนเดียว", len(tr) > 5 and np.allclose(o["ev"], E, equal_nan=True) and {F.when(e) for e in al[:, 0]} >= {z["entry"] for z in tr} and len(op) > 0 and len(al) < len(E), (len(E), len(al), len(tr), len(op)))
        import shutil; cpy = os.path.join(td, "copy"); shutil.copytree(tick, cpy); rows = list(csv.DictReader(open(os.path.join(out, "trades.csv"), encoding="utf-8"))); ok("เปิดซ้ำไม่ได้ แม้เปลี่ยนโฟลเดอร์ผลหรือคัดลอกโฟลเดอร์ tick", len(rows) == len(tr) and "ครั้งเดียว" in stops(lambda: go(out=out + "2")) and "ครั้งเดียว" in stops(lambda: go(out=out + "3", tick=cpy)) and "ผลขั้น 5" in open(os.path.join(out, "report.txt"), encoding="utf-8").read())
    sync, mk, rm = os.fsync, tempfile.mkstemp, os.unlink; os.fsync = lambda f: None          # ตรวจลำดับ ไม่ได้ตรวจไฟดับ
    try:
        with tempfile.TemporaryDirectory() as td: n, wrong = lockcheck(td); ok("ตัวล็อก: ล้มทุกจุดและแทรกทุกจุด ไม่เปิดสองชุด ไม่เปิดหลังเสร็จ ไม่ค้าง", not wrong and n == sum(20 ** i for i in (1, 2, 3)) + 20 * 20 * 9, (n, wrong[:2]))
        with tempfile.TemporaryDirectory() as td:          # ตัวล็อกแบบเดิม (ไฟล์ชั่วคราวชื่อร่วม ไม่ลบ) ต้องถูกจับได้
            def shared(prefix, dir): q = os.path.join(dir, "OPENED.tmp"); return os.open(q, os.O_CREAT | os.O_TRUNC | os.O_RDWR), q
            real = os.listdir; tempfile.mkstemp, os.unlink, os.listdir = shared, lambda q: None, lambda d: [x for x in real(d) if x != "OPENED.tmp"]
            try: _, old = lockcheck(td, 1)
            finally: tempfile.mkstemp, os.unlink, os.listdir = mk, rm, real
            ok("ตัวตรวจจับแบบเดิมได้ ทั้งล้มตอนเขียน เสร็จ และสอง process", any(len(z) == 1 and z[0][1] == "เปิดไฟล์ เสร็จ" for z in old) and any(len(z) == 3 and z[0][1] is None and z[2][1] is None and z[0][0] != z[2][0] for z in old), (len(old), old[:2]))
    finally: os.fsync = sync
    print("SELFTEST", "FAIL" if bad else "PASS"); return int(bool(bad))

def main(v):
    sys.stdout.reconfigure(encoding="utf-8")
    if v == ["--selftest"]: return selftest()
    if not v or len(v) != dict(ticks=3, fx=3, agree=3, run=8).get(v[0], -1): raise SystemExit(__doc__)
    if v[0] == "ticks":
        os.mkdir(v[2])
        with ProcessPoolExecutor(3) as ex:
            for y, n, s in ex.map(ticks_year, [(v[1], v[2], y) for y in YEARS]): print(y, f"tick {n} · ช่อง 5 วินาที {s}", flush=True)
        print("sha256 รวม", bundle(v[2]))
    elif v[0] == "fx":
        o = fx_load(v[1], YEARS); np.savez(v[2], **o); print("sha256", sha(v[2]))
        for c in N.FXS: t, p = o[c + "_t"], o[c + "_p"]; w = np.diff(t) == 1; z = np.abs(np.diff(p))[w]; print(c, f"{len(t)} แท่ง · ขยับหนึ่งนาทีเกิน 0.5% {(z > .005).sum()} · เกิน 1% {(z > .01).sum()} · สูงสุด {z.max():.2%}")
    elif v[0] == "agree":
        A, B = F.money(v[1]), fx_load(v[2], range(2012, 2019)); r = []
        for y in (*range(2012, 2019), 0): lo, hi = ((int((D.datetime(q, 1, 1) - F.EPOCH).total_seconds()) // 60) for q in ((y, y + 1) if y else (2012, 2019))); r = agree(A, B, lo, hi); print(y or "รวม", f"นิ่งตรงกัน {r[0]:.1%} ({r[2]}) · ขยับตรงกัน {r[1]:.1%} ({r[3]}) · HistData วัดไม่ได้ {r[4]:.1%}", flush=True)
        print("เกณฑ์ ≥ 90% ทั้งสอง:", "ผ่าน" if min(r[:2]) >= .9 else "ไม่ผ่าน")
    else: run(v[1], v[2], float(v[3]), v[4], v[5], v[6], v[7])
    return 0
if __name__ == "__main__": raise SystemExit(main(sys.argv[1:]))
