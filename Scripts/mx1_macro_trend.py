#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mx1_macro_trend — card MX-1: แนวโน้มของดอกเบี้ย หุ้น หรือน้ำมันทายทิศทองวันถัดไปได้เกินกว่าแนวโน้มของทองและดอลลาร์ไหม (รายวัน 1979–2016 · sim) · โครงเดียวกับ fx1_dollar_lead.py
usage: mx1_macro_trend.py --selftest | world <out.npz> <seed> <worlds> | sum <npz…> | look <dir> | power <dir> | test <dir> <out.txt>   (dir = ไฟล์ของ FX-1 และ DGS10.csv NASDAQCOM.csv DCOILWTICO.csv · test ต้องมีบรรทัด MX1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import csv, os, sys
from bisect import bisect_right
from datetime import datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fx1_dollar_lead as F
import numpy as np
T = F.T; CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_MX1_macro_trend.md"); SEED = 20270101; ALPHA = .05; MINW = 1000; SR = (.3, .4, .5, .6); GATE = .6; NPOW = 1000; NZERO = 3000; OWN = .5; q252 = F.q252
MK = {"DGS10": "ดอกเบี้ย", "NASDAQCOM": "หุ้น", "DCOILWTICO": "น้ำมัน"}; FULL = 2; STALE = {"DGS10": 7, "NASDAQCOM": 7, "DCOILWTICO": 14}          # STALE = อายุสูงสุดของค่าล่าสุด (วันปฏิทิน · ช่องว่างจริงของน้ำมันในปี 1999 ยาวกว่าวันหยุด) · FULL = จำนวนตลาดแรกที่มีข้อมูลเต็มช่วงและต้องผ่านด่านความไว
def code(): return F.sha((F.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")) + F.code()).encode())
def names(d): return F.names(d) + [os.path.join(d, k + ".csv") for k in MK]
def freeze_line(d): return "MX1-FREEZE sha256 " + F.sha((code() + "".join(F.sha(open(f, "rb").read()) for f in names(d))).encode())


def asof(f, days, log, top):
    """ค่าล่าสุดที่มี ณ วันนั้น (วันที่ไม่มีค่าใช้ค่าก่อนหน้า ไม่เกิน top วัน) · ก่อนค่าแรก = nan · คืนอายุของค่าด้วย"""
    r = [(datetime.strptime(a, "%Y-%m-%d"), float(b)) for a, b in list(csv.reader(open(f, encoding="utf-8")))[1:] if b.strip() not in ("", ".")]; k = [a for a, _ in r]; assert k == sorted(set(k)) and all(b > 0 for _, b in r), f"{f}: วันซ้ำ ไม่เรียง หรือค่าไม่เป็นบวก"
    j = [bisect_right(k, t) - 1 for t in days]; old = np.array([(t - k[i]).days if i >= 0 else 0 for t, i in zip(days, j)]); assert old.max() <= top, f"{f}: ค่าค้าง {old.max()} วัน"; v = np.array([r[i][1] if i >= 0 else np.nan for i in j]); return (np.log(v) if log else v), old


def load(d):
    """แถว: ทอง ดอลลาร์ แล้วตาม MK (ผลต่างรายวัน · ดอกเบี้ยเป็นหน่วยจุด ที่เหลือเป็น log) · start = ผลต่างแรกที่ใช้ได้ของแต่ละตลาด"""
    yr, lg, ld, _l, k = F.load(d); X = [asof(os.path.join(d, n + ".csv"), k, n != "DGS10", STALE[n])[0] for n in MK]; start = [int(np.isnan(x).sum()) for x in X]; assert start[:FULL] == [0] * FULL; return yr, np.nan_to_num(np.diff(np.stack([lg, ld] + X), axis=-1)), start, k


def look(d):
    """ตรวจว่าโหลดไฟล์จริงได้ก่อนเริ่มงานยาว · ไม่คำนวณสถิติของกติกา"""
    yr, R, start, k = load(d); print(f"[look] {R.shape[1]} ผลตอบแทน {k[0]:%Y-%m-%d} ถึง {k[-1]:%Y-%m-%d} · แถว {R.shape[0]}")
    for n, s in zip(MK, start): old = asof(os.path.join(d, n + ".csv"), k, False, STALE[n])[1]; print(f"{n}: เริ่ม {k[s]:%Y-%m-%d} · วันที่ใช้ค่าเก่า {(old > 0).sum()} · เกิน 7 วัน {[f'{k[i]:%Y-%m-%d} ({old[i]})' for i in np.flatnonzero(old > 7)]}")
    return 0


def center(R, start):
    m = np.stack([np.where(np.arange(R.shape[1]) >= s, r[s:].mean(), 0.) for r, s in zip(R, [0, 0] + list(start))]); return R - m, m


def parts(R, vol):
    """Z = ตัวควบคุม (แนวโน้มทองสามหน้าต่าง + แนวโน้มดอลลาร์) · X = แนวโน้มของแต่ละตลาด (ค่าเฉลี่ยเครื่องหมายสามหน้าต่าง) · y = ผลตอบแทนทองของวันที่ถือ หารความผันผวน"""
    D, G, y = F.parts(R[..., 0, :], R[..., 1, :], vol); i = T.days(R.shape[-1]); return np.concatenate([G, D[..., None]], -1), np.stack([F.signs(F.level(R[..., 2 + j, :]), i).mean(-1) for j in range(R.shape[-2] - 2)], -1), y


def stats(R, vol, start):
    """t ของแต่ละตลาด บนวันที่ตลาดนั้นมีประวัติครบ 250 วัน (วันตัดสินตัวที่ k ใช้ผลต่างตั้งแต่ตัวที่ k)"""
    Z, X, y = parts(R, vol); return np.stack([F.stat(X[..., s:, j], Z[..., s:, :], y[..., s:]) for j, s in enumerate(start)], -1)


def flip(E, m, g, B): return E * F.flips(g, B, E.shape[1])[:, None] + m
def null(R, start, g, n):
    """สลับเครื่องหมายทุกตลาดของวันเดียวกันพร้อมกัน → max|t| ของแต่ละครั้ง · คงความสัมพันธ์วันเดียวกัน ขนาดรายวัน และแนวโน้มเฉลี่ย"""
    E, m = center(R, start); vol = T.vols(E[0]); return np.concatenate([np.abs(stats(flip(E, m, g, min(50, n - k)), vol, start)).max(-1) for k in range(0, n, 50)])


def observed(R, start): return stats(R, T.vols(R[0] - R[0].mean()), start)


def inject(R, vol, start, j, rho):
    """ผลตอบแทนทองของวันที่ถือ += rho × ความผันผวน × (ส่วนของแนวโน้มตลาด j ที่ไม่อยู่ในตัวควบคุม ปรับเป็นขนาด 1) · แนวโน้มทองคิดจากราคาที่มีผลนั้นแล้ว"""
    R = R.copy(); r = R[:, 0]; s = start[j]; Z, X, y = parts(R, vol); b, (u, _e) = F.clear(Z[:, s:], X[:, s:, j], y[:, s:]); b = b[..., 0].mean(0); sd = np.sqrt((u ** 2).mean()); c = F.level(r); i0 = T.days(r.shape[1])
    for k in range(s, len(i0)): i = i0[k]; x = (X[:, k, j] - b[0] - F.signs(c, np.array([i]))[:, 0] @ b[1:4] - Z[:, k, 3] * b[4]) / sd; r[:, i + 1] += rho * vol[i - T.V] * x; c[:, i + 2] = c[:, i + 1] + r[:, i + 1]
    return R


def fake(g, n, tie):
    """โลกจำลอง: ทองกับดอลลาร์จาก F.pair · สามตลาดมีความผันผวนเกาะกลุ่ม corr วันเดียวกันกับทอง −0.2 / 0 / +0.2 เมื่อ tie · น้ำมันเริ่มช้ากว่าราว 7 ปี"""
    a, b = F.pair(g, n); z = (a - a.mean()) / a.std(); X = [c * z + np.sqrt(1 - c * c) * (lambda v: (v - 2e-4) / v.std())(T.garch(g, n)) for c in ((-.2, 0., .2) if tie else (0., 0., 0.))]; R = np.stack([a, b] + [x * .01 for x in X]); start = [0, 0, 1800 * n // 9500]; R[4, :start[2]] = 0; return R, start


def own(R, j, sr):
    """ใส่แนวโน้มของตัวเองให้แถว j"""
    R = R.copy(); m = R[j].mean(); R[j] = T.inject((R[j] - m)[None], m, sr / q252)[0][0]; return R


KIND = (("p0", "ไม่มีอะไรให้ทำนาย"), ("p1", f"ทองมีแนวโน้มของตัวเอง {OWN} ต่อปี"), ("p2", f"ดอกเบี้ยและหุ้นมีแนวโน้มของตัวเอง {2 * OWN} ต่อปี ไม่เกี่ยวกับทอง"))
def world(path, seed, W):
    P = {k: [] for k, _ in KIND}
    for w in range(W):
        g = np.random.default_rng([seed, w]); R, s = fake(g, 9500, True); Q, _s = fake(g, 9500, False)
        for k, A in (("p0", R), ("p1", own(R, 0, OWN)), ("p2", own(own(Q, 2, 2 * OWN), 3, 2 * OWN))): P[k].append(T.pval(null(A, s, g, 200), np.abs(observed(A, s)).max()))
    np.savez(path, code=code(), seed=seed, **P); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[mx1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    ok = True
    for k, name in KIND: p = np.concatenate([z[k] for z in Z]); n = len(p); fa = (p <= ALPHA).mean(); top = ALPHA + 2 * np.sqrt(ALPHA * (1 - ALPHA) / n); ok &= n >= MINW and fa <= top; print(f"{name}: พบ {fa:.4f} จาก {n} โลก (เพดาน {top:.4f}) · p เฉลี่ย {p.mean():.3f}")
    print(f"[mx1] {'PASS' if ok else 'FAIL'}"); return 0 if ok else 1


def power(d):
    """ข้อมูลจริงที่สลับเครื่องหมายแล้วเท่านั้น · ไม่พิมพ์ t ของข้อมูลจริง"""
    yr, R, start, k = load(d); E, m = center(R, start); vol = T.vols(E[0]); g = np.random.default_rng(SEED); cut = np.quantile(null(R, start, g, 4000), 1 - ALPHA); z = np.mean([(np.abs(stats(flip(E, m, g, 100), vol, start)).max(-1) > cut).mean() for _ in range(NZERO // 100)]); top = .05 + 2 * np.sqrt(.05 * .95 / NZERO); ok = z <= top
    print(f"[SIM {k[0]:%Y-%m-%d} ถึง {k[-1]:%Y-%m-%d}] {R.shape[1]} ผลตอบแทน · ตลาดเริ่มใช้ได้ {[f'{n} {k[s]:%Y-%m-%d}' for n, s in zip(MK.values(), start)]} · corr วันเดียวกันกับทอง {[round(float(np.corrcoef(R[0, s:], R[2 + j, s:])[0, 1]), 2) for j, s in enumerate(start)]} · เกณฑ์ max|t| {cut:.2f} · ไม่ใส่สัญญาณพบ {z:.3f} (เพดาน {top:.3f})", flush=True)
    for j, n in enumerate(MK.values()):
        h = [np.mean([(np.abs(stats(inject(flip(E, m, g, 100), vol, start, j, s / q252), vol, start)).max(-1) > cut).mean() for _ in range(NPOW // 100)]) for s in SR]; ok &= j >= FULL or h[SR.index(GATE)] >= .8; print(f"{n}: " + " · ".join(f"{s} ต่อปี พบ {x:.3f}" for s, x in zip(SR, h)), flush=True)
    print(freeze_line(d) if ok else f"หยุด ไม่ test: ความไวของดอกเบี้ยหรือหุ้นที่ {GATE} ไม่ถึง 80% หรือแถวไม่ใส่สัญญาณเกินเพดาน"); return 0 if ok else 1


def slope(d, e, x):
    """ผลเปลี่ยนตาม x แบบเส้นตรงไหม (se แบบ robust) → t"""
    x = (x - x.mean()) / x.std(); Z = np.c_[d, d * x]; b, *_ = np.linalg.lstsq(Z, e, rcond=None); u = (Z * (e - Z @ b)[:, None]); A = np.linalg.inv(Z.T @ Z); return float(b[1] / (A @ (u.T @ u) @ A)[1, 1] ** .5)


def test(d):
    yr, R, start, _k = load(d); t = observed(R, start); M = null(R, start, np.random.default_rng(SEED), 20000); p = T.pval(M, np.abs(t).max()); print(f"max|t| = {np.abs(t).max():.3f} · p = {p:.4f} (สองด้าน · สูงสุดจาก {len(MK)} ตลาด · สลับ 20,000 ครั้ง) · {'พบ' if p <= ALPHA else 'ไม่พบ'}")
    for n, x in zip(MK.values(), t): print(f"{n}: t {x:+.3f} · p ปรับแล้ว {T.pval(M, abs(x)):.4f}")
    vol = T.vols(R[0] - R[0].mean()); Z, X, y = parts(R, vol); i = T.days(R.shape[1]); Y = yr[i + 2]; h = R[0][i + 1]; print("บรรยายเท่านั้น (ไม่ใช้ตัดสิน):")
    for j, (n, s) in enumerate(zip(MK.values(), start)):
        x, z, v, o = X[s:, j], Z[s:], y[s:], R[2 + j][i + 1][s:]; _b, (a, e) = F.clear(z, x, v); lv = F.level(R[2 + j]); print(f"{n}: t ไม่หักตัวควบคุม {T.stat(x, v):+.2f} · t ไม่หารความผันผวน {F.stat(x, z, h[s:]):+.2f} · หน้าต่าง 20/60/250 {[round(float(F.stat(F.signs(lv, i)[s:, q], z, v)), 2) for q in range(3)]} · แนวโน้มต่อตัวเอง t {T.stat(x, o):+.2f} · ผลเปลี่ยนตามเวลาแบบเส้นตรง t {slope(a, e, np.arange(len(a)) * 1.):+.2f}")
        print("   ราย 5 ปี: " + " · ".join(f"{q} {F.stat(x[w], z[w], v[w]):+.2f}" for q in range(1980, 2020, 5) for w in [(Y[s:] >= q) & (Y[s:] < q + 5)] if w.sum() > 250))
        w = np.sign(t[j]) * x; turn = np.abs(np.diff(np.r_[0., w])); print("   กำไรต่อความเสี่ยงต่อปี [ดิบ] ตามเครื่องหมายที่พบ (เลือกทิศหลังเห็นผล): " + " · ".join(f"ต้นทุน {c * 100:.2f}% = {(w * h[s:] - c * turn).mean() / (w * h[s:] - c * turn).std() * q252:+.3f}" for c in (0., .0003, .0010)))


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    g = np.random.default_rng(1); n = 3000; R, start = fake(g, n, True); E, m = center(R, start); vol = T.vols(E[0]); Z, X, y = parts(R, vol); i = T.days(n); k = 900; c = [F.level(r) for r in R]
    ok("แนวโน้มของแต่ละตลาด = ค่าเฉลี่ยเครื่องหมายสามหน้าต่าง", all(np.isclose(X[k, j], np.mean([np.sign(c[2 + j][i[k]] - c[2 + j][i[k] - L]) for L in T.LOOK])) for j in range(3)))
    Q = R.copy(); Q[:, i[k]:] = .03; Z2, X2, _y = parts(Q, vol); ok("สัญญาณและตัวควบคุมไม่ใช้ข้อมูลหลังวันตัดสิน", np.array_equal(Z[:k + 1], Z2[:k + 1]) and np.array_equal(X[:k + 1], X2[:k + 1]) and not np.array_equal(X, X2))
    s = start[2]; A = np.c_[np.ones(len(y) - s), Z[s:]]; r = [v - A @ np.linalg.lstsq(A, v, rcond=None)[0] for v in (X[s:, 2], y[s:])]; q = r[0] * r[1]; t = observed(R, start); ok("น้ำมันใช้เฉพาะวันที่มีประวัติครบ · หักตัวควบคุม = OLS", np.isclose(t[2], q.sum() / np.sqrt((q ** 2).sum())) and i[s] - max(T.LOOK) == s)
    u = []
    for v in (5., -5.): W = R.copy(); W[4, s] += v; u.append(parts(W, vol)[1][s, 2])
    ok("ผลต่างแรกของน้ำมันอยู่ในหน้าต่าง 250 วันของวันแรกที่ใช้ และไม่อยู่ในหน้าต่างสั้น", np.isclose(u[0] - u[1], 2 / 3)); ok("ก่อนน้ำมันเริ่ม ค่าหลังหักเฉลี่ยยังเป็น 0", (E[4, :s] == 0).all() and (m[4, :s] == 0).all() and np.allclose(E + m, R))
    f = flip(E, m, g, 3) - m; ok("สลับพร้อมกันทุกตลาดในวันเดียวกัน", np.allclose((f[0, 0] * f[0, 1:]), E[0] * E[1:]) and np.allclose(np.abs(f), np.abs(E)))
    B = flip(E, m, g, 60); t0 = stats(B, vol, start); ok("ใส่ 0 = ไม่เปลี่ยน", np.allclose(inject(B, vol, start, 0, 0.), B))
    for j, nm in enumerate(MK.values()): u = stats(inject(B, vol, start, j, .12), vol, start) - t0; ok(f"ใส่สัญญาณที่{nm} 0.12 ต่อวัน: t เปลี่ยน {np.round(u.mean(0), 1)}", u.mean(0)[j] > 3 and all(abs(u.mean(0)[q]) < 1 for q in range(3) if q != j))
    print(f"[mx1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 3: world(f[0], int(f[1]), int(f[2])); return 0
    if m == "sum" and f: return total(f)
    if m == "look" and len(f) == 1: return look(f[0])
    if m == "power" and len(f) == 1: return power(f[0])
    if m == "test" and len(f) == 2:
        if freeze_line(f[0]) not in open(CARD, encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด MX1-FREEZE ของ code + ข้อมูลชุดนี้ใน card"); return 2
        try: out = open(f[1], "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f[0])
        finally: sys.stdout = keep; out.close()
        print(open(f[1], encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
