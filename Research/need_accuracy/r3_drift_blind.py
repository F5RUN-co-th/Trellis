"""r3_drift_blind.py — จำนวนครั้ง ความแกว่ง และ spread หลังทองวิ่งแรงทางเดียว โดยไม่พิมพ์หรือเก็บทิศ (แผนและเกณฑ์: r3_drift_blind.md)
usage: r3_drift_blind.py <โฟลเดอร์ tick> | --selftest · อ่าน XAUUSD_ticks_eet_<ปี>.csv ปี 2012–2020 เท่านั้น (มิลลิวินาทีเวลา server · bid · ask)"""
import contextlib, io, math, os, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r3_drift_sim as m
with contextlib.redirect_stdout(io.StringIO()): import paper_bcp as b
YEARS, GAP, CEIL, LEAST = range(2012, 2021), 120, (.38, .48, .55), 110          # ข้อมูลขาดเกิน 10 นาที = เริ่มนับใหม่
BANDS = (("ทั้งวัน", 0, 24), ("เอเชีย 01–08 server", 1, 9), ("ยุโรปและสหรัฐ 09–23 server", 9, 24))

def grid(path):
    """tick สุดท้ายของทุก 5 วินาที → (เลขช่อง, ราคากลาง, spread)"""
    import pandas as pd          # เฉพาะตอนอ่าน CSV บนเครื่องที่เก็บ tick · .19 ไม่มี pandas และใช้แค่ฟังก์ชันอื่น
    K, M, S = [], [], []
    for c in pd.read_csv(path, sep="\t", header=None, names=["t", "b", "a"], dtype={"t": np.int64, "b": float, "a": float}, chunksize=4_000_000):
        k = c.t.to_numpy() // 5000
        if (np.diff(k) < 0).any() or (K and k[0] < K[-1][-1]): raise SystemExit(f"STOP {path}: เวลาไม่เรียง")
        e = np.flatnonzero(np.append(k[1:] != k[:-1], True)); B, A = c.b.to_numpy()[e], c.a.to_numpy()[e]; K.append(k[e]); M.append((A + B) / 2); S.append(A - B)
    k, p, s = map(np.concatenate, (K, M, S)); e = np.append(k[1:] != k[:-1], True)
    if (s < 0).any() or (p <= 0).any(): raise SystemExit(f"STOP {path}: ราคาเสีย")
    return k[e], p[e], s[e]

def tstat(r):
    n = len(r); o = np.ones(n); v = m.ew(r * r, m.V) / m.ew(o, m.V); T = np.divide(m.ew(r, m.H) / m.ew(o, m.H), np.sqrt(v), out=np.zeros(n), where=v > 0) * math.sqrt(2 * m.H); T[:m.V] = 0; return T

def enter(T, live, give=1.0):
    """ช่องที่ |T| ลดจากยอดที่เห็นแล้ว give หลังข้าม CUT (ช่องที่มี tick ใหม่เท่านั้น) · ครั้งถัดไปหลัง |T| ต่ำกว่า 1 · ไม่คืนทิศ"""
    A = np.abs(T); hot = np.flatnonzero((A > m.CUT) & live); low = np.flatnonzero(A < 1); out = []; i = 0
    while True:
        z = np.searchsorted(hot, i)
        if z == len(hot): return out
        j = int(hot[z]); y = np.searchsorted(low, j); e = int(low[y]) if y < len(low) else len(A)
        w = np.flatnonzero(A[j:e] <= np.maximum.accumulate(A[j:e]) - give)
        if len(w): out.append(j + int(w[0]))
        i = e

def row(x, sp, i, hr, usual):
    ok = [i + h < len(x) for h in m.HOLD]
    return [hr, sp[i], usual[hr]] + [(x[i + h] - x[i]) ** 2 if o else np.nan for o, h in zip(ok, m.HOLD)] + [(sp[i] + sp[i + h]) / 2 if o else np.nan for o, h in zip(ok, m.HOLD)]

def year(path):
    """ต่อเหตุการณ์: ชั่วโมง, spread ตอนเข้า, spread ปกติของชั่วโมงและปีนั้น, ระยะที่ขยับกำลังสอง 5/15/30 นาที, ต้นทุนไปกลับ 5/15/30 นาที = ครึ่ง spread เข้า + ครึ่ง spread ออก (ว่าง = ข้อมูลหมดก่อน) · และผลรวมกำลัง 0, 1, 2, 4 ของค่าสถิติช่วง 09–23"""
    k, p, s = grid(path); h = (k * 5 // 3600) % 24; usual = np.array([s[h == a].mean() if (h == a).any() else np.nan for a in range(24)]); mom = np.zeros(4); cut = np.flatnonzero(np.diff(k) > GAP) + 1; rows = []
    for k0, p0, s0 in zip(np.split(k, cut), np.split(p, cut), np.split(s, cut)):
        if len(k0) < 2 or k0[-1] - k0[0] <= m.V: continue
        g = np.arange(k0[0], k0[-1] + 1); q = np.searchsorted(k0, g, side="right") - 1; x, sp = p0[q], s0[q]; live = k0[q] == g
        T = np.concatenate([[0], tstat(np.diff(x))])
        z = T[live & ((g * 5 // 3600) % 24 >= 9) & (np.arange(len(T)) > m.V)]; mom += [(z ** a).sum() for a in (0, 1, 2, 4)]
        for j in enter(T, live):
            if j + 1 < len(x): rows.append(row(x, sp, j + 1, (g[j + 1] * 5 // 3600) % 24, usual))
    return np.array(rows, float).reshape(-1, 9), mom

def line(sig, n, cost): return max(b.need_n(sig, n * 5, cost), (b.q(.95) + b.q(.8)) / math.sqrt(n * 9) + cost / sig)

def report(R, mom, years):
    out, main_n = {}, 0; c, _, q2, q4 = mom; print(f"ค่าสถิติช่วง 09–23: sd {math.sqrt(q2 / c):.2f} ความหนาหาง {q4 * c / q2 ** 2:.1f} (งานวิจัย 1.02 และ 3.7)")
    for name, lo, hi in BANDS:
        E = R[(R[:, 0] >= lo) & (R[:, 0] < hi)]; n = len(E) / years
        if lo == 9: main_n = n
        if len(E) < 30: print(f"{name}: เหตุการณ์ {len(E)} น้อยเกินไป"); continue
        u = E[:, 2].mean(); out[name] = []
        print(f"{name}: {len(E)} ครั้ง (ปีละ {n:.0f}) · spread ตอนเข้า เฉลี่ย ${E[:, 1].mean():.2f} กลาง ${np.median(E[:, 1]):.2f} 90% ${np.quantile(E[:, 1], .9):.2f} · ปกติ ${u:.2f}")
        for i, h in enumerate(m.HOLD):
            v = E[~np.isnan(E[:, 3 + i])]; sig, co = math.sqrt(v[:, 3 + i].mean()), v[:, 6 + i].mean(); wide = co / v[:, 2].mean()
            L = {(k, w): line(sig * k, n, x) for k in (1, 2.5) for w, x in (("ข้อมูล", co), ("0.39 คูณ", .39 * wide), ("0.25 คูณ", .25 * wide))}; best = min(L.values()); out[name].append(best > CEIL[i])
            print(f"   ถือ {h * 5 // 60} นาที: ใช้ได้ {len(v)} · แกว่ง ${sig:.2f} · ต้นทุนไปกลับ ${co:.2f} ({wide:.2f} เท่าของปกติ) · เส้น " + " · ".join(f"x{k} {w} {z:.3f}" for (k, w), z in L.items()) + f" · ต่ำสุด {best:.3f} เพดาน {CEIL[i]}" + (" · สูงเกินเพดาน" if out[name][-1] else " · ไม่เกินเพดาน"))
    res = f"ตัดสินไม่ได้ ช่วง 09–23 ได้ปีละ {main_n:.0f} ต่ำกว่า {LEAST} จึงไม่ใช่เหตุการณ์แบบงานวิจัย" if main_n < LEAST else "ปิดแนวทาง" if all(map(all, out.values())) else "ยังไม่ปิด (ไม่ใช่หลักฐานว่ามีกำไร)"
    print("ผล:", res); return res

def main(folder):
    F = [os.path.join(folder, f"XAUUSD_ticks_eet_{y}.csv") for y in YEARS]; F.sort(key=os.path.getsize, reverse=True)
    with ProcessPoolExecutor(3) as P: Z = list(P.map(year, F))
    for f, z in sorted(zip(F, Z)): print(os.path.basename(f), "เหตุการณ์", len(z[0]))
    report(np.concatenate([z[0] for z in Z]), sum(z[1] for z in Z), len(YEARS)); return 0

def selftest():
    bad = []
    def ok(n, c, i=""): print(("ok   " if c else "FAIL ") + n, i); bad.extend([] if c else [n])
    g = np.random.default_rng(3); r = m.world(g, .3, "burst"); ok("ค่าสถิติเท่าตัวจำลองเดิม", np.allclose(tstat(r), m.tstat(r), atol=1e-9))
    X = [m.tstat(m.world(g, .3, "burst")) for _ in range(40)]; ok("จุดเข้าเท่าตัวจำลองเดิม", all(enter(T, np.ones(len(T), bool)) == [j for j, _ in m.first(T, 1.0)] for T in X), sum(len(enter(T, np.ones(len(T), bool))) for T in X))
    T = X[0]; ok("ไม่ใช้อนาคต", all(enter(np.concatenate([T[:j + 1], np.zeros(50)]), np.ones(j + 51, bool))[-1] == j for j in enter(T, np.ones(len(T), bool))))
    with tempfile.TemporaryDirectory() as d:
        def write(f, sign):
            q = np.random.default_rng(8); L = []
            for day in range(30):
                x = 1500 + sign * np.cumsum(.05 * m.world(q, .3, "burst")); sp = .3 + .2 * q.random(len(x)); t = (1420070400 + day * 86400 + 32400 + np.arange(len(x)) * 5) * 1000 + 700
                keep = q.random(len(x)) < .9; L += [f"{a}\t{p - s / 2:.5f}\t{p + s / 2:.5f}\n" for a, p, s, z in zip(t, x, sp, keep) if z]
            open(f, "w").writelines(L)
        A, B = os.path.join(d, "a.csv"), os.path.join(d, "b.csv"); write(A, 1); write(B, -1); a, u = year(A); c, w = year(B)
        x, q = 1500 + np.cumsum(g.normal(size=900)), .3 + g.random(900); i = 400; y = np.where(np.arange(900) > i, 2 * x[i] - x, x); U = np.full(24, .3)
        ok("กลับเฉพาะราคาหลังเข้าแล้วเลขเท่าเดิม (ไม่มีกำไรหรือทิศ)", np.allclose(row(x, q, i, 9, U), row(y, q, i, 9, U)))
        ok("กลับราคาทั้งชุดแล้วผลเท่าเดิม (ซื้อขายสมมาตร)", a.shape == c.shape and np.allclose(a, c, atol=1e-3, equal_nan=True), a.shape); ok("พบเหตุการณ์", len(a) >= 15, len(a)); ok("ชั่วโมงตรง", a[:, 0].min() >= 9 and a[:, 0].max() <= 23)
        k, p, s = grid(A); i = 5000; ok("ช่องเวลาและราคาตรงกับ tick", len(k) == len(set(k)) and abs(s.mean() - .4) < .01)
        L = open(A).readlines(); open(B, "w").writelines(L[100:200] + L[:100])
        try: year(B); ok("เวลาไม่เรียงต้องหยุด", False)
        except SystemExit as e: ok("เวลาไม่เรียงต้องหยุด", True)
        report(np.concatenate([a, a]), u, .3)
    def fake(n, hr, sig, cost): return np.tile([hr, cost, .39] + [(sig * k) ** 2 for k in (1, 3 ** .5, 6 ** .5)] + [cost] * 3, (n, 1))
    M = np.array([1, 0, 1, 3.7]); good, bad_, few = fake(1800, 15, .8, .39), fake(1500, 3, .8, 6), fake(500, 15, .8, 6)
    with contextlib.redirect_stdout(io.StringIO()): V = [report(np.concatenate([good, bad_]), M, 9), report(np.concatenate([fake(1800, 15, .8, 6), bad_]), M, 9), report(few, M, 9)]
    ok("ช่วงแพงไม่ลากช่วงถูกไปปิด · ปิดเมื่อแพงทุกช่วง · น้อยครั้ง = ตัดสินไม่ได้", [v[:4] for v in V] == ["ยังไ", "ปิดแ", "ตัดส"], V)
    ok("เส้นตรงกับ hold_lines ที่ 5 นาที", abs(b.need_n(2.3 * math.sqrt(5 / 60) * 2.5, 1300, .39) - .257) < .001)
    print("SELFTEST", "FAIL " + str(bad) if bad else "PASS"); return 1 if bad else 0

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); raise SystemExit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1]) if len(sys.argv) == 2 else print(__doc__) or 2)
