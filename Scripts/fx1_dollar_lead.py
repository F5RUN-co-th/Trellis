#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fx1_dollar_lead — card FX-1: แนวโน้มของดอลลาร์ทายทิศทองวันถัดไปได้เกินกว่าแนวโน้มของทองเองไหม (รายวัน 1979–2016 · sim) · โครง หน้าต่าง และการหารความผันผวน = td1_daily_trend.py
usage: fx1_dollar_lead.py --selftest | world <out.npz> <seed> <worlds> | sum <npz…> | power <dir> | test <dir> <out.txt>   (dir มี fix.csv และ s_XUDL{USS,JYD,SFD,ERD}.csv · test ต้องมีบรรทัด FX1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import csv, os, sys
from datetime import datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import td1_daily_trend as T
import numpy as np
CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_FX1_dollar_lead.md"); SEED = 20261231; ALPHA = .05; MINW = 1000; SR = (0., .2, .3, .4, .5); GATE = .5; NPOW = 3000; OWN = .5          # OWN = แนวโน้มของทองเอง (ต่อปี) ที่ใส่ในโลกที่ดอลลาร์ไม่มีผล
FX = {"USS": -1, "JYD": 1, "SFD": 1, "ERD": 1}          # USS = ดอลลาร์ต่อปอนด์ (ขึ้น = ดอลลาร์อ่อน) · อีกสามตัว = สกุลนั้นต่อดอลลาร์ (ขึ้น = ดอลลาร์แข็ง)
sha = T.sha; q252 = np.sqrt(T.YEAR)
def code(): return sha((sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")) + T.code()).encode())
def names(d): return [os.path.join(d, "fix.csv")] + [os.path.join(d, f"s_XUDL{k}.csv") for k in FX]
def freeze_line(d): return "FX1-FREEZE sha256 " + sha((code() + "".join(sha(open(f, "rb").read()) for f in names(d))).encode())


def series(f): return {datetime.strptime(a, "%d %b %Y"): float(b) for a, b in list(csv.reader(open(f, encoding="utf-8")))[1:] if b.strip()}
def load(d):
    g, *x = [series(f) for f in names(d)]; k = sorted(set(g).intersection(*x)); end = min(max(g), *(max(v) for v in x)); lost = [t for t in g if t not in set(k) and t <= end]
    assert len(lost) <= 20 and all(v[t] > 0 for v in [g] + x for t in k), f"วันของทองที่ไม่มีค่าเงิน {len(lost)} วัน หรือราคาไม่เป็นบวก"; return np.array([t.year for t in k]), np.log([g[t] for t in k]), sum(s * np.log([v[t] for t in k]) for s, v in zip(FX.values(), x)) / len(FX), len(lost), k


def signs(c, i): return np.stack([np.sign(c[..., i] - c[..., i - L]) for L in T.LOOK], -1)
def level(r): return np.concatenate([np.zeros(r.shape[:-1] + (1,)), np.cumsum(r, -1)], -1)


def parts(g, d, vol):
    """ณ วันตัดสิน i: D = แนวโน้มดอลลาร์กลับเครื่องหมาย (บวก = ดอลลาร์อ่อน = คาดว่าทองขึ้น) · G = เครื่องหมายแนวโน้มทองสามหน้าต่าง · y = ผลตอบแทนทองจาก i+1 ถึง i+2 หารความผันผวน"""
    n = g.shape[-1]; i = T.days(n); return -signs(level(d), i).mean(-1), signs(level(g), i), g[..., i + 1] / vol[i - T.V]


def clear(G, *v):
    """หักค่าเฉลี่ยและผลเชิงเส้นของแนวโน้มทองสามหน้าต่างออกจากแต่ละตัวใน v"""
    Z = np.concatenate([np.ones(G.shape[:-1] + (1,)), G], -1); V = np.stack(v, -1); Zt = np.swapaxes(Z, -1, -2); b = np.linalg.solve(Zt @ Z, Zt @ V); return b, np.moveaxis(V - Z @ b, -1, 0)


def stat(D, G, y):
    _b, (d, e) = clear(G, D, y); q = d * e; n = np.sqrt((q ** 2).sum(-1)); assert (n > 0).all() and np.isfinite(q).all(), "ไม่มีส่วนของดอลลาร์ที่ต่างจากแนวโน้มทอง หรือมี nan"; return q.sum(-1) / n


def flips(g, B, n): return g.integers(0, 2, (B, n)) * 2. - 1
def null(rg, rd, g, n):
    """สลับเครื่องหมายของทองและดอลลาร์วันเดียวกันพร้อมกัน (หลังหักค่าเฉลี่ย) แล้วคำนวณสัญญาณทั้งสองใหม่ · คงความสัมพันธ์วันเดียวกัน ขนาดรายวัน และแนวโน้มเฉลี่ยของทั้งสอง"""
    mg, md = rg.mean(), rd.mean(); a, b = rg - mg, rd - md; vol = T.vols(a); out = []
    for k in range(0, n, 50): f = flips(g, min(50, n - k), len(a)); out.append(stat(*parts(a * f + mg, b * f + md, vol)))
    return np.concatenate(out)


def observed(rg, rd): return float(stat(*parts(rg, rd, T.vols(rg - rg.mean()))))


def inject(a, mg, d, vol, rho):
    """ผลตอบแทนทองของวันที่ถือ += rho × ความผันผวน × (ส่วนของแนวโน้มดอลลาร์ที่ไม่อยู่ในแนวโน้มทอง ปรับเป็นขนาด 1) · แนวโน้มทองคิดจากราคาที่มีผลนั้นแล้ว"""
    r = a + mg; D, G, y = parts(r, d, vol); b, (u, _e) = clear(G, D, y); b = b[..., 0].mean(0); s = np.sqrt((u ** 2).mean()); c = level(r); i0 = T.days(r.shape[1])
    for j, i in enumerate(i0): x = (D[:, j] - b[0] - signs(c, np.array([i]))[:, 0] @ b[1:]) / s; r[:, i + 1] += rho * vol[i - T.V] * x; c[:, i + 2] = c[:, i + 1] + r[:, i + 1]
    return r


def pair(g, n):
    """โลกจำลอง: ทองกับดอลลาร์เคลื่อนสวนกันในวันเดียวกัน (corr ราว −0.4) ความผันผวนเกาะกลุ่ม หางหนา · วันถัดไปทำนายไม่ได้"""
    a = T.garch(g, n) - 2e-4; b = (-.4 * a / a.std() + np.sqrt(1 - .16) * (lambda v: (v - 2e-4) / v.std())(T.garch(g, n))) * .005; return a + 2e-4, b


def world(path, seed, W):
    """p0 = ไม่มีอะไรให้ทำนาย · p1 = ทองมีแนวโน้มของตัวเอง OWN ต่อปี แต่ดอลลาร์ไม่บอกอะไรเพิ่ม (ต้องไม่พบ)"""
    p0, p1 = [], []
    for w in range(W): g = np.random.default_rng([seed, w]); a, b = pair(g, 9500); m = a.mean(); p0.append(T.pval(null(a, b, g, 200), observed(a, b))); a2 = T.inject((a - m)[None], m, OWN / q252)[0][0]; p1.append(T.pval(null(a2, b, g, 200), observed(a2, b)))
    np.savez(path, p0=p0, p1=p1, code=code(), seed=seed); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[fx1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    ok = True
    for k, name in (("p0", "ไม่มีอะไรให้ทำนาย"), ("p1", f"ทองมีแนวโน้มของตัวเอง {OWN} ต่อปี ดอลลาร์ไม่มีผล")): p = np.concatenate([z[k] for z in Z]); n = len(p); fa = (p <= ALPHA).mean(); top = ALPHA + 2 * np.sqrt(ALPHA * (1 - ALPHA) / n); ok &= n >= MINW and fa <= top; print(f"{name}: พบ {fa:.4f} จาก {n} โลก (เพดาน {top:.4f}) · p เฉลี่ย {p.mean():.3f}")
    print(f"[fx1] {'PASS' if ok else 'FAIL'}"); return 0 if ok else 1


def power(d):
    """ข้อมูลจริงที่สลับเครื่องหมายแล้วเท่านั้น · ไม่พิมพ์ t ของข้อมูลจริง"""
    yr, lg, ld, lost, k = load(d); rg, rd = np.diff(lg), np.diff(ld); mg, md = rg.mean(), rd.mean(); a, b = rg - mg, rd - md; vol = T.vols(a); g = np.random.default_rng(SEED); M = null(rg, rd, g, 4000); cut = np.quantile(M, 1 - ALPHA); hit = {}
    print(f"[SIM {k[0]:%Y-%m-%d} ถึง {k[-1]:%Y-%m-%d}] {len(rg)} ผลตอบแทน · วันของทองที่ไม่มีค่าเงิน {lost} · corr วันเดียวกันของทองกับดอลลาร์ {np.corrcoef(rg, rd)[0, 1]:+.2f} · เกณฑ์ t {cut:.2f} · ค่าเฉลี่ยใต้ null {M.mean():+.2f}")
    for s in SR:
        h = []
        for _ in range(NPOW // 200): f = flips(g, 200, len(a)); x = b * f + md; h.append((stat(*parts(inject(a * f, mg, x, vol, s / q252), x, vol)) > cut).mean())
        hit[s] = np.mean(h); print(f"ส่วนเพิ่มจากดอลลาร์ {s:.1f} ต่อปี: พบ {hit[s]:.3f}", flush=True)
    se = np.sqrt(.05 * .95 / NPOW); ok = hit[GATE] >= .8 and hit[0.] <= .05 + 2 * se; print(freeze_line(d) if ok else f"หยุด ไม่ test: ความไวที่ {GATE} ไม่ถึง 80% หรือแถวไม่ใส่สัญญาณเกิน {.05 + 2 * se:.3f}"); return 0 if ok else 1


def test(d):
    yr, lg, ld, _l, _k = load(d); rg, rd = np.diff(lg), np.diff(ld); t = observed(rg, rd); p = T.pval(null(rg, rd, np.random.default_rng(SEED), 20000), t); print(f"t = {t:+.3f} · p = {p:.4f} (ด้านเดียว: ดอลลาร์อ่อน → ทองขึ้น · สลับ 20,000 ครั้ง) · {'พบ' if p <= ALPHA else 'ไม่พบ'}")
    vol = T.vols(rg - rg.mean()); D, G, y = parts(rg, rd, vol); i = T.days(len(rg)); h = rg[i + 1]; Y = yr[i + 2]; S = G.mean(-1); print("บรรยายเท่านั้น (ไม่ใช้ตัดสิน):"); print(f"corr ของแนวโน้มดอลลาร์กลับเครื่องหมายกับแนวโน้มทอง {np.corrcoef(D, S)[0, 1]:+.2f} · t ไม่หักแนวโน้มทอง {T.stat(D, y):+.2f} · t ไม่หารความผันผวน {stat(D, G, h):+.2f}"); c = level(rd)
    for j, L in enumerate(T.LOOK): print(f"หน้าต่าง {L} วัน t {stat(-signs(c, i)[:, j], G, y):+.2f}")
    for a in range(1980, 2020, 5):
        k = (Y >= a) & (Y < a + 5)
        if k.sum() > 250: print(f"{a}–{min(a + 4, 2016)}: {k.sum()} วัน t {stat(D[k], G[k], y[k]):+.2f}")
    for n, w in (("ดิบ", np.ones(len(h))), ("หารความผันผวน", 1 / vol[i - T.V])):
        for nm, z in (("ตามดอลลาร์", D), ("ตามแนวโน้มทอง", S), ("เฉลี่ยสองตัว", (D + S) / 2), ("ถือ long", np.ones(len(h)))): e = z * w; turn = np.abs(np.diff(np.r_[0., e])); print(f"กำไรต่อความเสี่ยงต่อปี [{n}] {nm}: " + " · ".join(f"ต้นทุน {k * 100:.2f}% = {(e * h - k * turn).mean() / (e * h - k * turn).std() * q252:+.3f}" for k in (0., .0003, .0010)))


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    g = np.random.default_rng(1); a, b = pair(g, 2500); vol = T.vols(a - a.mean()); D, G, y = parts(a, b, vol); i = T.days(2500); k = 700; cg, cd = level(a), level(b)
    ok("D = แนวโน้มดอลลาร์กลับเครื่องหมาย · G = แนวโน้มทองรายหน้าต่าง", np.isclose(D[k], -np.mean([np.sign(cd[i[k]] - cd[i[k] - L]) for L in T.LOOK])) and [np.sign(cg[i[k]] - cg[i[k] - L]) for L in T.LOOK] == list(G[k]))
    a2, b2 = a.copy(), b.copy(); a2[i[k]:] = .03; b2[i[k]:] = -.03; D2, G2, _ = parts(a2, b2, vol); ok("สัญญาณไม่ใช้ราคาหรือค่าเงินหลังวันตัดสิน", np.array_equal(D[:k + 1], D2[:k + 1]) and np.array_equal(G[:k + 1], G2[:k + 1]) and not np.array_equal(D, D2))
    Z = np.c_[np.ones(len(y)), G]; r = [v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0] for v in (D, y)]; q = r[0] * r[1]; ok("หักแนวโน้มทอง = OLS", np.isclose(stat(D, G, y), q.sum() / np.sqrt((q ** 2).sum()))); ok("บวกแนวโน้มทองเข้า D หรือ y แล้ว t ไม่เปลี่ยน", np.isclose(stat(D + G @ [.3, 1, -2], G, y + G @ [1, .5, 2] + 3), stat(D, G, y)))
    f = flips(g, 1, 2500)[0]; ok("สลับพร้อมกันคงความสัมพันธ์วันเดียวกัน", np.isclose(((a - a.mean()) * f * (b - b.mean()) * f).sum(), ((a - a.mean()) * (b - b.mean())).sum()) and -.55 < np.corrcoef(a, b)[0, 1] < -.25)
    ok("ทิศของสกุลเงิน: ปอนด์กลับด้าน", FX == {"USS": -1, "JYD": 1, "SFD": 1, "ERD": 1}); f = flips(g, 60, 2500); e, x = (a - a.mean()) * f, b * f; r0 = inject(e, 0., x, vol, 0.); r1 = inject(e, 0., x, vol, .15); t0, t1 = stat(*parts(r0, x, vol)), stat(*parts(r1, x, vol)); ok("ใส่ 0 = ไม่เปลี่ยน", np.allclose(r0, e)); ok(f"ใส่สัญญาณ 0.15 ต่อวัน t เพิ่ม {np.mean(t1 - t0):.1f}", np.mean(t1 - t0) > 4)
    w = T.inject(e.copy(), 0., 2 * OWN / q252)[0]; v = stat(*parts(w, x, vol)); z = T.stat(*(lambda P: (P[1].mean(-1), P[2]))(parts(w, x, vol))); ok(f"แนวโน้มของทองเองที่แรง (1.0 ต่อปี · t ของทองเอง {z.mean():+.2f}) ไม่ทำให้ดอลลาร์ถูกพบ (t เฉลี่ย {v.mean():+.2f})", z.mean() > 1.5 and abs(v.mean()) < 3 / np.sqrt(len(v)))
    print(f"[fx1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 3: world(f[0], int(f[1]), int(f[2])); return 0
    if m == "sum" and f: return total(f)
    if m == "power" and len(f) == 1: return power(f[0])
    if m == "test" and len(f) == 2:
        if freeze_line(f[0]) not in open(CARD, encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด FX1-FREEZE ของ code + ข้อมูลชุดนี้ใน card"); return 2
        try: out = open(f[1], "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f[0])
        finally: sys.stdout = keep; out.close()
        print(open(f[1], encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
