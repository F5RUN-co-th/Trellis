"""r5_spread.py — จำนวนครั้ง ความแกว่ง และต้นทุนหลัง spread ถ่างแล้วกลับมาแคบ โดยไม่พิมพ์หรือเก็บทิศ (นิยามและเกณฑ์: r5_spread.md)
usage: r5_spread.py <โฟลเดอร์ tick> | --selftest · อ่าน XAUUSD_ticks_eet_<ปี>.csv ปี 2012–2020 เท่านั้น"""
import math, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r3_drift_blind as B
m = B.m; WIDE, BACK, MOVE, WAIT, DAYS, NEAR, NEED = 3.0, 1.5, 2.0, 360, 5, 120, 53.0 * 2.5          # แถว L ของ goal_system $53 ต่อปีที่ราคาเดิม → ราคา 2.5 เท่า ก่อนต้นทุน

def usual(k, s):
    """ค่ากลาง spread ของชั่วโมงเดียวกันใน DAYS วันก่อนหน้าที่มีข้อมูล · ไม่ใช้วันปัจจุบัน"""
    h = k * 5 // 3600; u, a = np.unique(h, return_index=True); med = np.array([np.median(z) for z in np.split(s, a[1:])]); out = np.full(len(u), np.nan)
    for c in range(24):
        w = np.flatnonzero(u % 24 == c)
        for j in range(DAYS, len(w)): out[w[j]] = np.median(med[w[j - DAYS:j]])
    return dict(zip(u.tolist(), out.tolist()))

def events(x, sp, live, u):
    """ช่องที่ spread กลับมาแคบ หลังถ่างและราคาขยับแรงพอ · ใช้เฉพาะข้อมูลถึงช่องนั้น · ไม่คืนทิศ"""
    r = np.concatenate([[0], np.diff(x)]); o = np.ones(len(x)); v = np.sqrt(m.ew(r * r, m.V) / m.ew(o, m.V))
    w = sp >= WIDE * u; start = np.flatnonzero(w[:-1] & w[1:]); calm = np.flatnonzero((sp <= BACK * u) & live); out = []; i = m.V + 1
    while True:
        z = np.searchsorted(start, i)
        if z == len(start): return out
        a = int(start[z]); q = np.searchsorted(calm, a + 2)
        if q == len(calm): return out
        b = int(calm[q])
        if b - a <= WAIT and v[a - 1] > 0 and abs(x[b] - x[a - 1]) >= MOVE * v[a - 1] * math.sqrt(b - a + 1): out.append(b)
        i = b + 1

def near(db, b):
    """(สัญญาณ DB-1 ที่รู้แล้วไม่เกิน NEAR ช่องก่อนหรือพร้อม b, สัญญาณที่เกิดทีหลังภายใน NEAR ช่อง = รายงานเท่านั้น)"""
    return float(((db <= b) & (db >= b - NEAR)).any()), float(((db > b) & (db <= b + NEAR)).any())

def core(k, p, s):
    """ต่อเหตุการณ์: ชั่วโมง, ซ้ำ DB-1, spread ตอนเข้า, ระยะขยับกำลังสอง 5/15/30 นาที, ต้นทุนไปกลับ 5/15/30 นาที, DB-1 ตามมาทีหลัง"""
    U = usual(k, s); cut = np.flatnonzero(np.diff(k) > B.GAP) + 1; rows = []
    for k0, p0, s0 in zip(np.split(k, cut), np.split(p, cut), np.split(s, cut)):
        if len(k0) < 2 or k0[-1] - k0[0] <= m.V: continue
        g = np.arange(k0[0], k0[-1] + 1); q = np.searchsorted(k0, g, side="right") - 1; x, sp = p0[q], s0[q]; live = k0[q] == g
        u = np.array([U[h] if h in U else np.nan for h in (g * 5 // 3600).tolist()]); T = np.concatenate([[0], B.tstat(np.diff(x))]); db = np.array(B.enter(T, live), int)
        for b in events(x, sp, live, u):
            e = b + 1
            if e >= len(x): continue
            dup, late = near(db, b); w = B.row(x, sp, e, 0, np.zeros(1)); rows.append([(g[e] * 5 // 3600) % 24, dup, w[1]] + w[3:] + [late])
    return np.array(rows, float).reshape(-1, 10)

def year(path): return core(*B.grid(path))

def report(R, years):
    n = len(R); dup = R[:, 1].mean() if n else 0.; E = R[R[:, 1] == 0]; print(f"ทั้งหมด {n} ครั้ง (ปีละ {n / years:.0f}) · ซ้ำ DB-1 {dup:.0%} · ไม่ซ้ำ {len(E)} ครั้ง (ปีละ {len(E) / years:.0f}) · ในนั้น DB-1 ตามมาภายใน 10 นาที {E[:, 9].mean() if len(E) else 0:.0%}")
    for name, lo, hi in B.BANDS: print(f"   {name}: ไม่ซ้ำ {int(((E[:, 0] >= lo) & (E[:, 0] < hi)).sum())}")
    if len(E) < 30: res = "ปิด น้อยเกินไป"
    else:
        over = []; print(f"   spread ตอนเข้า กลาง ${np.median(E[:, 2]):.2f} 90% ${np.quantile(E[:, 2], .9):.2f}")
        for i, h in enumerate(m.HOLD):
            v = E[~np.isnan(E[:, 3 + i])]
            if len(v) < 30: over.append(True); print(f"   ถือ {h * 5 // 60} นาที: ใช้ได้ {len(v)} น้อยเกินไป"); continue
            sig, co = math.sqrt(v[:, 3 + i].mean()), v[:, 6 + i].mean(); L = {(a, c): B.line(sig * a, len(v) / years, c) for a in (1, 2.5) for c in (co, .39, .25)}; best = min(L.values()); top = len(v) / years * B.CEIL[i] * 2.5 * sig; over.append(best > B.CEIL[i] or top < NEED)
            print(f"   ถือ {h * 5 // 60} นาที: ใช้ได้ {len(v)} · แกว่ง ${sig:.2f} · ต้นทุนไปกลับ ${co:.2f} · เส้น " + " · ".join(f"x{a} ${c:.2f} {z:.3f}" for (a, c), z in L.items()) + f" · ต่ำสุด {best:.3f} เพดาน {B.CEIL[i]} · ถ้าคืนเต็มเพดาน ก่อนต้นทุนที่ราคา 2.5 เท่าได้ปีละ ${top:.0f} (เส้น ${NEED:.1f})")
        res = "ปิด ทุกระยะเส้นสูงเกินเพดานหรือกำไรที่เพดานไม่พอ" if all(over) else "ยังไม่ปิด (ไม่ใช่หลักฐานว่ามีกำไร)"
    print("ผล:", res); return res

def main(folder):
    F = [os.path.join(folder, f"XAUUSD_ticks_eet_{y}.csv") for y in B.YEARS]
    with ProcessPoolExecutor(3) as P: Z = list(P.map(year, F))
    for f, z in zip(F, Z): print(os.path.basename(f), "เหตุการณ์", len(z))
    report(np.concatenate(Z), len(B.YEARS)); return 0

def selftest():
    bad = []
    def ok(n, c, i=""): print(("ok   " if c else "FAIL ") + n, i); bad.extend([] if c else [n])
    def make(sign, move=8.0, wide=5.0, days=12, late=None):
        q = np.random.default_rng(5); K, P, S = [], [], []
        for d in range(days):
            n = 6000; r = .05 * q.normal(size=n); s = .3 + .02 * q.random(n)
            if d >= DAYS:
                for a in (1500, 3500): r[a:a + 12] += move * .05 * math.sqrt(12) / 12; s[a:a + 12] = .3 * wide
            K.append(np.arange(n) + (1420070400 + d * 86400 + 36000) // 5); P.append(1500 + sign * np.cumsum(r)); S.append(s)
        return tuple(map(np.concatenate, (K, P, S)))
    k, p, s = make(1); R = core(k, p, s); ok("พบครบเหตุที่ใส่", len(R) == 14, len(R)); ok("ชั่วโมงตรง", set(R[:, 0]) <= set(range(10, 19)))
    ok("กลับราคาทั้งชุดแล้วผลเท่าเดิม", np.allclose(R, core(*make(-1)), atol=1e-6, equal_nan=True)); ok("ถ่างแต่ราคาไม่ขยับ = ไม่นับมาก", len(core(*make(1, move=0))) <= 3, len(core(*make(1, move=0)))); ok("ราคาขยับแต่ไม่ถ่าง = ไม่นับ", len(core(*make(1, wide=1))) == 0)
    s2 = s.copy(); j = 8 * 6000; s2[j:] *= 3; U, W = usual(k, s), usual(k, s2); h = int(k[j] * 5 // 3600); ok("ค่าปกติไม่ใช้วันปัจจุบัน", U[h] == W[h] and U[h + 24] <= W[h + 24])
    x = 1500 + np.cumsum(.05 * np.random.default_rng(1).normal(size=3000)); sp = np.full(3000, .3); x[1000:] += 3; sp[995:1005] = 1.5; live = np.ones(3000, bool); u = np.full(3000, .3); e = events(x, sp, live, u); y, z = x.copy(), sp.copy(); y[e[0] + 1:] = 0; z[e[0] + 1:] = 9
    ok("จุดกลับมาแคบถูกช่อง", e[0] == 1005, e); ok("ไม่ใช้อนาคต", events(y, z, live, u)[0] == e[0])
    f = lambda n, dup, sig, co: np.tile([15, dup, co] + [(sig * a) ** 2 for a in (1, 3 ** .5, 6 ** .5)] + [co] * 3 + [0], (n, 1)); V = [report(np.concatenate([f(a, 0, z, .35), f(c, 1, z, .35)]), 9)[:5] for a, c, z in ((20, 0, 1.8), (1, 4, 1.8), (36, 0, .5), (60, 0, 1.8), (190, 0, 1.8), (200, 0, 1.8), (1800, 0, 1.8), (2700, 6300, 1.8))]
    ok("เกณฑ์: ความแกว่งเดียวกันปิดได้และไม่ปิดได้ · สัดส่วนที่ซ้ำไม่ตัดสิน", V == ["ปิด น"] * 2 + ["ปิด ท"] * 3 + ["ยังไม"] * 3, V)
    ok("ซ้ำ = เฉพาะ DB-1 ที่รู้แล้ว", [near(np.array(q, int), 500) for q in ([], [500], [380], [379], [501], [620], [621])] == [(0, 0), (1, 0), (1, 0), (0, 0), (0, 1), (0, 1), (0, 0)])
    c = int(np.flatnonzero(np.diff(k) > B.GAP)[DAYS]) + 1; z = core(k, p, s); q = [core(k[:c + a], p[:c + a], s[:c + a]) for a in (1520, 3520)]; ok("ตัดข้อมูลหลังเข้าแล้ว ชั่วโมง ซ้ำ และ spread เท่าเดิม", all(len(y) and np.allclose(y[:, :3], z[:len(y), :3]) for y in q), [len(y) for y in q]); print("SELFTEST", "FAIL " + str(bad) if bad else "PASS"); return 1 if bad else 0

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); raise SystemExit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1]) if len(sys.argv) == 2 else print(__doc__) or 2)
