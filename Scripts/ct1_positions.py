#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ct1_positions — card CT-1: การถือครองทองของนักเก็งกำไร (COT) ทายทิศทองวันถัดไปได้เกินกว่าแนวโน้มของทองและดอลลาร์ไหม (รายวัน 1994–2016 · sim) · โครงเดียวกับ fx1_dollar_lead.py
usage: ct1_positions.py --selftest | look <dir> | world <out.npz> <seed> <worlds> | sum <npz…> | power <dir> | test <dir> <out.txt>   (dir = ไฟล์ของ FX-1 และ cot_gold.csv · test ต้องมีบรรทัด CT1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import csv, os, sys
from datetime import datetime, timedelta
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fx1_dollar_lead as F
import numpy as np
T = F.T; CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_CT1_positions.md"); SEED = 20270102; ALPHA = .05; MINW = 1000; SR = (.3, .4, .5, .6, .7); GATE = .7; NPOW = 1000; NZERO = 3000; OWN = .5; q252 = F.q252
SIG = ("ระดับ", "การเปลี่ยน"); RANK, CHG = 52, 4          # ระดับ = อันดับของสัดส่วนถือสุทธิใน 52 รายงานล่าสุด (−1 ถึง +1) · การเปลี่ยน = เครื่องหมายเทียบ 4 รายงานก่อน
D0, R0, WEEKLY = datetime(1992, 12, 1), datetime(1993, 1, 1), datetime(2001, 1, 1)          # วันแรกของราคา · รายงานแรก · ก่อน WEEKLY ประกาศทุกสองสัปดาห์
LATE = ((datetime(1995, 11, 7), datetime(1996, 1, 30), datetime(1996, 2, 19)), (datetime(2013, 10, 1), datetime(2013, 10, 31), datetime(2013, 11, 25)))          # หน่วยงานรัฐปิด: รายงานของช่วงนั้นถือว่ารู้ช้าสุด
def code(): return F.sha((F.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")) + F.code()).encode())
def names(d): return F.names(d) + [os.path.join(d, "cot_gold.csv")]
def freeze_line(d): return "CT1-FREEZE sha256 " + F.sha((code() + "".join(F.sha(open(f, "rb").read()) for f in names(d))).encode())


def known(a):
    """วันแรกที่ใช้รายงานของวัน a ได้ นับจากวันอังคารปกติของรายงาน (วันหยุดทำให้ลงวันที่จันทร์ พุธ หรือศุกร์ก่อนหน้า): อังคารถัดไป (+7) และเข้าจริงวันทำการถัดจากนั้น จึงรองรับการประกาศที่เลื่อนถึงวันอังคาร · ช่วงประกาศทุกสองสัปดาห์ +13"""
    u = a + timedelta(days={0: 1, 1: 0, 2: -1, 4: 4}[a.weekday()] + (7 if a >= WEEKLY else 13)); return max([u] + [z for x, y, z in LATE if x <= a <= y])


class Geo:
    """ปฏิทิน: wk[r] = รายงานที่ช่วงของมันมีผลตอบแทนวัน r · J = รายงานล่าสุดที่รู้ ณ วันตัดสิน · s = วันตัดสินแรกที่มีรายงานครบ RANK"""
    def __init__(self, days, asof):
        u = np.maximum.accumulate(np.array([known(a) for a in asof], "M8[D]")); d = np.array(days, "M8[D]"); self.wk = np.searchsorted(np.array(asof, "M8[D]"), d[1:], "left"); self.m = len(asof); self.asof = asof; i = T.days(len(days) - 1); J = np.searchsorted(u, d[i], "right") - 1; self.s = int(np.argmax(J >= RANK - 1)); assert (J[self.s:] >= RANK - 1).all(); self.J = J[self.s:]; self.i = i[self.s:]


def load(d):
    """→ ปีของแต่ละวัน · ผลตอบแทนทองและดอลลาร์ (2, n) · ผลต่างของสัดส่วนถือสุทธิรายรายงาน · ปฏิทิน · วัน"""
    yr, lg, ld, _l, k = F.load(d); w = np.array([t >= D0 for t in k]); r = [(datetime.strptime(a, "%Y-%m-%d"), float(o), float(l), float(h)) for a, o, l, h in list(csv.reader(open(names(d)[-1], encoding="utf-8")))[1:]]; r = [x for x in r if x[0] >= R0]; a = [x[0] for x in r]; gap = [(q - p).days for p, q in zip(a, a[1:])]
    assert a == sorted(set(a)) and max(gap) <= 14 and all(o > 0 and l >= 0 and h >= 0 and l <= o and h <= o for _, o, l, h in r), "รายงานซ้ำ ไม่เรียง ขาดเกิน 14 วัน หรือค่าผิด"; x = np.array([(l - h) / o for _, o, l, h in r]); days = [t for t in k if t >= D0]; return yr[w], np.diff(np.stack([lg[w], ld[w]]), axis=-1), np.diff(x, prepend=x[0]), Geo(days, a), days


def look(d):
    """ตรวจว่าโหลดไฟล์จริงได้ก่อนเริ่มงานยาว · ไม่คำนวณสถิติของกติกา"""
    _y, R, x, G, k = load(d); wait = np.array([(k[i] - G.asof[j]).days for i, j in zip(G.i, G.J)])
    print(f"[look] {R.shape[1]} ผลตอบแทน {k[0]:%Y-%m-%d} ถึง {k[-1]:%Y-%m-%d} · {G.m} รายงาน · วันตัดสิน {len(G.i)} เริ่ม {k[G.i[0]]:%Y-%m-%d} · อายุของรายงานที่ใช้ (วัน) ต่ำสุด {wait.min()} กลาง {np.median(wait):.0f} สูงสุด {wait.max()}"); return 0


def signals(x, J):
    """x (…, m) = ผลต่างรายรายงาน → สัญญาณสองตัว ณ วันตัดสิน (…, วัน, 2)"""
    c = np.cumsum(x, -1); W = np.lib.stride_tricks.sliding_window_view(c, RANK, axis=-1); lev = np.concatenate([np.zeros(c.shape[:-1] + (RANK - 1,)), ((W < c[..., RANK - 1:, None]).mean(-1) - (W > c[..., RANK - 1:, None]).mean(-1))], -1); ch = np.sign(c - np.concatenate([c[..., :1].repeat(CHG, -1), c[..., :-CHG]], -1)); return np.stack([lev[..., J], ch[..., J]], -1)


def parts(R, x, vol, G):
    D, S, y = F.parts(R[..., 0, :], R[..., 1, :], vol); return np.concatenate([S, D[..., None]], -1)[..., G.s:, :], signals(x, G.J), y[..., G.s:]


def stats(R, x, vol, G): Z, X, y = parts(R, x, vol, G); return np.stack([F.stat(X[..., j], Z, y) for j in range(2)], -1)
def center(R, x): m, mx = R.mean(-1, keepdims=True), x[1:].mean(); e = x - mx; e[0] = 0; return R - m, m, e, mx


def flip(E, m, e, mx, G, g, B):
    """สลับเครื่องหมายทั้งช่วงของรายงาน: ทอง ดอลลาร์ และการเปลี่ยนการถือครองในช่วงเดียวกันพร้อมกัน → คงผลที่ราคาดึงการถือครองไว้"""
    f = g.integers(0, 2, (B, G.m + 1)) * 2. - 1; return E * f[:, None, G.wk] + m, e * f[:, :-1] + mx


def null(R, x, G, g, n): E, m, e, mx = center(R, x); vol = T.vols(E[0]); return np.concatenate([np.abs(stats(*flip(E, m, e, mx, G, g, min(50, n - k)), vol, G)).max(-1) for k in range(0, n, 50)])
def observed(R, x, G): return stats(R, x, T.vols(R[0] - R[0].mean()), G)


def inject(R, x, vol, G, j, rho):
    """ผลตอบแทนทองของวันที่ถือ += rho × ความผันผวน × (ส่วนของสัญญาณ j ที่ไม่อยู่ในตัวควบคุม ปรับเป็นขนาด 1) · แนวโน้มทองคิดจากราคาที่มีผลนั้นแล้ว"""
    R = R.copy(); r = R[:, 0]; Z, X, y = parts(R, x, vol, G); b, (u, _e) = F.clear(Z, X[..., j], y); b = b[..., 0].mean(0); sd = np.sqrt((u ** 2).mean()); c = F.level(r)
    for k, i in enumerate(G.i): q = (X[:, k, j] - b[0] - F.signs(c, np.array([i]))[:, 0] @ b[1:4] - Z[:, k, 3] * b[4]) / sd; r[:, i + 1] += rho * vol[i - T.V] * q; c[:, i + 2] = c[:, i + 1] + r[:, i + 1]
    return R


def fake(g, follow=.5):
    """โลกจำลองบนปฏิทินจันทร์–ศุกร์ รายงานทุกวันอังคาร: สัดส่วนถือสุทธิกลับหาค่ากลางและตามราคาในสัปดาห์เดียวกัน (follow = corr)"""
    days = [D0 + timedelta(days=q) for q in range(8790) if (D0 + timedelta(days=q)).weekday() < 5]; asof = [R0 + timedelta(days=4 + 7 * q) for q in range(1252)]; G = Geo(days, asof); a, b = F.pair(g, len(days) - 1); w = np.bincount(G.wk, a - a.mean(), G.m + 1)[:-1]; z = follow * w / w.std() + np.sqrt(1 - follow ** 2) * g.standard_normal(G.m); x = np.zeros(G.m)
    for q in range(1, G.m): x[q] = .93 * x[q - 1] + z[q]
    return np.stack([a, b]), np.diff(x, prepend=x[0]), G


KIND = (("p0", "ไม่มีอะไรให้ทำนาย · การถือครองตามราคา"), ("p1", f"ทองมีแนวโน้มของตัวเอง {OWN} ต่อปี · การถือครองตามราคา"))
def trended(R, x, G):
    """ใส่แนวโน้มของตัวเองให้ทอง แล้วให้การถือครองตามราคาที่เปลี่ยนไปในสัดส่วนเดิม"""
    Q = R.copy(); m = R[0].mean(); Q[0] = T.inject((R[0] - m)[None], m, OWN / q252)[0][0]; w = lambda r: np.bincount(G.wk, r, G.m + 1)[:-1]; a = w(R[0] - m); k = (a * x).sum() / (a * a).sum(); return Q, x + k * (w(Q[0]) - w(R[0]))


def world(path, seed, W):
    P = {k: [] for k, _ in KIND}
    for w in range(W):
        g = np.random.default_rng([seed, w]); R, x, G = fake(g)
        for k, (A, v) in (("p0", (R, x)), ("p1", trended(R, x, G))): P[k].append(T.pval(null(A, v, G, g, 200), np.abs(observed(A, v, G)).max()))
    np.savez(path, code=code(), seed=seed, **P); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[ct1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    ok = True
    for k, name in KIND: p = np.concatenate([z[k] for z in Z]); n = len(p); fa = (p <= ALPHA).mean(); top = ALPHA + 2 * np.sqrt(ALPHA * (1 - ALPHA) / n); ok &= n >= MINW and fa <= top; print(f"{name}: พบ {fa:.4f} จาก {n} โลก (เพดาน {top:.4f}) · p เฉลี่ย {p.mean():.3f}")
    print(f"[ct1] {'PASS' if ok else 'FAIL'}"); return 0 if ok else 1


def power(d):
    """ข้อมูลจริงที่สลับเครื่องหมายแล้วเท่านั้น · ไม่พิมพ์ t ของข้อมูลจริง"""
    _y, R, x, G, k = load(d); E, m, e, mx = center(R, x); vol = T.vols(E[0]); g = np.random.default_rng(SEED); cut = np.quantile(null(R, x, G, g, 4000), 1 - ALPHA); z = np.mean([(np.abs(stats(*flip(E, m, e, mx, G, g, 100), vol, G)).max(-1) > cut).mean() for _ in range(NZERO // 100)]); top = .05 + 2 * np.sqrt(.05 * .95 / NZERO); ok = z <= top; w = np.bincount(G.wk, R[0], G.m + 1)[1:-1]
    print(f"[SIM วันตัดสิน {k[G.i[0]]:%Y-%m-%d} ถึง {k[G.i[-1]]:%Y-%m-%d}] {len(G.i)} วัน · corr ของราคากับการเปลี่ยนการถือครองในช่วงเดียวกัน {np.corrcoef(w, x[1:])[0, 1]:+.2f} · เกณฑ์ max|t| {cut:.2f} · ไม่ใส่สัญญาณพบ {z:.3f} (เพดาน {top:.3f})", flush=True)
    for j, n in enumerate(SIG):
        h = []
        for s in SR:
            q = []
            for _ in range(NPOW // 100): A, v = flip(E, m, e, mx, G, g, 100); q.append((np.abs(stats(inject(A, v, vol, G, j, s / q252), v, vol, G)).max(-1) > cut).mean())
            h.append(np.mean(q))
        ok &= h[SR.index(GATE)] >= .8; print(f"{n}: " + " · ".join(f"{s} ต่อปี พบ {v:.3f}" for s, v in zip(SR, h)), flush=True)
    print(freeze_line(d) if ok else f"หยุด ไม่ test: ความไวที่ {GATE} ไม่ถึง 80% หรือแถวไม่ใส่สัญญาณเกินเพดาน"); return 0 if ok else 1


def test(d):
    yr, R, x, G, _k = load(d); t = observed(R, x, G); M = null(R, x, G, np.random.default_rng(SEED), 20000); p = T.pval(M, np.abs(t).max()); print(f"max|t| = {np.abs(t).max():.3f} · p = {p:.4f} (สองด้าน · สูงสุดจาก 2 สัญญาณ · สลับ 20,000 ครั้ง) · {'พบ' if p <= ALPHA else 'ไม่พบ'}")
    for n, v in zip(SIG, t): print(f"{n}: t {v:+.3f} · p ปรับแล้ว {T.pval(M, abs(v)):.4f}")
    vol = T.vols(R[0] - R[0].mean()); Z, X, y = parts(R, x, vol, G); Y = yr[G.i + 2]; h = R[0][G.i + 1]; print("บรรยายเท่านั้น (ไม่ใช้ตัดสิน):")
    cells = lambda Z, X, y: np.stack([F.stat(X[..., w, j], Z[..., w, :], y[..., w]) for j in range(2) for q in range(1994, 2016, 6) for w in [np.flatnonzero((Y >= q) & (Y < q + 6))]], -1)
    c = cells(Z, X, y); E, m, e, mx = center(R, x); g = np.random.default_rng(SEED + 1); N = np.concatenate([np.abs(cells(*parts(*flip(E, m, e, mx, G, g, 50), vol, G))).max(-1) for _ in range(40)]); print(f"ราย 6 ปี (1994 / 2000 / 2006 / 2012): " + " · ".join(f"{n} {np.round(v, 2)}" for n, v in zip(SIG, np.split(c, 2))) + f" · p ของค่าสูงสุดทั้งตาราง {T.pval(N, np.abs(c).max()):.3f}")
    for j, n in enumerate(SIG):
        v = X[..., j]; w = np.sign(t[j]) * v; turn = np.abs(np.diff(np.r_[0., w])); print(f"{n}: t ไม่หักตัวควบคุม {T.stat(v, y):+.2f} · t ไม่หารความผันผวน {F.stat(v, Z, h):+.2f} · กำไรต่อความเสี่ยงต่อปี [ดิบ] ตามเครื่องหมายที่พบ (เลือกทิศหลังเห็นผล): " + " · ".join(f"ต้นทุน {q * 100:.2f}% = {(w * h - q * turn).mean() / (w * h - q * turn).std() * q252:+.3f}" for q in (0., .0003, .0010)))


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    g = np.random.default_rng(1); R, x, G = fake(g); E, m, e, mx = center(R, x); vol = T.vols(E[0]); Z, X, y = parts(R, x, vol, G); n = R.shape[1]; days = [D0 + timedelta(days=q) for q in range(8790) if (D0 + timedelta(days=q)).weekday() < 5]; asof = [R0 + timedelta(days=4 + 7 * q) for q in range(1252)]; k = 1500; j = G.J[k]
    ok("รายงานทุกฉบับที่ใช้ประกาศก่อนวันตัดสิน และเป็นฉบับล่าสุดที่รู้", all(known(asof[q]) <= days[i] for q, i in zip(G.J, G.i)) and all(known(asof[q + 1]) > days[i] for q, i in zip(G.J, G.i) if q + 1 < G.m))
    ok("วันแรกที่ใช้ได้: รายสัปดาห์ +7 · ทุกสองสัปดาห์ +13 · หน่วยงานรัฐปิด", known(datetime(2005, 3, 1)) == datetime(2005, 3, 8) and known(datetime(1997, 3, 4)) == datetime(1997, 3, 17) and known(datetime(2013, 10, 8)) == datetime(2013, 11, 25))
    ok("สัปดาห์วันหยุด: 23 ธ.ค. 2014 (ประกาศ 30 ธ.ค.) · รายงานลงวันศุกร์ 21 ธ.ค. 2001 · วันจันทร์ 22 ธ.ค. 2008 · วันพุธ", known(datetime(2014, 12, 23)) == datetime(2014, 12, 30) and known(datetime(2001, 12, 21)) == datetime(2002, 1, 1) and known(datetime(2008, 12, 22)) == datetime(2008, 12, 30) and known(datetime(2007, 1, 3)) == datetime(2007, 1, 9))
    c = np.cumsum(x); w = c[j - 51:j + 1]; ok("ระดับ = อันดับใน 52 รายงาน · การเปลี่ยน = เทียบ 4 รายงานก่อน", np.isclose(X[k, 0], ((w < c[j]).sum() - (w > c[j]).sum()) / 52) and X[k, 1] == np.sign(c[j] - c[j - 4]))
    q = x.copy(); q[j + 1:] = 9.; Q = R.copy(); Q[:, G.i[k]:] = .03; Z2, X2, _y = parts(Q, q, vol, G); ok("สัญญาณและตัวควบคุมไม่ใช้ข้อมูลหลังวันตัดสิน", np.array_equal(Z[:k + 1], Z2[:k + 1]) and np.array_equal(X[:k + 1], X2[:k + 1]) and not np.array_equal(X, X2))
    A = np.c_[np.ones(len(y)), Z]; r = [v - A @ np.linalg.lstsq(A, v, rcond=None)[0] for v in (X[:, 0], y)]; u = r[0] * r[1]; ok("หักตัวควบคุม = OLS", np.isclose(observed(R, x, G)[0], u.sum() / np.sqrt((u ** 2).sum())))
    ok("ผลตอบแทนอยู่ในช่วงของรายงานที่ถูก", all(asof[G.wk[z] - 1] < days[z + 1] <= asof[G.wk[z]] for z in range(100, 6000)))
    P, v = flip(E, m, e, mx, G, g, 40); W = lambda a: np.array([np.bincount(G.wk, z, G.m + 1)[:-1] for z in a]); ok("สลับแล้วคงความสัมพันธ์ของราคากับการถือครองในช่วงเดียวกัน", np.allclose((W(P[:, 0] - m[0]) * (v - mx))[:, 1:], (W(E[:1]) * e)[:, 1:]) and .3 < np.corrcoef(W(E[:1])[0], x)[0, 1] < .6)
    t0 = stats(P, v, vol, G); ok("ใส่ 0 = ไม่เปลี่ยน", np.allclose(inject(P, v, vol, G, 0, 0.), P))
    for z, nm in enumerate(SIG): u = (stats(inject(P, v, vol, G, z, .12), v, vol, G) - t0).mean(0); ok(f"ใส่สัญญาณที่{nm} 0.12 ต่อวัน: t เปลี่ยน {np.round(u, 1)}", u[z] > 3 and u[z] > u[1 - z] + 1)
    print(f"[ct1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "look" and len(f) == 1: return look(f[0])
    if m == "world" and len(f) == 3: world(f[0], int(f[1]), int(f[2])); return 0
    if m == "sum" and f: return total(f)
    if m == "power" and len(f) == 1: return power(f[0])
    if m == "test" and len(f) == 2:
        if freeze_line(f[0]) not in open(CARD, encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด CT1-FREEZE ของ code + ข้อมูลชุดนี้ใน card"); return 2
        try: out = open(f[1], "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f[0])
        finally: sys.stdout = keep; out.close()
        print(open(f[1], encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
