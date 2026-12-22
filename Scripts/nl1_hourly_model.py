#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""nl1_hourly_model — card NL-1: โมเดลต้นไม้ที่รวมตัวแปรหลายตัวทายทิศจนถึงสิ้นวัน ณ ทุกชั่วโมง ได้ดีกว่าเดาไหม (SEARCH 2012–2020 · sim)
ข้อมูล = npz ของ de1_hourly_direction.py (ไม่สร้างใหม่) · เรียนจากปีก่อนหน้าเท่านั้น ทายปีถัดไป 2014–2020 · ไม่ปรับ parameter
สถิติเดียว: t = Σ_วัน (Σ_ชั่วโมง คำทาย·y) / รากของผลรวมกำลังสอง · null = สลับเครื่องหมาย y ทั้งวันของปีที่ทาย (โมเดลรู้เฉพาะอดีต จึงไม่ต้องเรียนใหม่)
usage: nl1_hourly_model.py --selftest | test <npz…>   (ต้องมีบรรทัด NL1-FREEZE ใน card และยังไม่มีไฟล์ผล) | freeze <npz…>"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import de1_hourly_direction as D
import numpy as np
CARD = "TRELLIS-010_card_NL1_hourly_model.md"; FIRST = 2014; SEED = 20261224; B = 4000
PAR = dict(objective="regression", max_depth=4, num_leaves=31, learning_rate=.05, min_data_in_leaf=200, feature_fraction=.8, seed=0, deterministic=True, force_row_wise=True, num_threads=1, verbose=-1); ROUNDS = 200


def lgb():
    lib = os.path.join(os.path.dirname(os.path.dirname(HERE)), "pylib")       # .19: lightgbm แยกจาก python กลาง
    if os.path.isdir(lib) and lib not in sys.path: sys.path.append(lib)
    import lightgbm; return lightgbm


def table(X, E, P, R):
    """→ F (วัน, ชั่วโมง, 17 + 11 + ชั่วโมง) คะแนนเทียบอดีต ช่องที่ไม่มีค่า = nan · y = (long − short)/R · c = เฉลี่ยสองฝั่ง/R"""
    n, k = len(X), len(D.OPEN); F = np.full((n, len(D.SLOTS), len(D.USE) + len(D.ONAMES) + 1), np.nan); F[:, k:, :len(D.USE)] = np.where(np.isfinite(X), D.trail(X), np.nan); F[:, :k, len(D.USE):-1] = np.where(np.isfinite(E), D.trail(E), np.nan); F[:, :, -1] = D.SLOTS
    F[:D.WARM] = np.nan; return F, (P[..., 0] - P[..., 1]) / R[:, None], P.mean(2) / R[:, None]


def walk(F, y, c, yr):
    """→ คำทาย (หักค่าเฉลี่ยของ y ในช่วงเรียน) และต้นทุนโยนเหรียญของช่วงเรียน · ปีก่อน FIRST = nan"""
    L = lgb(); f = np.full(y.shape, np.nan); cost = np.full(y.shape, np.nan); ok = np.isfinite(y) & np.isfinite(F[..., :-1]).any(2)
    for q in [v for v in np.unique(yr) if v >= FIRST]:
        a, b = ok & (yr < q)[:, None], ok & (yr == q)[:, None]; m = L.train(PAR, L.Dataset(F[a], y[a]), ROUNDS); f[b] = m.predict(F[b], num_threads=1) - y[a].mean(); cost[b] = c[a].mean()
    return f, cost


def daily(f, y): z = np.where(np.isfinite(f), f * np.where(np.isfinite(y), y, 0), 0).sum(1); return z[np.isfinite(f).any(1)]


def judge(T, rng):
    """p ด้านเดียว: คำทายถูกทางมากกว่าเดา"""
    s = np.sqrt((T ** 2).sum()); M = np.concatenate([(rng.integers(0, 2, (500, len(T))) * 2. - 1) @ T / s for _ in range(B // 500)]); t = T.sum() / s; return t, (1 + (M >= t).sum()) / (B + 1)


def trades(f, cost, P, R):
    """กติกาอ่านผล: เข้าเมื่อกำไรที่คาด = ต้นทุนโยนเหรียญของช่วงเรียน + |คำทาย|/2 > 0 → ผลสุทธิหน่วย R ต่อเหตุการณ์ (nan = ไม่เข้า)"""
    s = np.where(f > 0, P[..., 0], P[..., 1]) / R[:, None]; return np.where(np.isfinite(f) & (cost + np.abs(f) / 2 > 0), s, np.nan)


def ci(w, rng):
    k = np.isfinite(w).any(1); s, n = np.nansum(w[k], 1), np.isfinite(w[k]).sum(1)
    if k.sum() < 30: return (np.nan, np.nan)
    i = rng.integers(0, len(s), (2000, len(s))); return tuple(np.percentile(s[i].sum(1) / n[i].sum(1), [2.5, 97.5]))


def code(): return D.sha((D.code_sha() + D.sha(open(__file__, "rb").read().replace(b"\r\n", b"\n"))).encode())


def freeze_line(files): return "NL1-FREEZE sha256 " + D.sha((code() + lgb().__version__ + D.freeze_line(files)).encode())


def test(files):
    X = D.load(files); g = np.random.default_rng(SEED); F, y, c = table(X["X"], X["E"], X["P"], X["R"]); f, cost = walk(F, y, c, X["yr"]); T = daily(f, y); t, p = judge(T, g); w = trades(f, cost, X["P"], X["R"]); n = int(np.isfinite(w).sum())
    print(f"วันที่ทาย {len(T)} · t = {t:+.2f} · p ด้านเดียว = {p:.4f} · {'ทายดีกว่าเดา' if p <= D.ALPHA else 'ไม่พบ'}"); k = np.isfinite(f); print(f"corr คำทายกับ y {np.corrcoef(f[k], y[k])[0, 1]:+.4f} · โยนเหรียญ {c[k].mean():+.4f} R")
    print(f"กติกาอ่านผล: เข้า {n} จาก {int(k.sum())} · " + (f"สุทธิ {np.nanmean(w):+.4f} R/ไม้ [{ci(w, g)[0]:+.4f}, {ci(w, g)[1]:+.4f}]" if n else "ไม่เข้าเลย"))
    for q in np.unique(X["yr"][X["yr"] >= FIRST]): i = X["yr"] == q; print(f"{q}: Σ คำทาย·y {np.nansum((f * y)[i]):+.2f} · เข้า {int(np.isfinite(w[i]).sum())} · สุทธิ {np.nanmean(w[i]) if np.isfinite(w[i]).any() else float('nan'):+.4f} R/ไม้")


def world(seed, rho):
    """โลกสุ่ม (selftest): y ขึ้นกับผลคูณของสองตัวแปรเท่านั้น (ทีละตัวไม่เห็น) ขนาด corr = rho"""
    g = np.random.default_rng(seed); yr = np.repeat(np.arange(2012, 2016), 160); n, S = len(yr), len(D.SLOTS); X = g.normal(size=(n, len(D.DAY), len(D.USE))); E = g.normal(size=(n, len(D.OPEN), len(D.ONAMES))); e = np.sqrt(.5) * g.standard_t(4, size=(n, 1)) + np.sqrt(.5) * g.normal(size=(n, S)); y = e / e.std(); y[:, len(D.OPEN):] += rho * X[..., 0] * X[..., 5]
    P = np.stack([y / 2, -y / 2], 2) - .02; F, y, c = table(X, E, P, np.ones(n)); f, cost = walk(F, y, c, yr); t, p = judge(daily(f, y), g); w = trades(f, cost, P, np.ones(n)); T, _N = D.parts(D.trail(X), D.trail(E), y); return p, t, D.pval(D.null(T, g, 500), D.tstat(T)).min(), np.nanmean(w) if np.isfinite(w).any() else np.nan


def selftest():
    from multiprocessing import Pool
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    g = np.random.default_rng(2); yr = np.repeat(np.arange(2012, 2016), 120); n = len(yr); X, E, P = g.normal(size=(n, len(D.DAY), len(D.USE))), g.normal(size=(n, len(D.OPEN), len(D.ONAMES))), g.normal(size=(n, len(D.SLOTS), 2)); go = lambda X, E, P: walk(*table(X, E, P, np.ones(n)), yr)[0]; f = go(X, E, P); P2 = P.copy(); P2[yr >= 2014] = 7; X2 = X.copy(); X2[yr == 2015] = 7; f2 = go(X2, E, P2)
    ok("คำทายของ 2014 ไม่ขึ้นกับผลของ 2014 เป็นต้นไป หรือตัวแปรของ 2015", np.allclose(f[yr == 2014], f2[yr == 2014]) and np.isfinite(f[yr == 2014]).any() and not np.isfinite(f[yr < 2014]).any())
    w = trades(np.array([[.1, -.1, .02]]), np.full((1, 3), -.03), np.array([[[5., -6], [5, -6], [5, -6]]]), np.ones(1)); ok("กติกาอ่านผล: ฝั่งถูก และไม่เข้าเมื่อกำไรที่คาดไม่พอต้นทุน", w[0, 0] == 5 and w[0, 1] == -6 and np.isnan(w[0, 2]))
    with Pool(4) as pool:
        a = pool.starmap(world, [(i, 0.) for i in range(120)]); fa = np.mean([q[0] <= .05 for q in a]); ok(f"false alarm ที่ 5%: {fa:.3f} (120 โลก)", fa <= .09)
        b = pool.starmap(world, [(500 + i, .15) for i in range(40)]); pw, one = np.mean([q[0] <= .05 for q in b]), np.mean([q[2] <= .05 for q in b]); ok(f"สัญญาณแบบผลคูณ corr 0.15: โมเดลพบ {pw:.2f} · ทดสอบทีละตัวพบ {one:.2f}", pw >= .8 and one < .3)
        ok(f"กำไรสุทธิของกติกา: ไม่มีสัญญาณ {np.nanmean([q[3] for q in a]):+.3f} · มีสัญญาณ {np.nanmean([q[3] for q in b]):+.3f} R/ไม้", np.nanmean([q[3] for q in a]) < 0 < np.nanmean([q[3] for q in b]))
    print(f"[nl1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    if a[1:] == ["--selftest"]: return selftest()
    if len(a) > 2 and a[1] == "freeze": D.load(a[2:]); print(freeze_line(a[2:])); return 0
    if len(a) > 2 and a[1] == "test":
        if freeze_line(a[2:]) not in open(os.path.join(HERE, "..", "Plan", CARD), encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด NL1-FREEZE ของ code + npz ชุดนี้ใน card"); return 2
        try: out = open(os.path.join(os.path.dirname(os.path.abspath(a[2])), "nl1_test_result.txt"), "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(a[2:])
        finally: sys.stdout = keep; out.close()
        print(open(out.name, encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
