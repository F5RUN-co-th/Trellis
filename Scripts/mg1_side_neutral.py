#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mg1_side_neutral — card MG-1: มีเงื่อนไขที่รู้ล่วงหน้าข้อใดทำให้ exit นี้กำไรหลังต้นทุนโดยไม่ต้องรู้ทิศไหม (SEARCH 2012–2020 · sim)
ข้อมูล = npz ของ de1_hourly_direction.py · ผล = เฉลี่ยสุทธิของสองฝั่ง/R · เงื่อนไข = คะแนนเทียบอดีตของตัวแปรอยู่ 20% บนสุดหรือล่างสุด (79 ช่อง × 2)
สถิติเดียว: max t ของผลรวมรายวันในเงื่อนไข (ด้านเดียว: กำไร > 0) · null = สลับเครื่องหมายทั้งวัน · โลกที่ไม่มีอะไรให้ทำนายมีค่าเฉลี่ยสุทธิติดลบเท่าต้นทุน จึงผ่านยากกว่า 5%
usage: mg1_side_neutral.py --selftest | world <seed> <worlds> | power <npz…> | freeze <npz…> | test <npz…>   (test ต้องมีบรรทัด MG1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import de1_hourly_direction as D
import numpy as np
CARD = "TRELLIS-010_card_MG1_side_neutral.md"; CUT = 0.841621; B = 4000; SEED = 20261225     # CUT = ขอบ 20% ของ normal
CELLS = [(b, n, s) for s in ("บน", "ล่าง") for b, n in D.CELLS]


def cells(X, E, F):
    """F (วัน, ชั่วโมง) = เฉลี่ยสุทธิสองฝั่ง/R (nan = ไม่มีเหตุการณ์) → ผลรวมรายวัน T และจำนวนเหตุการณ์ N ต่อ (ฝั่ง, ช่อง)"""
    k = len(D.OPEN); v = np.where(np.isfinite(F), F, 0); m = np.isfinite(F).astype(float); T, N = [], []
    for s in (1, -1):
        for Z, a, b in [(X, x - 2, z - 1) for _, x, z in D.BLOCKS] + [(E, 0, k)]:
            o = 0 if Z is E else k; w = (s * Z[:, a - o:b - o] > CUT).astype(float); T.append(np.einsum("dsk,ds->dk", w, v[:, a:b])); N.append(np.einsum("dsk,ds->dk", w, m[:, a:b]))
    return np.concatenate(T, 1), np.concatenate(N, 1)


def judge(T, rng, n=B):
    q = (T ** 2).sum(0); assert np.isfinite(T).all() and (q > 0).all(), "มีช่องที่ไม่มีเหตุการณ์หรือมี nan"; U = T / np.sqrt(q)
    M = np.concatenate([((rng.integers(0, 2, (min(500, n - i), len(T))) * 2. - 1) @ U).max(1) for i in range(0, n, 500)]); t = U.sum(0); return t, M, (1 + (M[:, None] >= t).sum(0)) / (n + 1)


def prepare(files): X = D.load(files); return X, D.trail(X["X"]), D.trail(X["E"]), X["P"].mean(2) / X["R"][:, None]


def code(): return D.sha((D.code_sha() + D.sha(open(__file__, "rb").read().replace(b"\r\n", b"\n"))).encode())


def freeze_line(files): return "MG1-FREEZE sha256 " + D.sha((code() + D.freeze_line(files)).encode())


def power(files):
    """ไม่พิมพ์ t หรือค่าเฉลี่ยรายช่อง · กำไรเฉลี่ยสุทธิต่อเหตุการณ์ที่จับได้ 80% ต่อช่วงเวลา (ค่ากลางของช่อง) เทียบกับต้นทุนโยนเหรียญรวม"""
    X, Zx, Ze, F = prepare(files); T, N = cells(Zx, Ze, F); _t, M, _p = judge(T, np.random.default_rng(SEED)); c = np.quantile(M, 1 - D.ALPHA); det = (c + D.Z80) * np.sqrt((T ** 2).sum(0)) / N.sum(0); print(f"[SIM-SEARCH] เกณฑ์ max t {c:.2f} ({len(CELLS)} ช่อง) · โยนเหรียญรวม {np.nanmean(F):+.4f} R")
    for b in [q[0] for q in D.BLOCKS] + ["02–05"]: i = [k for k, q in enumerate(CELLS) if q[0] == b]; print(f"{b}: กำไรสุทธิที่จับได้ {np.median(det[i]):.4f} R/เหตุการณ์ ({det[i].min():.4f}–{det[i].max():.4f}) · เหตุการณ์ต่อช่อง {int(np.median(N.sum(0)[i]))}")


def test(files):
    X, Zx, Ze, F = prepare(files); T, N = cells(Zx, Ze, F); t, M, p = judge(T, np.random.default_rng(SEED)); print(f"max t = {t.max():+.2f} · p = {p.min():.4f} · {'พบเงื่อนไขที่กำไรโดยไม่รู้ทิศ' if p.min() <= D.ALPHA else 'ไม่พบ'} · โยนเหรียญรวม {np.nanmean(F):+.4f} R")
    for i in np.argsort(-t): y = [T[X["yr"] == q, i].sum() for q in np.unique(X["yr"])]; print(f"{CELLS[i][0]:8s} {CELLS[i][1]:12s} {CELLS[i][2]:5s} n {int(N[:, i].sum()):6d} สุทธิ {T[:, i].sum() / N[:, i].sum():+.4f} R t {t[i]:+.2f} p_family {p[i]:.3f} · ปีบวก {sum(q > 0 for q in y)}/{len(y)}")


def quick(seed, edge):
    """โลกสุ่มเร็ว: ผลเฉลี่ยสองฝั่งเบ้ขวา ซ้ำซ้อนภายในวัน ความผันผวนขึ้นกับตัวแปรที่ 7 แต่ค่าเฉลี่ยไม่ขึ้น (สาเหตุที่ SO-1 ตก) · edge = ค่าเฉลี่ยที่เพิ่มเมื่อตัวแปรที่ 3 อยู่ 20% บนสุด"""
    g = np.random.default_rng(seed); n = 700; X = g.normal(size=(n, len(D.DAY), len(D.USE))); E = g.normal(size=(n, len(D.OPEN), len(D.ONAMES))); S = len(D.SLOTS); e = (g.exponential(size=(n, 1)) + g.exponential(size=(n, S)) - 2) / np.sqrt(2) * .3; Zx = D.trail(X); e[:, 4:] *= np.exp(.4 * X[..., 7]); F = e - .0185; F[:, 4:] += edge * (Zx[..., 3] > CUT)
    T, N = cells(Zx, D.trail(E), F); t, M, p = judge(T, g, 1000); return p.min(), int(t.argmax()), float(((np.quantile(M, .95) + D.Z80) * np.sqrt((T[:, 3] ** 2).sum()) / N[:, 3].sum()))


def selftest():
    from multiprocessing import Pool
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    g = np.random.default_rng(1); X, E, F = g.normal(size=(90, len(D.DAY), len(D.USE))), g.normal(size=(90, len(D.OPEN), len(D.ONAMES))), g.normal(size=(90, len(D.SLOTS))); F[3, 9] = np.nan; T, N = cells(X, E, F); i = CELLS.index(("12–16", D.NAMES[4], "ล่าง")); w = X[:, 6:11, 4] < -CUT; h = CELLS.index(("02–05", D.ONAMES[2], "บน")); u = E[..., 2] > CUT
    ok("ช่อง = ผลรวมของเหตุการณ์ที่เข้าเงื่อนไขเท่านั้น", np.allclose(T[:, i], (F[:, 10:15] * w).sum(1)) and N[:, i].sum() == w.sum() and np.allclose(T[:, h], np.nansum(F[:, :4] * u, 1)) and np.isfinite(T).all())
    with Pool(4) as pool:
        a = pool.starmap(quick, [(i, 0.) for i in range(400)]); fa = np.mean([q[0] <= .05 for q in a]); ok(f"ไม่มีอะไรให้ทำนาย (หลังต้นทุน · ความผันผวนทำนายได้): พบ {fa:.3f} (400 โลก)", fa <= .072)
        z = pool.starmap(quick, [(1000 + i, .0185) for i in range(300)]); fz = np.mean([q[0] <= .05 for q in z]); ok(f"ช่องที่กำไรเฉลี่ยเท่าศูนย์พอดี: พบ {fz:.3f} (300 โลก)", fz <= .075)
        det = float(np.mean([q[2] for q in a[:20]])); b = pool.starmap(quick, [(2000 + i, .0185 + det) for i in range(100)]); pw = np.mean([q[0] <= .05 for q in b]); ok(f"power ที่กำไรที่จับได้ ({det:.3f} R) ≥ 80%: {pw:.2f}", pw >= .7)
    big = quick(7, .0185 + 3 * det); ok("กำไรใหญ่: พบ และชี้ตัวแปรถูก", big[0] <= .05 and CELLS[big[1]][1] == D.NAMES[3] and CELLS[big[1]][2] == "บน"); print(f"[mg1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def world(seed, W):
    """ราคา M1 ที่ไม่มีอะไรให้ทำนาย + exit จริง (de1_price_world) → อัตราที่พบ ต้องไม่เกิน 5% + สอง se"""
    import de1_price_world as PW
    r = []
    for w in range(W): g = np.random.default_rng([seed, w]); X, E, P, R, _ = PW.world(g, 1, .02); T, N = cells(D.trail(X), D.trail(E), P.mean(2) / R[:, None]); t, M, p = judge(T, g, 1000); r.append((p.min(), t.max(), t.mean()))
    r = np.array(r); print(f"seed {seed}: พบ {np.mean(r[:, 0] <= .05):.3f} จาก {W} โลก · max t เฉลี่ย {r[:, 1].mean():+.2f} · t เฉลี่ยทุกช่อง {r[:, 2].mean():+.2f}")


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m = a[1] if len(a) > 1 else ""
    if m == "--selftest": return selftest()
    if m == "world" and len(a) == 4: world(int(a[2]), int(a[3])); return 0
    if m == "power" and len(a) > 2: power(a[2:]); return 0
    if m == "freeze" and len(a) > 2: D.load(a[2:]); print(freeze_line(a[2:])); return 0
    if m == "test" and len(a) > 2:
        if freeze_line(a[2:]) not in open(os.path.join(HERE, "..", "Plan", CARD), encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด MG1-FREEZE ของ code + npz ชุดนี้ใน card"); return 2
        try: out = open(os.path.join(os.path.dirname(os.path.abspath(a[2])), "mg1_test_result.txt"), "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(a[2:])
        finally: sys.stdout = keep; out.close()
        print(open(out.name, encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
