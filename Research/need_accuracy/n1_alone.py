"""n1_alone.py — นับว่าทองวิ่งแรงขณะที่ค่าเงินไม่ขยับผิดปกติกี่ครั้ง (นิยาม: Research/need_accuracy/gate_n1_alone.md) · ไม่พิมพ์และไม่เก็บทิศหลังเข้า · ไม่เทียบค่าเงินกับราคาทอง
usage: n1_alone.py <โฟลเดอร์ tick> <fx.npz> | --selftest"""
import contextlib, hashlib, io, math, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import db1_shape as s
with contextlib.redirect_stdout(io.StringIO()): from paper_bcp import need_n
d, m = s.d, s.m; WIN, DAYS, MINN, ZC, STALE, COST, K, CAP, PRICE = 5, 20, 120, 1.5, 2, .33, 3.0, 15., 3500     # นาที, วันย้อนหลัง, ช่วงขั้นต่ำต่อชั่วโมง, เส้น z, นาทีที่ยอมให้ราคาเก่า, ต้นทุนไปกลับ, stop, เพดาน $, ราคาที่ใช้รายงานเพดาน
FXS, SHA = ("EURUSD", "USDJPY"), "d096d1b7"          # ไฟล์ที่ผ่านด่านนาฬิกาของ XA-1

def at(t, p, q):
    """ราคาปิดของแท่งนาทีล่าสุดที่จบไม่เกินนาที q · เก่าเกิน STALE นาที = ไม่มีค่า"""
    i = np.searchsorted(t, q - 1, "right") - 1; j = np.maximum(i, 0); return np.where((i >= 0) & (q - 1 - t[j] <= STALE), p[j], np.nan)

def usual(t, p):
    """(วันที่มีข้อมูล, ขนาดปกติของการขยับ 5 นาที ต่อวันต่อชั่วโมง server) จาก DAYS วันก่อนหน้าเท่านั้น"""
    q = np.arange(t[0] // WIN * WIN + WIN, t[-1], WIN); x = at(t, p, q) - at(t, p, q - WIN); ok = np.isfinite(x); q, x = q[ok], x[ok]; u, i = np.unique(q // 1440, return_inverse=True); h = q // 60 % 24; a, c = np.zeros((len(u) + 1, 24)), np.zeros((len(u) + 1, 24)); np.add.at(a, (i + 1, h), x * x); np.add.at(c, (i + 1, h), 1); a, c = np.cumsum(a, 0), np.cumsum(c, 0); S = np.full((len(u) + 1, 24), np.nan)
    A, C = a[DAYS:] - a[:-DAYS], c[DAYS:] - c[:-DAYS]
    with np.errstate(all="ignore"): S[DAYS:] = np.where(C >= MINN, np.sqrt(A / C), np.nan)          # แถว k = ใช้วัน k−DAYS ถึง k−1
    return u, S

def zmax(F, q):
    """ขนาดการขยับ 5 นาทีที่จบแล้ว ณ นาที q เทียบปกติ ค่าที่มากกว่าของสองคู่ · คู่ใดไม่มีค่า = ไม่รู้"""
    o = []
    for c in FXS:
        t, p = F[c + "_t"], F[c + "_p"]
        if len(t) < 2: return np.full(len(q), np.nan)
        u, S = usual(t, p); k = np.searchsorted(u, q // 1440); n = S[np.minimum(k, len(u)), q // 60 % 24]
        with np.errstate(all="ignore"): o.append(np.where(n > 0, np.abs(at(t, p, q) - at(t, p, q - WIN)) / n, np.nan))
    return np.maximum(*o)

def events(k, p, F):
    """แถว: วัน, ชั่วโมง, ช่อง, ยอด|T|, ความผันผวน/ราคา, z, ความแกว่งกำลังสอง/ราคา² ×3 (ไม่มีเครื่องหมาย), ผลสลับเครื่องหมายทั้งวัน ×3"""
    cut = np.flatnonzero(np.diff(k) > d.GAP) + 1; R = []
    for k0, p0 in zip(np.split(k, cut), np.split(p, cut)):
        if len(k0) < 2 or k0[-1] - k0[0] <= m.V: continue
        for r in s.segment(k0, p0, s.coin): R.append(r[:5] + [math.nan] + [x * x for x in r[8:]] + r[8:])
    R = np.array(R, float).reshape(-1, 12)
    if len(R): R[:, 5] = zmax(F, R[:, 2].astype(np.int64) // 12)          # นาทีที่จบแล้ว ณ ช่องเข้า
    return R

def year(a):
    k, p, _ = d.grid(a[0]); z = np.load(a[1]); lo, hi = k[0] // 12 - 60 * 1440, k[-1] // 12 + 60; F = {}
    for c in FXS: t = z[c + "_t"]; w = slice(*np.searchsorted(t, [lo, hi])); F[c + "_t"], F[c + "_p"] = t[w], z[c + "_p"][w]
    return events(k, p, F)

def report(R, years):
    R = R[np.argsort(R[:, 2])]; day = R[:, 1] >= 9; z = R[:, 5]; known = np.isfinite(z); u = np.unique(R[:, 0]); un = (~known & day).sum() / max(day.sum(), 1)
    print(f"เหตุการณ์ {len(R)} · ช่วง 09–23 วัดค่าเงินไม่ได้ {un:.1%} · z 10/25/50/75/90% " + (" ".join(f"{x:.2f}" for x in np.quantile(z[known & day], [.1, .25, .5, .75, .9])) if (known & day).any() else "-")); got = 0.
    for name, w in (("09–23 ทองวิ่งคนเดียว", day & known & (z < ZC)), ("09–23 ค่าเงินขยับด้วย", day & known & (z >= ZC)), ("09–23 ทุกครั้ง", day), ("01–08 ทองวิ่งคนเดียว", (R[:, 1] >= 1) & ~day & known & (z < ZC))):
        print(f"{name}: ปีละ {w.sum() / years:.0f} · ยอด |T| ≥ 4.37 {np.mean(R[w, 3] >= 4.37) if w.any() else math.nan:.0%}")
        for c, h in enumerate(m.HOLD):
            E = R[w & np.isfinite(R[:, 6 + c])]; V = E[s.accepted(E[:, 2], h)]; L = E[K * E[:, 4] * math.sqrt(h) * PRICE <= CAP]; L = L[s.accepted(L[:, 2], h)]
            if c == 1 and name == "09–23 ทองวิ่งคนเดียว": got = len(V) / years
            if len(V) < 30: continue
            v = V[:, 9 + c]; q = math.sqrt(V[:, 6 + c].mean()); x = np.zeros(len(u)); np.add.at(x, np.searchsorted(u, V[:, 0]), v / q); half = 2.64 * math.sqrt((x * x).sum()) / len(V); N = [need_n(q * px, round(len(V) / years * 5), COST) for px in (1400, PRICE)]; print(f"   ถือ {h * 5 // 60}: เข้าปีละ {len(V) / years:.0f} (หลังเพดาน ${CAP:.0f} ที่ ${PRICE} = {len(L) / years:.0f} ไม่ใช้เลือก) · แกว่ง ${q * 1400:.2f} · ครึ่งช่วง ±{half:.3f} · เส้นรอด $1,400 {N[0]:.3f} ${PRICE} {N[1]:.3f}")
    print("กติกาเลือกข้อ 1–2:", "ครบ" if got >= 200 and un <= .10 else "ไม่ครบ", f"(ถือ 15 นาที เข้าปีละ {got:.0f} เกณฑ์ 200 · วัดไม่ได้ {un:.1%} เกณฑ์ 10%)"); return got, un

def world(g, ze, zj, rho=.3, days=44, hist=0):
    """ทองวิ่ง 5 เท่าของปกติวันละสี่ครั้ง ขณะที่ EURUSD กับ USDJPY กระโดด ze, zj เท่า · hist = วันค่าเงินก่อนทองเริ่ม"""
    n = days * 17280; k0 = 15706 * 17280; k = k0 + np.arange(n); M = (days + hist) * 1440; o = hist * 1440; T = np.arange(M) - o + k0 // 12; sg, sd = 2e-4, 1e-4; c = g.normal(size=M); E = sd * (.7 * c + .714 * g.normal(size=M)); J = sd * (-.7 * c + .714 * g.normal(size=M)); D = ((E - J) / 2)[o:]; r = np.repeat(D / 12, 12) * rho * sg / D.std() + g.normal(size=n) * sg * math.sqrt((1 - rho ** 2) / 12); a = []
    for y in range(0 if hist else 22, days):
        for h in (10, 13, 16, 19): x = 17280 * y + h * 720; b = g.choice([-1, 1]); a.append(k0 + x + 60); r[x:x + 60] += b * 5 * sg * math.sqrt(5) / 60; w = slice(o + x // 12, o + x // 12 + 5); E[w] += b * ze * sd * math.sqrt(5) / 5; J[w] += b * zj * sd * math.sqrt(5) / 5
    return k, 1400 * np.exp(np.cumsum(r)), dict(EURUSD_t=T, EURUSD_p=np.cumsum(E), USDJPY_t=T, USDJPY_p=np.cumsum(J)), np.array(a)

def selftest():
    bad = []; g = np.random.default_rng(2)
    def ok(n, c, x=""): print("ok  " if c else "FAIL", n, x); bad.append(n) if not c else None
    def alone(*z, **kw): k, p, F, a = world(g, *z, **kw); R = events(k, p, F); R = R[[np.min(np.abs(a - x)) < 40 for x in R[:, 2]]]; return np.mean(R[:, 5] < ZC), np.isnan(R[:, 5]).mean(), len(R)
    for n, z, lo, hi in (("ค่าเงินไม่กระโดด = คนเดียว", (0, 0), .7, 1), ("ข่าวดอลลาร์ 4 เท่า ความสัมพันธ์ 0.3", (4, -4), 0, .25), ("สองคู่หักล้างกัน 4 เท่า", (-4, -4), 0, .2), ("ดอลลาร์ไปทางตรงข้าม 4 เท่า", (-4, 4), 0, .25), ("EURUSD กระโดดคู่เดียว 4 เท่า", (4, 0), 0, .25)): a, x, c = alone(*z); ok(n, lo <= a <= hi and x == 0 and c > 50, f"{a:.0%} จาก {c}")
    a, x, c = alone(0, 0, days=8, hist=40); ok("ต้นปีวัดได้เมื่อมีค่าเงินก่อนหน้า", x == 0 and a >= .5 and c > 20, (f"{a:.0%}", c)); a, x, c = alone(0, 0, days=8, hist=10); ok("ค่าเงินก่อนหน้าไม่ครบ 20 วัน = ไม่รู้ ไม่นับเป็นคนเดียว", x == 1 and a == 0, (x, a))
    k, p, F, _ = world(g, 0, 0, days=30); R = events(k, p, F); q = int(k[0] // 12 + 27 * 1440 + 700); F3 = {c: v.copy() for c, v in F.items()}
    for c in FXS: F3[c + "_p"][F[c + "_t"] >= q] *= 3
    p3 = p.copy(); p3[k >= q * 12] *= 1.02; Q = events(k, p3, F3); w, w3 = R[:, 2] < q * 12, Q[:, 2] < q * 12; ok("ไม่ใช้ราคาในอนาคต", w.sum() == w3.sum() and np.allclose(R[w][:, :6], Q[w3][:, :6], equal_nan=True), w.sum())
    u, S = usual(F["EURUSD_t"], F["EURUSD_p"]); F3 = F["EURUSD_p"].copy(); j = (F["EURUSD_t"] // 1440) == u[25]; F3[j] += np.cumsum(np.where(np.arange(j.sum()) % 2, .01, -.01)); S3 = usual(F["EURUSD_t"], F3)[1]; ok("ขนาดปกติไม่ใช้วันนั้น", np.allclose(S[:26], S3[:26], equal_nan=True) and not np.allclose(S[26, 1:], S3[26, 1:]))
    got, un = report(R, 1); v = R[R[:, 1] >= 9]; e = np.mean(v[:, 0] < k[0] // 17280 + 20); ok("รายงานวิ่งจบ และนับวัดไม่ได้ = ครั้งใน 20 วันแรกพอดี", e > 0 and abs(un - e) < 1e-12, f"{un:.0%}"); print("SELFTEST", "FAIL" if bad else "PASS"); return bool(bad)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]: sys.exit(selftest())
    if len(sys.argv) != 3: sys.exit(__doc__)
    h = hashlib.sha256(open(sys.argv[2], "rb").read()).hexdigest()
    if not h.startswith(SHA): sys.exit(f"STOP: fx.npz sha {h[:12]} ไม่ใช่ไฟล์ที่ผ่านด่านนาฬิกา ({SHA}…)")
    with ProcessPoolExecutor(3) as ex: R = np.concatenate(list(ex.map(year, [(os.path.join(sys.argv[1], f"XAUUSD_ticks_eet_{y}.csv"), sys.argv[2]) for y in d.YEARS])))
    report(R, len(d.YEARS))
