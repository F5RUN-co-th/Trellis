"""db1_shape.py — เลขที่ใบ DB-1 ต้องตรึงก่อนเห็นทิศ: T* ของกลุ่มแรงกว่า, ระยะ stop, สัดส่วนไม้ซ้อน, ความไวของ 9 ช่อง (กติกาเลือก: Plan/TRELLIS-010_card_DB1_drift_fade.md §4)
usage: db1_shape.py <โฟลเดอร์ tick> | --selftest · ปี 2012–2020 · ไม่พิมพ์และไม่เก็บทิศหรือกำไร: ระยะเป็นสองฝั่ง และความไวใช้ผลที่สลับเครื่องหมายทั้งวันแบบสุ่ม"""
import contextlib, io, math, os, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r3_drift_blind as d
m = d.m; KS = (1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0); HIT, TARGET, SEED = .10, 220, 20261226

def enter(T, live):
    """จุดเข้าเดียวกับ r3_drift_blind.enter และยอด |T| ที่เห็นก่อนเข้า"""
    A = np.abs(T); out = []
    for j in d.enter(T, live):
        i = j
        while i > 0 and A[i - 1] >= 1: i -= 1          # ย้อนถึงต้นของครั้งนี้ (|T| ต่ำกว่า 1 = จบครั้งก่อน)
        out.append((j, A[i:j + 1].max()))
    return out

def segment(k0, p0, seed_day):
    """แถว: วัน, ชั่วโมง, ช่องเวลา, ยอด |T|, ความผันผวน 25 นาทีต่อราคา (ต่อ √5 วินาที), ระยะสองฝั่งไกลสุด/ราคา ×3, ผลที่สลับเครื่องหมายทั้งวัน/ราคา ×3"""
    g = np.arange(k0[0], k0[-1] + 1); q = np.searchsorted(k0, g, side="right") - 1; x = p0[q]; live = k0[q] == g; r = np.diff(x)
    T = np.concatenate([[0], d.tstat(r)]); vol = np.concatenate([[0], np.sqrt(m.ew(r * r, m.V) / m.ew(np.ones(len(r)), m.V))]); out = []
    for j, top in enter(T, live):
        i = j + 1
        if i >= len(x): continue
        day = int(g[i] * 5 // 86400); ok = [i + h < len(x) for h in m.HOLD]
        out.append([day, (g[i] * 5 // 3600) % 24, g[i], top, vol[j] / x[i]] + [np.abs(x[i + 1:i + h + 1] - x[i]).max() / x[i] if o else np.nan for o, h in zip(ok, m.HOLD)]
                   + [seed_day(day) * -np.sign(T[j]) * (x[i + h] - x[i]) / x[i] if o else np.nan for o, h in zip(ok, m.HOLD)])
    return out

def coin(day): return 1 if np.random.default_rng((SEED, day)).random() < .5 else -1

def year(path):
    k, p, _ = d.grid(path); cut = np.flatnonzero(np.diff(k) > d.GAP) + 1; rows = []
    for k0, p0 in zip(np.split(k, cut), np.split(p, cut)):
        if len(k0) >= 2 and k0[-1] - k0[0] > m.V: rows += segment(k0, p0, coin)
    return np.array(rows, float).reshape(-1, 11)

def accepted(slot, h):
    """ถือได้ทีละไม้: ข้ามครั้งที่เริ่มก่อนไม้เดิมปิด"""
    keep = np.zeros(len(slot), bool); free = -1
    for i, s in enumerate(slot):
        if s >= free: keep[i] = True; free = s + h
    return keep

def cells(R, star): e = R[:, 1] >= 9; return (("09–23 ทุกครั้ง", e), ("09–23 แรงกว่า", e & (R[:, 3] >= star)), ("01–08 ทุกครั้ง", (R[:, 1] >= 1) & (R[:, 1] < 9)))

def report(R, years, B=4000):
    R = R[np.argsort(R[:, 2])]; top = np.sort(R[R[:, 1] >= 9, 3])[::-1]; n = TARGET * years; star = top[n - 1] if len(top) >= n else top[-1]
    print(f"เหตุการณ์ {len(R)} · T* = {star:.2f} (ช่วง 09–23 ได้ปีละ {(top >= star).sum() / years:.0f})"); ks = []
    for c, h in enumerate(m.HOLD):
        z = R[:, 5 + c] / (R[:, 4] * math.sqrt(h)); z = z[np.isfinite(z)]; s = [(z >= k).mean() for k in KS]; k = next((a for a, b in zip(KS, s) if b <= HIT), None); ks.append(k)
        D = None if k is None else k * R[:, 4] * math.sqrt(h) * 1e4
        print(f"ถือ {h * 5 // 60} นาที: ราคาไปถึงระยะนี้ฝั่งใดฝั่งหนึ่ง " + " · ".join(f"{a}: {b:.3f}" for a, b in zip(KS, s)) + (f" → stop {k} เท่า = กลาง {np.median(D):.1f} bp 90% {np.quantile(D, .9):.1f} bp" if k else " → ไม่มีค่าที่ถูกชนไม่เกิน 10%"))
        w = R[:, 5 + c]; w = w[np.isfinite(w)] * 1e4; print(f"   ข้อมูลหมดก่อนครบเวลา {len(R) - len(w)} ครั้ง · ระยะสองฝั่งไกลสุด กลาง {np.median(w):.1f} bp 99% {np.quantile(w, .99):.1f} bp สูงสุด {w.max():.1f} bp" + (f" · stop 99% {np.quantile(D, .99):.1f} bp สูงสุด {D.max():.1f} bp" if k else ""))
    X = []; names = []
    for name, w in cells(R, star):
        for c, h in enumerate(m.HOLD):
            E = R[w & np.isfinite(R[:, 8 + c])]; a = accepted(E[:, 2], h); V = E[a]; v = V[:, 8 + c]; u = np.unique(R[:, 0]); s = np.zeros(len(u)); np.add.at(s, np.searchsorted(u, V[:, 0]), v / math.sqrt((v * v).mean())); X.append(s / len(V)); names.append((name, h, len(E), len(V), math.sqrt((v * v).mean()) * 1e4))
    X = np.array(X); se = np.sqrt((X * X).sum(1)); g = np.random.default_rng(SEED); t = np.abs(X @ g.choice([-1.0, 1.0], size=(X.shape[1], B))) / se[:, None]; crit = np.quantile(t.max(0), .95)
    print(f"ค่าวิกฤตพร้อมกัน 9 ช่อง 95% = {crit:.2f}")
    for (name, h, n0, n1, sig), e in zip(names, se): print(f"{name} ถือ {h * 5 // 60}: {n0} ครั้ง เข้าได้ {n1} (ซ้อน {1 - n1 / n0:.1%}) · แกว่ง {sig:.1f} bp · ครึ่งช่วงของกำไร/ความแกว่ง ±{crit * e:.3f} · ช่องเดียว ±{1.96 * e:.3f}")
    return star, ks, crit

def selftest():
    bad = []
    def ok(name, c, x=""): print("ok  " if c else "FAIL", name, x); bad.append(name) if not c else None
    g = np.random.default_rng(1); r = np.where(np.arange(120000) % 3000 < 60, .12, 0) * np.repeat(g.choice([-1, 1], 40), 3000) + g.normal(size=120000) * .05; x = 1500 + np.cumsum(r); k = np.arange(len(x)) + 9 * 720
    one = lambda day: 1; A = np.array(segment(k, x, one)); B = np.array(segment(k, 3000 - x, one)); T = np.concatenate([[0], d.tstat(np.diff(x))]); live = np.ones(len(x), bool)
    ok("พบเหตุการณ์", len(A) >= 20, len(A)); ok("จุดเข้าเท่าเดิม", [j for j, _ in enter(T, live)] == d.enter(T, live)); ok("ยอดสูงกว่าเกณฑ์ และถอยแล้ว 1.0", all(t > m.CUT and abs(T[j]) <= t - 1 for j, t in enter(T, live)))
    i = int(A[5, 2] - k[0]); y = x.copy(); y[i + 1:] = 2 * x[i] - x[i + 1:]; C = np.array(segment(k, y, one)); ok("กลับราคาหลังเข้า: ระยะและความผันผวนเท่าเดิม เครื่องหมายผลกลับ", np.allclose(A[5, :8], C[5, :8]) and np.allclose(A[5, 8:], -C[5, 8:]))
    z = x.copy(); z[i + m.HOLD[-1] + 1:] += 50; D = np.array(segment(k, z, one)); ok("ไม่ใช้ราคาหลังช่วงถือ", np.allclose(A[5], D[5]))
    ok("ถือทีละไม้", accepted(np.array([0, 10, 60, 100, 121]), 60).tolist() == [True, False, True, False, True])
    ok("เหรียญเท่าเดิมทุกครั้งและสองหน้า", coin(16000) == coin(16000) and len({coin(a) for a in range(50)}) == 2)
    n = 9000; F = np.zeros((n, 11)); F[:, 0] = np.repeat(np.arange(n // 3), 3); F[:, 1] = np.where(np.arange(n) % 3 == 0, 3, 15); F[:, 2] = np.arange(n) * 1000; F[:, 3] = 4 + g.random(n); F[:, 4] = 1e-4; F[:, 5:8] = np.abs(g.normal(size=(n, 3))) * 1e-4 * np.sqrt(m.HOLD); F[:, 8:] = g.normal(size=(n, 3)) * 1e-4 * np.sqrt(m.HOLD)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): star, ks, crit = report(F, 9)
    ok("T* ได้ปีละ 220", abs((F[F[:, 1] >= 9, 3] >= star).sum() - 1980) <= 1); ok("stop ตามกติกา 10% (ปกติสองฝั่ง 1.645 → 2.0)", ks == [2.0] * 3, ks); ok("ค่าวิกฤต 9 ช่องอยู่ระหว่างช่องเดียวกับ Bonferroni", 1.96 < crit < 2.85, round(float(crit), 2))
    one_ = [float(l.split("ช่องเดียว ±")[1]) for l in buf.getvalue().splitlines() if "ช่องเดียว" in l]; ok("ความคลาดช่องแรกตรง 1.96/√n", abs(one_[0] - 1.96 / math.sqrt(6000)) < .002, one_[0])
    print("SELFTEST", "FAIL" if bad else "PASS"); return 1 if bad else 0

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]: sys.exit(selftest())
    if len(sys.argv) != 2: sys.exit(__doc__)
    with ProcessPoolExecutor(3) as ex: Z = list(ex.map(year, [os.path.join(sys.argv[1], f"XAUUSD_ticks_eet_{y}.csv") for y in d.YEARS]))
    print("ต่อปี", [len(z) for z in Z]); report(np.concatenate(Z), len(Z))
