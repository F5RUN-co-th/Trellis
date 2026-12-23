#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rr1_real_era — card RR-1: ช่วงที่ดอกเบี้ยที่แท้จริงต่ำกว่าปกติ ทองขึ้นวันถัดไปเกินกว่าที่แนวโน้มทองและดอลลาร์บอกไหม (รายวัน 1979–2016 · sim) · วัน ราคา ค่าเงิน และเวลา = mx1_macro_trend.py
usage: rr1_real_era.py --selftest | look <dir> | leak <dir> gold|usd|both | world <out.npz> <seed> <worlds> | sum <npz…> | power <dir> | test <dir> <out.txt>   (dir = ไฟล์ของ MX-1 และ CPIAUCNS.csv · test ต้องมีบรรทัด RR1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import csv, os, sys
from bisect import bisect_right
from datetime import datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mx1_macro_trend as M
import numpy as np
F, T = M.F, M.T; CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_RR1_real_era.md"); SEED = 20270115; ALPHA = .05; MINW = 1000; q252 = M.q252
BASE = 1250; OWN = .5          # BASE = ฐานเทียบของดอกเบี้ยที่แท้จริง (วันทำการ ราว 5 ปี)
K = 8                          # จำนวนช่วงเวลาที่ความชันของตัวควบคุมแยกกัน (1 = ความชันเดียวทั้งช่วง) · เลือกด้วยกติกาใน card §3 จากผล leak
NPOW = 1000; NZERO = 3000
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
    """ปีของแต่ละวัน · ผลตอบแทนรายวัน [ทอง, ดอลลาร์] · วัน · สัญญาณ ณ แต่ละวัน"""
    yr, R, _s, k = M.load(d); return yr, R[:2], k, real_low(column(os.path.join(d, "DGS10.csv")), column(os.path.join(d, "CPIAUCNS.csv")), k)


def tval(q): n = np.sqrt((q ** 2).sum(-1)); assert (n > 0).all() and np.isfinite(q).all(), "ไม่มีส่วนที่ต่างจากตัวควบคุม หรือมี nan"; return q.sum(-1) / n


def clear(Z, *v, k=None):
    """หักค่าคงที่หนึ่งตัว และผลเชิงเส้นของ Z ที่ความชันแยกตาม k ช่วงเวลาเท่ากัน ออกจากแต่ละตัวใน v · pseudo-inverse รองรับตัวควบคุมที่ซ้ำกันในช่วงใดช่วงหนึ่ง"""
    n = Z.shape[-2]; V = np.stack([np.ones(Z.shape[:-1])] + [np.broadcast_to(x, Z.shape[:-1]) for x in v], -1)
    for a, b in zip(*(lambda e: (e[:-1], e[1:]))(np.arange((k or K) + 1) * n // (k or K))): z = Z[..., a:b, :]; zt = np.swapaxes(z, -1, -2); V[..., a:b, :] -= z @ (np.linalg.pinv(zt @ z, rcond=1e-10, hermitian=True) @ (zt @ V[..., a:b, :]))
    o = V[..., :1]; V = V[..., 1:] - o * ((o * V[..., 1:]).sum(-2, keepdims=True) / (o ** 2).sum(-2, keepdims=True)); return [V[..., j] for j in range(len(v))]


def parts(R, vol): D, G, y = F.parts(R[..., 0, :], R[..., 1, :], vol); return np.concatenate([G, D[..., None]], -1), y
def stat(R, vol, low, k=None):
    """t ของสัญญาณ (ด้านเดียว บวก = ทองขึ้นเมื่อดอกเบี้ยที่แท้จริงต่ำ)"""
    Z, y = parts(R, vol); u, e = clear(Z, low[T.days(R.shape[-1])], y, k=k); return tval(u * e)


def center(R): m = R.mean(-1, keepdims=True); return R - m, m
def null(R, low, g, n, ks=(None,)):
    """สลับเครื่องหมายทองและดอลลาร์ของวันเดียวกันพร้อมกัน · สัญญาณคงเดิม · คืน t แถวละ k"""
    E, m = center(R); vol = T.vols(E[0]); o = []
    for a in range(0, n, 50): A = M.flip(E, m, g, min(50, n - a)); o.append([stat(A, vol, low, k) for k in ks])
    return np.concatenate(o, 1)


def observed(R, low, k=None): return float(stat(R, T.vols(R[0] - R[0].mean()), low, k))


def put(R, vol, low, rho):
    """ผลตอบแทนทองของวันที่ถือ += rho × ความผันผวน × (สัญญาณ หักค่าเฉลี่ย ปรับเป็นขนาด 1) · ขนาดจึงเป็นของสัญญาณเอง รวมส่วนที่ตัวควบคุมดูดไป"""
    i = T.days(R.shape[-1]); x = low[i] - low[i].mean(); R = R.copy(); R[..., 0, i + 1] += rho * vol[i - T.V] * x / x.std(); return R


SHAPE = ("กลับทิศทุก 10 ปี", "กลับทิศทุก 19 ปี", "0.67 ก่อนปี 1998 แล้ว 0.12", "แย่สุดราย 5 ปี", "แย่สุดราย 3 ปี"); SIZE = .67
def nuisance(R, vol, low, who, shape, yr):
    """ใส่ผลของตัวควบคุมที่เปลี่ยนตามยุคให้ทอง โดยสัญญาณไม่มีผลเลย · แย่สุด = แต่ละช่วงเลือกทิศที่ทำให้ดูเหมือนสัญญาณมีผลมากที่สุด · both = ใส่ทั้งสองตัว ตัวละขนาดเต็ม"""
    if who == "both": return nuisance(nuisance(R, vol, low, "usd", shape, yr), vol, low, "gold", shape, yr)
    R = R.copy(); r = R[:, 0]; n = r.shape[1]; i = T.days(n); Z, _y = parts(R, vol); c = Z[..., 3] if who == "usd" else Z[..., :3].mean(-1); sd = np.sqrt((c ** 2).mean()); a = np.arange(len(i)); x = low[i] - low[i].mean()
    if shape < 2: f = np.broadcast_to(SIZE * np.where((a // (252 * (10, 19)[shape])) % 2 == 0, 1., -1.), c.shape)
    elif shape == 2: f = np.broadcast_to(np.where(yr[i + 2] < 1998, .67, .12), c.shape)
    else:
        f = np.empty(c.shape); w = 252 * (5, 3)[shape - 3]
        for b in range(0, len(i), w): s = np.sign((x[b:b + w] * c[:, b:b + w]).sum(-1)); f[:, b:b + w] = SIZE * np.where(s == 0, 1, s)[:, None]
    if who == "usd": r[:, i + 1] += f / q252 * vol[i - T.V] * c / sd; return R
    L = F.level(r)
    for j, d in enumerate(i): r[:, d + 1] += f[:, j] / q252 * vol[d - T.V] * F.signs(L, np.array([d]))[:, 0].mean(-1) / sd; L[:, d + 2] = L[:, d + 1] + r[:, d + 1]
    return R


KS = (1, 8); WHO = ("gold", "usd", "both")
def leak(d, who):
    """อัตราพบผิดบนข้อมูลจริงที่สลับเครื่องหมายแล้ว เมื่อผลของทองหรือดอลลาร์เองเปลี่ยนตามยุค · p พ้น = ค่า p ปกติที่การรั่วนั้นทำได้ต่ำกว่าเพียง 5% ของครั้ง · ไม่พิมพ์ t ของข้อมูลจริง"""
    yr, R, _k, low = load(d); E, m = center(R); vol = T.vols(E[0]); g = np.random.default_rng([SEED, 9, WHO.index(who)]); N = null(R, low, g, 10000, KS); cut = np.quantile(N, 1 - ALPHA, axis=1); top = ALPHA + 3 * np.sqrt(ALPHA * (1 - ALPHA) / NZERO); print(f"[leak {who}] เพดาน {top:.4f} · ความชันแยก {KS} ช่วง", flush=True)
    for s, n in enumerate(SHAPE): t = np.concatenate([[stat(A, vol, low, k) for k in KS] for _ in range(NZERO // 50) for A in [nuisance(M.flip(E, m, g, 50), vol, low, who, s, yr)]], 1); h = (t > cut[:, None]).mean(1); print(f"{who} · {n}: พบผิด " + " / ".join(f"{x:.4f}{'' if x <= top else ' เกิน'}" for x in h) + " · p พ้น " + " / ".join(f"{T.pval(a, np.quantile(b, 1 - ALPHA)):.4f}" for a, b in zip(N, t)), flush=True)
    return 0


def fake_low(R):
    """โลกจำลอง: ดอกเบี้ยต่ำหรือสูงกว่าฐานของตัวเอง (ก่อนครบฐานใช้เฉลี่ยเท่าที่มี)"""
    v = F.level(R[2]); c = np.r_[0., np.cumsum(v)]; i = np.arange(len(v)); a = np.maximum(i - BASE, 0); w = np.where(i > 0, (c[i] - c[a]) / np.maximum(i - a, 1), 0.); return np.where(v >= w, -1., 1.)


KIND = M.KIND
def world(path, seed, W):
    P = {k: [] for k, _ in KIND}
    for w in range(W):
        g = np.random.default_rng([seed, w]); R, _s = M.fake(g, 9500, True); Q, _s = M.fake(g, 9500, False)
        for k, A in (("p0", R), ("p1", M.own(R, 0, OWN)), ("p2", M.own(M.own(Q, 2, 2 * OWN), 3, 2 * OWN))): l = fake_low(A); P[k].append(T.pval(null(A[:2], l, g, 200)[0], observed(A[:2], l)))
    np.savez(path, code=code(), seed=seed, **P); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[rr1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    ok = True
    for k, name in KIND: p = np.concatenate([z[k] for z in Z]); n = len(p); fa = (p <= ALPHA).mean(); top = ALPHA + 2 * np.sqrt(ALPHA * (1 - ALPHA) / n); ok &= n >= MINW and fa <= top; print(f"{name}: พบ {fa:.4f} จาก {n} โลก (เพดาน {top:.4f}) · p เฉลี่ย {p.mean():.3f}")
    print(f"[rr1] {'PASS' if ok else 'FAIL'}"); return 0 if ok else 1


def look(d):
    """โหลดไฟล์จริงได้ไหม · ไม่คำนวณสถิติของกติกา"""
    yr, R, k, low = load(d); print(f"[look] {R.shape[1]} ผลตอบแทน {k[0]:%Y-%m-%d} ถึง {k[-1]:%Y-%m-%d} · ดอกเบี้ยที่แท้จริงต่ำกว่าฐาน {(low > 0).mean():.2f} ของวัน · เปลี่ยนฝั่ง {(np.diff(low) != 0).sum()} ครั้ง")
    print("สัดส่วนวันต่ำกว่าฐานราย 5 ปี: " + " · ".join(f"{a} {(low[w] > 0).mean():.2f}" for a in range(1980, 2020, 5) for w in [(yr >= a) & (yr < a + 5)])); return 0


SR = (.3, .4, .5, .6); GATE = .6
def power(d):
    """ข้อมูลจริงที่สลับเครื่องหมายแล้วเท่านั้น · ไม่พิมพ์ t ของข้อมูลจริง"""
    _yr, R, k, low = load(d); E, m = center(R); vol = T.vols(E[0]); g = np.random.default_rng([SEED, 8]); cut = np.quantile(null(R, low, g, 10000), 1 - ALPHA); z = (null(R, low, g, NZERO) > cut).mean(); top = ALPHA + 2 * np.sqrt(ALPHA * (1 - ALPHA) / NZERO); h = [np.mean([(stat(put(M.flip(E, m, g, 50), vol, low, s / q252), vol, low) > cut).mean() for _ in range(NPOW // 50)]) for s in SR]; ok = z <= top and h[SR.index(GATE)] >= .8
    print(f"[SIM {k[0]:%Y-%m-%d} ถึง {k[-1]:%Y-%m-%d}] เกณฑ์ t {cut:.2f} · ไม่ใส่สัญญาณพบ {z:.3f} (เพดาน {top:.3f}) · " + " · ".join(f"{s} ต่อปี พบ {x:.3f}" for s, x in zip(SR, h))); print(freeze_line(d) if ok else f"หยุด ไม่ test: ความไวที่ {GATE} ไม่ถึง 80% หรือแถวไม่ใส่สัญญาณเกินเพดาน"); return 0 if ok else 1


def test(d):
    yr, R, _k, low = load(d); t = observed(R, low); p = T.pval(null(R, low, np.random.default_rng(SEED), 20000)[0], t); print(f"t = {t:.3f} · p = {p:.4f} (ด้านเดียว · สลับ 20,000 ครั้ง · ความชันของตัวควบคุมแยก {K} ช่วง) · {'พบ' if p <= ALPHA else 'ไม่พบ'}")
    vol = T.vols(R[0] - R[0].mean()); Z, y = parts(R, vol); i = T.days(R.shape[1]); Y = yr[i + 2]; print("บรรยายเท่านั้น (ไม่ใช้ตัดสิน):"); u, e = clear(Z, low[i], y); q = u * e; print("ราย 5 ปี t " + " · ".join(f"{b} {tval(q[w]):+.1f}" for b in range(1980, 2020, 5) for w in [(Y >= b) & (Y < b + 5)]))
    print(" · ".join(f"{n} เฉลี่ยต่อวัน {y[w].mean():+.4f} ของความผันผวน ({w.sum()} วัน)" for n, w in (("ดอกเบี้ยแท้จริงต่ำ", low[i] > 0), ("สูง", low[i] <= 0))))


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    from datetime import timedelta
    g = np.random.default_rng(1); v = g.standard_normal(1400).cumsum(); b = against_base(v); ok("ฐาน 5 ปีไม่รวมวันนี้", np.isnan(b[:BASE]).all() and b[1300] == -np.sign(v[1300] - v[1300 - BASE:1300].mean()))
    rate = [(datetime(1970, 1, 1) + timedelta(days=i), 5.) for i in range(3000)]; cpi = [(datetime(1968 + i // 12, i % 12 + 1, 1), 100. if i < 85 else 110.) for i in range(130)]; o = real_low(rate, cpi, [datetime(1975, 3, 31), datetime(1975, 4, 1)]); ok("เงินเฟ้อของ ก.พ. 1975 ใช้ได้ตั้งแต่ 1 เม.ย. (ช้าสองเดือน) และทำให้ดอกเบี้ยแท้จริงต่ำ", o[1] == 1 and o[0] == 0)
    n = 6000; A, _s = M.fake(g, n, True); low = fake_low(A); R = A[:2]; E, m = center(R); vol = T.vols(E[0]); i = T.days(n); Z, y = parts(R, vol); N = len(y)
    def direct(Z, k): e = np.arange(k + 1) * N // k; W = np.column_stack([np.ones(N)] + [Z * ((np.arange(N) >= a) & (np.arange(N) < b))[:, None] for a, b in zip(e[:-1], e[1:])]); r = [u - W @ np.linalg.lstsq(W, u, rcond=None)[0] for u in (low[i], y)]; return tval(r[0] * r[1])
    for k in KS: ok(f"t = OLS ตรง เมื่อความชันแยก {k} ช่วง", np.isclose(stat(R, vol, low, k), direct(Z, k)))
    Z2 = Z.copy(); Z2[:N // 8, 2] = 1.; Z2[:, 0] = Z2[:, 1]; ok("ตัวควบคุมซ้ำกันพอดี = OLS ที่ตัดตัวซ้ำออก", all(np.isclose(tval(np.prod(clear(Z2, low[i], y, k=k), 0)), direct(Z2, k)) for k in KS))
    B = M.flip(E, m, g, 40); t0 = stat(B, vol, low); ok("ใส่ 0 = ไม่เปลี่ยน", np.array_equal(put(B, vol, low, 0.), B)); u = (stat(put(B, vol, low, .1), vol, low) - t0).mean(); ok(f"ใส่สัญญาณ: t เปลี่ยน {u:.1f}", u > 3)
    j = 4000; C = B.copy(); C[:, :, i[j] + 1:] += .01; ok("ตัวควบคุม ณ วันตัดสินไม่ใช้ผลตอบแทนหลังวันนั้น", np.array_equal(parts(C, vol)[0][:, :j + 1], parts(B, vol)[0][:, :j + 1]))
    yr = 1979 + np.arange(n + 1) // 252
    for who in ("gold", "usd"): X = nuisance(B, vol, low, who, 3, yr); q = [stat(X, vol, low, k).mean() - stat(B, vol, low, k).mean() for k in KS]; ok(f"ผลของ {who} แบบแย่สุดรั่วเข้าความชันเดียว ({q[0]:+.2f}) มากกว่าความชันแยก ({q[1]:+.2f})", q[0] > .3 and q[0] > q[1]); ok(f"ใส่ผลของ {who} แล้วแถวดอลลาร์คงเดิม", np.array_equal(X[:, 1], B[:, 1]) and not np.array_equal(X[:, 0], B[:, 0]))
    print(f"[rr1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 3: world(f[0], int(f[1]), int(f[2])); return 0
    if m == "sum" and f: return total(f)
    if m == "look" and len(f) == 1: return look(f[0])
    if m == "leak" and len(f) == 2 and f[1] in WHO: return leak(*f)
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
