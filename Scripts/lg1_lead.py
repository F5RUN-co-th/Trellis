#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lg1_lead — card LG-1: เงินขยับเกินกว่าที่ทองอธิบายได้ใน 5 หรือ 15 นาทีล่าสุด แล้วทองไปทางไหนใน 15 / 30 / 60 นาที
เวลา = server · ทุกตัวแปรใช้แท่งที่จบไม่เกินเวลาตัดสินใจ q (แท่งสุดท้าย = เริ่ม q−1) · เข้าที่ close ของแท่งที่เริ่ม q (หนึ่งนาทีหลัง q)
usage: lg1_lead.py --selftest | power <ag.npz> <M1 csv…> | leak <ag.npz> <M1 csv…> | world <out.npz> <seed> <โลก> <ag.npz> <M1 csv…> | sum <npz…> | test <ag.npz> <ไฟล์ผลใหม่> <M1 csv…>
power และ leak ใช้ผลที่สลับเครื่องหมายทั้งวันเท่านั้น · world ไม่ใช้ผลจริงเลย · test ต้องมีบรรทัด LG1-FREEZE ใน card และยังไม่มีไฟล์ผล"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import xa1_fx as M
D = M.D; CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_LG1_silver_lead.md"); SEED = 20270115
GRID = np.arange(360, 1246, 15); WINS = (("06–11", slice(0, 24)), ("12–16", slice(24, 44)), ("17–20", slice(44, 60))); KS, MS = (5, 15), (15, 30, 60)
CELLS = [(k, m, w) for k in range(2) for m in range(3) for w in range(3)]; NAME = [f"เงิน {KS[k]} น. → ทอง {MS[m]} น. · {WINS[w][0]}" for k, m, w in CELLS]
GOLD = ("1", "3", "5", "10", "15", "30", "60", "120", "ตั้งแต่ 01:00"); EXTRA = ("2", "7", "12", "20", "45", "90", "180", "|5|"); STALE, FULL, SLIP, TOP = 5, 600, .02, 1.2815516
NFLIP, NLEAK, NTEST = 4000, 100000, 200000; RHO, NEED, LEAK = (.02, .03, .04, .06), .03, .05; CAP_LEAK, CAP_WORLD, POS = .0569, .0638, .8; MODES = ((0., 1), (.1, 1), (.3, 1), (.3, 0)); WORLDS, WSEED = 1998, (20270121, 20270122, 20270123)   # โลกทั้งหมด · แบ่งเท่ากันตาม seed


def code(): return D.sha((M.code() + D.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n"))).encode())
def freeze_line(ag, files): return "LG1-FREEZE sha256 " + D.sha((code() + "".join(D.sha(open(f, "rb").read()) for f in (ag, *files))).encode())


def dense(t, v, d0, n):
    """(วัน × 1,440 นาที) ไม่มีแท่ง = nan"""
    O = np.full(n * 1440, np.nan); q = t - d0 * 1440; k = (q >= 0) & (q < len(O)); O[q[k]] = v[k]; return O.reshape(n, 1440)


def load(ag, files):
    """→ dict: G S (log close ทอง เงิน) · sp (spread $) · px · R (มัธยฐานกรอบ log ของ 14 วันก่อนหน้าที่มี ≥ 600 แท่ง) · yr · เฉพาะวันที่มี R"""
    r = [x.split("\t") for f in files for x in open(f, encoding="utf-8").read().splitlines()]; t = np.array([x[0].replace(".", "-") + "T" + x[1][:5] for x in r], "M8[m]").astype(np.int64); assert (np.diff(t) > 0).all()
    h, l, c, s = np.array([[float(x[i]) for i in (3, 4, 5, 8)] for x in r]).T; assert np.median(s) > 0, "ไม่มี spread ในช่อง 9"; y = t.astype("M8[m]").astype("M8[Y]").astype(int) + 1970; assert y.min() >= 2012 and y.max() <= 2020, "นอก SEARCH"
    a = np.load(ag); d0 = t[0] // 1440; n = int(t[-1] // 1440 - d0 + 1); G = dense(t, np.log(c), d0, n); H, L = (np.fmax.reduce(dense(t, np.log(h), d0, n), 1), np.fmin.reduce(dense(t, np.log(l), d0, n), 1)); k = np.flatnonzero(np.isfinite(G).sum(1) >= FULL); w = (H - L)[k]
    return pack(G[k], dense(a["XAGUSD_t"].astype(np.int64), a["XAGUSD_p"].astype(float), d0, n)[k], dense(t, s * .01, d0, n)[k], w, ((d0 + k).astype("M8[D]").astype("M8[Y]").astype(int) + 1970))


def pack(G, S, sp, w, yr): R = np.array([np.median(w[i - 14:i]) if i >= 14 else np.nan for i in range(len(w))]); return dict(G=G[14:], S=S[14:], sp=sp[14:], R=R[14:], yr=yr[14:])


def trail(X):
    """ค่าเท่ากับ D.trail ทุกตัว (selftest เทียบ) · นับจากอันดับจำนวนเต็มเพื่อความเร็ว"""
    V = X.reshape(len(X), -1); assert D.WIN < 256 and len(V) < 32000; o = np.argsort(V, 0, kind="stable"); s = np.take_along_axis(V, o, 0); q = np.zeros(V.shape, np.int16); np.put_along_axis(q, o, np.r_[np.zeros((1, V.shape[1]), np.int16), np.cumsum(s[1:] != s[:-1], 0, dtype=np.int16)], 0)
    f = np.isfinite(V); q[~f] = 32767; n = np.r_[np.zeros((1, V.shape[1]), np.int64), np.cumsum(f, 0)]; U = np.zeros(V.shape); K = np.zeros(V.shape, np.int64)
    for i in range(D.WARM, len(V)): a = max(0, i - D.WIN); w = q[a:i]; K[i] = n[i] - n[a]; U[i] = ((w < q[i]).sum(0, dtype=np.uint8).astype(float) + .5 * (w == q[i]).sum(0, dtype=np.uint8) + .5) / (K[i] + 1)
    return np.where(f & (K >= D.WARM), D.ndtri(np.clip(U, 1e-9, 1 - 1e-9)), 0).reshape(X.shape)


def ff(P):
    """ราคาล่าสุดที่ค้างไม่เกิน STALE นาที"""
    O = P.copy()
    for k in range(1, STALE + 1): O[:, k:] = np.where(np.isfinite(O[:, k:]), O[:, k:], P[:, :-k])
    return O


def feats(G, S):
    """(เงิน 2 · ทองที่หัก 9 · ทองที่ไม่ได้หักแต่ใช้ตรวจการรั่ว 8) ที่ทุกเวลาบนตาราง · ต้องมีแท่งของทั้งสองตลาดในนาทีสุดท้าย และค่าเงินกับทองที่หักครบ"""
    g, s, now = ff(G), ff(S), GRID - 1; r = lambda P, k: P[:, now] - P[:, now - k]; i = np.isfinite(G[:, 60:126]).argmax(1) + 60; b = np.take_along_axis(G, i[:, None], 1)
    F = np.stack([r(s, k) for k in KS], 2); X = np.stack([r(g, k) for k in map(int, GOLD[:-1])] + [g[:, now] - b], 2); E = np.stack([r(g, k) for k in map(int, EXTRA[:-1])] + [np.abs(r(g, 5))], 2)
    ok = np.isfinite(G[:, now]) & np.isfinite(S[:, now]) & np.isfinite(F).all(2) & np.isfinite(X).all(2); return [np.where(ok[..., None], v, np.nan) for v in (F, X, E)]


def outcome(G, R, gap=1): e = GRID - 1 + gap; g = ff(G); return np.stack([g[:, e + m] - G[:, e] for m in MS], 2) / R[:, None, None]


def residual(F, X): Z = trail(np.concatenate([X, F], 2)); n = X.shape[2]; return np.concatenate([M.rest(Z[:, s, n:], Z[:, s, :n]) for _, s in WINS], 1)
def score(F, X):
    """คะแนนเทียบ 250 วันก่อนหน้าในเวลาเดียวกัน แล้วหักส่วนเชิงเส้นของคะแนนทอง (xa1_fx.rest) → (ส่วนที่เหลือ, 10% แรงสุดเทียบ 250 วันก่อนหน้าในเวลาเดียวกัน)"""
    A = residual(F, X); return A, trail(np.where(A != 0, np.abs(A), np.nan)) >= TOP


def split(A, Y):
    """ต่อช่อง: (คะแนน, ผล) เฉพาะเหตุการณ์ที่มีทั้งคู่ นอกนั้น 0"""
    for k, m, w in CELLS: s = WINS[w][1]; a, y = A[:, s, k], Y[:, s, m]; g = np.isfinite(y) & (a != 0); yield k, s, np.where(g, a, 0), np.where(g, y, 0)


def parts(A, Y): P = [(a, y) for _k, _s, a, y in split(A, Y)]; return np.stack([(a * y).sum(1) for a, y in P], 1), np.array([np.sqrt((a ** 2).sum() * (y ** 2).sum()) for a, y in P])


def tails(A, B, Y, cost):
    """10% แรงสุด → ผลรวมรายวันของ sign(คะแนน) × ผล · จำนวน · ต้นทุนเฉลี่ยของเหตุการณ์ชุดเดียวกัน (หน่วย R)"""
    T, n, c = [], [], []
    for k, s, a, y in split(A, Y): b = B[:, s, k] & (a != 0) & np.isfinite(cost[:, s]); T.append((np.sign(a) * y * b).sum(1)); n.append(b.sum()); c.append(cost[:, s][b].mean())
    return np.stack(T, 1), np.array(n), np.array(c)


def shifted(T, V, g, n):
    """t ของทุกช่องเมื่อผลสลับเครื่องหมายทั้งวันแล้วบวกสัญญาณที่รู้ค่า V (รายวัน × ช่อง) · สูตรปิดเท่ากับการสลับจริง"""
    a, b, v = (T ** 2).sum(0) + (V ** 2).sum(0), 2 * T * V, V.sum(0)
    for i in range(0, n, 2000): f = g.integers(0, 2, (min(2000, n - i), len(T))) * 2. - 1; yield (f @ T + v) / np.sqrt(a + f @ b)


def inject(U, A, Y, rho):
    """ผลที่ใส่: ตัวแปร U (วัน × เวลา × 2) บอกผลด้วย corr = rho → ส่วนเพิ่มรายวันของแต่ละช่อง"""
    O = []
    for k, s, a, y in split(A, Y): u = np.where(a != 0, U[:, s, k], 0); m = a != 0; O.append(rho * np.sqrt((y[m] ** 2).mean() / max((u[m] ** 2).mean(), 1e-12)) * (a * u).sum(1))
    return np.stack(O, 1)


def prepare(ag, files): d = load(ag, files); F, X, E = feats(d["G"], d["S"]); A, B = score(F, X); return d, A, B, outcome(d["G"], d["R"]), trail(np.concatenate([X, E], 2)), (d["sp"][:, GRID] + SLIP) / np.exp(d["G"][:, GRID]) / d["R"][:, None]


def power(ag, files):
    d, A, B, Y, _Z, cost = prepare(ag, files); T, N = parts(A, Y); g = np.random.default_rng(SEED); c = np.quantile(D.null(T, g, 40000), .95); T2, n, k = tails(A, B, Y, cost); c2 = np.quantile(D.null(T2, g, 40000), .95); h = c2 * np.sqrt((T2 ** 2).sum(0)) / n; P = np.stack([np.mean(np.concatenate([np.abs(t) > c for t in shifted(T, inject(A, A, Y, r), g, NFLIP)]), 0) for r in RHO])
    print(f"[SIM-SEARCH] วัน {len(Y)} · เกณฑ์ max|t| {c:.3f} (18 ช่อง) · ตาราง 10% {c2:.3f}"); good = 0
    for i, q in enumerate(NAME): ok = P[RHO.index(NEED), i] >= .8 and h[i] < k[i]; good += ok; print(f"{q}: พบที่ corr {' / '.join(map(str, RHO))} = {' / '.join(f'{v:.3f}' for v in P[:, i])} · 10% แรงสุด {n[i]} เหตุการณ์ ({n[i] / max((np.abs(A[:, WINS[CELLS[i][2]][1], CELLS[i][0]]) > 0).sum(), 1):.3f}) ต้นทุน {k[i]:.4f} R ครึ่งช่วง 95% พร้อมกัน {h[i]:.4f} · {'ตอบได้' if ok else 'ตอบไม่ได้'}")
    print(f"[power] {'PASS' if good else 'FAIL'} · ตอบได้ {good} จาก 18"); print(freeze_line(ag, files) if good else "ไม่ผ่านด่าน = หยุด ไม่ test"); return 0 if good else 1


def leak(ag, files):
    """ผลของทองล้วนทีละตัว corr 0.05 · ตัวใดเกินเพดาน = หยุดทั้งใบ"""
    d, A, _B, Y, Z, _c = prepare(ag, files); T, _n = parts(A, Y); g = np.random.default_rng(SEED + 1); c = np.quantile(D.null(T, g, NTEST), .95); bad = 0
    for j, q in enumerate(GOLD + EXTRA): f = np.mean(np.concatenate([np.abs(t).max(1) > c for t in shifted(T, inject(np.repeat(Z[..., j:j + 1], 2, 2), A, Y, LEAK), g, NLEAK)])); bad += f > CAP_LEAK; print(f"ทอง {q} น.: พบผิด {f:.4f}{' ✗' if f > CAP_LEAK else ''}")
    print(f"[leak] {'FAIL' if bad else 'PASS'} · เพดาน {CAP_LEAK} · {NLEAK} ครั้งต่อตัว"); return 1 if bad else 0


def base(d):
    """ขนาดการขยับรายนาทีของทอง และส่วนของเงินที่ไม่ตามทองในนาทีเดียวกัน (ใช้เฉพาะความสัมพันธ์นาทีเดียวกัน)"""
    g, s = (np.nan_to_num(np.diff(ff(d[k]), axis=1)) for k in "GS"); b = (g * s).sum() / (g ** 2).sum(); return g, s - b * g, b


def fake(d, q, rng, B3):
    """โลกที่เงินไม่นำทอง: สุ่มเครื่องหมายรายนาทีแยกกัน แล้วให้ราคาทองที่เห็นค้างหนึ่งนาทีด้วยโอกาส q แต่ละค่า · รูปแบบแท่งที่ขาดคงเดิม"""
    g0, u, b = B3; sg = lambda v: v * (rng.integers(0, 2, v.shape, dtype=np.int8) * 2 - 1); z = np.zeros((len(g0), 1)); dg = sg(g0); g = np.c_[z, np.cumsum(dg, 1)]; s = np.c_[z, np.cumsum(b * dg + sg(u), 1)]; w = rng.random(g.shape); S = np.where(np.isfinite(d["S"]), s, np.nan)
    return [(np.where(np.isfinite(d["G"]), np.where(w < x, np.c_[g[:, :1], g[:, :-1]], g), np.nan), S) for x in q]


def world(out, seed, n, ag, files):
    d = load(ag, files); B3 = base(d); P = np.full((n, len(MODES)), np.nan)
    for i in range(n):
        rng = np.random.default_rng([seed, i])
        for (q, gap), j, (G, S) in zip(MODES, range(4), fake(d, [q for q, _ in MODES], rng, B3)):
            if gap or i % 10 == 0: F, X, _E = feats(G, S); T, _n = parts(residual(F, X), outcome(G, d["R"], gap)); P[i, j] = D.pval(D.null(T, rng, 1000), D.tstat(T)).min()
    np.savez(out, P=P, seed=seed, code=code()); print(f"{out}: {n} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]
    if {str(z["code"]) for z in Z} != {code()} or sorted((int(z["seed"]), len(z["P"])) for z in Z) != [(s, WORLDS // len(WSEED)) for s in WSEED]: print(f"[world] FAIL: ต้องเป็น code นี้ seed {WSEED} ชุดละ {WORLDS // len(WSEED)} โลกพอดี"); return 1
    P = np.concatenate([z["P"] for z in Z]); bad = False
    for j, (q, gap) in enumerate(MODES): p = P[np.isfinite(P[:, j]), j]; f = (p <= .05).mean(); x = f > CAP_WORLD if gap else f < POS; bad |= x; print(f"ทองค้าง {q:.0%} เว้น {gap} นาที: พบ {f:.4f} จาก {len(p)} โลก ({'ต้อง ≤ ' + str(CAP_WORLD) if gap else 'ต้อง ≥ ' + str(POS)}){' ✗' if x else ''}")
    print(f"[world] {'FAIL' if bad else 'PASS'} · {len(P)} โลก"); return 1 if bad else 0


def read(p, side, mean, half, cost):
    """ความหมายของช่องหนึ่ง · p = p ปรับแล้ว · side = เครื่องหมายของ corr · mean ± half = ช่วง 95% พร้อมกันของ 10% แรงสุด"""
    lo, hi = side * mean - half, abs(mean) + half
    if p <= .05: return "พบ · 10% แรงสุดคุ้มต้นทุน" if lo > cost else "พบ · 10% แรงสุดไม่คุ้มต้นทุน" if hi < cost else "พบ · ยังไม่รู้ว่าคุ้มต้นทุนไหม"
    return "ไม่พบ · 10% แรงสุดไม่คุ้มต้นทุนทั้งสองทิศ" if hi < cost else "ไม่พบ · 10% แรงสุดยังไม่มีคำตอบ"


def test(ag, files):
    d, A, B, Y, _Z, cost = prepare(ag, files); T, N = parts(A, Y); g = np.random.default_rng(SEED + 2); W = D.null(T, g, NTEST); t = D.tstat(T); p = D.pval(W, t); c = np.quantile(W, .95); se = np.sqrt((T ** 2).sum(0)) / N; r = T.sum(0) / N; T2, n, k = tails(A, B, Y, cost); c2 = np.quantile(D.null(T2, g, 40000), .95); m, h = T2.sum(0) / n, c2 * np.sqrt((T2 ** 2).sum(0)) / n
    print(f"max|t| = {np.abs(t).max():.3f} (เกณฑ์ {c:.3f}) · p = {p.min():.5f} · {'พบ' if p.min() <= .05 else 'ไม่พบ'} (18 ช่อง · สองด้าน · สลับทั้งวัน {NTEST:,} ครั้ง)")
    for i, q in enumerate(NAME): y = [T[d["yr"] == v, i].sum() for v in np.unique(d["yr"])]; print(f"{q}: corr {r[i]:+.4f} · t {t[i]:+.2f} · p ปรับแล้ว {p[i]:.4f} · se {se[i]:.4f} · ขอบบน 95% รายช่อง {abs(r[i]) + 1.96 * se[i]:.4f} พร้อมกัน {abs(r[i]) + c * se[i]:.4f} · ปีที่เครื่องหมายตรง {sum(np.sign(v) == np.sign(t[i]) for v in y)}/{len(y)} | 10% แรงสุด {n[i]}: {m[i]:+.4f} ± {h[i]:.4f} R ต้นทุน {k[i]:.4f} → {read(p[i], np.sign(r[i]), m[i], h[i], k[i])}")
    for gap in (2, 3) if p.min() <= .05 else (): v, w = parts(A, outcome(d["G"], d["R"], gap)); print(f"[อธิบายเท่านั้น] เว้น {gap} นาที: " + " · ".join(f"{NAME[i]} corr {v[:, i].sum() / w[i]:+.4f} t {D.tstat(v)[i]:+.2f}" for i in np.flatnonzero(p <= .05)))


def toy(n, seed, lead=0.):
    """ข้อมูลสังเคราะห์: เงิน = ทอง + ส่วนของตัวเอง · lead = ส่วนของเงินที่ทองรับไปในห้านาทีถัดมา"""
    g = np.random.default_rng(seed); u = g.normal(0, 3e-4, (n, 1440)); v = g.normal(0, 3e-4, (n, 1440)); lag = sum(np.c_[np.zeros((n, k)), u[:, :-k]] for k in range(1, 6)) / 5; G = np.cumsum(v + lead * lag * 5, 1) + 7.; return pack(G, np.cumsum(v + u, 1) + 3., np.full((n, 1440), .3), G.max(1) - G.min(1), np.repeat([2012, 2013], [n // 2, n - n // 2]))


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    d = toy(334, 1); F, X, E = feats(d["G"], d["S"]); j = 30; G, S = d["G"].copy(), d["S"].copy(); G[:, GRID[j]:] += 1; S[:, GRID[j]:] -= 1; F2, X2, E2 = feats(G, S); ok("ราคาตั้งแต่เวลาตัดสินใจไม่กระทบตัวแปร", all(np.array_equal(a[:, :j + 1], b[:, :j + 1]) and not np.array_equal(a[:, j + 1:], b[:, j + 1:]) for a, b in ((F, F2), (X, X2))))
    ok("แท่งสุดท้ายที่ใช้เริ่ม q−1 · 5 นาที = close(q−1) − close(q−6)", np.allclose(F[:, j, 0], d["S"][:, GRID[j] - 1] - d["S"][:, GRID[j] - 6])); Y = outcome(d["G"], d["R"]); ok("เข้าที่ close ของแท่ง q ออกอีก m นาที", np.allclose(Y[:, j, 1], (d["G"][:, GRID[j] + 30] - d["G"][:, GRID[j]]) / d["R"])); ok("เว้น 0 นาที = เข้าที่แท่ง q−1", np.allclose(outcome(d["G"], d["R"], 0)[:, j, 0], (d["G"][:, GRID[j] + 14] - d["G"][:, GRID[j] - 1]) / d["R"]))
    G = d["G"].copy(); G[5, GRID[j] - 1] = np.nan; G[6, GRID[j]] = np.nan; G[7, GRID[j] + 25:GRID[j] + 31] = np.nan; G[8, GRID[j] + 26:GRID[j] + 31] = np.nan; Fn = feats(G, d["S"])[0]; Yn = outcome(G, d["R"]); ok("ขาดแท่งก่อนตัดสินใจ = ไม่มีเหตุการณ์ · ขาดแท่งเข้า = ไม่มีผล · ปลายทางค้างได้ 5 นาที ไม่ใช่ 6", np.isnan(Fn[5, j]).all() and np.isnan(Yn[6, j]).all() and np.isnan(Yn[7, j, 1]) and np.isfinite(Yn[8, j, 1]))
    import tempfile
    with tempfile.TemporaryDirectory() as w:                             # ไฟล์จริงทั้งเส้น: วันละ 700 แท่ง 20 วัน ทุกช่องมีค่าต่างกัน
        t0 = np.datetime64("2012-01-02", "m").astype(np.int64); m = (t0 + np.arange(20)[:, None] * 1440 + 300 + np.arange(700)).ravel(); c = 1500 + np.arange(len(m)) % 977 * .01; q = os.path.join(w, "m.csv"); a = os.path.join(w, "a.npz"); np.savez(a, XAGUSD_t=m, XAGUSD_p=np.log(c / 50))
        with open(q, "w", encoding="utf-8") as h: h.writelines(f"{str(v)[:10].replace('-', '.')}\t{str(v)[11:]}\t{p:.2f}\t{p + 1:.2f}\t{p - 2:.2f}\t{p:.2f}\t7\t0\t{31 + k % 5}\n" for k, (v, p) in enumerate(zip(m.astype("M8[m]"), c)))
        e = load(a, [q]); k0 = 14 * 700; ok("อ่านไฟล์: close, spread (ช่อง 9 × 0.01), กรอบวัน และเวลาของเงินตรงช่อง", len(e["G"]) == 6 and np.isclose(e["G"][0, 300], np.log(c[k0])) and np.isclose(e["sp"][0, 303], (31 + (k0 + 3) % 5) * .01) and np.isclose(e["S"][0, 300], np.log(c[k0] / 50)) and np.isnan(e["G"][0, 299]) and np.isclose(e["R"][0], np.median([np.log((c[j * 700:j * 700 + 700].max() + 1) / (c[j * 700:j * 700 + 700].min() - 2)) for j in range(14)])))
    A, B = score(F, X); G2 = d["G"].copy(); G2[200:] *= 1.5; A2, B2 = score(*feats(G2, d["S"])[:2]); ok("คะแนนและ 10% แรงสุดของวันก่อนหน้าไม่เปลี่ยนเมื่ออนาคตเปลี่ยน", np.array_equal(A[:200], A2[:200]) and np.array_equal(B[:200], B2[:200])); late = A[200:]; ok(f"10% แรงสุด = {B[200:].mean():.3f}", .08 < B[200:].mean() < .12)
    Z = trail(X); H = np.round(X * 1e3) / 1e3; H[::7, 3] = np.nan; H[100:320, 5] = np.nan; H[:, 6] = 0; ok("trail เท่ากับของ DE-1 ทุกตัว รวมค่าซ้ำและค่าขาด", all(np.array_equal(trail(v), D.trail(v)) for v in (X, H, F)) and len(np.unique(H)) < H.size / 50)
    z = lambda a, b: abs(np.corrcoef(a[150:].ravel(), b[150:].ravel())[0, 1]); v = GOLD.index("15"); ok("หักทองแล้วความสัมพันธ์เหลือน้อย", z(A[..., 1], Z[..., v]) < .06 < .3 < z(trail(F)[..., 1], Z[..., v]))
    T, N = parts(A, Y); g = np.random.default_rng(3); f = g.integers(0, 2, (3, len(T))) * 2. - 1; V = inject(A, A, Y, .05); q = next(shifted(T, V, np.random.default_rng(3), 3)); ok("สูตรปิดของการสลับ + สัญญาณ = คำนวณตรง", np.allclose(q, [((T * x[:, None] + V).sum(0) / np.sqrt(((T * x[:, None] + V) ** 2).sum(0))) for x in f])); i = 4; k, m, w = CELLS[i]; s = WINS[w][1]; ok("corr ที่ใส่ = ที่ขอ", np.isclose(V[:, i].sum() / N[i], .05, rtol=.02))
    cost = np.full((len(Y), 60), .02); T2, n, c = tails(A, B, Y, cost); b = B[:, s, k] & (A[:, s, k] != 0); ok("ตาราง 10% = คำนวณตรง", np.isclose(T2[:, i].sum(), (np.sign(A[:, s, k]) * Y[:, s, m])[b].sum()) and n[i] == b.sum() and np.isclose(c[i], .02))
    L = toy(334, 2, .5); y = outcome(L["G"], L["R"]); t = D.tstat(parts(score(*feats(L["G"], L["S"])[:2])[0], y)[0]); ok(f"ใส่การนำ 5 นาทีแล้วพบ (t {t[0]:+.1f})", t[0] > 5)
    B3 = base(d); e = {gap: [] for gap in (0, 1)}
    for x in range(4):
        G, S = fake(d, [.3], np.random.default_rng([7, x]), B3)[0]; a = score(*feats(G, S)[:2])[0]
        for gap in e: e[gap].append(D.tstat(parts(a, outcome(G, d["R"], gap))[0])[:3].mean())
    ok(f"ทองค้างหนึ่งนาทีสร้างการนำปลอมเมื่อไม่เว้น (t {np.mean(e[0]):+.1f}) และหายเมื่อเว้นหนึ่งนาที ({np.mean(e[1]):+.1f})", np.mean(e[0]) > 1.2 > .9 > abs(np.mean(e[1])))
    bad += wholepath(); R = [read(p, s, m, h, 1.) for p, s, m, h in ((.01, 1, 3, 1), (.01, -1, 3, 1), (.01, -1, -3, 1), (.01, 1, .3, .2), (.01, 1, 1, .5), (.5, 1, .3, .2), (.5, 1, -.3, .2), (.5, 1, 3, 1))]; ok("ความหมายของผลครบทุกกรณี", [x.split(" · ")[1] for x in R] == ["10% แรงสุดคุ้มต้นทุน", "ยังไม่รู้ว่าคุ้มต้นทุนไหม", "10% แรงสุดคุ้มต้นทุน", "10% แรงสุดไม่คุ้มต้นทุน", "ยังไม่รู้ว่าคุ้มต้นทุนไหม", "10% แรงสุดไม่คุ้มต้นทุนทั้งสองทิศ", "10% แรงสุดไม่คุ้มต้นทุนทั้งสองทิศ", "10% แรงสุดยังไม่มีคำตอบ"])
    print(f"[lg1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def wholepath():
    """ทุกคำสั่งจากไฟล์จริงถึงผล บนข้อมูลสังเคราะห์ที่มีการนำ · ลดจำนวนครั้ง และใช้ corr 0.3 เพราะมีเพียง 220 วัน"""
    import contextlib, io, tempfile
    global CARD, NTEST, NLEAK, WORLDS, RHO, NEED; old, bad = (CARD, NTEST, NLEAK, WORLDS, RHO, NEED), []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    def run(*a): b = io.StringIO(); f = contextlib.redirect_stdout(b); f.__enter__(); r = main(["x", *a]); f.__exit__(None, None, None); return r, b.getvalue()
    with tempfile.TemporaryDirectory() as w:
        k = toy(234, 5, .5); t0 = int(np.datetime64("2012-01-02", "m").astype(np.int64)); G, S = k["G"][:, 60:1380], k["S"][:, 60:1380]; C = np.round(np.exp(G), 2); m = (t0 + np.arange(len(G))[:, None] * 1440 + np.arange(60, 1380)).ravel(); q, ag = os.path.join(w, "m.csv"), os.path.join(w, "a.npz"); np.savez(ag, XAGUSD_t=m, XAGUSD_p=S.ravel())
        with open(q, "w", encoding="utf-8") as h: h.writelines(f"{v[:10].replace('-', '.')}\t{v[11:]}\t{p:.2f}\t{p:.2f}\t{p:.2f}\t{p:.2f}\t7\t0\t{300 + i % 7}\n" for i, (v, p) in enumerate(zip(m.astype("M8[m]").astype(str), C.ravel())))
        d, A, _B, Y, _Z, cost = prepare(ag, [q]); r = np.log(C.max(1) / C.min(1)); i, j = 150, 37; e = (i + 14) * 1320 + GRID[j] - 60; ok("ต้นทุน = (spread + 0.02) ÷ ราคา ÷ มัธยฐานกรอบ 14 วันก่อน (คำนวณด้วยมือ)", np.isclose(cost[i, j], ((300 + e % 7) * .01 + .02) / C[i + 14, GRID[j] - 60] / np.median(r[i:i + 14])))
        X = np.concatenate(feats(d["G"], d["S"])[1:], 2); n = GRID - 1; y = [d["G"][:, n] - (d["G"][:, [60]] if s.startswith("ตั้ง") else d["G"][:, n - int(s.strip("|"))]) for s in GOLD + EXTRA]; ok("ชื่อทองทุกตัวตรงกับคอลัมน์", all(np.allclose(X[..., v], np.abs(z) if s[0] == "|" else z) for v, (s, z) in enumerate(zip(GOLD + EXTRA, y))))
        CARD, NTEST, NLEAK, WORLDS, RHO, NEED = os.path.join(w, "card.md"), 4000, 2000, 6, (.03, .3), .3; o = os.path.join(w, "o.txt"); open(CARD, "w").close()
        r, s = run("power", ag, q); line = s.strip().splitlines()[-1]; ok("power จบและพิมพ์บรรทัด freeze เมื่อผ่าน", r == 0 and line == freeze_line(ag, [q]) and s.count("ครึ่งช่วง") == 18); RHO, NEED = (.0001, .0002), .0001; r, s = run("power", ag, q); ok("power ไม่ผ่าน = ไม่พิมพ์บรรทัด freeze", r == 1 and "LG1-FREEZE" not in s); r, s = run("leak", ag, q); ok("leak จบครบทุกตัว", r in (0, 1) and s.count("พบผิด") == len(GOLD + EXTRA) == 17)
        P = [os.path.join(w, f"w{s}.npz") for s in WSEED]; [run("world", p, str(s), "2", ag, q) for p, s in zip(P, WSEED)]; r, s = run("sum", *P); r2, s2 = run("sum", *P[:2]); r3, s3 = run("sum", P[0], P[0], P[1]); ok("world แล้ว sum ครบสามชุดจึงตัดสิน · ขาดชุดหรือซ้ำ = FAIL", s.count("พบ") == 4 and r2 == r3 == 1 and "ต้องเป็น code นี้" in s2 and "ต้องเป็น code นี้" in s3)
        r, s = run("test", ag, o, q); ok("ไม่มีบรรทัด freeze = test ไม่รันและไม่สร้างไฟล์ผล", r == 2 and "STOP" in s and not os.path.exists(o))
        with open(CARD, "w", encoding="utf-8") as h: h.write(line + "\n")
        r, s = run("test", ag, o, q); ok("test จบทั้งเส้น พบการนำที่ใส่ และรายงานเว้น 2, 3 นาที", r == 0 and "· พบ (18" in s and s.count("ต้นทุน") >= 18 and s.count("[อธิบายเท่านั้น]") == 2 and open(o, encoding="utf-8").read() in s); a = open(o, "rb").read(); r, s = run("test", ag, o, q); ok("มีไฟล์ผลแล้ว = ไม่รันซ้ำ", r == 2 and "เคยรัน" in s and open(o, "rb").read() == a)
    CARD, NTEST, NLEAK, WORLDS, RHO, NEED = old; return bad


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m in ("power", "leak") and len(f) > 1: return {"power": power, "leak": leak}[m](f[0], f[1:])
    if m == "world" and len(f) > 4: world(f[0], int(f[1]), int(f[2]), f[3], f[4:]); return 0
    if m == "sum" and f: return total(f)
    if m == "test" and len(f) > 2:
        if freeze_line(f[0], f[2:]) not in open(CARD, encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด LG1-FREEZE ของ code + ข้อมูลชุดนี้ใน card"); return 2
        try: out = open(f[1], "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f[0], f[2:])
        finally: sys.stdout = keep; out.close()
        print(open(f[1], encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
