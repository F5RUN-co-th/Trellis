"""r29 ด่านก่อนเปิดทอง: ทั้งสายรับสูตรปลอมบ่อยแค่ไหน และหาสูตรจริงเจอไหม · แผน ../r29_false_find_plan.md · ราคาทองเป็นราคาจำลองทั้งเส้น (วันเวลา spread ปฏิทิน และตลาดอื่นของจริง)
usage: false_find.py null <O|I> <เริ่ม> <จบ> <out.jsonl> <5 ข้อมูล>       โลกไม่มีผล · O = ทุกแถวยกเว้น 235 236 · I = 235 236
       false_find.py early|jump <เริ่ม> <จบ> <out.jsonl> <5 ข้อมูล>      โค้ดผิดโดยตั้งใจ (เข้าก่อนหนึ่งแท่ง) · โลกที่กระโดด · เฉพาะ O
       false_find.py choose <plant.json> <5 ข้อมูล>                       เลือกช่องที่จะฝังจากจำนวนไม้ ไม่ดูกำไร
       false_find.py size <ชนิด> <plant.json> <size.json> <5 ข้อมูล>     ปรับแรงบนเลขสุ่มแยก
       false_find.py plant <ชนิด> <เริ่ม> <จบ> <plant.json> <size.json> <out.jsonl> <5 ข้อมูล>
       false_find.py judge <โฟลเดอร์> | --selftest
5 ข้อมูล = <M1> <data> <fx.npz> <ag.npz> <cot_gold.csv> · โลกที่มีผลในไฟล์แล้วจะข้าม จึงหยุดและทำต่อได้"""
import contextlib, glob, hashlib, json, os, sys, tempfile, time
import numpy as np
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import defs as F, real, run29 as R
LEVELS, KINDS, LINE, NEED, V = (.01, .001, .0001), ("plain", "target", "trail", "flip", "limit"), 13, 160, 2e-4
TAUGHT = sum(F.cells(d) for d in F.A + F.B if d in F.B and d["rows"][0] != 251 or d["rows"][0] == 54)      # ช่องของวิธีเรียน (แถว 54 อยู่ใน F.A แต่ตัวรันสร้างจากวิธีเรียน · แถว 251 รายงานอย่างเดียว)
FULL = {"I": sum(F.cells(d) for d in F.A if d["rows"][0] in (235, 236)), "O": sum(F.cells(d) * (1 + (d["side"] == "learn")) for d in F.A if d["rows"][0] not in (54, 235, 236)) + TAUGHT}      # จำนวนการทดสอบเต็มของ GA-1 รวมวิธีเรียน
WORLDS = {"null_O": (0, 400), "null_I": (0, 400), "early": (0, 40), "jump": (0, 60), "plant_": (500000, 500200), "plant2_": (600000, 600200)}      # เลขสุ่มที่ตรึงไว้ · plant2 = ฝังใหม่ครั้งเดียวเมื่อขนาดจริงไม่ถึงเป้า
LATER = ("m4_news_spread", "ct1_positions", "us_closed", "ev1_events", "r26_stopmap")      # โมดูลที่ถูกเรียกระหว่างอ่านข้อมูล ต้องนับด้วยทุกครั้ง · each() หยุดเองถ้ารายการนี้ขาด
READ = "# ---------- อ่านผล "      # โค้ดหลังบรรทัดนี้อ่านผลอย่างเดียว ไม่เปลี่ยนตัวเลขของโลก
SIGNALS = R.sig_clock.signals, R.sig_bars.signals, R.sig_more.signals, R.sig_in1.signals; COUNTS = R.counts


@contextlib.contextmanager
def only(part, row=None, tf=None):
    """คำนวณเฉพาะส่วนที่ต้องใช้ ด้วยโค้ดสัญญาณตัวจริง · ค่าวิกฤตใช้จำนวนการทดสอบเต็มเสมอ"""
    clock, bars, more, in1 = SIGNALS; keep = R.bare, R.World.seen; none = lambda *a, **k: {}
    if part == "I": R.sig_clock.signals = R.sig_bars.signals = R.sig_more.signals = none; R.sig_in1.signals = in1 if tf is None else lambda t, P, V_: in1(t, P, V_, (tf,))
    else:
        R.sig_in1.signals = lambda *a: iter(())
        if row is not None: R.sig_clock.signals = lambda t, P, cal: clock(t, P, cal, (row,)); R.sig_bars.signals = lambda t, P, V_, o: bars(t, P, V_, o, (row,)) if row in R.sig_bars.ROWS else {}; R.sig_more.signals = lambda t, P, V_, o, m: more(t, P, V_, o, m, (row,)) if row in R.sig_more.ROWS else {}
    R.counts = lambda C: FULL; R.bare = lambda *a: np.nan; R.World.seen = lambda *a: 0.
    try: yield
    finally: R.sig_clock.signals, R.sig_bars.signals, R.sig_more.signals, R.sig_in1.signals = SIGNALS; R.counts = COUNTS; R.bare, R.World.seen = keep


def path(t, seed, push=0., jump=()):
    """เหมือน run29.path แบบไม่มีผล แต่หักครึ่งความแปรปรวน ราคาจึงไม่เอียงไปฝั่งซื้อ · push = แรงต่อนาที (log) · jump = แท่งที่ราคาเปิดกระโดด → (แท่ง, ขนาด)"""
    m = len(t); g = np.random.default_rng([seed, 5]); sd = V * np.repeat(np.exp(g.normal(0, .4, m // 97 + 1)), 97)[:m]; r = sd * g.normal(0, 1, m) - sd ** 2 / 2 + push; J = np.zeros(m)
    for k, s in jump: J[k] = s * g.normal(0, 1, len(k)) - s * s / 2
    r[0] = J[0] = 0.; c = np.log(1500) + np.cumsum(r + J); o = np.r_[c[0], c[:-1] + J[1:]]; return R.sig_bars.cents(np.exp(np.stack([o, *R.sig_bars.bridge(o, c, sd, seed), c])))


class Base:
    """ข้อมูลที่ไม่ขึ้นกับเส้นราคาจำลอง อ่านครั้งเดียว"""
    def __init__(self, files): self.w = real.world(*files, fake=(1, 0.)); self.early = os.path.join(files[1], "early.csv")
    def world(self, seed, push=0., jump=False):
        w = self.w; t = w.t; J = ()
        if jump: gap = np.flatnonzero(np.diff(t) >= 30) + 1; n = np.concatenate(w.news); i = np.searchsorted(t, n); n = i[(i < len(t)) & (t[np.minimum(i, len(t) - 1)] == n)]; J = (gap, 1e-3), (np.setdiff1d(n, gap), 2e-3)
        P = path(t, seed, push, J); X = dict(w.other); X["early"] = real.early(self.early, t, P, True); return R.World(t, P, w.V, w.sp, w.hours, X, w.cal, (np.array([240]), np.zeros((1, 11))))      # ระยะทะลุ stop = 0: กำไรก่อนต้นทุนของโลกไม่มีผลต้องเป็นศูนย์


def count(rows, kind):
    """ผลของหนึ่งโลก: ช่องที่แจ้งผิด, แจ้งผิดเมื่อหารจำนวนการทดสอบสิบเท่า, และจำนวนช่องที่เกินแต่ละระดับแยกกลุ่ม · ใช้กำไรก่อนต้นทุน"""
    bad, loose, by = [], 0, {}
    for r in rows:
        if r["report"] or not r["days"] >= 30 or not r["se"] > 0: continue
        z, df = r["gross"] / r["se"], r["days"] - 1; p = stats.t.sf(z, df); n = FULL[r["pool"]] + R.PRIOR[r["pool"]]
        if z > r["crit"]: bad.append(f"{r['name']} {r['way']}")
        loose += p < R.SHARE[r["pool"]] / (n / 10) / 2; g = by.setdefault(f"{r['pool']} {kind[r['id']]} {'30–99' if r['days'] < 100 else '100+'} วัน", [0, 0, 0, 0]); g[0] += 1
        for k, a in enumerate(LEVELS): g[1 + k] += int(p < a)
    return dict(bad=bad, loose=int(loose), by=by, bound=sum(bool(r["lo39"] > r["net"] - r["crit"] * r["se"] + 1e-9) for r in rows if r["days"] >= 30))      # bound = ช่องที่ขอบล่างซึ่งคำตัดสินใช้จริงสูงกว่าที่ค่าวิกฤตยอมให้ ต้องเป็นศูนย์


def code():
    """ลายนิ้วมือของโค้ดและตารางทุกไฟล์ในโครงการที่ใช้คำนวณ · ส่วนอ่านผลของไฟล์นี้ไม่นับ"""
    for m in LATER: __import__(m)
    root = os.path.realpath(os.path.join(HERE, "..", "..", "..")); F_ = {os.path.realpath(m.__file__) for m in list(sys.modules.values()) if getattr(m, "__file__", None)} | {os.path.realpath(__file__)} | {os.path.join(root, "Research", "need_accuracy", x) for x in ("db1_cost.csv", os.path.join("r29", "in1_names.txt"), os.path.join("r29", "us_federal_closed_2012_2020.csv"))}; h = hashlib.sha256()
    for p in sorted(x for x in F_ if x.startswith(root + os.sep)): b = open(p, "rb").read().replace(b"\r\n", b"\n"); h.update(os.path.relpath(p, root).replace(os.sep, "/").encode() + b"\0" + (b.split(b"\n" + READ.encode())[0] if os.path.basename(p) == "false_find.py" else b) + b"\0")
    return h.hexdigest()[:16]


START = code()                                                                                       # ก่อนอ่านข้อมูล จึงตรงกับตอนอ่านผล


class Ahead(R.Fill):
    """โค้ดผิดโดยตั้งใจ: เข้าก่อนนาทีตัดสินใจหนึ่งแท่ง"""
    def __call__(self, c, stop=True, delay=0): return super().__call__(c, stop, delay - 1)


def null(base, part, seed, wrong=False, jump=False):
    """หนึ่งโลก · ชุดอินดิเคเตอร์คิดทีละกรอบเวลาแท่งเพื่อไม่ให้หน่วยความจำเต็ม: ช่องเดิมครบ ค่าวิกฤตจากจำนวนเต็ม และใช้ตารางไม้ร่วมกัน"""
    w = base.world(seed, jump=jump); fill = R.Fill; shared = (Ahead if wrong else fill)(w); n, out = 0, dict(bad=[], loose=0, bound=0, by={})
    for tf in R.sig_in1.Q.TFS if part == "I" else (None,):
        with only(part, tf=tf):
            C = R.cells(w); n += COUNTS(C)[part]
            if wrong:
                C = [c for c in C if c["row"] != 285]                                                # แถว 285 เติมไม้จาก tick เข้าก่อนไม่ได้
                for k, c in enumerate(C): c["id"] = k
            R.Fill = lambda w: shared
            try: rows = R.table(w, C)[0]
            finally: R.Fill = fill
        y = count(rows, {c["id"]: c["kind"] for c in C}); out["bad"] += y["bad"]; out["loose"] += y["loose"]; out["bound"] += y["bound"]
        for g, v in y["by"].items(): out["by"][g] = [a + b for a, b in zip(out["by"].get(g, [0] * 4), v)]
    assert n == FULL[part] - TAUGHT * (part == "O"), (part, n, FULL, TAUGHT); return out


def cell(w, p):
    """ช่องเดียวที่เลือกไว้"""
    in1 = p["pool"] == "I"; C = R.cells(w, names={p["signal"]} if in1 else None); c, = [c for c in C if c["name"] == p["name"]]; c["id"] = 0; return c


def picked(w, c):
    """ไม้ฝั่งตามที่เข้าจริง → แท่งเข้า, แท่งออก, ทิศ"""
    row, i, *_, x, st = R.Fill(w)(c)[0][1]; q, free, _ = R.clockwork(w, c, row, i, x, st); k = R.single(q, free); return i[k], x[k], c["s"][row[k]]


def push(w, c, size):
    """แรงรวม size ดอลลาร์ต่อไม้ ตั้งแต่แท่งที่ได้ไม้จนถึงแท่งออกเดิม · คำสั่งรอเริ่มแท่งถัดไปเพราะได้ไม้กลางแท่ง"""
    i, x, s = picked(w, c); i = i + (c["kind"] == "limit"); k = i < x; i, x, s = i[k], x[k], s[k]; d = np.zeros(len(w.t) + 1); y = s * size / R.PRICE / (x - i); np.add.at(d, i, y); np.add.at(d, x, -y); return np.cumsum(d)[:-1]


def planted(base, p, seed, size, slow=True):
    """→ ผลของช่องที่ฝัง หลังคำนวณสัญญาณและไม้ใหม่ทั้งหมดบนราคาที่ฝังแล้ว"""
    with only(p["pool"], p["row"], p["tf"]):
        w = base.world(seed)
        if size: w = base.world(seed, push(w, cell(w, p), size))
        c = cell(w, p); r = next(r for r in R.table(w, [c])[0] if r["way"] == "ตาม"); late = R.late(w, c, 1, ways=((True, 1),))[0] if slow else np.nan
    return dict({k: float(r[k]) for k in ("n", "days", "gross", "net", "se", "crit", "lo39", "sd")}, late=late, answer=R.verdict(r, late))


def choose(base):
    """ช่องที่จำนวนไม้เป็นค่ากลางของชนิดไม้นั้น · ไม่อ่านกำไร"""
    w = base.world(900000); X = {k: [] for k in KINDS}; f = R.Fill(w)
    for part, tf in (("O", None), *(("I", m) for m in R.sig_in1.Q.TFS)):
        with only(part, tf=tf):
            for c in R.cells(w):
                if c.get("report") or c["kind"] not in X: continue
                row, i, *_, x, st = f(c)[0][1]; q, free, _ = R.clockwork(w, c, row, i, x, st); k = R.single(q, free); days = len(np.unique(w.desk.day[i[k]]))
                if days >= 30: X[c["kind"]].append((len(k), c["name"], c["row"], part))
    out = {}
    for k, y in X.items():
        n, name, row, part = sorted(y)[len(y) // 2]; signal = name.split(" · ")[1] if part == "I" else None; out[k] = dict(row=row, name=name, pool=part, signal=signal, tf=int(signal.rsplit(" M", 1)[1]) if signal else None, trades=n, among=len(y))
    return out


def fit(base, p, start=800000, turns=6):
    """แรงที่ทำให้กำไรสุทธิที่ไม้ได้จริง = (ค่าวิกฤต + 1.28) × ความคลาด · เทียบคู่กับโลกเดียวกันที่ไม่ฝัง เพื่อไม่ให้โชคของเลขสุ่มปนในขนาด"""
    zero = []; m = lambda y, k: float(np.mean([r[k] for r in y])); aim = lambda y: (m(y, "crit") + 1.28) * float(np.sqrt(np.mean([r["se"] ** 2 for r in y]))) + m(y, "gross") - m(y, "net"); size = None
    for turn in range(turns):                                                                        # สองรอบแรก 10 โลกเพื่อเข้าใกล้ จากนั้น 40 โลก
        n = 10 if turn < 2 else 40; zero += [planted(base, p, s, 0., False) for s in range(start + len(zero), start + n)]; size = size or aim(zero); y = [planted(base, p, s, size, False) for s in range(start, start + n)]; gain = m(y, "gross") - m(zero, "gross"); want = aim(y); print(p["name"], f"แรง ${size:.3f} · ไม้ได้ ${gain:.3f} · เป้า ${want:.3f}", flush=True); assert gain > 0, "แรงที่ฝังไม่ถึงไม้"
        if n == 40 and abs(gain / want - 1) < .02: break
        size *= want / gain
    assert abs(gain / want - 1) < .02, "ปรับแรงไม่เข้าเป้า"; return dict(size=size, gain=gain, want=want, net=want - (m(y, "gross") - m(y, "net")), wipe2=float(-np.log(.02) * m(y, "sd") ** 2 / 200))      # wipe2 = กำไรสุทธิที่โอกาสล้างทุน $100 ตามสูตร 2% ใช้แสดงคู่กัน


def each(out, seeds, run):
    """ทีละโลก เขียนทันที · ข้ามโลกที่มีผลแล้ว"""
    old = [json.loads(x) for x in open(out, encoding="utf-8")] if os.path.exists(out) else []; done = {r["seed"] for r in old}; me = START
    if any(r["code"] != me for r in old): raise SystemExit(f"STOP {out} มีผลจากโค้ดคนละรุ่น")
    for s in seeds:
        if s in done: continue
        R.stop_here(); a = time.time(); r = dict(seed=s, code=me, **run(s), seconds=round(time.time() - a))
        if code() != START: raise SystemExit("STOP มีโมดูลที่ถูกเรียกระหว่างคำนวณ แต่ไม่อยู่ใน LATER หรือไฟล์โค้ดเปลี่ยนระหว่างรัน")
        with open(out, "a", encoding="utf-8") as f: f.write(json.dumps(r, ensure_ascii=False) + "\n")


def main(a):
    if a[0] == "--selftest": return selftest()
    if a[0] == "judge": return 0 if judge(a[1]) == "PASS" else 1
    R.limit_memory(8); base = Base(a[-5:]); load = lambda f: json.load(open(f, encoding="utf-8"))
    def save(f, x):
        with open(f, "w", encoding="utf-8") as h: json.dump(x, h, ensure_ascii=False, indent=1)
    if a[0] == "null": each(a[4], range(int(a[2]), int(a[3])), lambda s: null(base, a[1], s))
    elif a[0] in ("early", "jump"): each(a[3], range(int(a[1]), int(a[2])), lambda s: null(base, "O", s, a[0] == "early", a[0] == "jump"))
    elif a[0] == "choose": x = choose(base); save(a[1], x); print(json.dumps(x, ensure_ascii=False, indent=1))
    elif a[0] == "size": again = a[1].endswith("2"); x = fit(base, load(a[2])[a[1].rstrip("2")], 850000 if again else 800000); y = load(a[3]) if os.path.exists(a[3]) else {}; y[a[1]] = dict(x, code=code()); save(a[3], y); print(a[1], x)
    elif a[0] == "plant": p, z = load(a[4])[a[1].rstrip("2")], load(a[5])[a[1]]; x = z["size"]; assert z["code"] == code(), "ขนาดมาจากโค้ดคนละรุ่น"; o = 600000 if a[1].endswith("2") else 500000; each(a[6], range(o + int(a[2]), o + int(a[3])), lambda s: dict(planted(base, p, s, x), size=x, cell=p["name"]))
    else: raise SystemExit(__doc__)


# ---------- อ่านผล ----------
OLD, NEW, LAST, ROW33, KEPT = "28c03d6d581f147f", "a034b0e6ebd628b9", "b087fd8af07a114a", "357dcdc4838c1f30", ("null_I", "plant_trail", "plant_flip"); UNIT, MARKETS = "a21f17b8a6bbffd1", ("null_O", "early", "jump")      # แผน 8.16: แก้เฉพาะแถว 225 และ 331 ซึ่งสามชุดนี้ไม่เรียก ผลของโค้ดเดิมจึงใช้ต่อได้ เฉพาะลายนิ้วมือสองค่านี้ และหลังพิสูจน์ว่าตัวเลขดิบเท่ากัน · แผน 8.19: LAST แก้เฉพาะวิธีเรียนแถว 033 ซึ่งด่านไม่เรียก ทุกชุดจึงใช้ผลของ NEW ต่อได้ · แผน 8.21: ROW33 แก้เฉพาะ r33 และ passed ซึ่งด่านไม่เรียก · แผน 8.26: UNIT แก้หน่วยของค่าเงินและเงินใน real.pair · ชุดใน MARKETS เรียกตลาดเหล่านี้ จึงรับเฉพาะผลของ UNIT · ชุดอื่นไม่เรียก ใช้ผลเดิมต่อได้หลังพิสูจน์ว่าตัวเลขเท่ากัน


def over(X):
    """การนับทุกระดับ: พบ ÷ ที่ควรได้ ต่อกลุ่ม · ขอบล่าง 95% หักจำนวนกลุ่ม ความคลาดข้ามโลก → [(กลุ่ม, ระดับ, ควรได้, พบ, ขอบล่าง หรือ None = น้อยเกินไป)]"""
    G = sorted({g for r in X for g in r["by"]}); q = stats.norm.ppf(1 - .05 / max(len(G) * len(LEVELS), 1)); out = []
    for g in G:
        for k, a in enumerate(LEVELS):
            y = np.array([r["by"].get(g, [0] * 4) for r in X], float); want, got = y[:, 0] * a, y[:, 1 + k]; e = want.sum(); ratio = got.sum() / e; se = np.sqrt(((got - ratio * want) ** 2).sum() * len(X) / max(len(X) - 1, 1)) / e; out.append((g, a, e, int(got.sum()), None if e < 10 else ratio - q * se))
    return out


def show(X, title):
    T = over(X); print(f"\n{title} · {len(X)} โลก\n| กลุ่ม | ระดับ | ควรได้ | พบ | เท่า | ขอบล่าง | ผล |\n|---|---|---|---|---|---|---|")
    for g, a, e, n, lo in T: print(f"| {g} | {a:.2%} | {e:.1f} | {n} | {n / e:.2f} | {'–' if lo is None else f'{lo:.2f}'} | {'น้อยเกินไป ตัดสินไม่ได้' if lo is None else 'เกิน' if lo > 1.5 else 'ไม่เกิน'} |")
    return [x for x in T if x[4] is not None and x[4] > 1.5]


def judge(folder):
    """คำตัดสินของด่าน ตามแผนหัวข้อ 4"""
    now = code(); used = {}
    def read(name):
        fit = {now} if name in MARKETS and now == UNIT else {now, NEW, LAST, ROW33} | ({OLD} if name in KEPT else set()) if now == UNIT else {now} | ({NEW} if now in (LAST, ROW33) else set()) | ({LAST} if now == ROW33 else set()) | ({OLD} if name in KEPT and now in (NEW, LAST, ROW33) else set()); X = {}; key = next(k for k in WORLDS if name.startswith(k)); a, b = WORLDS[key]
        for f in sorted(glob.glob(os.path.join(folder, name + "*.jsonl"))):
            for r in map(json.loads, open(f, encoding="utf-8")):
                if r["seed"] in X or not a <= r["seed"] < b or r["code"] not in fit: raise SystemExit(f"STOP {f}: เลขสุ่ม {r['seed']} ซ้ำ นอกชุดที่ตรึง หรือมาจากโค้ดคนละรุ่น ({r['code']} ตอนนี้ {now})")
                X[r["seed"]] = r; used.setdefault(name, {}).setdefault(r["code"], 0); used[name][r["code"]] += 1
        return X
    O, I = read("null_O"), read("null_I"); both = sorted(set(O) & set(I)); ok = {}; print("ราคาจำลองทั้งหมด ไม่ใช่ทอง · จำนวนการทดสอบที่ใช้คิดค่าวิกฤต", FULL, "บวกที่เคยเปิด", R.PRIOR)
    n = len(both); bad = sum(bool(O[s]["bad"] or I[s]["bad"]) for s in both); loose = sum(bool(O[s]["loose"] or I[s]["loose"]) for s in both); rate = lambda k, m: (stats.beta.ppf(.025, k, m - k + 1) if k else 0., stats.beta.ppf(.975, k + 1, m - k) if k < m else 1.)
    for name, X in (("ชุดอื่น", O), ("อินดิเคเตอร์", I)): k = sum(bool(r["bad"]) for r in X.values()); print(name, "แจ้งผิด", k, "จาก", len(X), "โลก"); [print("  ", s, r["bad"][:5]) for s, r in X.items() if r["bad"]]
    if n: lo, hi = rate(bad, n); print(f"รวม: แจ้งผิด {bad} จาก {n} โลก = {bad / n:.1%} (ช่วง 95% {lo:.1%}–{hi:.1%}) · โค้ดผิด หารจำนวนการทดสอบสิบเท่า {loose} โลก"); ok["แจ้งผิดรวม"] = False if bad >= LINE or lo > .05 else None if n < 400 else True; ok["โค้ดผิด: หารสิบเท่า"] = True if loose >= LINE else None if n < 400 else False
    for name, X in (("ชุดอื่น", O), ("อินดิเคเตอร์", I)):
        if X: high = show(list(X.values()), "นับทุกระดับ " + name); ok["นับทุกระดับ " + name] = False if high else None if len(X) < 400 else True
    E, J = read("early"), read("jump")
    if E: ok["โค้ดผิด: เข้าก่อนหนึ่งแท่ง"] = bool(show(list(E.values()), "โค้ดผิด เข้าก่อนหนึ่งแท่ง")) if len(E) >= 40 else None
    ok["ราคากระโดดรันครบ (ไม่ตัดสินค่า)"] = True if len(J) == 60 else None
    if J: show(list(J.values()), "ราคากระโดด (รายงานอย่างเดียว)"); print("แจ้งผิด", sum(bool(r["bad"]) for r in J.values()), "จาก", len(J), "โลก")
    Y = [r for X in (O, I, E, J) for r in X.values()]; wide = sum(r["bound"] for r in Y); print("ช่องที่ขอบล่างซึ่งคำตัดสินใช้สูงกว่าที่ค่าวิกฤตยอมให้:", wide, "จาก", len(Y), "โลก"); ok["ขอบล่างของคำตัดสิน"] = False if wide else True if len(both) >= 400 else None
    aim = json.load(open(os.path.join(folder, "size.json"), encoding="utf-8")) if os.path.exists(os.path.join(folder, "size.json")) else {}
    for k in KINDS:
        first, second = list(read("plant_" + k).values()), list(read("plant2_" + k).values())
        if not first and not second: ok["ฝัง " + k] = None; continue
        def look(X, name):
            hit = sum(r["answer"] in ("มีกำไรจริง", R.SAME) for r in X); strict = sum(r["net"] > 1.5 * r["crit"] * r["se"] for r in X); want = aim[name]["net"]; real_ = float(np.mean([r["net"] for r in X])); short = (want - real_) / float(np.sqrt(np.mean([r["se"] ** 2 for r in X]))); wrong = sum(r["lo39"] > r["net"] - r["crit"] * r["se"] + 1e-9 or r["answer"] in ("มีกำไรจริง", R.SAME) and not (r["lo39"] > 0 and r["late"] > 0) for r in X); missed = len(X) - hit > 200 - NEED
            print(f"ฝัง {name}: เจอ {hit} จาก {len(X)} · สุทธิ ${real_:.3f} เป้า ${want:.3f} ต่ำกว่าเป้า {short:+.2f} เท่าของความคลาด · ค่าวิกฤตสูงผิด 1.5 เท่าเจอ {strict} · คำตอบขัดกับขอบล่างหรือผลเข้าช้า {wrong} โลก"); return wrong or strict >= NEED, missed, missed and short > .2
        bad_, missed, weak = look(first, k) if first else (False, False, False); again = weak and not bad_ and len(first) == 200
        if second and not again: raise SystemExit(f"STOP มีผลฝังรอบสองของ {k} ทั้งที่รอบแรกไม่มีสิทธิ์ฝังใหม่")
        if second: bad_, missed, weak = look(second, k + "2"); ok["ฝัง " + k] = False if bad_ or missed else None if len(second) < 200 else True; continue
        if again: print("   ฝังไม่ถึงขนาด: ปรับแรงใหม่ด้วยเลขสุ่มชุดใหม่ได้หนึ่งครั้ง (plant2)")
        ok["ฝัง " + k] = False if bad_ else None if weak else False if missed else None if len(first) < 200 else True
    for k in ("แจ้งผิดรวม", "โค้ดผิด: หารสิบเท่า", "นับทุกระดับ ชุดอื่น", "นับทุกระดับ อินดิเคเตอร์", "โค้ดผิด: เข้าก่อนหนึ่งแท่ง", "ขอบล่างของคำตัดสิน"): ok.setdefault(k, None)
    for k, v in ok.items(): print(k, "·", {True: "ผ่าน", False: "ไม่ผ่าน", None: "ยังไม่ครบ"}[v])
    print("ผลมาจากโค้ดรุ่นใด (จำนวนโลก):", {k: v for k, v in used.items() if set(v) != {now}} or f"ทุกชุดจาก {now}")
    end = "FAIL" if False in ok.values() else "ยังไม่ครบ" if None in ok.values() else "PASS"; print("GATE", end); return end


def judged():
    """ไล่คำตัดสินของด่านกับโฟลเดอร์ผลที่แต่งขึ้น: ครบและถูก = PASS · ผิดทีละเรื่องต้องได้คำตอบตามแผน"""
    g = np.random.default_rng(5); me = code(); crit, se = 4.5, .1; want = (crit + 1.28) * se
    def rows(n, p, k=600): return [[k, *(int(v) for v in g.poisson(k * np.array(LEVELS) * p))] for _ in range(n)]
    def nulls(n, bad=0, loose=60, bound=0, part="O", at=0): return [dict(seed=s, code=me, bad=["c ตาม"] if at <= s < at + bad else [], loose=int(s < loose), bound=bound, by={f"{part} plain 100+ วัน": v}) for s, v in enumerate(rows(n, 1.))]
    def plant(hit, n=200, low=0., start=500000, k=1.): return [dict(seed=start + s, code=me, net=want - low * se, se=se, crit=crit * k, lo39=.05 if s < hit else -.1, late=1., answer="มีกำไรจริง" if s < hit else "บอกไม่ได้") for s in range(n)]
    good = {"null_O": nulls(400), "null_I": nulls(400, part="I"), "early": [dict(r, by={"O plain 100+ วัน": v}) for r, v in zip(nulls(40), rows(40, 4.))], "jump": nulls(60), **{"plant_" + k: plant(180) for k in KINDS}}; size = {k: dict(net=want) for k in (*KINDS, *(k + "2" for k in KINDS))}; end = {}
    cases = {"ถูกครบ": ({}, "PASS"), "แจ้งผิด 12": ({"null_O": nulls(400, 12)}, "PASS"), "แจ้งผิด 13": ({"null_O": nulls(400, 13)}, "FAIL"), "แจ้งผิด 13 ก่อนครบ": ({"null_O": nulls(100, 13)}, "FAIL"), "ขาดหนึ่งโลก": ({"null_I": nulls(399, part="I")}, "ยังไม่ครบ"), "โค้ดผิดหารสิบจับไม่ได้": ({"null_O": nulls(400, 0, 5), "null_I": nulls(400, 0, 5, part="I")}, "FAIL"), "ขอบล่างหลวมหนึ่งช่องต่อโลก": ({"null_I": nulls(400, bound=1, part="I")}, "FAIL"), "เข้าก่อนแท่งจับไม่ได้": ({"early": nulls(40)}, "FAIL"), "นับทุกระดับเกิน": ({"null_I": [dict(r, by={"I plain 100+ วัน": v}) for r, v in zip(nulls(400), rows(400, 3.))]}, "FAIL"),
             "ฝังเจอ 160": ({"plant_flip": plant(160)}, "PASS"), "ฝังเจอ 159 ถึงขนาด": ({"plant_flip": plant(159)}, "FAIL"), "ฝังเจอ 159 ไม่ถึงขนาด": ({"plant_flip": plant(159, low=.3)}, "ยังไม่ครบ"), "ฝังใหม่แล้วเจอ": ({"plant_flip": plant(159, low=.3), "plant2_flip": plant(170, start=600000)}, "PASS"), "ฝังใหม่ยังไม่ถึง": ({"plant_flip": plant(159, low=.3), "plant2_flip": plant(159, low=.3, start=600000)}, "FAIL"), "พลาดเกิน 40 ก่อนครบ": ({"plant_flip": plant(20, 80)}, "FAIL"), "ยังไม่ฝัง": ({"plant_trail": []}, "ยังไม่ครบ"), "ค่าวิกฤตสูงยังเจอ": ({"plant_flip": plant(180, k=.5)}, "FAIL"), "คำตอบขัดขอบล่าง": ({"plant_flip": [dict(r, lo39=-.1) for r in plant(180)]}, "FAIL"),
             "ฝังรอบสองโดยไม่มีสิทธิ์": ({"plant_flip": plant(159), "plant2_flip": plant(170, start=600000)}, "STOP"), "แจ้งผิดคนละโลก 7 และ 6": ({"null_O": nulls(400, 7), "null_I": nulls(400, 6, part="I", at=50)}, "FAIL"), "แจ้งผิดเจ็ดโลกเดียวกัน": ({"null_O": nulls(400, 7), "null_I": nulls(400, 7, part="I")}, "PASS"), "เข้าช้าไม่กำไรแต่ตอบว่ามี": ({"plant_flip": [dict(r, late=-.1) for r in plant(180)]}, "FAIL"), "ฝังรอบสองยังไม่ครบ": ({"plant_flip": plant(159, low=.3), "plant2_flip": plant(80, 100, start=600000)}, "ยังไม่ครบ"), "เลขสุ่มซ้ำสองไฟล์": ({"null_O_b": nulls(1)}, "STOP"), "ไม่ได้รันโลกกระโดด": ({"jump": nulls(59)}, "ยังไม่ครบ"),
             "เลขสุ่มนอกชุด": ({"jump": nulls(61)}, "STOP"), "โค้ดคนละรุ่น": ({"jump": [dict(r, code="x") for r in nulls(60)]}, "STOP"),
             "I รุ่นเดิมปนรุ่นใหม่": ({"null_I": [dict(r, code=OLD) if r["seed"] < 300 else r for r in nulls(400, part="I")]}, "PASS" if me in (NEW, LAST, ROW33, UNIT) else "STOP"), "ฝัง trail รุ่นเดิม": ({"plant_trail": [dict(r, code=OLD) for r in plant(180)]}, "PASS" if me in (NEW, LAST, ROW33, UNIT) else "STOP"), "I รุ่นที่สาม": ({"null_I": [dict(r, code="x") for r in nulls(400, part="I")]}, "STOP"), "O รุ่นก่อนแก้ 033": ({"null_O": [dict(r, code=NEW) if r["seed"] < 300 else r for r in nulls(400)]}, "PASS" if me in (NEW, LAST, ROW33) else "STOP"), "O รุ่นก่อนแก้ค่าเฉลี่ยของ 033": ({"null_O": [dict(r, code=LAST) if r["seed"] < 300 else r for r in nulls(400)]}, "PASS" if me in (LAST, ROW33) else "STOP"), "O รุ่นที่สาม": ({"null_O": [dict(r, code="x") for r in nulls(400)]}, "STOP"), "O รุ่นเดิม": ({"null_O": [dict(r, code=OLD) for r in nulls(400)]}, "STOP"), **{f"{k} ก่อนแก้หน่วย": ({k: [dict(r, code=ROW33) if r["seed"] < 1 else r for r in good[k]]}, "PASS" if me == ROW33 else "STOP") for k in ("null_O", "early", "jump")}, "ฝัง plain ก่อนแก้หน่วย": ({"plant_plain": [dict(r, code=NEW) for r in plant(180)]}, "PASS" if me in (NEW, LAST, ROW33, UNIT) else "STOP"), "ฝัง plain รุ่นเดิม": ({"plant_plain": [dict(r, code=OLD) for r in plant(180)]}, "STOP")}
    for name, (new, need) in cases.items():
        with tempfile.TemporaryDirectory() as d:
            json.dump(size, open(os.path.join(d, "size.json"), "w")); X = {**good, **new}
            for k, v in X.items():
                with open(os.path.join(d, k + ".jsonl"), "w", encoding="utf-8") as h: h.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in v)
            with open(os.devnull, "w") as mute, contextlib.redirect_stdout(mute):
                try: end[name] = judge(d)
                except SystemExit: end[name] = "STOP"
        assert end[name] == need, (name, end[name], need)
    return len(cases)


def selftest():
    g = np.random.default_rng(3); n = FULL["O"] + R.PRIOR["O"]; assert FULL["I"] == 5442, FULL; assert START in (OLD, NEW, LAST, ROW33, UNIT), f"โค้ด {START} ไม่ใช่รุ่นที่แผนรับ judge จะหยุดกับผลของรุ่นก่อน"
    def fake(scale, m=400, k=600): return [dict(report=False, days=200, se=1., gross=float(z), net=0., lo39=-9., pool="O", id=0, name="c", way="ตาม", crit=R.crit("O", FULL["O"], 199)) for z in stats.t.rvs(199, size=k, random_state=g) * scale]
    good = [count(fake(1.), {0: "plain"}) for _ in range(200)]; T = over(good); assert not [x for x in T if x[4] is not None and x[4] > 1.5] and abs(T[0][3] / T[0][2] - 1) < .1, T
    bad = [count(fake(1.4), {0: "plain"}) for _ in range(60)]; assert [x for x in over(bad) if x[4] is not None and x[4] > 1.5]; assert over(good[:1])[2][4] is None                                                # กลุ่มที่ควรได้ไม่ถึง 10 ครั้ง = ตัดสินไม่ได้
    c = R.crit("O", FULL["O"], 199); y = count([dict(report=a, days=d, se=1., gross=c + b, net=0., lo39=-c + (.1 if b < 0 else 0.), pool="O", id=0, name="c", way="ตาม", crit=c) for a, d, b in ((False, 200, .01), (False, 200, -.01), (True, 200, 1.), (False, 20, 1.))], {0: "plain"}); assert len(y["bad"]) == 1 and y["loose"] == 2 and y["bound"] == 1 and y["by"] == {"O plain 100+ วัน": [2, 2, 2, 2]}, y
    t = np.arange(400000) + 22000000; r = np.log(path(t, 7)[3]); d = np.mean([np.exp(np.log(path(t[:20000], s)[3][-1]) - np.log(1500)) - 1 for s in range(300)]); assert abs(d) < 3 * V * 20000 ** .5 * 1.1 / 300 ** .5, d
    p = np.zeros(len(t)); p[1000:1010] = 1e-4; assert abs(np.log(path(t, 7, p)[3])[1009] - r[1009] - 1e-3) < 1e-5 and np.array_equal(np.log(path(t, 7, p)[3])[:1000], r[:1000]); a = path(t, 7, jump=((np.array([500]), 1e-2),)); assert abs(a[0][500] / a[3][499] - 1) > 1e-4 and abs(a[0][499] / a[3][498] - 1) < 1e-9
    assert R.counts is COUNTS
    with only("O"): assert R.counts([]) == FULL
    assert R.counts is COUNTS and R.sig_in1.signals is SIGNALS[3]; n = judged(); print("SELFTEST PASS · คำตัดสินที่ไล่", n, "กรณี · โค้ด", code(), "· จำนวนการทดสอบเต็ม", FULL)


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
