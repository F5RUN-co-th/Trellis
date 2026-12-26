#!/usr/bin/env python3
"""step5_sim.py — โอกาสที่ระบบซึ่งผ่านขั้น 4 จะผ่านขั้น 5 (Plan/TRELLIS-010_goal_system.md §1)
usage: step5_sim.py TRADES4.csv START END PRICE OPPS4.csv [--thin TRADES.csv OPPS.csv ...] [--cut D] [--reps N] | --selftest
วิธี: ปรับไม้เป็นราคา PRICE → หักกำไรทุกไม้เท่ากันจนกำไรเฉลี่ยต่อสัปดาห์ = ขอบล่าง 95% ของขั้น 4 → สุ่มสัปดาห์เป็นก้อน 1, 4, 26 ให้ยาวเท่าขั้น 5
      → ตัดสินทุกชุดด้วยตัววัดเดียวกับขั้น 5 (goal_measure) → โอกาสผ่าน = ค่าต่ำสุดของขนาดก้อน และของชุดแท่งเต็มกับชุดแท่งบาง (ชุดบาง = ค่าเฉลี่ย 5 รอบ) · ชุดบางไม่ครบ 5 รอบ หรือสุ่มไม่ใช่ 200 ชุด = ใช้ตัดสินไม่ได้
ส่วนที่หักคิดเหมือนต้นทุนเพิ่มต่อไม้ (pnl ลด · worst และ cost เพิ่มเท่ากัน) · ชุดแท่งบางหักต่อไม้เท่าชุดเต็ม ไม่คำนวณใหม่ · --cut = หักอย่างน้อยไม้ละ D ดอลลาร์ (ใบที่เลือกจากหลายช่อง ใช้ค่าจากขอบล่างพร้อมกัน) ใช้ค่าที่มากกว่า
รันเฉพาะเมื่อชุดเต็มผ่านขั้น 4 ครบสามข้อ (ไม่ผ่าน = STOP) · ไม่เปลี่ยนคำตัดสินขั้น 4 ห้ามใช้แก้กติกา
ไม่เห็น: ตลาดที่เปลี่ยนนิสัย จำนวนไม้ที่ต่างไปในปี 2003–2010 และช่วงข้อมูลที่ขาดติดกัน"""
import os, sys
from datetime import datetime, timedelta
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import goal_measure as G
A5, B5, NEED, REPS, ROUNDS, SEED = datetime(2003, 8, 1), datetime(2011, 1, 1), 0.80, 200, 5, 20261226
W5 = G.nweeks(A5, B5)

def cut(tr, d): return [dict(t, pnl=t["pnl"] - d, worst=t["worst"] + d, cost=t["cost"] + d) for t in tr]

def arrays(tr, op, a, b):
    """ต่อสัปดาห์: กำไร จุดต่ำสุด กำไรของไม้ในโอกาส จำนวนโอกาสที่เข้า จำนวนที่ข้ามโดยไม่บอกเหตุ"""
    pnl, low = G.weeks(tr, a, b); c = G.capture(tr, op, a, b); inn = G.weeks([tr[i] for i in c["used"]], a, b)[0]; n = np.zeros(len(pnl), int)
    for t in c["at"]: n[(G.monday(t) - G.monday(a)).days // 7] += 1
    return pnl, low, inn, n, c["unsaid"]

def judge(x, idx=None, fast=False):
    pnl, low, inn, n, unsaid = x; i = np.arange(len(pnl)) if idx is None else idx
    m = G.measure(pnl[i], low[i], full=False, **(dict(n=600, outer=60, inner=200) if fast else {})); lo, hi = G.bound(inn[i], np.random.default_rng(G.SEED))
    return G.v1(m), G.v2(m), G.v3(dict(unsaid=unsaid, entered=int(n[i].sum()), hi=hi, lo=lo, weeks=len(i)))

def _one(z):
    x, blk, s, fast = z; rng = np.random.default_rng([SEED, blk, s]); return judge(x, G.draw(rng, len(x[0]), W5, 1, blk)[0], fast)

def chance(x, reps, pool, fast=False):
    """คืน {ขนาดก้อน: (ผ่านครบ, ผ่านข้อ 1, 2, 3)}"""
    out = {}
    for blk in G.BLK:
        v = list(pool.map(_one, [(x, blk, s, fast) for s in range(reps)], chunksize=5))
        out[blk] = (np.mean([G.overall(q) == G.YES for q in v]),) + tuple(np.mean([q[k] == G.YES for q in v]) for k in range(3))
    return out

def haircut(tr, a, b):
    """กำไรที่หักต่อไม้ (ดอลลาร์) ให้กำไรเฉลี่ยต่อสัปดาห์เท่ากับขอบล่าง 95% ที่ตัววัดใช้ตัดสินขั้น 4"""
    pnl, low = G.weeks(tr, a, b); m = G.measure(pnl, low); return (m["net"] - m["net_lo"]) * len(pnl) / len(tr), m

def run(sets, a, b, reps, pool, fast=False, least=0.0):
    """sets = [(ชื่อ, ไม้, โอกาส)] ตัวแรก = ชุดเต็ม"""
    d, m = haircut(sets[0][1], a, b); d = max(d, least); v = (G.v1(m), G.v2(m), G.v3(G.capture(*sets[0][1:], a, b)))
    print(f"ขั้น 4 (ชุดเต็ม): {v} · สุทธิต่อสัปดาห์ ${m['net']:+.2f} ขอบล่าง ${m['net_lo']:+.2f} · หักไม้ละ ${d:.3f} · ขั้น 5 = {W5} สัปดาห์", flush=True)
    if G.overall(v) != G.YES: raise SystemExit("STOP ชุดเต็มยังไม่ผ่านขั้น 4 ครบสามข้อ")
    low, thin = [], {k: [] for k in G.BLK}
    for name, tr, op in sets:
        for blk, r in chance(arrays(cut(tr, d), op, a, b), reps, pool, fast).items():
            (low if name == sets[0][0] else thin[blk]).append(r[0]); print(f"{name} · ก้อน {blk} สัปดาห์: ผ่านครบ {r[0]:.0%} (±{1.96 * (r[0] * (1 - r[0]) / reps) ** .5:.0%}) · ข้อ 1/2/3 {r[1]:.0%}/{r[2]:.0%}/{r[3]:.0%}", flush=True)
    low += [np.mean(z) for z in thin.values() if z]; p = float(min(low)); full = len(sets) == 1 + ROUNDS and reps == REPS and not fast
    print(f"โอกาสผ่านขั้น 5 = {p:.0%} · เกณฑ์ {NEED:.0%} · {'ผลนี้ใช้ตัดสินไม่ได้: ต้องมีชุดบาง ' + str(ROUNDS) + ' รอบ และสุ่ม ' + str(REPS) + ' ชุด' if not full else 'เปิดขั้น 5 ได้ (ต้องมีคำสั่งวิน)' if p >= NEED else 'พัก ไม่เปิดขั้น 5'}"); return p

def load(tp, op, a, b, price):
    o = [(datetime.fromisoformat(r["start"]), datetime.fromisoformat(r["end"]), int(r["side"]), r["why"].strip()) for r in G.read(op, ("start", "end", "side", "why"))]
    if any(q <= p or d not in (1, -1) or not a <= p < b for p, q, d, _ in o): raise SystemExit(f"STOP {op}: ไฟล์โอกาสมีค่าเสีย")
    return G.rescale(G.trades(G.read(tp, G.COLS), a, b), price), o

# ---------- ไม้สมมติ ----------
def fake(p, b, r, seed, n=470, pw=4, gain=0.0):
    g = np.random.default_rng(seed); tr, op, a = [], [], datetime(2012, 1, 2)
    for w in range(n):
        for k in range(pw):
            t = a + timedelta(days=7 * w + k, hours=8); s = 1 if g.random() < .5 else -1; x = (b * r if g.random() < p else -r) + gain
            tr.append(G.T(t, 2, s, x, r, worst=r)); op.append((t - timedelta(minutes=1), t + timedelta(hours=1), s, ""))
    return tr, op, a, a + timedelta(days=7 * n)

def selftest():
    bad = []
    def ok(name, c, info=""): print(("ok   " if c else "FAIL ") + name, info, flush=True); bad.extend([] if c else [name])
    ok("ขั้น 5 ยาวเท่าช่วงที่ตรึง", W5 == 388, W5)
    tr, op, a, b = fake(.60, 1, 4.0, 1); d, m = haircut(tr, a, b); c = cut(tr, d)
    ok("หักแล้วเฉลี่ยเท่าขอบล่าง", abs(G.weeks(c, a, b)[0].mean() - m["net_lo"]) < 1e-9, f"{d:.3f}")
    ok("หักแล้วเสี่ยงไม่ลดลง", all(y["worst"] >= max(y["cost"], -y["pnl"], x["worst"]) - 1e-9 for x, y in zip(tr, c)) and (G.weeks(c, a, b)[1] <= G.weeks(tr, a, b)[1] + 1e-9).all())
    x = arrays(tr, op, a, b); mm = G.measure(*G.weeks(tr, a, b), full=False)
    ok("ตัดสินตรงกับตัววัดเดิม", judge(x) == (G.v1(mm), G.v2(mm), G.v3(G.capture(tr, op, a, b))), judge(x))
    ok("นับโอกาสที่เข้าครบ", x[3].sum() == len(op) and abs(x[2].sum() - sum(t["pnl"] for t in tr)) < 1e-6)
    with ProcessPoolExecutor(3) as pool:
        q = {g: min(r[0] for r in chance(arrays(cut(y[0], haircut(y[0], *y[2:])[0]), y[1], *y[2:]), 20, pool, True).values()) for g, y in ((p, fake(p, 1, 4.0, 3)) for p in (.50, .57, .70))}
        ok("ระบบไม่มีกำไรไม่ผ่าน ระบบดีมากผ่าน และเรียงตามความดี", q[.50] == 0 and q[.70] >= .9 and q[.50] <= q[.57] <= q[.70], q)
        o2 = [(s, e, k, "") for s, e, k, _ in op] + [(a + timedelta(days=5), a + timedelta(days=5, hours=1), 1, "")]
        ok("ข้ามโดยไม่บอกเหตุ = ไม่ผ่าน", min(r[0] for r in chance(arrays(tr, o2, a, b), 3, pool, True).values()) == 0)
        try: run([("เต็ม",) + fake(.50, 1, 4.0, 5)[:2]], a, b, 2, pool, True); ok("ไม่ผ่านขั้น 4 ต้องหยุด", False)
        except SystemExit as e: ok("ไม่ผ่านขั้น 4 ต้องหยุด", "STOP" in str(e))
        s = fake(.70, 1, 4.0, 6)
        p1 = run([("เต็ม",) + s[:2]], a, b, 10, pool, True); weak = cut(s[0], 1.5); p2 = run([("เต็ม",) + s[:2], ("บาง 1", weak, s[1])], a, b, 10, pool, True)
        ok("ชุดบางที่แย่กว่าลดโอกาสผ่าน", p2 < p1, (p1, p2)); p3 = run([("เต็ม",) + s[:2]], a, b, 10, pool, True, 1.5); ok("--cut ที่มากกว่าถูกใช้ และที่น้อยกว่าไม่ลดการหัก", p3 < p1 and run([("เต็ม",) + s[:2]], a, b, 10, pool, True, 1e-6) == p1, (p1, p3))
    print("SELFTEST", "FAIL " + str(bad) if bad else "PASS"); return 1 if bad else 0

def main(v):
    sys.stdout.reconfigure(encoding="utf-8")
    if v == ["--selftest"]: return selftest()
    reps = REPS
    if "--reps" in v: i = v.index("--reps"); reps = int(v[i + 1]); del v[i:i + 2]
    least = 0.0
    if "--cut" in v: i = v.index("--cut"); least = float(v[i + 1]); del v[i:i + 2]
    if not 0 <= least < 1e6: raise SystemExit("STOP --cut ต้องไม่ติดลบ")
    thin = []
    if "--thin" in v: i = v.index("--thin"); thin = v[i + 1:]; del v[i:]
    if len(v) != 5 or len(thin) % 2: print(__doc__); return 2
    a, b, price = datetime.fromisoformat(v[1]), datetime.fromisoformat(v[2]), float(v[3])
    sets = [("แท่งเต็ม",) + load(v[0], v[4], a, b, price)] + [(f"แท่งบาง {k // 2 + 1}",) + load(thin[k], thin[k + 1], a, b, price) for k in range(0, len(thin), 2)]
    if not thin: print("เตือน: ไม่มีชุดแท่งบาง ผลนี้ใช้เปิดขั้น 5 ไม่ได้")
    with ProcessPoolExecutor(3) as pool: run(sets, a, b, reps, pool, least=least)
    return 0

if __name__ == "__main__": raise SystemExit(main(sys.argv[1:]))
