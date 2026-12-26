"""db1_noise.py — ราคาแกว่งปลอมขนาดเท่าปี 2003–2007 ทำให้สัญญาณ DB-1 หายกี่ส่วน และสร้างกำไรปลอมให้การเข้าสวนไหม
usage: db1_noise.py <โฟลเดอร์ tick> <ปี> [ปี…] | --selftest
(ก) ใส่ความเพี้ยนลงราคา 5 วินาทีจริง นับจำนวนครั้งและส่วนที่ตรงกับชุดเดิม ไม่ดูทิศ · (ข) กำไรปลอม: สุ่มเครื่องหมายของผลตอบแทนทุก 5 วินาทีก่อน ทิศจริงจึงถูกทำลาย ผลเฉลี่ยที่ถูกต้องคือ 0
ความเพี้ยน: อัตราช่องที่เพี้ยน, โอกาสค้างทางเดิมช่องถัดไป, ขนาด 0.05% + ส่วนหางเฉลี่ย 0.023% (จาก db1_spike.out)"""
import math, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import db1_shape as s
d, m = s.d, s.m; LEVEL = (("ไม่ใส่", 0, 0), ("แบบปี 2010", .00093, .24), ("แบบปี 2009", .0031, .35), ("แบบปี 2008", .0065, .33), ("แบบปี 2007", .021, .12), ("แบบปี 2003–2005", .063, .20)); NEAR = 12
# ปีต้นแบบ: อัตราช่องที่เพี้ยนเกิน 0.05%, โอกาสค้างทางเดิม, สัดส่วนของพวกนั้นที่เกิน 0.10% (db1_spike.out), น้ำหนัก
DONOR = {2003: (.05764, .20, .608 / 5.764, 5 / 12), 2004: (.06338, .20, .730 / 6.338, 1), 2005: (.06345, .20, .493 / 6.345, 1), 2006: (.03424, .14, .089 / 3.424, 1), 2007: (.02116, .12, .098 / 2.116, 1), 2008: (.00647, .33, .090 / .647, 1), 2009: (.00314, .35, .022 / .314, 1), 2010: (.00093, .24, .003 / .093, 1)}

def noise(g, n, rate, stay, tail=2.3e-4):
    """ตัวคูณราคาต่อช่อง: เพี้ยนใหม่ด้วยโอกาสที่ทำให้อัตรารวม = rate · ค้าง = ใช้ค่าเดิมต่อ"""
    if not rate: return np.ones(n)
    new, keep = g.random(n) < rate * (1 - stay), g.random(n) < stay; v = g.choice([-1., 1.], n) * (5e-4 + g.exponential(tail, n)); i = np.arange(n); last = np.maximum.accumulate(np.where(new, i, -1)); brk = np.maximum.accumulate(np.where(~keep & ~new, i, -1)); return 1 + np.where((last >= 0) & (last > brk), v[np.maximum(last, 0)], 0)

def donor(g, n, y):
    """ตัวคูณราคาต่อช่องของปีต้นแบบ y"""
    rate, stay, big, _ = DONOR[y]; return noise(g, n, rate, stay, 5e-4 / -math.log(big))

def run(k0, p0, x=None):
    """(ช่องเข้า, ผลเข้าสวน/ราคา ×3 จากราคาที่เห็น, เดียวกันแต่ออกและเข้าที่ราคาจริง x)"""
    g = np.arange(k0[0], k0[-1] + 1); q = np.searchsorted(k0, g, side="right") - 1; y = p0[q]; z = y if x is None else x[q]; r = np.diff(y); T = np.concatenate([[0], d.tstat(r)]); J = [j + 1 for j in d.enter(T, k0[q] == g) if j + 1 + m.HOLD[-1] < len(y)]; J = np.array(J, int); sd = -np.sign(T[J - 1]) if len(J) else np.zeros(0)
    return g[J], np.array([sd * (y[J + h] - y[J]) / y[J] for h in m.HOLD]).T, np.array([sd * (z[J + h] - z[J]) / z[J] for h in m.HOLD]).T

def year(a):
    k, p, _ = d.grid(os.path.join(a[0], f"XAUUSD_ticks_eet_{a[1]}.csv")); return work(k, p, int(a[1]))

def work(k, p, seed):
    cut = np.flatnonzero(np.diff(k) > d.GAP) + 1; o = {n: [[], [], []] for n, *_ in LEVEL}; base = None
    for n, rate, stay in LEVEL:
        g = np.random.default_rng(seed); e = noise(np.random.default_rng((seed, 7)), len(k), rate, stay)
        for k0, p0, e0 in zip(np.split(k, cut), np.split(p, cut), np.split(e, cut)):
            f = g.choice([-1., 1.], max(len(k0) - 1, 0))
            if len(k0) < 2 or k0[-1] - k0[0] <= m.V: continue
            o[n][0].append(run(k0, p0 * e0)[0]); q = p0[0] * np.exp(np.r_[0, np.cumsum(np.diff(np.log(p0)) * f)]); _, a, b = run(k0, q * e0, q); o[n][1].append(a); o[n][2].append(b)          # (ก) เก็บเฉพาะเวลา · (ข) เส้นที่สุ่มเครื่องหมายแล้ว
    return {n: [np.concatenate(x) if x else np.zeros(0) for x in v] for n, v in o.items()}

def report(Y, years):
    A = {n: [np.concatenate([y[n][i] for y in Y]) for i in range(3)] for n, *_ in LEVEL}; b = np.sort(A["ไม่ใส่"][0])
    for n, *_ in LEVEL:
        s0, f, tr = A[n]; near = lambda x, y: np.mean([np.abs(y[max(0, i - 1):i + 1] - v).min() <= NEAR for v, i in zip(x, np.searchsorted(y, x))]) if len(x) and len(y) else math.nan
        print(f"{n}: สัญญาณปีละ {len(s0) / years:.0f} · ยังเจอของเดิม {near(b, np.sort(s0)):.0%} · ในชุดใหม่ที่ตรงเดิม {near(s0, b):.0%}")
        if len(f) < 30: print(f"   ทิศถูกทำลาย: เหลือ {len(f)} ครั้ง น้อยเกินวัดกำไรปลอม"); continue
        print("   ทิศถูกทำลาย ผลเฉลี่ย ÷ แกว่ง (±2 ความคลาด) ถือ 5/15/30: จากราคาที่เห็น " + " ".join(f"{x.mean() / x.std():+.3f}±{2 / math.sqrt(len(x)):.3f}" for x in f.T) + " · จากราคาจริง " + " ".join(f"{x.mean() / x.std():+.3f}" for x in tr.T) + f" · {len(f)} ครั้ง")
    return A

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]:
        g = np.random.default_rng(1); e = noise(g, 400000, .063, .2) - 1; w = e != 0; same = (e[1:] == e[:-1])[w[:-1]].mean(); c = [abs(w.mean() - .063) < .004, abs(same - .2) < .02, abs((np.abs(e[w]) > .001).mean() - math.exp(-5 / 2.3)) < .02, (noise(g, 9, 0, 0) == 1).all()]
        n = 60 * 17280; k = np.arange(n) + 10 ** 7; v = np.exp(.5 * np.repeat(g.normal(size=n // 360), 360)); p = 1400 * np.exp(np.cumsum(g.normal(size=n) * 6e-5 * v)); R = work(k, p, 3); A = report([R], 1); x = A["ไม่ใส่"]; c += [len(x[0]) > 60, np.array_equal(x[1], x[2]), abs(x[1][:, 0].mean() / x[1][:, 0].std()) < 3 / math.sqrt(len(x[1])), len(A["แบบปี 2003–2005"][0]) < len(x[0])]
        print("SELFTEST", "PASS" if all(c) else f"FAIL {c} {w.mean():.4f} {same:.3f}"); sys.exit(not all(c))
    if len(sys.argv) < 3: sys.exit(__doc__)
    with ProcessPoolExecutor(3) as ex: report(list(ex.map(year, [(sys.argv[1], y) for y in sys.argv[2:]])), len(sys.argv) - 2)
