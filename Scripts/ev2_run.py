#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ev2_run — ช่อง 2 ชม. ของ EV-2 (ข้ามเลขกลม 10$ ครั้งแรกของวันแล้วไปต่อ) บน M1 ก่อนปี 2011 (sim) · เหตุการณ์ exit และ null = ev2_first/ev1_events ไม่แก้ · tick แรก ปีที่ใช้ และสถิติ = dc2_run
usage: ev2_run.py --selftest | check <ev2 npz> <tick.csv> <m1.csv…> | build <out.npz> <โฟลเดอร์ tick ดิบ> <m1.csv…> | cover <npz> <de2 npz…> | power <npz> <de2 npz…> | test <npz> <de2 npz…>
cover และ power ไม่พิมพ์ทิศหรือผล · test เปิดได้ตามลำดับใน pre2011_seq เท่านั้น"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import dc2_run as C, ev2_first as F
import numpy as np
R2, E1, D = C.R2, C.E1, C.D; CARD = "TRELLIS-010_card_EV2_run.md"; SEED = 20270306; LEVEL, NEED, MU = .05, .8, .0178; COL = ("kind", "w", "R", "two", "pos", "r60", "sp", "tmin"); ROW = COL + ("j", "avg", "open")


def code(): return D.sha((C.code() + F.code() + D.sha(open(os.path.join(HERE, "ev2_run.py"), "rb").read().replace(b"\r\n", b"\n"))).encode())
def freeze_line(files): return "EV2N-FREEZE sha256 " + D.sha((code() + str(LEVEL) + "".join(sorted(D.sha(open(f, "rb").read()) for f in files))).encode())


def rows(ctx, tick=None):
    """→ แถวเหตุการณ์ (kind 0 = ระดับ 10$ · 1 = ระดับหลอก 5$) ตาม EV-2 + วันจริง (เลื่อนกลับ) · tick = {นาทีที่เลื่อนแล้ว: spread}"""
    tab = E1.table(ctx); A = C.redo(ctx, tab, F.assemble(ctx, tick)); s = A["q"] + 1; return dict({k: A[k] for k in COL + ("two0",) if k in A}, j=A["j"], date=A["date"] - R2.SHIFT, tmin=A["tmin"] - R2.SHIFT * 1440, avg=ctx["sp"][s], open=ctx["o"][s], full=C.day_cover(ctx, tab))


def main_rows(A):
    """เฉพาะระดับ 10$ · ทิศกลับเครื่องหมาย เพราะ decide() ของ dc2_run ทดสอบด้านลบ (ไปต่อ = ลบ)"""
    m = A["kind"] == 0; return dict({k: A[k][m] for k in ROW if k in A}, date=A["date"], w=-A["w"][m])


def check(old, tick, files):
    """2012–2020 ผ่านทางนี้ต้องเท่า npz ที่ freeze ของ EV-2 ทุกค่า · t ผ่านเส้นทางตัดสินต้องเท่า CLAIM-0027 (SEARCH เปิดผลแล้ว)"""
    O = dict(np.load(old)); T = {int(np.datetime64(r.split(",")[0].replace(" ", "T"), "m").astype(int)) + R2.SHIFT * 1440: float(r.split(",")[1]) for r in open(tick, encoding="utf-8").read().splitlines()[1:]}
    N = rows(R2.ctx_of(files, False), T); n = N["date"][N["j"]] >= int(np.datetime64("2012-01-01", "D").astype(int)); bad = [k for k in COL if not np.array_equal(O[k], N[k][n])] + ([] if np.array_equal(O["date"][O["j"]], N["date"][N["j"][n]]) else ["วัน"]); t = -C.tval(C.daily(main_rows(N), 2012)[0]); bad += [] if round(t, 2) == 2.25 else ["t"]; w = C.daily(main_rows(N), 2012)[0]; cut = [round(trim(w, q), 2) for q in (5, 20)]; bad += [] if abs(cut[0] - 1.37) < .011 and cut[1] == .87 else ["t ตัดวันใหญ่"]
    print(f"[ev2 check] เหตุการณ์ {len(O['j'])} · t บน SEARCH {t:+.3f} (CLAIM-0027: +2.25) · ตัด 5 / 20 วันใหญ่สุด {cut} (CLAIM-0027: 1.37 / 0.87) · ที่ไม่ตรง {bad} · {'FAIL' if bad else 'PASS'}"); return 1 if bad else 0


def build(path, folder, files):
    ctx = R2.ctx_of(files, True); A = rows(ctx); T = C.first_ticks(folder, np.unique(A["tmin"])); L = A["tmin"].tolist(); miss = sum(t not in T for t in L); off = sum(abs(T[t][0] - o) > .011 for t, o in zip(L, A["open"]) if t in T); print(f"เหตุการณ์ {len(L)} · ไม่มี tick {miss} · bid ของ tick แรกไม่ตรง open {off}")
    if miss or off: raise SystemExit("[ev2n] STOP: tick ดิบไม่ตรงกับ M1 (M1 ต้องสร้างจาก tick ชุดเดียวกัน)")
    A = rows(ctx, {t + R2.SHIFT * 1440: s for t, (_b, s) in T.items()}); np.savez(path, exit="ask", code=code(), src=D.sha("".join(D.sha(open(f, "rb").read()) for f in files).encode()), **A); print(f"{path}: วัน {len(A['date'])}")


def trim(T, k): return -C.tval(T[np.argsort(-np.abs(T), kind="stable")[k:]])                                  # t (ไปต่อ = บวก) เมื่อตัด k วันที่ใหญ่สุดไม่ว่าทิศใด


def load(f, de2):
    """→ แถวทั้งหมด · ปีแรก (กติกาเดียวกับ DC-2) · ความครบต่อปี"""
    A = dict(np.load(f)); assert str(A["code"]) == code() and str(A["exit"]) == "ask" and "two0" in A, "npz สร้างจาก code หรือ exit อื่น"; B = R2.load(de2); assert str(A["src"]) == str(np.load(de2[0])["src"]), "M1 คนละชุดกับ DE-2"; y0, s = C.pick(A, R2.use(B)[0]); return A, y0, s


def cover(f, de2): A, y0, s = load(f, de2); T, N, y, _k = C.daily(main_rows(A), y0); print("วันที่ครบต่อวันทำการ: " + " · ".join(f"{a} {v:.3f}" for a, v in s.items()) + f"\nปีแรกที่ใช้ {y0} · วันที่มีไม้ {len(T)} · ไม้ {int(N.sum())} · รายปี " + " · ".join(f"{a} {int(N[y == a].sum())}" for a in np.unique(y))); return 0


def power(f, de2):
    A, y0, _s = load(f, de2); B = main_rows(A); T, N, _y, k = C.daily(B, y0); g = np.random.default_rng(SEED + 1); m = k[B["j"]]; c = -(B["two"][m].mean(1) / B["R"][m]).mean(); print(f"[EV2N] ปี {y0} ขึ้นไป · วัน {len(T)} · ไม้ {int(N.sum())} · ต้นทุน (โยนเหรียญ) {c:.4f} R/ไม้")
    for mu in (0, MU / 2, .75 * MU, MU): out, b = C.find(T, N, mu, g); print(f"ผลไปต่อ {mu:.4f} R/ไม้: พบ {out:.3f} ที่ 5% · {b:.3f} ที่ 2.5%")
    good = out >= NEED; print(f"ระดับ {LEVEL}: {'ผ่าน' if good else 'ไม่ผ่าน = ถอนถาวรจากข้อมูลชุดนี้'} (ต้อง ≥ {NEED} ที่ {MU})"); print(freeze_line([f] + de2) if good else R2.Q.stop_line("EV2N", out, R2.base(A["src"]), freeze_line([f] + de2))); return 0 if good else 1


def test(f, de2):
    A, y0, _s = load(f, de2); B = main_rows(A); T, N, yr, k = C.daily(B, y0); t, p = C.decide(T); m = k[B["j"]]; w = -B["w"][m]; P = B["two"][m] / B["R"][m][:, None]; net = np.where(w > 0, P[:, 0], P[:, 1]); z = (A["date"].astype("M8[D]").astype("M8[Y]").astype(int) + 1970 >= y0)[A["j"]]; v = E1.versus(dict({c: A[c][z] for c in ROW}, date=A["date"]), "2ชม")
    print(f"[EV2N] ปี {y0} ขึ้นไป · วัน {len(T)} · ไม้ {int(N.sum())} · t {-t:+.2f} · p ด้านเดียว (ไปต่อ) {p:.5f} · {'ผ่าน' if p <= LEVEL else 'ไม่ผ่าน'} ที่ {LEVEL} · ไปต่อเฉลี่ย {-T.sum() / N.sum() / 2:+.4f} R/ไม้ก่อนต้นทุน · หลังต้นทุน {net.mean():+.4f} R/ไม้ (รายงานอย่างเดียว) · t ของระดับ 10$ ลบระดับหลอก 5$ {v:+.2f} (รายงานอย่างเดียว) · ตัด 5 / 20 วันใหญ่สุด t {trim(T, 5):+.2f} / {trim(T, 20):+.2f} (รายงานอย่างเดียว)\nรายปี (Σ ทิศ × y): " + " · ".join(f"{q} {-T[yr == q].sum():+.2f}" for q in np.unique(yr)))
    print(f"ด้วย exit เดิม (รายงานอย่างเดียว): t {-C.tval(C.daily(main_rows(dict(A, two=A['two0'])), y0)[0]):+.2f}"); return p <= LEVEL


def selftest():
    import contextlib, io, tempfile
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    g = np.random.default_rng(12); ctx = E1.scene(g, "clust", 300); A = rows(ctx); B = F.assemble(ctx); ok(f"แถว ({len(A['j'])}) เท่า EV-2 และวันที่เลื่อนกลับ", all(np.array_equal(A[k], B[k]) for k in COL if k != "tmin") and np.array_equal(A["date"] + R2.SHIFT, B["date"]) and np.array_equal(A["tmin"] + R2.SHIFT * 1440, B["tmin"])); M = main_rows(A); ok("เฉพาะระดับ 10$ และกลับทิศครั้งเดียว", len(M["j"]) == (A["kind"] == 0).sum() < len(A["j"]) and np.array_equal(M["w"], -A["w"][A["kind"] == 0]))
    import ask_exit as AX
    Q = rows(AX.approx(ctx)); s = np.abs(Q["two"][:, 1] - A["two"][:, 1]) > 1e-9; ok(f"ctx มี ask: LONG และ two0 เท่าเดิมทุกไม้ · SHORT เปลี่ยน {s.mean():.3f}", np.array_equal(Q["two0"], A["two"]) and np.array_equal(Q["two"][:, 0], A["two"][:, 0]) and s.any())
    ok("card ที่ review_gate ใช้ = card ของ EV2N ในลำดับ", CARD == dict(R2.Q.ORDER)["EV2N"]); u = np.r_[np.full(10, -1.), np.full(5, -50.), 40.]; ok("ตัดวันใหญ่สุดไม่ว่าทิศใด และเครื่องหมายไปต่อ = บวก", np.isclose(trim(u, 0), 220 / np.sqrt(10 + 5 * 2500 + 1600)) and np.isclose(trim(u, 6), np.sqrt(10)))
    n = 1500; yr = np.repeat(np.arange(2003, 2009), 250); d = np.array([(np.datetime64(f"{y}-01-01") + i).astype(int) for y in range(2003, 2009) for i in range(250)]); j = np.repeat(np.arange(n), 4); kind = np.tile([0, 0, 1, 1], n)
    def made(mu, fake=0., early=0.): w = g.choice([-1., 1.], 4 * n); R = 1 + g.random(4 * n); y = 2 * w * np.where(yr[j] < 2005, early, np.where(kind == 0, mu, fake)) + g.normal(size=4 * n) * .3; O = np.ones(4 * n); return dict(two0=np.c_[y * R / 2, -y * R / 2], kind=kind, j=j, w=w, R=R, two=np.c_[y * R / 2, -y * R / 2], pos=O, r60=O, sp=O, tmin=O, avg=O, open=O, date=d, full=np.ones((n, 2)))
    keep = globals()["load"]
    def shown(A):
        globals()["load"] = lambda _f, _d: (A, 2005, {}); b = io.StringIO()
        try:
            with contextlib.redirect_stdout(b): r = test("", [])
        finally: globals()["load"] = keep
        return r, b.getvalue()
    for lab, a, e in (("ไปต่อ = ผ่าน", (.03,), True), ("ย้อน = ไม่ผ่าน", (-.03,), False), ("ผลเฉพาะระดับหลอก = ไม่ผ่าน", (0., .2), False), ("ผลเฉพาะปีที่ถูกตัด = ไม่ผ่าน", (0., 0., 1.), False)): r, s = shown(made(*a)); ok(f"test: {lab} ({s.split(' · ')[3]} · {s.split(' · ')[4]})", r == e and ("t +" in s) == (s.split("· t ")[1][0] == "+") and ("· ผ่าน ที่" in s) == e)
    r, s = shown(made(.03)); ok("รายงาน: ขนาดและเครื่องหมายตามทิศไปต่อ", .02 < float(s.split("ไปต่อเฉลี่ย ")[1].split()[0]) < .04 and float(s.split("หลอก 5$ ")[1].split()[0]) > 3 and "2003" not in s.split("รายปี")[1])
    print(f"[ev2_run] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "check" and len(f) >= 3: return check(f[0], f[1], f[2:])
    if m == "build" and len(f) >= 3: build(f[0], f[1], f[2:]); return 0
    if m == "cover" and len(f) >= 2: return cover(f[0], f[1:])
    if m == "power" and len(f) >= 2: return power(f[0], f[1:])
    if m == "test" and len(f) >= 2: return R2.Q.run("EV2N", freeze_line(f), R2.base(np.load(f[0])["src"]), lambda: test(f[0], f[1:]))
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
