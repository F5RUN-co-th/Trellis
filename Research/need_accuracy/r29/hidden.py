"""r29 แถว 315: กี่ส่วนของช่องทั้งหมดมีกำไรจริงเกินต้นทุน · แผน r29_math.md หัวข้อ 6 · ตอบสองขอบ ขอบละ 2.5% โดยไม่ต้องรู้ขนาดกำไรจริง · usage: hidden.py --selftest <เริ่ม> <จบ>
ตัวนับ = จำนวนช่องที่ (กำไรสุทธิ ÷ ความคลาด) เกิน 1, 2, 3 (ขอบล่างใช้ 4 ด้วย) · ช่องซ้ำกันจึงคิดความคลาดจากการสุ่มเครื่องหมายรายวันพร้อมกันทุกช่อง"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
GR = np.linspace(-1, 1, 401); SIZES = (.2, .5, 1.); CUTS = (1., 2., 3.); DEEP = (1., 2., 3., 4.)


def npmle(g, s, reach=1., it=200):
    """สัดส่วนของแรงแต่ละค่าแบบไม่กำหนดรูป (pop.py) · reach = ช่วงที่เป็นไปได้"""
    G = GR * reach; L = np.exp(-.5 * ((g[:, None] - G) / s[:, None]) ** 2) / s[:, None]; p = np.full(len(G), 1 / len(G))
    for _ in range(it): r = L * p; p = (r / np.maximum(r.sum(1, keepdims=True), 1e-300)).mean(0)
    return G, p


def noise(day, draws, seed):
    """ผลสุ่มของทุกช่องพร้อมกัน: สุ่มเครื่องหมายรายวันเดียวกันทุกช่อง ความซ้ำของช่องจึงคงเดิม · day = ผลรวมรายวันหักค่าเฉลี่ยแล้วหารความคลาด (วัน × ช่อง)"""
    g = np.random.default_rng(seed); e = (g.integers(0, 2, (draws, len(day)), dtype=np.int8) * 2. - 1).astype(np.float32) @ day.astype(np.float32); return e / np.maximum(e.std(0), 1e-9)


def least(c):
    """อันดับจากน้อยของทุกตัวนับ แล้วเอาตัวที่ผิดปกติสุด · ใช้หักว่าดูหลายตัวนับพร้อมกัน"""
    return np.stack([np.searchsorted(np.sort(c[:, k]), c[:, k], "right") / len(c) for k in range(c.shape[1])], 1).min(1)


def top(e, se, z, size, level=.025, easy=False):
    """→ (ขอบบนของจำนวนช่องที่กำไรสุทธิอย่างน้อย size, จำนวนช่องที่วัดได้) · คิดเฉพาะช่องที่ size ÷ ความคลาด ≥ 2 · ช่องดี = ช่องที่เห็นยากสุดก่อน ช่องอื่นไม่เด่นเลย · เห็นน้อยกว่าที่ควร = ปฏิเสธ · easy = โค้ดผิดโดยตั้งใจ (ช่องดีเห็นง่ายสุดก่อน)"""
    r = size / se; o = np.flatnonzero(r >= 2); o = o[np.argsort(-r[o] if easy else r[o], kind="stable")]; n = len(o)
    if not n: return 0, 0
    seen = np.array([(z[o] > c).sum() for c in CUTS]); hit = np.stack([np.cumsum(e[:, o] + r[o] > c, 1, dtype=np.int32) for c in CUTS], 2); may = lambda k: k == 0 or (least(hit[:, k - 1]) <= (hit[:, k - 1] <= seen).mean(0).min()).mean() > level      # ปฏิเสธไม่ได้ = ยังเป็นไปได้
    K = np.unique(np.r_[0, np.arange(1, min(n, 40) + 1), np.linspace(1, n, 200).astype(int)]).tolist(); at = max(j for j, k in enumerate(K) if may(k)); return max([K[at], *(k for k in range(K[at] + 1, (K + [n + 1])[at + 1]) if may(k))]), n      # ค้นทุกค่าระหว่างจุดหยาบสุดท้ายที่เป็นไปได้กับจุดถัดไป


def low(e, z, level=.025):
    """→ ขอบล่างของจำนวนช่องที่กำไรสุทธิเกินศูนย์ · ช่องอื่นกำไรสุทธิ 0 · ช่องดีเด่นเสมอ · เห็นมากกว่าที่ควร = ปฏิเสธ"""
    seen, c = np.array([(z > x).sum() for x in DEEP]), np.stack([(e > x).sum(1) for x in DEEP], 1); T = least(-c)
    for k in range(int(seen.max()) + 1):
        if (T <= (c + k >= seen).mean(0).min()).mean() > level: return k
    return int(seen.max())


def old(e, se, z, size, need):
    """วิธีเดิม (โค้ดผิดโดยตั้งใจ): ทุกช่องมีกำไรแค่สองค่า และช่องดีกระจายแบบสุ่ม → (ต่ำ, สูง) หรือว่าง"""
    g = np.random.default_rng(7); f = lambda x: np.stack([(x > c).sum(-1) for c in CUTS], -1); seen, keep = f(z), []
    for pi in np.r_[0., np.geomspace(.001, .5, 28)]: c = f(e + np.where(g.random(e.shape) < pi, size / se, -need / se)); m = ((c < seen).mean(0) + (c <= seen).mean(0)) / 2; r = np.argsort(np.argsort(c + g.random(c.shape) * .5, 0), 0) / (len(c) - 1); keep.append((pi, (np.abs(r - .5).max(1) >= np.abs(m - .5).max() - 1e-12).mean() > .05))
    k = [p for p, ok in keep if ok]; return (k[0], k[-1]) if k else (np.nan, np.nan)


def world(seed, pi, kind="เดียว", size=.5, M=600, days=700):
    """ช่องเกี่ยวกันเป็นกลุ่ม ความแกว่งต่อไม้ $1.5–12 · ส่วน pi ของช่องมีกำไรสุทธิ · kind: เดียว = ขนาด size เท่ากัน · ผสม = กำไรหลายขนาด · กลุ่ม = ช่องดีอยู่กลุ่มเดียวกัน · ยาก = ช่องดีอยู่ในช่องที่ความคลาดสูง"""
    g = np.random.default_rng([seed, 15]); f = g.normal(0, 1, (days, 25)); B = np.zeros((25, M)); own = g.integers(0, 25, M); B[own, np.arange(M)] = g.uniform(.3, .8, M); x = f @ B + g.normal(0, 1, (days, M)) * np.sqrt(1 - (B ** 2).sum(0)); sd = g.choice([1.5, 2., 4., 8., 12.], M); per = g.integers(1, 9, M); n = int(round(pi * M)); see = size / (sd / np.sqrt(per * days))
    o = np.lexsort((g.random(M), own)) if kind == "กลุ่ม" else np.r_[np.flatnonzero(see >= 2)[np.argsort(see[see >= 2])], np.flatnonzero(see < 2)] if kind == "ยาก" else g.permutation(M); good = np.zeros(M, bool); good[o[:n]] = True; net = np.where(good, np.clip(g.exponential(size, M), .05, None) if kind == "ผสม" else size, -.39); y = x * sd * per ** .5 + net * per; m = y.sum(0) / (days * per); r = y - m * per; se = np.sqrt((r ** 2).sum(0) * days / (days - 1)) / (days * per); return r / np.sqrt((r ** 2).sum(0)), se, m / se, net


def big(a, b):
    """จำนวนช่องเท่าของจริง (หมื่นช่อง) ซึ่งจุดหยาบห่างกันราว 50 ช่อง"""
    ok = True
    for pi in (.002, .01):
        up = dn = coarse = 0
        for s in range(a, b): d, se, z, net = world(s, pi, "เดียว", M=10000); e = noise(d, 1000, s); t, m = top(e, se, z, .5); real = int(((net >= .5) & (.5 / se >= 2)).sum()); up += real <= t; dn += low(e, z) <= (net > 0).sum(); coarse += t not in np.linspace(1, m, 200).astype(int) and t > 40
        good = min(up, dn) >= .95 * (b - a); ok &= good; print("RESULT", b - a, f"หมื่นช่อง ช่องดี {pi:.1%}: ขอบบนครอบ {up} · ขอบล่างครอบ {dn} · ขอบบนที่จุดหยาบไม่มี (แบบเดิมรายงานต่ำไป) {coarse}", "PASS" if good else "FAIL", flush=True)
    return ok


def selftest(a, b):
    ok = True; n = b - a
    for kind in ("เดียว", "ผสม", "กลุ่ม", "ยาก"):
        for pi in (0., .01, .05, .2) if kind == "เดียว" else (.05, .2):
            up, dn, zero, bad, void, W = 0, 0, 0, 0, 0, []
            for s in range(a, b):
                d, se, z, net = world(s, pi, kind); e = noise(d, 1000, s); t, m = top(e, se, z, .5); real = int(((net >= .5) & (.5 / se >= 2)).sum()); up += real <= t; k = low(e, z); dn += k <= (net > 0).sum(); zero += k == 0; W.append((k / len(z), t / max(m, 1))); bad += real > top(e, se, z, .5, easy=True)[0]
                if kind == "ผสม" and s < a + 40: void += np.isnan(old(e, se, z, .5, .39)[0])
            good = up >= .95 * n and dn >= .95 * n and (pi > 0 or zero >= .95 * n); ok &= good; w = np.median(W, 0); print("RESULT", n, f"ช่องดี {pi:.0%} แบบ{kind}: ขอบบนครอบ {up} · ขอบล่างครอบ {dn} · ขอบล่างเป็นศูนย์ {zero} · ช่วงกลาง {w[0]:.1%} ถึง {w[1]:.1%} · โค้ดผิดโดยตั้งใจ (ช่องดีเห็นง่ายสุดก่อน) ขอบบนไม่ครอบ {bad}" + (f" · วิธีเดิมไม่มีคำตอบ {void} จาก 40" if kind == "ผสม" else ""), "PASS" if good else "FAIL", flush=True)
    g = np.random.default_rng(1); mu = np.where(g.random(3000) < .5, 0., g.choice([.5, -.5], 3000)); s = np.full(3000, .05); x = mu + g.normal(0, .05, 3000); G, p = npmle(x, s); H, q = npmle(x, s, .3); print("รูปการกระจายแรง ±0.5 ครึ่งหนึ่ง: ช่วง ±1 พบมวลที่ 0.4 ขึ้นไป %.2f · โค้ดผิดโดยตั้งใจ (ช่วง ±0.3 เดิม) %.2f · จริง 0.50" % (p[np.abs(G) >= .4].sum(), q[np.abs(H) >= .4].sum())); print("SELFTEST", "PASS" if ok else "FAIL", flush=True); return ok


if __name__ == "__main__" and sys.argv[1:2] == ["--big"]: sys.exit(0 if big(int(sys.argv[2]), int(sys.argv[3])) else 1)
if __name__ == "__main__" and sys.argv[1:2] == ["--selftest"]: sys.exit(0 if selftest(int(sys.argv[2]), int(sys.argv[3])) else 1)
