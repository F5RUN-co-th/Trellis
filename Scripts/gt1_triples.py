#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gt1_triples — card GT-1: ทิศจนถึงสิ้นวันขึ้นกับตัวแปรสามตัวพร้อมกันไหม (SEARCH 2012–2020 · 06–21 · sim) · คะแนนเดี่ยว/คู่ เหตุการณ์ exit = jt1_joint ไม่แก้
968 คะแนน: x_i·x_j·x_k 680 · |x_i|·x_j 272 (ทิศของตัวหนึ่งขึ้นกับขนาดของอีกตัว) · x·|x| 16 · หัก posrange ทุกรูปร่าง ตัวแปรเดี่ยว 16 และผลคูณคู่ 152 ก่อน
สถิติ = max |t| · t = ผลรวม (คะแนน × y) ทุกวัน / รากของผลรวมกำลังสองรายวัน · null = สลับเครื่องหมายผลทั้งวัน
usage: gt1_triples.py --selftest | world <out.npz> <seed> <worlds> | gate <world npz…> -- <s.npz…> | test <s.npz…>
gate สลับเครื่องหมายผลทั้งวันเสมอ ไม่คำนวณและไม่พิมพ์ผลจริง"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from itertools import combinations
import jt1_joint as J
import numpy as np
D = J.D; CARD = "TRELLIS-010_card_GT1_triples.md"; SEED = 20270501; LEVEL, NEED, SHARE, RHO, MINW = .05, .8, .9, .05, 400; PR = J.PR; F = len(D.NAMES)
CELL = [c for c in combinations(range(F), 3)] + [(i, j) for i in range(F) for j in range(F) if (i, j) != (PR, PR)]


def name(c): q = [D.NAMES[i] for i in c]; return "×".join(q) if len(c) == 3 else f"|{q[0]}|×{q[1]}"
KIND = np.array(["สามตัว" if len(c) == 3 else "ตัวเดียว" if c[0] == c[1] else "สองตัว" for c in CELL])
def out(r, se, z, v): return abs(r) + z * se < v      # ตัด corr ขนาด v ออก: 1.96 = รายช่อง · เกณฑ์ max |t| = พร้อมกันทุกช่อง
def code(): return D.sha((J.code() + D.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n"))).encode())
def freeze_line(files): return "GT1-FREEZE sha256 " + D.sha((code() + D.freeze_line(files)).encode())


def scores(X, P, R):
    """→ y ของเหตุการณ์ · แถววันของเหตุการณ์ · จำนวนวัน · คะแนนหลังหัก (เหตุการณ์, 968) ความแปรปรวน 1 · คะแนนเดี่ยว · ชั่วโมงของเหตุการณ์"""
    y, live, Z, _Q = J.scores(X, P, R); q = Z[live]; pair = np.stack([abs(q[:, i]) if i == j else q[:, i] * q[:, j] for i, j in J.PAIR], 1); U = np.stack([q[:, c[0]] * q[:, c[1]] * q[:, c[2]] if len(c) == 3 else abs(q[:, c[0]]) * q[:, c[1]] for c in CELL], 1)
    U = J.ols(U, np.c_[np.delete(q, PR, 1), J.shape(q[:, PR]), pair]); U /= np.sqrt((U ** 2).mean(0)); d, h = np.nonzero(live); return y[live], d, len(y), U, q, h


def day(U, v, d, n): first = np.r_[0, np.nonzero(np.diff(d))[0] + 1]; c = np.zeros((n, U.shape[1])); c[d[first]] = np.add.reduceat(U * v[:, None], first, 0); return c
def tee(c): return c.sum(0) / np.sqrt((c ** 2).sum(0))


def null(c, g, B):
    """max |t| เมื่อสลับเครื่องหมายทั้งวัน (ตัวหารไม่เปลี่ยน)"""
    w = c / np.sqrt((c ** 2).sum(0)); return np.concatenate([abs((g.integers(0, 2, (1000, len(c))) * 2. - 1) @ w).max(1) for _ in range(B // 1000)])


def judge(c, g, B): t = tee(c); m = null(c, g, B); return t, (1 + (m >= abs(t).max() - 1e-9).sum()) / (B + 1), np.quantile(m, 1 - LEVEL)


def world(path, seed, W):
    """โลกราคาของ DE-1 (ผันผวนเกาะกลุ่ม · drift 0.02 · ไม่มีสัญญาณ)"""
    import de1_price_world as PW
    p = []
    for w in range(W): X, _E, P, R, _ = PW.world(np.random.default_rng([seed, w]), 1, .02); y, d, n, U, _q, _h = scores(X, P[:, len(D.OPEN):], R); p.append(judge(day(U, y, d, n), np.random.default_rng([seed, w, 1]), 4000)[1])
    np.savez(path, p=np.array(p), seed=seed, code=code()); print(f"{path}: {W} โลก", flush=True)


def verdict(share, leak, size, n, B):
    """→ ข้อที่ไม่ผ่าน · ใช้ทั้ง gate และ selftest"""
    se = lambda m: 2 * np.sqrt(LEVEL * (1 - LEVEL) / m); cap = LEVEL + se(B) + .01
    return ([] if share >= SHARE else [f"ช่องที่ไวพอ {share:.3f} < {SHARE}"]) + [f"รั่ว {x:.3f} > {cap:.3f}" for x in leak if not x <= cap] + ([] if n >= MINW else [f"โลกจำลอง {n} < {MINW}"]) + ([] if size <= LEVEL + se(n) else [f"พบผิด {size:.4f} > {LEVEL + se(n):.4f}"])


def data(files): X = D.load(files); return X, scores(X["X"], X["P"][:, len(D.OPEN):], X["R"])


def gate(worlds, files, B=1000, C=2000):
    Z = [np.load(f) for f in worlds]
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[gt1 gate] FAIL npz โลกจำลองจาก code อื่น หรือ seed ซ้ำ"); return 1
    p = np.concatenate([z["p"] for z in Z]); size = (p <= LEVEL).mean(); X, (y, d, n, U, q, h) = data(files); g = np.random.default_rng(SEED + 1); y = y * (g.integers(0, 2, n) * 2. - 1)[d]; N = len(y); s0 = np.sqrt((y ** 2).mean()); c = day(U, y, d, n); m = null(c, g, 20000); cut = np.quantile(m, 1 - LEVEL)
    print(f"โลกจำลอง {len(p)} · พบผิด {size:.4f} · {n} วัน · {N} เหตุการณ์ · เกณฑ์ |t| {cut:.3f} · สลับชุดใหม่เกินเกณฑ์ {(null(c, g, 20000) > cut).mean():.4f}", flush=True)
    unit = lambda v: (v - v.mean()) / v.std(); x = q[:, PR]; hr = np.array(D.DAY)[h]; mid = (hr >= 12) & (hr <= 16); raw = X["X"][d, h, PR]; far = x * (abs(x) > 1.28); yr = X["yr"][d]; leak = []
    for t, v in (("เส้นตรง", x), ("เครื่องหมาย", np.sign(x)), ("กำลังสาม", x ** 3), ("สุดขั้ว", far), ("ตัดปลาย", np.clip(x, -.5, .5)), ("ค่าดิบ", raw), ("ขนาดไม่ดูทิศ", abs(x)), ("12–16", x * mid), ("สุดขั้ว 12–16", far * mid), ("06–16", x * (hr <= 16)), ("กลับทิศปี 2016", x * np.where(yr < 2016, 1, -1))):
        a = day(U, unit(v) * .06 * s0, d, n); leak.append(np.mean([abs(tee((g.integers(0, 2, (n, 1)) * 2. - 1) * c + a)).max() > cut for _ in range(B)])); print(f"รั่ว · posrange {t} corr 0.06: พบ {leak[-1]:.3f}", flush=True)
    rate = {r: np.zeros(len(CELL)) for r in (.02, .03, .04, RHO)}; first = np.r_[0, np.nonzero(np.diff(d))[0] + 1]; rows = d[first]
    for k in range(len(CELL)):
        a = np.zeros(n); a[rows] = np.add.reduceat(U[:, k] ** 2, first) * s0; b = (g.integers(0, 2, (C, n)) * 2. - 1) * c[:, k]
        for r in rate: w = b + r * a; rate[r][k] = (abs(w.sum(1)) / np.sqrt((w ** 2).sum(1)) > cut).mean()
    for r, v in rate.items(): print(f"ไว corr {r}: ช่องที่พบ ≥ {NEED} = {(v >= NEED).sum()}/{len(v)} · ค่ากลาง {np.median(v):.3f} · 10% ล่าง {np.quantile(v, .1):.3f}", flush=True)
    for i in np.argsort(rate[RHO]):
        if rate[RHO][i] < NEED: print(f"ไวไม่พอที่ {RHO}: {name(CELL[i])} {rate[RHO][i]:.3f}")
    bad = verdict((rate[RHO] >= NEED).mean(), leak, size, len(p), B); print("[gt1 gate] " + (f"FAIL {bad} = ไม่ test" if bad else "PASS\n" + freeze_line(files))); return 1 if bad else 0


def test(files):
    X, (y, d, n, U, _q, _h) = data(files); c = day(U, y, d, n); t, p, cut = judge(c, np.random.default_rng(SEED), 200000); s0 = np.sqrt((y ** 2).mean()); r = c.sum(0) / (len(y) * s0); se = np.sqrt((c ** 2).sum(0)) / (len(y) * s0); yr = X["yr"]
    print(f"[GT-1] {n} วัน · {len(y)} เหตุการณ์ · {len(CELL)} คะแนน · max |t| {abs(t).max():.3f} (เกณฑ์ {cut:.3f}) · p {p:.5f} · {'พบความสัมพันธ์' if p <= LEVEL else 'ไม่พบ'} ที่ {LEVEL} (สลับ 200,000 ครั้ง)")
    for i in np.argsort(-abs(t))[:10]: s = np.sign(t[i]); v = np.sort(s * c[:, i])[::-1]; print(f"[{KIND[i]}] {name(CELL[i])}: t {t[i]:+.2f} · corr {r[i]:+.4f} (se {se[i]:.4f}) · ปีที่ทิศเดียวกัน {sum(s * c[yr == a, i].sum() > 0 for a in np.unique(yr))}/{len(np.unique(yr))} · ตัด 5 / 20 วันที่หนุนมากสุด (ต่ำลงเสมอ ไม่มีค่าอ้างอิง) t {v[5:].sum() / np.sqrt((v[5:] ** 2).sum()):.2f} / {v[20:].sum() / np.sqrt((v[20:] ** 2).sum()):.2f}")
    for v in (.03, .04, .05): print(f"ตัด corr {v} ออกที่ 95% (ส่วนที่เหลือหลังหัก) รายช่อง / พร้อมกัน: " + " · ".join(f"{k} {out(r, se, 1.96, v)[KIND == k].sum()} / {out(r, se, cut, v)[KIND == k].sum()} จาก {(KIND == k).sum()}" for k in ("ตัวเดียว", "สองตัว", "สามตัว")))
    np.savez(os.path.join(os.path.dirname(os.path.abspath(files[0])), "gt1_cells.npz"), t=t, r=r, se=se, cut=cut, cell=[name(c) for c in CELL]); return p <= LEVEL


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    g = np.random.default_rng(4); n = 900; H = len(D.DAY); X = g.normal(size=(n, H, F)); X[..., 1] += X[..., 0]; R = np.exp(.2 * g.normal(size=n)); X[300] = np.nan; X[301, 2] = np.nan
    def pay(s): e = s + g.normal(size=(n, H)) + g.normal(size=(n, 1)); P = np.stack([e, -e], 2) * R[:, None, None] / 2; P[~np.isfinite(X).all(2)] = np.nan; return P
    y, d, m, U, q, h = scores(X, pay(0), R); ok("จำนวนคะแนน 968 = 680 + 272 + 16", len(CELL) == 968 == U.shape[1] and sum(len(c) == 3 for c in CELL) == 680 and sum(len(c) == 2 and c[0] == c[1] for c in CELL) == 16); ok("ไม่มีเหตุการณ์จากแถวที่ไม่มีข้อมูลหรือก่อนครบประวัติ", 300 not in d and not ((d == 301) & (h == 2)).any() and d.min() >= D.WARM and (np.diff(d) >= 0).all())
    x = q[:, PR]; G = np.c_[np.ones(len(x)), q, x ** 3, np.sign(x) + (x == 0), np.stack([q[:, i] * q[:, j] if i != j else abs(q[:, i]) for i, j in J.PAIR], 1)]; ok("ไม่เหลือค่าคงที่ ตัวแปรเดี่ยว posrange และผลคูณคู่", np.abs(U.T @ G).max() < 1e-6 * len(x)); ok("คะแนนไม่ขึ้นกับผล", np.array_equal(U, scores(X, pay(5 * np.nan_to_num(X[..., 0])), R)[3]))
    c = day(U, y, d, m); e = np.zeros_like(c); np.add.at(e, d, U * y[:, None]); ok("ผลรวมรายวันตรงกับการบวกทีละเหตุการณ์", np.allclose(c, e)); s = g.integers(0, 2, (n, 1)) * 2. - 1; ok("สลับทั้งวัน = คูณเครื่องหมายผลรวมรายวัน · t ไม่ขึ้นกับหน่วย", np.allclose(day(U, y * s[d, 0], d, m), s * c) and np.allclose(tee(3 * c), tee(c)))
    ps = np.array([judge(c * f, np.random.default_rng(i), 1000)[1] for i, f in enumerate(g.integers(0, 2, (400, n, 1)) * 2. - 1)]); ok(f"ไม่มีสัญญาณ: พบ {(ps <= .05).mean():.3f} (400 ชุด · 0.028–0.072)", .028 <= (ps <= .05).mean() <= .072)
    Z = J.scores(X, pay(0), R)[2]; L = lambda f: judge(day(U, scores(X, pay(f), R)[0], d, m), np.random.default_rng(2), 2000)
    for c3, f in (((2, 5, 9), Z[..., 2] * Z[..., 5] * Z[..., 9]), ((3, 7), abs(Z[..., 3]) * Z[..., 7]), ((6, 6), abs(Z[..., 6]) * Z[..., 6])): t, p, _c = L(.3 * f); ok(f"ใส่ {name(c3)}: พบที่ช่องนั้นเอง ทิศบวก (p {p:.4f})", p < .01 and CELL[int(np.argmax(t))] == c3)
    A = [L(.3 * f)[1] for f in (Z[..., 2], Z[..., 2] * Z[..., 5], Z[..., PR] ** 3, np.sign(Z[..., PR]))]; ok("ตัวแปรเดี่ยว ผลคูณคู่ และ posrange ล้วน: ไม่พบ (p " + " ".join(f"{a:.3f}" for a in A) + ")", min(A) > .01)
    t, p, _c = L(.15 * Z[..., 6] ** 3); ok(f"ผลโค้งของตัวเดี่ยวอื่น (กำลังสาม): พบ และผู้ชนะเป็นช่องตัวเดียว (p {p:.4f})", p < .01 and KIND[abs(t).argmax()] == "ตัวเดียว")
    a = np.zeros(m); w0 = np.r_[0, np.nonzero(np.diff(d))[0] + 1]; a[d[w0]] = np.add.reduceat(U[:, 9] ** 2, w0); s0 = np.sqrt((y ** 2).mean()); w = (g.integers(0, 2, (4000, m)) * 2. - 1) * c[:, 9] + .1 * s0 * a; e = [out(w.sum(1) / (len(y) * s0), np.sqrt((w ** 2).sum(1)) / (len(y) * s0), 1.96, v).mean() for v in (.1, .3)]; ok(f"สูตรตัดออก: ค่าจริงถูกตัด {e[0]:.3f} (≤ 0.06) · ค่าสามเท่าถูกตัด {e[1]:.3f}", e[0] <= .06 and e[1] > .95)
    ok("คำตัดสินของด่าน: ผ่าน และไม่ผ่านทีละข้อ (รวม nan)", verdict(.95, [.05], .05, 400, 1000) == [] and all(len(verdict(*a, 1000)) == 1 for a in ((.89, [.05], .05, 400), (.95, [.09], .05, 400), (.95, [.05], .09, 400), (.95, [.05], .05, 399), (np.nan, [.05], .05, 400), (.95, [np.nan], .05, 400), (.95, [.05], np.nan, 400))))
    print(f"[gt1_triples] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 3: world(f[0], int(f[1]), int(f[2])); return 0
    if m == "gate" and "--" in f: i = f.index("--"); return gate(f[:i], f[i + 1:])
    if m == "test" and f:
        if freeze_line(f) not in open(os.path.join(HERE, "..", "Plan", CARD), encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด GT1-FREEZE ของ code + npz ชุดนี้ใน card"); return 2
        try: out = open(os.path.join(os.path.dirname(os.path.abspath(f[0])), "gt1_test_result.txt"), "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f)
        finally: sys.stdout = keep; out.close()
        print(open(out.name, encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
