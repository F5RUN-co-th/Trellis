#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bd1_big_day — card BD-1: หลังวันที่ทอง ดอลลาร์ ดอกเบี้ย หุ้น หรือน้ำมันเคลื่อนเกิน 1.65 เท่าของปกติ ทองช่วง fixing i+1 ถึง i+1+H ไปทางเดียวกันหรือสวน (H = 1, 5 · รายวัน 1979–2016 · sim) · ข้อมูล การสลับ และโลกจำลอง = mx1_macro_trend.py · rms = sd1_short_daily.py
usage: bd1_big_day.py --selftest | world <out.npz> <seed> <worlds> | sum <npz…> | power <dir> | test <dir> <out.txt>   (dir = ข้อมูลของ MX-1 · test ต้องมีบรรทัด BD1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sd1_short_daily as S
import numpy as np
M, F, T = S.M, S.F, S.T; CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_BD1_big_day.md"); SEED = 20270921; CUT = 1.65; HOLD = (1, 5); GATE = {1: .15, 5: .35}; NPOW = 4000; NNULL = 100000; NZERO = 100000; NRHO = 10000; RHO = .1; CAPR = .06; TREND = .06; sdcode = S.code
CELL = [(j, H) for j in range(5) for H in HOLD]; NAME = [f"{S.MK[j]} ถือ {H} วัน" for j, H in CELL]
def code(): return F.sha((F.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")) + S.F.sha(open(os.path.join(HERE, "sd1_short_daily.py"), "rb").read().replace(b"\r\n", b"\n")) + S.mxcode()).encode())
def freeze_line(d): return "BD1-FREEZE sha256 " + F.sha((code() + "".join(F.sha(open(f, "rb").read()) for f in M.names(d))).encode())
def days(n): return np.arange(max(T.LOOK), n - max(HOLD))          # วันตัดสิน i รู้ราคาถึง i · r[i-1] = ผลตอบแทนที่จบที่ i · ทองเข้าที่ i+1 ออกที่ i+1+H


def events(R, j, s):
    """+1/−1 ในวันที่ตลาด j เคลื่อนเกิน CUT เท่าของ rms 60 วันก่อนหน้า (ไม่รวมวันนั้น) และ 0 วันอื่น · s = วันตัดสินแรกที่ตลาดนั้นมีประวัติครบ"""
    i = days(R.shape[-1]); x = R[..., j, :][..., i - 1]; z = np.sign(x) * (np.abs(x) > CUT * S.rms(R[..., j, :])[..., i - 1 - T.V]); z[..., :s] = 0; return z


def scores(R, vol, start):
    """คะแนนรายวันของแต่ละช่อง (…, 10, วัน) = ทิศของวันแรง × (ผลทองช่วงที่ถือ ÷ ความผันผวนรายวัน − ค่าเฉลี่ยทุกวัน) · บวก = ไปต่อ · ลบ = กลับตัว"""
    i = days(R.shape[-1]); c = F.level(R[..., 0, :]); s0 = S.first(start); E = [events(R, j, s0[j]) for j in range(5)]; Y = {H: (c[..., i + 1 + H] - c[..., i + 1]) / vol[i - T.V] for H in HOLD}
    return np.stack([E[j] * (Y[H] - Y[H].mean(-1, keepdims=True)) for j, H in CELL], -2)


def var(q, H): K = H + 4; return (q ** 2).sum(-1) + 2 * sum((1 - k / (K + 1)) * (q[..., k:] * q[..., :-k]).sum(-1) for k in range(1, K + 1))          # รวมสหสัมพันธ์ H + 4 วัน เพราะการถือซ้อนกัน (Bartlett)
def stats(R, vol, start): Q = scores(R, vol, start); return np.stack([Q[..., a, :].sum(-1) / np.sqrt(var(Q[..., a, :], H)) for a, (_j, H) in enumerate(CELL)], -1)


M.stats, M.code, M.SEED = stats, code, SEED          # null, observed และ world ของ MX-1 เรียกสามชื่อนี้ตอนรัน


def draws(R, start, n):
    """max|t| ของการสลับ n ครั้งที่ใช้ตั้งเกณฑ์ และตัวสุ่มที่เดินต่อจากนั้น · power และ test เรียกที่นี่ที่เดียว เกณฑ์จึงเป็นค่าเดียวกัน"""
    g = np.random.default_rng(SEED); return M.null(R, start, g, n), g


def inject(B, vol, start, a, d):
    """ผลทองช่วงที่ถือหลังวันแรง += d เท่าของความผันผวนรายวัน กระจายเท่ากันทุกวันที่ถือ · ช่องของทองเดินทีละวันเพราะวันแรงเปลี่ยนตามผลที่ใส่"""
    B = B.copy(); j, H = CELL[a]; i = days(B.shape[-1])
    if not j:
        r = B[:, 0]; c = F.level(r ** 2)
        for u in i: x = r[:, u - 1]; r[:, u + 1:u + 1 + H] += (np.sign(x) * (np.abs(x) > CUT * np.sqrt(np.maximum((c[:, u - 1] - c[:, u - 1 - T.V]) / T.V, 1e-12))) * vol[u - T.V] * d / H)[:, None]; c[:, u + 1] = c[:, u] + r[:, u] ** 2
        return B
    z = events(B, j, S.first(start)[j]) * vol[i - T.V] * d / H
    for h in range(H): B[:, 0, i + 1 + h] += z
    return B


def total(files):
    """TREND = เพดานของโลกที่ทองมีแนวโน้ม: ใบนี้ไม่หักแนวโน้ม ช่องของทองจึงมีผลจริงเล็กน้อยในโลกนั้น"""
    Z = [np.load(f) for f in files]
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[bd1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    ok = True
    for k, name in M.KIND: p = np.concatenate([z[k] for z in Z]); n = len(p); b = TREND if k == "p1" else M.ALPHA; fa = (p <= M.ALPHA).mean(); top = b + 2 * np.sqrt(b * (1 - b) / n); ok &= n >= M.MINW and fa <= top; print(f"{name}: พบ {fa:.4f} จาก {n} โลก (เพดาน {top:.4f}) · p เฉลี่ย {p.mean():.3f}")
    print(f"[bd1] {'PASS' if ok else 'FAIL'}"); return 0 if ok else 1


def power(d):
    """ข้อมูลจริงที่สลับเครื่องหมายแล้วเท่านั้น · ไม่พิมพ์ t ของข้อมูลจริง"""
    _yr, R, start, k = M.load(d); E, m = M.center(R, start); vol = T.vols(E[0]); A, g = draws(R, start, NNULL); cut = np.quantile(A, .95); z = (M.null(R, start, g, NZERO) > cut).mean(); top = .05 + 2 * np.sqrt(.05 * .95 * (1 / NZERO + 1 / NNULL)); n = 0
    w = [np.mean([(np.abs(stats(S.lag1(M.flip(E, m, g, 50), m, r), vol, start)).max(-1) > cut).mean() for _ in range(NRHO // 50)]) for r in (RHO, -RHO)]; print(f"[SIM {k[0]:%Y-%m-%d} ถึง {k[-1]:%Y-%m-%d}] {len(days(R.shape[1]))} วันตัดสิน · {len(CELL)} ช่อง · เกณฑ์ max|t| {cut:.3f} · ความละเอียดของการสุ่ม: ไม่ใส่สัญญาณพบ {z:.4f} (เพดาน {top:.4f} · ไม่ใช่หลักฐานว่าสถิติถูก) · ทองสัมพันธ์กับวันก่อน +{RHO} / -{RHO} พบ {w[0]:.4f} / {w[1]:.4f} (เพดาน {CAPR})", flush=True)
    for a, ((_j, H), nm) in enumerate(zip(CELL, NAME)): p = np.mean([(np.abs(stats(inject(M.flip(E, m, g, 50), vol, start, a, GATE[H]), vol, start))[:, a] > cut).mean() for _ in range(NPOW // 50)]); ok = p >= .8; n += ok; print(f"{nm}: {GATE[H]} เท่าต่อครั้ง พบ {p:.3f} · {'ตอบได้' if ok else 'ตอบไม่ได้'}", flush=True)
    ok = z <= top and max(w) <= CAPR and n > 0; print(f"[bd1 power] {'PASS' if ok else 'FAIL'} · ตอบได้ {n} จาก {len(CELL)}"); print(freeze_line(d) if ok else "หยุด ไม่ test"); return 0 if ok else 1


def test(d):
    yr, R, start, _k = M.load(d); vol = T.vols(R[0] - R[0].mean()); Q = scores(R, vol, start); t = M.observed(R, start); A, _g = draws(R, start, NNULL); cut = np.quantile(A, .95); p = T.pval(A, np.abs(t).max()); i = days(R.shape[1]); Y = yr[i + 1]; c = F.level(R[0]); s0 = S.first(start)
    print(f"max|t| = {np.abs(t).max():.3f} (เกณฑ์ {cut:.3f}) · p = {p:.4f} (สองด้าน · สูงสุดจาก {len(CELL)} ช่อง · สลับ {NNULL:,} ครั้ง) · {'พบ' if p <= .05 else 'ไม่พบ'}\nกำไรเฉลี่ยต่อวันแรง (เท่าของความผันผวนรายวัน ก่อนต้นทุน · บวก = ไปต่อ · ลบ = กลับตัว) และช่วง 95% พร้อมกันทุกช่อง:")
    for a, ((j, H), nm) in enumerate(zip(CELL, NAME)): e = events(R, j, s0[j]); n = (e != 0).sum(); b, w = Q[a].sum() / n, cut * np.sqrt(var(Q[a], H)) / n; print(f"{nm}: {n} วันแรง · t {t[a]:+.3f} · p ปรับแล้ว {T.pval(A, abs(t[a])):.4f} · {b:+.3f} · {b - w:+.3f} ถึง {b + w:+.3f}")
    print("บรรยายเท่านั้น (ไม่ใช้ตัดสิน):")
    for a, ((j, H), nm) in enumerate(zip(CELL, NAME)):
        e = events(R, j, s0[j]); u = c[i + 1 + H] - c[i + 1]; u = u - u.mean(); f = lambda k: Q[a][k].sum() / np.sqrt(var(np.where(k, Q[a], 0.), H)); print(f"{nm}: หลังวันขึ้นแรง {(e > 0).sum()} วัน {Q[a][e > 0].mean():+.3f} · หลังวันลงแรง {(e < 0).sum()} วัน {Q[a][e < 0].mean():+.3f} · เฉลี่ยต่อครั้ง {(e * u)[e != 0].mean() * 100:+.3f}% ก่อนต้นทุน · t ราย 10 ปี " + " / ".join(f"{f(k):+.2f}" for z in (1979, 1989, 1999, 2009) for k in [(Y >= z) & (Y < z + 10)] if (e[k] != 0).sum() > 30))


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    ok("ค่าคงที่ตรงกับ card", (SEED, CUT, HOLD, GATE, NPOW, NNULL, NZERO, NRHO, RHO, CAPR, TREND) == (20270921, 1.65, (1, 5), {1: .15, 5: .35}, 4000, 100000, 100000, 10000, .1, .06, .06) and M.SEED == SEED and M.code() == code() != sdcode() and M.stats is stats)
    g = np.random.default_rng(1); n = 3000; R, start = M.fake(g, n, True); E, m = M.center(R, start); vol = T.vols(E[0]); i = days(n); s0 = S.first(start); k = 700; t = i[k]
    z = np.array([[np.sign(R[j, u - 1]) * (abs(R[j, u - 1]) > 1.65 * np.sqrt((R[j, u - 61:u - 1] ** 2).mean())) if q >= s0[j] else 0 for q, u in enumerate(i)] for j in range(5)]); ok("วันแรง = คำนวณแยกทีละวัน", all(np.array_equal(events(R, j, s0[j]), z[j]) for j in range(5)) and min((z != 0).sum(1)) > 30)
    Q = scores(R, vol, start); y = np.array([[R[0, u + 1:u + 1 + H].sum() / np.sqrt((E[0, u - 60:u] ** 2).mean()) for u in i] for H in HOLD]); ok("คะแนนทุกช่อง = คำนวณแยก และทองเข้าที่ i+1 ออกที่ i+1+H", all(np.allclose(Q[a], z[j] * (y[HOLD.index(H)] - y[HOLD.index(H)].mean())) for a, (j, H) in enumerate(CELL)))
    q = Q[3]; f = {H: np.maximum(0, 1 - np.abs(np.subtract.outer(np.arange(len(q)), np.arange(len(q)))) / (H + 5)) for H in HOLD}; ok("ตัวหารของ t = ผลรวมถ่วงน้ำหนักของทุกคู่วันที่ห่างไม่เกิน H + 4 วัน", all(np.isclose(var(q, H), q @ f[H] @ q) for H in HOLD)); ok("น้ำมันไม่มีวันแรงก่อนข้อมูลเริ่ม", start[2] > 0 and not Q[8][:start[2]].any())
    P = R.copy(); P[:, t:] = .03; ok("วันแรงไม่ใช้ข้อมูลหลังวันตัดสิน", all(np.array_equal(events(P, j, s0[j])[:k + 1], z[j][:k + 1]) for j in range(5))); P = R.copy(); P[0, t] += .01; W = scores(P, vol, start); ok("เว้นหนึ่งวันก่อนเข้า", np.allclose((W - Q)[:, k], z[[j for j, _ in CELL], k] * -(P[0, t] - R[0, t]) * np.array([sum(1 / vol[u - T.V] for u in i if u + 1 <= t < u + 1 + H) / len(i) for _j, H in CELL])))
    B = M.flip(E, m, g, 60); t0 = stats(B, vol, start); ok("ใส่ 0 = ไม่เปลี่ยน", all(np.allclose(inject(B, vol, start, a, 0.), B) for a in range(10))); a, u = draws(R, start, 50); b, v = draws(R, start, 50); w = np.random.default_rng(SEED); e = M.null(R, start, w, 50); ok("เกณฑ์ของ power และ test มาจากการสุ่มชุดเดียวกัน และตัวสุ่มเดินต่อ", np.array_equal(a, b) and np.array_equal(a, e) and u.random() == v.random() == w.random() and not np.array_equal(a, M.null(R, start, u, 50))); ok("null ใช้สถิติของใบนี้", np.allclose(M.null(R, start, np.random.default_rng(3), 50), np.abs(stats(M.flip(E, m, np.random.default_rng(3), 50), vol, start)).max(-1)))
    def added(a, d): j, H = CELL[a]; X = inject(B, vol, start, a, d); w = np.zeros_like(X[:, 0]); [np.add.at(w, (slice(None), i + 1 + h), events(X, j, s0[j]) * vol[i - T.V] * d / H) for h in range(H)]; return np.allclose(X[:, 0] - B[:, 0], w, atol=1e-9) and np.array_equal(X[:, 1:], B[:, 1:])
    ok("ผลที่ใส่รวม = d เท่าของความผันผวนต่อวันแรงของข้อมูลหลังใส่ กระจายเท่ากันทุกวันที่ถือ", all(added(a, GATE[H]) for a, (_j, H) in enumerate(CELL)))
    for a, nm in enumerate(NAME): x = 2 * GATE[CELL[a][1]]; w = [(stats(inject(B, vol, start, a, u), vol, start) - t0).mean(0) for u in (x, -x)]; ok(f"ใส่ที่ช่อง{nm} ±{x}: t เปลี่ยน {w[0][a]:+.1f} / {w[1][a]:+.1f} ถูกทิศ และช่องของตลาดนี้เปลี่ยนมากสุด", w[0][a] > 2 and w[1][a] < -2 and np.abs(w[0]).argmax() // 2 == a // 2)
    print(f"[bd1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 3: M.world(f[0], int(f[1]), int(f[2])); return 0
    if m == "sum" and f: return total(f)
    if m == "power" and len(f) == 1: return power(f[0])
    if m == "test" and len(f) == 2:
        if freeze_line(f[0]) not in open(CARD, encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด BD1-FREEZE ของ code + ข้อมูลชุดนี้ใน card"); return 2
        try: out = open(f[1], "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f[0])
        finally: sys.stdout = keep; out.close()
        print(open(f[1], encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
