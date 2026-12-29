"""r29 การทดสอบสูตรใหม่ 240 285 286 307 308 บนราคาจำลอง (แผน r29_math.md หัวข้อ 3) · ใช้โค้ดคัดสัญญาณ เติมไม้ และคิดความคลาดชุดเดียวกับที่ใช้กับทอง
usage: test_new.py fill | nofuture | formulas <285|307|308> <เริ่ม> <จบ> [แรง = เฉพาะแรงสุด 20% ในโลกเก้าปี] | taught <0–5> <เริ่ม> <จบ>      ฝังกำไร = ขนาดที่ควรเจอ 90% · ต้องเจอ ≥ 80% · เส้นไม่มีผลแจ้งผิด ≤ 1 ใน 200"""
import datetime as D, os, sys
from types import SimpleNamespace as N
import numpy as np
from scipy.optimize import brentq
from scipy.stats import nct
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import clock as C, defs as F, learn as L, run29 as R, sig_bars as S, trades as T, market as K
DAY, FIRST, SPAN, V = 1440, 15340, 1100, 2e-4                                                              # เริ่ม 1 ม.ค. 2012


def ticks(seed, n=6000):
    """tick จำลอง spread คงที่ บางนาทีราคากระชากก่อนวินาทีที่ 3 แล้วกลับ (stop ต้องไม่นับช่วงก่อนเข้า) → tick, แท่ง M1 จาก tick เดียวกัน"""
    g = np.random.default_rng([seed, 6]); t = np.cumsum(g.integers(500, 9000, n * 12)).astype(np.int64) + (FIRST * DAY) * 60000; p = 1500 * np.exp(np.cumsum(g.normal(0, 8e-5, len(t)))); p *= np.where((t % 60000 < 3000) & (g.random(len(t)) < .1), 1 + g.choice([-.006, .006], len(t)), 1); m = t // 60000; u, f = np.unique(m, return_index=True); f2 = np.r_[f[1:], len(t)]; P = np.stack([p[f], np.maximum.reduceat(p, f), np.minimum.reduceat(p, f), p[f2 - 1]]); return t, p, u, P


def fill():
    import tick_early as E
    same = total = stops = first = wrong = 0
    for seed in range(4):
        t, p, u, P = ticks(seed); w = T.Desk(u, P, np.full(len(u), .3), np.full(24, .39)); hf = .39 / 2 / K.PRICE; m, _, G = E.minutes(t, p, p); g = np.random.default_rng(seed)
        for hold in (1, 5, 15, 60):
            q = np.sort(g.choice(u[1500:-100], 150, replace=False)); i, j, why = w.open(q, q + hold); k = why == 0; q, i, j = q[k], i[k], j[k]; a = np.searchsorted(m, q)
            for c, sec in enumerate((3, 5, 8)):
                f = G[c][:, a]; ok = np.isfinite(f[0]); args = (i[ok], j[ok], np.full(ok.sum(), hold), f[0][ok] - 1, f[1][ok] - 1, f[2][ok] - 1); A, d = w.early(*args); B, _ = w.early(*args, whole=True); s = w.slide(i[ok], np.full(ok.sum(), hold))
                for n, (z, x) in enumerate(zip(q[ok], j[ok])):
                    a0 = np.searchsorted(t, z * 60000 + sec * 1000); a1 = np.searchsorted(t, u[x] * 60000); y = p[a0:a1]; tm = t[a0:a1] // 60000; h = hf * P[0][np.searchsorted(u, tm)]
                    for side in (1, -1):
                        e = p[a0]; lv = e - side * d[n] * e; hit = np.flatnonzero(side * (y - lv) <= h + 1e-12)
                        if len(hit): b = int(hit[0]); opened = b > 0 and tm[b] != tm[b - 1]; mv = side * (y[b] - e) if opened else -max(d[n] * e - h[b], 0) - s[n] * e; stops += 1; first += tm[b] == z
                        else: mv = side * (P[0][x] - e)
                        want = mv / e * K.PRICE; total += 1; same += abs(want - A[side][0][n]) < 1e-6; wrong += abs(want - B[side][0][n]) > 1e-6
    ok = same == total and first > 20 and wrong > 100; print(f"แถว 285 เติมไม้: ตรงกับการไล่ทีละ tick {same} จาก {total} · ชน stop {stops} ในนาทีที่เข้า {first} · โค้ดผิดโดยตั้งใจ (ตรวจ stop ทั้งแท่ง) ผิด {wrong} ไม้ · {'PASS' if ok else 'FAIL'}"); return ok


def base(seed):
    """แท่งวันจันทร์–ศุกร์ 01:00–23:59 server → t, ผลตอบแทนต่อนาที, ตัวสุ่ม"""
    t = np.arange(FIRST * DAY, (FIRST + SPAN) * DAY); t = t[((t // DAY + 3) % 7 < 5) & (t % DAY >= 60)]; g = np.random.default_rng([seed, 31]); return t, g.normal(0, V, len(t)), g


def build(t, r, g):
    c = np.log(1500) + np.cumsum(r); o = np.r_[c[0], c[:-1]]; return np.exp(np.stack([o, *K.bridge(o, c, V, g.integers(1 << 31)), c]))


def drift(t, r, q, s, hold, size):
    """บวกแรงดึงรวม size ดอลลาร์ตลอดเวลาถือ หลังสัญญาณที่เข้าจริง"""
    a, b = np.searchsorted(t, q), np.searchsorted(t, q + hold); d = np.zeros(len(t) + 1); x = s * size / K.PRICE / np.maximum(b - a, 1); np.add.at(d, a, x); np.add.at(d, b, -x); return r + np.cumsum(d)[:-1]


class Light(L.Data):
    """เหมือน learn.Data แต่ไม่คำนวณ 21 ตัวแปรที่แถว 240 ไม่ใช้"""
    def __init__(self, t, P): self.t, self.P, self.cap = t, P, S.Cap(t); self.v = L.vol24(P); self.p = np.log(P[3]); self.q = S.grid(t, 15); self.u = self.vol(self.q)


def outside(row, t, g):
    if row == 308: d = [x for x in range(FIRST - 370, FIRST + SPAN) if (x + 3) % 7 == 4]; return {"cot1": (np.array([C.server(F.NY, C.E0 + D.timedelta(x), "15:31") for x in d]), g.normal(0, .02, len(d)), g.random(len(d)) < .8)}
    if row == 307: m = np.sort(g.choice(t, len(t) // 5, replace=False)); v = g.exponential(1, len(m)); return {"paxg": (m + 1, v * g.choice([-1, 1], len(m)), v)}
    m = np.sort(g.choice(t[DAY * 2:], len(t) // 100, replace=False)); return {"early": (m, g.choice([-1, 1], len(m)))}


def cells(row, t, P, other, key):
    """→ {(แบบ, ถือ): ช่องแบบ run29} ด้วยโค้ดจริง"""
    if row in (240, 286): d = Light(t, P); return {(v, h, top): dict(row=row, kind="plain", pool="O", dec=q[k], s=p[k], out=q[k] + h, hold=h, name="") for (v, h), (q, s) in TEACH(row, d, key).items() for top in (.05,) for p in [L.pick(q, s, top)] for k in [(p != 0) & d.cap.open(q) & (q + h <= d.cap.next(q))]}
    return {(v, x[1]): dict(row=row, kind="tick" if row == 285 else "plain", pool="O", dec=q, s=s, out=z, hold=x[1], name="") for (_, v, _, _, x), (q, s, z) in S.signals(t, P, np.ones(len(t)), other, rows=(row,)).items()}


def result(row, t, P, other, key):
    c = cells(row, t, P, other, key); w = N(t=t, P=P, desk=T.Desk(t, P, np.full(len(t), .3), np.full(24, .39), (np.array([240]), np.zeros((1, 11)))), cap=S.Cap(t), other=dict(other))      # ไม่มีระยะทะลุ stop: กำไรก่อนต้นทุนของเส้นไม่มีผลต้องเป็นศูนย์พอดี (ระยะทะลุตรวจใน fill)
    if row == 285: m, s = other["early"]; i = np.searchsorted(t, m); f = np.stack([0 * m, P[1][i] / P[0][i] - 1, P[2][i] / P[0][i] - 1], 1); w.other["early"] = (m, s, np.tile(f, 3))
    f, out = R.Fill(w), {}
    for k in key: r, i, g, net, low, x, st = f(c[k])[0][1]; q, free, _ = R.clockwork(w, c[k], r, i, x, st); j = R.single(q, free); y = T.tally(w.desk, i, g, net, low, j); y["held"] = float((t[x[j]] - t[i[j]]).mean()) / k[1]; y["crit"] = R.crit("O", 600, max(y["days"] - 1, 1)); y["pick"] = (q[j], c[k]["s"][r[j]].astype(int)); out[k] = y
    return out


KEYS = {285: [("", 1), ("", 5), ("", 15), ("", 60)], 307: [("", 15), ("", 60)], 308: [("ทุกสัปดาห์", 15), ("แรงสุด 20%", 60)]}
TREES = [(240, ("M5", 15, .05)), (240, ("M5", 60, .05)), (240, ("M15", 15, .05)), (240, ("M15", 60, .05)), (286, ("", 15, .05)), (286, ("", 60, .05))]


def right(row, d, key): v, h, _ = key[0]; return L.r240(d, tfs=(int(v[1:]),), holds=(h,)) if row == 240 else L.r286(d, holds=(h,))


def nextbar(row, d, key):
    """โค้ดผิดโดยตั้งใจ: เรียนแท่งถัดไปแล้วถือยาวกว่าแท่ง (วิธีก่อนแก้ 29 ธ.ค. 2026)"""
    v, h, _ = key[0]; y, z = d.label(d.q, h, d.u)
    if row == 240:
        tf = int(v[1:]); at, s, c, full = L.bars240(d.t, d.p, tf, 12); n = np.flatnonzero(full[:-1] & (at[1:] == at[:-1] + tf)); k = np.minimum(np.searchsorted(at, d.q), len(at) - 1); ok = (at[k] == d.q) & full[k] & (d.u > 0) & (d.at(d.q) == d.at(d.q))
        def fit(tr, te, Y): i = n[at[n + 1] <= L.held(d.q, ok, Y) * DAY]; return L.ctw(c[i], s[i + 1], 12)[c[k[te]]] - .5
    else:
        s, at, c = L.bricks(d.t, d.p, 1e-3, 8); k = np.searchsorted(at, d.q, "right"); ok = (k > 100) & (d.u > 0)
        def fit(tr, te, Y): n = np.searchsorted(at, L.held(d.q, ok, Y) * DAY, "right"); return L.ctw(c[8:n], s[8:n], 8)[c[k[te]]] - .5
    return {(v, h): (d.q, L.walk(d.q, y, z, ok, fit))}


TEACH = right


def plant240(t, r, tf, size):
    """แท่งถัดไปเดินตามเครื่องหมายของแท่งที่ 3 ก่อนหน้า ขนาด size"""
    b = np.unique(t // tf, return_inverse=True)[1]; e = np.bincount(b, r); n = np.bincount(b); out = e.tolist(); add = size / K.PRICE
    for i in range(3, len(out)): out[i] += add * (1 if out[i - 3] > 0 else -1)
    return r + ((np.array(out) - e) / n)[b]


def plant286(t, r, size):
    """เดินทีละ 15 นาที: บริบทจากเส้นที่ฝังแล้วถึงจุดนั้น แรงตามแท่งช่วงราคาที่ 3 ก่อนหน้า size ดอลลาร์ต่อ 15 นาที → เส้น, แรง, จุด, บริบท, จำนวนแท่ง"""
    q = S.grid(t, 15); a = np.searchsorted(t, q); e = np.r_[a[1:], len(t)]; stop = np.minimum(np.searchsorted(t, q + 15), e); add = np.zeros(len(t)); ctx, n = np.zeros((2, len(q)), int); x = size / K.PRICE / 15; R_ = r.tolist(); B = 1e-3; p = lv = np.log(1500) + r[0]; c = m = 0; plan = [(1, a[0], -1)] + [y for i in range(len(q)) for y in ((a[i], stop[i], i), (stop[i], e[i], -1))]
    for u0, u1, i in plan:
        dr = 0.
        if i >= 0: ctx[i], n[i] = c, m; dr = (x if c >> 2 & 1 else -x) if m > 100 else 0.; add[u0:u1] = dr
        for u in range(max(u0, 1), u1):
            p += R_[u] + dr
            while p >= lv + B: lv += B; c = (c * 2 + 1) & 255; m += 1
            while p <= lv - B: lv -= B; c = (c * 2) & 255; m += 1
    return r + add, add, q, ctx, n


def known(row, key, t, r, size):
    """→ เส้นที่ฝัง, แรงที่ฝังเป็นดอลลาร์ของไม้ที่รู้คำตอบ (ไม่รวมการเดินสุ่ม)"""
    v, h, _ = key
    if row == 286: out, add, q, c, n = plant286(t, r, size); ok = n > 100
    else: tf = int(v[1:]); out = plant240(t, r, tf, size); add = out - r; at, _, x, full = L.bars240(t, np.log(1500) + np.cumsum(out), tf, 12); q = S.grid(t, 15); k = np.minimum(np.searchsorted(at, q), len(at) - 1); ok = (at[k] == q) & full[k]; c = x[k]
    b = c & 7; cap = S.Cap(t); ok &= cap.open(q) & (q + h <= cap.next(q)) & (np.ones(len(q), bool) if h == 15 and v != "M5" else (b == 7) | (b == 0)); A = np.r_[0, np.cumsum(add)]; f = (A[np.searchsorted(t, q + h)] - A[np.searchsorted(t, q)]) * np.where(b >> 2 & 1, 1, -1) * K.PRICE; return out, float(f[ok].mean())


def tree_world(row, key, seed, size, teach):
    global TEACH; t, r, _ = base(seed); r = known(row, key, t, r, size)[0] if size else r; TEACH = teach; y = result(row, t, build(t, r, np.random.default_rng(seed)), {}, [key])[key]; TEACH = right; return y


def taught(which, a, b):
    """แถว 240 286 · ขนาดฝังจากไม้ที่รู้คำตอบ ตรึงก่อนรัน · ต้องเจอ ≥ 80% · แจ้งผิด ≤ 1 ใน 200 · โค้ดผิดโดยตั้งใจเจอไม่เกิน 27 จาก 40"""
    row, key = TREES[which]; v, h, _ = key
    def want(Y): c, df = np.mean([y["crit"] for y in Y]), np.mean([y["days"] for y in Y]) - 1; return brentq(lambda z: nct.sf(c, df, z) - .9, c, c + 9) * np.sqrt(np.mean([y["se"] ** 2 for y in Y]))
    def fitted(w):
        x = w / (1 if h == 15 and v != "M5" else 3)
        for _ in range(4): x *= w / np.mean([known(row, key, *base(s)[:2], x)[1] for s in range(730, 736)])
        return x
    w1 = want([tree_world(row, key, 700 + s, 0, right) for s in range(20)]); x1 = fitted(w1); w2 = want([tree_world(row, key, 740 + s, x1, right) for s in range(20)]); size = fitted(w2); print(row, key, f"เป้า ${w1:.3f} → ${w2:.3f} · แรงต่อช่วง ${size:.3f}", flush=True)
    hit = lambda y: y["gross"] > y["crit"] * y["se"]; found = [tree_world(row, key, s, size, right) for s in range(a, b)]; none = [tree_world(row, key, 100000 + s, 0, right) for s in range(a, b)]; wrong = sum(hit(tree_world(row, key, s, size, nextbar)) for s in range(40)) if h > (int(v[1:]) if v else 15) else None
    n = b - a; ok = sum(map(hit, found)) >= .8 * n and sum(abs(y["gross"]) > y["crit"] * y["se"] for y in none) <= n / 200 and (wrong is None or wrong <= 27)
    print("RESULT", row, key, n, "เจอ", sum(map(hit, found)), "กำไรเฉลี่ย %.3f แกว่ง %.3f คลาด %.3f" % (np.mean([y["gross"] for y in found]), np.std([y["gross"] for y in found]), np.mean([y["se"] for y in found])), "· แจ้งผิด", sum(abs(y["gross"]) > y["crit"] * y["se"] for y in none), "ความแกว่งของกำไร÷ความคลาด %.2f" % np.std([y["gross"] / y["se"] for y in none]), "· โค้ดผิดเจอ", wrong, "จาก 40 ·", "PASS" if ok else "FAIL", flush=True); return ok


def one(row, seed, key=None, size=0.):
    """โลกเดียว · key = ช่องที่ฝัง (None = ไม่ฝัง)"""
    t, r, g = base(seed); other = outside(row, t, g)
    if key: P = build(t, r, np.random.default_rng(seed)); q, s = result(row, t, P, other, [key])[key]["pick"]; r = drift(t, r, q, s, key[1], size)
    return result(row, t, build(t, r, np.random.default_rng(seed)), other, [key] if key else KEYS[row])


def formulas(row, a, b, only=None):
    global SPAN; keys = [k for k in KEYS[row] if only is None or k[0].startswith(only)]
    if only: SPAN = 3280                                                                                     # แรงสุด 20% มีราวสิบไม้ต่อปี จึงใช้โลกยาวเก้าปีเท่าทองที่จะเปิด
    null = [one(row, 700 + s) for s in range(6)]; ok = True; size = {}
    for k in keys: x = [y[k] for y in null]; c, df = np.mean([y["crit"] for y in x]), np.mean([y["days"] for y in x]) - 1; size[k] = brentq(lambda z: nct.sf(c, df, z) - .9, c, c + 9) * np.sqrt(np.mean([y["se"] ** 2 for y in x])) / np.mean([y["held"] for y in x]); print(row, k, f"ไม้ {np.mean([y['n'] for y in x]):.0f} ฝัง ${size[k]:.3f}", flush=True)
    found, false = {k: 0 for k in keys}, {k: 0 for k in keys}
    for s in range(a, b):
        for k in keys: y = one(row, s, k, size[k])[k]; found[k] += y["gross"] - y["crit"] * y["se"] > 0
        for k, y in ((k, y) for k, y in one(row, 100000 + s).items() if k in keys): false[k] += abs(y["gross"]) > y["crit"] * y["se"]
    print("RESULT", row, b - a, {str(k): (found[k], false[k]) for k in found}, flush=True)


def nofuture():
    """เปลี่ยนข้อมูลหลังนาทีตัดสินใจแล้วสัญญาณต้องเหมือนเดิม · โค้ดผิดโดยตั้งใจ (เลื่อนข้อมูลมาข้างหน้าหนึ่งช่วง) ต้องถูกจับ"""
    t, r, g = base(5); P = build(t, r, g); d = Light(t, P); both = lambda d: {("286" if v == "" else v, h): x for f in (L.r240, L.r286) for (v, h), x in f(d).items()}; full = both(d); bad, caught = 0, {}
    for cut in g.choice(d.q[d.q > t[0] + 800 * DAY], 4, replace=False):
        Z = P.copy(); k = t >= cut; Z[:, k] = P[3][~k][-1] ** 2 / P[:, k][[0, 2, 1, 3]];      # กลับทิศทุกแท่งหลังจุดตัด: ลำดับที่เห็นอนาคตต้องเปลี่ยนแน่นอน
        part = both(Light(t, Z)); peek = both(Light(t - 15, Z)); base_ = both(Light(t - 15, P))
        for key in full: q, x = full[key]; u, y = part[key]; bad += not np.array_equal(x[q <= cut], y[u <= cut]); q, x = base_[key]; u, y = peek[key]; caught[key] = caught.get(key, 0) + (not np.array_equal(x[q <= cut], y[u <= cut]))
    from scipy.special import gammaln; import itertools
    c = np.random.default_rng(3).integers(0, 8, 400); s = np.random.default_rng(4).integers(0, 2, 400); w = np.random.default_rng(5).choice([.25, 1.], 400); pr = L.ctw(c, s, 3, w); c2, s2, w2 = np.r_[c, 7 - c], np.r_[s, 1 - s], np.r_[w, w]; t2, r2 = base(6)[:2]; r2, _, q2, x2, _ = plant286(t2, r2, .5); _, at2, c3 = L.bricks(t2, np.log(1500) + np.cumsum(r2), 1e-3, 8); off = int((c3[np.searchsorted(at2, q2, "right")] != x2).sum())
    def node(ctx, dep):                                                                                  # คำตอบอ้างอิงแบบเรียกซ้ำ: (น้ำหนัก, {บริบท: ความน่าจะเป็น})
        k = (c2 & (2 ** dep - 1)) == ctx; o, z = (s2 * w2)[k].sum(), ((1 - s2) * w2)[k].sum(); kt = gammaln(z + .5) + gammaln(o + .5) - 2 * gammaln(.5) - gammaln(z + o + 1); e = (o + .5) / (z + o + 1)
        if dep == 3: return kt, {ctx: e}
        (a, x), (b, y) = node(ctx, dep + 1), node(ctx + 2 ** dep, dep + 1); tot = np.logaddexp(kt, a + b); w = np.exp(kt - tot); return tot - np.log(2), {i: w * e + (1 - w) * p for i, p in {**x, **y}.items()}
    ref = node(0, 0)[1]; same = max(abs(ref[i] - pr[i]) for i in range(8)); ok = bad == 0 and len(caught) == 6 and min(caught.values()) >= 1 and same < 1e-9 and off == 0; print(f"แถว 240 286: ขึ้นกับอนาคต {bad} จาก 24 · โค้ดผิดโดยตั้งใจถูกจับ {sum(caught.values())} จาก 24 (ทุกช่องต้องถูกจับอย่างน้อยหนึ่งครั้ง · จุดตัดก่อนตลาดพักไม่มีแท่งถัดไปให้เห็น) · ต้นไม้บริบทต่างจากวิธีเรียกซ้ำไม่เกิน {same:.1e} · บริบทตอนฝัง 286 ต่างจากเส้นเสร็จแล้ว {off} จุด · {'PASS' if ok else 'FAIL'}"); return ok


if __name__ == "__main__":
    if sys.argv[1] == "formulas": formulas(*map(int, sys.argv[2:5]), *sys.argv[5:6])
    elif sys.argv[1] == "taught": sys.exit(0 if taught(*map(int, sys.argv[2:5])) else 1)
    else: sys.exit(0 if {"fill": fill, "nofuture": nofuture}[sys.argv[1]]() else 1)
