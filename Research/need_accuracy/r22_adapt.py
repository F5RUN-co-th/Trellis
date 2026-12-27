#!/usr/bin/env python3
"""r22_adapt — เลือกไม้เข้มตอนทุนน้อย แล้วเข้าถี่ขึ้นเมื่อทุนโต ทำให้ทุน $100 ได้ทั้งรอดและกำไรไหม · ราคาจำลองล้วน ไม่อ่านราคาจริง
โลก mix rare decay null จาก se_r20/se22b.py · สอนด้วยเฉลย 5 จุดทุก 5 ห้าปี วัดแปดปี ปีแรกใช้ตั้งเกณฑ์เท่านั้น เกณฑ์คัดมาจากปีก่อนหน้าเสมอ
ช่อง = ถือ 4 × จัดอันดับ 3 × คัด 4 · แต่ละช่องเก็บกำไรและจุดต่ำสุดรายสัปดาห์ · ตรวจทุนและเปลี่ยนช่องได้สัปดาห์ละครั้ง
นโยบาย(ทุน) = ช่องที่กำไรต่อปีสูงสุดในกลุ่มที่โอกาสล้างไม่เกิน 2% (2 × กำไรต่อไม้ × ทุน ÷ ความแปรปรวน ≥ 3.912) · ไม่มีช่องถึง = ช่องที่ใกล้สุด · ทุกช่องขาดทุน = ไม่เข้า
เลือกนโยบายจากชุดสุ่มครึ่งแรก วัดจากครึ่งหลัง · lot คงที่ 0.01 หรือเพิ่ม 0.01 ทุก $100
usage: r22_adapt.py selftest | run <โลก> <แรง> <seed> <ไฟล์ออก.npz> | sum <ไฟล์ npz ...>"""
import os
import sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "find", "se_r20")]
COST, NEED, WEEK, YEARS, PATHS = .39, 3.912, 6900, 5, 4000; HOLD, RANK, QS = (3, 5, 8, 15), ("แรง", "เงิน", "รอด"), (.03, .01, .003, .001)
CELLS = [(T, r, q) for T in HOLD for r in RANK for q in QS]


def weekly(at, pnl, w0, nw):
    """กำไรรวมและจุดต่ำสุดสะสมของแต่ละสัปดาห์ · ไม้นอกช่วง w0..w0+nw ไม่นับ"""
    W, D = np.zeros(nw), np.zeros(nw); wk = at // WEEK - w0
    for i in range(nw):
        c = np.cumsum(pnl[wk == i])
        if len(c): W[i], D[i] = c[-1], min(0., c.min())
    return W, D


def run(kind, amp, seed, out, test=8):
    import r20_label as R, r20_match as M, se22b as S
    p, mu = S.world(kind, amp, seed, R.TRAIN + test); X, v = R.features(p); end = R.TRAIN * M.Y
    a = np.arange(end + 240, len(p) - 61, 15); s = np.abs(M.train(X, v, p, end, 15, 15).predict(X[a], num_threads=1)); k = s >= np.quantile(s, .99); unit = 5.04 / (p[a[k] + 15] - p[a[k]]).std()
    at = np.arange(end + 240, len(p) - 61, 5); yr = np.minimum((at - end) // M.Y, test - 1); vd = v[at] * unit; s = M.train(X, v, p, end, 5, 5).predict(X[at], num_threads=1); e = np.abs(s) * 5 ** .5 * vd
    score = {"แรง": np.abs(s), "เงิน": e, "รอด": (e - COST) / vd ** 2}; w0 = (end + M.Y) // WEEK + 1; nw = (len(p) - 61) // WEEK - w0; Ws, Ds, st = [], [], []
    for T, r, q in CELLS:
        w = score[r]; cut = np.array([np.inf] + [np.quantile(w[yr == y - 1], 1 - q) for y in range(1, test)])[yr]; k = M.take(w - cut, at, T, 0); z = np.sign(s[k]) * (p[at[k] + T] - p[at[k]]) * unit - COST
        W, D = weekly(at[k], z, w0, nw); Ws.append(W); Ds.append(D); st.append((len(z), z.sum(), (z ** 2).sum(), test - 1))
    np.savez(out, W=np.array(Ws), D=np.array(Ds), st=np.array(st), tag=f"{kind} {amp}", seed=seed)


def policy(st, K):
    n, a, b, y = st.T; m = a / n; var = b / n - m * m; safe = 2 * m * K / var >= NEED
    if safe.any(): return int(np.where(safe, a / y, -np.inf).argmax())
    j = int((m / var).argmax()); return j if m[j] > 0 else -1


GRID = np.concatenate([np.arange(5, 400, 5), np.arange(400, 5001, 50)]).astype(float)


def paths(W, D, table, lots, seed=1, n=PATHS, block=4):
    """ทุนเริ่ม $100 ห้าปี สุ่มช่วงละ 4 สัปดาห์ · table = ช่องของแต่ละทุนใน GRID → โอกาสล้าง, กำไรเฉลี่ยต่อปี, ทุนกลาง, ทุนแย่สุด 5%, ไม้ไม่นับ"""
    g = np.random.default_rng(seed); nw = W.shape[1]; steps = round(YEARS * 252 * 1380 / WEEK); K = np.full(n, 100.); dead = np.zeros(n, bool)
    W = np.vstack([W, np.zeros(nw)]); D = np.vstack([D, np.zeros(nw)])   # ช่อง -1 = ไม่เข้า
    for t in range(steps):
        i = g.integers(0, nw - block + 1, n) if t % block == 0 else i + 1
        L = np.maximum(1, K // 100) if lots else 1.; c = table[np.clip(np.searchsorted(GRID, K / L, side="right") - 1, 0, len(GRID) - 1)]
        low = K + L * D[c, i]; new = K + L * W[c, i]; hit = ~dead & (low <= 0); dead |= hit; K = np.where(dead, 0., new)
    return dead.mean(), (K.mean() - 100) / YEARS, np.median(K), np.quantile(K, .05)


def summary(files):
    D = {}
    for f in files: z = np.load(f); D.setdefault(str(z["tag"]), {})[int(z["seed"])] = {k: z[k] for k in ("W", "D", "st")}
    tables = {}
    for w, d in D.items():
        A = sorted(d)[:len(d) // 2]; st = sum(d[s]["st"] for s in A); tables[w] = np.array([policy(st, K) for K in GRID])
    name = lambda j: "ไม่เข้า" if j < 0 else "ถือ {} {} {:g}%".format(CELLS[j][0], CELLS[j][1], CELLS[j][2] * 100)
    for w, t in tables.items(): print(f"นโยบายจาก {w} · ทุน " + " · ".join(f"${K}: {name(t[np.searchsorted(GRID, K)])}" for K in (50, 100, 200, 400, 800, 1600)))
    print("\nผลจากชุดสุ่มครึ่งหลัง · โอกาสล้างใน 5 ปี · กำไรเฉลี่ยต่อปี · เป้า: ล้างไม่เกิน 2% และกำไรอย่างน้อย $132.5 ต่อปี")
    for w, d in D.items():
        B = sorted(d)[len(d) // 2:]
        for src in dict.fromkeys((w, "mix 0.08")):
            if src not in tables: continue
            t = tables[src]; fix = np.full(len(GRID), t[np.searchsorted(GRID, 100)])
            for lab, tab, lots in (("ช่องเดียว lot 0.01", fix, 0), ("ปรับตามทุน lot 0.01", t, 0), ("ช่องเดียว เพิ่ม lot", fix, 1), ("ปรับตามทุน เพิ่ม lot", t, 1)):
                r = np.array([paths(d[s]["W"], d[s]["D"], tab, lots) for s in B]); m = r.mean(0)
                print(f"{w} · นโยบายจาก {src} · {lab}: ล้าง {m[0]:.1%} (รายชุด {' '.join(f'{x:.1%}' for x in r[:, 0])}) · ${m[1]:+.0f} ต่อปี (รายชุด {' '.join(f'{x:+.0f}' for x in r[:, 1])}) · ทุนกลาง ${m[2]:.0f} · แย่สุด 5% ${m[3]:.0f} · ได้ทั้งสองเป้า {int(((r[:, 0] <= .02) & (r[:, 1] >= 132.5)).sum())} จาก {len(B)}")


def selftest():
    from math import erf, exp, sqrt
    N = lambda x: .5 * (1 + erf(x / sqrt(2)))
    W, D = weekly(np.array([0, 10, 6900, 6905, 13800]), np.array([-3., 5., 1., -4., 9.]), 0, 2); assert W.tolist() == [2., -3.] and D.tolist() == [-3., -3.]
    st = np.array([[100, 10., 100., 1], [1000, 50., 9000., 1], [1000, -5., 9000., 1]]); assert policy(st, 100.) == 0 and policy(st, 400.) == 1 and policy(st[2:], 100.) == -1 and policy(st[1:2], 10.) == 0
    g = np.random.default_rng(3); m, s = .4, 8.; w = g.normal(size=20000); w = m + s * (w - w.mean()) / w.std(); T = round(YEARS * 252 * 1380 / WEEK); full = np.zeros(len(GRID), int)
    r = paths(w[None], np.minimum(w, 0)[None], full, 0, block=1, n=20000); b = 100 + .5826 * s; v = s * sqrt(T); want = N((-b - m * T) / v) + exp(-2 * m * b / s ** 2) * N((-b + m * T) / v)
    print(f"โอกาสล้าง จำลอง {r[0]:.4f} สูตร {want:.4f} · กำไรต่อปี {r[1]:.2f} สูตรเมื่อไม่หยุดตอนล้าง {m * T / YEARS:.2f}"); assert abs(r[0] - want) < .015
    z = paths(np.full((1, 60), 100.), np.zeros((1, 60)), full, 1, n=5); assert z[0] == 0 and z[1] > 1e6                   # เพิ่ม lot ทบต้น
    z = paths(np.array([[-60.] * 60]), np.array([[-60.] * 60]), full, 0, n=5); assert z[0] == 1 and z[2] == 0               # ล้างแล้วทุนเป็นศูนย์และไม่ฟื้น
    assert paths(np.full((1, 60), 5.), np.zeros((1, 60)), np.full(len(GRID), -1), 0, n=5)[1] == 0                          # ไม่เข้า = ทุนคงเดิม
    print("PASS")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["selftest"]: selftest()
    elif a[:1] == ["run"] and len(a) == 5: run(a[1], float(a[2]), int(a[3]), a[4])
    elif a[:1] == ["sum"] and len(a) > 1: summary(a[1:])
    else: sys.exit(__doc__)
