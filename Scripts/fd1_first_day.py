#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fd1_first_day — card FD-1: ผลตอบแทน 1 หรือ 5 วันล่าสุดของทองเอง ทายทิศทองช่วง fixing วัน i ถึง i+1 (วันแรก ไม่เว้นวัน) ได้เกินกว่าแนวโน้ม 20/60/250 วันไหม (รายวัน 1979–2017 · sim) · นิยาม = Research/find/fd1_feasible.py ใน commit b019d3a · ข้อมูลและการสลับ = td1_daily_trend.py
usage: fd1_first_day.py --selftest | world <out.npz> <seed> <worlds> | sum <npz…> | power <fix.csv> | test <fix.csv> <out.txt>   (test ต้องมีบรรทัด FD1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fx1_dollar_lead as F
import numpy as np
T = F.T; CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_FD1_first_day.md"); SEED = 20270802; H = (1, 5); CLIP = 2.; SR = (.4, .5, .6, .7); GATE = .6; NPOW = 4000; NZERO = 10000; MINW = 1000; OWN = .5; q252 = F.q252
NAME = [f"ทอง {h} วัน" for h in H]
def code(): return F.sha((F.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")) + F.code()).encode())
def freeze_line(f): return "FD1-FREEZE sha256 " + F.sha((code() + F.sha(open(f, "rb").read())).encode())


def rms(r): c = F.level(r ** 2); return np.sqrt(np.maximum((c[..., T.V:] - c[..., :-T.V]) / T.V, 1e-12))          # ตัวที่ j = ขนาดของผลตอบแทน j .. j+V-1
def signal(c, v, h, i): return np.clip((c[..., i] - c[..., i - h]) / (v[..., i - T.V] * np.sqrt(h)), -CLIP, CLIP)          # c[i] = ราคา fixing วัน i · ใช้ผลตอบแทนถึง i-1 ในดัชนีของ r


def scores(R, vol):
    """คะแนนรายวันของสองช่อง (2, …, วัน) = ส่วนของสัญญาณ × ส่วนของผลทองช่วง i ถึง i+1 (= R[i]) หลังหักค่าเฉลี่ยและแนวโน้มทองสามหน้าต่าง"""
    i = T.days(R.shape[-1]); c, v = F.level(R), rms(R); _b, u = F.clear(F.signs(c, i), *[signal(c, v, h, i) for h in H], R[..., i] / vol[i - T.V]); return u[:-1] * u[-1]


def stats(R, vol): q = scores(R, vol); return np.moveaxis(q.sum(-1) / np.sqrt((q ** 2).sum(-1)), 0, -1)
def flip(e, m, g, B): return e * F.flips(g, B, len(e)) + m
def null(r, g, n): m = r.mean(); e = r - m; vol = T.vols(e); return np.concatenate([np.abs(stats(flip(e, m, g, min(50, n - k)), vol)).max(-1) for k in range(0, n, 50)])
def observed(r): return stats(r, T.vols(r - r.mean()))
def interval(q, cut): u = q252 / np.sqrt(len(q)); return q.sum() / np.sqrt((q ** 2).sum()) * u, cut * u          # (ค่ากลาง, ครึ่งช่วง) เป็นกำไรต่อความเสี่ยงต่อปีของคะแนนหลังหักตัวควบคุม


def inject(B, vol, h, rho):
    """ผลทองช่วง i ถึง i+1 += rho × ความผันผวน × สัญญาณ ÷ sd · h = None ใส่แนวโน้มสามหน้าต่างแทน (ต้องไม่ถูกพบ) · เดินทีละวันเพราะสัญญาณเปลี่ยนตามผลที่ใส่"""
    B = B.copy(); c, v = F.level(B), rms(B); i = T.days(B.shape[-1]); f = (lambda i: T.signal(c, i)) if h is None else (lambda i: signal(c, v, h, i)); sd = f(i).std()
    for t in i: B[:, t] += rho * vol[t - T.V] * f(np.array([t]))[:, 0] / sd; c[:, t + 1] = c[:, t] + B[:, t]
    return B


def world(path, seed, W):
    """p0 = ทำนายไม่ได้ · p1 = ทองมีแนวโน้ม 20/60/250 วันของตัวเอง OWN ต่อปี แต่ผลตอบแทนล่าสุดไม่บอกอะไรเพิ่ม"""
    p = [[], []]
    for w in range(W):
        g = np.random.default_rng([seed, w]); r = T.garch(g, 9706); m = r.mean(); vol = T.vols(r - m)
        for a, x in enumerate((r, inject(r[None], vol, None, OWN / q252)[0])): p[a].append(T.pval(null(x, g, 200), np.abs(observed(x)).max()))
    np.savez(path, p=p, code=code(), seed=seed); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[fd1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    p = np.concatenate([z["p"] for z in Z], 1); n = p.shape[1]; top = .05 + 2 * np.sqrt(.05 * .95 / n); fa = (p <= .05).mean(1); ok = n >= MINW and (fa <= top).all()
    for nm, x, q in zip(("ทำนายไม่ได้", f"ทองมีแนวโน้มของตัวเอง {OWN} ต่อปี"), fa, p): print(f"{nm}: พบ {x:.4f} จาก {n} โลก (เพดาน {top:.4f}) · p เฉลี่ย {q.mean():.3f}")
    print(f"[fd1] {'PASS' if ok else 'FAIL'}"); return 0 if ok else 1


def power(f):
    """ข้อมูลจริงที่สลับเครื่องหมายแล้วเท่านั้น · ไม่พิมพ์ t ของข้อมูลจริง"""
    _yr, lp = T.load(f); r = np.diff(lp); m = r.mean(); e = r - m; vol = T.vols(e); g = np.random.default_rng(SEED); cut = np.quantile(null(r, g, 20000), .95); z = (null(r, g, NZERO) > cut).mean(); top = .05 + 2 * np.sqrt(.05 * .95 * (1 / NZERO + 1 / 20000)); n = 0
    print(f"[SIM 1979–2017] {len(r)} ผลตอบแทน · {len(NAME)} ช่อง · เกณฑ์ max|t| {cut:.3f} · ไม่ใส่สัญญาณพบ {z:.4f} (เพดาน {top:.4f})", flush=True)
    for a, h in enumerate(H): p = [np.mean([(np.abs(stats(inject(flip(e, m, g, 50), vol, h, s / q252), vol))[:, a] > cut).mean() for _ in range(NPOW // 50)]) for s in SR]; ok = p[SR.index(GATE)] >= .8; n += ok; print(f"{NAME[a]}: " + " · ".join(f"{s} ต่อปี พบ {x:.3f}" for s, x in zip(SR, p)) + f" · {'ตอบได้' if ok else 'ตอบไม่ได้'}", flush=True)
    ok = z <= top and n > 0; print(f"[fd1 power] {'PASS' if ok else 'FAIL'} · ตอบได้ {n} จาก {len(NAME)}"); print(freeze_line(f) if ok else "หยุด ไม่ test"); return 0 if ok else 1


def test(f):
    yr, lp = T.load(f); r = np.diff(lp); vol = T.vols(r - r.mean()); Q = scores(r, vol); t = observed(r); A = null(r, np.random.default_rng(SEED), 20000); cut = np.quantile(A, .95); p = T.pval(A, np.abs(t).max()); i = T.days(len(r)); Y = yr[i + 1]; c, v = F.level(r), rms(r)
    print(f"max|t| = {np.abs(t).max():.3f} (เกณฑ์ {cut:.3f}) · p = {p:.4f} (สองด้าน · สูงสุดจาก {len(NAME)} ช่อง · สลับ 20,000 ครั้ง) · {'พบ' if p <= .05 else 'ไม่พบ'}\nกำไรต่อความเสี่ยงต่อปีของส่วนที่หักตัวควบคุมแล้ว (หน่วยความผันผวน ก่อนต้นทุน) และช่วง 95% พร้อมกันสองช่อง:")
    for a, nm in enumerate(NAME): b, w = interval(Q[a], cut); print(f"{nm}: t {t[a]:+.3f} · p ปรับแล้ว {T.pval(A, abs(t[a])):.4f} · {b:+.3f} · {b - w:+.3f} ถึง {b + w:+.3f}")
    print("บรรยายเท่านั้น (ไม่ใช้ตัดสิน · เครื่องหมายเลือกหลังเห็นผล):")
    for a, h in enumerate(H): w = np.sign(t[a]) * signal(c, v, h, i) / vol[i - T.V]; turn = np.abs(np.diff(np.r_[0., w])); print(f"{NAME[a]}: ต้นทุนต่อขา " + " · ".join(f"{k * 100:.3f}% = {(w * r[i] - k * turn).mean() / (w * r[i] - k * turn).std() * q252:+.2f}" for k in (0., .00015, .0005)) + " ต่อปี · t ราย 10 ปี " + " / ".join(f"{q.sum() / np.sqrt((q ** 2).sum()):+.2f}" for z in (1979, 1989, 1999, 2009) for q in [Q[a][(Y >= z) & (Y < z + 10)]]))


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    ok("ค่าคงที่ตรงกับ card", (SEED, H, CLIP, GATE, SR, NPOW, NZERO, MINW, OWN) == (20270802, (1, 5), 2., .6, (.4, .5, .6, .7), 4000, 10000, 1000, .5))
    g = np.random.default_rng(1); n = 3000; r = T.garch(g, n); m = r.mean(); e = r - m; vol = T.vols(e); i = T.days(n); c, v = F.level(r), rms(r); k = 700; t = i[k]
    ok("สัญญาณ = ผลรวม h วันล่าสุด ÷ rms 60 วัน ตัดที่ ±2", all(np.isclose(signal(c, v, h, i)[k], np.clip(r[t - h:t].sum() / np.sqrt((r[t - 60:t] ** 2).mean() * h), -2, 2)) for h in H))
    y = r[i] / np.array([np.sqrt((e[j - 60:j] ** 2).mean()) for j in i]); Z = np.c_[np.ones(len(i)), [[np.sign(r[j - L:j].sum()) for L in T.LOOK] for j in i]]; Q = scores(r, vol); w = [u - Z @ np.linalg.lstsq(Z, u, rcond=None)[0] for u in (*[signal(c, v, h, i) for h in H], y)]; ok("คะแนนสองช่อง = OLS แยก และผลที่ถือ = วันแรกหลังสัญญาณ", all(np.allclose(w[a] * w[-1], Q[a]) for a in range(2)))
    P = r.copy(); P[t:] = .03; ok("สัญญาณไม่ใช้ข้อมูลหลังวันตัดสิน", all(np.array_equal(signal(F.level(P), rms(P), h, i[:k + 1]), signal(c, v, h, i[:k + 1])) for h in H)); b, h95 = interval(Q[0], 2.2); ok("ช่วง 95% ไม่คร่อมศูนย์เมื่อและต่อเมื่อ |t| เกินเกณฑ์", np.isclose(b / h95, observed(r)[0] / 2.2))
    B = flip(e, m, g, 60); t0 = stats(B, vol); ok("ใส่ 0 = ไม่เปลี่ยน", all(np.allclose(inject(B, vol, h, 0.), B) for h in H)); ok("null = max|t| ของผลสลับ", np.allclose(null(r, np.random.default_rng(3), 50), np.abs(stats(flip(e, m, np.random.default_rng(3), 50), vol)).max(-1)))
    for a, h in enumerate(H): d = [(stats(inject(B, vol, h, x), vol) - t0).mean(0) for x in (.12, -.12)]; ok(f"ใส่ที่ช่อง{NAME[a]} ±0.12: t เปลี่ยน {d[0][a]:+.1f} / {d[1][a]:+.1f} และช่องนี้เปลี่ยนมากสุด", d[0][a] > 4.3 and d[1][a] < -4.3 and np.abs(d[0]).argmax() == a)
    d = (stats(inject(B, vol, None, .12), vol) - t0).mean(0); ok(f"แนวโน้มที่ใส่แรงถูกหักออก: t เปลี่ยน {d[0]:+.2f} / {d[1]:+.2f}", np.abs(d).max() < 1)
    print(f"[fd1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 3: world(f[0], int(f[1]), int(f[2])); return 0
    if m == "sum" and f: return total(f)
    if m == "power" and len(f) == 1: return power(f[0])
    if m == "test" and len(f) == 2:
        if freeze_line(f[0]) not in open(CARD, encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด FD1-FREEZE ของ code + ข้อมูลชุดนี้ใน card"); return 2
        try: out = open(f[1], "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f[0])
        finally: sys.stdout = keep; out.close()
        print(open(f[1], encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
