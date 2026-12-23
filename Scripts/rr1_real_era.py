#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rr1_real_era — card RR-1: (ก) ดอกเบี้ยที่แท้จริงต่ำ หรือ (ข) แนวโน้มดอกเบี้ย หุ้น น้ำมันที่เรียนทิศจาก 3 ปีล่าสุด ทายทิศทองวันถัดไปได้เกินกว่าแนวโน้มทองและดอลลาร์ไหม (รายวัน 1979–2016 · sim) · ข้อมูล ตัวควบคุม และเวลา = mx1_macro_trend.py
usage: rr1_real_era.py --selftest | world <out.npz> <seed> <worlds> | sum <npz…> | look <dir> | power <dir> | test <dir> <out.txt>   (dir = ไฟล์ของ MX-1 และ CPIAUCNS.csv · test ต้องมีบรรทัด RR1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import csv, os, sys
from bisect import bisect_right
from datetime import datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mx1_macro_trend as M
import numpy as np
F, T = M.F, M.T; CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_RR1_real_era.md"); SEED = 20270115; ALPHA = .05; MINW = 1000; q252 = M.q252
BASE = 1250; LEARN = 750; LAG = 2; OWN = .5          # BASE = ฐานเทียบของดอกเบี้ยที่แท้จริง (วันทำการ ราว 5 ปี) · LEARN = ช่วงเรียนทิศ (ราว 3 ปี) · LAG = ผลของวันตัดสินที่ k รู้ครบเมื่อวันตัดสินที่ k+2
NAME = ["ดอกเบี้ยที่แท้จริงต่ำ"] + [f"แนวโน้ม{n} เรียนทิศ" for n in M.MK.values()]; NPOW = 1000; NZERO = 3000
def code(): return F.sha((F.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")) + M.code()).encode())
def names(d): return M.names(d) + [os.path.join(d, "CPIAUCNS.csv")]
def freeze_line(d): return "RR1-FREEZE sha256 " + F.sha((code() + "".join(F.sha(open(f, "rb").read()) for f in names(d))).encode())
def column(f): return [(datetime.strptime(a, "%Y-%m-%d"), float(b)) for a, b in list(csv.reader(open(f, encoding="utf-8")))[1:] if b.strip() not in ("", ".")]


def against_base(v):
    """−เครื่องหมายของ (ค่า − เฉลี่ย BASE ค่าก่อนหน้า ไม่รวมตัวเอง) · ก่อนครบ BASE = nan"""
    c = np.r_[0., np.cumsum(v)]; o = np.full(len(v), np.nan); o[BASE:] = -np.sign(v[BASE:] - (c[BASE:-1] - c[:-1 - BASE]) / BASE); return o


def real_low(rate, cpi, days):
    """ดอกเบี้ย 10 ปี − เงินเฟ้อ 12 เดือนของเดือนที่สองก่อนหน้า (ตัวเลขเดือน m ประกาศกลางเดือน m+1) · +1 = ต่ำกว่าฐาน 5 ปี = คาดว่าทองขึ้น"""
    C = {(t.year, t.month): v for t, v in cpi}
    def infl(t): m = t.year * 12 + t.month - 1 - 2; a, b = divmod(m, 12); return 100 * (C[(a, b + 1)] / C[(a - 1, b + 1)] - 1)
    x = against_base(np.array([v - infl(t) for t, v in rate])); k = [t for t, _ in rate]; j = [bisect_right(k, t) - 1 for t in days]; assert min(j) >= BASE and max((t - k[i]).days for t, i in zip(days, j)) <= M.STALE["DGS10"], "ประวัติดอกเบี้ยสั้นหรือค่าค้าง"; return x[j]


def load(d):
    yr, R, start, k = M.load(d); return yr, R, start, k, real_low(column(os.path.join(d, "DGS10.csv")), column(os.path.join(d, "CPIAUCNS.csv")), k)


def learned(q):
    """q = ผลรายวันของสัญญาณ (หลังหักตัวควบคุมทั้งสองฝั่ง) → ผลเมื่อใช้เครื่องหมายของผลรวม LEARN วันล่าสุดที่รู้แล้ว ณ วันตัดสิน"""
    n = q.shape[-1]; c = F.level(q); a = LEARN + LAG - 1; return np.sign(c[..., LEARN:LEARN + n - a] - c[..., :n - a]) * q[..., a:]


def clear(G, *v):
    """F.clear · ถ้าตัวควบคุมซ้ำกันพอดี (เช่น แนวโน้มทองชี้ทางเดียวทุกวัน) ใช้ pseudo-inverse = หักเท่าที่ตัวควบคุมบอกได้ · กรณีปกติได้ค่าเดิมทุก bit"""
    try: return F.clear(G, *v)
    except np.linalg.LinAlgError: pass
    Z = np.concatenate([np.ones(G.shape[:-1] + (1,)), G], -1); V = np.stack(v, -1); Zt = np.swapaxes(Z, -1, -2); b = np.linalg.pinv(Zt @ Z, rcond=1e-10, hermitian=True) @ (Zt @ V); return b, np.moveaxis(V - Z @ b, -1, 0)


def tval(q): n = np.sqrt((q ** 2).sum(-1)); assert (n > 0).all() and np.isfinite(q).all(), "ไม่มีส่วนที่ต่างจากตัวควบคุม หรือมี nan"; return q.sum(-1) / n


def stats(R, vol, start, low):
    """t สี่ตัว (ด้านเดียว บวก = ทองขึ้นตามที่คาด/ตามทิศที่เรียน)"""
    Z, X, y = M.parts(R, vol); x = np.broadcast_to(low[T.days(R.shape[-1])], y.shape); _b, (u, e) = clear(Z, x, y); o = [tval(u * e)]
    for j, s in enumerate(start): _b, (u, e) = clear(Z[..., s:, :], X[..., s:, j], y[..., s:]); o.append(tval(learned(u * e)))
    return np.stack(o, -1)


def null(R, start, low, g, n):
    """สลับเครื่องหมายทุกตลาดของวันเดียวกันพร้อมกัน → ค่าสูงสุดของสี่ t · ดอกเบี้ยที่แท้จริงคงเดิม"""
    E, m = M.center(R, start); vol = T.vols(E[0]); return np.concatenate([stats(M.flip(E, m, g, min(50, n - k)), vol, start, low).max(-1) for k in range(0, n, 50)])


def observed(R, start, low): return stats(R, T.vols(R[0] - R[0].mean()), start, low)
def era(n, years): return np.where((np.arange(n) // (252 * years)) % 2 == 0, 1., -1.) if years else np.ones(n)


def put(R, vol, x, s, rho, f):
    """ผลตอบแทนทองของวันที่ถือ += rho × ความผันผวน × f(วันตัดสิน) × (ส่วนของ x ที่ไม่อยู่ในตัวควบคุม ปรับเป็นขนาด 1) · แนวโน้มทองคิดจากราคาที่มีผลนั้นแล้ว"""
    R = R.copy(); r = R[:, 0]; Z, _X, y = M.parts(R, vol); b, (u, _e) = clear(Z[:, s:], x[:, s:], y[:, s:]); b = b[..., 0].mean(0); sd = np.sqrt((u ** 2).mean()); c = F.level(r); i0 = T.days(r.shape[1])
    for k in range(s, len(i0)): i = i0[k]; v = f[k] * (x[:, k] - b[0] - F.signs(c, np.array([i]))[:, 0] @ b[1:4] - Z[:, k, 3] * b[4]) / sd; r[:, i + 1] += rho * vol[i - T.V] * v; c[:, i + 2] = c[:, i + 1] + r[:, i + 1]
    return R


def fake_low(R):
    """โลกจำลอง: ดอกเบี้ยต่ำหรือสูงกว่าฐานของตัวเอง (ก่อนครบฐานใช้เฉลี่ยเท่าที่มี)"""
    v = F.level(R[2]); c = np.r_[0., np.cumsum(v)]; i = np.arange(len(v)); a = np.maximum(i - BASE, 0); w = np.where(i > 0, (c[i] - c[a]) / np.maximum(i - a, 1), 0.); return np.where(v >= w, -1., 1.)


KIND = M.KIND
def world(path, seed, W):
    P = {k: [] for k, _ in KIND}
    for w in range(W):
        g = np.random.default_rng([seed, w]); R, s = M.fake(g, 9500, True); Q, _s = M.fake(g, 9500, False)
        for k, A in (("p0", R), ("p1", M.own(R, 0, OWN)), ("p2", M.own(M.own(Q, 2, 2 * OWN), 3, 2 * OWN))): l = fake_low(A); P[k].append(T.pval(null(A, s, l, g, 200), observed(A, s, l).max()))
    np.savez(path, code=code(), seed=seed, **P); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[rr1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    ok = True
    for k, name in KIND: p = np.concatenate([z[k] for z in Z]); n = len(p); fa = (p <= ALPHA).mean(); top = ALPHA + 2 * np.sqrt(ALPHA * (1 - ALPHA) / n); ok &= n >= MINW and fa <= top; print(f"{name}: พบ {fa:.4f} จาก {n} โลก (เพดาน {top:.4f}) · p เฉลี่ย {p.mean():.3f}")
    print(f"[rr1] {'PASS' if ok else 'FAIL'}"); return 0 if ok else 1


def look(d):
    """โหลดไฟล์จริงได้ไหม · ไม่คำนวณสถิติของกติกา"""
    yr, R, start, k, low = load(d); print(f"[look] {R.shape[1]} ผลตอบแทน {k[0]:%Y-%m-%d} ถึง {k[-1]:%Y-%m-%d} · ดอกเบี้ยที่แท้จริงต่ำกว่าฐาน {(low > 0).mean():.2f} ของวัน · เปลี่ยนฝั่ง {(np.diff(low) != 0).sum()} ครั้ง")
    print("สัดส่วนวันต่ำกว่าฐานราย 5 ปี: " + " · ".join(f"{a} {(low[1:][w] > 0).mean():.2f}" for a in range(1980, 2020, 5) for w in [(yr[1:] >= a) & (yr[1:] < a + 5)])); return 0


CELLS = [(0, .4, 0), (0, .6, 0)] + [(j, r, e) for j in (1, 2, 3) for r, e in ((.6, 10), (.9, 0), (.9, 19), (.9, 10), (.9, 5))]
def gated(j, r, e): return (j == 0 and r == .6) or (j in (1, 2) and r == .9 and e in (19, 10))
def power(d):
    """ข้อมูลจริงที่สลับเครื่องหมายแล้วเท่านั้น · ไม่พิมพ์ t ของข้อมูลจริง"""
    yr, R, start, k, low = load(d); E, m = M.center(R, start); vol = T.vols(E[0]); g = np.random.default_rng(SEED); cut = np.quantile(null(R, start, low, g, 4000), 1 - ALPHA); z = np.mean([(stats(M.flip(E, m, g, 100), vol, start, low).max(-1) > cut).mean() for _ in range(NZERO // 100)]); top = .05 + 2 * np.sqrt(.05 * .95 / NZERO); ok = z <= top; i = T.days(R.shape[1])
    print(f"[SIM {k[0]:%Y-%m-%d} ถึง {k[-1]:%Y-%m-%d}] เกณฑ์ max t {cut:.2f} · ไม่ใส่สัญญาณพบ {z:.3f} (เพดาน {top:.3f})", flush=True)
    for j, r, e in CELLS:
        h = []
        for _ in range(NPOW // 100): A = M.flip(E, m, g, 100); x = np.broadcast_to(low[i], (100, len(i))) if j == 0 else M.parts(A, vol)[1][..., j - 1]; h.append((stats(put(A, vol, x, 0 if j == 0 else start[j - 1], r / q252, era(len(i), e)), vol, start, low).max(-1) > cut).mean())
        ok &= not gated(j, r, e) or np.mean(h) >= .8; print(f"{NAME[j]} · {r} ต่อปี · {'ทิศคงที่' if not e else f'กลับทิศทุก {e} ปี'}: พบ {np.mean(h):.3f}{' [ด่าน]' if gated(j, r, e) else ''}", flush=True)
    print(freeze_line(d) if ok else "หยุด ไม่ test: ช่องที่เป็นด่านไม่ถึง 80% หรือแถวไม่ใส่สัญญาณเกินเพดาน"); return 0 if ok else 1


def test(d):
    yr, R, start, _k, low = load(d); t = observed(R, start, low); N = null(R, start, low, np.random.default_rng(SEED), 20000); p = T.pval(N, t.max()); print(f"max t = {t.max():.3f} · p = {p:.4f} (ด้านเดียว · สูงสุดจาก {len(NAME)} · สลับ 20,000 ครั้ง) · {'พบ' if p <= ALPHA else 'ไม่พบ'}")
    for n, x in zip(NAME, t): print(f"{n}: t {x:+.3f} · p ปรับแล้ว {T.pval(N, x):.4f}")
    vol = T.vols(R[0] - R[0].mean()); Z, X, y = M.parts(R, vol); i = T.days(R.shape[1]); Y = yr[i + 2]; print("บรรยายเท่านั้น (ไม่ใช้ตัดสิน):")
    for j, n in enumerate(NAME):
        s = 0 if j == 0 else start[j - 1]; x = low[i] if j == 0 else X[:, j - 1]; _b, (u, e) = clear(Z[s:], x[s:], y[s:]); q = u * e; L = q if j == 0 else learned(q); a = len(y) - len(L)
        print(f"{n}: ราย 5 ปี t ทิศคงที่ " + " ".join(f"{b} {tval(q[w]):+.1f}" for b in range(1980, 2020, 5) for w in [(Y[s:] >= b) & (Y[s:] < b + 5)] if w.sum() > 250) + ("" if j == 0 else " | เรียนทิศ " + " ".join(f"{b} {tval(L[w]):+.1f}" for b in range(1980, 2020, 5) for w in [(Y[a:] >= b) & (Y[a:] < b + 5)] if w.sum() > 250)))


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    g = np.random.default_rng(1); q = g.standard_normal(1200); L = learned(q); a = LEARN + LAG - 1; w = [np.sign(q[k - LAG - LEARN + 1:k - LAG + 1].sum()) * q[k] for k in range(a, 1200)]; ok("เรียนทิศ = เครื่องหมายผลรวม LEARN วันที่รู้แล้ว", len(L) == 1200 - a and np.allclose(L, w))
    q2 = q.copy(); q2[1000 - 1:] = 9.; ok("ทิศที่เรียน ณ วันที่ 1000 ไม่ใช้ผลหลังวันที่ 998", np.sign(learned(q2)[1000 - a]) == np.sign(L[1000 - a]) * np.sign(q[1000]))
    v = g.standard_normal(1400).cumsum(); b = against_base(v); ok("ฐาน 5 ปีไม่รวมวันนี้", np.isnan(b[:BASE]).all() and b[1300] == -np.sign(v[1300] - v[1300 - BASE:1300].mean()))
    from datetime import timedelta
    rate = [(datetime(1970, 1, 1) + timedelta(days=i), 5.) for i in range(3000)]; cpi = [(datetime(1968 + i // 12, i % 12 + 1, 1), 100. if i < 85 else 110.) for i in range(130)]; dd = [datetime(1975, 3, 31), datetime(1975, 4, 1)]; o = real_low(rate, cpi, dd); ok("เงินเฟ้อของ ก.พ. 1975 ใช้ได้ตั้งแต่ 1 เม.ย. (ช้าสองเดือน) และทำให้ดอกเบี้ยแท้จริงต่ำ", o[1] == 1 and o[0] == 0)
    n = 6000; R, start = M.fake(g, n, True); low = fake_low(R); E, m = M.center(R, start); vol = T.vols(E[0]); i = T.days(n); k = 3500; s0 = stats(R, vol, start, low); Z, X, y = M.parts(R, vol); A = np.c_[np.ones(len(y)), Z]; r = [u - A @ np.linalg.lstsq(A, u, rcond=None)[0] for u in (low[i], y)]; ok("t ของดอกเบี้ยแท้จริง = OLS หักตัวควบคุม", np.isclose(s0[0], tval(r[0] * r[1])))
    r = [u - A @ np.linalg.lstsq(A, u, rcond=None)[0] for u in (X[:, 1], y)]; ok("t ของหุ้นเรียนทิศ = คำนวณตรง", np.isclose(s0[2], tval(learned(r[0] * r[1]))))
    G = np.stack([Z, Z]); G[0, :, 2] = 1.; _b, (u, e) = clear(G, np.stack([X[:, 1]] * 2), np.stack([y] * 2)); w = []
    for D in (G[0][:, [0, 1, 3]], Z): D = np.c_[np.ones(len(y)), D]; r = [v - D @ np.linalg.lstsq(D, v, rcond=None)[0] for v in (X[:, 1], y)]; w.append(tval(r[0] * r[1]))
    try: F.clear(G, X[:, 1] + G[..., 0], G[..., 0]); hit = False
    except np.linalg.LinAlgError: hit = True
    ok("ตัวควบคุมซ้ำกันพอดี = ตัดตัวที่ซ้ำออก (และตัวเดิมล้มจริง)", hit and np.allclose(tval(u * e), w))
    B = M.flip(E, m, g, 40); t0 = stats(B, vol, start, low); x = np.broadcast_to(low[i], (40, len(i))); ok("ใส่ 0 = ไม่เปลี่ยน", np.allclose(put(B, vol, x, 0, 0., era(len(i), 0)), B)); u = (stats(put(B, vol, x, 0, .1, era(len(i), 0)), vol, start, low) - t0).mean(0); ok(f"ใส่ที่ดอกเบี้ยแท้จริง: t เปลี่ยน {np.round(u, 1)}", u[0] > 3)
    X = M.parts(B, vol)[1]
    for e in (0, 10): u = stats(put(B, vol, X[..., 1], start[1], .12, era(len(i), e)), vol, start, low).mean(0); ok(f"ใส่ที่หุ้น {'ทิศคงที่' if not e else 'กลับทิศทุก 10 ปี'}: t เฉลี่ย {np.round(u, 1)}", u[2] > 3 and abs(u[3]) < 1)
    print(f"[rr1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 3: world(f[0], int(f[1]), int(f[2])); return 0
    if m == "sum" and f: return total(f)
    if m == "look" and len(f) == 1: return look(f[0])
    if m == "power" and len(f) == 1: return power(f[0])
    if m == "test" and len(f) == 2:
        if freeze_line(f[0]) not in open(CARD, encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด RR1-FREEZE ของ code + ข้อมูลชุดนี้ใน card"); return 2
        try: out = open(f[1], "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f[0])
        finally: sys.stdout = keep; out.close()
        print(open(f[1], encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
