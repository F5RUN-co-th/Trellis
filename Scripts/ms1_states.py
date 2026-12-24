#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ms1_states — card MS-1: ทิศจนถึงสิ้นวันที่ตัวแปร OHLC บอก ขึ้นกับสภาพตลาดหลายวันไหม (SEARCH 2012–2020 · sim)
ต่างจาก nl1_pairs.py ข้อเดียว: คู่ = ตัวแปรรายชั่วโมง × สภาพตลาดที่รู้ก่อนเปิดวัน · หักผลเดี่ยวของตัวแปรทุกตัวและของสภาพตลาดนั้น · 17 × 4 × 3 ช่วง = 204 ช่อง · สถิติและ null = ของ DE-1
usage: ms1_states.py --selftest | world <out.npz> <seed> <worlds> <โลกที่ใส่สัญญาณ> | sum <npz…> | power <npz…> | test <npz…>   (test ต้องมีบรรทัด MS1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nl1_pairs as N1
import numpy as np
D = N1.D; CARD = "TRELLIS-010_card_MS1_market_state.md"; SEED = 20270210; MINW, MINI = 400, 160; RHO = .05; NEED = .5; LOOK = 20
BE = {"06–21": .049, "12–16": .048, "17–21": .088}                              # corr คุ้มทุนเมื่อเทรดทุกครั้ง (ขั้น 0 ของ card DE-1 §9)
ST = ["ผันผวน20", "แรงแนวโน้ม20", "ทิศแนวโน้ม20", "กรอบเมื่อวาน"]; WINS = [("06–21", slice(0, 16)), ("12–16", slice(6, 11)), ("17–21", slice(11, 16))]; K = len(D.OPEN); NF = len(D.NAMES)
CELLS = [(w, s, f) for w, _ in WINS for s in ST for f in D.NAMES]; sl = dict(WINS); where = CELLS.index
INJ = [("06–21", "ผันผวน20", "ret60"), ("06–21", "ทิศแนวโน้ม20", "posrange"), ("12–16", "แรงแนวโน้ม20", "posrange"), ("17–21", "กรอบเมื่อวาน", "clv")]      # สัญญาณที่ใส่ในโลกราคา
ONE = [("ตัวแปร", "posrange"), ("ตัวแปร", "ret60"), ("สภาพ", "ทิศแนวโน้ม20"), ("สภาพ", "ผันผวน20")]                                                            # ผลเดี่ยวล้วน ต้องไม่ถูกนับเป็นผลของคู่


def states(E, R):
    """คะแนนสภาพตลาดต่อวัน (วัน, 4) เทียบ 250 วันก่อนหน้า · ใช้เฉพาะตัวแปรของวันก่อนหน้า (pd_range, ret20d ของ DE-1) จึงรู้ก่อนเปิดวัน"""
    def day(n):
        v = E[..., D.ONAMES.index(n)]; m = np.isfinite(v); return np.where(m.any(1), np.where(m, v, 0).sum(1) / np.maximum(m.sum(1), 1), np.nan) * R
    a, r = day("pd_range"), day("ret20d"); g = np.full(len(a), np.nan)
    for i in range(LOOK - 1, len(a)):
        q = a[i - LOOK + 1:i + 1]; m = np.isfinite(q); g[i] = q[m].mean() if m.sum() >= LOOK // 2 else np.nan
    return np.stack([D.trail(v[:, None, None])[:, 0, 0] for v in (g, np.abs(r) / g, r / g, a / g)], 1)


def raw(Z, s): return np.where((Z != 0) & (s != 0)[:, None, None], Z * s[:, None, None], np.nan)


def rest(Q, W):
    """คะแนนคู่ที่เหลือหลังหักผลเชิงเส้นของ W (รวมค่าคงที่) ด้วย OLS ทุกวันในช่วงเดียวกัน · ใช้เฉพาะตัวแปร ไม่ใช้ผล y · ผลเดี่ยวเส้นตรงที่คงที่จึงรั่วเป็นศูนย์"""
    m = (Q != 0).any(2); x = np.concatenate([np.ones(W.shape[:2] + (1,)), W], 2)[m]; O = np.zeros_like(Q); O[m] = np.where(Q[m] != 0, Q[m] - x @ np.linalg.lstsq(x, Q[m], rcond=None)[0], 0); return O


def scores(X, E, R):
    """→ คะแนนเดี่ยว · สภาพตลาด · คะแนนคู่หลังหักผลเดี่ยว ต่อสภาพตลาด × ช่วง (อันดับใช้เฉพาะวันก่อนหน้า · สัมประสิทธิ์ที่หักใช้ทั้งช่วงข้อมูล จึงใช้ทดสอบเท่านั้น ไม่ใช่กติกาเทรด)"""
    Z, S = D.trail(X), states(E, R); A = {}
    for j, n in enumerate(ST):
        Q = D.trail(raw(Z, S[:, j])); W = np.concatenate([Z, np.broadcast_to(S[:, j][:, None, None], Z.shape[:2] + (1,))], 2)
        for w, c in WINS: A[w, n] = rest(Q[:, c], W[:, c])
    return Z, S, A


def parts(A, Y):
    """ผลรวมรายวัน x·y ต่อช่อง และรากของ Σx²·Σy² ในช่วงนั้น (เรียงตาม CELLS)"""
    T, N = [], []
    for w, c in WINS:
        y = Y[:, K:][:, c]
        for n in ST: z = A[w, n]; T.append(np.einsum("dsk,ds->dk", z, y)); N.append(np.sqrt((z ** 2).sum((0, 1)) * np.einsum("dsk,ds->k", (z != 0).astype(float), y ** 2)))
    T = np.concatenate(T, 1); assert np.isfinite(T).all() and ((T ** 2).sum(0) > 0).all(), "มีช่องที่ไม่มีความแปรปรวนหรือมี nan"; return T, np.concatenate(N)


def put(y, w, x, rho): v = y.copy(); u = v[:, K:]; u[:, sl[w]] = N1.inject(u[:, sl[w]], np.where(x != 0, x, np.nan), rho); return v
def code(): return D.sha((N1.code() + D.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n"))).encode())
def freeze_line(files): return "MS1-FREEZE sha256 " + D.sha((code() + D.freeze_line(files)).encode())
def outcome(P, R): y = (P[..., 0] - P[..., 1]) / R[:, None]; return np.where(np.isfinite(y), y, 0)
def prepare(files): X = D.load(files); return X, scores(X["X"], X["E"], X["R"])[2], outcome(X["P"], X["R"])
def detect(T, N, M): return (np.quantile(M, 1 - D.ALPHA) + D.Z80) * np.sqrt((T ** 2).sum(0)) / N
def column(A, c): w, s, f = c; return A[w, s][..., D.NAMES.index(f)]


def world(path, seed, W, I):
    """โลกราคาของ DE-1 (ผันผวนเกาะกลุ่ม) ไม่มีสัญญาณ W โลก · I โลกแรกใส่สัญญาณด้วย: own = ที่ corr ที่จับได้ของช่อง · be = ที่ corr RHO · leak = ผลเดี่ยวล้วน corr RHO ทั้งวัน"""
    import de1_price_world as PW
    p, t, own, be, leak = [], [], [], [], []
    for w in range(W):
        g = np.random.default_rng([seed, w]); X, E, P, R, _ = PW.world(g, 1, .02); y = outcome(P, R); Z, S, A = scores(X, E, R); T, N = parts(A, y); u = D.tstat(T); M = D.null(T, g, 1000); t.append(u); p.append(D.pval(M, u).min())
        if w >= I: continue
        det = detect(T, N, M); found = lambda v: (lambda U: D.pval(D.null(U, g, 500), D.tstat(U)).min() <= .05)(parts(A, v)[0]); live = Z[..., 0] != 0
        own.append([found(put(y, c[0], column(A, c), det[where(c)])) for c in INJ]); be.append([found(put(y, c[0], column(A, c), RHO)) for c in INJ])
        leak.append([found(put(y, "06–21", Z[..., D.NAMES.index(n)] if k == "ตัวแปร" else live * S[:, ST.index(n)][:, None], RHO)) for k, n in ONE])
    np.savez(path, p=p, t=t, own=np.reshape(own, (I, len(INJ))), be=np.reshape(be, (I, len(INJ))), leak=np.reshape(leak, (I, len(ONE))), code=code(), seed=seed); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]; se = lambda q, n: np.sqrt(q * (1 - q) / n)
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[ms1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    p, t, own, be, leak = (np.concatenate([z[c] for z in Z]) for c in ("p", "t", "own", "be", "leak")); n, k = len(p), max(len(own), 1); fa = np.mean(p <= .05); m = t.mean(0); i = int(np.abs(m).argmax()); ki = len(own); own, be, leak = own.mean(0), be.mean(0), leak.mean(0)
    print(f"ไม่มีสัญญาณ: พบ {fa:.3f} จาก {n} โลก (เพดาน {.05 + 2 * se(.05, n):.3f}) · sd ของ t {t.std(0).min():.2f}–{t.std(0).max():.2f} · t เฉลี่ยห่างศูนย์สุด {m[i]:+.2f} {CELLS[i]}")
    for c, a, b in zip(INJ, own, be): print(f"{' '.join(c)} ({ki} โลก): ที่ corr จับได้ของช่อง {a:.2f} (ต้อง ≥ {.8 - 2 * se(.8, k):.3f}) · corr {RHO} {b:.2f}")
    print(f"ผลเดี่ยวล้วน corr {RHO} (เพดาน {.1 + 2 * se(.1, k):.3f}): " + " · ".join(f"{q} {x:.2f}" for (_k, q), x in zip(ONE, leak)))
    bad = [e for e, c in ((f"โลกไม่ถึง {MINW}/{MINI}", n < MINW or ki < MINI), ("false alarm", fa > .05 + 2 * se(.05, n)), ("power ที่ corr จับได้ < 80%", (own < .8 - 2 * se(.8, k)).any()), ("ผลเดี่ยวรั่วเข้าคู่เกิน 10%", (leak > .1 + 2 * se(.1, k)).any())) if c]
    print("[ms1] " + ("PASS" if not bad else f"FAIL {bad}")); return 1 if bad else 0


def power(files):
    """บนข้อมูลจริง: corr ที่จับได้ทุกช่องเทียบจุดคุ้มทุนของช่วงนั้น (✓ = ปิดช่องนั้นได้ถ้าไม่พบ) · ไม่พิมพ์ t เครื่องหมาย หรือช่องที่เด่น · ไม่ถึง NEED ทุกช่วง = ไม่พิมพ์บรรทัด freeze"""
    _X, A, Y = prepare(files); T, N = parts(A, Y); M = D.null(T, np.random.default_rng(SEED)); det = detect(T, N, M); print(f"[SIM-SEARCH] เกณฑ์ max|t| {np.quantile(M, 1 - D.ALPHA):.2f} ({len(CELLS)} ช่อง)"); good = 0; L = len(ST) * NF
    for b, (w, _) in enumerate(WINS): q = det[b * L:(b + 1) * L]; k = q <= BE[w]; good += k.mean() >= NEED; print(f"{w}: corr ที่จับได้ 80% กลาง {np.median(q):.3f} · ช่วง {q.min():.3f}–{q.max():.3f} · ไวถึงจุดคุ้มทุน {BE[w]}: {int(k.sum())}/{L}"); print("  " + " ".join(f"{CELLS[b * L + i][1]}×{CELLS[b * L + i][2]}={q[i]:.3f}{'✓' if k[i] else ''}" for i in np.argsort(q)))
    print(freeze_line(files) if good else "ไม่มีช่วงใดที่ช่องไวถึงจุดคุ้มทุนครึ่งหนึ่ง = หยุด ไม่ test"); return 0 if good else 1


def test(files):
    X, A, Y = prepare(files); T, N = parts(A, Y); t = D.tstat(T); det = detect(T, N, D.null(T, np.random.default_rng(SEED))); p = D.pval(D.null(T, np.random.default_rng(SEED), 200000), t); print(f"max|t| = {np.abs(t).max():.2f} · p = {p.min():.5f} · {'พบความสัมพันธ์' if p.min() <= D.ALPHA else 'ไม่พบ'} (family {len(CELLS)} ช่อง · สลับ 200,000 ครั้ง)")
    for i in np.argsort(-np.abs(t)): y = [T[X["yr"] == q, i].sum() for q in np.unique(X["yr"])]; print(f"{CELLS[i][0]} {CELLS[i][1]}×{CELLS[i][2]} corr {T[:, i].sum() / N[i]:+.4f} (จับได้ {det[i]:.3f}{' ✓' if det[i] <= BE[CELLS[i][0]] else ''}) t {t[i]:+.2f} p_family {p[i]:.4f} · ปีที่เครื่องหมายตรง {sum(np.sign(q) == np.sign(t[i]) for q in y)}/{len(y)}")


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    g = np.random.default_rng(3); n = 320; X = g.normal(size=(n, len(D.DAY), NF)); E = g.normal(size=(n, K, len(D.ONAMES))); a, r = np.exp(.3 * g.normal(size=n)), g.normal(size=n); R = np.exp(.2 * g.normal(size=n)); E[..., D.ONAMES.index("pd_range")] = (a / R)[:, None]; E[..., D.ONAMES.index("ret20d")] = (r / R)[:, None]; X[5, 3, 2] = np.nan; E[200] = np.nan; E[9, :3] = np.nan
    Z, S, A = scores(X, E, R); X2, E2, R2 = X.copy(), E.copy(), R.copy(); X2[280:] = 9; E2[280:] *= 3; R2[280:] *= 2; _z, S2, A2 = scores(X2, E2, R2)
    F = lambda z, s: np.stack([D.trail(raw(z, s[:, j])) for j in range(4)]); a1, a2 = F(Z, S), F(_z, S2); ok("อันดับของตัวแปร สภาพ และคู่ ไม่เปลี่ยนเมื่ออนาคตเปลี่ยน", np.array_equal(S[:280], S2[:280]) and np.array_equal(Z[:280], _z[:280]) and np.array_equal(a1[:, :280], a2[:, :280]) and not np.array_equal(a1[:, 280:], a2[:, 280:]) and (a1[:, 240:280] != 0).mean() > .9)
    q = a.copy(); q[200] = np.nan; i = 300; m = lambda t: np.nanmean(q[t - 19:t + 1]); ok("สี่สภาพตลาดตรงนิยาม คำนวณตรงทีละวัน", np.allclose(S[i], [D.ndtri(((lambda h: (h[np.isfinite(h)] < f(i)).sum() + .5) (np.array([f(t) for t in range(i - 250, i)]))) / (np.isfinite([f(t) for t in range(i - 250, i)]).sum() + 1)) for f in (m, lambda t: abs(r[t]) / m(t) if t != 200 else np.nan, lambda t: r[t] / m(t) if t != 200 else np.nan, lambda t: q[t] / m(t))]))
    ok("วันที่ไม่มีตัวแปรของวันก่อนหน้า = ไม่มีคะแนน", (S[200] == 0)[1:].all() and (A["06–21", ST[1]][200] == 0).all() and (S[201] != 0).all() and (A["06–21", ST[1]][201] != 0).any())
    ok("204 ช่อง และช่วงตรงชั่วโมง", len(CELLS) == 204 == len(set(CELLS)) and [(D.DAY[c][0], D.DAY[c][-1]) for _, c in WINS] == [(6, 21), (12, 16), (17, 21)])
    c = sl["12–16"]; W = np.concatenate([np.ones(Z.shape[:2] + (1,)), Z, np.broadcast_to(S[:, 2][:, None, None], Z.shape[:2] + (1,))], 2)[:, c]; Q = D.trail(raw(Z, S[:, 2]))[:, c]; h = (Q != 0).any(2); G = np.linalg.solve(W[h].T @ W[h], W[h].T @ Q[h]); e = np.where(Q != 0, Q - W @ G, 0); ok("หักผลเดี่ยว = OLS ทั้งช่วงข้อมูล (รวมตัวสภาพตลาด)", np.abs(Q - e).max() > .05 and np.allclose(A["12–16", ST[2]], e))
    y = np.zeros((n, len(D.SLOTS))); y[:, K:] = 3 * Z[..., 5] - 2 * S[:, 2][:, None]; one = np.abs(parts(A, y)[0].sum(0) / parts(A, y)[1])[[where((w, ST[2], f)) for w, _ in WINS for f in D.NAMES]].max(); past = N1.rest(Q, W[..., 1:]); two = np.abs((past * y[:, K:][:, c][..., None]).sum((0, 1)) / np.sqrt((past ** 2).sum((0, 1)) * (y[:, K:][:, c] ** 2).sum())).max(); print(f"     ผลเดี่ยวล้วน: corr สูงสุด {one:.4f} · วิธี DRAFT 1 {two:.4f}"); ok("ผลเดี่ยวเส้นตรงที่คงที่ไม่เหลือในคู่ และน้อยกว่าวิธีเดิม", one < .005 and one < two)
    y = g.normal(size=(n, len(D.SLOTS))); T, _n = parts(A, y); k = where(INJ[2]); ok("ช่อง = ผลรวม คะแนน × y ของชั่วโมงในช่วง", np.allclose(T[:, k], (column(A, INJ[2]) * y[:, [D.SLOTS.index(h) for h in range(12, 17)]]).sum(1)))
    v = put(y, "12–16", column(A, INJ[2]), .3); h = [D.SLOTS.index(q) for q in range(12, 17)]; o = [q for q in range(len(D.SLOTS)) if q not in h]; ok("สัญญาณที่ใส่อยู่เฉพาะช่วงนั้นและช่องนั้นเด่นสุด", np.array_equal(v[:, o], y[:, o]) and not np.array_equal(v[:, h], y[:, h]) and int(np.abs(D.tstat(parts(A, v)[0])).argmax()) == k)
    print(f"[ms1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 4: world(f[0], int(f[1]), int(f[2]), int(f[3])); return 0
    if m == "sum" and f: return total(f)
    if m == "power" and f: return power(f)
    if m == "test" and f:
        if freeze_line(f) not in open(os.path.join(HERE, "..", "Plan", CARD), encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด MS1-FREEZE ของ code + npz ชุดนี้ใน card"); return 2
        try: out = open(os.path.join(os.path.dirname(os.path.abspath(f[0])), "ms1_test_result.txt"), "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f)
        finally: sys.stdout = keep; out.close()
        print(open(out.name, encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
