#!/usr/bin/env python3
"""r22_adapt — เลือกไม้เข้มตอนทุนน้อย แล้วเข้าถี่ขึ้นหรือเพิ่ม lot เมื่อทุนโต ทำให้ทุน $100 ได้ทั้งรอดและกำไรไหม · ราคาจำลองล้วน ไม่อ่านราคาจริง
โลก mix rare decay null จาก se_r20/se22b.py · สอนด้วยเฉลย 5 จุดทุก 5 ห้าปี วัดแปดปี ปีแรกใช้ตั้งเกณฑ์เท่านั้น เกณฑ์คัดมาจากปีก่อนหน้าเสมอ
ช่อง = ถือ 4 × จัดอันดับ 3 × คัด 4 · เก็บกำไรและจุดต่ำสุดรายสัปดาห์ · ตรวจทุนและเปลี่ยนช่องหรือ lot สัปดาห์ละครั้ง · lot เริ่ม 0.01 เสมอ
นโยบาย(ทุน) = ช่อง (และ lot) ที่ขอบล่างของกำไรต่อปีสูงสุด ในกลุ่มที่ 2 × ขอบล่างของกำไรต่อไม้ × ทุน ÷ (lot × ความแปรปรวน) ≥ 3.912 (ล้างไม่เกิน 2%)
ขอบล่าง = ค่ากลาง − z × ความคลาด · ไม่มีช่องถึง = ช่องที่ใกล้สุดซึ่งขอบล่างเป็นบวก · ไม่มีเลย = ไม่เข้า
seed 201–208 = ชุดเลือก · 211 ขึ้นไป = ชุดวัด · "เลือกจากชุดเดียว" = ชุดวัดแต่ละชุดใช้นโยบายจากชุดวัดก่อนหน้า (7 ปี ใกล้ข้อมูลทอง)
usage: r22_adapt.py selftest | run <โลก> <แรง> <seed> <ไฟล์ออก.npz> | sum <ไฟล์ npz ...>"""
import os
import sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "find", "se_r20")]
COST, NEED, WEEK, YEARS, PATHS, MAXLOT, GOAL = .39, 3.912, 6900, 5, 4000, 50, 132.5; HOLD, RANK, QS = (3, 5, 8, 15), ("แรง", "เงิน", "รอด"), (.03, .01, .003, .001)
CELLS = [(T, r, q) for T in HOLD for r in RANK for q in QS]; ZS = (1.645, 0., 3.08)   # ตัวแรกใช้ตัดสิน · 3.08 = 5% หาร 48 ช่อง
GRID = np.concatenate([np.arange(5, 400, 5), np.arange(400, 5001, 50)]).astype(float); at_k = lambda K: np.clip(np.searchsorted(GRID, K, side="right") - 1, 0, len(GRID) - 1)


def weekly(at, pnl, w0, nw):
    """กำไรรวมและจุดต่ำสุดสะสมของแต่ละสัปดาห์ · ไม้นอกช่วง w0..w0+nw ไม่นับ"""
    W, D = np.zeros(nw), np.zeros(nw); wk = at // WEEK - w0
    for i in range(nw):
        c = np.cumsum(pnl[wk == i])
        if len(c): W[i], D[i] = c[-1], min(0., c.min())
    return W, D


def cells(money, s, vd, at, end, Y, test):
    """money = ราคาทุกนาทีเป็นดอลลาร์ · s = แรงที่ทาย · vd = ความแกว่งต่อนาทีเป็นดอลลาร์ → กำไรรายสัปดาห์, จุดต่ำสุด, (ไม้ ผลรวม ผลรวมกำลังสอง ปี) ทุกช่อง"""
    from r20_match import take
    yr = np.minimum((at - end) // Y, test - 1); e = np.abs(s) * 5 ** .5 * vd; score = {"แรง": np.abs(s), "เงิน": e, "รอด": (e - COST) / vd ** 2}; w0 = (end + Y) // WEEK + 1; nw = (len(money) - 61) // WEEK - w0; Ws, Ds, st = [], [], []
    for T, r, q in CELLS:
        w = score[r]; cut = np.array([np.inf] + [np.quantile(w[yr == y - 1], 1 - q) for y in range(1, test)])[yr]; k = take(w - cut, at, T, 0); z = np.sign(s[k]) * (money[at[k] + T] - money[at[k]]) - COST
        W, D = weekly(at[k], z, w0, nw); Ws.append(W); Ds.append(D); st.append((len(z), z.sum(), (z ** 2).sum(), test - 1))
    return np.array(Ws), np.array(Ds), np.array(st)


def run(kind, amp, seed, out, test=8):
    import r20_label as R, r20_match as M, se22b as S
    p, mu = S.world(kind, amp, seed, R.TRAIN + test); X, v = R.features(p); end = R.TRAIN * M.Y
    a = np.arange(end + 240, len(p) - 61, 15); s = np.abs(M.train(X, v, p, end, 15, 15).predict(X[a], num_threads=1)); k = s >= np.quantile(s, .99); unit = 5.04 / (p[a[k] + 15] - p[a[k]]).std()
    at = np.arange(end + 240, len(p) - 61, 5); s = M.train(X, v, p, end, 5, 5).predict(X[at], num_threads=1); W, D, st = cells(p * unit, s, v[at] * unit, at, end, M.Y, test)
    np.savez(out, W=W, D=D, st=st, tag=f"{kind} {amp}", seed=seed)


def policy(st, z, maxlot):
    """→ ช่องและ lot ของแต่ละทุนใน GRID · ช่อง -1 = ไม่เข้า"""
    n, a, b, y = st.T; n1 = np.maximum(n, 2); m = a / n1; var = np.maximum(b / n1 - m * m, 1e-9); lo = np.where(n > 1, m - z * np.sqrt(var / n1), -np.inf); T, L = [], []
    lots = np.arange(1, maxlot + 1)[:, None]; gain = lots * lo * n / y; edge = 2 * lo / (lots * var); near = int((lo / var).argmax()); near = near if lo[near] > 0 else -1
    for K in GRID:
        ok = edge * K >= NEED
        if ok.any(): i, j = np.unravel_index(np.where(ok, gain, -np.inf).argmax(), ok.shape); T.append(j); L.append(i + 1)
        else: T.append(near); L.append(1)
    return np.array(T), np.array(L)


def paths(W, D, tab, lot, seed=1, n=PATHS, block=4):
    """ทุนเริ่ม $100 ห้าปี สุ่มช่วงละ 4 สัปดาห์ติดกัน · tab, lot = ช่องและ lot ของแต่ละทุนใน GRID → โอกาสล้าง, กำไรเฉลี่ยต่อปี, กำไรกลางต่อปี, ทุนแย่สุด 5%"""
    g = np.random.default_rng(seed); nw = W.shape[1]; steps = round(YEARS * 252 * 1380 / WEEK); K = np.full(n, 100.); dead = np.zeros(n, bool); W = np.vstack([W, np.zeros(nw)]); D = np.vstack([D, np.zeros(nw)])
    for t in range(steps):
        i = g.integers(0, nw - block + 1, n) if t % block == 0 else i + 1
        j = at_k(K); c, L = tab[j], lot[j]; hit = ~dead & (K + L * D[c, i] <= 0); dead |= hit; K = np.where(dead, 0., K + L * W[c, i])
    return dead.mean(), (K.mean() - 100) / YEARS, (np.median(K) - 100) / YEARS, np.quantile(K, .05)


def plans(st, z):
    """สี่แบบ · ช่องเดียว = ช่องที่นโยบายเลือกที่ทุน $100 ใช้ตลอด · ช่องเดียวเพิ่ม lot = 0.01 ทุก $100"""
    t, one = policy(st, z, 1); J, L = policy(st, z, MAXLOT); fix = np.full(len(GRID), t[at_k(100.)])
    return {"ช่องเดียว": (fix, one), "ช่องเดียวเพิ่ม lot": (fix, np.maximum(1, GRID // 100).astype(int)), "ปรับช่องตามทุน": (t, one), "ปรับช่องและ lot": (J, L)}


MAIN, SIDE = "ช่องเดียว", "ช่องเดียวเพิ่ม lot"; NEED_FILES = {"mix 0.08": 242, "rare 0.065": 218, "decay 0.05": 218, "null 0.0": 218}; ms = lambda x: (x.mean(), 1.96 * x.std(ddof=1) / len(x) ** .5)


def verdict(r, b, enter, base=MAIN):
    """r, b = ผลรายชุดของแบบใหม่และตัวเทียบ [ล้าง, เฉลี่ย, กลาง] · enter = มีชุดใดที่นโยบายตัดสินใจเข้าไหม · เกณฑ์ใน r22_plan.md §4"""
    if not enter: return "ไม่เข้า"
    u, ue = ms(r[:, 0]); g, ge = ms(r[:, 2]); du, due = ms(r[:, 0] - b[:, 0]); dg, dge = ms(r[:, 2] - b[:, 2])
    if u + ue <= .02 and g >= GOAL: return "แก้ทางตันได้ในโลกนี้"
    if dg - dge > 0 and du + due <= .02:
        if g <= 0: return f"เสียน้อยกว่า{base}แต่ยังขาดทุน"
        return f"ช่วยเทียบ{base} " + ("และล้างไม่เกิน 2% แต่กำไรไม่ถึง" if u + ue <= .02 else "แต่ยังล้างเกินหรือยืนยันไม่ได้ว่าไม่เกิน 2%")
    if dg + dge <= 0 or du - due > .02: return f"ไม่ช่วยเทียบ{base}"
    return f"ยังบอกไม่ได้เทียบ{base}"


def complete(D):
    """ไฟล์ต้องครบ: ทุกโลกมีชุดเลือก 201–208 และชุดวัด 211 ถึงเลขที่กำหนด ไม่ขาดไม่เกิน"""
    return {w: sorted(d) for w, d in D.items()} == {w: [*range(201, 209), *range(211, e + 1)] for w, e in NEED_FILES.items()}


def summary(files):
    D = {}
    for f in files: z = np.load(f); D.setdefault(str(z["tag"]), {})[int(z["seed"])] = {k: z[k] for k in ("W", "D", "st")}
    if not complete(D): sys.exit(f"ไฟล์ไม่ครบ: { {w: len(d) for w, d in D.items()} }")
    name = lambda j: "ไม่เข้า" if j < 0 else "ถือ {} {} {:g}%".format(CELLS[j][0], CELLS[j][1], CELLS[j][2] * 100)
    for w, d in D.items():
        A, B = [s for s in sorted(d) if s <= 208], [s for s in sorted(d) if s > 208]; pool = sum(d[s]["st"] for s in A)
        for z in ZS:
            for lab, src in ((f"เลือกจาก {len(A)} ชุด", {s: pool for s in B}), ("เลือกจากชุดเดียว", {s: d[B[i - 1]]["st"] for i, s in enumerate(B)})):
                judge = w == "mix 0.08" and z == ZS[0] and src[B[0]] is pool
                P = {s: plans(src[s], z) for s in B}; R = {k: np.array([paths(d[s]["W"], d[s]["D"], *P[s][k]) for s in B]) for k in next(iter(P.values()))}; inn = {k: np.mean([(P[s][k][0] >= 0).any() for s in B]) for k in R}
                print(f"\n== {w} · z {z} · {lab} · ชุดวัด {len(B)} · {'*** ใช้ตัดสิน ***' if judge else 'ประกอบ'} · ตัดสินใจเข้า {inn[MAIN]:.0%} ของชุด")
                if src[B[0]] is pool: [print(f"   {k}: " + " · ".join(f"${K} {name(P[B[0]][k][0][at_k(K)])} ×{P[B[0]][k][1][at_k(K)]}" for K in (50, 100, 200, 400, 800, 1600))) for k in R if k not in (MAIN, SIDE)]
                for k, r in R.items():
                    (u, ue), (m, me), (g, ge) = ms(r[:, 0]), ms(r[:, 1]), ms(r[:, 2]); print(f"   {k}: ล้าง {u:.1%} ±{ue:.1%} (ชุดแย่สุด {r[:, 0].max():.1%}) · กำไรต่อปี กลาง ${g:.0f} ±{ge:.0f} เฉลี่ย ${m:.0f} ±{me:.0f} · ทุนแย่สุด 5% ${r[:, 3].mean():.0f}")
                    for base in ([MAIN] if k != MAIN else []) + ([SIDE] if k == "ปรับช่องและ lot" else []): b = R[base]; du, dg = ms(r[:, 0] - b[:, 0]), ms(r[:, 2] - b[:, 2]); print(f"      {'หลัก' if base == MAIN else 'เสริม'} ต่างจาก{base}: ล้าง {du[0]:+.1%} ±{du[1]:.1%} กำไรกลาง {dg[0]:+.0f} ±{dg[1]:.0f} → {verdict(r, b, inn[k] > 0, base)}", flush=True)


def selftest():
    from math import erf, exp, sqrt
    N = lambda x: .5 * (1 + erf(x / sqrt(2))); g = np.random.default_rng(3); flat = np.zeros(len(GRID), int); one = flat + 1
    W, D = weekly(np.array([0, 10, 6900, 6905, 13800]), np.array([-3., 5., 1., -4., 9.]), 0, 2); assert W.tolist() == [2., -3.] and D.tolist() == [-3., -3.]
    st = np.array([[100, 10., 100., 1], [1000, 50., 9000., 1], [1000, -5., 9000., 1]]); t, L = policy(st, 0, 1); assert t[at_k(100)] == 0 and t[at_k(400)] == 1 and L.max() == 1
    assert policy(st[2:], 0, 1)[0].max() == -1 and policy(st[1:2], 0, 1)[0][at_k(10)] == 0 and policy(st, 1.645, 1)[0].max() == -1, "ขอบล่างติดลบต้องไม่เข้า"
    t, L = policy(np.array([[1000, 300., 1090., 1.]]), 0, 50); K = GRID[at_k(1000)]; assert L[at_k(1000)] == min(50, int(2 * .3 * K / NEED)), "lot ต้องสูงสุดใต้เส้น"
    m, s = .4, 8.; w = g.normal(size=20000); w = m + s * (w - w.mean()) / w.std(); T = 252; r = paths(w[None], np.minimum(w, 0)[None], flat, one, block=1, n=20000); b = 100 + .5826 * s; v = s * sqrt(T); want = N((-b - m * T) / v) + exp(-2 * m * b / s ** 2) * N((-b + m * T) / v)
    print(f"โอกาสล้าง จำลอง {r[0]:.4f} สูตร {want:.4f}"); assert abs(r[0] - want) < .015
    z = paths(np.array([[-60.] * 60]), np.array([[-60.] * 60]), flat, one, n=5); assert z[0] == 1 and z[2] == -20                     # ล้างแล้วไม่ฟื้น
    assert paths(np.full((1, 60), 5.), np.zeros((1, 60)), flat - 1, one, n=5)[1] == 0                                                 # ไม่เข้า = ทุนคงเดิม
    assert abs(paths(np.tile([1., -1.], 30)[None], np.zeros((1, 60)), flat, one, n=50)[1]) < 1e-9, "ช่วงสุ่มต้องไล่สัปดาห์ติดกัน"
    j = np.where(GRID >= 150, 1, 0); z = paths(np.array([[10.] * 60, [1.] * 60]), np.zeros((2, 60)), j, np.where(GRID >= 150, 2, 1), n=3); assert abs(z[1] * 5 - (50 + 247 * 2)) < 1e-9, "เลือกช่องและ lot จากทุนจริง"
    Y, n = 6900 * 20, 6900 * 60; at = np.arange(240, n - 61, 5); s = g.normal(size=len(at)); s[at >= 2 * Y] *= 10; step = g.normal(size=n) * .3; money = np.cumsum(step); vd = np.full(len(at), .3)
    W, D, st = cells(money, s, vd, at, 0, Y, 3); i = CELLS.index((3, "แรง", .001)); assert st[i, 0] > 10 * .001 * len(at), "เกณฑ์ต้องมาจากปีก่อน"
    i = CELLS.index((3, "แรง", .03)); gross = st[i, 1] / st[i, 0] + COST; assert abs(gross) < 4 * .52 / st[i, 0] ** .5, "ทายสุ่มต้องไม่ได้กำไร"
    s = np.sign(money[at + 3] - money[at]) * np.abs(s); assert cells(money, s, vd, at, 0, Y, 3)[2][i, 1] > 0 > cells(money, -s, vd, at, 0, Y, 3)[2][i, 1], "ทิศต้องมาจากที่ทาย"
    h = lambda *m: np.tile(np.array(m, float), (8, 1)) + g.normal(size=(8, 3)) * [.001, 1, 1]; y = np.tile([.01, 20., 20.], (8, 1)); o = np.zeros((8, 3))
    assert verdict(o, o, False) == "ไม่เข้า" and verdict(h(.01, 60, 200), y, True).startswith("แก้") and "กำไรไม่ถึง" in verdict(h(.01, 60, 50), y, True) and "ล้างเกิน" in verdict(h(.05, 60, 50), y + [.04, 0, 0], True)
    assert verdict(h(.6, -10, -10), h(.9, -20, -20), True).startswith("เสียน้อยกว่า") and verdict(y + [.05, 0, 0], y, True).startswith("ไม่ช่วย") and verdict(y, y, True).startswith("ไม่ช่วย") and SIDE in verdict(y, y, True, SIDE)
    x = y + np.outer(np.tile([-30., 40.], 4), [0, 1, 1]); assert verdict(x, y, True).startswith("ยังบอกไม่ได้"), "ผลต่างที่อยู่ในความคลาดต้องยังบอกไม่ได้"
    z = paths(np.zeros((1, 60)), np.full((1, 60), -60.), flat, one * 2, n=5); assert z[0] == 1 and paths(np.zeros((1, 60)), np.full((1, 60), -60.), flat, one, n=5)[0] == 0, "จุดต่ำสุดต้องคูณ lot"
    full = {w: {s: 0 for s in [*range(201, 209), *range(211, e + 1)]} for w, e in NEED_FILES.items()}; assert complete(full); full["mix 0.08"].pop(230); assert not complete(full)
    print("PASS")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["selftest"]: selftest()
    elif a[:1] == ["run"] and len(a) == 5: run(a[1], float(a[2]), int(a[3]), a[4])
    elif a[:1] == ["sum"] and len(a) > 1: summary(a[1:])
    else: sys.exit(__doc__)
