#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fl1_fx_lead — card FL-1: EURUSD หรือ USDJPY ขยับเกินกว่าที่ทองอธิบายได้ใน 5 หรือ 15 นาทีล่าสุด แล้วทองไปทางไหนใน 15 / 30 / 60 นาที
การคำนวณทั้งหมด = lg1_lead (ไม่แก้) · เปลี่ยนเฉพาะตลาดที่ใช้ จำนวนช่อง โลกจำลอง seed card และบรรทัด freeze
usage: fl1_fx_lead.py --selftest | power | leak | world | sum | test   อาร์กิวเมนต์เหมือน lg1_lead โดยใช้ fx.npz ของ XA-1 แทนไฟล์เงิน"""
import contextlib, io, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import lg1_lead as V
D = V.D; PAIR = ("EURUSD", "USDJPY"); LOAD, FEATS, CODE, POWER, TEST = V.load, V.feats, V.code, V.power, V.test
V.CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_FL1_fx_lead.md"); V.SEED = 20270215; V.WSEED = (20270221, 20270222, 20270223)
V.CELLS = [(2 * p + k, m, w) for p in range(2) for k in range(2) for m in range(3) for w in range(3)]; V.NAME = [f"{PAIR[k // 2]} {V.KS[k % 2]} น. → ทอง {V.MS[m]} น. · {V.WINS[w][0]}" for k, m, w in V.CELLS]
V.MODES = ((0., 1), (.3, 1), (1., 1), (1., 0))                              # 1.0 = ทองช้าหนึ่งนาทีทั้งเส้น · ตัวสุดท้าย = กรณีที่ต้องพบ


def code(): return D.sha((CODE() + D.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n"))).encode())
def freeze_line(fx, files): return "FL1-FREEZE sha256 " + D.sha((code() + "".join(D.sha(open(f, "rb").read()) for f in (fx, *files))).encode())


def load(fx, files):
    """อ่านด้วย lg1_lead.load ทีละคู่เงิน (ฟังก์ชันนั้นรับชื่อ XAGUSD ชื่อเดียว) → S = (EURUSD, USDJPY)"""
    z = np.load(fx); o = []
    with tempfile.TemporaryDirectory() as w:
        for s in PAIR: q = os.path.join(w, s + ".npz"); np.savez(q, XAGUSD_t=z[s + "_t"], XAGUSD_p=z[s + "_p"]); o.append(LOAD(q, files))
    assert np.array_equal(o[0]["G"], o[1]["G"], equal_nan=True); return {**o[0], "S": tuple(d["S"] for d in o)}


def feats(G, S):
    """ตัวแปร 4 = EURUSD 5, 15 · USDJPY 5, 15 · เหตุการณ์ต้องมีครบทั้งสองคู่"""
    (F, X, E), (F2, _x, _e) = FEATS(G, S[0]), FEATS(G, S[1]); F = np.concatenate([F, F2], 2); ok = np.isfinite(F).all(2)[..., None]; return [np.where(ok, v, np.nan) for v in (F, X, E)]


def base(d): g = np.nan_to_num(np.diff(V.ff(d["G"]), axis=1)); s = [np.nan_to_num(np.diff(V.ff(x), axis=1)) for x in d["S"]]; b = [(g * x).sum() / (g ** 2).sum() for x in s]; return g, [x - k * g for x, k in zip(s, b)], b


def fake(d, q, rng, B3):
    """โลกที่ค่าเงินไม่นำทอง: ทองสุ่มเครื่องหมายรายนาที · ส่วนของค่าเงินที่ไม่ตามทองใช้เครื่องหมายเดียวกันทั้งสองคู่ (คงความสัมพันธ์ระหว่างคู่) · ทองที่เห็นค้างหนึ่งนาทีด้วยโอกาส q"""
    g0, u, b = B3; sg = lambda: rng.integers(0, 2, g0.shape, dtype=np.int8) * 2 - 1; z = np.zeros((len(g0), 1)); dg, e = g0 * sg(), sg(); g = np.c_[z, np.cumsum(dg, 1)]; w = rng.random(g.shape); S = tuple(np.where(np.isfinite(x), np.c_[z, np.cumsum(k * dg + v * e, 1)], np.nan) for x, k, v in zip(d["S"], b, u))
    return [(np.where(np.isfinite(d["G"]), np.where(w < x, np.c_[g[:, :1], g[:, :-1]], g), np.nan), S) for x in q]


def leak(fx, files):
    """เหมือน lg1_lead.leak แต่มีตัวแปร 4 ตัว"""
    d, A, _B, Y, Z, _c = V.prepare(fx, files); T, _n = V.parts(A, Y); g = np.random.default_rng(V.SEED + 1); c = np.quantile(D.null(T, g, V.NTEST), .95); bad = 0
    for j, q in enumerate(V.GOLD + V.EXTRA): f = np.mean(np.concatenate([np.abs(t).max(1) > c for t in V.shifted(T, V.inject(np.repeat(Z[..., j:j + 1], 4, 2), A, Y, V.LEAK), g, V.NLEAK)])); bad += f > V.CAP_LEAK; print(f"ทอง {q} น.: พบผิด {f:.4f}{' ✗' if f > V.CAP_LEAK else ''}")
    print(f"[leak] {'FAIL' if bad else 'PASS'} · เพดาน {V.CAP_LEAK} · {V.NLEAK} ครั้งต่อตัว"); return 1 if bad else 0


def cells36(f):
    """ข้อความของ lg1_lead เขียนจำนวนช่องเป็น 18 ตายตัว → 36"""
    def run(fx, files):
        b = io.StringIO()
        with contextlib.redirect_stdout(b): r = f(fx, files)
        t = b.getvalue(); assert t.count("18 ช่อง") == 1; print(t.replace("18 ช่อง", "36 ช่อง").replace("จาก 18", "จาก 36"), end=""); return r
    return run


V.code, V.freeze_line, V.load, V.feats, V.base, V.fake, V.leak, V.power, V.test = code, freeze_line, load, feats, base, fake, leak, cells36(POWER), cells36(TEST)


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    def run(*a):
        b = io.StringIO()
        with contextlib.redirect_stdout(b): r = V.main(["x", *map(str, a)])
        return r, b.getvalue()
    a, k = V.toy(234, 5), V.toy(234, 5, .5); rng = np.random.default_rng(8); eur = np.cumsum(rng.normal(0, 3e-4, a["G"].shape), 1) + .2; G, S = k["G"], (eur, k["S"])   # ทองตาม USDJPY ไม่ตาม EURUSD
    F, X, _E = feats(G, S); f2 = FEATS(G, S[1])[0]; ok("ลำดับตัวแปร EURUSD 5, 15 · USDJPY 5, 15", F.shape[2] == 4 and np.allclose(F[:, 9, 1], eur[:, V.GRID[9] - 1] - eur[:, V.GRID[9] - 16]) and np.array_equal(F[..., 2:], f2) and V.NAME[0].startswith("EURUSD 5 น. → ทอง 15") and V.NAME[-1].startswith("USDJPY 15 น. → ทอง 60") and len(V.NAME) == 36)
    e = eur.copy(); e[5, V.GRID[9] - 1] = np.nan; F3 = feats(G, (e, S[1]))[0]; ok("ขาดคู่ใดคู่หนึ่ง = ไม่มีเหตุการณ์ของทั้งสองคู่", np.isnan(F3[5, 9]).all() and np.array_equal(np.delete(F3, 5, 0), np.delete(F, 5, 0)))
    c = lambda x, y: np.corrcoef(np.diff(x, axis=1).ravel(), np.diff(y, axis=1).ravel())[0, 1]; q = np.random.default_rng(9).normal(0, 3e-4, G.shape); d = {**k, "S": (np.cumsum(q, 1) + .5 * G, np.cumsum(-q, 1) - .5 * G)}; (g0, s0), (g1, s1) = fake(d, [0., 1.], np.random.default_rng(1), base(d))
    ok("โลกจำลองคงความสัมพันธ์ระหว่างคู่เงินและกับทองในนาทีเดียวกัน", abs(c(s0[0], s0[1]) - c(*d["S"])) < .02 and abs(c(g0, s0[0]) - c(G, d["S"][0])) < .02 and not np.allclose(g0, G)); ok("ค้าง 1.0 = ทองช้าหนึ่งนาทีทั้งเส้น", np.array_equal(g1[:, 1:], g0[:, :-1]))
    K = ("CARD", "NTEST", "NLEAK", "WORLDS", "RHO", "NEED"); old = {n: getattr(V, n) for n in K}
    with tempfile.TemporaryDirectory() as w:
        t0 = int(np.datetime64("2012-01-02", "m").astype(np.int64)); m = (t0 + np.arange(len(G))[:, None] * 1440 + np.arange(60, 1380)).ravel(); C = np.round(np.exp(G[:, 60:1380]), 2).ravel(); q, fx, o = (os.path.join(w, n) for n in ("m.csv", "fx.npz", "o.txt")); np.savez(fx, EURUSD_t=m, EURUSD_p=eur[:, 60:1380].ravel(), USDJPY_t=m, USDJPY_p=S[1][:, 60:1380].ravel())
        with open(q, "w", encoding="utf-8") as h: h.writelines(f"{v[:10].replace('-', '.')}\t{v[11:]}\t{p:.2f}\t{p:.2f}\t{p:.2f}\t{p:.2f}\t7\t0\t300\n" for v, p in zip(m.astype("M8[m]").astype(str), C))
        V.CARD = os.path.join(w, "card.md"); V.NTEST, V.NLEAK, V.WORLDS, V.RHO, V.NEED = 4000, 2000, 6, (.03, .3), .3; open(V.CARD, "w").close(); d = load(fx, [q]); ok("อ่านค่าเงินสองคู่ถูกไฟล์ถูกเวลา", np.allclose(d["S"][0][:, 60:1380], eur[14:, 60:1380]) and np.allclose(d["S"][1][:, 60:1380], S[1][14:, 60:1380]))
        r, s = run("power", fx, q); line = s.strip().splitlines()[-1]; ok("power จบ 36 ช่องและพิมพ์ FL1-FREEZE", r == 0 and line == freeze_line(fx, [q]) and s.count("ครึ่งช่วง") == 36 and "จาก 36" in s and "จาก 18" not in s); r, s = run("leak", fx, q); ok("leak จบ 17 ตัว", r in (0, 1) and s.count("พบผิด") == 17)
        P = [os.path.join(w, f"w{s}.npz") for s in V.WSEED]; [run("world", p, s, 2, fx, q) for p, s in zip(P, V.WSEED)]; r, s = run("sum", *P); r2, _s = run("sum", *P[:2]); ok("world แล้ว sum ครบสี่แบบ · ขาดชุด = FAIL", s.count("พบ") == 4 and "100% เว้น 0" in s and r2 == 1)
        r, s = run("test", fx, o, q); ok("ไม่มีบรรทัด freeze = ไม่รัน", r == 2 and not os.path.exists(o))
        with open(V.CARD, "w", encoding="utf-8") as h: h.write(line + "\n")
        r, s = run("test", fx, o, q); T = open(o, encoding="utf-8").read(); L = T.splitlines(); hit = [x for x in L if "→ พบ" in x]; ok("test จบทั้งเส้น พบเฉพาะ USDJPY ที่ใส่การนำไว้", r == 0 and "(36 ช่อง" in T and "· พบ (" in L[0] and hit and all(x.startswith("USDJPY") for x in hit) and sum("ต้นทุน" in x and "| 10%" in x for x in L) == 36); r, s = run("test", fx, o, q); ok("มีไฟล์ผลแล้ว = ไม่รันซ้ำ", r == 2 and open(o, encoding="utf-8").read() == T)
    for n, v in old.items(): setattr(V, n, v)
    print(f"[fl1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else V.main(sys.argv))
