#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""al1_recency — card AL-1: ความสัมพันธ์ตัวแปร→ทิศ เปลี่ยนตามเวลาแบบที่คงอยู่นานพอให้เห็นจากอดีตไหม (SEARCH 2012–2020 · sim)
ข้อมูล = npz ของ de1_hourly_direction.py · ต่อช่องของ DE-1: หักค่าคงที่และความสัมพันธ์คงที่ตลอดช่วง (OLS y ~ 1 + คะแนน) ออกก่อน → T(วัน) = Σ คะแนน × ส่วนเหลือ
สถิติ = ผลรวมของ T ใน H วันก่อน × T วันนี้ (หารขนาดปกติจากอดีต) แบบรวมช่องในช่วงเวลา และแบบรายช่อง · ด้านเดียว (บวก = คงอยู่) · null = สลับเครื่องหมายส่วนเหลือทั้งวัน แล้วหัก OLS ซ้ำเหมือนข้อมูลจริง
usage: al1_recency.py --selftest | world <out.npz> <seed> <worlds> | sum <npz…> | power <npz…> | test <npz…>   (test ต้องมีบรรทัด AL1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import de1_hourly_direction as D
import numpy as np
CARD = "TRELLIS-010_card_AL1_recency.md"; SEED = 20261226; WARM = 60; HS = (5, 20, 60, 120, 250)
BLK = [b[0] for b in D.BLOCKS] + ["02–05"]; NC = len(D.CELLS); POOL = [(h, b) for h in HS for b in BLK]; SINGLE = [(h, *c) for h in HS for c in D.CELLS]; LABEL = [f"{h} วัน/{b}/รวม" for h, b in POOL] + [f"{h} วัน/{b}/{f}" for h, b, f in SINGLE]
MEMBER = np.array([[c[0] == b for b in BLK] for c in D.CELLS], np.float32)


def daily(Zx, Ze, Y):
    """ต่อวัน × ช่อง: จำนวน Σx Σx² Σy Σxy ของเหตุการณ์ที่มีคะแนน"""
    k = len(D.OPEN); out = []
    for Z, a, b in [(Zx, x - D.DAY[0] + k, z - D.DAY[0] + k + 1) for _, x, z in D.BLOCKS] + [(Ze, 0, k)]:
        o = 0 if Z is Ze else k; z = Z[:, a - o:b - o]; m = (z != 0).astype(float); y = Y[:, a:b]; out.append([m.sum(1), z.sum(1), (z ** 2).sum(1), np.einsum("dsk,ds->dk", m, y), np.einsum("dsk,ds->dk", z, y)])
    return [np.concatenate([q[i] for q in out], 1) for i in range(5)]


def judge(Zx, Ze, Y, g, n, chunk=100):
    """→ p รวม · t ของทุกสถิติ (POOL แล้ว SINGLE) · p ของสองกลุ่ม · T หลังหัก · การสลับคอลัมน์แรก = ข้อมูลจริง"""
    N, X1, X2, Y0, T = daily(Zx, Ze, Y); A, B, C = N.sum(0), X1.sum(0), X2.sum(0); det = A * C - B * B; fit = lambda u, v: ((C * u - B * v) / det, (A * v - B * u) / det)
    a, b = fit(Y0.sum(0), T.sum(0)); E, T = Y0 - a * N - b * X1, T - a * X1 - b * X2; d = np.arange(len(T)); Q = np.vstack([np.zeros(NC), np.cumsum(T ** 2, 0)]); act = np.vstack([np.zeros(NC), np.cumsum(T != 0, 0)]); sd = np.sqrt(Q[:-1] / np.maximum(act[:-1], 1)); W = []
    for h in HS: q = np.sqrt(np.maximum(Q[d] - Q[np.maximum(0, d - h)], 0)); w = sd * q; W.append(np.where((act[:-1] >= WARM) & (w > 1e-12), 1 / np.where(w > 1e-12, w, 1), 0).astype(np.float32))
    S = g.integers(0, 2, (len(T), n + 1)) * 2 - 1; S[:, 0] = 1; tp, ts = [], []
    for i in range(0, n + 1, chunk):
        s = S[:, i:i + chunk]; F = s.shape[1]; u, v = fit((E.T @ s).T, (T.T @ s).T); s = s.astype(np.float32); P = np.zeros((len(HS), len(BLK), len(T), F), np.float32); s1 = np.zeros((len(HS), NC, F)); K = np.zeros((len(T) + 1, F), np.float32)
        for k in range(NC):                                                     # ทีละช่อง ให้ข้อมูลอยู่ใน cache
            V = T[:, [k]].astype(np.float32) * s - X1[:, [k]].astype(np.float32) * u[:, k].astype(np.float32) - X2[:, [k]].astype(np.float32) * v[:, k].astype(np.float32); np.cumsum(V, 0, out=K[1:]); j = int(MEMBER[k].argmax())
            for a_, h in enumerate(HS):
                G = K[:-1].copy(); G[h:] -= K[:-1 - h]; G *= V; G *= W[a_][:, [k]]; P[a_, j] += G; z = np.sqrt(np.einsum("df,df->f", G, G)); s1[a_, k] = G.sum(0) / np.where(z > 0, z, 1)
        z = np.sqrt((P.astype(float) ** 2).sum(2)); tp.append((P.sum(2, dtype=float) / np.where(z > 0, z, 1)).reshape(-1, F)); ts.append(s1.reshape(-1, F))
    tp, ts = np.concatenate(tp, 1), np.concatenate(ts, 1); M = np.stack([tp.max(0), ts.max(0)]); r = np.stack([(q[None] >= q[:, None]).mean(1) if n < 3000 else 1 - np.searchsorted(np.sort(q), q, "left") / len(q) for q in M]); m = r.min(0)
    return float((m <= m[0]).mean()), np.concatenate([tp[:, 0], ts[:, 0]]), r[:, 0], T


def code(): return D.sha((D.code_sha() + "".join(D.sha(open(os.path.join(HERE, f), "rb").read().replace(b"\r\n", b"\n")) for f in ("al1_recency.py", "de1_price_world.py"))).encode())


def freeze_line(files): return "AL1-FREEZE sha256 " + D.sha((code() + D.freeze_line(files)).encode())


THREE = ("posrange", "ret60", "vol30"); STILL = [((), 0., 0.), ((), 0., .1), (("posrange",), .08, 0.), (("ret60",), .08, 0.), (THREE, .042, 0.), (THREE, .08, 0.)]      # ต้องไม่พบ: (ตัวแปร, corr คงที่, ค่าคงที่ที่บวกใน y หน่วย sd)
MOVE = [(f, L, r) for f in (("posrange",), ("ret60",), THREE) for L in (20, 60, 250) for r in (.05, .08)]                                                             # ความไว: เครื่องหมายกลับแบบสุ่มเฉลี่ยทุก L วัน


def flips(g, n, L): return np.ones(n) if L == 0 else g.choice([-1., 1.]) * np.cumprod(np.where(g.random(n) < 1 / L, -1., 1.))


def inject(y, Zx, g, feats, L, rho, up=0.):
    k = len(D.OPEN); live = y != 0; v = y + up * np.sqrt((y[live] ** 2).mean()) * live; sub = y[:, k:]
    for f in feats: z = Zx[..., D.NAMES.index(f)]; m = (sub != 0) & (z != 0); v[:, k:] += rho * np.sqrt((sub[m] ** 2).mean() / (z[m] ** 2).mean()) * z * m * flips(g, len(y), L)[:, None]
    return v


say = lambda f: "+".join(f) or "ไม่มีสัญญาณ"


def world(path, seed, W):
    """โลกราคาของ DE-1 (ผันผวนเกาะกลุ่ม drift 0.02): กรณีที่ต้องไม่พบ (STILL) และความไว (MOVE)"""
    import de1_price_world as PW
    still, move = [], []
    for w in range(W):
        g = np.random.default_rng([seed, w]); X, E, P, R, _ = PW.world(g, 1, .02); y = (P[..., 0] - P[..., 1]) / R[:, None]; y = np.where(np.isfinite(y), y, 0); Zx, Ze = D.trail(X), D.trail(E)
        still.append([judge(Zx, Ze, inject(y, Zx, g, f, 0, r, up), g, 400)[0] for f, r, up in STILL]); move.append([judge(Zx, Ze, inject(y, Zx, g, f, L, r), g, 200)[0] for f, L, r in MOVE])
    np.savez(path, still=still, move=move, seed=seed, code=code()); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]; bad = []
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[al1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    s, m = (np.concatenate([z[c] for z in Z]) <= .05 for c in ("still", "move")); n = len(s); top = .05 + 2 * np.sqrt(.05 * .95 / n); print(f"{n} โลก · เพดานของกรณีที่ต้องไม่พบ {top:.3f}")
    for (f, r, up), q in zip(STILL, s.mean(0)): print(f"ต้องไม่พบ · {say(f)} คงที่ corr {r} ค่าคงที่ {up}: พบ {q:.3f}"); bad += [f"{say(f)} {r} {up}: {q:.3f}"] if q > top else []
    for (f, L, r), q in zip(MOVE, m.mean(0)): print(f"ความไว · {say(f)} กลับเฉลี่ยทุก {L} วัน corr {r}: พบ {q:.2f}")
    if n < 300: bad.append("โลกไม่ถึง 300")
    print("[al1] " + ("PASS" if not bad else f"FAIL {bad}")); return 1 if bad else 0


def power(files):
    """ขั้น 0 บนข้อมูลจริง: ลบความสัมพันธ์จริงด้วยการสลับฝั่งทั้งวัน แล้วใส่ที่รู้ค่า · ไม่คำนวณสถิติของข้อมูลจริง"""
    X, Zx, Ze, y = D.prepare(files); g = np.random.default_rng(SEED + 1); N = 100; print(f"[SIM-SEARCH] วัน {len(y)} · {N} ชุดต่อแถว"); wipe = lambda: y * (g.integers(0, 2, len(y)) * 2. - 1)[:, None]
    for f, r, up in STILL: print(f"ต้องไม่พบ · {say(f)} คงที่ corr {r} ค่าคงที่ {up}: พบ {np.mean([judge(Zx, Ze, inject(wipe(), Zx, g, f, 0, r, up), g, 200)[0] <= .05 for _ in range(N)]):.2f}", flush=True)
    for f, L, r in MOVE: print(f"ความไว · {say(f)} กลับเฉลี่ยทุก {L} วัน corr {r}: พบ {np.mean([judge(Zx, Ze, inject(wipe(), Zx, g, f, L, r), g, 200)[0] <= .05 for _ in range(N)]):.2f}", flush=True)
    print(freeze_line(files))


def test(files):
    X, Zx, Ze, y = D.prepare(files); p, t, r, T = judge(Zx, Ze, y, np.random.default_rng(SEED), 20000); print(f"p = {p:.4f} · {'พบ' if p <= .05 else 'ไม่พบ'} · p ของกลุ่มรวม {r[0]:.4f} · p ของกลุ่มรายช่อง {r[1]:.4f}")
    for i in np.argsort(-t)[:40]: print(f"{LABEL[i]} t {t[i]:+.2f}")
    print("ค่า t ทั้งหมดของกลุ่มรวม: " + " · ".join(f"{LABEL[i]} {t[i]:+.2f}" for i in range(len(POOL))))


def toy(seed, rho=0., L=0, up=0.):
    """โลกสุ่มเร็ว: ตัวแปรจำข้ามวัน · y ซ้ำซ้อนในวัน หางหนา → p"""
    g = np.random.default_rng(seed); n = 600; mk = lambda s, k: np.sqrt(.6) * D.ar(g.normal(size=(n, k)))[:, None] + np.sqrt(.4) * g.normal(size=(n, s, k)); Zx, Ze = mk(len(D.DAY), len(D.USE)), mk(len(D.OPEN), len(D.ONAMES)); Zx[:70] = Ze[:70] = 0; y = np.sqrt(.5) * g.standard_t(4, size=(n, 1)) + np.sqrt(.5) * g.normal(size=(n, len(D.SLOTS)))
    return judge(Zx, Ze, inject(y, Zx, g, ("posrange", "ret60") if rho else (), L, rho, up), g, 200)[0]


def selftest():
    from multiprocessing import Pool
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    g = np.random.default_rng(2); n = 260; Zx, Ze, y = g.normal(size=(n, len(D.DAY), len(D.USE))), g.normal(size=(n, len(D.OPEN), len(D.ONAMES))), g.normal(size=(n, len(D.SLOTS))) + .3; Zx[:20] = 0; Zx[5:200:7, 3, 2] = 0; p, t, r, T = judge(Zx, Ze, y, np.random.default_rng(1), 100); worst = 0
    def direct(Y, c, h):
        """คำนวณตรงทีละเหตุการณ์ของช่องเดียว: OLS → T → กำไรรายวัน (ตัวหารจากข้อมูลจริง)"""
        b, f = D.CELLS[c]; k = len(D.OPEN); z, v = (Ze[..., D.ONAMES.index(f)], Y[:, :k]) if b == "02–05" else (Zx[..., D.NAMES.index(f)], Y[:, k:]); a, e = (0, k) if b == "02–05" else next((x - 6, w - 5) for q, x, w in D.BLOCKS if q == b); z, v = z[:, a:e], v[:, a:e]; m = z != 0; co = np.linalg.lstsq(np.c_[np.ones(m.sum()), z[m]], v[m], rcond=None)[0]; return (z * (v - co[0] - co[1] * z) * m).sum(1), (v - co[0] - co[1] * z) * m
    for c, h in ((5, 20), (40, 60), (NC - 2, 5)):
        U, _e = direct(y, c, h); G = np.zeros(n)
        for d in range(n):
            w = U[max(0, d - h):d]; a = (U[:d] != 0).sum()
            if a >= WARM: G[d] = U[d] * w.sum() / np.sqrt((w ** 2).sum()) / np.sqrt((U[:d] ** 2).sum() / a)
        worst = max(worst, abs(G.sum() / np.sqrt((G ** 2).sum()) - t[len(POOL) + HS.index(h) * NC + c]))
    ok(f"t รายช่อง = คำนวณตรงทีละวัน (ต่างสูงสุด {worst:.1e})", worst < 1e-4)
    k = len(D.OPEN); Y = y + 2.; Y[:, k:] += .7 * Zx[..., 4]; c = [i for i, q in enumerate(D.CELLS) if q[1] == D.NAMES[4] and q[0] != "02–05"]; t2 = judge(Zx, Ze, Y, np.random.default_rng(1), 2)[1]; j = [len(POOL) + a * NC + b for a in range(len(HS)) for b in c]; ok("บวกค่าคงที่และความสัมพันธ์คงที่ของช่องนั้นเอง แล้ว t ไม่เปลี่ยน", np.allclose(t[j], t2[j], atol=1e-3))
    ok("ชื่อสถิติครบและช่วงเวลาตรงช่อง", len(LABEL) == len(t) == 25 + 5 * NC and MEMBER.sum() == NC and p == (0 < p <= 1) * p)
    with Pool(4) as pool: r0, r1, r2, r3, r4 = (np.mean(np.array(pool.starmap(toy, q)) <= .05) for q in ([(i,) for i in range(300)], [(1000 + i, .1) for i in range(300)], [(2000 + i, 0., 0, .2) for i in range(300)], [(3000 + i, .15, 60) for i in range(80)], [(3000 + i, .25, 60) for i in range(80)]))
    ok(f"ต้องไม่พบ (300 โลกต่อกรณี): ไม่มีสัญญาณ {r0:.3f} · คงที่ corr 0.10 {r1:.3f} · ค่าคงที่ 0.2 {r2:.3f}", max(r0, r1, r2) <= .076); ok(f"กลับเครื่องหมายเฉลี่ยทุก 60 วัน บน 600 วัน: corr 0.15 พบ {r3:.2f} · corr 0.25 พบ {r4:.2f} (ต้องเพิ่มตามขนาด)", r3 >= .3 and r4 >= .9)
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
