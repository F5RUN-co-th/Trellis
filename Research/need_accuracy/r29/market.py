"""r29 ราคา ต้นทุนรายนาที stop และผลของไม้ (แบบทั้งชุด ตรงกับ core.Book ที่ทำทีละแท่ง) · ราคากลาง · ผลเป็นดอลลาร์ต่อ 0.01 lot ที่ PRICE
usage: market.py --selftest"""
import csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); DAY, PRICE, K, CAP, WAIT = 1440, float(os.environ.get("R29_PRICE", 4132.477)), 2., 15., 5   # K CAP จาก IN-1 · PRICE = ราคาทองวันที่ 7 ก.ค. 2026 ใช้ตัดสินค่าเดียว · R29_PRICE ใช้รายงานที่ราคา ±25% เท่านั้น


def load(folder, years=range(2011, 2021)):
    """→ นาที server, ราคากลาง (4 × n), tick, spread ดอลลาร์ · ไฟล์เป็น bid → กลาง = bid + ครึ่ง spread ของนาทีนั้น"""
    t, X = [], []; assert max(years) < 2021, "ห้ามเปิดปี 2021 ขึ้นไป"
    for y in years:
        day = {}
        with open(os.path.join(folder, f"XAUUSD_M1_{y}.csv"), newline="") as h:
            for r in csv.reader(h, delimiter="\t"):
                if not r or not r[0][:4].isdigit(): continue
                assert r[0][:4] == str(y), r
                if r[0] not in day: day[r[0]] = int(np.datetime64(r[0].replace(".", "-"), "D").astype(int)) * DAY
                t.append(day[r[0]] + int(r[1][:2]) * 60 + int(r[1][3:5])); X.append([float(r[k]) for k in (2, 3, 4, 5, 6, 8)])
    t, X = np.array(t), np.array(X).T; assert (np.diff(t) > 0).all() and (X[1] >= X[2]).all(); sp = X[5] / 100; return t, X[:4] + sp / 2, X[4], sp


def times(t, sp, back=20, age=40):
    """เท่าของ spread: นาทีนี้ ÷ ค่ากลางของนาฬิกาเดียวกัน back วันก่อน ไม่ต่ำกว่า 1 · spread ว่างหรือศูนย์ใช้แท่งก่อนหน้า → (เท่า, จำนวนที่ใช้แท่งก่อน, จำนวนที่ยังไม่มีค่ากลาง = 1)"""
    ok = np.isfinite(sp) & (sp > 0); i = np.maximum.accumulate(np.where(ok, np.arange(len(sp)), 0)); s = sp[i]; m = t % DAY; k = np.lexsort((t, m)); x, g, u = s[k], m[k], t[k]; out = np.full(len(t), np.nan)
    w = np.lib.stride_tricks.sliding_window_view(x, back)[:-1]; j = np.arange(back, len(x)); q = (g[j - back] == g[j]) & (u[j] - u[j - back] <= age * DAY)
    med = np.concatenate([np.median(w[a:a + 200000], 1) for a in range(0, len(w), 200000)]); out[k[j[q]]] = x[j[q]] / med[q]; none = ~np.isfinite(out); return np.maximum(np.where(none, 1., out), 1.), int((~ok).sum()), int(none.sum())


def half(t, mult, hours, least):
    """ครึ่งต้นทุนของแต่ละนาที (ดอลลาร์ที่ PRICE)"""
    return np.maximum(np.asarray(hours)[t // 60 % 24], least) / 2 * mult


def bridge(o, c, sd, seed):
    """ราคาจำลอง: สูงสุดต่ำสุดของแท่งที่เดินสุ่มต่อเนื่องจาก o ถึง c (หน่วย log, ความแกว่งของแท่ง sd) · แท่งที่แคบกว่านี้ทำให้เป้ากำไรเสียเปรียบทั้งที่ราคาไม่มีทิศ"""
    r = np.random.default_rng([int(seed), 88]); w = np.sqrt((c - o) ** 2 - 2 * sd ** 2 * np.log(1 - r.random((2, len(c))))); return (o + c + w[0]) / 2, (o + c - w[1]) / 2


def vol(P, n=DAY):
    """ความผันผวนต่อนาที จาก n แท่งที่ปิดก่อนแท่งนี้"""
    r = np.r_[0., np.diff(np.log(P[3]))]; s = np.cumsum(np.r_[0., r * r]); i = np.arange(len(r)); v = np.full(len(r), np.nan); k = i > n; v[k] = np.sqrt((s[i[k]] - s[i[k] - n]) / n); return v


def enter(t, dec):
    """แท่งแรกตั้งแต่นาทีตัดสินใจ → (เลขแท่ง, เข้าได้ไหม) · รอเกิน WAIT นาที = ไม่มีราคา"""
    i = np.searchsorted(t, dec); ok = i < len(t); i = np.minimum(i, len(t) - 1); return i, ok & (t[i] - dec <= WAIT)


class Paths:
    """หาแท่งแรกที่ชน stop เร็วๆ จากตารางค่าสุดขั้วยาว 2^k แท่ง"""
    def __init__(self, t, P, hf, levels=12):
        self.t, self.P, self.hf = t, P, hf * P[0] / PRICE; lo, up = P[2] - self.hf, P[1] + self.hf; self.lo, self.up = [lo], [up]
        for k in range(levels - 1):
            h = 1 << k; a, b = self.lo[-1], self.up[-1]; self.lo.append(np.minimum(a, np.r_[a[h:], np.full(min(h, len(a)), np.inf)][:len(a)])); self.up.append(np.maximum(b, np.r_[b[h:], np.full(min(h, len(b)), -np.inf)][:len(b)]))

    def hit(self, i, j, level, side):
        """แท่งแรกใน [i, j) ที่ bid ต่ำสุด <= level (ซื้อ) หรือ ask สูงสุด >= level (ขาย) · ไม่มี = j"""
        i = i.copy(); T = self.lo if side > 0 else self.up; bad = (lambda x: x <= level) if side > 0 else (lambda x: x >= level); live = i < j
        for k in range(len(T) - 1, -1, -1):                                                                  # กระโดดช่วงที่ไม่ชน จากยาวไปสั้น · ช่วงยาวสุดกระโดดซ้ำได้
            h = 1 << k
            while True:
                go = live & (i + h <= j) & ~bad(T[k][np.minimum(i, len(self.t) - 1)])
                if not go.any(): break
                i = i + h * go; live = i < j
                if k < len(T) - 1: break
        return i

    def result(self, i, j, dist, side, slip=0.):
        """เข้าราคาเปิดแท่ง i ออกราคาเปิดแท่ง j · dist = ระยะ stop เป็นสัดส่วนของราคาเข้า (inf = ไม่มี) · slip = สัดส่วน → (กำไรหลังต้นทุน, กำไรก่อนต้นทุน, แท่งที่ออก, ชน stop ไหม)"""
        i, j = np.asarray(i), np.asarray(j); assert (j > i).all() and (j < len(self.t)).all(); O = self.P[0]; e = O[i]; d = dist * e; lv = e - side * d; k = self.hit(i, j, lv, side); st = k < j; x = np.where(st, k, j)
        gap = st & (k > i) & (side * (O[x] - lv) <= self.hf[x]); mv = side * (O[x] - e); mv = np.where(st & ~gap, -np.maximum(d - self.hf[x], 0.) - slip * e, mv) if np.isfinite(d).any() else mv
        g = mv / e * PRICE; return g - (self.hf[i] / O[i] + self.hf[x] / O[x]) * PRICE, g, x, st


def distance(v, hold): return np.minimum(K * v * np.sqrt(hold), CAP / PRICE)


def selftest():
    """เทียบกับ core.Book ทีละแท่ง · ข้อมูลสุ่มมีนาทีหาย กระโดด และ spread กว้าง"""
    sys.path.insert(0, HERE); from core import Book
    n = same = stops = gaps = 0
    for seed in range(6):
        g = np.random.default_rng(seed); N = 4000; t = np.sort(g.choice(int(N * 1.08), N, replace=False)) + 20000 * DAY; r = g.standard_t(3, N) * 2e-4 + (g.random(N) < .01) * g.normal(0, 3e-3, N); c = 1500 * np.exp(np.cumsum(r)); o = np.r_[1500., c[:-1]] * np.exp(g.normal(0, 1e-4, N) + (g.random(N) < .02) * g.normal(0, 3e-3, N))
        w = np.abs(g.normal(0, 3e-4, (2, N))); P = np.stack([o, np.maximum(o, c) * (1 + w[0]), np.minimum(o, c) * (1 - w[1]), c]); hf = .2 * (1 + (g.random(N) < .05) * g.exponential(4, N))
        i = np.sort(g.choice(N - 700, 150, replace=False)); hold = g.choice([3, 15, 60, 240, 500], len(i)); j = np.searchsorted(t, t[i] + hold); M = Paths(t, P, hf, 12 if seed % 2 else 6); d = g.uniform(5e-4, 4e-3, len(i))
        for s in (1, -1):
            net, raw, x, st = M.result(i, j, d, s, 1e-4)
            for q in range(len(i)):
                a = i[q]; e = P[0][a]; b = Book(slip=1e-4 * e); b.pend = (t[a] - 1, s, d[q] * e, t[a] + hold[q], {}); k = a
                while not b.done: b.step((t[k], *P[:3, k], hf[k] * P[0][k] / PRICE)); k += 1
                z = b.done[0]; n += 1; same += abs(z[3] / e * PRICE - raw[q]) < 1e-6 and z[1] == t[x[q]]; stops += z[4] == "stop"; gaps += z[4] == "ราคาเปิดข้าม stop"
    assert same == n and stops > 100 and gaps > 20, (n, same, stops, gaps)
    t = np.concatenate([np.arange(60) + k * DAY for k in range(30)]); sp = np.full(len(t), .3); sp[25 * 60 + 5] = 1.2; sp[26 * 60 + 5] = 0; m, a, b = times(t, sp); assert abs(m[25 * 60 + 5] - 4) < 1e-9 and m[26 * 60 + 6] == 1 and a == 1 and b == 20 * 60
    q = sp.copy(); q[27 * 60:] *= 9; assert (times(t, q)[0][:27 * 60] == m[:27 * 60]).all(), "ใช้ spread อนาคต"; print(f"SELFTEST PASS ไม้ {n} ตรงกันทั้งหมด · ชน stop {stops} · เปิดข้าม stop {gaps}")


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]: selftest()
