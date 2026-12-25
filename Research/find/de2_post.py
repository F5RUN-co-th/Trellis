# -*- coding: utf-8 -*-
"""de2_post — รายงานหลัง `test` ของ DE-2 (card §4) · รายงานอย่างเดียว ไม่เปลี่ยนคำตัดสิน
(1) p ด้านเดียวเมื่อสลับเครื่องหมายทั้งสัปดาห์ (จันทร์–อาทิตย์) และทั้งเดือน อย่างละ 200,000 ครั้ง · สถิติ T รายวันเดิม (2) t เมื่อหักค่าเฉลี่ยของ y ทุกเหตุการณ์ (3) t เมื่อเข้าที่ open ของแท่งถัดไป (exit เดิม คะแนนเดิม)
usage: de2_post.py --selftest | <de2 npz…> -- <m1.csv…> (ต้องเปิดผล DE-2 ของ npz ชุดนี้แล้ว)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "Scripts"))
import de2_run as R2, ask_exit as AX
import numpy as np
D, Q = R2.D, R2.Q; N = 200000; SEEDS = dict(สัปดาห์=20271335, เดือน=20271336)


def tval(T): return T.sum() / np.sqrt((T ** 2).sum())


def group(day, how): return (day + 3) // 7 if how == "สัปดาห์" else day.astype("M8[D]").astype("M8[M]").astype(int)


def pgroup(T, day, how, n=N):
    """→ p, จำนวนกลุ่ม · สลับทั้งกลุ่มไม่เปลี่ยน ΣT² รายวัน จึงเทียบผลรวมได้ตรงๆ"""
    U = np.bincount(np.unique(group(day, how), return_inverse=True)[1], T); return (1 + (R2.flips(U, n, np.random.default_rng(SEEDS[how])) >= tval(U) - 1e-12).sum()) / (n + 1), len(U)


def nxt(fast, trig):
    """กติกาเดิม เปลี่ยนเฉพาะราคาเข้า: open และ spread ของแท่งถัดไปแทน close ของแท่งตัดสินใจ · ไม่มีแท่งถัดไปในวัน = เข้าที่เดิม"""
    f = D.close_out(fast, trig); c, sp, o = fast["c"], fast["sp"], fast["o"]
    def g(iend, q0, d, R):
        if q0 + 1 >= iend: return f(iend, q0, d, R)
        old = c[q0], sp[q0]; c[q0], sp[q0] = o[q0 + 1], sp[q0 + 1]
        try: return f(iend, q0, d, R)
        finally: c[q0], sp[q0] = old
    return g


def late(ctx, days):
    fast = {k: v.tolist() if k in ("o", "h", "l", "c", "sp", "hour", "dow", "ao", "ah") else v for k, v in ctx.items()}; return D.rows(ctx, days, nxt(fast, AX.trig))


def report(files, csv):
    from opportunity_validation import build_days
    A = R2.load(files); y0, m = R2.use(A); z, P = R2.cell(A); z, P, day = z[m], P[m], A["day"][m]; y = P[..., 0] - P[..., 1]; ok = z != 0; T = (z * y).sum(1)
    print(f"[de2_post] ปี {y0} ขึ้นไป · วัน {len(T)} · t {tval(T):+.2f}")
    for how in SEEDS: p, k = pgroup(T, day, how); print(f"สลับทั้ง{how}: {k} กลุ่ม · p ด้านเดียว {p:.4f}" + (" · ผ่านเฉพาะเมื่อถือว่าแต่ละวันเป็นอิสระ" if how == "เดือน" and p > .05 else ""))
    print(f"หักค่าเฉลี่ยของ y ({y[ok].mean():+.4f} R): t {tval((z * np.where(ok, y - y[ok].mean(), 0)).sum(1)):+.2f}")
    ctx = R2.ctx_of(csv, True); days = build_days(ctx); X, _E, L, _C, _m = late(ctx, days); d = np.array([int(np.datetime64(x["dts"], "D").astype(int)) - R2.SHIFT for x in days]); assert np.array_equal(d, A["day"]) and np.array_equal(X, A["X"], equal_nan=True), "วันหรือคะแนนไม่ตรงกับ npz"
    z2, P2 = (v[m] for v in R2.cell(dict(A, P=L))); assert np.array_equal(z2, z), "เหตุการณ์ไม่ตรงกับ npz"; print(f"เข้าที่ open ของแท่งถัดไป: t {tval((z2 * (P2[..., 0] - P2[..., 1])).sum(1)):+.2f}")


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    import opportunity_validation as OV
    g = np.random.default_rng(5); day = np.arange(12600, 15000); day = day[np.is_busday(day.astype("M8[D]"))]; w = group(day, "สัปดาห์"); ok("สัปดาห์: ห้าวันทำการอยู่กลุ่มเดียว เปลี่ยนทุกวันจันทร์", all((np.diff(w) == 1) == (np.diff(day) == 3)) and all(np.is_busday(day.astype("M8[D]")[np.r_[True, np.diff(w) > 0]][1:], weekmask="Mon")))
    e = g.normal(size=(300, len(day))); r = np.array([[pgroup(x, day, h, 2000)[0] <= .05 for h in SEEDS] for x in e]).mean(0); ok(f"วันอิสระ ไม่มีผล: p ≤ 0.05 = {r.round(3).tolist()}", (abs(r - .05) < .04).all())
    k = np.unique(group(day, "เดือน"), return_inverse=True)[1]; e = e + 1.0 * g.normal(size=(300, k.max() + 1))[:, k]; a = np.mean([(R2.flips(x, 2000, g) >= tval(x)).mean() <= .05 for x in e]); b = np.mean([pgroup(x, day, "เดือน", 2000)[0] <= .05 for x in e]); ok(f"ผลเกาะเป็นเดือน: สลับรายวันพบผิด {a:.3f} · รายเดือน {b:.3f}", a > .15 and abs(b - .05) < .04)
    toy = AX.approx(D.toy_ctx(np.random.default_rng(4), 60))
    def both(ctx): days = OV.build_days(ctx); (X0, _E, P0, _C, _m), _t = R2.outcomes(ctx, days); X1, _E, P1, _C, _m = late(ctx, days); return X0, P0, X1, P1
    X0, P0, X1, P1 = both(toy); ok("open ถัดไป = close เดิม และ spread คงที่ (ข้อมูลของเล่น) → ผลเท่ากันทุกไม้", np.array_equal(P0, P1, equal_nan=True) and np.isfinite(P0).sum() > 500)
    u = .4; gap = dict(toy, o=toy["o"] + u, h=np.maximum(toy["h"], toy["o"] + u), ao=toy["ao"] + u, ah=np.maximum(toy["ah"], toy["ao"] + u)); X0, P0, X1, P1 = both(gap); v = np.isfinite(P0); ch = (np.abs(P1 - P0)[v] > 1e-9).mean(); ok(f"open สูงขึ้น {u}: คะแนนและเหตุการณ์เท่าเดิม · ผลเปลี่ยน {ch:.2f} ของไม้", np.array_equal(X0, X1, equal_nan=True) and np.array_equal(v, np.isfinite(P1)) and ch > .9)
    f = dict(o=[1., 5., 6.], h=[1., 5., 9.], l=[1., 5., 6.], c=[1., 5., 7.], sp=[10, 20, 30], hour=[10] * 3, dow=[1] * 3, ao=[1., 5.2, 6.3], ah=[1., 5.2, 9.3]); q, s = nxt(f, AX.trig)(3, 0, 1, 100.), nxt(f, AX.trig)(3, 0, -1, 100.); from brain_v1_run import PT, SLIP_IN; ok("นับมือ: เข้าที่ open แท่งถัดไป (long จ่าย spread ของแท่งนั้น · short ที่ bid) · ctx คืนค่าเดิม", np.isclose(q[0], 7 - (5 + 20 * PT + SLIP_IN)) and np.isclose(s[0], (5 - SLIP_IN) - (7 + 30 * PT)) and f["c"][0] == 1. and f["sp"][0] == 10)
    print(f"[de2_post] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    sys.stdout.reconfigure(encoding="utf-8")
    if a[1:] == ["--selftest"]: return selftest()
    if "--" not in a or a.index("--") < 2 or a[-1] == "--": print(__doc__); return 2
    i = a.index("--"); f, csv = a[1:i], a[i + 1:]; r = Q.state()[Q.NAMES.index("DE2")]["res"]
    if not isinstance(r, dict): print("STOP ยังไม่เปิดผล DE-2"); return 2
    if Q.got(r, "freeze") != R2.freeze_line(f): print("STOP ยังไม่เปิดผล DE-2 ของ npz ชุดนี้"); return 2
    if R2.base(D.sha("".join(D.sha(open(x, "rb").read()) for x in csv).encode())) != r["base"]: print("STOP M1 คนละชุดกับผล DE-2"); return 2
    report(f, csv); return 0


if __name__ == "__main__": sys.exit(main(sys.argv))
