"""r29 แถว 240 และ 293 · แผน ../r29_math.md หัวข้อ 2 และ 8
gates.py old <จำนวนช่องแถวอื่น>       240: ขอบบนเป็นดอลลาร์ของ 144 ช่องลำดับแท่งและ 24 ช่องเชิงเส้นที่เคยวัดบนทองจริง (../in1_test.out) · ไม่เปิดผลใหม่
gates.py chain <จำนวนช่อง> <เริ่ม> <จบ>   293: ระบบที่ดีจริงผ่านด่านเรากี่ส่วน · ไม้สมมติ ไม่ใช้ราคาทอง
gates.py tests [ครั้ง] [4,23]          การทดสอบเกณฑ์ตัดสิน r29_worth_plan.md §8 ข้อ 3–8 · ไม้สมมติ
gates.py limits                        §11.7 ข้อ 7: ระบบกำไรศูนย์ผ่านข้อกำไรกี่ครั้ง และไม้ที่ข้ามได้ "ผ่าน" ตรงกับสูตรไหม · ไม้สมมติ
in1_test.out: g = กำไรก่อนต้นทุน ÷ ความแกว่ง · ช่วงในวงเล็บใช้ค่าวิกฤต 4.17 จึงได้ความคลาด = ครึ่งช่วง ÷ 4.17 · bp ของราคา × ราคาทองปัจจุบัน = ดอลลาร์ต่อ 0.01 lot"""
import os, re, sys
from datetime import datetime, timedelta
import numpy as np
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "Scripts")]
import run29 as R
LINE = re.compile(r"^([กข]) (.+?) · (\d+) ไม้ · แกว่ง ([\d.]+) bp · .*? · g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]")


def old(cells):
    c = R.crit("O", cells, 2316); out = []; none = {}; L = [m.groups() for m in map(LINE.match, open(os.path.join(HERE, "..", "in1_test.out"), encoding="utf-8")) if m]; assert len(L) == 168 and sum(x[0] == "ก" for x in L) == 144, len(L)
    for kind, name, n, bp, g, lo, hi in L:
        s = float(bp) * 1e-4 * R.PRICE; m, se = float(g) * s, (float(hi) - float(lo)) / 2 / 4.17 * s
        for way, v in (("ตาม", 1), ("สวน", -1)): top = v * m + c * se - .28; out.append((kind, name, way, int(n), v * m - .39, top)); none.setdefault((kind, name.split("ถือ ")[1].split()[0]), []).append(top <= 0)
    print(f"ที่มา: ทองจริง 2012–2020 (in1_test.out) · ค่าวิกฤต {c:.2f} · ราคาทอง ${R.PRICE:,.2f} · ดอลลาร์ต่อไม้ 0.01 lot\nช่อง × สองทิศ {len(out)}: ไม่มีกำไร (ขอบบน ≤ 0 ที่ $0.28) {sum(x[5] <= 0 for x in out)} · บอกไม่ได้ {sum(x[5] > 0 for x in out)} · ขอบบนสูงสุด ${max(x[5] for x in out):+.2f} ค่ากลาง ${np.median([x[5] for x in out]):+.2f}")
    for k, v in sorted(none.items(), key=lambda z: (z[0][0], int(z[0][1]))): print({"ก": "ลำดับแท่ง", "ข": "เส้นตรง"}[k[0]], "ถือ", k[1], f"นาที: ไม่มีกำไร {sum(v)} จาก {len(v)}")
    print("| แบบ | ช่อง | ทิศ | ไม้ | สุทธิ $0.39 | ขอบบน $0.28 |\n|---|---|---|---|---|---|"); [print(f"| {'ลำดับ' if a == 'ก' else 'เส้นตรง'} | {b} | {w} | {n} | {m:+.2f} | {h:+.2f} |") for a, b, w, n, m, h in out]


# ---------- 293 และการทดสอบเกณฑ์ (r29_worth_plan.md §8 ข้อ 3–8) ----------
_z = np.maximum(np.random.default_rng(0).standard_t(5, 2_000_000) / (5 / 3) ** .5, -2.5); BASE = float(_z.mean()), float(_z.std()); del _z
SD, SLOTS, GOLD = 4.7, np.arange(480, 6900, 62), (1., .75, 1.25)                                     # ความแกว่งต่อไม้ $ · นาทีเข้าในสัปดาห์ (ห่างกันอย่างน้อย 62 นาที ไม้จึงไม่ซ้อน) · ราคาทองสามค่าเหมือน ga1_open
PART_ = R.SHARE["S"] / len(R.SYSTEMS) / 2; KIND = {"ระบบรวม": (2015, PART_), "สูตรเดี่ยว": (2012, None)}                                      # ปีแรก, ส่วนแบ่งความผิดพลาดต่อฝั่ง (ตามจำนวนระบบ · None = ตามจำนวนช่อง)


def place(g, a, weeks, per, mean, keep=1.):
    """ไม้สมมติ per ไม้ทุกสัปดาห์ เริ่มวันจันทร์ a · mean(ปี, กลุ่มผันผวน) = กำไรสุทธิจริงต่อไม้ที่ $0.39 · ความแกว่ง SD หางหนา ตัดที่ 2.5 เท่า · แย่สุด = ระยะ stop + ต้นทุน เหมือนใบจริง · keep = สัดส่วนไม้ที่เหลือเมื่อแท่งบาง
    → ไม้, โอกาส (หนึ่งไม้หนึ่งโอกาส), สภาวะต่อไม้, สภาวะต่อสัปดาห์ (สุ่มใหม่ทุกสี่สัปดาห์ รู้ก่อนเข้า)"""
    import goal_measure as G
    wt = [np.repeat(g.integers(0, 3, weeks // 4 + 1), 4)[:weeks] for _ in range(2)]; w = np.repeat(np.arange(weeks), per); at = np.sort(np.argsort(g.random((weeks, len(SLOTS))), 1)[:, :per], 1).ravel(); k = g.random(len(w)) < keep; w, at = w[k], SLOTS[at[k]]
    T = [a + timedelta(days=7 * int(x), minutes=int(m)) for x, m in zip(w, at)]; e = (np.maximum(g.standard_t(5, len(w)) / (5 / 3) ** .5, -2.5) - BASE[0]) / BASE[1]; y = np.array([t.year for t in T]); x = np.broadcast_to(mean(y, wt[0][w]), len(w)) + SD * e; side = np.where(g.random(len(w)) < .5, 1, -1); stop = 2.5 * SD
    return [dict(entry=t, exit=t + timedelta(hours=1), side=int(s), pnl=float(v), worst=float(max(stop + .39, -v)), cost=.39, stop=stop, price=1., lot=.01) for t, s, v in zip(T, side, x)], [(t - timedelta(minutes=1), t + timedelta(hours=1), int(s), "") for t, s in zip(T, side)], [z[w] for z in wt], wt


def price(tr, k):
    """ราคาทอง k เท่า: การเคลื่อนและ stop เปลี่ยน ต้นทุนไม่เปลี่ยน"""
    import goal_measure as G
    return [dict(t, price=k * R.PRICE) for t in G.rescale(tr, k)]


def gain(tr, share):
    """ข้อ ก ของไม้สมมติ → (คำตอบ, ขอบล่างที่ $0.39, ขอบบนที่ $0.28, กำไรก่อนต้นทุน, วัน)"""
    net = np.array([t["pnl"] for t in tr]); day = np.array([t["exit"].toordinal() for t in tr]); s = R.T.tally(R.SimpleNamespace(day=day), np.arange(len(net)), net + .39, net, net + .11, np.arange(len(net))); q = stats.t.ppf(1 - share, s["days"] - 1); lo, hi = s["net"] - q * s["se"], s["low"] + q * s["se"]; k = np.arange(len(net)); lo = R.low39(R.SimpleNamespace(desk=R.SimpleNamespace(day=day), fresh=np.zeros(len(net), bool)), np.c_[k, k, k, net + .39, net, net + .11], s) if share == PART_ else lo; return ("มีกำไรจริง" if lo > 0 else "ไม่มีกำไร" if hi <= 0 else "บอกไม่ได้"), lo, hi, net + .39, day


def catch(tr, op, a, b, quick=False):
    """ข้อ จ ของไม้สมมติ ด้วย goal_measure ตัวเดิม · quick = ทางลัดเมื่อหนึ่งไม้คือหนึ่งโอกาสและเข้าครบ: ไม้ในโอกาส = ไม้ทั้งหมด (world เทียบกับตัวเต็มใน 3 ระบบแรกของทุกบรรทัด)"""
    import goal_measure as G, step5_sim as S5
    if quick: pnl = G.weeks(tr, a, b)[0]; lo, hi = G.bound(pnl, np.random.default_rng(G.SEED)); return G.v3(dict(unsaid=0, entered=len(tr), hi=hi, lo=lo, weeks=len(pnl)))
    _, _, inn, n, unsaid = S5.arrays(tr, op, a, b); lo, hi = G.bound(inn, np.random.default_rng(G.SEED)); return G.v3(dict(unsaid=unsaid, entered=int(n.sum()), hi=hi, lo=lo, weeks=len(inn)))


def world(z):
    """หนึ่งระบบสมมติผ่านการตัดสินจริงทั้งสามราคา (worth.assess และ worth.final) → ผลเป็นพจนานุกรม · z = (เลขสุ่ม, ไม้ต่อสัปดาห์, กำไรสุทธิจริงหรือฟังก์ชัน, ชนิด, ส่วนแบ่ง, รวมขั้นยืนยันไหม)"""
    import goal_measure as G, step5_sim as S5, worth as V
    seed, per, mean, kind, share, more = z; first = KIND[kind][0]; g = np.random.default_rng([seed, 293]); mean = SHAPE[mean[0]](*mean[1:]) if isinstance(mean, tuple) else (lambda y, v, m=mean: m); a, b = datetime(first, 1, 1), datetime(2021, 1, 1); start = G.monday(a) + timedelta(days=7 * (a.weekday() > 0)); weeks = (b - start).days // 7
    tr, op, tag, wt = place(g, start, weeks, per, mean); at = [price(tr, k) for k in GOLD]; A = [gain(x, share) for x in at]; real = [x[0] for x in A]; say = [catch(x, op, a, b, True) if real[0] == V.REAL else G.UNK for x in at]; assert seed > 2 or all(catch(x, op, a, b) == catch(x, op, a, b, True) for x in at), "ทางลัดข้อโอกาสไม่ตรงตัวเต็ม"; _, lo, hi, gross, day = A[0]; seen = G.YES if kind == "ระบบรวม" else V.UNSEEN; r = V.assess(at[0], gross, gross - .28, day, tag, ([], []), real[0], lo, hi, say[0], None, a, b, more=False, late=1., skip=seen); f = V.final(r, {n: (lambda m: dict(n=len(x), days=len(set(z[4].tolist())), each=m, late=m, real=z[0], chance=c, skip=seen, week=per, income=[0., m * per * 52, 0.]))(float(np.mean([t["pnl"] for t in x]))) for n, x, z, c in zip(("ต่ำ25", "สูง25"), at[1:], A[1:], [catch(x, op, a, b, True) for x in at[1:]] if real[0] == V.REAL else say[1:])})
    out = dict(base=real[0] == V.REAL, three=set(real) == {V.REAL}, pick=f["pick"], full=f["full"], short=r["short"] > 0, steady=r["steady"], pays=V.pays(r["n"], r["income"][0], r["income"][2], V.COST), high=r["group"]["ผันผวนสูง"]["said"], label="เคยไม่พอ" in V.first_line(r), alive=V.alive(r)); say5 = lambda v: v[1] == v[2] == G.YES
    if more: out.update({f"five{q}": bool(f["pick"] and say5(S5.judge(S5.arrays(*(lambda y: (price(y[0], 1.), y[1]))(place(g, G.monday(d) + timedelta(days=7), n, per, mean, q)), d, z), fast=True))) for q, d, z, n in ((1., datetime(2021, 1, 1), datetime(2027, 1, 1), 312), (.7, datetime(2003, 8, 1), datetime(2011, 1, 1), 386))})
    return out


SHAPE = {"ปีเดียว": lambda m, year: (lambda y, v: np.where(y == year, 6 * m, 0.)), "ผันผวนสูงขาดทุน": lambda up, down: (lambda y, v: np.where(v == 2, -down, up))}


def size(per, weeks, share, k=1., over=0., find=.9):
    """กำไรสุทธิจริงต่อไม้ที่ราคาทอง k เท่า ซึ่งขอบล่างที่ $0.39 ควรเกิน over ใน find ของครั้ง (noncentral t) · หน่วยเป็นดอลลาร์ที่ราคาฐาน"""
    from scipy.optimize import brentq
    n = per * weeks; df = min(per, 5) * weeks - 1; q = stats.t.ppf(1 - share, df); d = brentq(lambda d: stats.nct.sf(q, df, d) - find, 0, 20); return (d * SD * k / n ** .5 + over + .39) / k - .39


def rate(P, n, per, mean, kind="ระบบรวม", share=PART_, more=False, a=0): return P.map(world, [(s, per, mean, kind, share, more) for s in range(a, a + n)], chunksize=4)


def tests(n=200, pers=(4, 23)):
    """§8 ข้อ 3–8 · เส้นตรึงก่อนรัน · pers แยกรันพร้อมกันได้"""
    from multiprocessing import Pool
    import worth as V
    bad = []; c = lambda r, k, v=True: sum(x[k] == v for x in r); W = 312; share = PART_
    def need(what, got, line, most=False): ok = got <= line if most else got >= line; print(f"{'ok  ' if ok else 'FAIL'} {what}: {got} จาก {n} (ต้อง{'ไม่เกิน' if most else 'อย่างน้อย'} {line:g})", flush=True); bad.extend([] if ok else [what])
    with Pool(int(os.environ.get("R29_POOL", 1))) as P:
        seen = []; go = lambda *a, **k: (seen.extend(r := rate(P, n, *a, **k)), r)[1]
        for per in pers:
            r = go(per, -.39); need(f"3 · {per} ไม้ สุทธิ −$0.39 วินเลือกได้", c(r, "pick"), n / 200, True); r = go(per, 0.); need(f"3 · {per} ไม้ สุทธิศูนย์ ข้อ ก มีกำไรจริง", c(r, "base"), n / 100, True)
            m = size(per, W, share, .75); r = go(per, m); need(f"4 · {per} ไม้ กำไรจริง ${m:.2f} (ข้อ ก ควรเจอ 90% ที่ราคา −25%) วินเลือกได้", c(r, "pick"), .8 * n); need(f"6 · {per} ไม้ กำไรเท่ากันทุกปี ${m:.2f} สม่ำเสมอ", c(r, "steady", V.STEADY), .85 * n); need(f"6 · {per} ไม้ กำไรเท่ากันทุกปี ${m:.2f} ไม่สม่ำเสมอ", c(r, "steady", V.UNSTEADY), .05 * n, True); print(f"     รายงาน: ถึงเป้าครบ {c(r, 'full')} · ทุนเคยไม่พอ {c(r, 'short')} จาก {n}")
            p = size(per, W, share, 1., 12 * V.COST / (per * 52)); r = go(per, p); need(f"4 · {per} ไม้ กำไรจริง ${p:.2f} (ข้อคุ้มควรเจอ 90%) คุ้มที่ ${V.COST:g}", c(r, "pays", V.PAYS), .8 * n); q = 170 / (per * 52); r = go(per, q); need(f"5 · {per} ไม้ รายได้จริง $170 ต่อปี ได้คุ้ม", c(r, "pays", V.PAYS), .025 * n, True)
            r = go(per, ("ปีเดียว", m, 2017)); need(f"6 · {per} ไม้ กำไรอยู่ปีเดียว ได้สม่ำเสมอ", c(r, "steady", V.STEADY), .25 * n, True); d = size(per, W // 3, .025) + .11; r = go(per, ("ผันผวนสูงขาดทุน", 3., d)); need(f"7 · {per} ไม้ ช่วงผันผวนสูงขาดทุนจริง ${d:.2f} ได้ป้ายขาดทุน", c(r, "high", V.LOSES), .8 * n); need("7 · ติดป้ายขาดทุนหรือเฉลี่ยติดลบ แต่ได้ถึงเป้าครบ", sum(x["full"] and x["high"] in (V.LOSES, V.MINUS) for x in r), 0, True)
            for ruin in (.005, .02, .10, .30): m = -np.log(ruin) * SD ** 2 / 2 / (V.CASH - R.PRICE / V.LEV); r = go(per, m); print(f"     8 · รายงาน {per} ไม้ โอกาสล้างจริงตามสูตร {ruin:.1%} (กำไร ${m:.2f}): ทุนเคยไม่พอเมื่อเผื่อ stop {c(r, 'short')} จาก {n}", flush=True)
        if 23 in pers: r = go(23, .43); need("4 · 23 ไม้ กำไรจริง $0.43 วินเลือกได้", c(r, "pick"), .8 * n)
        need("8 · ทุนเคยไม่พอแต่ไม่มีป้ายบรรทัดแรก หรือได้ถึงเป้าครบ", sum(x["short"] != x["label"] or x["short"] and x["full"] for x in seen), 0, True)
    print("WORTH", "FAIL" if bad else "PASS", bad or ""); return not bad


def limits(zero=20000, skip=2000, W=312):
    """§11.7 ข้อ 7 · เส้นตรึงก่อนรัน · ใช้ run29.low39 และ run29.edge ตัวจริง · เลขสุ่มแยกทุกช่อง · อัตราหลุดที่สูงกว่าค่าวิกฤตสองเท่าถูกจับราว 74% สามเท่า 99.9%"""
    bad = []; at = np.arange(W)[:, None]; G_ = R.GOAL
    def draw(g, per, mean): w = SLOTS[np.argsort(g.random((W, len(SLOTS))), 1)[:, :per]]; n = W * per; return (at * 7 + w // 1440).ravel(), mean + SD * (np.maximum(g.standard_t(5, n) / (5 / 3) ** .5, -2.5) - BASE[0]) / BASE[1]
    for per in (4, 23):
        g = np.random.default_rng([1107, per]); n = W * per; k = np.arange(n); hit = miss = apart = 0
        for _ in range(zero): day, x = draw(g, per, .39); w = R.SimpleNamespace(desk=R.SimpleNamespace(day=day), fresh=np.zeros(n, bool)); lo = R.low39(w, np.c_[k, k, k, x, x - .39, x - .28], R.T.tally(w.desk, k, x, x - .39, x - .28, k)); lo2 = R.edge(w, k, x, x - .39, x - .28, k, len(R.SYSTEMS))[1]; hit += lo > 0; miss += lo2 > 0; apart += abs(lo - lo2) > 1e-9
        ok = miss <= 29 and not apart; bad += [] if ok else [f"ไม้ที่ข้ามกำไรศูนย์ {per} ไม้"]; print(f"{'ok  ' if ok else 'FAIL'} ไม้ที่ข้ามกำไรสุทธิศูนย์ {per} ไม้ต่อสัปดาห์: ได้ข้ามไม้มีกำไรจริง {miss} จาก {zero} (ต้องไม่เกิน 29) · ขอบล่างของ edge ต่างจาก low39 {apart} ครั้ง (ต้อง 0)", flush=True)
        ok = hit <= 29; bad += [] if ok else [f"กำไรศูนย์ {per} ไม้"]; print(f"{'ok  ' if ok else 'FAIL'} กำไรสุทธิศูนย์ {per} ไม้ต่อสัปดาห์: ได้มีกำไรจริง {hit} จาก {zero} (คาด {zero * PART_:.1f} ต้องไม่เกิน 29)", flush=True)
    C = [(per, m, p) for per, m in ((23, .1), (23, .2), (100, .2)) for p in GOLD]
    false = 0
    for j, (per, m, p) in enumerate(C):
        g = np.random.default_rng([1108, j]); n = W * per; k = np.arange(n); hit = 0
        for _ in range(skip): day, x = draw(g, per, m); x = x * p; e = R.edge(R.SimpleNamespace(desk=R.SimpleNamespace(day=day)), k, x, x - .39, x - .28, k, len(R.SYSTEMS)); hit += e[2] <= 0; false += e[1] > 0
        want = float(stats.norm.cdf((.28 - m * p) / (SD * p / n ** .5) - stats.norm.ppf(1 - PART_))); lo, hi = stats.binom.ppf(.01 / len(C) / 2, skip, max(want - .03, 0)), stats.binom.ppf(1 - .01 / len(C) / 2, skip, min(want + .03, 1)); ok = lo <= hit <= hi; bad += [] if ok else [f"ไม้ที่ข้าม {per} {m} {p}"]; print(f"{'ok  ' if ok else 'FAIL'} ไม้ที่ข้าม {per} ต่อสัปดาห์ กำไรก่อนต้นทุน ${m:.2f} ราคาทอง {p:g} เท่า: ผ่าน {hit / skip:.1%} สูตร {want:.1%} (ต้องอยู่ใน {lo / skip:.1%}–{hi / skip:.1%})", flush=True)
    ok = not false; bad += [] if ok else ["ไม้ที่ข้ามขาดทุนแต่ได้มีกำไร"]; print(f"{'ok  ' if ok else 'FAIL'} ไม้ที่ข้ามขาดทุนสุทธิทั้งเก้าช่อง: ได้ข้ามไม้มีกำไรจริง {false} จาก {skip * len(C)} (ต้อง 0)", flush=True)
    for j, per in enumerate((4, 23, 100)):                                                             # กำไรสุทธิเท่าขนาดที่ควรจับได้ 80% · คิดจากสูตร ไม่ใช้เลขปัด
        g = np.random.default_rng([1109, j]); n = W * per; k = np.arange(n); z = stats.norm.ppf(1 - PART_); m = float((z + .84) * SD / n ** .5); hit, find = 0, []
        for _ in range(skip): day, x = draw(g, per, m + .39); e = R.edge(R.SimpleNamespace(desk=R.SimpleNamespace(day=day)), k, x, x - .39, x - .28, k, len(R.SYSTEMS)); hit += e[1] > 0; find.append(e[3])
        want = float(stats.norm.cdf(.84)); lo, hi = stats.binom.ppf(.01 / 3 / 2, skip, want - .03), stats.binom.ppf(1 - .01 / 3 / 2, skip, want + .03); off = float(np.mean(find)) / m - 1; ok = lo <= hit <= hi and abs(off) <= .03; bad += [] if ok else [f"จับไม้ที่ข้ามมีกำไร {per} ไม้"]; print(f"{'ok  ' if ok else 'FAIL'} ไม้ที่ข้าม {per} ต่อสัปดาห์ กำไรสุทธิ ${m:.4f}: จับได้ {hit / skip:.1%} สูตร {want:.1%} (ต้องอยู่ใน {lo / skip:.1%}–{hi / skip:.1%}) · กำไรเล็กสุดที่รายงานต่างจากจริง {off:+.1%} (ไม่เกิน 3%)", flush=True)
    print("LIMITS", "FAIL" if bad else "PASS", bad or ""); return not bad


def chain(cells, a, b):
    """293: ระบบที่ดีจริงไปถึงแต่ละขั้นกี่ส่วน"""
    from multiprocessing import Pool
    import worth as V
    print(f"ไม้สมมติ ไม่ใช่ทอง · {b - a} ระบบต่อบรรทัด · ความแกว่ง ${SD} ต่อไม้ · ขั้นยืนยัน = วินเลือกได้แล้วยืนยันกำไรที่ $0.39 · ข้อสอบหลัก 2021–2026 แท่งเต็ม · ข้อสอบเสริม 2003–2010 แท่งบาง 70%\nถือว่าไม้ที่ข้ามผ่านทุกราคา และเข้าช้าได้กำไรเท่าเดิม สัดส่วนจึงเป็นขอบบน โดยเฉพาะ \"ถึงเป้าครบ\" ของระบบรวม\n| ชนิด | ไม้ต่อสัปดาห์ | กำไรสุทธิจริงต่อไม้ | ต่อปี | มีกำไรจริงที่ราคาฐาน | ทั้งสามราคา | วินเลือกได้ | ถึงเป้าครบ | ทุนเคยไม่พอเมื่อเผื่อ stop | สม่ำเสมอ | คุ้มที่ ${V.COST:g} | ยืนยันกำไร ข้อสอบหลัก | ข้อสอบเสริม |\n|" + "---|" * 13, flush=True)
    with Pool(int(os.environ.get("R29_POOL", 1))) as P:
        for kind, (first, c) in KIND.items():
            c = c or R.SHARE["O"] / (cells + R.PRIOR["O"]) / 2; W = (2021 - first) * 52
            for per in (4, 23):
                for what, m in (("ไม่มีกำไร", -.39), ("แรง 0.175", .175 * SD - .39), ("เจอ 90% ที่ราคาฐาน", size(per, W, c)), ("เจอ 90% ทุกราคา", size(per, W, c, .75)), ("แรง 0.28", .28 * SD - .39)):
                    r = rate(P, b - a, per, m, kind, c, True, a); f = lambda k, v=True: f"{np.mean([x[k] == v for x in r]):.0%}"; print(f"| {kind} | {per} | {m:+.2f} ({what}) | ${m * per * 52:+,.0f} | {f('base')} | {f('three')} | {f('pick')} | {f('full')} | {f('short')} | {f('steady', V.STEADY)} | {f('pays', V.PAYS)} | {f('five1.0')} | {f('five0.7')} |", flush=True)


if __name__ == "__main__" and sys.argv[1:2] == ["old"]: old(int(sys.argv[2]))
if __name__ == "__main__" and sys.argv[1:2] == ["chain"]: chain(*map(int, sys.argv[2:5]))
if __name__ == "__main__" and sys.argv[1:] == ["limits"]: sys.exit(0 if limits() else 1)
if __name__ == "__main__" and sys.argv[1:2] == ["tests"]: sys.exit(0 if tests(int(sys.argv[2]) if len(sys.argv) > 2 else 200, tuple(map(int, sys.argv[3].split(","))) if len(sys.argv) > 3 else (4, 23)) else 1)
