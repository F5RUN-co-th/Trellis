#!/usr/bin/env python3
"""goal_measure.py — ตัววัดเป้าหมายของวิน รับไม้จากกติกาใดก็ได้
เป้าหมาย: เริ่มทุน $100 → (1) อยู่รอด (2) ทำกำไรได้มาก (3) เข้าเทรดได้ทุกเมื่อที่เห็นโอกาส
usage: goal_measure.py TRADES.csv START END PRICE [OPPS.csv] | --selftest [basic|fool|opp|good]
START/END = YYYY-MM-DD ช่วงที่กติกาเปิดใช้ (รวมสัปดาห์ที่ไม่มีไม้) · PRICE = ราคาทองที่จะใช้จริง ใช้ปรับขนาดการเคลื่อนของราคา (ไม่ปรับต้นทุน)
TRADES: entry,exit (ISO) · side (1/-1) · pnl ($ สุทธิ) · worst ($ ขาดทุนลอยมากสุด ค่าบวก รวมต้นทุน) · cost ($) · stop ($ ระยะ stop ต้อง > 0) · price (ราคาเข้า) · lot
OPPS:   start,end (ISO) · side · why (เหตุที่ไม่เข้า ว่างได้) = โอกาสที่นิยามไว้ก่อนดูไม้
ตัดสินแยกสามข้อ ไม่รวมคะแนน ผ่านเมื่อผ่านครบ:
 (1) ขอบบน 95% ของโอกาสล้างใน 5 ปี < 2% · ไม่ผ่านเมื่อขอบล่าง >= 2% · ทุกไม้คิดว่าอาจแตะ stop ก่อนปิด  (2) ขอบล่าง 95% ของกำไรสุทธิต่อสัปดาห์ > 0  (3) ทุกโอกาสที่ไม่ได้เข้ามีเหตุ และขอบล่าง 95% ของกำไรสุทธิต่อสัปดาห์จากไม้ในโอกาสเท่านั้น > 0 · ข้ามไม่บอกเหตุ หรือขอบบน <= 0 = ไม่ผ่าน · เข้าไม่ถึง 30 โอกาส = ยังบอกไม่ได้
     ความแม่นด้านทิศเป็นรายงาน ไม่ใช้ตัดสิน (เป้าหมายขอให้เข้าเมื่อเห็นโอกาสและมีกำไร ไม่ได้ขอให้พิสูจน์ว่ารู้ทิศ) จึงไม่ได้บอกว่ากำไรมาจากการรู้ทิศ
     (code ตรวจไม่ได้ว่านิยามโอกาสและเหตุที่ข้ามซื่อตรงไหม ต้องตรึงก่อนเห็นผลและให้ Engineer ตรวจ)
ข้อ (2) เป็นขั้นต่ำ ไม่ใช่นิยามของ "มาก" · ไม่เห็นการแพ้ก้อนใหญ่ที่ไม่เคยเกิดในข้อมูล (มีบรรทัดลองแยก ไม่ใช้ตัดสิน)"""
import bisect, csv, math, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta
import numpy as np
START, LEV, LIMIT, SEED, MINWEEK, BLK = 100.0, 2000.0, 0.02, 11, 52, (1, 4, 26)
YES, NO, UNK = "ผ่าน", "ไม่ผ่าน", "ยังบอกไม่ได้"
WEEK = timedelta(days=7)
def monday(t): return datetime(t.year, t.month, t.day) - timedelta(days=t.weekday())
def nweeks(a, b): return (monday(b - timedelta(seconds=1)) - monday(a)).days // 7 + 1

def read(path, cols):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    if not rows: raise SystemExit(f"STOP {path}: ไม่มีแถว")
    miss = [c for c in cols if c not in rows[0]]
    if miss: raise SystemExit(f"STOP {path}: ขาดคอลัมน์ {miss}")
    return rows

COLS = ("entry", "exit", "side", "pnl", "worst", "cost", "stop", "price", "lot")
def trades(rows, a, b):
    out = []
    for i, r in enumerate(rows, 2):
        t = dict(entry=datetime.fromisoformat(r["entry"]), exit=datetime.fromisoformat(r["exit"]), side=int(r["side"]), **{c: float(r[c]) for c in COLS[3:]})
        bad = not all(math.isfinite(t[c]) for c in COLS[3:]) or t["side"] not in (1, -1) or t["exit"] < t["entry"] or t["cost"] < 0 or t["price"] <= 0 or t["lot"] < 0.01 - 1e-9
        if bad or t["worst"] < max(t["cost"], -t["pnl"]) - 1e-6: raise SystemExit(f"STOP แถว {i}: ค่าเสีย หรือ worst น้อยกว่าขาดทุนจริง")
        if t["stop"] <= 0: raise SystemExit(f"STOP แถว {i}: ไม่มี stop")
        if not (a <= t["entry"] and t["exit"] < b): raise SystemExit(f"STOP แถว {i}: อยู่นอกช่วง")
        t["worst"] = max(t["worst"], t["stop"] + t["cost"]); out.append(t)
    return sorted(out, key=lambda t: t["entry"])

def rescale(tr, price):
    out = []
    for t in tr:
        k = price / t["price"]; c = t["cost"]
        out.append(dict(t, pnl=(t["pnl"] + c) * k - c, worst=(t["worst"] - c) * k + c, stop=t["stop"] * k, price=price))
    return out

def weeks(tr, a, b):
    """ต่อสัปดาห์: กำไรของไม้ที่ปิดในสัปดาห์ · จุดต่ำสุดเทียบต้นสัปดาห์ = ปิดแล้ว − (ขาดทุนลอยมากสุด + margin) ของทุกไม้ที่ค้างอยู่ รวมไม้จากสัปดาห์ก่อน"""
    n, base = nweeks(a, b), monday(a); pnl, low, by = np.zeros(n), np.zeros(n), {}
    for t in tr:
        for w in range((monday(t["entry"]) - base).days // 7, (monday(t["exit"]) - base).days // 7 + 1): by.setdefault(w, []).append(t)
    for w, ts in by.items():
        s, e = base + w * WEEK, base + (w + 1) * WEEK; closed = [t for t in ts if s <= t["exit"] < e]
        pnl[w] = sum(t["pnl"] for t in closed); m = 0.0
        for now, x in [(s, None)] + [(t["entry"], t) for t in ts if t["entry"] >= s]:
            done = sum(t["pnl"] for t in closed if t["exit"] <= now and t is not x)
            m = min(m, done - sum(t["worst"] + t["price"] / LEV * t["lot"] / 0.01 for t in ts if t is x or t["entry"] <= now < t["exit"]))
        low[w] = min(m, pnl[w])
    return pnl, low

def draw(rng, n, h, N, blk):
    s = rng.integers(0, n, (N, -(-h // blk))); return ((s[:, :, None] + np.arange(blk)) % n).reshape(N, -1)[:, :h]

def paths(pnl, low, idx, grow=False):
    """คืน (ล้างหรือไม่, ทุนรายสัปดาห์ เส้นที่ล้างแล้ว = 0) · grow = lot 0.01 ต่อทุนทุก $200 ขั้นต่ำ 0.01 สูงสุด 0.10"""
    N, h = idx.shape
    if not grow:
        p = pnl[idx]; q = START + np.cumsum(p, 1); d = np.logical_or.accumulate(q - p + low[idx] <= 0, 1); return d[:, -1], np.where(d, 0.0, q)
    q, d, out = np.full(N, START), np.zeros(N, bool), np.zeros((N, h))
    for j in range(h):
        k = np.clip(q // 200, 1, 10); d |= q + k * low[idx[:, j]] <= 0; q = np.where(d, 0.0, q + k * pnl[idx[:, j]]); out[:, j] = q
    return d, out

def bound(pnl, rng, n=1000):
    """ขอบล่างและขอบบน 95% ของกำไรเฉลี่ยต่อสัปดาห์ สุ่มเป็นก้อน 1, 4, 26 สัปดาห์ ใช้ค่าที่กว้างสุด"""
    W = len(pnl); z = [pnl[draw(rng, W, W, n, b)].mean(1) for b in BLK]; return float(min(np.quantile(x, .05) for x in z)), float(max(np.quantile(x, .95) for x in z))

def measure(pnl, low, n=4000, outer=150, inner=300, seed=SEED, full=True):
    rng = np.random.default_rng(seed); W = len(pnl); out = dict(weeks=W)
    for h in ((52, 260) if full else (260,)):
        r = [paths(pnl, low, draw(rng, W, h, n, b)) for b in BLK]; up, dn = [], []
        for b in BLK:
            o = draw(rng, W, W, outer, b)
            z = [paths(pnl[i], low[i], draw(rng, W, h, inner, b))[0].mean() for i in o]; up.append(np.quantile(z, .95)); dn.append(np.quantile(z, .05))
        ruin = max(x[0].mean() for x in r); eq = np.concatenate([x[1] for x in r]); hit = (eq >= 2 * START).any(1)
        out[h] = dict(ruin=float(ruin), upper=float(max(ruin, *up)), lower=float(min(ruin, *dn)), med=float(np.median(eq[:, -1])), p5=float(np.quantile(eq[:, -1], .05)),
                      dbl=float(np.median(np.where(hit, (eq >= 2 * START).argmax(1) + 1, np.inf))))
    out["net"] = float(pnl.mean()); out["net_lo"], out["net_hi"] = bound(pnl, rng)
    if full: d, e = paths(pnl, low, draw(rng, W, 260, n, 26), True); out["grow"] = (float(d.mean()), float(np.median(e[:, -1])), float(np.quantile(e[:, -1], .05)))
    return out

def v1(m):
    if m[260]["lower"] >= LIMIT: return NO
    return YES if m["weeks"] >= MINWEEK and m[260]["upper"] < LIMIT else UNK
def v2(m): return NO if m["net_hi"] <= 0 else YES if m["weeks"] >= MINWEEK and m["net_lo"] > 0 else UNK

def capture(tr, op, a0, b0):
    """ไม้ของโอกาส = ไม้ที่ถืออยู่แล้วตอนเริ่ม ถ้าไม่มีใช้ไม้แรกที่เข้าในช่วง (ถือหรือเข้าสองทิศพร้อมกัน = ผิดทิศ)
    กำไร: ทุกไม้ของโอกาส ไม่ใช่เฉพาะไม้ที่ถูก · ทิศ (รายงาน): เทียบกับการเลื่อนลำดับทิศทั้งชุดทุกระยะ"""
    ent = [t["entry"] for t in tr]; side, want, used, unsaid, why, at = [], [], set(), 0, {}, []
    held, nxt = [], 0
    for a, b, d, w in sorted(op, key=lambda o: o[0]):
        while nxt < len(tr) and ent[nxt] <= a: held.append(nxt); nxt += 1
        held = [i for i in held if tr[i]["exit"] > a]; k = held
        if not k:
            i = bisect.bisect_right(ent, a); k = [x for x in range(i, bisect.bisect_right(ent, ent[i]))] if i < len(tr) and ent[i] < b else []
        if not k: why[w or "ไม่บอกเหตุ"] = why.get(w or "ไม่บอกเหตุ", 0) + 1; unsaid += not w; continue
        z = {tr[i]["side"] for i in k}; side.append(z.pop() if len(z) == 1 else 0); want.append(d); used.update(k); at.append(a)
    pnl = weeks([tr[i] for i in sorted(used)], a0, b0)[0]; lo, hi = bound(pnl, np.random.default_rng(SEED))
    side, want = np.array(side), np.array(want); m = len(side)
    rnd = [float((np.roll(side, k) == want).mean()) for k in range(1, m)] if m > 1 else [float("nan")]
    return dict(n=len(op), entered=m, right=float((side == want).mean()) if m else float("nan"), rnd=float(np.mean(rnd)), rnd95=float(np.quantile(rnd, .95)),
                weeks=len(pnl), net=float(pnl.mean()), lo=lo, hi=hi, unsaid=unsaid, why=why, outside=len(tr) - len(used), used=sorted(used), at=at)
def v3(c):
    if c is None: return UNK
    if c["unsaid"] or (c["entered"] and c["hi"] <= 0): return NO
    return YES if c["entered"] >= 30 and c["weeks"] >= MINWEEK and c["lo"] > 0 else UNK
def overall(v): return NO if NO in v else UNK if UNK in v else YES

def shock(tr, a, b, k=3.0, per_year=1.0):
    """ลองให้ไม้ปีละครั้งเสีย k เท่าของ stop — ตัวเลขสมมติ ไม่ใช้ตัดสิน"""
    rng = np.random.default_rng(SEED); q = per_year * (b - a).days / 365.25 / len(tr)
    y = [dict(t, pnl=-k * t["stop"] - t["cost"], worst=max(t["worst"], k * t["stop"] + t["cost"])) if rng.random() < q else t for t in tr]
    p, l = weeks(y, a, b); return max(float(paths(p, l, draw(rng, len(p), 260, 4000, x))[0].mean()) for x in BLK)

def report(tr, a, b, price, op=None):
    print(f"ไม้ {len(tr)} · {len(tr)/((b-a).days/365.25):.0f} ต่อปี · stop กลาง ${np.median([t['stop'] for t in tr]):.2f}"); res = None
    for lab, x in (("ตามราคาในอดีต (ไม่ใช้ตัดสิน)", tr), (f"ปรับเป็นราคาทอง ${price:.0f} (ใช้ตัดสิน)", rescale(tr, price))):
        res = m = measure(*weeks(x, a, b)); print("==", lab)
        for h, n in ((52, "1 ปี"), (260, "5 ปี")): r = m[h]; print(f"{n}: โอกาสล้าง {r['ruin']:.1%} ขอบบน {r['upper']:.1%} · ทุนกลาง ${r['med']:.0f} แย่สุด 5% ${r['p5']:.0f} · ทุนสองเท่าใน {r['dbl']:.0f} สัปดาห์")
        print(f"สุทธิต่อสัปดาห์ ${m['net']:+.2f} (95% {m['net_lo']:+.2f} ถึง {m['net_hi']:+.2f}) · ถ้าเพิ่ม lot ตามทุน (สูงสุด 0.10 · ไม่ใช้ตัดสิน): ล้าง {m['grow'][0]:.1%} ทุนกลาง ${m['grow'][1]:.0f} แย่สุด 5% ${m['grow'][2]:.0f}")
        print(f"ลองเสีย 3 เท่าของ stop ปีละครั้ง (สมมติ): ล้าง {shock(x, a, b):.1%}")
    c = capture(rescale(tr, price), op, a, b) if op else None
    if c: print(f"โอกาส {c['n']} · เข้า {c['entered']} · ไม่ได้เข้า {c['why'] or 0} · ไม้ในโอกาสสุทธิต่อสัปดาห์ ${c['net']:+.2f} (95% {c['lo']:+.2f} ถึง {c['hi']:+.2f}) · ไม้นอกโอกาส {c['outside']} · ไม่ใช้ตัดสิน: ถูกทิศ {c['right']:.1%} เลื่อนลำดับทิศได้ {c['rnd']:.1%} (95% {c['rnd95']:.1%})")
    else: print("ไม่มีไฟล์โอกาส: ข้อ (3) ไม่ได้วัด")
    v = (v1(res), v2(res), v3(c)); print(f"(1) อยู่รอด: {v[0]} · (2) กำไรขั้นต่ำ: {v[1]} · (3) จับโอกาส: {v[2]} · รวม: {overall(v)}")

# ---------- ไม้สมมติ ----------
A0 = datetime(2001, 1, 1)
def T(t, h, side, pnl, risk, worst=None, cost=0.0, price=2000.0): return dict(entry=t, exit=t + timedelta(hours=h), side=side, pnl=pnl, worst=risk if worst is None else worst, cost=cost, stop=risk, price=price, lot=0.01)
def fake(p, b, r, nw, seed, pw=4, every=1, exact=False, pl=None, L=26):
    """pl = อัตราชนะช่วงแย่ สลับช่วงยาวเฉลี่ย L สัปดาห์ · exact = จำนวนชนะตรงค่า p"""
    rng = np.random.default_rng(seed); o = []; st = rng.random() < .5; ex = rng.permutation(pw * nw) < round(p * pw * nw)
    for w in range(nw):
        if pl is not None and rng.random() < 1 / L: st = not st
        for j in range(pw):
            win = ex[w * pw + j] if exact else rng.random() < (p if pl is None or st else pl)
            if w % every == 0: o.append(T(A0 + timedelta(days=7 * w, hours=2 + j * 100 // pw), 1, 1, b * r if win else -r, r))
    return o, A0, A0 + nw * WEEK
def quick(x, seed=SEED): return measure(*weeks(*x), n=600, outer=60, inner=200, seed=seed, full=False)

def three(seed, p, stop, per, L=1, allbuy=False, zero=False, away=False, nw=470):
    """รวมสามข้อ · per = ไม้ต่อสัปดาห์ · L = ผลเกาะกันช่วงละราว L ไม้ · away = กำไรมาจากไม้นอกโอกาส ในโอกาสขาดทุน"""
    rng = np.random.default_rng(seed); tr, op, st = [], [], 1
    for w in range(nw):
        for j in range(per):
            t = A0 + timedelta(days=7 * w, hours=5 + j * 110 // per); d = 1 if allbuy or rng.random() < .5 else -1
            if L > 1: st = st if rng.random() > 1 / L else rng.choice((-1, 1)); c = st > 0
            else: c = rng.random() < p
            op.append((t, t + timedelta(hours=1), d, "")); tr.append(T(t + timedelta(minutes=1), 1, d if c else -d, (stop if c else -stop) * (1 if not away else .5 if c else 1), stop))
            if away: tr.append(T(t + timedelta(hours=4), 1, 1, 2 * stop if rng.random() < .6 else -stop, stop))
    b = A0 + nw * WEEK; m = quick((tr, A0, b)); v = v3(capture(tr, op, A0, b)); return v, overall((v1(m), v2(m), v))
def _one(x): return three(x[0], *x[1], **x[2])
def many(pool, n, *a, **k): z = list(pool.map(_one, [(7000 + s, a, k) for s in range(n)])); return [sum(x[0] == q for x in z) for q in (YES, NO)] + [sum(x[1] == q for x in z) for q in (YES, NO)]

def selftest(part):
    bad = []
    def ok(name, c, info=""): print(("ok   " if c else "FAIL ") + name, info, flush=True); bad.extend([] if c else [name])
    if part in ("basic", "all"):
        rng = np.random.default_rng(99); U = rng.random((20000, 1040))
        for p, b, r in ((.40, 2, 5), (.55, 1, 5), (.50, 1, 5)):
            x = np.where(U < p, b * r, -r); d = float(((START + np.cumsum(x, 1) - x - r - 1) <= 0).any(1).mean())
            pn, lo = weeks(*fake(p, b, r, 3000, 3, exact=True)); g = float(paths(pn, lo, draw(rng, 3000, 260, 8000, 1))[0].mean())
            ok(f"โอกาสล้างตรงคำตอบอ้างอิง {p} {b}:1", abs(g - d) < .012 + .1 * d, f"{g:.3f} / {d:.3f}")
        z = A0 + 5 * WEEK; one = [T(A0 + timedelta(days=3), 24 * 20, 1, 1, 60), T(A0 + timedelta(days=10), 24 * 10, 1, 1, 60)]; l = weeks(one, A0, z)[1]
        ok("ไม้ค้างข้ามสัปดาห์รวมความเสี่ยง", abs(l[1] + 122) < 1e-9, str(l))
        s = [T(A0, 1, 1, -30, 30), T(A0 + timedelta(hours=2), 1, 1, 50, 10)]; ok("ขาดทุนที่ปิดแล้วนับต่อ", abs(weeks(s, A0, z)[1][0] + 41) < 1e-9)
        k = rescale([T(A0, 1, 1, -5.4, 5, worst=5.4, cost=.4)], 4000)[0]; ok("ปรับราคาไม่คูณต้นทุน", abs(k["pnl"] + 10.4) < 1e-9 and abs(k["worst"] - 10.4) < 1e-9 and k["stop"] == 10)
        d, e = paths(np.array([-60., 500.]), np.array([-61., 0.]), draw(rng, 2, 50, 500, 1)); ok("ล้างแล้วทุน = 0 ตลอด", d.any() and (e[d, -1] == 0).all())
        good = dict(entry="2001-01-02T01:00", exit="2001-01-02T02:00", side="1", pnl="1", worst="2", cost="0.4", stop="5", price="1300", lot="0.01"); trades([good], A0, z)
        for name, r in (("nan", dict(pnl="nan")), ("worst น้อยกว่าขาดทุน", dict(pnl="-5")), ("นอกช่วง", dict(entry="1999-01-01")), ("ไม่มี stop", dict(stop="0")), ("ราคา 0", dict(price="0"))):
            try: trades([dict(good, **r)], A0, z); ok("ต้องหยุด: " + name, False)
            except SystemExit: ok("ต้องหยุด: " + name, True)
        w = trades([dict(good, stop="110")], A0, z)[0]; ok("stop ที่ไม่เคยโดนนับเป็นความเสี่ยง", abs(w["worst"] - 110.4) < 1e-9)
    if part in ("opp", "all"):
        def world(seed, know, skip, said, inside, outside, N=470, early=False, buy=.5, both=False):
            rng = np.random.default_rng(seed); op, y = [], []
            for w in range(N):
                t = A0 + timedelta(days=7 * w, hours=int(rng.integers(5, 100))); d = 1 if rng.random() < buy else -1; s = rng.random() < skip
                op.append((t, t + timedelta(hours=1), d, "ไม่มี liquidity" if s and said else "")); e = t + timedelta(minutes=-1 if early else 9)
                if not s:
                    c = rng.random() < know; g = (5 + inside if c else -5 + inside) if inside is not None else (9 if c else -5)
                    for k in ((1, -1) if both else (d if c else -d,)): y.append(T(e, 2, k, (5 if k == d else -5) - .4 if both else g, 5))
                if outside: y.append(T(t + timedelta(hours=30), 1, 1, 9, 5))
            return v3(capture(sorted(y, key=lambda t: t["entry"]), op, A0, A0 + N * WEEK))
        def rate(want, *a, **k): return sum(world(900 + s, *a, **k) == want for s in range(20))
        # ตารางครบ: รู้ทิศ x เข้าครบ/ข้ามมีเหตุ/ข้ามไม่บอก x กำไรในโอกาส x ไม้กำไรนอกโอกาส — ผ่านได้เฉพาะ ไม่ข้ามเงียบ + มีกำไรในโอกาส (รู้ทิศหรือไม่ ไม่ใช้ตัดสิน)
        for know in (.5, .65, 1.0):
            for skip, said in ((0, 0), (.5, 1), (.5, 0), (.98, 0)):
                for inside in (3, -12):
                    for outside in (0, 1):
                        x = rate(YES, know, skip, said, inside, outside); should = (said or not skip) and inside > 0
                        ok(f"รู้ทิศ {know:.0%} ข้าม {skip:.0%} {'มีเหตุ' if said else 'ไม่บอก'} กำไรใน {inside:+d} นอก {outside}: {'ผ่าน' if should else 'ห้ามผ่าน'}", x >= 17 if should else x <= 3, f"{x}/20")
        ok("เข้าก่อนโอกาสเริ่ม 1 นาทีและยังถืออยู่ = นับ", rate(YES, .65, 0, 0, 3, 0, early=True) >= 17)
        ok("ข้าม 98% มีเหตุ = ยังบอกไม่ได้", rate(UNK, 1.0, .98, 1, 3, 0) >= 19)
        ok("โยนเหรียญ กำไร 0 ห้ามผ่าน", rate(YES, .5, 0, 0, 0, 0) <= 3)
        ok("เปิดสองฝั่งพร้อมกัน ห้ามผ่าน", rate(YES, 1.0, 0, 0, 3, 0, both=True) == 0)
        ok("ไม่มีไฟล์โอกาส ห้ามผ่านรวม", overall((YES, YES, v3(None))) == UNK)
    if part in ("good", "all"):
        P = ProcessPoolExecutor(4)
        for name, a, k in (("สัปดาห์ละ 4", (.5, 5, 4), {}), ("สัปดาห์ละ 1", (.5, 5, 1), {}), ("เกาะ 20", (.5, 1, 4), dict(L=20)), ("เกาะ 60", (.5, 1, 4), dict(L=60))):
            x = many(P, 40, *a, **k); ok(f"กำไร 0 {name}: ผ่านรวมไม่เกิน 3/40 ข้อ (3) ไม่เกิน 6/40", x[2] <= 3 and x[0] <= 6, f"ข้อ 3 {x[0]} รวม {x[2]}")
        x = many(P, 40, .5, 2, 4, away=True); ok("กำไรจากนอกโอกาส ในโอกาสขาดทุน: ผ่าน 0/40", x[2] == 0, str(x))
        for p, stop, per, k, least in ((.55, 2, 1, {}, 0), (.57, 2, 1, {}, 28), (.55, 2, 4, {}, 24), (.60, 5, 4, {}, 32), (.65, 5, 4, dict(allbuy=True), 36)):
            x = many(P, 40, p, stop, per, **k); ok(f"ดี ถูก {p:.0%} stop ${stop} สัปดาห์ละ {per} {'buy ล้วน' if k else ''}: เรียกว่าไม่ผ่านไม่เกิน 2/40 ผ่านอย่างน้อย {least}/40", x[3] <= 2 and x[2] >= least, f"ผ่าน {x[2]} ไม่ผ่าน {x[3]}")
        x = many(P, 40, .45, 5, 4); ok("ขาดทุน ถูก 45%: เรียกว่าไม่ผ่านอย่างน้อย 36/40", x[3] >= 36, str(x))
    if part in ("fool", "all"):
        K = 20
        def n(f, g=lambda m: overall((v1(m), v2(m)))): return sum(g(quick(f(700 + s))) == YES for s in range(K))
        ok("ขาดทุน เดือนละชุด ไม่ผ่าน", (x := n(lambda s: fake(.45, 1, 2, 470, s, pw=1, every=4))) <= 1, f"{x}/{K}")
        ok("แพ้ไม้เดียวใน 9 ปี ไม่ผ่าน", overall((v1(m := quick(([T(A0, 1, 1, -2, 2)], A0, A0 + 470 * WEEK))), v2(m))) != YES)
        ok("ไร้ edge 60 สัปดาห์ ไม่ผ่าน", (x := n(lambda s: fake(1 / 3, 2, 5, 60, s))) <= 1, f"{x}/{K}")
        ok("แพ้เป็นช่วงยาว 75/45 ผ่านผิดไม่เกิน 3/20", (x := n(lambda s: fake(.75, 1, 5, 470, s, pl=.45))) <= 3, f"{x}/{K}")
        ok("แพ้เป็นช่วงยาว 62/32 ผ่านผิดไม่เกิน 3/20", (x := n(lambda s: fake(.62, 2, 5, 470, s, pl=.32))) <= 3, f"{x}/{K}")
        ok("ระบบดี 47% 2:1 stop $5 ผ่านอย่างน้อย 18/20", (x := n(lambda s: fake(.47, 2, 5, 470, s))) >= 18, f"{x}/{K}")
        ok("stop $110 ที่ยังไม่เคยโดน ไม่ผ่าน", (x := n(lambda s: ((lambda y: ([dict(t, worst=max(t["worst"], 110)) for t in y[0]],) + y[1:])(fake(.6, 1, 2, 470, s))))) == 0, f"{x}/{K}")
        ok("รอดจริง +0.26R ถูกเรียกว่าไม่ผ่านไม่เกิน 1/20", (x := sum(v1(quick(fake(.42, 2, 5, 470, 700 + s))) == NO for s in range(K))) <= 1, f"{x}/{K}")
        ok("ระบบเดียวกันเมื่อราคาเป็นสองเท่า ไม่ผ่าน", (x := n(lambda s: (rescale((f := fake(.47, 2, 5, 470, s))[0], 4000),) + f[1:])) <= 1, f"{x}/{K}")
    print(f"selftest {part} {'PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0

def main(v):
    sys.stdout.reconfigure(encoding="utf-8")
    if v[:1] == ["--selftest"] and v[1:] in ([], ["basic"], ["fool"], ["opp"], ["good"]): return selftest((v[1:] or ["all"])[0])
    if len(v) not in (4, 5): raise SystemExit(__doc__)
    a, b = map(datetime.fromisoformat, v[1:3]); tr = trades(read(v[0], COLS), a, b); op = None
    if len(v) == 5:
        op = [(datetime.fromisoformat(r["start"]), datetime.fromisoformat(r["end"]), int(r["side"]), r["why"].strip()) for r in read(v[4], ("start", "end", "side", "why"))]
        if any(q <= p or d not in (1, -1) or not a <= p < b for p, q, d, _ in op): raise SystemExit("STOP ไฟล์โอกาสมีค่าเสีย")
    report(tr, a, b, float(v[3]), op); return 0
if __name__ == "__main__": raise SystemExit(main(sys.argv[1:]))
