"""r29 ผลของสูตรเดี่ยว: ทุกสัญญาณคิดทั้งฝั่งตามและฝั่งสวนพร้อม stop ของฝั่งนั้น แล้วเลือกทีละไม้ · ผลเป็นดอลลาร์ต่อ 0.01 lot ที่ PRICE
แบบไม้: "plain" ออกตามเวลา · "target" เป้าเป็นสัดส่วนของราคา · "trail" stop เลื่อน · "limit" คำสั่งรอ
stop ทริกเกอร์ด้วย spread ของรอบ $0.39 ทั้งสองรอบต้นทุน · usage: trades.py --selftest"""
import csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from market import CAP, DAY, K, PRICE, WAIT, Paths, distance, enter, half, times, vol
TOUCH = 1e-9


def slips(path=os.path.join(HERE, "slip.csv")):
    r = list(csv.reader(open(path))); return np.array([int(x) for x in r[0][1:]]), np.array([[float(x) for x in y] for y in r[1:]])[:, 1:].T / 1e4


class Desk:
    def __init__(self, t, P, sp, hours, slip=None):
        self.t, self.P, self.v = t, P, vol(P); m, self.blank, self.young = times(t, sp); self.hf = half(t, m, hours, .39); self.low = half(t, m, np.zeros(24), .28); self.path = Paths(t, P, self.hf); self.holds, self.tab = slip or slips(); self.cache = {}
        self.day = t // DAY; self.days = np.unique(self.day)

    def slide(self, i, hold):
        """ระยะทะลุ stop · เลขสุ่มผูกกับนาทีเข้า จึงได้ค่าเดิมทุกครั้ง · ระยะถือระหว่างตารางใช้ช่องที่ยาวกว่า"""
        k = np.minimum(np.searchsorted(self.holds, hold), len(self.holds) - 1); u = self.t[i] * 2654435761 % 2 ** 32 / 2 ** 32 * (self.tab.shape[1] - 1); a = u.astype(int); return self.tab[k, a] * (1 - u + a) + self.tab[k, a + 1] * (u - a)

    def like(self, i, d): """stop ที่กำหนดระยะเอง: เวลาถือที่ทำให้ stop ปกติอยู่ระยะเดียวกัน ใช้เลือกช่องของตารางระยะทะลุ"""; return (d / (K * self.v[i])) ** 2

    def open(self, dec, out, delay=0):
        """→ แท่งเข้า, แท่งออก, เหตุ (0 ใช้ได้ · 1 ไม่มีราคา · 2 หมดเวลาก่อนเข้า · 3 ไม่มีความผันผวน 24 ชม. · 4 ข้อมูลจบ)"""
        i, ok = enter(self.t, dec + delay); j = np.searchsorted(self.t, out); why = np.where(~ok, 1, np.where(j <= i, 2, np.where(~(self.v[i] > 0), 3, np.where(j >= len(self.t), 4, 0)))); return i, np.minimum(j, len(self.t) - 1), why

    def both(self, i, j, kind="plain", stop=True, target=None, dist=None, plan=None):
        """plan = นาทีถือตามแผนที่รู้ตอนเข้า (ใช้คิดระยะ stop และระยะทะลุ) · ผลของฝั่งซื้อและฝั่งขาย → {ฝั่ง: (ก่อนต้นทุน, หลัง $0.39, หลัง $0.28, แท่งออก, ชน stop)}"""
        hold = self.t[j] - self.t[i] if plan is None else plan; d = (distance(self.v[i], hold) if dist is None else dist) if stop else np.full(len(i), np.inf); s = self.slide(i, hold if dist is None else self.like(i, dist)); out = {}
        for side in (1, -1):
            if kind == "trail": g, x, st = self.trail(i, j, d, side, s)
            else:
                _, g, x, st = self.path.result(i, j, d, side, s)
                if target is not None: g, x, st = self.aim(i, j, d, target, side, g, x, st)
            e = PRICE; O = self.P[0]; c = self.path.hf[i] / O[i] * e + self.path.hf[x] / O[x] * e; out[side] = g, g - c, g - self.low[i] - self.low[x], x, st
        return out

    def aim(self, i, j, d, tp, side, g, x, st):
        """เป้ากำไร: ถึงก่อน stop · แท่งเดียวกัน = stop ก่อน · เปิดเกินเป้า = ได้ราคาเปิด"""
        O, hf = self.P[0], self.path.hf; e = O[i]; lv = e + side * tp * e; T = Paths.__new__(Paths); T.t = self.t; key = "aim"
        if key not in self.cache:                                                                                   # ฝั่งซื้อถึงเป้าเมื่อ bid สูงสุดถึง · ฝั่งขายเมื่อ ask ต่ำสุดถึง
            up, lo = [self.P[1] - hf], [self.P[2] + hf]
            for k in range(len(self.path.lo) - 1): h = 1 << k; a, b = lo[-1], up[-1]; lo.append(np.minimum(a, np.r_[a[h:], np.full(min(h, len(a)), np.inf)][:len(a)])); up.append(np.maximum(b, np.r_[b[h:], np.full(min(h, len(b)), -np.inf)][:len(b)]))
            self.cache[key] = lo, up
        T.lo, T.up = self.cache[key]; k = T.hit(i, np.where(st, x, j), lv + side * -TOUCH * e, -side); win = k < np.where(st, x, j); jump = win & (k > i) & (side * (O[k] - e) - hf[k] >= tp * e - TOUCH)
        gap = st & (x > i) & ~win & (side * (O[x] - e) - hf[x] >= tp * e - TOUCH)                                   # เปิดแท่งที่ชน stop เกินเป้าไปแล้ว = ได้เป้าก่อน
        got = np.where(jump | gap, side * (O[np.where(gap, x, k)] - e), tp * e + hf[k]); return np.where(win | gap, got / e * PRICE, g), np.where(win, k, x), np.where(win | gap, 2, st).astype(np.int8)          # 1 = stop · 2 = ถึงเป้า (รู้ว่าปิดเมื่อแท่งนั้นจบ)

    def trail(self, i, j, d, side, slip):
        """stop เลื่อนตามราคาดีสุดของแท่งที่จบแล้ว"""
        O, H, L = self.P[:3]; hf = self.path.hf; g, x, st = np.empty(len(i)), j.copy(), np.zeros(len(i), bool)
        for n, (a, b) in enumerate(zip(i.tolist(), j.tolist())):
            e = O[a]; lo, hi = (L[a:b], H[a:b]) if side > 0 else (H[a:b], L[a:b]); D = d[n] * e; run = np.maximum.accumulate(side * (hi - e)); ref = np.r_[0., np.maximum(run[:-1], 0.)]; D = D - ref; o = side * (O[a:b] - e) - hf[a:b]; k = np.flatnonzero((side * (lo - e) - hf[a:b] <= -D + TOUCH) | (o <= -D + TOUCH))
            if len(k): k = int(k[0]); st[n] = True; x[n] = a + k; mv = side * (O[a + k] - e) if k > 0 and o[k] <= -D[k] + TOUCH else -(D[k] - hf[a + k]) - slip[n] * e
            else: mv = side * (O[b] - e)
            g[n] = mv / e * PRICE
        return g, x, st

    def limit(self, dec, price, hold, last, cap, side):
        """คำสั่งรอฝั่งเดียว: ซื้อเมื่อ ask ถึงราคา ขายเมื่อ bid ถึงราคา ภายในนาที last → แท่งที่ได้ไม้ (−1 = ไม่ได้), ราคากลางตอนได้, แท่งออก, อยู่กลางแท่งไหม"""
        i, ok = enter(self.t, dec); b = np.searchsorted(self.t, np.minimum(last, cap - 1), "right"); at, px, mid = np.full(len(i), -1), np.zeros(len(i)), np.zeros(len(i), bool); hf = self.path.hf; O, H, L = self.P[:3]
        for w in range(int((b - i).max(initial=0))):
            q = np.flatnonzero((at < 0) & (i + w < b)); z = i[q] + w; o = side * (price[q] - O[z]) - hf[z] >= -TOUCH; m = side * (price[q] - (L[z] if side > 0 else H[z])) - hf[z] >= -TOUCH; k = o | m; at[q[k]] = z[k]; px[q[k]] = np.where(o, O[z], price[q] - side * hf[z])[k]; mid[q[k]] = ~o[k]
        got = at >= 0; out = np.where(got, np.searchsorted(self.t, np.minimum(self.t[np.maximum(at, 0)] + hold, cap)), 0); return at, px, out, mid

    def limited(self, at, px, out, mid, hold, side):
        """ผลของไม้ที่ได้จากคำสั่งรอ (แท่งที่ได้ไม้กลางแท่ง ชน stop ได้)"""
        n = len(at); d = distance(self.v[at], hold); hf = self.path.hf; O = self.P[0]; j = np.minimum(out, len(self.t) - 1); lv = px - side * d * px; k = self.path.hit(at, j, lv, side); st = k < j; x = np.where(st, k, j); gap = st & (k > at) & (side * (O[x] - lv) <= hf[x]); s = self.slide(at, np.full(n, hold))
        g = np.where(st & ~gap, -np.maximum(d * px - hf[x], 0) - s * px, side * (O[x] - px)) / px * PRICE; return g, g - (hf[at] / O[at] + hf[x] / O[x]) * PRICE, g - self.low[at] - self.low[x], x, st

    def early(self, i, j, plan, gap, hi, lo, stop=True, whole=False):
        """เข้ากลางแท่ง i ที่ราคาเปิด × (1 + gap) · hi lo = สูงสุดต่ำสุดหลังเข้าถึงสิ้นนาที เทียบราคาเข้า ใช้ตรวจ stop ของแท่งนั้น · ออกราคาเปิดแท่ง j · whole = โค้ดผิดโดยตั้งใจ (ตรวจทั้งแท่ง)"""
        O, hf = self.P[0], self.path.hf; e = O[i] * (1 + gap); d = distance(self.v[i], plan) if stop else np.full(len(i), np.inf); s = self.slide(i, plan); out = {}
        for side in (1, -1):
            lv = e - side * d * e; worst = (self.P[2] if side > 0 else self.P[1])[i] if whole else e * (1 + (lo if side > 0 else hi)); now = side * (worst - lv) <= hf[i]; k = np.where(now, i, self.path.hit(i + 1, j, lv, side)); st = k < j; x = np.where(st, k, j); jump = st & ~now & (side * (O[x] - lv) <= hf[x]); mv = side * (O[x] - e)
            if stop: mv = np.where(st & ~jump, -np.maximum(d * e - hf[x], 0.) - s * e, mv)
            g = mv / e * PRICE; out[side] = g, g - (hf[i] / O[i] + hf[x] / O[x]) * PRICE, g - self.low[i] - self.low[x], x, st
        return out, d


def one(i, x, st):
    """ทีละไม้ · i = แท่งแรกหลังตัดสินใจ (คำสั่งรอ = แท่งที่วางคำสั่ง ไม่ใช่แท่งที่ได้ไม้) · ไม้ใหม่เข้าที่แท่งเดียวกับที่ไม้เดิมออกตามเวลาได้ · ออกเพราะ stop หรือเป้า ไม้ใหม่เข้าได้แท่งถัดไป → เลขแถวที่เข้า"""
    nxt = np.searchsorted(i, x + (np.asarray(st) > 0)).tolist(); k, out, n = 0, [], len(i)
    while k < n: out.append(k); k = max(nxt[k], k + 1)
    return np.array(out, int)


def tally(desk, i, g, net, low, k):
    """→ จำนวนไม้, จำนวนวันที่มีไม้, เฉลี่ยต่อไม้ (ก่อนต้นทุน, $0.39, $0.28), ความคลาดของค่าเฉลี่ยจากผลรวมรายวัน, SD ต่อไม้"""
    if not len(k): return dict(n=0, days=0, gross=np.nan, net=np.nan, low=np.nan, se=np.nan, sd=np.nan)
    x = g[k]; m = x.mean(); u, f = np.unique(desk.day[i[k]], return_inverse=True); s = np.bincount(f, x - m); c = len(u); return dict(n=len(k), days=c, gross=m, net=net[k].mean(), low=low[k].mean(), se=float(np.sqrt((s * s).sum() * c / max(c - 1, 1))) / len(k) if c >= 30 else np.nan, sd=x.std())


def selftest():
    from core import Book
    same = n = 0; kinds = {}
    for seed in range(6):
        g = np.random.default_rng(seed); N = 6000; t = np.sort(g.choice(int(N * 1.06), N, replace=False)) + 20000 * DAY; r = g.standard_t(3, N) * 2e-4 + (g.random(N) < .01) * g.normal(0, 3e-3, N); c = 1500 * np.exp(np.cumsum(r)); o = np.r_[1500., c[:-1]] * np.exp(g.normal(0, 1e-4, N) + (g.random(N) < .02) * g.normal(0, 3e-3, N)); w = np.abs(g.normal(0, 3e-4, (2, N))); P = np.stack([o, np.maximum(o, c) * (1 + w[0]), np.minimum(o, c) * (1 - w[1]), c]); sp = .3 * (1 + (g.random(N) < .05) * g.exponential(4, N))
        D = Desk(t, P, sp, np.full(24, .36)); dec = np.sort(g.choice(t[1500:-900], 200, replace=False)) + 1; hold = g.choice([3, 15, 60, 240, 500], 200); i, j, why = D.open(dec, dec + hold); q = why == 0; i, j, dec, hold = i[q], j[q], dec[q], hold[q]; H = t[j] - t[i]; dist = distance(D.v[i], H); slip = D.slide(i, H); tp = .5 * dist
        ways = {"plain": D.both(i, j), "target": D.both(i, j, target=tp), "trail": D.both(i, j, kind="trail")}
        for name, R in ways.items():
            for s in (1, -1):
                for a in range(len(i)):
                    e = P[0][i[a]]; k = {} if name == "plain" else {"target": tp[a] * e} if name == "target" else {"trail": True}; b = Book(slip=slip[a] * e); b.pend = (t[i[a]] - 1, s, dist[a] * e, t[j[a]], k); z = i[a]
                    while not b.done: b.step((t[z], *P[:3, z], D.path.hf[z])); z += 1
                    d = b.done[0]; ok = abs(d[3] / e * PRICE - R[s][0][a]) < 1e-6 and d[1] == t[R[s][3][a]]; n += 1; same += ok; kinds[name, d[4]] = kinds.get((name, d[4]), 0) + 1; assert ok, (seed, name, s, a, d, R[s][0][a] * e / PRICE, t[R[s][3][a]])
        for s in (1, -1):
            price = P[3][i - 1] * (1 - s * 3e-4); at, px, out, mid = D.limit(dec, price, 60, dec + 14, dec + 400, s); q = at >= 0; R = D.limited(at[q], px[q], out[q], mid[q], 60, s); y = iter(range(int(q.sum())))
            for a in range(len(i)):
                e = P[0][i[a]]; b = Book(); b.pend = (dec[a] - 1, s, 0., dec[a] + 400, {"limit": price[a], "until": dec[a] + 14, "hold": 60}); z = int(np.searchsorted(t, dec[a]))
                if q[a]: b.pend = (dec[a] - 1, s, distance(D.v[at[a]], 60) * px[a], dec[a] + 400, b.pend[4]); b.slip = float(D.slide(at[a:a + 1], np.array([60]))[0]) * px[a]
                while not b.done and not b.miss: b.step((t[z], *P[:3, z], D.path.hf[z])); z += 1
                assert bool(b.done) == bool(q[a]), (seed, a, b.done, b.miss, at[a]); n += 1; same += 1
                if b.done: u = next(y); d = b.done[0]; assert abs(d[3] / px[a] * PRICE - R[0][u]) < 1e-6 and d[1] == t[R[3][u]], (seed, s, a, d, R[0][u] * px[a] / PRICE, t[R[3][u]]); kinds["limit", d[4]] = kinds.get(("limit", d[4]), 0) + 1
                else: kinds["limit", b.miss[0][1]] = kinds.get(("limit", b.miss[0][1]), 0) + 1
        R = ways["plain"][1]; k = one(i, R[3], R[4]); free = -1; want = []
        for a in range(len(i)):
            if i[a] >= free: want.append(a); free = R[3][a] + R[4][a]
        assert k.tolist() == want
    print("SELFTEST PASS ไม้", n, "ตรงกัน", same); print(kinds)


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]: selftest()
