#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tk1_tokyo — card TK-1: ช่วงตลาดโตเกียว (ตัดสินใจ 02:15–05:45 เวลา server) USDJPY, EURUSD หรือเงินขยับเกินกว่าที่ทองอธิบายได้ใน 5 หรือ 15 นาทีล่าสุด แล้วทองไปทางไหนใน 60 / 240 นาที
การคำนวณทั้งหมด = lg1_lead และ fl1_fx_lead (ไม่แก้ไฟล์) · เปลี่ยนเฉพาะเวลา ตลาด การถือ ตัวแปรทองที่หัก seed card และบรรทัด freeze
usage: tk1_tokyo.py --selftest | merge <fx.npz> <ag.npz> <out.npz> | power | leak | world | sum | test   อาร์กิวเมนต์เหมือน lg1_lead โดยใช้ไฟล์ที่ได้จาก merge"""
import contextlib, io, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import fl1_fx_lead as F1
V = F1.V; D = V.D; MK = ("USDJPY", "EURUSD", "XAGUSD"); TH = ("USDJPY", "EURUSD", "เงิน"); FLCODE = F1.code; F1.PAIR = MK
V.CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_TK1_tokyo.md"); V.SEED = 20270315; V.WSEED = (20270321, 20270322, 20270323)
V.GRID = np.arange(135, 346, 15); V.WINS = (("02:15–05:45", slice(0, 15)),); V.MS = (60, 240); V.NEED = .04; V.RHO = (.02, .03, .04, .05)
V.GOLD = ("1", "3", "5", "10", "15", "30", "60", "ตั้งแต่ 01:00"); V.EXTRA = ("2", "7", "12", "20", "45", "|5|")   # ทองเริ่ม 01:00 จึงไม่มีตัวแปรย้อนหลังเกิน 60 นาที
BIG = ("2013.04.15", "2013.04.16", "2016.06.24", "2016.11.09")   # วันที่ครองน้ำหนักของบางช่อง เลือกจากขนาดเท่านั้น ก่อนเห็นทิศ · ใช้ในแถวอธิบาย
V.CELLS = [(2 * p + k, m, 0) for p in range(3) for k in range(2) for m in range(2)]; V.NAME = [f"{TH[k // 2]} {V.KS[k % 2]} น. → ทอง {V.MS[m]} น." for k, m, _w in V.CELLS]


def code(): return D.sha((FLCODE() + D.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n"))).encode())
def freeze_line(z, files): return "TK1-FREEZE sha256 " + D.sha((code() + "".join(D.sha(open(f, "rb").read()) for f in (z, *files))).encode())
def merge(fx, ag, out): a, b = np.load(fx), np.load(ag); np.savez(out, **{f"{s}_{k}": (b if s == "XAGUSD" else a)[f"{s}_{k}"] for s in MK for k in "tp"}); print(out, D.sha(open(out, "rb").read())); return 0


def load(z, files):
    """อ่านทีละตลาดด้วย fl1_fx_lead.LOAD → S = (USDJPY, EURUSD, เงิน)"""
    a = np.load(z); o = []
    with tempfile.TemporaryDirectory() as w:
        for s in MK: q = os.path.join(w, s + ".npz"); np.savez(q, XAGUSD_t=a[s + "_t"], XAGUSD_p=a[s + "_p"]); o.append(F1.LOAD(q, files))
    assert all(np.array_equal(o[0]["G"], x["G"], equal_nan=True) for x in o); return {**o[0], "S": tuple(x["S"] for x in o)}


def feats(G, S):
    """ตัวแปร 6 = USDJPY 5, 15 · EURUSD 5, 15 · เงิน 5, 15 · เหตุการณ์ต้องมีครบทั้งสามตลาด"""
    R = [F1.FEATS(G, s) for s in S]; F = np.concatenate([r[0] for r in R], 2); ok = np.isfinite(F).all(2)[..., None]; return [np.where(ok, v, np.nan) for v in (F, R[0][1], R[0][2])]


def leak(z, files):
    """เหมือน lg1_lead.leak แต่มีตัวแปร 6 ตัว"""
    d, A, _B, Y, Z, _c = V.prepare(z, files); T, _n = V.parts(A, Y); g = np.random.default_rng(V.SEED + 1); c = np.quantile(D.null(T, g, V.NTEST), .95); bad = 0
    for j, q in enumerate(V.GOLD + V.EXTRA): f = np.mean(np.concatenate([np.abs(t).max(1) > c for t in V.shifted(T, V.inject(np.repeat(Z[..., j:j + 1], 6, 2), A, Y, V.LEAK), g, V.NLEAK)])); bad += f > V.CAP_LEAK; print(f"ทอง {q} น.: พบผิด {f:.4f}{' ✗' if f > V.CAP_LEAK else ''}")
    print(f"[leak] {'FAIL' if bad else 'PASS'} · เพดาน {V.CAP_LEAK} · {V.NLEAK} ครั้งต่อตัว"); return 1 if bad else 0


def cells12(f):
    """ข้อความของ lg1_lead เขียนจำนวนช่องเป็น 18 ตายตัว → 12"""
    def run(z, files):
        b = io.StringIO()
        with contextlib.redirect_stdout(b): r = f(z, files)
        t = b.getvalue(); assert t.count("18 ช่อง") == 1; print(t.replace("18 ช่อง", "12 ช่อง").replace("จาก 18", "จาก 12"), end=""); return r
    return run


def days(files):
    """วันที่ใช้จริงตามลำดับเดียวกับ lg1_lead.load (≥ FULL แท่ง แล้วตัด 14 วันแรก)"""
    c = {}
    for f in files:
        for x in open(f, encoding="utf-8"): c[x[:10]] = c.get(x[:10], 0) + 1
    return [q for q in sorted(c) if c[q] >= V.FULL][14:]


def extra(z, files):
    """แถวอธิบายที่กำหนดก่อนเห็นผล ไม่ใช้ตัดสิน: ตัดวันใหญ่ · เว้น 5 นาที · ผลคิดจากราคากลางของทอง → (ชื่อแถว, t 12 ช่อง, corr 12 ช่อง)"""
    d, A, _B, Y, _Z, _c = V.prepare(z, files); q = days(files); assert len(q) == len(Y); k = ~np.isin(q, BIG); mid = np.log(np.exp(d["G"]) + d["sp"] / 2)
    for n, a, y in ((f"ตัด {(~k).sum()} วันใหญ่", A[k], Y[k]), ("เว้น 5 นาที", A, V.outcome(d["G"], d["R"], 5)), ("ราคากลางของทอง", A, V.outcome(mid, d["R"]))): T, N = V.parts(a, y); yield n, D.tstat(T), T.sum(0) / N


def test(z, files):
    cells12(F1.TEST)(z, files)
    for n, t, r in extra(z, files): print(f"[อธิบายเท่านั้น] {n}: " + " · ".join(f"{q} corr {b:+.4f} t {a:+.2f}" for q, a, b in zip(V.NAME, t, r)))


V.code, V.freeze_line, V.load, V.feats, V.leak, V.power, V.test = code, freeze_line, load, feats, leak, cells12(F1.POWER), test   # base และ fake ของ FL-1 รับกี่ตลาดก็ได้


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    def run(*a):
        b = io.StringIO()
        with contextlib.redirect_stdout(b): r = main(["x", *map(str, a)])
        return r, b.getvalue()
    ok("ค่าคงที่ตรงกับ card", (V.GRID[0], V.GRID[-1], len(V.GRID)) == (135, 345, 15) and (np.diff(V.GRID) == 15).all() and V.WINS[0][1] == slice(0, 15) and V.MS == (60, 240) and V.KS == (5, 15) and V.NEED == .04 and V.SEED == 20270315 and V.WSEED == (20270321, 20270322, 20270323) and V.WORLDS == 1998)
    k = V.toy(234, 5, .5); G = k["G"]; rng = np.random.default_rng(8); eur, ag = (np.cumsum(rng.normal(0, 3e-4, G.shape), 1) + c for c in (.2, 3.)); S = (k["S"], eur, ag); F, X, E = feats(G, S); j = 9; n = V.GRID[j] - 1   # ทองตาม USDJPY เท่านั้น
    ok("ลำดับตัวแปรและชื่อช่อง", F.shape[2] == 6 and all(np.allclose(F[:, j, i], S[i // 2][:, n] - S[i // 2][:, n - V.KS[i % 2]]) for i in range(6)) and V.NAME[0] == "USDJPY 5 น. → ทอง 60 น." and V.NAME[-1] == "เงิน 15 น. → ทอง 240 น." and len(V.NAME) == 12)
    y = [G[:, V.GRID - 1] - (G[:, [60]] if s.startswith("ตั้ง") else G[:, V.GRID - 1 - int(s.strip("|"))]) for s in V.GOLD + V.EXTRA]; Q = np.concatenate([X, E], 2); ok("ชื่อทองทุกตัวตรงกับคอลัมน์", Q.shape[2] == len(y) == 14 and all(np.allclose(Q[..., i], np.abs(v) if s[0] == "|" else v) for i, (s, v) in enumerate(zip(V.GOLD + V.EXTRA, y))))
    ok("ถือ 60 / 240 นาทีจาก close ของแท่ง q", all(np.allclose(V.outcome(G, k["R"])[:, j, i], (G[:, n + 1 + m] - G[:, n + 1]) / k["R"]) for i, m in enumerate((60, 240)))); H = G.copy(); H[:, n + 1:] += 1; F2, X2, _e = feats(H, tuple(np.where(np.arange(1440) > n, s + 1, s) for s in S)); ok("ราคาตั้งแต่เวลาตัดสินใจไม่กระทบตัวแปร", np.array_equal(F2[:, :j + 1], F[:, :j + 1]) and np.array_equal(X2[:, :j + 1], X[:, :j + 1]) and not np.array_equal(X2[:, j + 1:], X[:, j + 1:]))
    e = ag.copy(); e[5, n] = np.nan; F3 = feats(G, (S[0], eur, e))[0]; ok("ขาดตลาดใดตลาดหนึ่ง = ไม่มีเหตุการณ์ของทุกตลาด", np.isnan(F3[5, j]).all() and np.array_equal(np.delete(F3, 5, 0), np.delete(F, 5, 0)))
    c = lambda x, y: np.corrcoef(np.diff(x, axis=1).ravel(), np.diff(y, axis=1).ravel())[0, 1]; q = np.random.default_rng(9).normal(0, 3e-4, G.shape); d = {**k, "S": (np.cumsum(q, 1) + .5 * G, np.cumsum(-q, 1) - .5 * G, np.cumsum(.5 * q, 1) + G)}; (g0, s0), (g1, _s) = V.fake(d, [0., 1.], np.random.default_rng(1), V.base(d))
    ok("โลกจำลองคงความสัมพันธ์ระหว่างสามตลาดและกับทองในนาทีเดียวกัน", all(abs(c(s0[a], s0[b]) - c(d["S"][a], d["S"][b])) < .02 for a, b in ((0, 1), (0, 2), (1, 2))) and all(abs(c(g0, s0[a]) - c(G, d["S"][a])) < .02 for a in range(3)) and not np.allclose(g0, G)); ok("ค้าง 1.0 = ทองช้าหนึ่งนาทีทั้งเส้น", np.array_equal(g1[:, 1:], g0[:, :-1]))
    global BIG; big = BIG; K = ("CARD", "NTEST", "NLEAK", "WORLDS", "RHO", "NEED"); old = {n: getattr(V, n) for n in K}
    with tempfile.TemporaryDirectory() as w:
        t0 = int(np.datetime64("2012-01-02", "m").astype(np.int64)); m = (t0 + np.arange(len(G))[:, None] * 1440 + np.arange(60, 1380)).ravel(); C = np.round(np.exp(G[:, 60:1380]), 2).ravel(); q, fx, a, z, o = (os.path.join(w, n) for n in ("m.csv", "fx.npz", "ag.npz", "z.npz", "o.txt")); P = [s[:, 60:1380].ravel() for s in S]; np.savez(fx, USDJPY_t=m, USDJPY_p=P[0], EURUSD_t=m, EURUSD_p=P[1]); np.savez(a, XAGUSD_t=m, XAGUSD_p=P[2])
        with open(q, "w", encoding="utf-8") as h: h.writelines(f"{v[:10].replace('-', '.')}\t{v[11:]}\t{p:.2f}\t{p:.2f}\t{p:.2f}\t{p:.2f}\t7\t0\t300\n" for v, p in zip(m.astype("M8[m]").astype(str), C))
        r, s = run("merge", fx, a, z); u = open(z, "rb").read(); run("merge", fx, a, z); ok("merge ได้ไฟล์เดิมทุก byte เมื่อรันซ้ำ", r == 0 and open(z, "rb").read() == u); V.CARD = os.path.join(w, "card.md"); V.NTEST, V.NLEAK, V.WORLDS, V.RHO, V.NEED = 4000, 2000, 6, (.05, .4), .4; open(V.CARD, "w").close(); d = load(z, [q]); ok("อ่านสามตลาดถูกไฟล์ถูกเวลา", all(np.allclose(d["S"][i][:, 60:1380], S[i][14:, 60:1380]) for i in range(3)))
        BIG = ("2012.05.01", "2012.06.05"); e = list(extra(z, [q])); A = V.prepare(z, [q])[1]; b = np.setdiff1d(np.arange(len(A)), [days([q]).index(x) for x in BIG]); Y0 = V.outcome(d["G"], d["R"]); T0, N0 = V.parts(A[b], Y0[b]); h = np.log(np.exp(d["G"]) + 1.5); n5 = V.GRID[j] + 4; ok("แถวอธิบาย: วันตรงปฏิทิน ตัดวันใหญ่ถูกวัน เว้น 5 นาที และราคากลาง", days([q])[0] == "2012.01.16" and np.allclose(e[0][1], D.tstat(T0)) and np.allclose(V.outcome(d["G"], d["R"], 5)[:, j, 0], (d["G"][:, n5 + 60] - d["G"][:, n5]) / d["R"]) and np.allclose(e[2][1], D.tstat(V.parts(A, V.outcome(h, d["R"]))[0])) and not np.allclose(e[1][1], e[2][1]))
        r, s = run("power", z, q); line = s.strip().splitlines()[-1]; ok("power จบ 12 ช่องและพิมพ์ TK1-FREEZE", r == 0 and line == freeze_line(z, [q]) and s.count("ครึ่งช่วง") == 12 and "จาก 12" in s and "จาก 18" not in s); r, s = run("leak", z, q); ok("leak จบ 14 ตัว", r in (0, 1) and s.count("พบผิด") == 14)
        W = [os.path.join(w, f"w{s}.npz") for s in V.WSEED]; [run("world", p, s, 2, z, q) for p, s in zip(W, V.WSEED)]; r, s = run("sum", *W); r2, _t = run("sum", *W[:2]); ok("world แล้ว sum ครบสี่แบบ · ขาดชุด = FAIL", s.count("พบ") == 4 and "100% เว้น 0" in s and r2 == 1)
        r, s = run("test", z, o, q); ok("ไม่มีบรรทัด freeze = ไม่รัน", r == 2 and not os.path.exists(o))
        with open(V.CARD, "w", encoding="utf-8") as h: h.write(line + "\n")
        r, s = run("test", z, o, q); T = open(o, encoding="utf-8").read(); L = T.splitlines(); hit = [x for x in L if "→ พบ" in x]; ok("test จบทั้งเส้น พบเฉพาะ USDJPY ที่ใส่การนำไว้", r == 0 and "(12 ช่อง" in T and "· พบ (" in L[0] and hit and all(x.startswith("USDJPY") for x in hit) and sum("ต้นทุน" in x and "| 10%" in x for x in L) == 12 and sum(x.startswith("[อธิบายเท่านั้น] " + n) for x in L for n in ("ตัด 2 วันใหญ่", "เว้น 5 นาที", "ราคากลางของทอง")) == 3); r, s = run("test", z, o, q); ok("มีไฟล์ผลแล้ว = ไม่รันซ้ำ", r == 2 and open(o, encoding="utf-8").read() == T)
    BIG = big
    for n, v in old.items(): setattr(V, n, v)
    print(f"[tk1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a): return merge(*a[2:]) if a[1:2] == ["merge"] and len(a) == 5 else V.main(a)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv))
