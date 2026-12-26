"""r3_drift_blind.py — จำนวนครั้ง ความแกว่ง และ spread หลังทองวิ่งแรงทางเดียว โดยไม่พิมพ์หรือเก็บทิศ (แผนและเกณฑ์: r3_drift_blind.md)
usage: r3_drift_blind.py <โฟลเดอร์ tick> | --selftest · อ่าน XAUUSD_ticks_eet_<ปี>.csv ปี 2012–2020 เท่านั้น (มิลลิวินาทีเวลา server · bid · ask)"""
import contextlib, io, math, os, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r3_drift_sim as m
with contextlib.redirect_stdout(io.StringIO()): import paper_bcp as b
YEARS, GAP, CEIL = range(2012, 2021), 120, (.38, .46, .45)          # ข้อมูลขาดเกิน 10 นาที = เริ่มนับใหม่
BANDS = (("ทั้งวัน", 0, 24), ("เอเชีย 01–08 server", 1, 9), ("ยุโรปและสหรัฐ 09–23 server", 9, 24))

def grid(path):
    """tick สุดท้ายของทุก 5 วินาที → (เลขช่อง, ราคากลาง, spread)"""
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

def year(path):
    """ต่อเหตุการณ์: ชั่วโมง, spread ตอนเข้า, ระยะที่ขยับกำลังสอง 5/15/30 นาที (ว่าง = ข้อมูลหมดก่อน) · และ spread ปกติรายชั่วโมง"""
    k, p, s = grid(path); cut = np.flatnonzero(np.diff(k) > GAP) + 1; rows = []
    for k0, p0, s0 in zip(np.split(k, cut), np.split(p, cut), np.split(s, cut)):
        if len(k0) < 2 or k0[-1] - k0[0] <= m.V: continue
        g = np.arange(k0[0], k0[-1] + 1); q = np.searchsorted(k0, g, side="right") - 1; x, sp = p0[q], s0[q]; live = k0[q] == g
        T = np.concatenate([[0], tstat(np.diff(x))])
        for j in enter(T, live):
            i = j + 1
            if i < len(x): rows.append([(g[i] * 5 // 3600) % 24, sp[i]] + [(x[i + h] - x[i]) ** 2 if i + h < len(x) else np.nan for h in m.HOLD])
    h = (k * 5 // 3600) % 24; return np.array(rows, float).reshape(-1, 5), np.array([[s[h == a].sum(), (h == a).sum()] for a in range(24)], float)

def line(sig, n, cost): return max(b.need_n(sig, n * 5, cost), (b.q(.95) + b.q(.8)) / math.sqrt(n * 9) + cost / sig)

def report(R, base, years):
    usual = base[:, 0] / np.maximum(base[:, 1], 1); out = []
    for name, lo, hi in BANDS:
        E = R[(R[:, 0] >= lo) & (R[:, 0] < hi)]
        if len(E) < 30: print(f"{name}: เหตุการณ์ {len(E)} น้อยเกินไป"); continue
        n = len(E) / years; wide = E[:, 1].mean() / usual[E[:, 0].astype(int)].mean()
        print(f"{name}: {len(E)} ครั้ง (ปีละ {n:.0f}) · spread ตอนเข้า เฉลี่ย ${E[:, 1].mean():.2f} กลาง ${np.median(E[:, 1]):.2f} 90% ${np.quantile(E[:, 1], .9):.2f} · กว้างกว่าปกติ {wide:.2f} เท่า")
        for c, h in enumerate(m.HOLD):
            v = E[:, 2 + c]; v = v[~np.isnan(v)]; sig = math.sqrt(v.mean()); L = {(k, w): line(sig * k, n, co) for k in (1, 2.5) for w, co in (("ข้อมูล", E[:, 1].mean()), ("Exness", .39 * wide))}; best = min(L.values())
            if name == "ทั้งวัน": out.append(best > CEIL[c])
            print(f"   ถือ {h * 5 // 60} นาที: ใช้ได้ {len(v)} · แกว่ง ${sig:.2f} · เส้น " + " · ".join(f"x{k} {w} {z:.3f}" for (k, w), z in L.items()) + f" · ต่ำสุด {best:.3f} เพดาน {CEIL[c]}" + (" · สูงเกินเพดาน" if best > CEIL[c] else " · ไม่เกินเพดาน"))
    print("ผล:", "เหตุการณ์น้อยเกินไป ตัดสินไม่ได้" if not out else "ปิดแนวทาง" if all(out) else "ยังไม่ปิด (ไม่ใช่หลักฐานว่ามีกำไร)")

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
        ok("กลับราคาทั้งชุดแล้วผลเท่าเดิม (ไม่มีทิศ)", a.shape == c.shape and np.allclose(a, c, atol=1e-3, equal_nan=True), a.shape); ok("พบเหตุการณ์", len(a) >= 15, len(a)); ok("ชั่วโมงตรง", a[:, 0].min() >= 9 and a[:, 0].max() <= 23)
        k, p, s = grid(A); i = 5000; ok("ช่องเวลาและราคาตรงกับ tick", len(k) == len(set(k)) and abs(s.mean() - .4) < .01)
        L = open(A).readlines(); open(B, "w").writelines(L[100:200] + L[:100])
        try: year(B); ok("เวลาไม่เรียงต้องหยุด", False)
        except SystemExit as e: ok("เวลาไม่เรียงต้องหยุด", True)
        report(np.concatenate([a, a]), u, .3)
    ok("เส้นตรงกับ hold_lines ที่ 5 นาที", abs(b.need_n(2.3 * math.sqrt(5 / 60) * 2.5, 1300, .39) - .257) < .001)
    print("SELFTEST", "FAIL " + str(bad) if bad else "PASS"); return 1 if bad else 0

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); raise SystemExit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1]) if len(sys.argv) == 2 else print(__doc__) or 2)
