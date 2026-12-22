#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""nl2_windows — card NL-2: คู่ของตัวแปร OHLC ทายทิศจนถึงสิ้นวันได้เฉพาะบางช่วงของวันไหม (SEARCH 2012–2020 · sim)
ต่างจาก nl1_pairs.py ข้อเดียว: แยก 06–11 / 12–16 / 17–21 และหักผลเชิงเส้นของตัวแปรเดี่ยวด้วยสัมประสิทธิ์ของช่วงนั้นเอง · 153 คู่ × 3 ช่วง = 459 ช่อง · คะแนน สถิติ และ null = ของ NL-1/DE-1
usage: nl2_windows.py --selftest | world <out.npz> <seed> <worlds> <โลกที่ใส่สัญญาณ> | sum <npz…> | power <npz…> | test <npz…>   (test ต้องมีบรรทัด NL2-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nl1_pairs as N1
import numpy as np
D = N1.D; CARD = "TRELLIS-010_card_NL2_windows.md"; SEED = 20261228; MINW, MINI = 400, 160; RHO = .05; BE = {"06–11": .039, "12–16": .048, "17–21": .088}; NEED = .5      # RHO = corr ที่ใส่ในโลกจำลอง · BE = corr คุ้มทุนเมื่อเทรดทุกครั้งของแต่ละช่วง (ขั้น 0 ของ card DE-1 §9) · NEED = สัดส่วนช่องที่ต้องไวถึง BE อย่างน้อยหนึ่งช่วง จึงใช้ budget
WINS = [(n, slice(a - D.DAY[0], z - D.DAY[0] + 1)) for n, a, z in D.BLOCKS[1:]]; K = len(D.OPEN); NP = len(N1.PX); CELLS = [(w, D.NAMES[i], D.NAMES[j]) for w, _ in WINS for i, j in N1.PX]
INJ = [("06–11", "clv", "vol30"), ("12–16", "ret60", "vol30"), ("12–16", "dist_pdh", "dist_pdh"), ("17–21", "clv", "vol30")]; ONE = [("12–16", "posrange"), ("12–16", "ret60"), ("06–11", "vol30"), ("17–21", "clv")]      # สัญญาณเฉพาะช่วงที่ใส่ในโลกราคา
where = lambda q: next(i for i, c in enumerate(CELLS) if c[0] == q[0] and {c[1], c[2]} == {q[1], q[2]}); sl = dict(WINS)


def scores(X):
    """คะแนนเดี่ยว · คะแนนคู่หลังหักตัวแปรเดี่ยว ต่อช่วง (สัมประสิทธิ์จากวันก่อนหน้าในช่วงเดียวกันเท่านั้น)"""
    Z = D.trail(X); Q = D.trail(N1.cross(Z, N1.PX)); return Z, [N1.rest(Q[:, s], Z[:, s]) for _, s in WINS]


def parts(A, Y):
    """ผลรวมรายวัน x·y ต่อช่อง และรากของ Σx²·Σy² ในช่วงนั้น"""
    T, N = [], []
    for z, (_, s) in zip(A, WINS): y = Y[:, K:][:, s]; T.append(np.einsum("dsk,ds->dk", z, y)); N.append(np.sqrt((z ** 2).sum((0, 1)) * np.einsum("dsk,ds->k", (z != 0).astype(float), y ** 2)))
    T = np.concatenate(T, 1); assert np.isfinite(T).all() and ((T ** 2).sum(0) > 0).all(), "มีช่องที่ไม่มีความแปรปรวนหรือมี nan"; return T, np.concatenate(N)


def put(y, w, x, rho): v = y.copy(); u = v[:, K:]; u[:, sl[w]] = N1.inject(u[:, sl[w]], np.where(x != 0, x, np.nan), rho); return v      # ใส่สัญญาณเฉพาะช่วง w
def code(): return D.sha((N1.code() + D.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n"))).encode())
def freeze_line(files): return "NL2-FREEZE sha256 " + D.sha((code() + D.freeze_line(files)).encode())
def prepare(files): X = D.load(files); y = (X["P"][..., 0] - X["P"][..., 1]) / X["R"][:, None]; return X, scores(X["X"])[1], np.where(np.isfinite(y), y, 0)
def detect(T, N, M): return (np.quantile(M, 1 - D.ALPHA) + D.Z80) * np.sqrt((T ** 2).sum(0)) / N


def world(path, seed, W, I):
    """โลกราคาของ DE-1 ไม่มีสัญญาณ W โลก · I โลกแรกใส่สัญญาณเฉพาะช่วงด้วย: own = ที่ corr ที่จับได้ของช่อง · be = ที่ corr RHO · leak = ตัวแปรเดี่ยวล้วน corr RHO"""
    import de1_price_world as PW
    p, t, own, be, leak = [], [], [], [], []
    for w in range(W):
        g = np.random.default_rng([seed, w]); X, _E, P, R, _ = PW.world(g, 1, .02); y = (P[..., 0] - P[..., 1]) / R[:, None]; y = np.where(np.isfinite(y), y, 0); Z, A = scores(X); T, N = parts(A, y); u = D.tstat(T); M = D.null(T, g, 1000); t.append(u); p.append(D.pval(M, u).min())
        if w >= I: continue
        det = detect(T, N, M); found = lambda v: (lambda U: D.pval(D.null(U, g, 500), D.tstat(U)).min() <= .05)(parts(A, v)[0]); x = lambda c: A[c // NP][..., c % NP]
        own.append([found(put(y, q[0], x(where(q)), det[where(q)])) for q in INJ]); be.append([found(put(y, q[0], x(where(q)), RHO)) for q in INJ]); leak.append([found(put(y, b, Z[:, sl[b], D.NAMES.index(n)], RHO)) for b, n in ONE])
    np.savez(path, p=p, t=t, own=np.reshape(own, (I, len(INJ))), be=np.reshape(be, (I, len(INJ))), leak=np.reshape(leak, (I, len(ONE))), code=code(), seed=seed); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]; se = lambda q, n: np.sqrt(q * (1 - q) / n)
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[nl2] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    p, t, own, be, leak = (np.concatenate([z[c] for z in Z]) for c in ("p", "t", "own", "be", "leak")); n, k = len(p), len(own); fa = np.mean(p <= .05); m = t.mean(0); i = int(np.abs(m).argmax()); own, be, leak = own.mean(0), be.mean(0), leak.mean(0)
    print(f"ไม่มีสัญญาณ: พบ {fa:.3f} จาก {n} โลก · sd ของ t {t.std(0).min():.2f}–{t.std(0).max():.2f} · t เฉลี่ยห่างศูนย์สุด {m[i]:+.2f} {CELLS[i]}")
    for q, a, b in zip(INJ, own, be): print(f"{q[0]} {q[1]}×{q[2]} ({k} โลก): ที่ corr จับได้ของช่อง {a:.2f} · corr {RHO} {b:.2f}")
    print(f"ตัวแปรเดี่ยวล้วน corr {RHO} เฉพาะช่วง: " + " · ".join(f"{w} {q} {x:.2f}" for (w, q), x in zip(ONE, leak)))
    bad = [e for e, c in ((f"โลกไม่ถึง {MINW}/{MINI}", n < MINW or k < MINI), ("false alarm", fa > .05 + 2 * se(.05, n)), ("power ที่ corr จับได้ < 80%", (own < .8 - 2 * se(.8, max(k, 1))).any()), ("ตัวแปรเดี่ยวรั่วเข้าคู่เกิน 10%", (leak > .1 + 2 * se(.1, max(k, 1))).any())) if c]
    print("[nl2] " + ("PASS" if not bad else f"FAIL {bad}")); return 1 if bad else 0


def power(files):
    """ขั้น 0 บนข้อมูลจริง: corr ที่จับได้ทุกช่องเทียบจุดคุ้มทุนของช่วงนั้น (✓ = ปิดช่องนั้นได้ถ้าไม่พบ) · ไม่พิมพ์ t เครื่องหมาย หรือช่องที่เด่น · ไม่ถึง NEED ทุกช่วง = ไม่พิมพ์บรรทัด freeze"""
    _X, A, Y = prepare(files); T, N = parts(A, Y); M = D.null(T, np.random.default_rng(SEED)); det = detect(T, N, M); print(f"[SIM-SEARCH] เกณฑ์ max|t| {np.quantile(M, 1 - D.ALPHA):.2f} ({len(CELLS)} ช่อง)"); good = 0
    for b, (w, _) in enumerate(WINS): q = det[b * NP:(b + 1) * NP]; k = q <= BE[w]; good += k.mean() >= NEED; print(f"{w}: corr ที่จับได้ 80% กลาง {np.median(q):.3f} · ช่วง {q.min():.3f}–{q.max():.3f} · ไวถึงจุดคุ้มทุน {BE[w]}: {int(k.sum())}/{NP}"); print("  " + " ".join(f"{CELLS[b * NP + i][1]}×{CELLS[b * NP + i][2]}={q[i]:.3f}{'✓' if k[i] else ''}" for i in np.argsort(q)))
    print(freeze_line(files) if good else "ไม่มีช่วงใดที่ช่องไวถึงจุดคุ้มทุนครึ่งหนึ่ง = หยุด ไม่ test"); return 0 if good else 1


def test(files):
    X, A, Y = prepare(files); T, N = parts(A, Y); t = D.tstat(T); det = detect(T, N, D.null(T, np.random.default_rng(SEED))); p = D.pval(D.null(T, np.random.default_rng(SEED), 200000), t); print(f"max|t| = {np.abs(t).max():.2f} · p = {p.min():.5f} · {'พบความสัมพันธ์' if p.min() <= D.ALPHA else 'ไม่พบ'} (family {len(CELLS)} ช่อง · สลับ 200,000 ครั้ง)")
    for i in np.argsort(-np.abs(t)): y = [T[X["yr"] == q, i].sum() for q in np.unique(X["yr"])]; print(f"{CELLS[i][0]} {CELLS[i][1]}×{CELLS[i][2]} corr {T[:, i].sum() / N[i]:+.4f} (จับได้ {det[i]:.3f}{' ✓' if det[i] <= BE[CELLS[i][0]] else ''}) t {t[i]:+.2f} p_family {p[i]:.4f} · ปีที่เครื่องหมายตรง {sum(np.sign(q) == np.sign(t[i]) for q in y)}/{len(y)}")


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    g = np.random.default_rng(3); X = g.normal(size=(300, len(D.DAY), len(D.USE))); X[5, 3, 2] = np.nan; Z, A = scores(X); X2 = X.copy(); X2[260:] = 9; A2 = scores(X2)[1]
    ok("คะแนนของวันก่อนหน้าไม่เปลี่ยนเมื่ออนาคตเปลี่ยน", all(np.array_equal(a[:260], b[:260]) and not np.array_equal(a[260:], b[260:]) and (a[220:260] != 0).mean() > .9 for a, b in zip(A, A2)))
    ok("459 ช่อง สามช่วงไม่ทับกันและครบ 06–21", len(CELLS) == 459 == len(set(CELLS)) and sorted(h for _, s in WINS for h in D.DAY[s]) == list(D.DAY))
    X3 = X.copy(); X3[:, sl["06–11"]] = g.normal(size=X3[:, sl["06–11"]].shape); A3 = scores(X3)[1]; ok("เปลี่ยนข้อมูลช่วง 06–11 ไม่กระทบคะแนนช่วงอื่น", np.array_equal(A[1], A3[1]) and np.array_equal(A[2], A3[2]) and not np.array_equal(A[0], A3[0]))
    j = 290; Q = D.trail(N1.cross(Z, N1.PX))[:, sl["12–16"]]; z = Z[:, sl["12–16"]]; W = np.c_[np.ones(j * 5), z[:j].reshape(-1, 17)]; m = (Q[:j] != 0).any(2).ravel(); v = Q[j, 1] - np.r_[1, z[j, 1]] @ np.linalg.lstsq(W[m], Q[:j].reshape(-1, NP)[m], rcond=None)[0]; ok("หักตัวแปรเดี่ยว = OLS จากวันก่อนหน้าในช่วงนั้น", np.abs(Q[j, 1] - v).max() > .05 and np.allclose(A[1][j, 1], v, atol=1e-3))
    y = g.normal(size=(300, len(D.SLOTS))); T, _n = parts(A, y); c = where(("12–16", "ret60", "vol30")); ok("ช่อง = ผลรวม คะแนน × y ของชั่วโมง 12–16", np.allclose(T[:, c], (A[1][..., c - NP] * y[:, [D.SLOTS.index(h) for h in range(12, 17)]]).sum(1)))
    v = put(y, "12–16", A[1][..., c - NP], .3); h = [D.SLOTS.index(q) for q in range(12, 17)]; o = [q for q in range(len(D.SLOTS)) if q not in h]; T2, N2 = parts(A, v); ok("สัญญาณที่ใส่อยู่เฉพาะช่วงนั้นและช่องนั้นเด่นสุด", np.array_equal(v[:, o], y[:, o]) and not np.array_equal(v[:, h], y[:, h]) and int(np.abs(D.tstat(T2)).argmax()) == c)
    print(f"[nl2] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 4: world(f[0], int(f[1]), int(f[2]), int(f[3])); return 0
    if m == "sum" and f: return total(f)
    if m == "power" and f: return power(f)
    if m == "test" and f:
        if freeze_line(f) not in open(os.path.join(HERE, "..", "Plan", CARD), encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด NL2-FREEZE ของ code + npz ชุดนี้ใน card"); return 2
        try: out = open(os.path.join(os.path.dirname(os.path.abspath(f[0])), "nl2_test_result.txt"), "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f)
        finally: sys.stdout = keep; out.close()
        print(open(out.name, encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
