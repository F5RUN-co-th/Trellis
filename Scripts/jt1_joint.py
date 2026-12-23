#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""jt1_joint — card JT-1: ตัวแปรรายชั่วโมงหลายตัวรวมกันบอกทิศถึงสิ้นวันได้ไหม (SEARCH 2012–2020 · 06–21 · sim) · คะแนน เหตุการณ์ exit = de1_hourly_direction, nl1_pairs ไม่แก้
สองสถิติ zᵀS⁻¹z: เดี่ยว = 16 ตัวแปร · คู่ = 152 ผลคูณ (ไม่รวม |posrange|) หลังหักตัวแปรเดี่ยว 17 ตัว · ทั้งสองชุดหัก posrange ทุกรูปร่าง (`shape`) · z = ผลรวมคะแนน × y ทุกวัน · S = ผลรวมกำลังสองของผลรวมรายวัน · ตัดสินด้วย p ต่ำสุดที่ปรับแล้ว
usage: jt1_joint.py --selftest | world <out.npz> <seed> <worlds> | gate <world npz…> -- <s.npz…> | test <s.npz…>
gate = โลกจำลอง + รั่ว + ความไว พิมพ์บรรทัด freeze เมื่อผ่านครบ · สลับเครื่องหมายผลทั้งวันเสมอ ไม่คำนวณและไม่พิมพ์ผลจริง"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nl1_pairs as N1
import numpy as np
D = N1.D; CARD = "TRELLIS-010_card_JT1_joint.md"; SEED = 20270401; LEVEL, NEED, RHO, MINW, SIZE = .05, .8, .05, 400, 2000; PR = D.NAMES.index("posrange"); NAME = ("เดี่ยว", "คู่"); PAIR = [p for p in N1.PX if p != (PR, PR)]; EDGE = D.ndtri(np.arange(1, 20) / 20)


def code(): return D.sha((N1.code() + D.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n"))).encode())
def freeze_line(files): return "JT1-FREEZE sha256 " + D.sha((code() + D.freeze_line(files)).encode())


def ols(W, A): return W - A @ np.linalg.lstsq(A, W, rcond=None)[0]


def shape(x):
    """ฐานที่แทนผลของ posrange ได้ทุกรูปร่าง: 20 ช่วงเท่ากันของคะแนน (มีขอบที่ค่ากลาง) + เส้นตรง + กำลังสาม"""
    b = np.digitize(x, EDGE); return np.c_[np.eye(20)[b], x, x ** 3]


def scores(X, P, R):
    """→ y (วัน, ชั่วโมง) · live = มีครบทั้งคะแนนและผล · คะแนนหลังหักสองชุด (วัน, ชั่วโมง, 16 | 152) · การหักใช้คะแนนอย่างเดียว ไม่ใช้ y"""
    y = (P[..., 0] - P[..., 1]) / R[:, None]; y = np.where(np.isfinite(y), y, 0.); Z = D.trail(X); live = (Z != 0).any(2) & np.isfinite(X).all(2) & (y != 0); q = Z[live]; B = shape(q[:, PR]); a = ols(np.delete(q, PR, 1), B); b = ols(np.stack([abs(q[:, i]) if i == j else q[:, i] * q[:, j] for i, j in PAIR], 1), np.c_[np.delete(q, PR, 1), B])      # เหมือน N1.cross แต่คะแนนที่เป็น 0 พอดี (ค่ากลาง) ยังนับ
    def put(v): out = np.zeros(live.shape + (v.shape[1],)); out[live] = v; return out
    return y, live, Z, (put(a), put(b))


def day(W, y): return np.einsum("dsk,ds->dk", W, y)
def quad(c): z = c.sum(0); return z @ np.linalg.solve(c.T @ c, z)


def judge(c, g, B=20000):
    """→ สถิติสองตัว · p ของแต่ละตัว · p ต่ำสุดที่ปรับแล้ว · null = สลับเครื่องหมายทั้งวันชุดเดียวกันทั้งสองสถิติ (S ไม่เปลี่ยนเมื่อสลับ)"""
    H = [np.linalg.cholesky(np.linalg.inv(x.T @ x)) for x in c]; q = np.array([quad(x) for x in c]); N = []
    for _ in range(B // 1000): f = g.integers(0, 2, (1000, len(c[0]))) * 2. - 1; N.append(np.stack([((f @ x @ h) ** 2).sum(1) for x, h in zip(c, H)], 1))
    N = np.concatenate([q[None], *N]); s = np.sort(N, 0); p = np.stack([len(N) - np.searchsorted(s[:, i], N[:, i] - 1e-9 * abs(N[:, i])) for i in range(2)], 1) / len(N); m = p.min(1); return q, p[0], (m <= m[0]).mean(), m


def data(files): X = D.load(files); return X, scores(X["X"], X["P"][:, len(D.OPEN):], X["R"])


def world(path, seed, W):
    """โลกราคาของ DE-1 (ผันผวนเกาะกลุ่ม · drift 0.02 · ไม่มีสัญญาณ)"""
    import de1_price_world as PW
    out = []
    for w in range(W): X, _E, P, R, _ = PW.world(np.random.default_rng([seed, w]), 1, .02); y, _l, _Z, Q = scores(X, P[:, len(D.OPEN):], R); r = judge([day(q, y) for q in Q], np.random.default_rng([seed, w, 1]), 4000); out.append([*r[1], r[2]])
    np.savez(path, p=np.array(out), seed=seed, code=code()); print(f"{path}: {W} โลก", flush=True)


def total(files):
    """→ ข้อที่ไม่ผ่านของโลกจำลอง"""
    Z = [np.load(f) for f in files]
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): return ["npz โลกจำลองจาก code อื่น หรือ seed ซ้ำ"]
    p = np.concatenate([z["p"] for z in Z]); n = len(p); cap = LEVEL + 2 * np.sqrt(LEVEL * (1 - LEVEL) / n); f = (p <= LEVEL).mean(0); bad = verdict([], [], [f[2]], n)[0]; print(f"[jt1 โลกจำลอง] {n} โลก · พบ เดี่ยว {f[0]:.4f} · คู่ {f[1]:.4f} · ปรับแล้ว {f[2]:.4f} (เพดาน {cap:.4f})"); return bad


def verdict(power, leak, size, n, B=1000):
    """→ (ข้อที่ไม่ผ่าน, เพดานรั่ว) · ใช้ทั้ง gate และ selftest"""
    se = lambda m: 2 * np.sqrt(LEVEL * (1 - LEVEL) / m); cap = LEVEL + se(B) + .01; return [f"ความไว {x:.3f} < {NEED} ที่ corr {RHO}" for x in power if not x >= NEED] + [f"รั่ว {x:.3f} > {cap:.3f}" for x in leak if not x <= cap] + ([f"โลกจำลอง {n} < {MINW}"] if n < MINW else []) + [f"พบผิด {x:.4f} > {LEVEL + se(n):.4f}" for x in size if not x <= LEVEL + se(n)], cap


def white(W, live): V, U = np.linalg.eigh(W[live].T @ W[live] / live.sum()); return U / np.sqrt(np.maximum(V, 1e-9))


def gate(worlds, files, B=1000):
    """ใส่สัญญาณที่รู้ค่าในผลที่สลับเครื่องหมายทั้งวัน · corr r = corr รวมกับ y · กระจาย = ทิศสุ่มในคะแนนที่ทำให้ไม่สัมพันธ์กัน"""
    bad = total(worlds); X, (y, live, Z, Q) = data(files); g = np.random.default_rng(SEED + 1); n = len(y); c = [day(q, y) for q in Q]; s0 = np.sqrt((y[live] ** 2).mean()); T = np.sort(np.concatenate([np.stack([((f @ x @ np.linalg.cholesky(np.linalg.inv(x.T @ x))) ** 2).sum(1) for x in c], 1) for f in (g.integers(0, 2, (1000, n)) * 2. - 1 for _ in range(20))]), 0); F = g.integers(0, 2, (20000, n)) * 2. - 1; pv = lambda q: np.stack([1 - np.searchsorted(T[:, i], q[..., i]) / len(T) for i in range(2)], -1); cut = np.quantile(pv(np.stack([((F @ x @ np.linalg.cholesky(np.linalg.inv(x.T @ x))) ** 2).sum(1) for x in c], 1)).min(1), LEVEL); W = [white(q, live) for q in Q]; print(f"{n} วัน · {live.sum()} เหตุการณ์ · เกณฑ์ปรับแล้ว p ≤ {cut:.4f}", flush=True)
    unit = lambda v: v / np.sqrt((v[live] ** 2).mean()); yr = X["yr"]; hr = np.array(D.DAY)
    def draw(k): q = g.normal(size=W[k].shape[1]); return Q[k] @ (W[k] @ (q / np.linalg.norm(q)))
    def rate(tag, make, r):
        a = np.array([[quad(s * x + day(q, v)) for x, q in zip(c, Q)] for s, v in ((g.integers(0, 2, (n, 1)) * 2. - 1, make() * r * s0) for _ in range(B))]); p = pv(a); f = (p <= LEVEL).mean(0); m = (p.min(1) <= cut).mean(); print(f"{tag} corr {r}: เดี่ยว {f[0]:.3f} · คู่ {f[1]:.3f} · ปรับแล้ว {m:.3f}", flush=True); return m
    x = Z[..., PR] * live; raw = np.nan_to_num(X["X"][..., PR]); raw = np.where(live, raw - raw[live].mean(), 0); mid = ((hr >= 12) & (hr <= 16))[None]; far = x * (abs(x) > 1.28)
    leak = [rate("รั่ว · posrange " + t, lambda v=v: unit(v), .06) for t, v in (("เส้นตรง", x), ("เครื่องหมาย", np.sign(x)), ("กำลังสาม", x ** 3), ("สุดขั้ว", far), ("ตัดปลาย", np.clip(x, -.5, .5)), ("ค่าดิบ", raw), ("ขนาดไม่ดูทิศ", np.where(live, abs(x) - abs(x[live]).mean(), 0)), ("12–16", x * mid), ("สุดขั้ว 12–16", far * mid), ("06–16", x * (hr <= 16)[None]), ("กลับทิศปี 2016", x * np.where(yr < 2016, 1, -1)[:, None]))]
    low = [rate(f"ไว · {NAME[k]}กระจาย", lambda k=k: draw(k), r) for r in (.03, .04, RHO) for k in (0, 1)][-2:]
    for k in [q for q in D.NAMES if q != "posrange"]: rate(f"รายงาน · {k} ตัวเดียว", lambda k=k: unit(Z[..., D.NAMES.index(k)] * live), RHO)
    for k in ("ret60", "ret240", "vol30"): rate(f"รายงาน · {k} เฉพาะ 12–16", lambda k=k: unit(Z[..., D.NAMES.index(k)] * live * mid), .06)
    for k in (0, 1):
        for r in (.03, .04, RHO):
            o = []
            for _ in range(200): v = draw(k); a = (g.integers(0, 2, (n, 1)) * 2. - 1) * c[k] + day(Q[k], v * r * s0); o.append(r * np.corrcoef(Q[k][live] @ np.linalg.solve(a.T @ a, a.sum(0)), v[live])[0, 1])
            print(f"รายงาน · {NAME[k]}กระจาย corr {r}: corr ที่เหลือเมื่อใช้น้ำหนักที่ประมาณได้กับข้อมูลใหม่ {np.mean(o):.4f} (10–90% {np.quantile(o, .1):.4f}–{np.quantile(o, .9):.4f})", flush=True)
    h = np.random.default_rng(SEED + 2); p0 = []
    for _ in range(SIZE): s = h.integers(0, 2, (n, 1)) * 2. - 1; q = judge([s * x for x in c], h, 2000); p0.append([*q[1], q[2]])
    p0 = np.array(p0); f0 = (p0 <= LEVEL).mean(0); print(f"พบผิดบนคะแนนจริง ({SIZE} ชุด): เดี่ยว {f0[0]:.4f} · คู่ {f0[1]:.4f} · ปรับแล้ว {f0[2]:.4f}", flush=True)
    bad = bad + verdict(low, leak, [f0[2]], SIZE, B)[0]; print("[jt1 gate] " + (f"FAIL {bad} = ไม่ test" if bad else "PASS\n" + freeze_line(files))); return 1 if bad else 0


def outside(c, yr):
    """รายงานอย่างเดียว: น้ำหนักจากปีอื่นทั้งหมด ใช้กับปีที่เว้น → t ของผลรวมรายวัน และจำนวนปีที่บวก"""
    v = np.zeros(len(c))
    for q in np.unique(yr): m = yr == q; o = c[~m]; v[m] = c[m] @ np.linalg.solve(o.T @ o, o.sum(0))
    return v.sum() / np.sqrt((v ** 2).sum()), sum(v[yr == q].sum() > 0 for q in np.unique(yr)), len(np.unique(yr))


def test(files):
    X, (y, live, _Z, Q) = data(files); c = [day(q, y) for q in Q]; q, p, adj, _m = judge(c, np.random.default_rng(SEED), 200000); print(f"[JT-1] {len(y)} วัน · {live.sum()} เหตุการณ์ · p ปรับแล้ว {adj:.5f} · {'พบความสัมพันธ์' if adj <= LEVEL else 'ไม่พบ'} ที่ {LEVEL} (สองสถิติ · สลับ 200,000 ครั้ง)")
    for i in (0, 1):
        t, k, n = outside(c[i], X["yr"]); o = np.argsort(-(c[i] @ np.linalg.solve(c[i].T @ c[i], c[i].sum(0)))); d = [quad(c[i][np.sort(o[m:])]) for m in (5, 20)]; print(f"{NAME[i]} ({c[i].shape[1]} คะแนน): สถิติ {q[i]:.1f} · p {p[i]:.5f} · รายงานอย่างเดียว: เว้นทีละปี t {t:+.2f} บวก {k}/{n} ปี · ตัด 5 / 20 วันที่หนุนมากสุด สถิติ {d[0]:.1f} / {d[1]:.1f}")
    return adj <= LEVEL


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    g = np.random.default_rng(4); n = 900; h = len(D.DAY); K = len(D.NAMES); X = g.normal(size=(n, h, K)); X[..., 1] += X[..., 0]; R = np.exp(.2 * g.normal(size=n)); X[300] = np.nan; X[301, 2] = np.nan
    def pay(s): e = s + g.normal(size=(n, h)) + g.normal(size=(n, 1)); P = np.stack([e, -e], 2) * R[:, None, None] / 2; P[~np.isfinite(X).all(2)] = np.nan; return P
    y, live, Z, Q = scores(X, pay(0), R); ok("แถวที่ไม่มีข้อมูลและก่อนครบประวัติไม่ถูกใช้", not live[300].any() and not live[301, 2] and live[301, 3] and not live[:D.WARM].any() and live[D.WARM + 1:300].all() and all((q[~live] == 0).all() for q in Q)); ok("จำนวนคะแนน 16 และ 152", [q.shape[2] for q in Q] == [K - 1, K * (K + 1) // 2 - 1])
    u = Z[live][:, PR]; F = np.c_[np.where(u >= 0, 1., -1.), u, u ** 3, np.ones(len(u))]; ok("ทั้งสองชุดไม่เหลือ posrange (เส้นตรง เครื่องหมาย กำลังสาม) และค่าคงที่ · คู่ไม่เหลือตัวแปรเดี่ยว", max(np.abs(q[live].T @ F).max() for q in Q) < 1e-6 * live.sum() and np.abs(Q[1][live].T @ Z[live]).max() < 1e-6 * live.sum()); ok("คำตัดสินของด่าน: ผ่าน และไม่ผ่านทีละข้อ (รวม nan)", verdict([np.float64(.9)], [np.float64(.05)], [np.float64(.05)], 400)[0] == [] and all(len(verdict(*a)[0]) == 1 for a in (([np.float64(.7)], [.05], [.05], 400), ([.9], [np.float64(.09)], [.05], 400), ([.9], [.05], [np.float64(.09)], 400), ([.9], [.05], [.05], 399), ([np.nan], [.05], [.05], 400)))); W = scores(X, pay(5 * np.nan_to_num(X[..., 0])), R)[3]; ok("คะแนนไม่ขึ้นกับผล", all(np.array_equal(a, b) for a, b in zip(Q, W)))
    c = [day(q, y) for q in Q]; s = g.integers(0, 2, (n, 1)) * 2. - 1; ok("S ไม่เปลี่ยนเมื่อสลับทั้งวัน · สถิติ = ผลรวมกำลังสองหลังทำให้เป็นอิสระ", all(np.allclose((s * x).T @ (s * x), x.T @ x) and np.isclose(quad(x), ((x.sum(0) @ np.linalg.cholesky(np.linalg.inv(x.T @ x))) ** 2).sum()) for x in c)); a, b = judge(c, np.random.default_rng(1), 2000), judge([x * 3 for x in c], np.random.default_rng(1), 2000); ok("p ไม่ขึ้นกับหน่วย · ปรับแล้วไม่น้อยกว่าตัวต่ำสุด และไม่เกินสองเท่า", np.array_equal(a[1], b[1]) and a[1].min() <= a[2] <= 2 * a[1].min() + 1e-9)
    ps = np.array([judge([x * f for x in c], np.random.default_rng(i), 1000)[2] for i, f in enumerate(g.integers(0, 2, (400, n, 1)) * 2. - 1)]); ok(f"ไม่มีสัญญาณ: พบ {(ps <= .05).mean():.3f} (400 ชุด · 0.028–0.072)", .028 <= (ps <= .05).mean() <= .072)
    q = Z * live[..., None]; L = lambda f: judge([day(v, scores(X, pay(f), R)[0]) for v in Q], np.random.default_rng(2), 2000); u = np.where(live, q[..., 2] - q[..., 5] + q[..., 9], 0); a = L(.15 * u); ok(f"สัญญาณเชิงเส้นกระจาย: เดี่ยวพบ คู่ไม่พบ (p {a[1][0]:.4f} / {a[1][1]:.4f})", a[1][0] < .01 < a[1][1] and a[2] <= .02); a = L(.3 * np.where(live, q[..., 2] * q[..., 5], 0)); ok(f"สัญญาณผลคูณ: คู่พบ เดี่ยวไม่พบ (p {a[1][0]:.4f} / {a[1][1]:.4f})", a[1][1] < .01 < a[1][0] and a[2] <= .02); v = q[..., PR]; A = [L(.3 * u) for u in (v, np.sign(v), v * (abs(v) > 1.28), abs(v) - 1)]; ok("posrange อย่างเดียวสี่รูปร่าง: ไม่พบ (p ปรับแล้ว " + " ".join(f"{a[2]:.3f}" for a in A) + ")", min(a[2] for a in A) > .01)
    yr = np.repeat(np.arange(9), 100); z = g.normal(size=(n, 3)); t0, t1 = outside(z, yr), outside(z + [.3, 0, 0], yr); ok(f"เว้นทีละปี: ไม่มีผล t {t0[0]:+.2f} · มีผล t {t1[0]:+.2f}", abs(t0[0]) < 3 < t1[0] and t1[1] >= 8 and t1[2] == 9)
    print(f"[jt1_joint] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 3: world(f[0], int(f[1]), int(f[2])); return 0
    if m == "gate" and "--" in f: i = f.index("--"); return gate(f[:i], f[i + 1:])
    if m == "test" and f:
        if freeze_line(f) not in open(os.path.join(HERE, "..", "Plan", CARD), encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด JT1-FREEZE ของ code + npz ชุดนี้ใน card"); return 2
        try: out = open(os.path.join(os.path.dirname(os.path.abspath(f[0])), "jt1_test_result.txt"), "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f)
        finally: sys.stdout = keep; out.close()
        print(open(out.name, encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
