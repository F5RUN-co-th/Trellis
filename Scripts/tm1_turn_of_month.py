#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tm1_turn_of_month — card TM-1: ทองขึ้นหรือลงผิดปกติในช่วงเปลี่ยนเดือน (วันทำการสุดท้าย + 3 วันแรก) ไหม · ราคา fixing รายวัน 1979–2017 · sim
การคำนวณ = ca1_calendar (ไม่แก้ไฟล์) เปลี่ยนเหลือช่องเดียว ก้อนของการสลับเริ่มวันที่ 16 (ช่วงเปลี่ยนเดือนอยู่ก้อนเดียว) card seed เกณฑ์ความไว และบรรทัด freeze
usage: tm1_turn_of_month.py --selftest | look <fix.csv> | world <out.npz> <seed> <worlds> | sum <npz…> | power <fix.csv> | test <fix.csv> <out.txt>"""
import contextlib, io, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import ca1_calendar as C
T = C.T; CACODE = C.code; C.NAME = ["ช่วงเปลี่ยนเดือน"]; FIRST = 3
C.CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_TM1_turn_of_month.md"); C.SEED = 20270603; C.GATE = .5


def code(): return T.sha((CACODE() + T.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n"))).encode())
def freeze_line(f): return "TM1-FREEZE sha256 " + T.sha((code() + T.sha(open(f, "rb").read())).encode())
def cells(d):
    """(วัน, 1) · 1 = ผลตอบแทนที่จบในวันทำการสุดท้ายของเดือน หรือ 3 วันทำการแรก · เดือนสุดท้ายของข้อมูลไม่นับวันสุดท้ายเพราะไม่รู้ว่าเดือนจบหรือยัง"""
    m = np.array([t.year * 12 + t.month for t in d]); new = np.r_[True, np.diff(m) != 0]; i = np.arange(len(d)); rank = i - np.maximum.accumulate(np.where(new, i, 0)); return ((rank < FIRST) | np.r_[new[1:], False])[C.V:, None].astype(float)
def blocks(d): b = np.array([t.year * 12 + t.month + (t.day >= 16) for t in d]); return b - b[0]
def look(f): r, d = C.load(f); X = cells(d); print(f"[look] {len(r)} ผลตอบแทน {d[0]:%Y-%m-%d} ถึง {d[-1]:%Y-%m-%d} · วันในช่วงเปลี่ยนเดือน {int(X.sum())} จาก {len(X)} · ก้อน {blocks(d)[-1] + 1}"); return 0


def power(f):
    """ข้อมูลจริงที่สลับเครื่องหมายทั้งก้อนแล้วเท่านั้น · ไม่พิมพ์ t ของข้อมูลจริง"""
    r, d = C.load(f); X, blk = cells(d), blocks(d); g = np.random.default_rng(C.SEED); cut = np.quantile(C.null(r, X, blk, g, 20000), 1 - C.ALPHA); z = (C.null(r, X, blk, g, 20000) > cut).mean(); m = r.mean(); e = r - m; vol = T.vols(e); H = np.zeros(len(C.SR))
    for _ in range(50): y = C.scaled(e * C.flips(g, 200, blk) + m, vol); H += [(np.abs(C.stats(C.add(y, X, 0, s), X)).max(-1) > cut).mean() / 50 for s in C.SR]
    ok = z <= .05 + 2 * np.sqrt(.05 * .95 / 20000) * np.sqrt(2) and H[C.SR.index(C.GATE)] >= .8; print(f"[SIM {d[C.V]:%Y-%m-%d} ถึง {d[-1]:%Y-%m-%d}] {len(X)} วัน · เกณฑ์ |t| {cut:.3f} · ไม่ใส่สัญญาณพบ {z:.4f} · " + " · ".join(f"{s} ต่อปีพบ {h:.3f}" for s, h in zip(C.SR, H)))
    print(freeze_line(f) if ok else f"หยุด ไม่ test: ความไวที่ {C.GATE} ไม่ถึง 80% หรือแถวไม่ใส่สัญญาณเกินเพดาน"); return 0 if ok else 1


def numbers(r, d, n=20000):
    """(t, p, เกณฑ์ |t| 95%, ค่าประมาณ, ครึ่งช่วง 95%) · ค่าประมาณ = ช่วงเปลี่ยนเดือนลบวันอื่น บนผลตอบแทนที่หารความผันผวน 60 วันก่อนหน้า คิดเป็นกำไรต่อความเสี่ยงต่อปี"""
    X, blk = cells(d), blocks(d); t = C.observed(r, X)[0]; M = C.null(r, X, blk, np.random.default_rng(C.SEED), n); c = np.quantile(M, .95); y = C.scaled(r, T.vols(r - r.mean())); x = X[:, 0]; h, o = y[x == 1], y[x == 0]; u = C.q252 * np.sqrt(x.mean()) / h.std(); return t, T.pval(M, abs(t)), c, (h.mean() - o.mean()) * u, c * np.sqrt(h.var() / len(h) + o.var() / len(o)) * u


def test(f):
    r, d = C.load(f); X = cells(d); t, p, c, est, half = numbers(r, d); y = C.scaled(r, T.vols(r - r.mean())); x = X[:, 0]
    print(f"t = {t:+.3f} (เกณฑ์ {c:.3f}) · p = {p:.4f} (สองด้าน · ช่องเดียว · สลับทั้งก้อน 20,000 ครั้ง) · {'พบ' if p <= C.ALPHA else 'ไม่พบ'}\nช่วงเปลี่ยนเดือนเทียบวันอื่น บนผลตอบแทนที่หารความผันผวน คิดเป็นกำไรต่อความเสี่ยงต่อปี {est:+.3f} · ช่วง 95% {est - half:+.3f} ถึง {est + half:+.3f}")
    print("บรรยายเท่านั้น (ไม่ใช้ตัดสิน):"); Y = np.array([q.year for q in d[C.V:]])
    for a in (1979, 1989, 1999, 2009): w = (Y >= a) & (Y < a + 10); print(f"{a}–{a + 9}: t {C.stats(y[w], X[w])[0]:+.2f}")
    b = r[C.V:]; v = b * x * np.sign(t); turn = np.abs(np.diff(np.r_[0., x])); print("ถือเฉพาะช่วงนั้นตามเครื่องหมายที่พบ ผลดิบ ไม่หักแนวโน้มขึ้นของทอง กำไรต่อความเสี่ยงต่อปี: " + " · ".join(f"ต้นทุน {k * 100:.3f}% ต่อขา = {(v - k * turn).mean() / (v - k * turn).std() * C.q252:+.3f}" for k in (0., .00015, .0005)) + f" · เทียบถือ long ทุกวันโดยไม่มีต้นทุน = {b.mean() / b.std() * C.q252:+.3f}")


C.code, C.freeze_line, C.cells, C.blocks, C.look, C.power, C.test = code, freeze_line, cells, blocks, look, power, test


def main(a):
    """C.main แต่ข้อความที่เขียนชื่อใบเดิมตายตัวเปลี่ยนเป็นของใบนี้"""
    b = io.StringIO()
    try:
        with contextlib.redirect_stdout(b): r = C.main(a)
    finally: print(b.getvalue().replace("CA1-FREEZE", "TM1-FREEZE").replace("[ca1]", "[tm1]"), end="")
    return r


def selftest():
    bad = []; gate = C.GATE, C.SEED
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    def run(*a):
        b = io.StringIO()
        with contextlib.redirect_stdout(b): r = main(["x", *map(str, a)])
        return r, b.getvalue()
    ok("เกณฑ์ความไวและ seed ตรงกับ card", gate == (.5, 20270603)); g = np.random.default_rng(2); r, d = C.fake(g); X, blk = cells(d), blocks(d); e = d[C.V:]; by = {}
    for t in d: by.setdefault((t.year, t.month), []).append(t)
    L = sorted(by); want = {t for k in L for t in by[k][:FIRST]} | {by[k][-1] for k in L[:-1]}; ok("ช่อง = วันสุดท้าย + 3 วันแรก (นับด้วยวิธีแยก) · เดือนสุดท้ายไม่นับวันสุดท้าย", all((x == 1) == (t in want) for x, t in zip(X[:, 0], e)))
    w = blk[C.V:]; z = np.flatnonzero(X[:, 0]); R = np.split(z, np.flatnonzero(np.diff(z) > 1) + 1); ok(f"ทุกช่วงอยู่ในก้อนเดียว ({len(R)} ช่วง)", all(len(set(w[q])) == 1 for q in R) and max(map(len, R)) == 4 and len({w[q[0]] for q in R}) == len(R))
    X2 = cells(d[:-7]); ok("ตัดข้อมูลท้ายออก วันก่อนเดือนสุดท้ายไม่เปลี่ยน", np.array_equal(X[:len(X2) - 30], X2[:-30])); vol = T.vols(r - r.mean()); y = C.scaled((r - r.mean()) * C.flips(g, 400, blk) + r.mean(), vol); u = C.stats(C.add(y, X, 0, .5), X).mean() - C.stats(y, X).mean(); ok(f"ใส่ 0.5 ต่อปี t เพิ่ม {u:.2f}", 2.2 < u < 3.6)
    with tempfile.TemporaryDirectory() as q:
        def csvf(name, s): p = os.path.join(q, name); v = 100 * np.exp(np.cumsum(np.r_[0., r + s * np.r_[np.zeros(C.V), X[:, 0]]])); open(p, "w", encoding="utf-8").write("d,p\n" + "".join(f"{t:%d %b %Y},{x:.6f}\n" for t, x in zip([d[0] - C.timedelta(days=1)] + d, v))); return p
        old = C.CARD, C.MINW, T.LAST, C.GATE; C.GATE = .7; C.CARD, C.MINW, T.LAST = os.path.join(q, "card.md"), 4, f"{d[-1]:%Y-%m-%d}"; open(C.CARD, "w").close(); f, o = csvf("a.csv", .0012), os.path.join(q, "o.txt"); s, t = run("power", f); line = t.strip().splitlines()[-1]; ok("power ผ่านแล้วพิมพ์ TM1-FREEZE", s == 0 and line == freeze_line(f)); C.GATE = .3; s, t = run("power", f); ok("power ไวไม่พอ = หยุด ไม่พิมพ์บรรทัด freeze", s == 1 and "TM1-FREEZE" not in t); C.GATE = .7
        P = [os.path.join(q, f"w{k}.npz") for k in (1, 2)]; [run("world", p, k, 2) for k, p in enumerate(P)]; s, t = run("sum", *P); ok("world แล้ว sum ครบสี่แบบ", t.count("พบ") == 4); s, t = run("test", f, o); ok("ไม่มีบรรทัด freeze = ไม่รัน", s == 2 and not os.path.exists(o)); open(C.CARD, "w", encoding="utf-8").write(line + "\n"); s, t = run("test", f, o); ok("test พบผลบวกที่ใส่ไว้", s == 0 and t.startswith("t = +") and "· พบ" in t.splitlines()[0]); s, t = run("test", f, o); ok("มีไฟล์ผลแล้ว = ไม่รันซ้ำ", s == 2); C.CARD, C.MINW, T.LAST, C.GATE = old
    vs = lambda s: r + s * np.r_[np.zeros(C.V), X[:, 0] * vol[:len(X)]]; z0, zp, zn = (numbers(vs(s), d, 4000) for s in (0., .1, -.1)); k = C.q252 * np.sqrt(X.mean()); ok(f"ใส่ผลบวก/ลบ 0.1 ของความผันผวน: p สองด้านพบทั้งคู่ เครื่องหมายถูก ({zp[3]:+.2f} / {zn[3]:+.2f})", max(zp[1], zn[1]) < .01 and zp[3] > 0 > zn[3] and abs((zp[3] - zn[3]) / (.2 * k) - 1) < .1)
    ok("ช่วง 95% ตรงกับการตัดสินของ t", all(abs(q[3] / q[4] - q[0] / q[2]) < .06 * abs(q[0] / q[2]) + .02 for q in (z0, zp, zn))); m = r.mean(); vv = T.vols(r - m); sim = np.quantile(np.abs(C.stats(C.scaled((r - m) * C.flips(np.random.default_rng(7), 4000, blk) + m, vv), X)), .95); ok("เกณฑ์มาจากการสลับทั้งก้อน", abs(z0[2] - sim) < .12)
    p = [T.pval(C.null(a, X, blk, g, 400), np.abs(C.observed(a, X)).max()) for a in [C.fake(g)[0] for _ in range(40)]]; ok(f"โลกเปล่า 40 โลก p เฉลี่ย {np.mean(p):.2f}", .35 < np.mean(p) < .65)
    print(f"[tm1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv))
