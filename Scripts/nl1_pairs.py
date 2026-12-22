#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""nl1_pairs — card NL-1: ทิศจนถึงสิ้นวันขึ้นกับตัวแปรสองตัวพร้อมกัน หรือกับความสุดขั้วของตัวเดียว ไหม (SEARCH 2012–2020 · sim)
ข้อมูล = npz ของ de1_hourly_direction.py · ช่อง = ทุกคู่ของตัวแปรชุดเดียวกัน (06–21: 17 ตัว → 153 · 02–05: 11 ตัว → 66 · รวมคู่กับตัวเอง = |คะแนน|)
คะแนนของคู่ = อันดับของผลคูณเทียบ 250 วันก่อนหน้าที่ชั่วโมงเดียวกัน แล้วหักส่วนที่ตัวแปรเดี่ยวทุกตัวอธิบายได้ (สัมประสิทธิ์จากวันก่อนหน้าเท่านั้น) · สถิติและ null = ของ DE-1 (max |t| · สลับเครื่องหมายทั้งวัน)
usage: nl1_pairs.py --selftest | world <out.npz> <seed> <worlds> <โลกที่ใส่สัญญาณ> | sum <npz…> | power <npz…> | freeze <npz…> | test <npz…>   (test ต้องมีบรรทัด NL1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import de1_hourly_direction as D
import numpy as np
CARD = "TRELLIS-010_card_NL1_pairs.md"; SEED = 20261224; MINW, MINI = 400, 160; RHO = (.03, .05, .08); BE = (.02, .05)      # โลกขั้นต่ำ: ไม่มีสัญญาณ / ใส่สัญญาณ · BE = corr คุ้มทุน 10% / ทุกครั้ง
pairs = lambda names: [(i, j) for i in range(len(names)) for j in range(i, len(names))]
PX, PE = pairs(D.NAMES), pairs(D.ONAMES); CELLS = [("06–21", D.NAMES[i], D.NAMES[j]) for i, j in PX] + [("02–05", D.ONAMES[i], D.ONAMES[j]) for i, j in PE]
INJ = [("06–21", "clv", "vol30"), ("06–21", "ret60", "vol30"), ("06–21", "dist_pdh", "dist_pdh"), ("02–05", "ret5d", "open_ret")]; ONE = ["ret60", "vol30", "clv", "posrange", "dist_pdh"]      # สัญญาณที่ใส่ในโลกราคา
where = lambda q: next(i for i, c in enumerate(CELLS) if c[0] == q[0] and {c[1], c[2]} == {q[1], q[2]})


def cross(Z, P):
    """คะแนน (วัน, ชั่วโมง, ตัวแปร) → ผลคูณดิบ (คู่กับตัวเอง = |คะแนน|) · ไม่มีคะแนน = nan"""
    Z = np.where(Z != 0, Z, np.nan); return np.stack([np.abs(Z[..., i]) if i == j else Z[..., i] * Z[..., j] for i, j in P], -1)


def rest(Q, Z):
    """หักส่วนเชิงเส้นของตัวแปรเดี่ยว Z (และค่าคงที่) ออกจากคะแนนคู่ Q ด้วยสัมประสิทธิ์จากวันก่อนหน้าทั้งหมด · ประวัติ < WARM วันที่มีคะแนน = 0"""
    m = (Q != 0).any(2)[..., None]; W = np.concatenate([np.ones(Z.shape[:2] + (1,)), Z], 2) * m; G = np.cumsum(np.einsum("dsi,dsj->dij", W, W), 0); C = np.cumsum(np.einsum("dsi,dsk->dik", W, Q), 0); n = np.cumsum(m.any(1)[:, 0]); O = np.zeros_like(Q)
    for d in range(1, len(Q)):
        if n[d - 1] >= D.WARM: O[d] = np.where(Q[d] != 0, Q[d] - W[d] @ np.linalg.solve(G[d - 1] + 1e-6 * np.eye(W.shape[2]) * n[d - 1], C[d - 1]), 0)
    return O


def scores(X, E): Zx, Ze = D.trail(X), D.trail(E); a, b = cross(Zx, PX), cross(Ze, PE); return a, b, rest(D.trail(a), Zx), rest(D.trail(b), Ze)


def parts(A, B, Y):
    """ผลรวมรายวัน x·y ต่อช่อง และรากของ Σx²·Σy²"""
    k = len(D.OPEN); T, N = [], []
    for z, y in ((A, Y[:, k:]), (B, Y[:, :k])): T.append(np.einsum("dsk,ds->dk", z, y)); N.append(np.sqrt((z ** 2).sum((0, 1)) * np.einsum("dsk,ds->k", (z != 0).astype(float), y ** 2)))
    T = np.concatenate(T, 1); assert np.isfinite(T).all() and ((T ** 2).sum(0) > 0).all(), "มีช่องที่ไม่มีความแปรปรวนหรือมี nan"; return T, np.concatenate(N)


def inject(y, raw, rho):
    """ใส่สัญญาณเส้นตรงของผลคูณดิบ (หักค่าเฉลี่ย) ขนาด corr = rho ต่อเหตุการณ์"""
    m = np.isfinite(raw) & (y != 0); s = np.where(m, raw - raw[m].mean(), 0); return y + rho * np.sqrt((y[m] ** 2).mean() / (s[m] ** 2).mean()) * s


def code(): return D.sha((D.code_sha() + "".join(D.sha(open(os.path.join(HERE, f), "rb").read().replace(b"\r\n", b"\n")) for f in ("nl1_pairs.py", "de1_price_world.py"))).encode())


def freeze_line(files): return "NL1-FREEZE sha256 " + D.sha((code() + D.freeze_line(files)).encode())


def prepare(files): X = D.load(files); y = (X["P"][..., 0] - X["P"][..., 1]) / X["R"][:, None]; return X, *scores(X["X"], X["E"])[2:], np.where(np.isfinite(y), y, 0)


def world(path, seed, W, I):
    """โลกราคาของ DE-1 (ความผันผวนเกาะกลุ่ม drift 0.02) ไม่มีสัญญาณ W โลก · I โลกแรกใส่สัญญาณด้วย: own = ที่ corr ที่จับได้ของช่องนั้นเอง · hit = คู่ที่ corr RHO · leak = ตัวแปรเดี่ยวล้วน corr 0.05"""
    import de1_price_world as PW
    p, t, own, hit, leak = [], [], [], [], []; k = len(D.OPEN)
    for w in range(W):
        g = np.random.default_rng([seed, w]); X, E, P, R, _ = PW.world(g, 1, .02); y = (P[..., 0] - P[..., 1]) / R[:, None]; y = np.where(np.isfinite(y), y, 0); a, b, A, B = scores(X, E)
        T, N = parts(A, B, y); u = D.tstat(T); M = D.null(T, g, 1000); t.append(u); p.append(D.pval(M, u).min())
        if w >= I: continue
        det = (np.quantile(M, .95) + D.Z80) * np.sqrt((T ** 2).sum(0)) / N; Zx = D.trail(X); found = lambda v: (lambda U: D.pval(D.null(U, g, 500), D.tstat(U)).min() <= .05)(parts(A, B, v)[0]); q1, q2 = [], []
        for q in INJ:
            c = where(q); raw, z, sl = (a[..., c], A[..., c], slice(k, None)) if c < len(PX) else (b[..., c - len(PX)], B[..., c - len(PX)], slice(0, k)); f = lambda x, r: (lambda v: (v.__setitem__((slice(None), sl), inject(y[:, sl], x, r)), v)[1])(y.copy())
            q1.append(found(f(np.where(z != 0, z, np.nan), det[c]))); q2.append([found(f(raw, r)) for r in RHO])
        own.append(q1); hit.append(q2); q3 = []
        for n in ONE: v = y.copy(); z = Zx[..., D.NAMES.index(n)]; v[:, k:] = inject(y[:, k:], np.where(z != 0, z, np.nan), .05); q3.append(found(v))
        leak.append(q3)
    np.savez(path, p=p, t=t, own=np.reshape(own, (I, len(INJ))), hit=np.reshape(hit, (I, len(INJ), len(RHO))), leak=np.reshape(leak, (I, len(ONE))), code=code(), seed=seed); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]; se = lambda q, n: np.sqrt(q * (1 - q) / n); top = lambda n: .05 + 2 * se(.05, n)
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[nl1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    p, t, own, hit, leak = (np.concatenate([z[c] for z in Z]) for c in ("p", "t", "own", "hit", "leak")); n, k = len(p), len(own); fa = np.mean(p <= .05); m = t.mean(0); i = int(np.abs(m).argmax()); own, hit, leak = own.mean(0), hit.mean(0), leak.mean(0)
    print(f"ไม่มีสัญญาณ: พบ {fa:.3f} จาก {n} โลก · sd ของ t {t.std(0).min():.2f}–{t.std(0).max():.2f} · t เฉลี่ยห่างศูนย์สุด {m[i]:+.2f} {CELLS[i]}")
    for q, a, b in zip(INJ, own, hit): print(f"{q[0]} {q[1]}×{q[2]}: ที่ corr จับได้ของช่อง {a:.2f} · " + " · ".join(f"corr {r} {x:.2f}" for r, x in zip(RHO, b)))
    print(f"ตัวแปรเดี่ยวล้วน corr 0.05 ({k} โลก): " + " · ".join(f"{q} {x:.2f}" for q, x in zip(ONE, leak)))
    bad = [e for e, c in ((f"โลกไม่ถึง {MINW}/{MINI}", n < MINW or k < MINI), ("false alarm", fa > top(n)), ("power ที่ corr จับได้ < 80%", (own < .8 - 2 * se(.8, max(k, 1))).any()), ("ตัวแปรเดี่ยวรั่วเข้าคู่เกิน 10%", (leak > .1 + 2 * se(.1, max(k, 1))).any())) if c]
    print("[nl1] " + ("PASS" if not bad else f"FAIL {bad}")); return 1 if bad else 0


def power(files):
    """ขั้น 0 บนข้อมูลจริง: corr ที่จับได้ทุกช่อง · ไม่พิมพ์ t เครื่องหมาย หรือช่องที่เด่น"""
    X, A, B, Y = prepare(files); T, N = parts(A, B, Y); c = np.quantile(D.null(T, np.random.default_rng(SEED)), 1 - D.ALPHA); det = (c + D.Z80) * np.sqrt((T ** 2).sum(0)) / N; print(f"[SIM-SEARCH] เกณฑ์ max|t| {c:.2f} ({len(CELLS)} ช่อง)")
    for b in ("06–21", "02–05"):
        i = np.array([k for k, q in enumerate(CELLS) if q[0] == b]); q = det[i]; print(f"{b}: corr ที่จับได้ 80% กลาง {np.median(q):.3f} · ช่วง {q.min():.3f}–{q.max():.3f} · " + " · ".join(f"ช่องที่ไวถึง {e}: {int((q <= e).sum())}/{len(q)}" for e in BE)); print("  " + " ".join(f"{CELLS[k][1]}×{CELLS[k][2]}={det[k]:.3f}" for k in i[np.argsort(q)]))


def test(files):
    X, A, B, Y = prepare(files); T, N = parts(A, B, Y); t = D.tstat(T); p = D.pval(D.null(T, np.random.default_rng(SEED)), t); print(f"max|t| = {np.abs(t).max():.2f} · p = {p.min():.4f} · {'พบความสัมพันธ์' if p.min() <= D.ALPHA else 'ไม่พบ'} (family {len(CELLS)} ช่อง)")
    for i in np.argsort(-np.abs(t)): y = [T[X["yr"] == q, i].sum() for q in np.unique(X["yr"])]; print(f"{CELLS[i][0]} {CELLS[i][1]}×{CELLS[i][2]} corr {T[:, i].sum() / N[i]:+.4f} t {t[i]:+.2f} p_family {p[i]:.3f} · ปีที่เครื่องหมายตรง {sum(np.sign(q) == np.sign(t[i]) for q in y)}/{len(y)}")


def quick(seed, rho):
    """โลกสุ่มเร็ว: ตัวแปรอิสระ y ซ้ำซ้อนในวันและมี drift · สัญญาณ = ผลคูณของตัวแปรที่ 3 กับ 7"""
    g = np.random.default_rng(seed); n = 600; X, E = g.normal(size=(n, len(D.DAY), len(D.USE))), g.normal(size=(n, len(D.OPEN), len(D.ONAMES))); y = .05 + np.sqrt(.5) * g.standard_t(4, size=(n, 1)) + np.sqrt(.5) * g.normal(size=(n, len(D.SLOTS))); a, b, A, B = scores(X, E); k = len(D.OPEN)
    if rho: y[:, k:] = inject(y[:, k:], a[..., PX.index((3, 7))], rho)
    T, N = parts(A, B, y); t = D.tstat(T); return D.pval(D.null(T, g, 500), t).min(), int(np.abs(t).argmax())


def selftest():
    from multiprocessing import Pool
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    g = np.random.default_rng(3); X, E = g.normal(size=(280, len(D.DAY), len(D.USE))), g.normal(size=(280, len(D.OPEN), len(D.ONAMES))); X[5, 3, 2] = np.nan; a, b, A, B = scores(X, E); X2, E2 = X.copy(), E.copy(); X2[240:], E2[240:] = 9, 9; q = scores(X2, E2); z = D.trail(X); i = PX.index((2, 4))
    ok("คะแนนของวันก่อนหน้าไม่เปลี่ยนเมื่ออนาคตเปลี่ยน", np.array_equal(A[:240], q[2][:240]) and np.array_equal(B[:240], q[3][:240]) and min((A[200:240] != 0).mean(), (B[200:240] != 0).mean()) > .9 and not np.array_equal(A[240:], q[2][240:])); ok("ผลคูณตรงกับที่คำนวณเอง", np.allclose(a[100, 5, i], z[100, 5, 2] * z[100, 5, 4]) and np.allclose(a[100, 5, PX.index((2, 2))], abs(z[100, 5, 2])) and len(CELLS) == 219 and [set(CELLS[where(c)][1:]) for c in INJ] == [set(c[1:]) for c in INJ])
    for e, z1, raw, got, nm in (("06–21", z, a, A, D.NAMES), ("02–05", D.trail(E), b, B, D.ONAMES)):
        Q = D.trail(raw); j, h = 270, z1.shape[1]; W = np.c_[np.ones(j * h), z1[:j].reshape(-1, len(nm))]; m = (Q[:j] != 0).any(2).ravel(); v = Q[j, 1] - np.r_[1, z1[j, 1]] @ np.linalg.lstsq(W[m], Q[:j].reshape(-1, Q.shape[2])[m], rcond=None)[0]; ok(f"หักตัวแปรเดี่ยว {e} = OLS จากวันก่อนหน้า", np.abs(Q[j, 1] - v).max() > .05 and np.allclose(got[j, 1], v * (Q[j, 1] != 0), atol=1e-3))
    y = g.normal(size=(280, len(D.SLOTS))); T, N = parts(A, B, y); ok("ช่อง = ผลรวม คะแนน × y ของชั่วโมงในช่วงนั้น", np.allclose(T[:, i], (A[..., i] * y[:, 4:]).sum(1)) and np.allclose(T[:, len(PX) + 5], (B[..., 5] * y[:, :4]).sum(1)))
    with Pool(4) as pool: r = pool.starmap(quick, [(i, 0.) for i in range(200)] + [(900 + i, .1) for i in range(20)])
    fa = np.mean([v[0] <= .05 for v in r[:200]]); ok(f"ไม่มีสัญญาณ (มี drift): พบ {fa:.3f} (200 โลก)", fa <= .081); hit = [v[0] <= .05 and v[1] == PX.index((3, 7)) for v in r[200:]]; ok(f"สัญญาณผลคูณ corr 0.10: พบและชี้คู่ถูก {np.mean(hit):.2f} (20 โลก)", np.mean(hit) >= .8)
    print(f"[nl1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 4: world(f[0], int(f[1]), int(f[2]), int(f[3])); return 0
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
