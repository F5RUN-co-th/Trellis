"""r29 แถว 315: กี่ส่วนของช่องทั้งหมดมีกำไรจริงเกินต้นทุน · แผน r29_math.md หัวข้อ 6 · ตอบเป็นช่วง 95% · usage: hidden.py --selftest <เริ่ม> <จบ>
หน่วยแรง (กำไร ÷ ความแกว่งต่อไม้) · คำถามของช่อง: แรงก่อนต้นทุน > ต้นทุน ÷ ความแกว่ง · ช่องซ้ำกันจึงคิดความคลาดจากการสุ่มเครื่องหมายรายวันพร้อมกันทุกช่อง
วิธีหาช่วง: สัดส่วน π ที่ "ถ้าจริงแล้วยังให้จำนวนช่องที่เด่นเท่าที่เห็นได้" · ตัวนับ = จำนวนช่องที่ (ผลสุทธิ ÷ ความคลาด) เกิน 0, 1, 2, 3 · ฝังกำไรขนาดต่างๆ ลงบนผลสุ่มแล้วเทียบ"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
GR = np.linspace(-1, 1, 401); SIZES = (.5, 1.); CUTS = (1., 2., 3.); PI = np.r_[0., np.geomspace(.001, .5, 28)]


def npmle(g, s, reach=1., it=200):
    """สัดส่วนของแรงแต่ละค่าแบบไม่กำหนดรูป (pop.py) · reach = ช่วงที่เป็นไปได้"""
    G = GR * reach; L = np.exp(-.5 * ((g[:, None] - G) / s[:, None]) ** 2) / s[:, None]; p = np.full(len(G), 1 / len(G))
    for _ in range(it): r = L * p; p = (r / np.maximum(r.sum(1, keepdims=True), 1e-300)).mean(0)
    return G, p


def count(z): return np.stack([(z > c).sum(-1) for c in CUTS], -1)


def interval(day, se, sd, need, z, size, draws=1000, seed=6, level=.05):
    """day = ผลรวมรายวันหักค่าเฉลี่ยแล้วหารความคลาด (วัน × ช่อง) · z = (กำไรสุทธิ ÷ ความคลาด) ที่เห็น · size = กำไรสุทธิของช่องที่ดี เป็นดอลลาร์ · → (ต่ำ, สูง) ของสัดส่วนช่องที่กำไร size
    ช่องที่เหลือกำไรสุทธิ = −ต้นทุน (ไม่มีแรง) · เหตุร้ายสุดของตัวนับสามตัว แบ่งความผิดพลาดด้วยการสุ่มเดียวกัน (max ของอันดับ)"""
    g = np.random.default_rng(seed); n, M = day.shape; e = (g.integers(0, 2, (draws, n), dtype=np.int8) * 2. - 1).astype(np.float32) @ day.astype(np.float32); e /= np.maximum(e.std(0), 1e-9); lost, won = -need / se, size / se; seen = count(z); keep = []
    for pi in PI:
        good = g.random((draws, M)) < pi; c = count(e + np.where(good, won, lost)); r = np.argsort(np.argsort(c + g.random(c.shape) * .5, 0), 0) / (draws - 1); far = np.abs(r - .5).max(1); mine = np.array([((c[:, k] < seen[k]).mean() + (c[:, k] <= seen[k]).mean()) / 2 for k in range(len(CUTS))]); p = (far >= np.abs(mine - .5).max() - 1e-12).mean(); keep.append(p > level)
    k = np.flatnonzero(keep); return (float(PI[k[0]]), float(PI[k[-1]])) if len(k) else (np.nan, np.nan)


def world(seed, pi, size, M=600, days=700):
    """ช่องเกี่ยวกันเป็นกลุ่ม ความแกว่งต่อไม้ $1.5 (ถือ 3) ถึง $12 (ถือ 60) · ส่วน pi ของช่องมีกำไรสุทธิ size"""
    g = np.random.default_rng([seed, 15]); f = g.normal(0, 1, (days, 25)); B = np.zeros((25, M)); B[g.integers(0, 25, M), np.arange(M)] = g.uniform(.3, .8, M); x = f @ B + g.normal(0, 1, (days, M)) * np.sqrt(1 - (B ** 2).sum(0)); sd = g.choice([1.5, 2., 4., 8., 12.], M); per = g.integers(1, 9, M); good = g.random(M) < pi; net = np.where(good, size, -.39); y = x * sd * per ** .5 + net * per; m = y.sum(0) / (days * per); r = y - m * per; se = np.sqrt((r ** 2).sum(0) * days / (days - 1)) / (days * per); return r / np.sqrt((r ** 2).sum(0)), se, sd, np.full(M, .39), m / se, good.mean()


def selftest(a, b):
    out = {}
    for size in SIZES:
        for pi in (0., .01, .05):
            hit = low0 = 0; wid = []
            for s in range(a, b): d, se, sd, need, z, true = world(s, pi, size); lo, hi = interval(d, se, sd, need, z, size); hit += lo <= pi <= hi or lo <= true <= hi; low0 += lo == 0; wid.append((lo, hi))
            out[size, pi] = hit, low0; print("RESULT", b - a, f"กำไร ${size} สัดส่วนจริง {pi:.0%}: ครอบค่าจริง {hit} · ขอบล่างเป็นศูนย์ {low0} · ช่วงกลาง {np.nanmedian([x[0] for x in wid]):.3f}–{np.nanmedian([x[1] for x in wid]):.3f}", flush=True)
    g = np.random.default_rng(1); mu = np.where(g.random(3000) < .5, 0., g.choice([.5, -.5], 3000)); s = np.full(3000, .05); x = mu + g.normal(0, .05, 3000); G, p = npmle(x, s); H, q = npmle(x, s, .3); print("รูปการกระจายแรง ±0.5 ครึ่งหนึ่ง: ช่วง ±1 พบมวลที่ 0.4 ขึ้นไป %.2f · โค้ดผิดโดยตั้งใจ (ช่วง ±0.3 เดิม) %.2f · จริง 0.50" % (p[np.abs(G) >= .4].sum(), q[np.abs(H) >= .4].sum()), flush=True)


if __name__ == "__main__" and sys.argv[1:2] == ["--selftest"]: selftest(int(sys.argv[2]), int(sys.argv[3]))
