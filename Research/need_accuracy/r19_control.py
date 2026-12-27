#!/usr/bin/env python3
"""r19_control — ถ้าคุมไม้ด้วยกติกาตามทุนแบบหนึ่ง (เข้า ถือต่อ กลับฝั่ง ออก ตามสัญญาณและทุน · ไม่ใช่กติกาที่ดีที่สุดเท่าที่เป็นไปได้) แรงของสัญญาณที่ทุน $100 ต้องใช้ลดลงเท่าไร เทียบกับเข้าแล้วออกตามเวลา
คณิตศาสตร์และเลขสุ่มล้วน ไม่อ่านราคา · สัญญาณ x เป็น AR(1) แจกแจงปกติ ตัดสินใจทุก 15 นาที · ผลตอบแทน 15 นาทีถัดไป = SIG × (r·x + √(1−r²)·สุ่ม) · 1 ออนซ์คงที่ ทุนหมด = หยุด
แบบคุม: ผลบวกสุทธิปรับความเสี่ยง r·SIG·x − κ·SIG²/2 − ต้นทุนเมื่อเปลี่ยนฝั่ง · κ = a × 3.912 ÷ ทุนที่มี (exp(−κ·ทุน) = 2%)
แบบเดิม: เข้าเมื่อ |x| เกินเส้นตามทุน ออกเมื่อครบ H นาที ห้ามต่อไม้ · เลือก H และ a ที่ดีที่สุดให้แบบเดิมด้วย เพื่อไม่ลำเอียงเข้าข้างแบบใหม่
usage: r19_control.py --selftest | run|front <r> <ครึ่งชีวิตของสัญญาณ นาที> <ต้นทุนต่อรอบ $> [จำนวนเส้นทาง]"""
import sys
import numpy as np
SIG, C0, YEARS, PER = 41.32 / 92 ** .5, 100., 5, 92 * 252; X = np.linspace(-6, 6, 241); K = np.geomspace(3.912 / 6000, 3.912 / 20, 40); SEED = 20261230; HOLDS = (1, 2, 4, 8, 12, 16, 24)


def policy(r, phi, cost, kap):
    """→ ตำแหน่งที่ดีที่สุด [ตำแหน่งเดิม 0/1/2 = −1/0/+1, x] ของค่าเฉลี่ยระยะยาว"""
    d = X[1] - X[0]; s = max(1 - phi * phi, 1e-6) ** .5; T = np.exp(-.5 * ((X[None] - phi * X[:, None]) / s) ** 2); T /= T.sum(1, keepdims=True); pos = np.array([-1, 0, 1])
    gain = r * SIG * X[None] * pos[:, None] - kap * SIG ** 2 / 2 * pos[:, None] ** 2; V = np.zeros((3, len(X))); move = cost / 2 * np.abs(pos[:, None] - pos[None])
    for _ in range(6000):
        Q = gain + V @ T.T; A = Q[None] - move[:, :, None]; W = A.max(1); W -= W[1, len(X) // 2]
        if np.abs(W - V).max() < 1e-7: break
        V = W
    return A.argmax(1)


def tables(r, phi, cost): return np.array([policy(r, phi, cost, k) for k in K])


def walk(r, phi, cost, a, how, n, seed, hold=1):
    """→ (ทุนปลายทาง, ล้างไหม, จำนวนรอบต่อปี) · how = ตารางของแบบคุม หรือ None = แบบเดิมถือ hold ช่อง"""
    q = np.random.default_rng(seed); x = q.normal(size=n); C = np.full(n, C0); p = np.zeros(n, int); live = np.ones(n, bool); left = np.zeros(n, int); turn = 0.; s = (1 - phi * phi) ** .5; w = (1 - r * r) ** .5
    dur = sum(phi ** i for i in range(hold)); row = np.arange(n)
    for _ in range(YEARS * PER):
        kap = np.clip(a * 3.912 / np.maximum(C, 1), K[0], K[-1])
        if how is not None: new = how[np.rint((np.log(kap / K[0]) / np.log(K[1] / K[0]))).astype(int), p + 1, np.clip(np.rint((x + 6) / .05), 0, 240).astype(int)] - 1
        else:
            go = r * SIG * np.abs(x) * dur > kap * SIG ** 2 * hold / 2 + cost; new = np.where(left > 0, p, np.where(go, np.sign(x).astype(int), 0)); fresh = (left == 0) & (new != 0); left = np.where(fresh, hold, left) - (new != 0)
            paid = np.where(fresh, cost, 0.)
        new = np.where(live, new, 0)
        if how is not None: paid = cost / 2 * np.abs(new - p)
        paid = np.where(live, paid, 0.); turn += paid.sum(); C = C + new * SIG * (r * x + w * q.normal(size=n)) - paid; p = new; live &= C > 0; C = np.where(live, C, np.minimum(C, 0.)); x = phi * x + s * q.normal(size=n)
        if how is None: p = np.where(left > 0, p, 0)
    return C, ~live, turn / max(cost, 1e-9) / n / YEARS


def score(C, dead): return f"ล้าง {dead.mean():.1%} · ไม่โต {(C <= C0).mean():.0%} · ถึง $762 {(C >= C0 + 132.5 * YEARS).mean():.0%}"


def run(r, half, cost, n=1000):
    phi = .5 ** (15 / half); P = tables(r, phi, cost); best = {}
    for name, how, holds in (("แบบเดิม", None, HOLDS), ("แบบคุม", P, (1,))):
        for h in holds:
            for a in (.15, .25, .4, .7, 1.):
                C, dead, t = walk(r, phi, cost, a, how, n, SEED, h); v = (C.mean() - C0, dead.mean(), t, h, a)
                if v[1] <= .02 and (name not in best or v[0] > best[name][0]): best[name] = v
        if name in best:      # วัดซ้ำด้วยเลขสุ่มชุดใหม่ เพราะเลือกค่าจากชุดแรก
            _, _, _, h, a = best[name]; C, dead, t = walk(r, phi, cost, a, how, n, SEED + 1, h); print(f"r {r} ครึ่งชีวิต {half:.0f} นาที ต้นทุน ${cost}: {name} · กำไรเฉลี่ย ${(C.mean() - C0) / YEARS:.0f} ต่อปี กลาง ${(np.median(C) - C0) / YEARS:.0f} · {score(C, dead)} · {t:.0f} รอบต่อปี · " + (f"ถือ {h * 15} นาที " if how is None else "") + f"a {a}", flush=True)
        else: print(f"r {r} ครึ่งชีวิต {half:.0f} นาที ต้นทุน ${cost}: {name} · ไม่มีค่าใดล้างไม่เกิน 2%", flush=True)



def front(r, half, cost, n=1000):
    """แบบคุมทุกค่าความระวัง ไม่เลือกค่าใด · "ไม่โต" = ครบห้าปีแล้วทุนไม่เกินทุนเริ่ม นับรวมพอร์ตที่ไม่เทรดและพอร์ตที่เหลือน้อยจนหยุดเทรดเอง"""
    phi = .5 ** (15 / half); P = tables(r, phi, cost)
    for a in (.15, .25, .4, .7, 1., 1.5, 2.5):
        C, dead, t = walk(r, phi, cost, a, P, n, SEED + 2); q = np.quantile(C, (.05, .25, .5)); print(f"r {r} ครึ่งชีวิต {half:.0f} ต้นทุน ${cost} a {a}: {score(C, dead)} · ทุนปลายทาง 5% ${q[0]:.0f} 25% ${q[1]:.0f} กลาง ${q[2]:.0f} · เฉลี่ย ${(C.mean() - C0) / YEARS:.0f} ต่อปี · {t:.0f} รอบต่อปี", flush=True)

def selftest():
    bad = []; T = lambda n, c: (print(("PASS " if c else "FAIL ") + n), c or bad.append(n)); mid = len(X) // 2
    T("ไม่มีแรง = ไม่เทรด", (policy(0., .8, .39, .01)[1] == 1).all()); A = policy(.1, .8, .39, .02); T("สมมาตรสองฝั่ง", (A[1] == 2 - A[1][::-1]).all() and (A[2] == 2 - A[0][::-1]).all())
    k = .01; Z = policy(.1, 0., 1e-9, k)[1]; T("ไม่มีต้นทุน เส้นเข้า = κ·SIG/2r", abs(X[Z == 2].min() - k * SIG / .2) <= .051)
    T("มีต้นทุน เส้นออกต่ำกว่าเส้นเข้า", X[A[2] == 2].min() < X[A[1] == 2].min()); B = policy(.1, .95, .39, .02); T("สัญญาณอยู่นาน เส้นเข้าต่ำลง", X[B[1] == 2].min() < X[A[1] == 2].min())
    global YEARS; y, YEARS = YEARS, 1; one = np.full((len(K), 3, len(X)), 2); C, d, _ = walk(0., .5, 0., 1., one, 4000, 1); from math import erf; sd = SIG * PER ** .5; want = 2 * (1 - .5 * (1 + erf(100 / sd / 2 ** .5))); T(f"ถือตลอดไม่มีแรง ล้าง {d.mean():.3f} สูตร {want:.3f}", abs(d.mean() - want) < .03)
    C, d, t = walk(0., .5, .39, 1., None, 200, 1, 2); T("แบบเดิมไม่มีแรง = ไม่เทรด", t == 0 and (C == C0).all() and "ไม่โต 100%" in score(C, d)); YEARS = y; print("SELFTEST", "FAIL " + str(bad) if bad else "PASS"); return bool(bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]: sys.exit(selftest())
    if a[:1] == ["run"] and len(a) in (4, 5): run(float(a[1]), float(a[2]), float(a[3]), *map(int, a[4:]))
    elif a[:1] == ["front"] and len(a) in (4, 5): front(float(a[1]), float(a[2]), float(a[3]), *map(int, a[4:]))
    else: sys.exit(__doc__)
