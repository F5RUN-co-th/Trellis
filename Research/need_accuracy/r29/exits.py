"""r29 แถว 283 295 301 333: เปลี่ยนวิธีออกหรือวิธีคัดแล้วได้เงินเพิ่มไหม · แผน r29_math.md หัวข้อ 5 · ดอลลาร์ต่อ 0.01 lot
ไม้ชุดเดิมทีละไม้ เทียบวิธีออกใหม่กับ "ออกตามเวลา" ที่ถือจริงเฉลี่ยเท่ากัน (จับคู่ในกลุ่มเวลาถือเดิมและปีเดียวกัน) · น้ำหนักเท่ากันต่อแถวสมุด · ความคลาดจากผลรวมรายวัน
usage: exits.py --selftest <var|box|flip|flat|const|rows|scale> <เริ่ม> <จบ>"""
import os, sys
import numpy as np
from scipy.optimize import brentq
from scipy.stats import nct, t as T
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from habit import CLAIMS, SHARE
from market import DAY, PRICE, bridge
from trades import Desk
MOST, BUDGET, BOXES = 240, 4.3, ((4.5, 4.5), (3., 9.), (9., 3.), (2., 8.)); WAYS = [("box", *b) for b in BOXES] + [("var",), ("cash",)]


class Exits:
    def __init__(self, desk, cap): self.k, self.cap, self.t = desk, cap, desk.t; r = np.log(desk.P[3]); self.c = np.cumsum(np.r_[0., np.diff(r) ** 2]); self.first = (r - np.log(desk.P[0])) ** 2; i = np.arange(len(r)); self.f60 = np.sqrt((self.c - self.c[np.maximum(i - 60, 0)]) / 60)
    def bar(self, q, h, i): return np.minimum(np.maximum(np.searchsorted(self.t, np.minimum(q + np.minimum(h, MOST), self.cap.next(q))), i + 1), len(self.t) - 1)
    def budget(self, i, hold): j = np.minimum(i + hold - 1, len(self.t) - 1); return float(np.median(self.c[j] - self.c[i] + self.first[i]))                     # ความแกว่งสะสมกลางของการถือ hold นาที
    def go(self, i, j, side, plan, **o): z = self.k.both(i, j, plan=np.asarray(plan), **o); up = side > 0; return tuple(np.where(up, a, b) for a, b in zip(z[1], z[-1]))      # ก่อนต้นทุน, $0.39, $0.28, แท่งออก, เหตุ
    def way(self, w, q, i, side, B=None, plan=None, flip=None):
        """วิธีออกใหม่ · B = ความแกว่งสะสมที่ให้ออก และ plan = นาทีถือคาด (จากปีก่อนหน้า) · flip = นาทีที่คะแนนกลับทิศ"""
        far = self.bar(q, np.full(len(q), MOST), i)
        if w[0] == "box": n = len(i); return self.go(i, far, side, np.full(n, MOST), target=np.full(n, w[1] / PRICE), dist=np.full(n, w[2] / PRICE))
        if w[0] == "var": j = np.searchsorted(self.c, self.c[i] - self.first[i] + B) + 1; return self.go(i, np.clip(j, i + 1, far), side, np.full(len(i), plan))
        if w[0] == "cash": h = np.clip(np.round((BUDGET / PRICE) ** 2 / np.maximum(self.k.v[i] * self.f60[i - 1], 1e-12)), 2, MOST); return self.go(i, self.bar(q, h, i), side, h)
        return self.go(i, self.bar(q, flip - q, i), side, np.full(len(i), plan))
    def held(self, i, x): return (self.t[x] - self.t[i]).astype(float)
    def timed(self, q, i, side, want, w):
        """ออกตามเวลา h นาที ที่นาทีถือจริงเฉลี่ยถ่วงน้ำหนัก w เท่ากับ want · ครึ่งนาทีแบ่งไม้ใช้ h กับ h + 1"""
        f = lambda h: self.go(i, self.bar(q, np.full(len(q), h), i), side, np.full(len(q), h)); mean = lambda z: float((w * self.held(i, z[3])).sum() / w.sum()); a, b = 1, MOST; A, Z = f(a), f(b)
        if mean(A) >= want: return A
        if mean(Z) <= want: return Z
        while b - a > 1:
            c = (a + b) // 2; X = f(c)
            if mean(X) <= want: a, A = c, X
            else: b, Z = c, X
        lift = w * (self.held(i, Z[3]) - self.held(i, A[3])); order = np.argsort(self.t[i] * 2654435761 % 2 ** 32, kind="stable"); need = (want - mean(A)) * w.sum(); up = np.zeros(len(i), bool); up[order] = np.cumsum(lift[order]) <= need; return tuple(np.where(up, z, a) for a, z in zip(A, Z))


def rows_weight(row): u, k, n = np.unique(row, return_inverse=True, return_counts=True); return 1 / (len(u) * n[k])


def pack(x, row, day):
    """รวมไม้เป็นผลรวมต่อ (แถวสมุด, วัน) → (ผลรวม, แถว, วัน, จำนวนไม้) · bound ใช้เท่านี้พอ จึงไม่ต้องเก็บทุกไม้ของทุกปี"""
    u, k, n = np.unique(np.asarray(row, np.int64) * 2 ** 32 + np.asarray(day, np.int64), return_inverse=True, return_counts=True); return np.bincount(k, x), u >> 32, u & (2 ** 32 - 1), n


def bound(x, row, day, n=None, *, share=SHARE / CLAIMS):
    """ค่าเฉลี่ยที่ทุกแถวสมุดหนักเท่ากัน และขอบ · n = จำนวนไม้ที่รวมอยู่ในแต่ละค่า (ไม่ใส่ = ค่าละไม้)"""
    many = np.ones(len(x)) if n is None else n; k = np.unique(row, return_inverse=True)[1]; N = np.bincount(k, many); m = np.bincount(k, x) / N; d = np.unique(day, return_inverse=True)[1]; s = np.bincount(d, (x - many * m[k]) / (N[k] * len(N))); n = len(s); c = T.ppf(1 - share / 2, n - 1); se = float(np.sqrt((s * s).sum() * n / (n - 1))); v = float(m.mean()); return dict(n=int(many.sum()), days=n, mean=v, se=se, crit=c, lo=v - c * se, hi=v + c * se)


def compare(ex, w, q, i, side, row, hold, year, B, plan, flip=None, matched=True, W=None):
    """→ (ผลวิธีใหม่ $0.39, ผลออกตามเวลา $0.39, แท่งออกใหม่, เหตุ) ของไม้ชุดเดียวกัน · B plan = {(ปี, เวลาถือเดิม): ค่า} · matched=False = โค้ดผิดโดยตั้งใจ · W = น้ำหนักต่อไม้ที่ bound จะใช้กับไม้ทุกปีรวมกัน (เรียกทีละปีต้องส่งมา ไม่งั้นเวลาถือเฉลี่ยไม่เท่ากัน)"""
    n = len(q); a, b, x, s = np.empty(n), np.empty(n), np.empty(n, int), np.empty(n, int); W = rows_weight(row) if W is None else W
    for y, h in sorted(set(zip(year.tolist(), hold.tolist()))):
        k = np.flatnonzero((year == y) & (hold == h)); A = ex.way(w, q[k], i[k], side[k], B.get((y, h)), plan.get((y, h)), None if flip is None else flip[k]); C = ex.timed(q[k], i[k], side[k], float((W[k] * ex.held(i[k], A[3])).sum() / W[k].sum()), W[k]) if matched else ex.go(i[k], ex.bar(q[k], np.full(len(k), h), i[k]), side[k], np.full(len(k), h)); a[k], x[k], s[k] = A[1], A[3], A[4]; b[k] = C[1]
    return a, b, x, s


def answer(r): return "ได้เงินเพิ่ม" if r["lo"] > 0 else "ไม่ได้เงินเพิ่ม" if r["hi"] <= 0 else f"บอกไม่ได้ ต่างไม่เกิน ${max(r['hi'], -r['lo']):.2f}"


def strength(sets, share=SHARE / CLAIMS):
    """333 ก: ผลต่างของแรง (เฉลี่ย ÷ ความแกว่ง) ระหว่างไม้สองชุด · sets = [(ผล, แถว, วัน), (ผล, แถว, วัน)] · ความคลาดจากผลรวมรายวันของสองชุดพร้อมกัน"""
    D, Y, v = [], [], []
    for sign, (x, row, day) in zip((1, -1), sets): w = rows_weight(row); m = (w * x).sum(); s2 = (w * (x - m) ** 2).sum(); v.append(m / s2 ** .5); D.append(day); Y.append(sign * w * ((x - m) / s2 ** .5 - v[-1] / 2 * ((x - m) ** 2 / s2 - 1)))
    d = np.unique(np.concatenate(D), return_inverse=True)[1]; s = np.bincount(d, np.concatenate(Y)); n = len(s); c = T.ppf(1 - share / 2, n - 1); se = float(np.sqrt((s * s).sum() * n / (n - 1))); b = v[0] - v[1]; return dict(mean=b, se=se, crit=c, days=n, lo=b - c * se, hi=b + c * se, a=v[0], b=v[1])


# ---------- ราคาจำลองที่รู้คำตอบ: ไม้ไม่ซ้อนกัน แต่ละไม้มีเส้นของตัวเอง 300 นาที ----------
class Open:
    def next(self, q): return q + 10 ** 7


def world(kind, seed, pull, n=1500, L=300, warm=6):
    """pull = ดอลลาร์ต่อนาทีตามทิศไม้ · ความผันผวนรายวันเปลี่ยน ยกเว้น kind ที่ขึ้นต้น const"""
    g = np.random.default_rng([seed, 55]); N_ = n + warm; day = np.arange(N_) // 4; vol = np.full(N_, 2e-4) if kind in ("const",) else 2e-4 * np.exp(g.normal(0, .5, day.max() + 1))[day] * np.exp(g.normal(0, .3, N_)); r = g.normal(0, 1, (N_, L)) * vol[:, None]; side = g.choice([-1, 1], N_); p = side * pull / PRICE; B = 60 * 4e-8 * 1.2; flip = g.integers(15, MOST, N_) // 15 * 15 + 15; a = 30      # เข้าที่นาที 30 ของแต่ละเส้น
    if kind in ("const", "rows"): r[:, a:] += p[:, None]
    if kind == "flip": r[:, a:] += p[:, None] * np.where(np.arange(L - a) < np.minimum(flip, MOST)[:, None], 1, -1)
    if kind == "var":
        live, acc = np.ones(N_, bool), np.zeros(N_)
        for m in range(a, L): r[:, m] += p * live; acc += r[:, m] ** 2; live &= acc < B
    if kind == "box":
        c, dirn, up = np.zeros(N_), np.ones(N_), 4.5 / PRICE
        for m in range(a, L): r[:, m] += p * dirn; c += side * r[:, m]; dirn = np.where(c >= up, -1., dirn)
    c = np.log(1500) + np.cumsum(r.ravel()); o = np.r_[c[0], c[:-1]]; P = np.exp(np.stack([o, *bridge(o, c, np.repeat(vol, L), seed), c])); t = np.arange(len(c)) + 16000 * DAY; k = np.arange(warm, N_); q = t[0] + k * L + a; D = Desk(t, P, np.full(len(t), .3), np.full(24, .39), (np.array([MOST]), np.zeros((1, 11)))); return Exits(D, Open()), q, q - t[0], side[k], q + flip[k], B


KIND = {"var": ("var",), "box": ("box", 4.5, 4.5), "flip": ("flip",)}


def one(kind, seed, pull, w, matched=True):
    ex, q, i, side, flip, B = world(kind, seed, pull); n = len(q); y, h = np.zeros(n, int), np.full(n, 60); a, b, _, _ = compare(ex, w, q, i, side, np.zeros(n, int), h, y, {(0, 60): B}, {(0, 60): 60}, flip, matched); return bound(a - b, np.zeros(n, int), ex.t[i] // DAY)


def rows(seed, pull, w, pooled=True):
    """สองแถวสมุดที่ความผันผวน (จึงเวลาถือ) ต่างกัน ปีแรกมีแถวเดียว ปีที่สองมีครบ แรงดึงคงที่ → (ผลต่างเงิน, ผลต่างเวลาถือเฉลี่ยเป็นนาทีตามน้ำหนักของ bound) ต้องเป็นศูนย์ทั้งคู่
    pooled=False = โค้ดผิดโดยตั้งใจ (น้ำหนักของปีเดียว): คาดว่าเวลาถือต่างกันหนึ่งในแปดของผลต่างระหว่างสองแถว"""
    ex, q, i, side, _, B = world("rows", seed, pull, n=2400); y = (np.arange(len(q)) >= len(q) // 2).astype(int); row = (ex.k.v[i] > np.median(ex.k.v[i])).astype(int); k = (row == 0) | (y == 1); q, i, side, y, row = (z[k] for z in (q, i, side, y, row)); W = rows_weight(row); d, gap, timed, kept = np.empty(len(q)), 0., ex.timed, []
    ex.timed = lambda *z: (kept.append(timed(*z)), kept[-1])[1]
    for Y in (0, 1): z = np.flatnonzero(y == Y); a, b, x, _ = compare(ex, w, q[z], i[z], side[z], row[z], np.full(len(z), 60), y[z], {(Y, 60): B}, {(Y, 60): 60}, W=W[z] if pooled else None); d[z] = a - b; gap += (W[z] * (ex.held(i[z], x) - ex.held(i[z], kept[-1][3]))).sum()
    return dict(bound(d, row, ex.t[i] // DAY), gap=float(gap))


def scale(seed, power, n=120000, top=.05, const=False):
    """333 ก: คะแนนที่หารความผันผวนแล้วกับที่คูณกลับ · ผลหารความแกว่ง · แรงของสัญญาณ power"""
    g = np.random.default_rng([seed, 33]); d = np.arange(n) // 80; v = np.ones(n) if const else np.sqrt(4 / g.chisquare(4, n)); s = g.normal(0, 1, n); x = np.abs(s) * power + g.normal(0, 1, n); cut = lambda z: np.abs(z) >= np.quantile(np.abs(z), 1 - top); return [((x * v)[k], np.zeros(k.sum(), int), d[k]) for k in (cut(s), cut(s * v))]


def selftest(kind, a, b):
    if kind == "scale":
        r = [strength(scale(8000 + s, 0.)) for s in range(40)]; se, c, df = np.sqrt(np.mean([x["se"] ** 2 for x in r])), r[0]["crit"], r[0]["days"] - 1; d = brentq(lambda z: nct.sf(c, df, z) - .9, c, c + 9)
        def gap(x): y = [strength(scale(9000 + s, x)) for s in range(40)]; return np.mean([v["mean"] for v in y]) - d * np.sqrt(np.mean([v["se"] ** 2 for v in y]))      # ผลต่างโตถึงแรง 0.5 แล้วลดลง และความคลาดโตตามแรง จึงหาบนช่วงขาขึ้น 0–0.3 · 1,500 วันเท่าปี 2015–2020
        p = brentq(gap, 0, .3, xtol=.005); hit = sum(strength(scale(s, p))["lo"] > 0 for s in range(a, b)); R = [strength(scale(20000 + s, 0.)) for s in range(a, b)]; false = sum(x["lo"] > 0 or x["hi"] < 0 for x in R); ratio = np.std([x["mean"] / x["se"] for x in R]); same = max(abs(strength(scale(20000 + s, p, const=True))["mean"]) for s in range(a, min(b, a + 20))); ok = hit >= .8 * (b - a) and false <= max(1, (b - a) / 200) and .85 < ratio < 1.15 and same < 1e-12; print("RESULT scale", b - a, f"แรงสัญญาณ {p:.3f} หางหนา: หารแล้วดีกว่า {hit} · หางหนาไม่มีแรง แจ้งผิด {false} ความแกว่งของผลต่าง÷ความคลาด {ratio:.2f} · ความผันผวนคงที่ ผลต่างมากสุด {same:.1e} (ต้องเป็นศูนย์)", "PASS" if ok else "FAIL", flush=True); return
    if kind == "rows":
        # ตั้งก่อนรัน · โค้ดถูก: เวลาถือต่างไม่เกิน 1 นาทีทุกวิธีทุกโลก และเงินไม่เกินแรงดึงหนึ่งนาที + 3.5 เท่าของความคลาด (เป้าและ stop ออกกลางแท่งได้) · โค้ดผิดโดยตั้งใจ: เวลาถือเฉลี่ยต้องต่างเกิน 1 นาทีอย่างน้อยหนึ่งวิธี
        pull = .08; good, bad = ([[rows(42000 + s, pull, w, p) for s in range(a, b)] for w in WAYS] for p in (True, False)); n = b - a; far = lambda r: (float(np.mean([x["mean"] for x in r])), float(np.std([x["mean"] for x in r]) / n ** .5)); gap = lambda r: float(np.mean([x["gap"] for x in r])); most = max(abs(x["gap"]) for r in good for x in r); say = lambda R: {str(w): (int(sum(x["lo"] > 0 or x["hi"] < 0 for x in r)), *(round(v, 3) for v in (*far(r), gap(r)))) for w, r in zip(WAYS, R)}
        ok = most <= 1 and all(abs(far(r)[0]) <= pull + 3.5 * far(r)[1] for r in good) and max(v[0] for v in say(good).values()) <= max(1, n / 200) and max(abs(gap(r)) for r in bad) > 1; print("RESULT rows", n, f"(แจ้งผิด, ผลต่างเงินเฉลี่ย, ความคลาดของค่าเฉลี่ย, ผลต่างเวลาถือเฉลี่ยเป็นนาที) · โค้ดถูกต่างมากสุดในโลกเดียว {most:.3f} นาที", say(good), "· โค้ดผิดโดยตั้งใจ (น้ำหนักปีเดียว)", say(bad), "PASS" if ok else "FAIL", flush=True); return
    if kind in ("flat", "const"):
        pull = {"flat": 0., "const": .08}[kind]; n = {w: 0 for w in WAYS + [("flip",)]}; wrong = 0; means = {w: [] for w in n}
        for s in range(a, b):
            for w in n: r = one(kind, 30000 + s, pull, w); n[w] += r["lo"] > 0 or r["hi"] < 0; means[w].append(r["mean"])
            if kind == "const": r = one(kind, 30000 + s, pull, ("box", 9., 3.), False); wrong += r["lo"] > 0 or r["hi"] < 0
        print("RESULT", kind, b - a, "แจ้งผิด", {str(k): v for k, v in n.items()}, "ผลต่างเฉลี่ย", {str(k): round(float(np.mean(v)), 3) for k, v in means.items()}, "โค้ดผิดโดยตั้งใจ (ไม่เทียบเวลาถือเท่ากัน) ถูกจับ", wrong, flush=True); return
    w = KIND[kind]; zero = [one(kind, 9000 + s, 0., w) for s in range(20)]; se, c, df = np.sqrt(np.mean([x["se"] ** 2 for x in zero])), zero[0]["crit"], np.mean([x["days"] for x in zero]) - 1; want = brentq(lambda z: nct.sf(c, df, z) - .9, c, c + 9) * se; f = lambda p: np.mean([one(kind, 9500 + s, p, w)["mean"] for s in range(20)]) - want; hi = .02
    while f(hi) < 0: hi *= 2; assert hi < 3, "วิธีนี้ไม่ชนะแม้แรงมาก"
    p = brentq(f, 0, hi, xtol=hi / 100); hit = sum(one(kind, s, p, w)["lo"] > 0 for s in range(a, b)); print("RESULT", kind, b - a, f"แรงดึง ${p:.4f} ต่อนาที ผลต่างที่ฝัง ${want:.3f}: เจอ {hit}", flush=True)


if __name__ == "__main__" and sys.argv[1:2] == ["--selftest"]: selftest(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
