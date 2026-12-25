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


def compute(z, P, P2, day, n=N):
    """→ ตัวเลขทั้งหมดของรายงาน · P2 = ผลเมื่อเข้าที่ open ของแท่งถัดไป · ค่าเฉลี่ยของ y ใช้ค่าเดียวจากทุกเหตุการณ์ในปีที่ใช้"""
    y, y2 = (q[..., 0] - q[..., 1] for q in (P, P2)); ok = z != 0; T = (z * y).sum(1); mu = y[ok].mean()
    return dict(t=tval(T), n=len(T), p={h: pgroup(T, day, h, n) for h in SEEDS}, mu=mu, t_mu=tval((z * np.where(ok, y - mu, 0)).sum(1)), t_next=tval((z * y2).sum(1)))


def lines(r, passed):
    """passed = คำตัดสินใน ไฟล์ผลของ DE-2 · ข้อความ "ผ่านเฉพาะเมื่อ…" ใช้ได้เฉพาะเมื่อผ่าน"""
    out = [f"[de2_post] วัน {r['n']} · t {r['t']:+.2f} · " + ("DE-2 ผ่านเกณฑ์หลัก" if passed else "DE-2 ไม่ผ่านเกณฑ์หลัก · รายงานเพื่อบรรยาย")] + [f"สลับทั้ง{h}: {k} กลุ่ม · p ด้านเดียว {p:.4f}" for h, (p, k) in r["p"].items()]
    if passed and r["p"]["เดือน"][0] > .05: out.append("ผ่านเฉพาะเมื่อถือว่าแต่ละวันเป็นอิสระ")
    return out + [f"หักค่าเฉลี่ยของ y ({r['mu']:+.4f} R): t {r['t_mu']:+.2f}", f"เข้าที่ open ของแท่งถัดไป: t {r['t_next']:+.2f}"]


def gate(res, freeze, base):
    """→ เหตุที่ยังรายงานไม่ได้ หรือ None · freeze และ base เป็นฟังก์ชัน (อ่านไฟล์ต่อเมื่อเปิดผลแล้ว)"""
    if not isinstance(res, dict): return "ยังไม่เปิดผล DE-2 หรือไฟล์ผลเสีย"
    if res["freeze"] != freeze(): return "npz คนละชุดกับผล DE-2"
    if res["base"] != base(): return "M1 คนละชุดกับผล DE-2"


def report(files, csv, passed):
    from opportunity_validation import build_days
    A = R2.load(files); y0, m = R2.use(A); z, P = R2.cell(A); ctx = R2.ctx_of(csv, True); days = build_days(ctx); X, _E, L, _C, _m = late(ctx, days); d = np.array([int(np.datetime64(x["dts"], "D").astype(int)) - R2.SHIFT for x in days]); assert np.array_equal(d, A["day"]) and np.array_equal(X, A["X"], equal_nan=True), "วันหรือคะแนนไม่ตรงกับ npz"
    z2, P2 = R2.cell(dict(A, P=L)); assert np.array_equal(z2, z), "เหตุการณ์ไม่ตรงกับ npz"; print(f"ปีแรกที่ใช้ {y0}\n" + "\n".join(lines(compute(z[m], P[m], P2[m], A["day"][m]), passed)))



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
    ok("กลุ่มเดือนตรงกับปฏิทิน", len(set(group(day, "เดือน"))) == len({str(x)[:7] for x in day.astype("M8[D]")}) and all((np.diff(group(day, "เดือน")) != 0) == np.array([str(a)[:7] != str(b)[:7] for a, b in zip(day[:-1].astype("M8[D]"), day[1:].astype("M8[D]"))])))
    n = len(day); z = g.normal(size=(n, 5)) * (g.random((n, 5)) < .6); mk = lambda y: np.stack([y / 2, -y / 2], 2); y = g.normal(size=(n, 5)) + .4 * z + .8; y[z == 0] = 0; up, dn = (compute(z, mk(s * y), mk(s * y + .3 * z), day, 4000) for s in (1, -1)); ok("ทิศของ p: ผลบวกชัด p ต่ำ ผลลบชัด p ใกล้ 1 ทั้งสองกลุ่ม", all(up["p"][h][0] < .001 and dn["p"][h][0] > .999 for h in SEEDS))
    tot = cnt = 0.
    for a in range(n):
        for b in range(5):
            if z[a, b]: tot += y[a, b]; cnt += 1
    S = [sum(z[a, b] * (y[a, b] - tot / cnt) for b in range(5) if z[a, b]) for a in range(n)]; ok("หักค่าเฉลี่ยตรงกับการนับทีละเหตุการณ์ (มี drift และช่องว่าง) และต่างจากไม่หัก", np.isclose(up["t_mu"], sum(S) / sum(s * s for s in S) ** .5) and np.isclose(up["mu"], tot / cnt) and abs(up["t_mu"] - up["t"]) > .5); ok("t ของการเข้าแท่งถัดไปใช้ผลชุดใหม่", np.isclose(up["t_next"], tval((z * (y + .3 * z)).sum(1))) and abs(up["t_next"] - up["t"]) > .5)
    r = lambda p: dict(up, p=dict(up["p"], เดือน=(p, 9))); has = lambda p, q: any("ผ่านเฉพาะเมื่อ" in x for x in lines(r(p), q)); ok("ข้อความ \"ผ่านเฉพาะเมื่อ\" มีเฉพาะเมื่อ DE-2 ผ่านและ p รายเดือน > 0.05", [has(.2, True), has(.01, True), has(.2, False), has(.01, False)] == [True, False, False, False] and "ไม่ผ่านเกณฑ์หลัก" in lines(r(.2), False)[0])
    R = dict(ok=True, freeze="f", base="b"); no = lambda: 1 / 0; ok("ด่าน: ไม่มีผล ผลเสีย npz อื่น M1 อื่น = หยุด · ตรงครบ = ผ่าน · ไม่อ่านไฟล์ก่อนเปิดผล", all([gate(None, no, no), gate("เสีย", no, no), gate(R, lambda: "x", no), gate(R, lambda: "f", lambda: "x")]) and gate(R, lambda: "f", lambda: "b") is None)
    print(f"[de2_post] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    sys.stdout.reconfigure(encoding="utf-8")
    if a[1:] == ["--selftest"]: return selftest()
    if "--" not in a or a.index("--") < 2 or a[-1] == "--": print(__doc__); return 2
    i = a.index("--"); f, csv = a[1:i], a[i + 1:]; r = Q.state()[Q.NAMES.index("DE2")]["res"]
    why = gate(r, lambda: R2.freeze_line(f), lambda: R2.base(D.sha("".join(D.sha(open(x, "rb").read()) for x in csv).encode())))
    if why: print("STOP " + why); return 2
    report(f, csv, r["ok"]); return 0


if __name__ == "__main__": sys.exit(main(sys.argv))
