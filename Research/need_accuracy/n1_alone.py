"""n1_alone.py — นับว่าทองวิ่งแรงคนเดียวกี่ครั้ง เทียบกับวิ่งพร้อมดอลลาร์ (นิยาม: Research/need_accuracy/gate_n1_alone.md) · ไม่พิมพ์และไม่เก็บทิศหลังเข้า
usage: n1_alone.py <โฟลเดอร์ tick> <fx.npz> | --selftest"""
import contextlib, io, math, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import db1_shape as s
with contextlib.redirect_stdout(io.StringIO()): from paper_bcp import need_n
d, m = s.d, s.m; WIN, DAYS, MINN, CUT, STALE, COST = 5, 20, 1000, 1 / 3, 2, .33     # นาที, วันย้อนหลัง, คู่ขั้นต่ำ, เส้นแบ่งส่วนที่ดอลลาร์อธิบาย, นาทีที่ยอมให้ราคาเก่า, ต้นทุนไปกลับ

def at(t, p, q):
    """ราคาปิดของแท่งนาทีล่าสุดที่จบไม่เกินนาที q · เก่าเกิน STALE นาที = ไม่มีค่า"""
    i = np.searchsorted(t, q - 1, "right") - 1; j = np.maximum(i, 0); return np.where((i >= 0) & (q - 1 - t[j] <= STALE), p[j], np.nan)

def dollar(F, q):
    """ดอลลาร์อ่อนใน WIN นาทีที่จบ ณ นาที q = (EURUSD ขึ้น + USDJPY ลง) / 2 · log"""
    r = [at(F[c + "_t"], F[c + "_p"], q) - at(F[c + "_t"], F[c + "_p"], q - WIN) for c in ("EURUSD", "USDJPY")]; return (r[0] - r[1]) / 2

def beta(day, G, D):
    """วัน → ความชันของทองต่อดอลลาร์ จากช่วง 5 นาทีไม่ซ้อนของ DAYS วันก่อนหน้าเท่านั้น"""
    ok = np.isfinite(G) & np.isfinite(D); u, i = np.unique(day[ok], return_inverse=True); a, b, n = (np.bincount(i, w) for w in ((G * D)[ok], (D * D)[ok], np.ones(ok.sum()))); A, B, N = (np.r_[0, np.cumsum(x)] for x in (a, b, n)); o = {}
    for x in np.unique(day):
        k = np.searchsorted(u, x); l = max(0, k - DAYS); o[x] = (A[k] - A[l]) / (B[k] - B[l]) if k - l == DAYS and N[k] - N[l] >= MINN else math.nan
    return o

def events(k, p, F):
    """แถว: วัน, ชั่วโมง, ช่อง, ยอด|T|, ความผันผวน/ราคา, ส่วนที่ดอลลาร์อธิบาย, ความแกว่งกำลังสอง/ราคา² ×3 (ไม่มีเครื่องหมาย), ผลสลับเครื่องหมายทั้งวัน ×3"""
    mi = k // 12; e = np.append(mi[1:] != mi[:-1], True); GT, GP = mi[e], np.log(p[e]); q = np.arange(GT[0] // WIN * WIN + WIN, GT[-1], WIN); B = beta(q // 1440, at(GT, GP, q) - at(GT, GP, q - WIN), dollar(F, q)); cut = np.flatnonzero(np.diff(k) > d.GAP) + 1; R = []
    for k0, p0 in zip(np.split(k, cut), np.split(p, cut)):
        if len(k0) < 2 or k0[-1] - k0[0] <= m.V: continue
        for r in s.segment(k0, p0, s.coin): R.append(r[:5] + [math.nan] + [x * x for x in r[8:]] + r[8:])
    R = np.array(R, float).reshape(-1, 12)
    if len(R):
        q = (R[:, 2].astype(np.int64)) // 12; g = at(GT, GP, q) - at(GT, GP, q - WIN); b = np.array([B.get(x, math.nan) for x in q // 1440])          # นาทีที่จบแล้ว ณ ช่องสัญญาณ (ช่องเข้า − 1)
        with np.errstate(all="ignore"): R[:, 5] = np.where(g == 0, np.nan, b * dollar(F, q) / g)
    return R

def year(a):
    k, p, _ = d.grid(a[0]); z = np.load(a[1]); lo, hi = k[0] // 12 - 60, k[-1] // 12 + 60; F = {}
    for c in ("EURUSD", "USDJPY"): t = z[c + "_t"]; w = slice(*np.searchsorted(t, [lo, hi])); F[c + "_t"], F[c + "_p"] = t[w], z[c + "_p"][w]
    return events(k, p, F)

def report(R, years):
    R = R[np.argsort(R[:, 2])]; day = R[:, 1] >= 9; sh = R[:, 5]; known = np.isfinite(sh); u = np.unique(R[:, 0])
    print(f"เหตุการณ์ {len(R)} · วัดส่วนของดอลลาร์ไม่ได้ {(~known).sum()} · ช่วง 09–23 ส่วนที่ดอลลาร์อธิบาย 10/25/50/75/90% " + " ".join(f"{x:.2f}" for x in np.quantile(sh[known & day], [.1, .25, .5, .75, .9])))
    for name, w in (("09–23 ทองวิ่งคนเดียว", day & known & (sh < CUT)), ("09–23 วิ่งพร้อมดอลลาร์", day & known & (sh >= CUT)), ("09–23 ทุกครั้ง", day), ("01–08 ทองวิ่งคนเดียว", (R[:, 1] >= 1) & ~day & known & (sh < CUT))):
        print(f"{name}: ปีละ {w.sum() / years:.0f} · ยอด |T| ≥ 4.37 {np.mean(R[w, 3] >= 4.37) if w.any() else math.nan:.0%}")
        for c, h in enumerate(m.HOLD):
            E = R[w & np.isfinite(R[:, 6 + c])]; V = E[s.accepted(E[:, 2], h)]
            if len(V) < 30: continue
            v = V[:, 9 + c]; q = math.sqrt(V[:, 6 + c].mean()); x = np.zeros(len(u)); np.add.at(x, np.searchsorted(u, V[:, 0]), v / q); half = 2.64 * math.sqrt((x * x).sum()) / len(V); L = [need_n(q * px, round(len(V) / years * 5), COST) for px in (1400, 3500)]; print(f"   ถือ {h * 5 // 60}: เข้าปีละ {len(V) / years:.0f} · แกว่ง ${q * 1400:.2f} · ครึ่งช่วง ±{half:.3f} · เส้นรอด $1,400 {L[0]:.3f} $3,500 {L[1]:.3f}")

def selftest():
    bad = []
    def ok(n, c, x=""): print("ok  " if c else "FAIL", n, x); bad.append(n) if not c else None
    g = np.random.default_rng(2); days = 30; n = days * 17280; k0 = 15706 * 17280; k = k0 + np.arange(n); M = days * 1440; D = g.normal(size=M) * 1e-4; e = np.cumsum(D); T = np.arange(M) + k0 // 12; F = dict(EURUSD_t=T, EURUSD_p=e, USDJPY_t=T, USDJPY_p=-e)
    r = np.repeat(D / 12, 12) * 1.5 + g.normal(size=n) * 1e-5; lone = [k0 + 17280 * a + 8000 for a in range(22, 30)]; both = [x + 4000 for x in lone]
    for j, x in enumerate(lone): r[x - k0:x - k0 + 60] += (-1) ** j * 2e-4
    ee = D.copy()
    for j, x in enumerate(both): r[x - k0:x - k0 + 60] += (-1) ** j * 2e-4; ee[(x - k0) // 12:(x - k0) // 12 + 5] += (-1) ** j * 12 * 2e-4 / 1.5
    F2 = dict(F, EURUSD_p=np.cumsum(ee), USDJPY_p=-np.cumsum(ee)); p = 1400 * np.exp(np.cumsum(r)); R = events(k, p, F2); near = lambda L: np.array([np.min(np.abs(np.array(L) + 60 - x)) < 40 for x in R[:, 2]]); a, b = R[near(lone), 5], R[near(both), 5]
    ok("แยกทองคนเดียวกับพร้อมดอลลาร์", len(a) >= 6 and len(b) >= 6 and (a < CUT).all() and (b > .7).all(), (a.round(2), b.round(2)))
    q = int(lone[-1] // 12 + 40); F3 = {c: (v.copy() if c.endswith("_p") else v) for c, v in F2.items()}
    for c in ("EURUSD_p", "USDJPY_p"): F3[c][T >= q] += .05
    p3 = p.copy(); p3[k >= q * 12] *= 1.02; Q = events(k, p3, F3); w, w3 = R[:, 2] < q * 12 - 1, Q[:, 2] < q * 12 - 1; ok("ไม่ใช้ราคาในอนาคต", w.sum() == w3.sum() and np.allclose(R[w][:, :6], Q[w3][:, :6], equal_nan=True), w.sum())
    B = beta(np.repeat(np.arange(25), 288), np.r_[np.tile([2., -2.], 144 * 24), np.full(288, 99.)], np.tile([1., -1.], 144 * 25)); ok("ความชันใช้เฉพาะวันก่อนหน้า", abs(B[24] - 2) < 1e-12 and math.isnan(B[19]), B[24])
    F4 = {c: np.r_[v[:10], v[-10:]] for c, v in F2.items()}; ok("ไม่มีค่าเงิน = ไม่รู้ ไม่นับเป็นคนเดียว", np.isnan(events(k, p, F4)[:, 5]).all()); report(R, 1)
    print("SELFTEST", "FAIL" if bad else "PASS"); return bool(bad)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]: sys.exit(selftest())
    if len(sys.argv) != 3: sys.exit(__doc__)
    with ProcessPoolExecutor(3) as ex: R = np.concatenate(list(ex.map(year, [(os.path.join(sys.argv[1], f"XAUUSD_ticks_eet_{y}.csv"), sys.argv[2]) for y in d.YEARS])))
    report(R, len(d.YEARS))
