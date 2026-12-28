"""r29 ตารางจาก tick สำหรับแถว 189 281 282 · ไม่พิมพ์ทิศและไม่อ่านราคาหลังจุดตัดสินใจ
usage: tick_table.py lead <ไฟล์ tick หนึ่งปี> <out.csv>    ทุก 5 นาที: ใครขยับก่อน (281) และความแปรปรวนร่วม spread กับราคากลาง (282)
       tick_table.py burst <ไฟล์ tick หนึ่งปี> <out.csv>   เหตุการณ์ DB-1: นาทีที่รู้สัญญาณแล้ว, ทิศสวน (189)
       tick_table.py wide <ไฟล์ tick หนึ่งปี> <out.csv>    แถว 208: นาทีหลัง spread กลับมาแคบ, ทิศที่ราคาขยับ
       tick_table.py --selftest
281: bid หรือ ask ขยับฝั่งเดียว แล้วอีกฝั่งขยับทางเดียวกันภายใน 2 วินาทีโดยฝั่งแรกยังไม่ขยับซ้ำ → เครื่องหมายของการขยับ ลงเวลาที่ฝั่งหลังขยับตาม · การขยับหนึ่งครั้งอยู่ได้คู่เดียว · ผลรวม 5 นาที
282: ทุก 60 วินาทีใน 15 นาที (ครบทั้ง 15) เปลี่ยนแปลง spread × เปลี่ยนแปลงราคากลาง (bp) → ความแปรปรวนร่วม"""
import csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
MIN = 60000


def follow(t, b, a, wait=2000):
    """→ เวลาที่ฝั่งหลังขยับตาม, เครื่องหมาย"""
    db, da = np.sign(np.diff(b)), np.sign(np.diff(a)); k = np.flatnonzero((db != 0) | (da != 0)); u, v = db[k], da[k]; T = t[k + 1]                   # เฉพาะ tick ที่มีการขยับ
    first = np.where((u != 0) & (v == 0), 1, np.where((u == 0) & (v != 0), 2, 0)); s = np.where(first == 1, u, v)
    ok = (first[:-1] > 0) & (first[1:] > 0) & (first[:-1] != first[1:]) & (s[:-1] == s[1:]) & (np.diff(T) <= wait); i = np.arange(len(ok)); ok &= (i - np.maximum.accumulate(np.where(ok, -1, i))) % 2 == 1; return T[1:][ok], s[:-1][ok].astype(int)


def steps(t, b, a, m0, n):
    """ผลรวมสะสมต่อนาที: ก้าว ask ขึ้น (จำนวน, เซนต์) และก้าว bid ลง (จำนวน, เซนต์) เฉพาะก้าวที่อีกฝั่งนิ่ง ตั้งแต่ 1 เซนต์"""
    x, y = (np.round(np.diff(z.astype(np.float64)) * 100, 1) for z in (b, a)); m = (t[1:] // MIN - m0).astype(int); u, d = (x == 0) & (y >= 1), (y == 0) & (x <= -1); return [np.concatenate([[0], np.cumsum(np.bincount(m[k], w[k], n))]) for k, w in ((u, np.ones(len(m))), (u, y), (d, np.ones(len(m))), (d, -x))]


def lead(t, b, a):
    """→ นาทีตัดสินใจ (หาร 5 ลงตัว), ผลรวมเครื่องหมาย 5 นาที, ความแปรปรวนร่วม 15 นาที (nan = ไม่ครบ), psi 5 นาที (nan = ฝั่งใดไม่ถึง 5 ก้าว)"""
    m0, m1 = t[0] // MIN, t[-1] // MIN + 1; n = int(m1 - m0) + 1; q, s = follow(t, b, a); S = np.concatenate([[0], np.cumsum(np.bincount((q // MIN - m0).astype(int), s, n))]); live = np.concatenate([[0], np.cumsum(np.bincount((t // MIN - m0).astype(int), minlength=n) > 0)])
    e = np.arange(m0, m1 + 1) * MIN; i = np.searchsorted(t, e, "left") - 1; ok = (i >= 0) & (e - t[np.maximum(i, 0)] <= MIN); i = np.maximum(i, 0); mid = np.where(ok, (a[i] + b[i]) / 2, np.nan); sp = np.where(ok, a[i] - b[i], np.nan); x, y = np.diff(sp) / mid[:-1] * 1e4, np.diff(np.log(mid)) * 1e4      # ช่อง j = นาที m0+j
    dec = np.arange((m0 // 5 + 1) * 5, m1 + 1, 5); j = (dec - m0).astype(int); dec, j = dec[(j >= 15) & (j <= len(x))], j[(j >= 15) & (j <= len(x))]; J = j[:, None] - np.arange(1, 16); X, Y = x[J], y[J]; cov = ((X - X.mean(1, keepdims=True)) * (Y - Y.mean(1, keepdims=True))).mean(1); ok = live[j] - live[j - 5] == 5; N = [z[j] - z[j - 5] for z in steps(t, b, a, m0, n)]; many = (N[0] >= 5) & (N[2] >= 5); psi = np.full(len(j), np.nan); psi[many] = np.log(N[1][many] / N[0][many] / (N[3][many] / N[2][many])); return dec[ok], (S[j] - S[j - 5])[ok].astype(int), cov[ok], psi[ok]


def read(path):
    import pandas as pd; T, B, A = [], [], []
    assert not any(str(y) in os.path.basename(path) for y in range(2021, 2100)), "ห้ามเปิดปี 2021 ขึ้นไป"
    for c in pd.read_csv(path, sep="\t", header=None, names=["t", "b", "a"], dtype={"t": np.int64, "b": np.float64, "a": np.float64}, chunksize=2_000_000): T.append(c.t.to_numpy()); B.append(c.b.to_numpy(np.float32)); A.append(c.a.to_numpy(np.float32))
    return np.concatenate(T), np.concatenate(B), np.concatenate(A)


def burst(path):
    """จุดเข้าเดียวกับใบ DB-1 (db1_drift_fade.year) เก็บเฉพาะเวลาและทิศสวน"""
    import db1_shape as S; d, m = S.d, S.m; k, p, _ = d.grid(path); cut = np.flatnonzero(np.diff(k) > d.GAP) + 1; out = []
    for k0, p0 in zip(np.split(k, cut), np.split(p, cut)):
        if len(k0) < 2 or k0[-1] - k0[0] <= m.V: continue
        g = np.arange(k0[0], k0[-1] + 1); q = np.searchsorted(k0, g, side="right") - 1; x = p0[q]; live = k0[q] == g; T = np.concatenate([[0], d.tstat(np.diff(x))])
        for j, top in S.enter(T, live): E = int(g[j] + 2) * 5; out.append((-(-E // 60), -int(np.sign(T[j]))))                         # นาทีเต็มถัดไป เพราะระบบเข้าที่เปิดแท่ง M1
    return out


def back(x, sp, live, u):
    """จุดเดียวกับ r5_spread.events พร้อมทิศที่ราคาขยับจากก่อนถ่างถึงตอนกลับมาแคบ → [(ช่อง, ทิศ)]"""
    import r5_spread as W; w = sp >= W.WIDE * u; start = np.flatnonzero(w[:-1] & w[1:]); i, out = W.m.V + 1, []; calm = np.flatnonzero((sp <= W.BACK * u) & live); hit = set(W.events(x, sp, live, u))
    while True:
        z = np.searchsorted(start, i)
        if z == len(start): break
        a = int(start[z]); q = np.searchsorted(calm, a + 2)
        if q == len(calm): break
        i = int(calm[q]) + 1
        if i - 1 in hit: out.append((i - 1, int(np.sign(x[i - 1] - x[a - 1]))))
    assert len(out) == len(hit); return out


def wide(path):
    """แถว 208: นาทีเต็มหลังช่องที่ spread กลับมาแคบจบแล้ว, ทิศที่ราคาขยับ"""
    import r5_spread as W; B, m = W.B, W.m; k, p, s = B.grid(path); U = W.usual(k, s); cut = np.flatnonzero(np.diff(k) > B.GAP) + 1; out = []
    for k0, p0, s0 in zip(np.split(k, cut), np.split(p, cut), np.split(s, cut)):
        if len(k0) < 2 or k0[-1] - k0[0] <= m.V: continue
        g = np.arange(k0[0], k0[-1] + 1); q = np.searchsorted(k0, g, side="right") - 1; u = np.array([U.get(h, np.nan) for h in (g * 5 // 3600).tolist()])
        for b, v in back(p0[q], s0[q], k0[q] == g, u): out.append((-(-(int(g[b]) + 2) * 5 // 60), v))
    return [r for j, r in enumerate(out) if r[1] and (not j or r[0] > out[j - 1][0])]


def selftest():
    t = np.array([0, 1000, 1500, 9000, 9500, 20000, 23000, 30000, 30100, 30200]); b = np.array([10, 11, 11, 11, 10, 10, 11, 11, 12, 12.]); a = np.array([12, 12, 13, 12, 12, 11, 11, 12, 12, 13.])
    q, s = follow(t, b, a); assert q.tolist() == [1500, 9500, 30100] and s.tolist() == [1, -1, 1], (q, s)
    def slow(t, b, a):                                                                                               # คำตอบอ้างอิงทีละ tick
        out, hold = [], None
        for i in range(1, len(t)):
            x, y = np.sign(b[i] - b[i - 1]), np.sign(a[i] - a[i - 1])
            if not x and not y: continue
            now = None if x and y else (1, x, t[i]) if x else (2, y, t[i])
            if now and hold and now[0] != hold[0] and now[1] == hold[1] and now[2] - hold[2] <= 2000: out.append((int(t[i]), int(now[1]))); hold = None
            else: hold = now
        return out
    g = np.random.default_rng(3); n = 400000; t = np.cumsum(g.integers(1, 700, n)).astype(np.int64) + 7 * MIN; mid = 1500 + np.cumsum(g.choice([-.01, .01], n)); sp = .3 + .02 * g.integers(0, 5, n); b, a = np.round(mid - sp / 2, 2), np.round(mid + sp / 2, 2); d, x, c, psi = lead(t, b, a); q, s = follow(t, b, a); h = slice(0, 40000); w = follow(t[h], b[h], a[h]); assert list(zip(w[0].tolist(), w[1].tolist())) == slow(t[h], b[h], a[h])
    for i in g.integers(0, len(d), 200):
        w = (q >= (d[i] - 5) * MIN) & (q < d[i] * MIN); assert x[i] == s[w].sum(); at = [np.flatnonzero(t < (d[i] - k) * MIN)[-1] for k in range(15, -1, -1)]; m = (a[at] + b[at]) / 2; assert abs(np.cov(np.diff(a[at] - b[at]) / m[:-1] * 1e4, np.diff(np.log(m)) * 1e4, bias=True)[0, 1] - c[i]) < 1e-8
        up, dn = [], []
        for y in np.flatnonzero((t >= (d[i] - 5) * MIN) & (t < d[i] * MIN)): p, r = round((b[y] - b[y - 1]) * 100, 1), round((a[y] - a[y - 1]) * 100, 1); up += [r] if p == 0 and r >= 1 else []; dn += [-p] if r == 0 and p <= -1 else []
        assert np.isnan(psi[i]) if min(len(up), len(dn)) < 5 else abs(np.log(np.mean(up) / np.mean(dn)) - psi[i]) < 1e-9, (up, dn, psi[i])
    assert np.isfinite(psi).mean() > .2, np.isfinite(psi).mean()
    k = t < d[300] * MIN; e = lead(t[k], b[k], a[k]); j = np.searchsorted(d, e[0]); assert np.array_equal(e[1], x[j]) and np.allclose(e[2], c[j]) and np.allclose(e[3], psi[j], equal_nan=True) and e[0][-1] == d[300]                                       # ไม่เห็นอนาคต
    u = lead(t, 3000 - a, 3000 - b); assert np.array_equal(u[1], -x) and np.allclose(u[3], -psi, equal_nan=True)
    x = np.cumsum(.05 * np.random.default_rng(1).normal(size=3000)); x[1000:] += 3; w = np.full(3000, .3); w[995:1005] = 1.5; live, u = np.ones(3000, bool), np.full(3000, .3); e = back(1500 + x, w, live, u); f = back(1500 - x, w, live, u); assert e == [(1005, 1)] and f == [(1005, -1)], (e, f)      # แถว 208: ช่องและทิศ
    print("SELFTEST PASS", len(d))


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: selftest(); sys.exit()
    how, src, dst = sys.argv[1:]; R = {"burst": burst, "wide": wide}[how](src) if how != "lead" else list(zip(*(z.tolist() for z in lead(*read(src)))))
    with open(dst, "w", newline="") as h: csv.writer(h, lineterminator="\n").writerows([(r[0], r[1]) if how != "lead" else (r[0], r[1], *("" if v != v else f"{v:.5g}" for v in r[2:])) for r in R])
    print(how, os.path.basename(src), "แถว", len(R))
