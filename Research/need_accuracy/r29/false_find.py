"""r29 ด่านก่อนเปิดทอง: ทั้งสายรับสูตรปลอมบ่อยแค่ไหน และหาสูตรจริงเจอไหม · แผน ../r29_false_find_plan.md · ราคาทองเป็นราคาจำลองทั้งเส้น (วันเวลา spread ปฏิทิน และตลาดอื่นของจริง)
usage: false_find.py null <O|I> <เริ่ม> <จบ> <out.jsonl> <5 ข้อมูล>       โลกไม่มีผล · O = ทุกแถวยกเว้น 235 236 · I = 235 236
       false_find.py early|jump <เริ่ม> <จบ> <out.jsonl> <5 ข้อมูล>      โค้ดผิดโดยตั้งใจ (เข้าก่อนหนึ่งแท่ง) · โลกที่กระโดด · เฉพาะ O
       false_find.py choose <plant.json> <5 ข้อมูล>                       เลือกช่องที่จะฝังจากจำนวนไม้ ไม่ดูกำไร
       false_find.py size <ชนิด> <plant.json> <size.json> <5 ข้อมูล>     ปรับแรงบนเลขสุ่มแยก
       false_find.py plant <ชนิด> <เริ่ม> <จบ> <plant.json> <size.json> <out.jsonl> <5 ข้อมูล>
       false_find.py judge <โฟลเดอร์> | --selftest
5 ข้อมูล = <M1> <data> <fx.npz> <ag.npz> <cot_gold.csv> · โลกที่มีผลในไฟล์แล้วจะข้าม จึงหยุดและทำต่อได้"""
import contextlib, glob, json, os, sys, time
import numpy as np
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import defs as F, real, run29 as R
LEVELS, KINDS, LINE, NEED, V = (.01, .001, .0001), ("plain", "target", "trail", "flip", "limit"), 13, 160, 2e-4
TAUGHT = sum(F.cells(d) for d in F.A + F.B if d in F.B and d["rows"][0] != 251 or d["rows"][0] == 54)      # ช่องของวิธีเรียน (แถว 54 อยู่ใน F.A แต่ตัวรันสร้างจากวิธีเรียน · แถว 251 รายงานอย่างเดียว)
FULL = {"I": sum(F.cells(d) for d in F.A if d["rows"][0] in (235, 236)), "O": sum(F.cells(d) * (1 + (d["side"] == "learn")) for d in F.A if d["rows"][0] not in (54, 235, 236)) + TAUGHT}      # จำนวนการทดสอบเต็มของ GA-1 รวมวิธีเรียน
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
    return dict(bad=bad, loose=int(loose), by=by)


class Ahead(R.Fill):
    """โค้ดผิดโดยตั้งใจ: เข้าก่อนนาทีตัดสินใจหนึ่งแท่ง"""
    def __call__(self, c, stop=True, delay=0): return super().__call__(c, stop, delay - 1)


def null(base, part, seed, wrong=False, jump=False):
    """หนึ่งโลก · ชุดอินดิเคเตอร์คิดทีละกรอบเวลาแท่งเพื่อไม่ให้หน่วยความจำเต็ม: ช่องเดิมครบ ค่าวิกฤตจากจำนวนเต็ม และใช้ตารางไม้ร่วมกัน"""
    w = base.world(seed, jump=jump); fill = R.Fill; shared = (Ahead if wrong else fill)(w); n, out = 0, dict(bad=[], loose=0, by={})
    for tf in R.sig_in1.Q.TFS if part == "I" else (None,):
        with only(part, tf=tf):
            C = R.cells(w); n += COUNTS(C)[part]
            if wrong:
                C = [c for c in C if c["row"] != 285]                                                # แถว 285 เติมไม้จาก tick เข้าก่อนไม่ได้
                for k, c in enumerate(C): c["id"] = k
            R.Fill = lambda w: shared
            try: rows = R.table(w, C)[0]
            finally: R.Fill = fill
        y = count(rows, {c["id"]: c["kind"] for c in C}); out["bad"] += y["bad"]; out["loose"] += y["loose"]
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


def fit(base, p, seeds=range(800000, 800010), turns=5):
    """แรงที่ทำให้กำไรสุทธิที่ไม้ได้จริง = (ค่าวิกฤต + 1.28) × ความคลาด · เทียบคู่กับโลกเดียวกันที่ไม่ฝัง เพื่อไม่ให้โชคของเลขสุ่มปนในขนาด"""
    zero = [planted(base, p, s, 0., False) for s in seeds]; m = lambda y, k: float(np.mean([r[k] for r in y])); aim = lambda y: (m(y, "crit") + 1.28) * float(np.sqrt(np.mean([r["se"] ** 2 for r in y]))) + m(y, "gross") - m(y, "net"); size = aim(zero)
    for _ in range(turns):
        y = [planted(base, p, s, size, False) for s in seeds]; gain = m(y, "gross") - m(zero, "gross"); want = aim(y); print(p["name"], f"แรง ${size:.3f} · ไม้ได้ ${gain:.3f} · เป้า ${want:.3f}", flush=True); assert gain > 0, "แรงที่ฝังไม่ถึงไม้"
        if abs(gain / want - 1) < .02: break
        size *= want / gain
    assert abs(gain / want - 1) < .05, "ปรับแรงไม่เข้าเป้า"; return dict(size=size, gain=gain, want=want, net=want - (m(y, "gross") - m(y, "net")), wipe2=float(-np.log(.02) * m(y, "sd") ** 2 / 200))      # wipe2 = กำไรสุทธิที่โอกาสล้างทุน $100 ตามสูตร 2% ใช้แสดงคู่กัน


def each(out, seeds, run):
    """ทีละโลก เขียนทันที · ข้ามโลกที่มีผลแล้ว"""
    done = {json.loads(x)["seed"] for x in open(out, encoding="utf-8")} if os.path.exists(out) else set()
    for s in seeds:
        if s in done: continue
        R.stop_here(); a = time.time(); r = dict(seed=s, **run(s), seconds=round(time.time() - a))
        with open(out, "a", encoding="utf-8") as f: f.write(json.dumps(r, ensure_ascii=False) + "\n")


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
    def read(name):
        X = {}
        for f in sorted(glob.glob(os.path.join(folder, name + "*.jsonl"))):
            for x in open(f, encoding="utf-8"): r = json.loads(x); assert r["seed"] not in X, (f, r["seed"]); X[r["seed"]] = r
        return X
    O, I = read("null_O"), read("null_I"); both = sorted(set(O) & set(I)); ok = {}; print("ราคาจำลองทั้งหมด ไม่ใช่ทอง · จำนวนการทดสอบที่ใช้คิดค่าวิกฤต", FULL, "บวกที่เคยเปิด", R.PRIOR)
    n = len(both); bad = sum(bool(O[s]["bad"] or I[s]["bad"]) for s in both); loose = sum(bool(O[s]["loose"] or I[s]["loose"]) for s in both); rate = lambda k, m: (stats.beta.ppf(.025, k, m - k + 1) if k else 0., stats.beta.ppf(.975, k + 1, m - k) if k < m else 1.)
    for name, X in (("ชุดอื่น", O), ("อินดิเคเตอร์", I)): k = sum(bool(r["bad"]) for r in X.values()); print(name, "แจ้งผิด", k, "จาก", len(X), "โลก"); [print("  ", s, r["bad"][:5]) for s, r in X.items() if r["bad"]]
    if n: lo, hi = rate(bad, n); print(f"รวม: แจ้งผิด {bad} จาก {n} โลก = {bad / n:.1%} (ช่วง 95% {lo:.1%}–{hi:.1%}) · โค้ดผิด หารจำนวนการทดสอบสิบเท่า {loose} โลก"); ok["แจ้งผิดรวม"] = None if n < 400 else bad < LINE and lo <= .05; ok["โค้ดผิด: หารสิบเท่า"] = None if n < 400 else loose >= LINE
    for name, X in (("ชุดอื่น", O), ("อินดิเคเตอร์", I)):
        if X: high = show(list(X.values()), "นับทุกระดับ " + name); ok["นับทุกระดับ " + name] = False if high else None if len(X) < 400 else True
    E, J = read("early"), read("jump")
    if E: ok["โค้ดผิด: เข้าก่อนหนึ่งแท่ง"] = bool(show(list(E.values()), "โค้ดผิด เข้าก่อนหนึ่งแท่ง")) if len(E) >= 40 else None
    if J: show(list(J.values()), "ราคากระโดด (รายงานอย่างเดียว)"); print("แจ้งผิด", sum(bool(r["bad"]) for r in J.values()), "จาก", len(J), "โลก")
    for k in KINDS:
        X = list(read("plant_" + k).values()); hit = sum(r["answer"] in ("มีกำไรจริง", R.SAME) for r in X); strict = sum(r["net"] > 1.5 * r["crit"] * r["se"] for r in X)
        if X: print(f"ฝัง {k}: เจอ {hit} จาก {len(X)} · กำไรสุทธิเฉลี่ย ${np.mean([r['net'] for r in X]):.3f} · ค่าวิกฤตสูงผิด 1.5 เท่าเจอ {strict}")
        ok["ฝัง " + k] = None if len(X) < 200 else hit >= NEED and strict < NEED
    for k in ("แจ้งผิดรวม", "โค้ดผิด: หารสิบเท่า", "นับทุกระดับ ชุดอื่น", "นับทุกระดับ อินดิเคเตอร์", "โค้ดผิด: เข้าก่อนหนึ่งแท่ง"): ok.setdefault(k, None)
    for k, v in ok.items(): print(k, "·", {True: "ผ่าน", False: "ไม่ผ่าน", None: "ยังไม่ครบ"}[v])
    end = "FAIL" if False in ok.values() else "ยังไม่ครบ" if None in ok.values() else "PASS"; print("GATE", end); return end


def selftest():
    g = np.random.default_rng(3); n = FULL["O"] + R.PRIOR["O"]; assert FULL["I"] == 5442, FULL
    def fake(scale, m=400, k=600): return [dict(report=False, days=200, se=1., gross=float(z), pool="O", id=0, name="c", way="ตาม", crit=R.crit("O", FULL["O"], 199)) for z in stats.t.rvs(199, size=k, random_state=g) * scale]
    good = [count(fake(1.), {0: "plain"}) for _ in range(200)]; T = over(good); assert not [x for x in T if x[4] is not None and x[4] > 1.5] and abs(T[0][3] / T[0][2] - 1) < .1, T
    bad = [count(fake(1.4), {0: "plain"}) for _ in range(60)]; assert [x for x in over(bad) if x[4] is not None and x[4] > 1.5]; assert over(good[:1])[2][4] is None                                                # กลุ่มที่ควรได้ไม่ถึง 10 ครั้ง = ตัดสินไม่ได้
    c = R.crit("O", FULL["O"], 199); y = count([dict(report=a, days=d, se=1., gross=c + b, pool="O", id=0, name="c", way="ตาม", crit=c) for a, d, b in ((False, 200, .01), (False, 200, -.01), (True, 200, 1.), (False, 20, 1.))], {0: "plain"}); assert len(y["bad"]) == 1 and y["loose"] == 2 and y["by"] == {"O plain 100+ วัน": [2, 2, 2, 2]}, y
    t = np.arange(400000) + 22000000; r = np.log(path(t, 7)[3]); d = np.mean([np.exp(np.log(path(t[:20000], s)[3][-1]) - np.log(1500)) - 1 for s in range(300)]); assert abs(d) < 3 * V * 20000 ** .5 * 1.1 / 300 ** .5, d
    p = np.zeros(len(t)); p[1000:1010] = 1e-4; assert abs(np.log(path(t, 7, p)[3])[1009] - r[1009] - 1e-3) < 1e-5 and np.array_equal(np.log(path(t, 7, p)[3])[:1000], r[:1000]); a = path(t, 7, jump=((np.array([500]), 1e-2),)); assert abs(a[0][500] / a[3][499] - 1) > 1e-4 and abs(a[0][499] / a[3][498] - 1) < 1e-9
    assert R.counts is COUNTS
    with only("O"): assert R.counts([]) == FULL
    assert R.counts is COUNTS and R.sig_in1.signals is SIGNALS[3]; print("SELFTEST PASS · จำนวนการทดสอบเต็ม", FULL)


def main(a):
    if a[0] == "--selftest": return selftest()
    if a[0] == "judge": return 0 if judge(a[1]) == "PASS" else 1
    R.limit_memory(8); base = Base(a[-5:]); load = lambda f: json.load(open(f, encoding="utf-8"))
    def save(f, x):
        with open(f, "w", encoding="utf-8") as h: json.dump(x, h, ensure_ascii=False, indent=1)
    if a[0] == "null": each(a[4], range(int(a[2]), int(a[3])), lambda s: null(base, a[1], s))
    elif a[0] in ("early", "jump"): each(a[3], range(int(a[1]), int(a[2])), lambda s: null(base, "O", s, a[0] == "early", a[0] == "jump"))
    elif a[0] == "choose": x = choose(base); save(a[1], x); print(json.dumps(x, ensure_ascii=False, indent=1))
    elif a[0] == "size": x = fit(base, load(a[2])[a[1]]); y = load(a[3]) if os.path.exists(a[3]) else {}; y[a[1]] = x; save(a[3], y); print(a[1], x)
    elif a[0] == "plant": p, x = load(a[4])[a[1]], load(a[5])[a[1]]["size"]; each(a[6], range(500000 + int(a[2]), 500000 + int(a[3])), lambda s: planted(base, p, s, x))
    else: raise SystemExit(__doc__)


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
