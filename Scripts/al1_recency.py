#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""al1_recency — card AL-1: ความสัมพันธ์ตัวแปร→ทิศที่เห็นใน H วันก่อนหน้า ยังใช้ได้ในวันนี้ไหม (SEARCH 2012–2020 · sim)
ข้อมูล = npz ของ de1_hourly_direction.py · T(วัน, ช่อง) = Σ คะแนน × y ของ DE-1 · กำไรเชิงสถิติของวัน d = Σ_ช่อง (Σ T ของ H วันก่อน / ราก Σ T²) × T(d) / ขนาดปกติของช่องจากอดีต
null = สลับเครื่องหมาย y ทั้งวัน แล้วคำนวณน้ำหนักจากอดีตใหม่ด้วยข้อมูลที่สลับ (รูปกำลังสอง s·K·s คำนวณตรง) · ตัดสินด้วย max |t| ของทุก H × ช่วงเวลา
usage: al1_recency.py --selftest | world <out.npz> <seed> <worlds> | sum <npz…> | power <npz…> | test <npz…>   (test ต้องมีบรรทัด AL1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import de1_hourly_direction as D
import numpy as np
CARD = "TRELLIS-010_card_AL1_recency.md"; SEED = 20261226; B = 4000
HS = (5, 20, 60, 120, 250, 0)                                                  # วันย้อนหลัง · 0 = อดีตทั้งหมด (ความสัมพันธ์คงที่)
BLK = [b[0] for b in D.BLOCKS] + ["02–05"]; CELLS = [(h, b) for h in HS for b in BLK]; WARM = 60
name = lambda c: f"{'อดีตทั้งหมด' if c[0] == 0 else str(c[0]) + ' วัน'}/{c[1]}"


def kernels(T):
    """ทีละช่องของ AL-1 → K (วัน, วัน): K[d, j] ≠ 0 เฉพาะ j < d ในหน้าต่าง · กำไรวัน d = s_d Σ_j K[d, j] s_j · ตัวหารทุกตัวไม่เปลี่ยนตามการสลับ"""
    n = len(T); Q = T ** 2; C = np.vstack([np.zeros(T.shape[1]), np.cumsum(Q, 0)]); act = np.vstack([np.zeros(T.shape[1]), np.cumsum(Q > 0, 0)]); d = np.arange(n)
    sd = np.sqrt(np.divide(C[:-1], act[:-1], out=np.zeros_like(Q), where=act[:-1] >= WARM)); Z = np.divide(T, sd, out=np.zeros_like(T), where=sd > 0)
    for h, b in CELLS:
        lo = np.zeros(n, int) if h == 0 else np.maximum(0, d - h); q = np.sqrt(C[d] - C[lo]); k = [i for i, c in enumerate(D.CELLS) if c[0] == b]; W = np.divide(Z, q, out=np.zeros_like(Z), where=q > 0)[:, k]
        yield W @ T[:, k].T * ((d[None] < d[:, None]) & (d[None] >= lo[:, None]))


def tval(G): return G.sum(0) / np.sqrt((G ** 2).sum(0))


def judge(T, g, n=B):
    """→ t ต่อช่อง · p ของ max |t| · กำไรรายวันจริง (ช่อง, วัน) · การสลับชุดเดียวกันใช้กับทุกช่อง"""
    S = (g.integers(0, 2, (len(T), n)) * 2 - 1).astype(np.float32); one = np.ones(len(T)); t, G, M = [], [], np.zeros(n)
    for k in kernels(T): G.append(k @ one); t.append(tval(G[-1])); M = np.maximum(M, np.abs(tval((S * (k.astype(np.float32) @ S)).astype(float))))
    t = np.array(t); return t, D.pval(M, t), np.array(G)


def code(): return D.sha((D.code_sha() + "".join(D.sha(open(os.path.join(HERE, f), "rb").read().replace(b"\r\n", b"\n")) for f in ("al1_recency.py", "de1_price_world.py"))).encode())


def freeze_line(files): return "AL1-FREEZE sha256 " + D.sha((code() + D.freeze_line(files)).encode())


def prepare(files): X, Zx, Ze, y = D.prepare(files); return X, D.parts(Zx, Ze, y)[0], Zx, Ze, y


LEN = (20, 60, 250, 0); RHO = (.05, .08); INJ = ["posrange", "ret60", "vol30"]        # ช่วงที่เครื่องหมายคงอยู่โดยเฉลี่ย (สุ่ม ไม่เป็นคาบ · 0 = คงที่ตลอด) · corr ที่ใส่ในตัวแปรละตัว ทุกชั่วโมง 06–21


def flips(g, n, L): return np.ones(n) if L == 0 else np.cumprod(np.where(g.random(n) < 1 / L, -1., 1.))


def inject(y, Zx, g, L, rho, feats):
    v = y.copy(); k = len(D.OPEN); sub = y[:, k:]
    for f in feats: z = Zx[..., D.NAMES.index(f)]; m = (sub != 0) & (z != 0); v[:, k:] += rho * np.sqrt((sub[m] ** 2).mean() / (z[m] ** 2).mean()) * z * m * flips(g, len(y), L)[:, None]
    return v


def world(path, seed, W):
    """โลกราคาของ DE-1 (ผันผวนเกาะกลุ่ม drift 0.02) · ไม่มีสัญญาณ และใส่ความสัมพันธ์ที่กลับเครื่องหมายแบบสุ่ม"""
    import de1_price_world as PW
    p, t, hit = [], [], []
    for w in range(W):
        g = np.random.default_rng([seed, w]); X, E, P, R, _ = PW.world(g, 1, .02); y = (P[..., 0] - P[..., 1]) / R[:, None]; y = np.where(np.isfinite(y), y, 0); Zx, Ze = D.trail(X), D.trail(E); a, b, *_ = judge(D.parts(Zx, Ze, y)[0], g, 1000); t.append(a); p.append(b)
        hit.append([[judge(D.parts(Zx, Ze, inject(y, Zx, g, L, r, INJ))[0], g, 500)[1].min() <= .05 for r in RHO] for L in LEN])
    np.savez(path, p=p, t=t, hit=hit, seed=seed, code=code()); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]; bad = []
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[al1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    p, t, h = (np.concatenate([z[c] for z in Z]) for c in ("p", "t", "hit")); n = len(p); fa = (p.min(1) <= .05).mean(); top = .05 + 2 * np.sqrt(.05 * .95 / n); m, s = t.mean(0), t.std(0)
    print(f"ไม่มีสัญญาณ: พบ {fa:.3f} จาก {n} โลก (เพดาน {top:.3f}) · t เฉลี่ยรายช่อง {m.min():+.2f} ถึง {m.max():+.2f} · sd {s.min():.2f}–{s.max():.2f}")
    for i, L in enumerate(LEN): print(f"ใส่ความสัมพันธ์ {len(INJ)} ตัวแปร " + ("คงที่ตลอด" if L == 0 else f"กลับเครื่องหมายเฉลี่ยทุก {L} วัน") + ": " + " · ".join(f"corr {r} พบ {q:.2f}" for r, q in zip(RHO, h.mean(0)[i])))
    if n < 300: bad.append("โลกไม่ถึง 300")
    if fa > top: bad.append("false alarm")
    print("[al1] " + ("PASS" if not bad else f"FAIL {bad}")); return 1 if bad else 0


def power(files):
    """ขั้น 0 บนข้อมูลจริง: ลบความสัมพันธ์จริงด้วยการสลับฝั่งทั้งวัน แล้วใส่ที่รู้ค่า · ไม่พิมพ์ t ของข้อมูลจริง"""
    X, T, Zx, Ze, y = prepare(files); g = np.random.default_rng(SEED + 1); N = 60; print(f"[SIM-SEARCH] วัน {len(y)} · {len(CELLS)} ช่อง · {N} โลกต่อแถว")
    for L in LEN: print(("คงที่ตลอด" if L == 0 else f"กลับเครื่องหมายเฉลี่ยทุก {L} วัน") + ": " + " · ".join(f"corr {r} พบ {np.mean([judge(D.parts(Zx, Ze, inject(y * (g.integers(0, 2, len(y)) * 2. - 1)[:, None], Zx, g, L, r, INJ))[0], g, 500)[1].min() <= .05 for _ in range(N)]):.2f}" for r in RHO))
    print(freeze_line(files))


def test(files):
    X, T, *_ = prepare(files); t, p, G = judge(T, np.random.default_rng(SEED), 20000); print(f"max|t| = {np.abs(t).max():.2f} · p = {p.min():.4f} · {'พบ' if p.min() <= .05 else 'ไม่พบ'} (family {len(CELLS)} ช่อง)")
    for i in np.argsort(-np.abs(t)):
        j = CELLS.index((0, CELLS[i][1])); r = G[i] - (G[i] @ G[j]) / (G[j] @ G[j]) * G[j] if CELLS[i][0] else G[i]; y = [G[i][X["yr"] == q].sum() for q in np.unique(X["yr"])]
        print(f"{name(CELLS[i])} t {t[i]:+.2f} p_family {p[i]:.3f} · ปีที่เครื่องหมายตรง {sum(np.sign(q) == np.sign(t[i]) for q in y)}/{len(y)}" + (f" · t หลังหักแบบอดีตทั้งหมด {r.sum() / np.sqrt((r ** 2).sum()):+.2f}" if CELLS[i][0] else ""))


def toy(seed, L=0, rho=0.):
    """โลกสุ่มเร็ว: ช่องสัมพันธ์กันในวัน หางหนา ความผันผวนต่างตามปี → (p ต่ำสุด, t)"""
    g = np.random.default_rng(seed); n, m = 700, len(D.CELLS); T = (np.sqrt(.4) * g.standard_t(4, size=(n, 1)) * np.sign(g.normal(size=(1, m))) + g.standard_t(4, size=(n, m))) * np.repeat([1, 2, 1, .5], 175)[:, None]
    if rho: T += rho * T.std(0) * flips(g, n, L)[:, None]
    t, p, *_ = judge(T, g, 500); return p.min(), t


def selftest():
    from multiprocessing import Pool
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    g = np.random.default_rng(2); T = g.normal(size=(300, len(D.CELLS))); T[:, 7] = 0; K = list(kernels(T)); s = g.integers(0, 2, 300) * 2. - 1; G = np.array([s * (k @ s) for k in K]); U = T * s[:, None]; worst = 0
    for c, (h, b) in enumerate(CELLS):
        for d in (100, 299):
            k = [i for i, q in enumerate(D.CELLS) if q[0] == b and i != 7]; w = U[(0 if h == 0 else max(0, d - h)):d][:, k]; sd = np.sqrt((U[:d][:, k] ** 2).mean(0)); worst = max(worst, abs(((w.sum(0) / np.sqrt((w ** 2).sum(0))) * U[d, k] / sd).sum() - G[c, d]))
    ok(f"กำไรรายวันหลังสลับ = คำนวณตรงทีละวันจากข้อมูลที่สลับ (ต่างสูงสุด {worst:.1e})", worst < 1e-9)
    V = T.copy(); V[200:] = 9.; ok("เปลี่ยนอนาคตแล้วกำไรของวันก่อนหน้าไม่เปลี่ยน", all(np.array_equal(k[:200], q[:200]) for k, q in zip(kernels(V), K)) and np.abs(G[:, :WARM]).sum() == 0 and (np.abs(G[:, WARM + 5:]).sum(1) > 0).all())
    one = judge(T, np.random.default_rng(1), 300)[0]; ok("t ของข้อมูลจริงตรงกับกรณีไม่สลับ", np.allclose(one, [tval(k @ np.ones(300)) for k in K]))
    with Pool(4) as pool: r = pool.starmap(toy, [(i,) for i in range(400)]); u = pool.starmap(toy, [(900 + i, 60, .4) for i in range(40)])
    fa = np.mean([q[0] <= .05 for q in r]); t = np.array([q[1] for q in r]); ok(f"ไม่มีสัญญาณ: พบ {fa:.3f} (400 โลก) · t เฉลี่ยห่างศูนย์สุด {np.abs(t.mean(0)).max():.2f}", fa <= .072); ok(f"เครื่องหมายกลับเฉลี่ยทุก 60 วัน: พบ {np.mean([q[0] <= .05 for q in u]):.2f} ชี้หน้าต่าง {[HS[i // len(BLK)] for i in np.bincount([int(np.argmax(q[1])) for q in u]).argsort()[::-1][:1]]}", np.mean([q[0] <= .05 for q in u]) >= .9)
    print(f"[al1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 3: world(f[0], int(f[1]), int(f[2])); return 0
    if m == "sum" and f: return total(f)
    if m == "power" and f: power(f); return 0
    if m == "test" and f:
        if freeze_line(f) not in open(os.path.join(HERE, "..", "Plan", CARD), encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด AL1-FREEZE ของ code + npz ชุดนี้ใน card"); return 2
        try: out = open(os.path.join(os.path.dirname(os.path.abspath(f[0])), "al1_test_result.txt"), "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f)
        finally: sys.stdout = keep; out.close()
        print(open(out.name, encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
