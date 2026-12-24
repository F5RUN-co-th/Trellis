#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sd1_short_daily — card SD-1: ผลตอบแทน 1 หรือ 5 วันล่าสุดของทอง ดอลลาร์ ดอกเบี้ย หุ้น หรือน้ำมัน ทายทิศทองช่วง fixing วัน i+1 ถึง i+2 (เว้นหนึ่งวัน) ได้เกินกว่าแนวโน้มทองและดอลลาร์ไหม (รายวัน 1979–2016 · sim) · ข้อมูล ตัวควบคุม การสลับ และโลกจำลอง = mx1_macro_trend.py
usage: sd1_short_daily.py --selftest | world <out.npz> <seed> <worlds> | sum <npz…> | power <dir> | test <dir> <out.txt>   (dir = ข้อมูลของ MX-1 · test ต้องมีบรรทัด SD1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mx1_macro_trend as M
import numpy as np
F, T = M.F, M.T; CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_SD1_short_daily.md"); SEED = 20270701; H = (1, 5); CLIP = 2.; SR = (.6, .8); GATE = .8; NPOW = (1000, 4000); NZERO = 10000; LAG = 5; RHO = .1; CAPR = .06; q252 = M.q252; mxcode = M.code
MK = ["ทอง", "ดอลลาร์"] + list(M.MK.values()); CELL = [(j, h) for j in range(5) for h in H]; NAME = [f"{MK[j]} {h} วัน" for j, h in CELL]
def code(): return F.sha((F.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")) + mxcode()).encode())
def freeze_line(d): return "SD1-FREEZE sha256 " + F.sha((code() + "".join(F.sha(open(f, "rb").read()) for f in M.names(d))).encode())


def rms(r): c = F.level(r ** 2); return np.sqrt(np.maximum((c[..., T.V:] - c[..., :-T.V]) / T.V, 1e-12))          # ตัวที่ j = ขนาดของผลตอบแทน j .. j+V-1
def signal(c, v, h, i): return np.clip((c[..., i] - c[..., i - h]) / (v[..., i - T.V] * np.sqrt(h)), -CLIP, CLIP)          # c = ระดับราคา · v = rms · ใช้ข้อมูลถึงวันตัดสิน i เท่านั้น
def first(start): return [0, 0] + list(start)


def scores(R, vol, start):
    """คะแนนรายวันของแต่ละช่อง = ส่วนของสัญญาณ × ส่วนของผลทองวันที่ถือ หลังหักค่าเฉลี่ย แนวโน้มทองสามหน้าต่าง และแนวโน้มดอลลาร์ · ตลาดที่เริ่มพร้อมกันหักครั้งเดียว"""
    D, G, y = F.parts(R[..., 0, :], R[..., 1, :], vol); Z = np.concatenate([G, D[..., None]], -1); i = T.days(R.shape[-1]); s0 = first(start); out = [None] * len(CELL)
    for s in sorted(set(s0)):
        a = [k for k, (j, _h) in enumerate(CELL) if s0[j] == s]; X = []
        for j in sorted({CELL[k][0] for k in a}): c, v = F.level(R[..., j, :]), rms(R[..., j, :]); X += [signal(c, v, h, i[s:]) for h in H]
        _b, u = F.clear(Z[..., s:, :], *X, y[..., s:])
        for k, x in zip(a, u): out[k] = x * u[-1]
    return out


def var(q): return (q ** 2).sum(-1) + 2 * sum((1 - k / (LAG + 1)) * (q[..., k:] * q[..., :-k]).sum(-1) for k in range(1, LAG + 1))          # ความแปรปรวนของผลรวมคะแนน รวมสหสัมพันธ์ 5 วัน (Bartlett) · การสลับรายวันทำลายสหสัมพันธ์ของผลทอง ตัวหารจึงต้องวัดเอง
def tstat(q): return q.sum(-1) / np.sqrt(var(q))
def stats(R, vol, start): return np.stack([tstat(q) for q in scores(R, vol, start)], -1)
def interval(q, cut): u = q252 / np.sqrt(len(q)); s = np.sqrt((q ** 2).sum()); return q.sum() / s * u, cut * np.sqrt(var(q)) / s * u          # (ค่ากลาง, ครึ่งช่วง) เป็นกำไรต่อความเสี่ยงต่อปีของคะแนนหลังหักตัวควบคุม


def lag1(B, m, rho): B = B.copy(); e = B[:, 0] - m[0]; B[:, 0, 1:] += rho * e[:, :-1]; return B          # ทองสัมพันธ์กับวันก่อนวันเดียว · ผลของวันที่ถือ (ห่างสัญญาณสองวัน) ยังทำนายไม่ได้


M.stats, M.code, M.SEED = stats, code, SEED          # null, observed, world และ sum ของ MX-1 เรียกสามชื่อนี้ตอนรัน


def inject(B, vol, start, k, rho):
    """ทองของวันที่ถือ += rho × ความผันผวน × (สัญญาณช่อง k ÷ sd) · ช่องของทองเดินทีละวันเพราะสัญญาณเปลี่ยนตามผลที่ใส่"""
    B = B.copy(); j, h = CELL[k]; i = T.days(B.shape[-1])[first(start)[j]:]; c, v = F.level(B[:, j]), rms(B[:, j]); x = signal(c, v, h, i); sd = x.std()
    if j: B[:, 0, i + 1] += rho * vol[i - T.V] * x / sd; return B
    for t in i: B[:, 0, t + 1] += rho * vol[t - T.V] * signal(c, v, h, np.array([t]))[:, 0] / sd; c[:, t + 2] = c[:, t + 1] + B[:, 0, t + 1]
    return B


def power(d):
    """ข้อมูลจริงที่สลับเครื่องหมายแล้วเท่านั้น · ไม่พิมพ์ t ของข้อมูลจริง"""
    _yr, R, start, k = M.load(d); E, m = M.center(R, start); vol = T.vols(E[0]); g = np.random.default_rng(SEED); cut = np.quantile(M.null(R, start, g, 20000), .95); z = (M.null(R, start, g, NZERO) > cut).mean(); top = .05 + 2 * np.sqrt(.05 * .95 * (1 / NZERO + 1 / 20000)); n = 0; w = [np.mean([(np.abs(stats(lag1(M.flip(E, m, g, 50), m, r), vol, start)).max(-1) > cut).mean() for _ in range(NZERO // 50)]) for r in (RHO, -RHO)]
    print(f"[SIM {k[0]:%Y-%m-%d} ถึง {k[-1]:%Y-%m-%d}] {R.shape[1]} ผลตอบแทน · {len(CELL)} ช่อง · เกณฑ์ max|t| {cut:.3f} · ไม่ใส่สัญญาณพบ {z:.4f} (เพดาน {top:.4f}) · ทองสัมพันธ์กับวันก่อน +{RHO} / -{RHO} พบ {w[0]:.4f} / {w[1]:.4f} (เพดาน {CAPR})", flush=True)
    for a, nm in enumerate(NAME):
        p = [np.mean([(np.abs(stats(inject(M.flip(E, m, g, 50), vol, start, a, s / q252), vol, start))[:, a] > cut).mean() for _ in range(N // 50)]) for s, N in zip(SR, NPOW)]; ok = p[SR.index(GATE)] >= .8; n += ok; print(f"{nm}: " + " · ".join(f"{s} ต่อปี พบ {x:.3f}" for s, x in zip(SR, p)) + f" · {'ตอบได้' if ok else 'ตอบไม่ได้'}", flush=True)
    ok = z <= top and max(w) <= CAPR and n > 0; print(f"[sd1 power] {'PASS' if ok else 'FAIL'} · ตอบได้ {n} จาก {len(CELL)}"); print(freeze_line(d) if ok else "หยุด ไม่ test"); return 0 if ok else 1


def test(d):
    yr, R, start, _k = M.load(d); vol = T.vols(R[0] - R[0].mean()); Q = scores(R, vol, start); t = M.observed(R, start); A = M.null(R, start, np.random.default_rng(SEED), 20000); cut = np.quantile(A, .95); p = T.pval(A, np.abs(t).max())
    print(f"max|t| = {np.abs(t).max():.3f} (เกณฑ์ {cut:.3f}) · p = {p:.4f} (สองด้าน · สูงสุดจาก {len(CELL)} ช่อง · สลับ 20,000 ครั้ง) · {'พบ' if p <= .05 else 'ไม่พบ'}\nกำไรต่อความเสี่ยงต่อปีของส่วนที่หักตัวควบคุมแล้ว (หน่วยความผันผวน ก่อนต้นทุน) และช่วง 95% พร้อมกันทุกช่อง:")
    i = T.days(R.shape[1]); Y = yr[i + 2]; h1 = R[0][i + 1]; s0 = first(start)
    for a, (nm, q) in enumerate(zip(NAME, Q)): b, w = interval(q, cut); print(f"{nm}: t {t[a]:+.3f} · p ปรับแล้ว {T.pval(A, abs(t[a])):.4f} · {b:+.3f} · {b - w:+.3f} ถึง {b + w:+.3f}")
    print("บรรยายเท่านั้น (ไม่ใช้ตัดสิน · เครื่องหมายเลือกหลังเห็นผล):")
    for a, ((j, h), nm) in enumerate(zip(CELL, NAME)):
        s = s0[j]; x = signal(F.level(R[j]), rms(R[j]), h, i[s:]); w = np.sign(t[a]) * x / vol[i[s:] - T.V]; turn = np.abs(np.diff(np.r_[0., w])); y = Y[s:]
        print(f"{nm}: ต้นทุนต่อขา " + " · ".join(f"{c * 100:.3f}% = {(w * h1[s:] - c * turn).mean() / (w * h1[s:] - c * turn).std() * q252:+.2f}" for c in (0., .00015, .0005)) + " ต่อปี · t ราย 10 ปี " + " / ".join(f"{tstat(b):+.2f}" for z in (1979, 1989, 1999, 2009) for b in [Q[a][(y >= z) & (y < z + 10)]] if len(b) > 250))


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    ok("ค่าคงที่ตรงกับ card", (SEED, H, CLIP, GATE, SR, NPOW, NZERO, LAG, RHO, CAPR) == (20270701, (1, 5), 2., .8, (.6, .8), (1000, 4000), 10000, 5, .1, .06) and M.SEED == SEED and M.code() == code() != mxcode())
    g = np.random.default_rng(1); n = 3000; R, start = M.fake(g, n, True); E, m = M.center(R, start); vol = T.vols(E[0]); i = T.days(n); c, v = F.level(R), rms(R); k = 700; t = i[k]
    ok("สัญญาณ = ผลรวม h วันล่าสุด ÷ rms 60 วัน ตัดที่ ±2", all(np.isclose(signal(c[j], v[j], h, i)[k], np.clip(R[j, t - h:t].sum() / np.sqrt((R[j, t - 60:t] ** 2).mean() * h), -2, 2)) for j, h in CELL))
    Q = scores(R, vol, start); Z, _X, y = M.parts(R, vol); r = []
    for a, (j, h) in enumerate(CELL): s = first(start)[j]; A = np.c_[np.ones(len(y) - s), Z[s:]]; e = [u - A @ np.linalg.lstsq(A, u, rcond=None)[0] for u in (signal(c[j], v[j], h, i[s:]), y[s:])]; r.append(np.allclose(e[0] * e[1], Q[a]))
    ok("คะแนนทุกช่อง = OLS แยก", all(r)); ok("น้ำมันเริ่มตามวันเริ่มของข้อมูล ตลาดอื่นใช้ครบ", [len(q) for q in Q] == [len(i)] * 8 + [len(i) - start[2]] * 2 and start[2] > 0)
    q = Q[3]; f = np.array([[(max(0, 1 - abs(a - b) / 6)) for b in range(400)] for a in range(400)]); ok("ตัวหารของ t = ผลรวมถ่วงน้ำหนักของทุกคู่วันที่ห่างไม่เกิน 5 วัน", np.isclose(var(q[:400]), q[:400] @ f @ q[:400])); b, w = interval(q, 2.7); ok("ช่วง 95% ไม่คร่อมศูนย์เมื่อและต่อเมื่อ |t| เกินเกณฑ์", np.isclose(b / w, tstat(q) / 2.7) and np.isclose(b, q.mean() / np.sqrt((q ** 2).mean()) * q252))
    P = R.copy(); P[:, t:] = .03; u = [[signal(F.level(x[j]), rms(x[j]), h, i[:k + 1]) for j, h in CELL] for x in (R, P)]; ok("ไม่ใช้ข้อมูลหลังวันตัดสิน", np.array_equal(u[0], u[1])); P = R.copy(); P[0, t] += .01; ok("เว้นหนึ่งวันก่อนเข้า", F.parts(P[0], P[1], vol)[2][k] == y[k] and F.parts(P[0], P[1], vol)[2][k - 1] != y[k - 1])
    B = M.flip(E, m, g, 60); L = lag1(B, m, RHO); ok("แถวตรวจเติมผลทองของวันก่อนวันเดียว ตลาดอื่นคงเดิม", np.allclose(L[:, 0, 1:] - B[:, 0, 1:], RHO * (B[:, 0] - m[0])[:, :-1]) and np.array_equal(L[:, 0, 0], B[:, 0, 0]) and np.array_equal(L[:, 1:], B[:, 1:])); t0 = stats(B, vol, start); ok("ใส่ 0 = ไม่เปลี่ยน", all(np.allclose(inject(B, vol, start, a, 0.), B) for a in (0, 3))); ok("null ใช้สถิติของใบนี้", np.allclose(M.null(R, start, np.random.default_rng(3), 50), np.abs(stats(M.flip(E, m, np.random.default_rng(3), 50), vol, start)).max(-1)))
    for a, nm in enumerate(NAME): w = [(stats(inject(B, vol, start, a, x), vol, start) - t0).mean(0) for x in (.12, -.12)]; ok(f"ใส่ที่ช่อง{nm} ±0.12: t เปลี่ยน {w[0][a]:+.1f} / {w[1][a]:+.1f} และช่องนี้เปลี่ยนมากสุด", w[0][a] > 4.3 and w[1][a] < -4.3 and np.abs(w[0]).argmax() == a)
    print(f"[sd1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 3: M.world(f[0], int(f[1]), int(f[2])); return 0
    if m == "sum" and f:
        import contextlib, io
        b = io.StringIO()
        with contextlib.redirect_stdout(b): r = M.total(f)
        print(b.getvalue().replace("[mx1]", "[sd1]"), end=""); return r
    if m == "power" and len(f) == 1: return power(f[0])
    if m == "test" and len(f) == 2:
        if freeze_line(f[0]) not in open(CARD, encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด SD1-FREEZE ของ code + ข้อมูลชุดนี้ใน card"); return 2
        try: out = open(f[1], "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f[0])
        finally: sys.stdout = keep; out.close()
        print(open(f[1], encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
