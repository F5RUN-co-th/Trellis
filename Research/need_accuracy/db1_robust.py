"""db1_robust.py — สัญญาณ DB-1 สูตรทนการแกว่งเทียบสูตรเดิม เมื่อวาง tick บางและความเพี้ยนของปี 2003–2010 ลงบนราคาจริง · กติกาและเกณฑ์ผ่าน: db1_robust.md · ไม่ดูทิศหรือกำไร
usage: db1_robust.py <pattern.npz> <โฟลเดอร์ tick> | --selftest"""
import math, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import db1_noise as z, db1_pattern as pt, db1_thin as th, r3_drift_blind as d
m = d.m; MED, SPAN, BASE = 5, 12, 4.0; REAL, CUTS = (2013, 2015, 2018), np.round(np.arange(3.0, 6.01, .1), 1)
# ปีต้นแบบ: อัตราช่องที่เพี้ยนเกิน 0.05%, โอกาสค้างทางเดิม, สัดส่วนของพวกนั้นที่เกิน 0.10% (db1_spike.out), น้ำหนัก
DONOR = {2003: (.05764, .20, .608 / 5.764, 5 / 12), 2004: (.06338, .20, .730 / 6.338, 1), 2005: (.06345, .20, .493 / 6.345, 1), 2006: (.03424, .14, .089 / 3.424, 1), 2007: (.02116, .12, .098 / 2.116, 1), 2008: (.00647, .33, .090 / .647, 1), 2009: (.00314, .35, .022 / .314, 1), 2010: (.00093, .24, .003 / .093, 1)}

def robust(x):
    """T ต่อช่อง จากค่ากลาง MED ช่องล่าสุด และความผันผวนจากการขยับ SPAN ช่อง · ใช้เฉพาะช่องนั้นและก่อนหน้า"""
    S = np.median(np.lib.stride_tricks.sliding_window_view(np.r_[np.full(MED - 1, x[0]), x], MED), 1); n = len(x); r = np.zeros(n); r[1:] = np.diff(S); q, w = np.zeros(n), np.zeros(n); q[SPAN:] = (S[SPAN:] - S[:-SPAN]) ** 2 / SPAN; w[SPAN:] = 1
    a, b, o = m.ew(q, m.V), m.ew(w, m.V), np.ones(n); v = np.divide(a, b, out=np.zeros(n), where=b > 0); T = np.divide(m.ew(r, m.H) / m.ew(o, m.H), np.sqrt(v), out=np.zeros(n), where=v > 0) * math.sqrt(2 * m.H); T[:m.V + 1] = 0; return T

def plain(x): return np.concatenate([[0], d.tstat(np.diff(x))])

def lines(k, p, f):
    """[(เลขช่อง, T, มี tick)] ต่อช่วงที่ข้อมูลต่อเนื่อง"""
    cut = np.flatnonzero(np.diff(k) > d.GAP) + 1; o = []
    for k0, p0 in zip(np.split(k, cut), np.split(p, cut)):
        if len(k0) < 2 or k0[-1] - k0[0] <= m.V: continue
        g = np.arange(k0[0], k0[-1] + 1); q = np.searchsorted(k0, g, side="right") - 1; o.append((g, f(p0[q]), k0[q] == g))
    return o

def entries(L, cut):
    m.CUT = float(cut)
    try: return np.array(sorted(int(g[j]) + 1 for g, T, live in L for j in d.enter(T, live)), int)
    finally: m.CUT = BASE

def clean(k, p):
    L = lines(k, p, robust); return len(entries(lines(k, p, plain), BASE)), [len(entries(L, c)) for c in CUTS]

def dirty(k, p, cut, Z, seed):
    """ต่อปีต้นแบบ ต่อสูตร: (จำนวน, ในนั้นตรงชุดสะอาดของสูตรเดียวกัน, ชุดสะอาดที่ยังเจอ)"""
    F = {"เดิม": (plain, BASE), "ใหม่": (robust, cut)}; C = {n: entries(lines(k, p, f), c) for n, (f, c) in F.items()}; o = {}
    for y, (rate, stay, big, _) in DONOR.items():
        w = np.ones(len(k), bool) if Z is None else pt.keep(k, Z[y][0], Z[y][1]); q = p[w] * z.noise(np.random.default_rng((seed, y)), int(w.sum()), rate, stay, 5e-4 / -math.log(big))
        for n, (f, c) in F.items(): e = entries(lines(k[w], q, f), c); o[y, n] = np.array([len(e), th.near(e, C[n]) * len(e), th.near(C[n], e) * len(C[n])])
    return {n: len(c) for n, c in C.items()}, o, th.near(C["ใหม่"], C["เดิม"]) * len(C["ใหม่"]), th.near(C["เดิม"], C["ใหม่"]) * len(C["เดิม"])

def grid(a): k, p, _ = d.grid(os.path.join(a[1], f"XAUUSD_ticks_eet_{a[2]}.csv")); return k, p
def one(a): return clean(*grid(a))
def two(a): Z = np.load(a[0]); return dirty(*grid(a), a[3], {y: (Z[f"d{y}"], np.unpackbits(Z[f"b{y}"], axis=1, count=17280).astype(bool)) for y in DONOR}, a[2])

def choose(A):
    old, new = sum(a[0] for a in A), np.sum([a[1] for a in A], 0); i = int(np.argmin(np.abs(new - old))); print(f"ราคาสะอาด: สูตรเดิม {old} ครั้ง · สูตรใหม่ที่เกณฑ์ {CUTS[i]} ได้ {new[i]} ครั้ง" + (" · ชนขอบช่วงเกณฑ์" if i in (0, len(CUTS) - 1) else "")); return float(CUTS[i]), i in (0, len(CUTS) - 1)

def report(B, years, edge=False):
    C = {n: sum(b[0][n] for b in B) for n in ("เดิม", "ใหม่")}; print(f"สูตรใหม่ตรงกับสูตรเดิมบนราคาสะอาด {sum(b[2] for b in B) / max(C['ใหม่'], 1):.0%} · สูตรเดิมที่สูตรใหม่เจอ {sum(b[3] for b in B) / max(C['เดิม'], 1):.0%}"); W = sum(v[3] for v in DONOR.values()); R = {}
    for n in C:
        S = {y: sum(b[1][y, n] for b in B) for y in DONOR}; t = sum(DONOR[y][3] * S[y] for y in DONOR); R[n] = (t[0] / (W * C[n]), t[1] / max(t[0], 1e-9))
        print(f"สูตร{n} · สะอาดปีละ {C[n] / years:.0f}"); [print(f"   แบบปี {y}: ปีละ {S[y][0] / years:.0f} · ตรงชุดสะอาด {S[y][1] / max(S[y][0], 1):.0%} · ชุดสะอาดที่ยังเจอ {S[y][2] / C[n]:.0%}") for y in DONOR]; print(f"   รวมช่วงขั้น 5: จำนวน {R[n][0]:.0%} ของราคาสะอาด · ตรงชุดสะอาด {R[n][1]:.0%}")
    ok = R["ใหม่"][0] >= .5 and R["ใหม่"][1] >= .8 and not edge; print("สูตรใหม่:", "ผ่าน" if ok else "ไม่ผ่าน", "(เกณฑ์ จำนวน ≥ 50% และตรง ≥ 80%)"); return R, ok

def selftest():
    bad = []; g = np.random.default_rng(4)
    def ok(n, c, x=""): print("ok  " if c else "FAIL", n, x); bad.append(n) if not c else None
    r = np.concatenate([m.world(g, .3, "const") for _ in range(120)]) * 6e-5; p = 1400 * np.exp(np.cumsum(r)); k = np.arange(len(p)) + 10 ** 7
    x = p[:30000]; y = x.copy(); y[20000:] *= 1.05; a, b = robust(x), robust(y); ok("ไม่ใช้อนาคต", np.array_equal(a[:20000], b[:20000]) and not np.array_equal(a[20000:], b[20000:]))
    i = 9000; S = np.array([np.median(x[max(0, j - 4):j + 1]) for j in range(i - 6000, i + 1)]); f, v = np.exp(-np.arange(6000) / m.H), np.exp(-np.arange(5900) / m.V); D = np.diff(S)[::-1]; Q = ((S[12:] - S[:-12]) ** 2 / 12)[::-1][:5900]; e = (f * D).sum() / f.sum() / math.sqrt((v * Q).sum() / v.sum()) * math.sqrt(120); ok("สูตรตรงกับคิดมือ", abs(e - a[i]) < 1e-6, (round(float(e), 4), round(float(a[i]), 4)))
    A = clean(k, p); c, edge = choose([A]); ok("เกณฑ์อยู่ในช่วงและจำนวนใกล้เดิม", not edge and abs(A[1][list(CUTS).index(c)] / A[0] - 1) < .15, (c, A[0])); ok("คืนเกณฑ์เดิมหลังใช้", m.CUT == BASE)
    sv = dict(DONOR); DONOR.clear(); DONOR.update({2010: (0, 0, .5, 1)}); R, _ = report([dirty(k, p, c, None, 1)], 1); ok("ไม่มีความเพี้ยน = เหมือนเดิมทั้งสองสูตร", all(abs(t[0] - 1) < 1e-9 and abs(t[1] - 1) < 1e-9 for t in R.values()))
    DONOR.clear(); DONOR.update({2007: sv[2007]}); R, _ = report([dirty(k, p, c, None, 1)], 1); ok("ความเพี้ยนระดับปี 2007 ทำให้สูตรเดิมเสียสัญญาณ", R["เดิม"][0] < .5, R); DONOR.clear(); DONOR.update(sv)
    e = z.noise(g, 300000, .06, .2, 5e-4 / -math.log(.1)) - 1; e = np.abs(e[e != 0]); ok("ขนาดความเพี้ยนตามสัดส่วนที่ตั้ง", abs((e > .001).mean() - .1) < .01 and e.min() > 4.99e-4)
    print("SELFTEST", "FAIL" if bad else "PASS"); return bool(bad)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]: sys.exit(selftest())
    if len(sys.argv) != 3: sys.exit(__doc__)
    with ProcessPoolExecutor(3) as ex: c, edge = choose(list(ex.map(one, [(*sys.argv[1:], y) for y in REAL]))); report(list(ex.map(two, [(*sys.argv[1:], y, c) for y in REAL])), len(REAL), edge)
