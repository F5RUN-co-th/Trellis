#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""nl1_pairs — card NL-1: ทิศจนถึงสิ้นวันขึ้นกับตัวแปรสองตัวพร้อมกัน หรือกับความสุดขั้วของตัวเดียว ไหม (SEARCH 2012–2020 · sim)
ข้อมูล = npz ของ de1_hourly_direction.py · ช่อง = ทุกคู่ของตัวแปรชุดเดียวกัน (06–21: 17 ตัว → 153 · 02–05: 11 ตัว → 66 · รวมคู่กับตัวเอง = |คะแนน|)
คะแนนของคู่ = อันดับของผลคูณเทียบ 250 วันก่อนหน้าที่ชั่วโมงเดียวกัน (ศูนย์กลางเป็นศูนย์ จึงไม่รับ drift) · สถิติและ null = ของ DE-1 (max |t| · สลับเครื่องหมายทั้งวัน)
usage: nl1_pairs.py --selftest | world <out.npz> <seed> <worlds> | sum <npz…> | power <npz…> | freeze <npz…> | test <npz…>   (test ต้องมีบรรทัด NL1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import de1_hourly_direction as D
import numpy as np
CARD = "TRELLIS-010_card_NL1_pairs.md"; SEED = 20261224; MINW = 160; RHO = (.03, .05, .08)
pairs = lambda names: [(i, j) for i in range(len(names)) for j in range(i, len(names))]
PX, PE = pairs(D.NAMES), pairs(D.ONAMES); CELLS = [("06–21", D.NAMES[i], D.NAMES[j]) for i, j in PX] + [("02–05", D.ONAMES[i], D.ONAMES[j]) for i, j in PE]
INJ = [("06–21", "clv", "vol30"), ("06–21", "ret60", "vol30"), ("06–21", "dist_pdh", "dist_pdh"), ("02–05", "ret5d", "open_ret")]      # สัญญาณที่ใส่ในโลกราคา
where = lambda q: next(i for i, c in enumerate(CELLS) if c[0] == q[0] and {c[1], c[2]} == {q[1], q[2]})


def cross(Z, P):
    """คะแนน (วัน, ชั่วโมง, ตัวแปร) → ผลคูณดิบ (คู่กับตัวเอง = |คะแนน|) · ไม่มีคะแนน = nan"""
    Z = np.where(Z != 0, Z, np.nan); return np.stack([np.abs(Z[..., i]) if i == j else Z[..., i] * Z[..., j] for i, j in P], -1)


def scores(X, E): a, b = cross(D.trail(X), PX), cross(D.trail(E), PE); return a, b, D.trail(a), D.trail(b)


def parts(A, B, Y):
    """ผลรวมรายวัน x·y ต่อช่อง และรากของ Σx²·Σy²"""
    k = len(D.OPEN); T, N = [], []
    for z, y in ((A, Y[:, k:]), (B, Y[:, :k])): T.append(np.einsum("dsk,ds->dk", z, y)); N.append(np.sqrt((z ** 2).sum((0, 1)) * np.einsum("dsk,ds->k", (z != 0).astype(float), y ** 2)))
    T = np.concatenate(T, 1); assert np.isfinite(T).all() and ((T ** 2).sum(0) > 0).all(), "มีช่องที่ไม่มีความแปรปรวนหรือมี nan"; return T, np.concatenate(N)


def inject(y, raw, rho):
    """ใส่สัญญาณเส้นตรงของผลคูณดิบ (หักค่าเฉลี่ย) ขนาด corr = rho ต่อเหตุการณ์"""
    m = np.isfinite(raw) & (y != 0); s = np.where(m, raw - raw[m].mean(), 0); return y + rho * np.sqrt((y[m] ** 2).mean() / (s[m] ** 2).mean()) * s


def code(): return D.sha((D.code_sha() + D.sha(open(__file__, "rb").read().replace(b"\r\n", b"\n"))).encode())


def freeze_line(files): return "NL1-FREEZE sha256 " + D.sha((code() + D.freeze_line(files)).encode())


def prepare(files): X = D.load(files); y = (X["P"][..., 0] - X["P"][..., 1]) / X["R"][:, None]; return X, *scores(X["X"], X["E"])[2:], np.where(np.isfinite(y), y, 0)


def world(path, seed, W):
    """โลกราคาของ DE-1 (ความผันผวนเกาะกลุ่ม drift 0.02) ไม่มีสัญญาณ และใส่สัญญาณคู่ละ 1 ช่องที่ corr RHO · เก็บด้วยว่า DE-1 เห็นไหม"""
    import de1_price_world as PW
    p, t, hit, one = [], [], [], []; k = len(D.OPEN)
    for w in range(W):
        g = np.random.default_rng([seed, w]); X, E, P, R, _ = PW.world(g, 1, .02); y = (P[..., 0] - P[..., 1]) / R[:, None]; y = np.where(np.isfinite(y), y, 0); a, b, A, B = scores(X, E); Zx, Ze = D.trail(X), D.trail(E)
        T, _n = parts(A, B, y); u = D.tstat(T); t.append(u); p.append(D.pval(D.null(T, g, 1000), u).min())
        for q in INJ:
            c = where(q); raw, sl = (a[..., c], slice(k, None)) if c < len(PX) else (b[..., c - len(PX)], slice(0, k))
            for r in RHO: v = y.copy(); v[:, sl] = inject(y[:, sl], raw, r); U, _n = parts(A, B, v); V, _n = D.parts(Zx, Ze, v); hit.append(D.pval(D.null(U, g, 500), D.tstat(U)).min() <= .05); one.append(D.pval(D.null(V, g, 500), D.tstat(V)).min() <= .05)
    np.savez(path, p=p, t=t, hit=np.reshape(hit, (W, len(INJ), len(RHO))), one=np.reshape(one, (W, len(INJ), len(RHO))), code=code(), seed=seed); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]; se = lambda q, n: np.sqrt(q * (1 - q) / n)
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[nl1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    p, t, h, o = (np.concatenate([z[c] for z in Z]) for c in ("p", "t", "hit", "one")); n = len(p); fa = np.mean(p <= .05); h, o = h.mean(0), o.mean(0); m = t.mean(0); i = int(np.abs(m).argmax())
    print(f"ไม่มีสัญญาณ: พบ {fa:.3f} จาก {n} โลก · sd ของ t {t.std(0).min():.2f}–{t.std(0).max():.2f} · t เฉลี่ยห่างศูนย์สุด {m[i]:+.2f} {CELLS[i]}")
    for q, a, b in zip(INJ, h, o): print(f"{q[0]} {q[1]}×{q[2]}: " + " · ".join(f"corr {r} NL-1 {x:.2f} DE-1 {y:.2f}" for r, x, y in zip(RHO, a, b)))
    day = h[[c[0] == "06–21" for c in INJ], RHO.index(.05)]; bad = [e for e, c in ((f"โลกไม่ถึง {MINW}", n < MINW), ("false alarm", fa > .05 + 2 * se(.05, n)), ("power ที่ corr 0.05 ช่วง 06–21 < 80%", (day < .8 - 2 * se(.8, n)).any())) if c]
    print("[nl1] " + ("PASS" if not bad else f"FAIL {bad}")); return 1 if bad else 0


def power(files):
    """ขั้น 0 บนข้อมูลจริง: ไม่พิมพ์ t เครื่องหมาย หรือช่องที่เด่น"""
    X, A, B, Y = prepare(files); T, N = parts(A, B, Y); c = np.quantile(D.null(T, np.random.default_rng(SEED)), 1 - D.ALPHA); det = (c + D.Z80) * np.sqrt((T ** 2).sum(0)) / N; print(f"[SIM-SEARCH] เกณฑ์ max|t| {c:.2f} ({len(CELLS)} ช่อง)")
    for b, q in (("06–21", det[:len(PX)]), ("02–05", det[len(PX):])): print(f"{b}: corr ที่จับได้ 80% กลาง {np.median(q):.3f} · ช่วง {q.min():.3f}–{q.max():.3f}")


def test(files):
    X, A, B, Y = prepare(files); T, N = parts(A, B, Y); t = D.tstat(T); p = D.pval(D.null(T, np.random.default_rng(SEED)), t); print(f"max|t| = {np.abs(t).max():.2f} · p = {p.min():.4f} · {'พบความสัมพันธ์' if p.min() <= D.ALPHA else 'ไม่พบ'} (family {len(CELLS)} ช่อง)")
    for i in np.argsort(-np.abs(t)): y = [T[X["yr"] == q, i].sum() for q in np.unique(X["yr"])]; print(f"{CELLS[i][0]} {CELLS[i][1]}×{CELLS[i][2]} corr {T[:, i].sum() / N[i]:+.4f} t {t[i]:+.2f} p_family {p[i]:.3f} · ปีที่เครื่องหมายตรง {sum(np.sign(q) == np.sign(t[i]) for q in y)}/{len(y)}")


def quick(seed, rho):
    """โลกสุ่มเร็ว: ตัวแปรอิสระ y ซ้ำซ้อนในวันและมี drift · สัญญาณ = ผลคูณของตัวแปรที่ 3 กับ 7"""
    g = np.random.default_rng(seed); n = 500; X, E = g.normal(size=(n, len(D.DAY), len(D.USE))), g.normal(size=(n, len(D.OPEN), len(D.ONAMES))); y = .05 + np.sqrt(.5) * g.standard_t(4, size=(n, 1)) + np.sqrt(.5) * g.normal(size=(n, len(D.SLOTS))); a, b, A, B = scores(X, E); k = len(D.OPEN)
    if rho: y[:, k:] = inject(y[:, k:], a[..., PX.index((3, 7))], rho)
    T, N = parts(A, B, y); t = D.tstat(T); return D.pval(D.null(T, g, 500), t).min(), int(np.abs(t).argmax())


def selftest():
    from multiprocessing import Pool
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    g = np.random.default_rng(3); X, E = g.normal(size=(200, len(D.DAY), len(D.USE))), g.normal(size=(200, len(D.OPEN), len(D.ONAMES))); X[5, 3, 2] = np.nan; a, b, A, B = scores(X, E); X2, E2 = X.copy(), E.copy(); X2[150:], E2[150:] = 9, 9; q = scores(X2, E2); z = D.trail(X); i = PX.index((2, 4))
    ok("คะแนนของวันก่อนหน้าไม่เปลี่ยนเมื่ออนาคตเปลี่ยน", np.array_equal(A[:150], q[2][:150]) and np.array_equal(B[:150], q[3][:150])); ok("ผลคูณตรงกับที่คำนวณเอง", np.allclose(a[100, 5, i], z[100, 5, 2] * z[100, 5, 4]) and np.allclose(a[100, 5, PX.index((2, 2))], abs(z[100, 5, 2])) and len(CELLS) == 219 and [set(CELLS[where(c)][1:]) for c in INJ] == [set(c[1:]) for c in INJ])
    y = g.normal(size=(200, len(D.SLOTS))); T, N = parts(A, B, y); ok("ช่อง = ผลรวม คะแนน × y ของชั่วโมงในช่วงนั้น", np.allclose(T[:, i], (A[..., i] * y[:, 4:]).sum(1)) and np.allclose(T[:, len(PX) + 5], (B[..., 5] * y[:, :4]).sum(1)))
    with Pool(4) as pool: r = pool.starmap(quick, [(i, 0.) for i in range(200)] + [(900 + i, .1) for i in range(20)])
    fa = np.mean([v[0] <= .05 for v in r[:200]]); ok(f"ไม่มีสัญญาณ (มี drift): พบ {fa:.3f} (200 โลก)", fa <= .081); hit = [v[0] <= .05 and v[1] == PX.index((3, 7)) for v in r[200:]]; ok(f"สัญญาณผลคูณ corr 0.10: พบและชี้คู่ถูก {np.mean(hit):.2f} (20 โลก)", np.mean(hit) >= .8)
    print(f"[nl1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 3: world(f[0], int(f[1]), int(f[2])); return 0
    if m == "sum" and f: return total(f)
    if m == "power" and f: power(f); return 0
    if m == "freeze" and f: D.load(f); print(freeze_line(f)); return 0
    if m == "test" and f:
        if freeze_line(f) not in open(os.path.join(HERE, "..", "Plan", CARD), encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด NL1-FREEZE ของ code + npz ชุดนี้ใน card"); return 2
        try: out = open(os.path.join(os.path.dirname(os.path.abspath(f[0])), "nl1_test_result.txt"), "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f)
        finally: sys.stdout = keep; out.close()
        print(open(out.name, encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
