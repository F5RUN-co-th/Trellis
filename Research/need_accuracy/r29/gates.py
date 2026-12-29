"""r29 แถว 240 และ 293 · แผน ../r29_math.md หัวข้อ 2 และ 8
gates.py old <จำนวนช่องแถวอื่น>       240: ขอบบนเป็นดอลลาร์ของ 144 ช่องลำดับแท่งและ 24 ช่องเชิงเส้นที่เคยวัดบนทองจริง (../in1_test.out) · ไม่เปิดผลใหม่
gates.py chain <จำนวนช่อง> <เริ่ม> <จบ>   293: ระบบที่ดีจริงผ่านด่านเรากี่ส่วน · ไม้สมมติ ไม่ใช้ราคาทอง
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


# ---------- 293 ----------
def trades(g, weeks, per, net, sd, start, keep=1.):
    """ไม้สมมติ per ไม้ต่อสัปดาห์ กำไรสุทธิเฉลี่ย net ความแกว่ง sd หางหนา ตัดขาดทุนที่ 2.5 เท่าของความแกว่ง · keep = สัดส่วนไม้ที่เหลือเมื่อแท่งบาง"""
    import goal_measure as G
    n = g.poisson(per * keep, weeks); w = np.repeat(np.arange(weeks), n); at = np.sort(w * 7200. + g.uniform(480, 6900, len(w))) if len(w) else np.zeros(0); at = at[np.r_[True, np.diff(at) > 61]] if len(at) else at; e = np.maximum(g.standard_t(5, len(at)) / (5 / 3) ** .5, -2.5); e = (e - BASE[0]) / BASE[1]; x = net + sd * e; bad = np.maximum(np.maximum(-x, 0), np.minimum(np.abs(g.normal(0, .5, len(at))), 2.5) * sd) + .39; day, mi = divmod(at % 7200, 1440); T = [start + timedelta(days=7 * int(a // 7200) + int(d), minutes=float(m)) for a, d, m in zip(at, day, mi)]; side = np.where(g.random(len(at)) < .5, 1, -1)
    return x, [G.T(t, 1, int(s), float(v), 2.5 * sd, worst=float(b)) for t, s, v, b in zip(T, side, x, bad)], [(t - timedelta(minutes=1), t + timedelta(hours=1), int(s), "") for t, s in zip(T, side)]


_z = np.maximum(np.random.default_rng(0).standard_t(5, 2_000_000) / (5 / 3) ** .5, -2.5); BASE = float(_z.mean()), float(_z.std()); del _z
NEED = lambda sd: float(__import__("scipy.optimize", fromlist=["brentq"]).brentq(lambda m: 2 * m * 100 / sd ** 2 - np.log(50), 1e-6, 50))                         # กำไรสุทธิที่โอกาสล้าง = 2%


def world(z):
    """หนึ่งระบบสมมติเดินทั้งสาย → (ผ่าน GA-1 ข้อกำไร, ผ่านครบสามข้อ = ส่งให้วิน, ผ่านขั้น 5 แท่งเต็ม, แท่งบาง 70%, โอกาสที่รายงานเมื่อหักถึงขอบล่างซึ่งนับการเลือกจากหลายสูตร, โอกาสที่รายงานเท่าที่วัดได้) · สองค่าหลังคิดเฉพาะ 20 ระบบแรกที่ผ่าน (nan = ไม่ได้คิด)"""
    import goal_measure as G, step5_sim as S5
    seed, per, net, sd, c, fast = z; g = np.random.default_rng([seed, 293]); a, b = datetime(2012, 1, 2), datetime(2012, 1, 2) + timedelta(days=7 * 470); x, tr, op = trades(g, 470, per, net, sd, a); d = np.array([t["entry"].toordinal() for t in tr]); d = np.unique(d, return_inverse=True)[1]; m = x.mean(); r = np.bincount(d, x - m); k = d.max() + 1; se = (r @ r * k / (k - 1)) ** .5 / len(x)
    if m - stats.t.ppf(1 - c / 2, k - 1) * se <= 0: return 0, 0, 0, 0, np.nan, np.nan
    v = lambda tr, op, a, b: S5.judge(S5.arrays(tr, op, a, b), fast=fast)
    if G.overall(v(tr, op, a, b)) != G.YES: return 1, 0, 0, 0, np.nan, np.nan
    cut = max(S5.haircut(tr, a, b)[0], stats.t.ppf(1 - c / 2, k - 1) * se); said = [min(np.mean([G.overall(S5._one((x5, blk, j, True))) == G.YES for j in range(40)]) for blk in G.BLK) for x5 in (S5.arrays(S5.cut(tr, cut), op, a, b), S5.arrays(tr, op, a, b))] if seed < 20 else [np.nan, np.nan]
    A, B = datetime(2003, 8, 4), datetime(2003, 8, 4) + timedelta(days=7 * 388); return (1, 1, *(int(G.overall(v(*trades(g, 388, per, net, sd, A, q)[1:], A, B)) == G.YES) for q in (1., .7)), *said)


def chain(cells, a, b):
    from multiprocessing import Pool
    c = R.SHARE["O"] / (cells + R.PRIOR["O"]); sd = 4.7; S = []
    for per, name in ((4, "4 ไม้ต่อสัปดาห์"), (23, "23 ไม้ต่อสัปดาห์")):
        n = per * 470; se = sd / n ** .5; line = NEED(sd); crit = float(stats.norm.ppf(1 - c / 2)); S += [(name, "ไม่มีกำไร (สุทธิ −$0.39)", per, -.39, sd), (name, f"กำไรพอดีรอด ${line:.2f}", per, line, sd), (name, f"รอดบวกระยะตรวจ ${line + (crit + 1.28) * se:.2f}", per, line + (crit + 1.28) * se, sd), (name, "แรง 0.175", per, .175 * sd - .39, sd), (name, "แรง 0.28", per, .28 * sd - .39, sd)]
    S.append(("4 ไม้ต่อสัปดาห์ stop $5", "+0.20R", 4, 1., 5.5)); print(f"ไม้สมมติ ไม่ใช่ทอง · {b - a} ระบบต่อบรรทัด · ความแกว่ง ${sd} ต่อไม้ · โอกาสที่รายงาน = เฉลี่ยของระบบที่ผ่านใน 20 ระบบแรก 40 ชุดต่อขนาดก้อน (ของจริง 200) ไม่ใช้ตัดสิทธิ์\n| จำนวนไม้ | กำไรจริงของระบบ | สุทธิต่อไม้ | ผ่านด่านกำไร GA-1 | ผ่านครบสามข้อ = ส่งให้วิน | ผ่านทั้งสาย แท่งเต็ม | ผ่านทั้งสาย แท่งบาง 70% | โอกาสที่รายงาน หักถึงขอบล่าง | โอกาสที่รายงาน เท่าที่วัดได้ |\n|---|---|---|---|---|---|---|---|---|", flush=True)
    with Pool(int(os.environ.get("R29_POOL", 1))) as P:
        for name, what, per, net, s in S: r = [z[~np.isnan(z)] for z in np.array(P.map(world, [(k, per, net, s, c, True) for k in range(a, b)], chunksize=2), float).T]; print(f"| {name} | {what} | {net:+.2f} | " + " | ".join(f"{v.mean():.0%}" if len(v) else "ไม่มีตัวผ่าน" for v in r) + " |", flush=True)


if __name__ == "__main__" and sys.argv[1:2] == ["old"]: old(int(sys.argv[2]))
if __name__ == "__main__" and sys.argv[1:2] == ["chain"]: chain(*map(int, sys.argv[2:5]))
