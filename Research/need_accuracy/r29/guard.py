"""r29 แถว 310 311: ไม้เงาก่อนเงินจริงช่วยทุน $100 ไหม · แผน r29_math.md หัวข้อ 7 · กติกา S3 (r28/t2/t2_b2.py) S3s E1s G (r28/t2/t2_f3.py) ค่าเกณฑ์เดิมทุกตัว
ต่างจากเดิม: ผลและต้นทุนหารด้วยความแกว่งคาดก่อนเข้าของไม้นั้น · ความจำหนึ่งปีนับเป็นวัน · จำนวนครั้งนับแยกต่อช่อง
ทุกฟังก์ชันรับ (ครั้ง × เส้น) จึงใช้กับทองจริง (1 เส้น) และการสุ่ม (หลายพันเส้น) ด้วยโค้ดเดียว · usage: guard.py --selftest <one|many|wire>"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from market import DAY
TH, YEAR, METHODS = np.log(50) / 100, 365.25, ("S3s", "E1s", "G"); GRID, HELP = np.array([.05, .1, .2, .35]), np.array([.15, .2, .28, .4])
upper = lambda k, n, z=1.96: (k / n + z * z / 2 / n + z * (k / n * (1 - k / n) / n + z * z / 4 / n / n) ** .5) / (1 + z * z / n)
cap = lambda x: np.exp(np.minimum(x, 50))


def one(y, c, s, day, paid=None):
    """y = กำไรก่อนต้นทุน ÷ s · c = ต้นทุนที่รู้ก่อนเข้า $ (ใช้ตัดสินใจ) · paid = ต้นทุนจริงหลังออก $ (ใช้จดผล · ไม่ใส่ = เท่า c) · s = ความแกว่งคาด $ · day = วัน (เศษได้) · nan ใน y = ไม่มีไม้ · → {กติกา: เงินจริงเปิดอยู่ไหม ณ ก่อนรู้ผลไม้นั้น} (ครั้ง × เส้น) · ตัดสินไม้ที่ t จากไม้ก่อนหน้าเท่านั้น"""
    paid = c if paid is None else paid; n, W_ = y.shape; out = {m: np.zeros((n, W_), bool) for m in METHODS}; b, N0, W, last = np.zeros(W_), np.zeros(W_), np.zeros(W_), day[0].copy(); R, cu, live = np.zeros((W_, 4)), np.zeros(W_), np.zeros(W_, bool); E = {m: [np.zeros((W_, 4)), np.zeros(W_), np.zeros(W_, bool)] for m in ("E1s", "G")}
    for t in range(n):
        ok = np.isfinite(y[t]); q = np.where(ok, y[t], 0.); S = np.where(ok, s[t], 1.); cs = np.where(ok, c[t], 0.) / S; x = q - np.where(ok, paid[t], 0.) / S; want = ok & (W * S > S * cs + TH / 2 * S * S); out["S3s"][t] = live & want
        R = np.where(want[:, None], np.minimum((1 + R) * cap(GRID * x[:, None] - GRID ** 2 / 2), 1e200), R); cu = np.where(live & want, np.maximum(0, cu - (.1 * x - .005)), cu); stop = live & (cu > 3); go = ~live & (R.mean(1) > 2000); R[stop] = 0; cu = np.where(stop | go, 0, cu); live = (live & ~stop) | go
        for m, h in (("E1s", 5.5), ("G", 3.)):
            le, cz, L = E[m]; out[m][t] = L & ok; H = np.maximum(HELP - cs[:, None], 0.); le += np.where(ok[:, None], H * x[:, None] - H * H / 2, 0.); d = np.maximum(.2 - cs, 0.); z = d * x - d * d / 2 if m == "E1s" else .28 * q - .0392; cz = np.where(L & ok, np.maximum(0, cz - z), np.where(L, cz, 0.)); st = L & (cz > h); g = ~L & (np.exp(np.minimum(le, 600)).mean(1) >= 20); le[st] = 0; E[m] = [le, np.where(st, 0, cz), (L & ~st) | g]
        f = .5 ** (np.where(ok, day[t] - last, 0.) / YEAR); last = np.where(ok, day[t], last); b, N0 = b * f + q, N0 * f + ok; z = b / np.maximum(N0, 1); W = b / (N0 + 1 / np.maximum(z * z - 1 / np.maximum(N0, 1), 1e-6))
    return out


def many(S, y, s, c, day, paid=None, every=50):
    """310 (S3): S = เสียงของ M ช่อง (ครั้ง × เส้น × ช่อง) · y = การเดินครั้งถัดไป ÷ s · → ทิศเงินจริง, ทิศบนไม้เงา (ครั้ง × เส้น)"""
    paid = c if paid is None else paid; n, W_, M = S.shape; real, paper = np.zeros((n, W_), np.int8), np.zeros((n, W_), np.int8); A, b, N0, W, R, cu, live, last = np.zeros((W_, M, M)), np.zeros((W_, M)), np.zeros((W_, M)), np.zeros((W_, M)), np.zeros((W_, 4)), np.zeros(W_), np.zeros(W_, bool), day[0].copy(); I = np.eye(M); mark = 0
    for t in range(n):
        ok = np.isfinite(y[t]); q = np.where(ok, y[t], 0.); st = S[t].astype(float) * ok[:, None]; sd = np.where(ok, s[t], 1.); C = np.where(ok, c[t], 0.); m = (W * st).sum(1) * sd; a = np.where(ok & (np.abs(m) > C + TH / 2 * sd * sd), np.sign(m), 0.); paper[t] = a; real[t] = np.where(live, a, 0); u = a != 0; x = a * q - np.where(ok, paid[t], 0.) / sd
        R = np.where(u[:, None], np.minimum((1 + R) * cap(GRID * x[:, None] - GRID ** 2 / 2), 1e200), R); cu = np.where(live & u, np.maximum(0, cu - (.1 * x - .005)), cu); stop = live & (cu > 3); go = ~live & (R.mean(1) > 2000); R[stop] = 0; cu = np.where(stop | go, 0, cu); live = (live & ~stop) | go
        f = .5 ** (np.where(ok, day[t] - last, 0.) / YEAR); last = np.where(ok, day[t], last); b = b * f[:, None] + st * q[:, None]; N0 = N0 * f[:, None] + st * st
        if t % every == every - 1:
            Q = S[mark:t + 1].astype(float) * np.isfinite(y[mark:t + 1])[:, :, None]; A *= .5 ** ((day[t] - day[mark]) / YEAR)[:, None, None]; Q = Q.transpose(1, 0, 2); A += Q.transpose(0, 2, 1) @ Q; mark = t + 1; z = b / np.maximum(N0, 1e-9); use = N0 > 1; tau = np.maximum(np.where(use, z * z - 1 / np.maximum(N0, 1), 0).sum(1) / np.maximum(use.sum(1), 1), 1e-6); W = np.linalg.solve(A + (1 / tau)[:, None, None] * I, b[:, :, None])[:, :, 0]
    return real, paper


def money(net, worst, on, first=0):
    """→ (เงินรวม, ทุนหมดไหม) ต่อเส้น · net worst = ดอลลาร์ต่อไม้ (worst = แย่สุดระหว่างถือ) · เริ่มนับที่ครั้ง first"""
    k = on & np.isfinite(net); k[:first] = False; x = np.where(k, np.nan_to_num(net), 0.); before = 100 + np.cumsum(x, 0) - x; dead = (np.where(k, before + np.nan_to_num(worst), 100) <= 0) | (before + x <= 0); died = dead.any(0); at = np.where(died, dead.argmax(0), len(x)); live = np.arange(len(x))[:, None] < at; return np.where(died, -100., (x * live).sum(0)), died


def paths(week, n, block, weeks=260, seed=310):
    """สุ่มต่อช่วงยาว block สัปดาห์จากสัปดาห์ที่มีจริง → (n × weeks) เลขสัปดาห์"""
    g = np.random.default_rng([seed, block]); k = -(-weeks // block); a = g.integers(0, week - block + 1, (n, k)); return (a[:, :, None] + np.arange(block)).reshape(n, -1)[:, :weeks]


def lay(day, first, last, picks):
    """ไม้จริงก่อน first (ช่วงไม้เงา) ตามด้วยสัปดาห์ที่สุ่มจาก [first, last) → (ดัชนีไม้ (ครั้ง × เส้น) −1 = ว่าง, วันของไม้ในเส้นใหม่, ครั้งแรกของเงินจริง)"""
    pre = np.flatnonzero(day < first); w = ((day - first) // 7).astype(int); body = [np.flatnonzero((day >= first) & (w == k)) for k in range(int((last - first) // 7))]; size = np.array([len(x) for x in body]); L = size[picks].sum(1); T = len(pre) + int(L.max()); ix, dd = np.full((T, len(picks)), -1, np.int32), np.zeros((T, len(picks)))
    for p, row in enumerate(picks): j = np.concatenate([body[k] for k in row]) if L[p] else np.zeros(0, int); sh = np.repeat((np.arange(len(row)) - row) * 7, size[row]); z = np.r_[pre, j]; ix[:len(z), p] = z; dd[:len(z), p] = np.r_[day[pre], day[j] + sh]; dd[len(z):, p] = dd[max(len(z) - 1, 0), p]
    return ix, dd, len(pre)


def ruin(rule, day, first, last, net, worst, block, n=3000, part=500, seed=310):
    """โอกาสล้างใต้การสุ่มแบบนี้ (ขอบบน 95%) · rule(ดัชนี, วัน) → เปิดเงินจริงไหม (ครั้ง × เส้น) เดินกติกาใหม่บนทุกเส้น"""
    return ruins(lambda ix, dd: {"": rule(ix, dd)}, day, first, last, net, worst, block, n, part, seed)[""]


def ruins(rule, day, first, last, net, worst, block, n=3000, part=500, seed=310):
    """เหมือน ruin แต่ rule คืนหลายตัวคุมพร้อมกัน {ชื่อ: เปิดเงินจริงไหม} ทุกตัวใช้เส้นสุ่มชุดเดียวกัน → {ชื่อ: (โอกาสล้าง, ขอบบน 95%)}"""
    dead = {}; P = paths(int((last - first) // 7), n, block, seed=seed)
    for a in range(0, n, part):
        ix, dd, f = lay(day, first, last, P[a:a + part]); g, z = np.where(ix < 0, np.nan, net[ix]), np.where(ix < 0, np.nan, worst[ix])
        for m, on in rule(ix, dd).items(): dead[m] = dead.get(m, 0) + int(money(g, z, on, f)[1].sum())
    return {m: (d / n, upper(d, n)) for m, d in dead.items()}


def choose(row, value, per=3, most=40):
    """ช่องที่กำไรคาดสูงสุด ไม่เกิน per ช่องต่อแถว รวมไม่เกิน most และต้องเกินศูนย์ → เลขช่อง"""
    out, seen = [], {}
    for k in np.argsort(-np.asarray(value), kind="stable"):
        if value[k] <= 0 or len(out) == most: break
        if seen.get(row[k], 0) < per: out.append(int(k)); seen[row[k]] = seen.get(row[k], 0) + 1
    return out


# ---------- ราคาจำลองที่รู้คำตอบ ----------
def draw(seed, power, W_, years=6, per=700, spells=True, long=False):
    """ไม้ของสูตรเดียว: แรง power (จำนวน หรือ "dies" = 0.28 แล้วเป็น 0 กลางทางหลังปีไม้เงา) ความแกว่งเปลี่ยนเป็นช่วง และรู้ความแกว่งก่อนเข้า"""
    g = np.random.default_rng([seed, 7]); n = years * per; day = np.repeat(np.arange(n)[:, None] * YEAR / per, W_, 1); e = g.standard_normal((n, W_)); die = np.full(W_, n)
    if power == "dies": die = g.integers(2 * per, n - per, W_); m = np.where(np.arange(n)[:, None] < die, .28, 0.)
    else: m = power
    if long: s = 4.5 * np.exp(1.2 * np.repeat(g.standard_normal((n // 700 + 1, W_)), 700, 0)[:n])                 # ความผันผวนสูงหรือต่ำค้างนานราวหนึ่งปี · โค้ดที่ไม่หารความแกว่งเปิดเงินจริงของสูตรที่ไม่มีสัญญาณ: ขนาด .45 → 0.3%, .8 → 4.8%, 1.2 → 19.7% (600 เส้น) · เส้นตัดสิน 5%
    elif spells: k = np.repeat(g.standard_normal((n // 50 + 1, W_)), 50, 0)[:n]; s = 4.5 * np.exp(.45 * k - .1)
    else: s = np.full((n, W_), 4.5)
    return m + e, np.full((n, W_), .39), s, day, die


def selftest(kind):
    fail = []; W_ = 400
    if kind == "one":
        def show(name, D, die=None):
            y, c, s, day = D; on = one(y, c, s, day); net = y * s - c; worst = np.minimum(net, 0); base = money(net, worst, np.ones_like(net, bool), 700); r = {"ไม่มีตัวคุม": (1., base[1].mean(), base[0].mean(), 0.)}
            for m in METHODS: g, d = money(net, worst, on[m], 700); r[m] = (on[m][700:].any(0).mean(), d.mean(), g.mean(), (np.array([not on[m][min(k + 700, len(y) - 1):, j].any() for j, k in enumerate(die)]).mean() if die is not None else np.nan))
            print(name, {k: tuple(round(float(x), 3) for x in v) for k, v in r.items()}, "(เคยเปิด, ทุนหมด, เงิน 5 ปี, หยุดภายใน 1 ปีหลังตาย)", flush=True); return r
        good = show("แรง 0.28", draw(1, .28, W_)[:4]); none = show("ไม่มีสัญญาณ", draw(2, 0., W_)[:4]); y, c, s, day, die = draw(3, "dies", W_); dies = show("สัญญาณตาย", (y, c, s, day), die); quiet = draw(4, .28, W_, per=1314); show("แรง 0.28 ช่องเงียบ 95% (1,314 ไม้ต่อปี)", quiet[:4])
        fail += ["แรง 0.28 เปิดไม่ถึง 80%"] * int(good["S3s"][0] < .8) + ["ไม่มีสัญญาณเปิดเกิน 5%"] * int(none["S3s"][0] > .05) + ["สัญญาณตาย: ขอบบนล้างไม่ลด"] * int(upper(dies["S3s"][1] * W_, W_) >= dies["ไม่มีตัวคุม"][1]) + ["สัญญาณตาย: หยุดไม่ถึง 80%"] * int(dies["S3s"][3] < .8)
        y, c, s, day, _ = draw(6, 0., W_, long=True); raw, fair = one(y * s / 4.5, c, np.full_like(s, 4.5), day), one(y, c, s, day); w = [x[m][700:].any(0).mean() for x in (raw, fair) for m in ("S3s", "E1s")]; print("ความผันผวนค้างนาน ไม่มีสัญญาณ · โค้ดผิดโดยตั้งใจ (ไม่หารความแกว่ง) เปิดเงินจริง S3s %.3f E1s %.3f · โค้ดถูก S3s %.3f E1s %.3f" % tuple(w)); fail += ["ไม่หารความแกว่งแล้วจับไม่ได้"] * int(max(w[:2]) <= .05) + ["ความผันผวนค้างนาน: โค้ดถูกเปิดเกิน 5%"] * int(max(w[2:]) > .05); y, c, s, day, _ = draw(2, 0., W_)
        y, c, s, day, _ = draw(8, .28, 40); g = np.random.default_rng(8); paid = c * (1 + 5 * (g.random(c.shape) < .1)); t0 = 1500; late = paid.copy(); late[t0:] *= 9; a, b, bad = one(y, c, s, day, paid), one(y, c, s, day, late), one(y, late, s, day); fail += [m + " ตัดสินใจจากต้นทุนหลังออก" for m in METHODS if not np.array_equal(a[m][:t0 + 1], b[m][:t0 + 1])] + ["ต้นทุนหลังออกในช่องตัดสินใจ: จับไม่ได้"] * int(np.array_equal(one(y, paid, s, day)["S3s"][:t0 + 1], bad["S3s"][:t0 + 1])); y, c, s, day, _ = draw(2, 0., W_)
        a, b = one(*(x[:2000] for x in (y, c, s, day))), one(y, c, s, day); fail += [m + " เห็นอนาคต" for m in METHODS if not np.array_equal(a[m], b[m][:2000])]
    if kind == "many":
        def cells40(seed, power, W2, n=6 * 23000, M=40):
            g = np.random.default_rng([seed, 8]); S = g.integers(0, 40, (n, W2, M), dtype=np.int8); S = (S == 0).astype(np.int8) - (S == 1).astype(np.int8); y = power * S[:, :, 0] + g.standard_normal((n, W2)); k = np.repeat(g.standard_normal((n // 96 + 1, W2)), 96, 0)[:n]; s = 4.5 * np.exp(.45 * k - .1); return S, y, s, np.full((n, W2), .39), np.repeat(np.arange(n)[:, None] * YEAR / 23000, W2, 1)      # จุดตัดสินใจทุก 15 นาทีของทองจริงราว 23,000 จุดต่อปี แต่ละช่องพูด 5% ของเวลา
        for name, p in (("แรง 0.28 หนึ่งใน 40 ช่อง", .28), ("ไม่มีสัญญาณ", 0.)):
            hit = 0; dead = 0; tot = []
            for k in range(8): S, y, s, c, day = cells40(100 + k, p, 50); real, paper = many(S, y, s, c, day); net = real * y * s - c; g, d = money(net, np.minimum(net, 0), real != 0, 23000); hit += (real[23000:] != 0).any(0).sum(); dead += d.sum(); tot.append(g.mean())
            print(name, "เปิดเงินจริง", hit / 400, "ทุนหมด", dead / 400, "เงินเฉลี่ย", round(float(np.mean(tot)), 1), flush=True); fail += ["40 ช่อง แรง 0.28 เปิดไม่ถึง 80%"] * int(p > 0 and hit < 320) + ["40 ช่อง ไม่มีสัญญาณเปิดเกิน 5%"] * int(p == 0 and hit > 20)
        S, y, s, c, day = cells40(5, .28, 3); h = 60000; a, b = many(S[:h], y[:h], s[:h], c[:h], day[:h])[0], many(S, y, s, c, day)[0]; fail += ["เห็นอนาคต"] * int(not np.array_equal(a, b[:h])) + ["ไม่มีไม้ให้ตรวจอนาคต"] * int(not a.any())
    if kind == "wire":
        g = np.random.default_rng(3); day = np.sort(g.uniform(0, 7 * 7 * 52, 3000)); P = paths(300, 40, 26); ix, dd, f = lay(day, 364., 364. + 300 * 7, P); assert f == (day < 364).sum()
        for p in range(40):
            j = ix[:, p][ix[:, p] >= 0]; w = [int((day[k] - 364) // 7) for k in j[f:]]; got = [x for x, y in zip(w, [None] + w[:-1]) if x != y]; full = [int(x) for x in P[p] if ((day >= 364 + x * 7) & (day < 371 + x * 7)).any()]; full = [x for x, y in zip(full, [None] + full[:-1]) if x != y]; assert got == full and (np.diff(dd[:len(j), p]) >= -1e-9).all()
        assert (np.diff(paths(300, 40, 26)[:, :26], axis=1) == 1).all(); net = np.where(g.random(3000) < .5, 3.2, -3.); r, u = ruin(lambda i, d: i >= 0, day, 364., 364. + 2100, net, net, 1, 600); h = net[day >= 364]; walk = np.array([(100 + np.cumsum(g.choice(h, int(len(h) * 260 / 300)))).min() <= 0 for _ in range(3000)]).mean(); print("สุ่มสัปดาห์เดียว ล้าง", round(r, 3), "สุ่มทีละไม้", round(float(walk), 3)); fail += ["โอกาสล้างไม่ตรง"] * int(abs(r - walk) > .07); assert choose([1, 1, 1, 1, 2], [5, 4, 3, 2, 1]) == [0, 1, 2, 4] and choose([1, 2], [-1, 0]) == []
        y, c, s, day, _ = (v[:, 0] if v.ndim > 1 else v for v in draw(5, .4, 1, per=150)); y = np.where(np.arange(len(y)) < 450, y, y - .8); net = y * s - c; worst = np.minimum(net, -9.) - 2; every = lambda ix, dd: {"ไม่มี": ix >= 0, **one(np.where(ix < 0, np.nan, y[ix]), c[ix], s[ix], dd)}; seen = {}
        for k in (26, 1): A = ruins(every, day, day[150], day[-1], net, worst, k, 300, 150); B = {m: ruin(lambda ix, dd, m=m: every(ix, dd)[m], day, day[150], day[-1], net, worst, k, 300, 150) for m in A}; seen[k] = {m: round(v[0], 3) for m, v in A.items()}; fail += ["คิดทุกตัวคุมพร้อมกันไม่เท่าคิดทีละตัว"] * int(A != B)
        print("โอกาสล้าง คิดพร้อมกันเทียบทีละตัว", seen); fail += ["ชุดเทียบไม่มีตัวคุมที่ต่างกัน"] * int(len(set(seen[1].values())) < 3)
    print("SELFTEST", kind, "FAIL " + str(fail) if fail else "PASS"); return not fail


if __name__ == "__main__" and sys.argv[1:2] == ["--selftest"]: sys.exit(0 if selftest(sys.argv[2]) else 1)
