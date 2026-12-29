"""r29 แถว 283, 295, 301: วิธีออกใดทำให้ทุน $100 รอดได้ด้วยสัญญาณที่อ่อนกว่า · แผน r29_math.md หัวข้อ 4
แรงดึงของไม้ = k × ความผันผวนต่อนาทีตอนเข้า × F(นาทีหลังเข้า) บวกลงบน log ราคา ตามทิศของไม้ · หา k น้อยสุดที่เฉลี่ย exp(-theta × กำไรสุทธิ) = 1 (ล้างไม่เกิน 2%)
วิธี: (เป้า, stop) ดอลลาร์ · ("var", B) ความแกว่งสะสมหลังเข้า · ("time", นาทีต่อไม้) · usage: force.py --selftest"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from market import DAY, PRICE, distance, vol
from trades import TOUCH, Desk
from sig_bars import Cap
THETA, MOST, SHAPES, BARRIER, BUDGET = np.log(50) / 100, 240, (np.inf, 15., 60.), ((4.5, 4.5), (3., 9.), (9., 3.), (2., 8.)), 4.3
F = lambda x, half: x if np.isinf(half) else half / np.log(2) * (1 - .5 ** (x / half))


def walk(desk, i, j, side, v, k=0., half=np.inf, dist=None, target=None, B=None, slip=0., early=0, chunk=4000):
    """เดินทีละไม้บนราคาของตัวเอง → (กำไรก่อนต้นทุน, สุทธิ $0.39, สุทธิ $0.28, แท่งออก) · ลำดับเหตุในแท่งเหมือน trades.Desk · early = โค้ดผิดโดยตั้งใจ"""
    n = len(i); out = [np.empty(n), np.empty(n), np.empty(n), np.empty(n, int)]; O_, H_, L_, C_ = desk.P; hf_ = desk.path.hf; slip = np.broadcast_to(slip, n); dist = np.full(n, np.inf) if dist is None else np.broadcast_to(dist, n); target = None if target is None else np.broadcast_to(target, n); B = None if B is None else np.broadcast_to(B, n)
    for a in range(0, n, chunk):
        s = slice(a, min(a + chunk, n)); I, J, S, V = i[s], j[s], side[s], v[s]; w = int((J - I).max()) + 1; X = I[:, None] + np.arange(w); live = X <= J[:, None]; X = np.minimum(X, len(desk.t) - 1); row = np.arange(len(I))
        age = (desk.t[X] - desk.t[I][:, None] + early).astype(float); d0, d1 = (np.exp((S * k * V)[:, None] * F(x, half)) for x in (age, age + 1)); O, H, L, C = O_[X] * d0, H_[X] * d1, L_[X] * d1, C_[X] * d1; h = hf_[X]; e = O[:, 0]; end = J - I
        if B is not None:
            q = np.log(C); r = np.diff(np.c_[np.log(e), q], axis=1); z = np.cumsum(r * r, 1) >= B[s][:, None]; m = np.where(z.any(1), z.argmax(1) + 1, w); end = np.minimum(end, m)
        up = S > 0; d = dist[s] * e; lv = e - S * d; low = np.where(up[:, None], L - h, -(H + h)); bad = (low <= (S * lv)[:, None]) & (np.arange(w) < end[:, None]); st = bad.any(1); x = np.where(st, bad.argmax(1), end); o = O[row, x]; hx = h[row, x]
        gap = st & (x > 0) & (S * (o - lv) <= hx); g = np.where(st & ~gap, -np.maximum(np.where(st, d, 0.) - hx, 0.) - slip[s] * e, S * (o - e))
        if target is not None:
            tp = target[s] * e; best = np.where(up[:, None], H - h, -(L + h)); hit = (best >= (S * (e + S * tp))[:, None] - TOUCH * e[:, None]) & (np.arange(w) < x[:, None]); win = hit.any(1); y = np.where(win, hit.argmax(1), 0); oy = O[row, y]; hy = h[row, y]
            jump = win & (y > 0) & (S * (oy - e) - hy >= tp - TOUCH); late = st & (x > 0) & ~win & (S * (o - e) - hx >= tp - TOUCH); g = np.where(jump, S * (oy - e), np.where(late, S * (o - e), np.where(win, tp + hy, g))); x = np.where(win, y, x)
        assert live[row, x].all(); b = I + x; g = g / e * PRICE; out[0][s] = g; out[1][s] = g - (hf_[I] / O_[I] + hf_[b] / O_[b]) * PRICE; out[2][s] = g - desk.low[I] - desk.low[b]; out[3][s] = b
    return out


def least(f, top=.6, steps=30, tol=1e-4):
    """k น้อยสุดที่ f(k) <= 1 · f ลดลงตาม k · ไม่พบใน top = inf"""
    a, b = 0., top; fa, fb = f(a) - 1, f(b) - 1
    if fa <= 0: return 0.
    if fb > 0: return np.inf
    for n in range(steps):
        c = b - fb * (b - a) / (fb - fa) if n % 3 < 2 else (a + b) / 2; c = min(max(c, a + .02 * (b - a)), b - .02 * (b - a)); fc = f(c) - 1
        if fc > 0: a, fa = c, fc
        else: b, fb = c, fc
        if b - a < tol: break
    return b


class Bench:
    """จุดเข้าทุก 15 นาที ทั้งซื้อและขาย · ปีก่อนหน้าใช้ตั้งค่า B และเวลาถือของตัวเทียบ"""
    def __init__(self, desk, every=15, years=range(2012, 2021), year=None, cap=None):
        self.k, self.t = desk, desk.t; cap = cap or Cap(desk.t); q = np.arange((desk.t[0] // every + 1) * every, desk.t[-1] - MOST, every); q = q[cap.open(q)]; i, _, why = desk.open(q, q + MOST); keep = (why == 0) & (desk.t[np.minimum(i, len(desk.t) - 1)] == q); self.i = i[keep]; self.q = q[keep]; self.end = np.minimum(self.q + MOST, cap.next(self.q)); keep = self.end > self.q; self.i, self.q, self.end = self.i[keep], self.q[keep], self.end[keep]
        self.yr = (year or (lambda q: q.astype("M8[m]").astype("M8[Y]").astype(int) + 1970))(self.q); self.v = desk.v[self.i]; r = np.log(desk.P[3]); c = np.cumsum(np.r_[0., np.diff(r) ** 2]); self.f60 = np.sqrt(np.maximum(c[self.i - 1] - c[np.maximum(self.i - 61, 0)], 0) / 60); self.c, self.years = c, list(years)

    def bar(self, out): return np.maximum(np.searchsorted(self.t, np.minimum(out, self.end)), self.i + 1)

    def plan(self, way, y):
        """→ ตัวเลือกของ walk และนาทีถือตามแผน ของไม้ปี y · ค่าที่เรียนมาจากปี y-1"""
        s = self.yr == y; n = s.sum()
        if way[0] == "box": return dict(target=way[1] / PRICE, dist=way[2] / PRICE), np.full(n, MOST)
        if way[0] == "var": b, h = self.budget(way[1], y - 1), self.mean(way, y - 1); return dict(B=b), np.full(n, h)
        if way[0] == "cash": h = np.clip(np.round((BUDGET / PRICE) ** 2 / np.maximum(self.v[s] * self.f60[s], 1e-12)), 2, MOST); return {}, h
        if way[0] == "time": return {}, np.full(n, max(1, round(self.mean(way[1], y - 1))))

    def budget(self, hold, y): p = self.yr == y; i = self.i[p]; j = np.minimum(self.bar(self.q + hold)[p], len(self.t) - 1); return float(np.median(self.c[j - 1] - self.c[i - 1]))

    def mean(self, way, y):
        """นาทีถือเฉลี่ยจริงของวิธีในปี y ไม่มีแรงดึง"""
        key = way, y; self.memo = getattr(self, "memo", {})
        if key not in self.memo:
            if way[0] == "var": self.memo[key] = self.held(way, y, dict(B=self.budget(way[1], y)), np.full((self.yr == y).sum(), way[1]))
            else: self.memo[key] = self.held(way, y, *self.plan(way, y))
        return self.memo[key]

    def trade(self, way, y, opt, plan, k=0., half=np.inf):
        s = self.yr == y; i, v = self.i[s], self.v[s]; timed = way[0] in ("time", "cash"); j = np.maximum(np.searchsorted(self.t, np.minimum(self.q[s] + (plan if timed else MOST), self.end[s])), i + 1); ok = j < len(self.t); i, v, j, plan = i[ok], v[ok], j[ok], plan[ok]
        opt = {a: b for a, b in opt.items()}; slip = self.k.slide(i, self.k.like(i, opt["dist"]) if "dist" in opt else plan); opt.setdefault("dist", distance(v, plan)); two = [walk(self.k, i, j, np.full(len(i), side), v, k, half, slip=slip, **opt) for side in (1, -1)]; return i, [np.concatenate(z) for z in zip(*two)]

    def held(self, way, y, opt, plan): i, r = self.trade(way, y, opt, plan); return float((self.t[r[3]] - self.t[np.r_[i, i]]).mean())

    def need(self, way, y, half, cost=1):
        opt, plan = self.plan(way, y); last = {}
        def f(k): last[k] = r = self.trade(way, y, opt, plan, k, half)[1]; return np.exp(np.minimum(-THETA * r[cost], 50)).mean()
        k = least(f); g = last[k][0] if k in last else np.array([np.nan]); return k, float(g.mean()), float(g.std())


WAYS = [("box", *b) for b in BARRIER] + [("var", 15), ("var", 60), ("cash",)]


def answer(K, R):
    """K, R = {(รูปแรง, ปี): k} ของวิธีและตัวเทียบ → (คำตอบ, ลดรวมต่อรูป)"""
    shapes = sorted({s for s, _ in K}); cut = {s: 1 - sum(K[a] for a in K if a[0] == s) / sum(R[a] for a in K if a[0] == s) for s in shapes}; every = all(K[a] < R[a] for a in K)
    return ("ใช่" if every and min(cut.values()) >= .05 else "ไม่" if max(cut.values()) <= 0 else "ขึ้นกับรูปแรงหรือปี"), cut


def study(b, ways=WAYS, shapes=SHAPES, cost=1, say=print):
    out = {}
    for w in ways:
        K, R = {}, {}
        for s in shapes:
            for y in b.years[1:]: a, c = b.need(w, y, s, cost), b.need(("time", w), y, s, cost); K[s, y], R[s, y] = a[0], c[0]; say(f"{w} แรงหายครึ่ง {s} ปี {y}: k {a[0]:.4f} แรง {a[1] / a[2]:.3f} · เทียบ {c[0]:.4f} แรง {c[1] / c[2]:.3f} ถือ {b.mean(w, y - 1):.0f} นาที", flush=True)
        out[w] = answer(K, R); say(w, out[w], flush=True)
    return out


def gauss(seed, n, v, cost=.39, fat=None):
    """ราคาสุ่มปกติทุกนาที สูงต่ำสุ่มตามการเดินระหว่างนาที (bridge) · ต้นทุนคงที่ ไม่มีระยะทะลุ"""
    g = np.random.default_rng([seed, 41]); r = g.normal(0, v, n); c = np.cumsum(r) + np.log(1500); o = np.r_[np.log(1500), c[:-1]]; u = -2 * v * v * np.log(g.random((2, n))); a, b = (o + c + np.sqrt((c - o) ** 2 + u[0])) / 2, (o + c - np.sqrt((c - o) ** 2 + u[1])) / 2
    hours = np.full(24, cost); return Desk(np.arange(n) + 20000 * DAY, np.exp(np.stack([o, a, b, c])), np.full(n, .3), hours, (np.array([MOST]), np.zeros((1, 11))))


class Open:
    """ตลาดไม่ปิด (ใช้เฉพาะการทดสอบ)"""
    def open(self, q): return np.ones(len(q), bool)
    def next(self, q): return q + 10 ** 7


def selftest():
    from run29 import path
    n = 60000; g = np.random.default_rng(4); t = np.sort(g.choice(int(n * 1.05), n, replace=False)) + 20000 * DAY; P = path(n, 3); P = P * np.exp(np.cumsum((g.random(n) < .002) * g.normal(0, 2e-3, n))); D = Desk(t, P, .3 * (1 + (g.random(n) < .02) * 5), np.full(24, .39)); same = tot = stops = wins = 0
    for tp in (None, 1e-3):
        for hold in (3, 15, 60, 240):
            i, j, why = D.open(t[1500:-300:7], t[1500:-300:7] + hold); i, j = i[why == 0], j[why == 0]; d = distance(D.v[i], hold); s = D.slide(i, hold if tp is None else D.like(i, 2e-3)); two = D.both(i, j, target=tp, plan=hold, dist=None if tp is None else np.full(len(i), 2e-3))
            for side in (1, -1): r = walk(D, i, j, np.full(len(i), side), D.v[i], dist=d if tp is None else 2e-3, target=tp, slip=s); z = two[side]; same += ((abs(r[0] - z[0]) < 1e-6) & (abs(r[1] - z[1]) < 1e-6) & (abs(r[2] - z[2]) < 1e-6) & (r[3] == z[3])).sum(); tot += len(i); stops += (z[4] == 1).sum(); wins += (z[4] == 2).sum()
    print(f"ไม่มีแรงดึง: ตรง trades.py {same} จาก {tot} ไม้ · ชน stop {stops} · ถึงเป้า {wins}", flush=True); fail = [] if same == tot and stops > 500 and wins > 500 else ["ไม่ตรง trades.py"]
    Z = Desk(np.arange(5000) + 20000 * DAY, np.full((4, 5000), 1500.), np.full(5000, .3), np.full(24, .39)); i = np.arange(1500, 2500); v = np.full(len(i), 3e-4); wrong = 0
    for half in SHAPES:
        for hold in (1, 15, 60, 240):
            for side in (1, -1):
                w = side * (np.exp(side * .1 * 3e-4 * F(float(hold), half)) - 1) * PRICE; f = lambda e: walk(Z, i, i + hold, np.full(len(i), side), v, .1, half, early=e)[0]; fail += [] if np.allclose(f(0), w, atol=1e-9) else [("ราคานิ่ง", half, hold)]; wrong += not np.allclose(f(1) , w, rtol=1e-3, atol=1e-9)
    print("ราคานิ่ง: กำไรตรงสูตรทุกเวลาถือและสามรูปแรง", not any("ราคานิ่ง" in str(x) for x in fail), "· โค้ดผิดโดยตั้งใจ (แรงดึงเริ่มก่อนหนึ่งนาที) ถูกจับ", wrong, "จาก 24 กรณี", flush=True); fail += ["จับโค้ดผิดไม่ได้"] * (wrong < 6)
    cash = .45; v = cash / PRICE; N = 700000; D = gauss(1, N, v); i = np.arange(1500, N - 6000, 23); s = np.r_[np.ones(len(i), int), -np.ones(len(i), int)]; I = np.r_[i, i]; span = 2500
    for (tp, st), want in zip(BARRIER, (.174, .170, .183, .169)):
        last = {}
        def f(k): last[k] = walk(D, I, I + span, s, np.full(len(I), v), k, dist=st / PRICE, target=tp / PRICE, chunk=2000); return np.exp(-THETA * last[k][1]).mean()
        k = least(f, .3, tol=5e-4); m = k / (v * PRICE); got = np.sqrt(m * last[k][0].mean()); print(f"เป้า {tp} stop {st}: แรง {got:.4f} · สูตรเดิม {want}", flush=True); fail += [] if abs(got - want) <= .01 else [("รูปเป้า", tp, st)]
    yes = 0
    for seed in range(20):
        D = gauss(50 + seed, 9 * 12000, v); b = Bench(D, 60, range(9), lambda q: (q - 20000 * DAY) // 12000, Open()); out = study(b, [("var", 60), ("cash",)], (np.inf, 15.), say=lambda *a, **k: None); yes += sum(x[0] == "ใช่" for x in out.values())
        if seed == 0: print("ตัวอย่างความผันผวนคงที่", out, flush=True)
    print(f"ความผันผวนคงที่: ตอบ \"ใช่\" {yes} จาก 40 คำตอบ · ต้องเป็น 0"); fail += ["ใช่ปลอม"] * (yes > 0); print("SELFTEST", "FAIL " + str(fail) if fail else "PASS"); return not fail


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]: sys.exit(0 if selftest() else 1)
