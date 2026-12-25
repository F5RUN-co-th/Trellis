# -*- coding: utf-8 -*-
"""askstop_ruin — CLAIM-0001 ด้วยกำไร v4 ที่แก้ stop ฝั่ง SHORT และโอกาสที่ EA หยุดเองเมื่อ equity ต่ำกว่าจุดสูงสุด 25% (`Include/TrellisRisk.mqh:274`) · SEARCH 2012–2020 · post-hoc
usage: askstop_ruin.py --selftest | <repo> <ไฟล์ facts ฉบับแก้ที่จะสร้าง ต้องยังไม่มี> [โฟลเดอร์ ask_<ปี>.npz]     ไม่ให้โฟลเดอร์ = ค่าประมาณจาก spread เฉลี่ย
- `edge_bar_mc.main()` ของเดิมเรียกสองครั้ง: facts เดิม แล้ว facts ฉบับแก้ · ไม่แก้ไฟล์เดิมทั้ง script และ facts
  ตัดสองบรรทัดท้ายที่เป็นข้อความตายตัวของกำไรเดิม แล้วพิมพ์เกณฑ์ที่อ่านจากตารางของกำไรชุดนั้นแทน
- โอกาสหยุด: สุ่มไม้คืนที่ช่วงละ 20 ไม้และทีละไม้ · lot 0.01 คงที่ · EA วัดจุดสูงสุดจาก equity ที่รวมกำไรลอยทุก tick (`:262`)
  ล่าง = จุดสูงสุดและ equity ดูเฉพาะตอนปิดไม้ · บน = ทุกไม้ขึ้นไปถึงกำไรลอยสูงสุดก่อน แล้วลงไปถึงจุดลึกสุดก่อนปิด
  กำไรลอยสูงสุด = bid ดีสุดตั้งแต่แท่งเข้าถึงแท่งออก · จุดลึกสุด = ค่าที่มากกว่าระหว่าง R กับขาดทุนลอยก่อนแท่งออก
  กติกาของ EA ที่จำลอง: ข้ามไม้ที่ R เกิน 2% ของ equity (`Trellis.mq5:242`) · หยุดถาวรที่ 25% จากจุดสูงสุด
  ที่ไม่จำลอง เพราะเมื่อ R ไม่เกิน 2% ต้องขาดทุนเกินราว 2.5R ในไม้เดียวจึงทำงาน: ปิดไม้ที่ขาดทุน 5% ของ balance · พักเมื่อวันนั้นขาดทุน 5% · ปิดทั้งหมดเมื่อวันนั้นขาดทุน 8%
  ที่ไม่จำลอง เพราะ EA หยุดที่ 25% ไปก่อน: ระดับ margin 300% (margin 1.30 ดอลลาร์ต่อไม้ จึงทำงานเมื่อ equity เหลือราว 3.90 ดอลลาร์)
  ที่ไม่จำลอง เพราะไม่มีข้อมูลหรือปิดใช้อยู่: การปิดไม้ไม่สำเร็จ · แพ้ติดกัน (ตั้งเป็น 0 = ปิดใช้) · ไม่เข้าเมื่อ spread เกิน 200 จุด (`Trellis.mq5:163` · พิมพ์จำนวนไม้ที่ spread เฉลี่ยของแท่งเข้าเกินค่านี้เมื่อราคามีทศนิยม 2 ตำแหน่ง = 2.00 ดอลลาร์ · ถ้าบัญชีใช้ 3 ตำแหน่งจะเป็น 0.20 ดอลลาร์ และขอบบน/ล่างไม่ครอบไม้ที่ถูกข้ามเพราะ spread)
- ตาราง edge_bar_mc เข้าครบทุกไม้ ไม่มีเพดาน 2% จึงเทียบกับโอกาสหยุดของ EA ตรงๆ ไม่ได้ · ไม่ใช่ผลจาก MT5"""
import contextlib, csv, io, os, re, sys
import numpy as np
HALT, CAP, NB, SEED = .25, .02, 20000, 20271229


def halt(p, R, up, dn, start, n, blk, nb=NB, seed=SEED, cap=CAP):
    """→ [ล่าง, บน, สัดส่วนไม้ที่ข้าม] · สองค่าแรก = สัดส่วนเส้นทางที่ equity เคยต่ำกว่าจุดสูงสุดถึง 25%"""
    g = np.random.default_rng(seed); m = len(p); k = -(-n // blk); hit = np.zeros(3)
    for a in range(0, nb, 1000):
        s = g.integers(0, m - blk + 1, (min(1000, nb - a), k)); i = (s[..., None] + np.arange(blk)).reshape(len(s), -1)[:, :n]; hit += path(p[i], R[i], up[i], dn[i], start, cap).sum(1)
    return hit / nb


def path(p, R, up, dn, start, cap=CAP):
    """แถว = เส้นทาง · up, dn = กำไรและขาดทุนลอยสูงสุดของไม้ → (3, เส้นทาง): ล่างหยุด, บนหยุด, สัดส่วนไม้ที่ข้าม · ไม้ที่ R เกิน cap ของ equity ก่อนเข้าไม่คิดเลย"""
    e = np.full(len(p), float(start)); top, peak = e.copy(), e.copy(); lo = np.zeros(len(p), bool); hi, skip, T = lo.copy(), np.zeros(len(p)), 1 - HALT
    for j in range(p.shape[1]):
        on = R[:, j] <= cap * e; f = np.maximum(peak, e + up[:, j]); hi |= on & (e - np.maximum(R[:, j], dn[:, j]) <= f * T); n = e + p[:, j]; f = np.maximum(f, n); w = np.maximum(top, n)
        hi |= on & (n <= f * T); lo |= on & (n <= w * T); e, peak, top = np.where(on, n, e), np.where(on, f, peak), np.where(on, w, top); skip += ~on
    return np.stack([lo, hi, skip / p.shape[1]])


def best(ctx, k, q, s, ent):
    """กำไรลอยสูงสุดจาก bid ตั้งแต่แท่งเข้า k ถึงแท่งออก q (รวมทั้งสองแท่ง)"""
    return max(0., float(ctx["h"][k:q + 1].max()) - ent if s == 1 else ent - float(ctx["l"][k:q + 1].min()))


def worst(ctx, k, q, s, ent):
    """ขาดทุนลอยสูงสุดก่อนแท่งออก q (ในแท่งออกราคาหลังปิดไม้ไม่เกี่ยวแล้ว · ผลตอนปิดคิดแยก) · SHORT วัดด้วย ask"""
    return max(0., ent - float(ctx["l"][k:q].min()) if s == 1 else float(ctx["ah"][k:q].max()) - ent)


def facts(repo, out, ask):
    """facts ฉบับแก้: เปลี่ยนเฉพาะช่อง pnl ของไม้ที่เทรด · ผลเดิมต้องสร้างซ้ำได้ทุกไม้ก่อน"""
    import ask_exit as AX, ask_exit_v4 as V4, brain_v1_run as B, edge_bar_mc as E
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    ctx = B.load_ctx()
    if ask:
        Z = [np.load(f"{ask}/ask_{y}.npz") for y in range(2012, 2021)]; t, ao, ah = (np.concatenate([z[k] for z in Z]) for k in ("t", "ao", "ah")); q = AX.approx(ctx); n = len(ctx["o"]) - len(t); assert np.array_equal(t, ctx["tmin"][n:]), "นาทีของ ask ไม่ตรงกับ M1"; ctx = dict(ctx, ao=np.r_[q["ao"][:n], ao], ah=np.r_[q["ah"][:n], ah])
    else: ctx = AX.approx(ctx)
    AX.need(ctx); L = io.open(E.FACTS, encoding="utf-8", newline="").read().splitlines(); h = next(i for i, x in enumerate(L) if not x.startswith("#")); col = L[h].split(","); j = col.index("pnl"); ch = wide = 0; fl = [], []
    for i in range(h + 1, len(L)):
        if L[i].startswith("#") or not L[i]: continue
        r = next(csv.DictReader([L[h], L[i]]))
        if r["traded"] != "1": continue
        d = r["date"]; k = ctx["pos"][d + "T" + r["entry_time"]]; s = int(r["dir"]); wide += ctx["sp"][k] > 200; hi, lo = ctx["lv"][d]; R = hi - lo; e = ctx["o"][k] + ctx["sp"][k] * B.PT + B.SLIP_IN if s == 1 else ctx["o"][k] - B.SLIP_IN; a = (ctx, k, s, e, max(lo, e - R) if s == 1 else min(hi, e + R), R); (qo, old), (qn, new) = V4.OLD(*a)[:2], V4.core(*a)[:2]; [f.append((best(ctx, k, q, s, e), worst(ctx, k, q, s, e))) for f, q in zip(fl, (qo, qn))]; assert abs(old - float(r["pnl"])) < 2e-3, f"ไม้ {d} ไม่เท่า facts เดิม"
        ch += abs(old - new) > 1e-9; x = L[i].split(","); assert len(x) == len(col), "แถวมีเครื่องหมายจุลภาคในช่อง"; x[j] = repr(float(new)) if abs(old - new) > 1e-9 else x[j]; L[i] = ",".join(x)
    with io.open(out, "x", encoding="utf-8", newline="\n") as f: f.write("\n".join(L) + "\n")
    print(f"[facts] ask = {ask or 'ค่าประมาณ'} · เปลี่ยน {ch} ไม้ · spread แท่งเข้าเกิน 200 จุด {wide} ไม้ → {out}"); return [np.array(x).T for x in fl]


def bar(text, mean, vals):
    """ตัดบรรทัดตายตัวของ edge_bar_mc แล้วต่อด้วยเกณฑ์ (ค่าแรกที่ CONSERV ต่ำกว่า 2%) จากค่าก่อนปัด · vals = ค่าที่ `_ruin` คืนตามลำดับ (สามค่าต่อแถว)"""
    L = text.splitlines(); fixed = [i for i, x in enumerate(L) if x.startswith("⭐ STRESS-test edge bar") or x.startswith("   ORIENTATION (mshift")]; assert len(fixed) == 2, "ข้อความของ edge_bar_mc เปลี่ยน"
    T = [(float(m[1]), m[2]) for x in L for m in [re.match(r"\s*(\d+\.\d\d)\s+\d+\.\d(?:\s+\d+\.\d%){3}\s+(\d+\.\d)%$", x)] if m]; C = [max(vals[3 * i + 1:3 * i + 3]) for i in range(len(vals) // 3)][:7]
    assert len(T) == len(C) == 7 and all(f"{c * 100:.1f}" == s for (_a, s), c in zip(T, C)), "ค่าที่เก็บจาก _ruin ไม่ตรงกับตาราง"
    t, c = next(((a, c) for (a, _s), c in zip(T, C) if c < .02), (None, None)); L[fixed[0]:fixed[1] + 1] = ["⭐ เกณฑ์จากตารางนี้ (CONSERV < 2% · ค่าก่อนปัด · seed เดียว ค่าที่ชิด 2% เปลี่ยนได้ตาม seed): " + ("ไม่มีค่าใดในตาราง" if t is None else f"{t:.2f} ดอลลาร์ต่อไม้ = {t / mean:.1f} เท่าของ v4 ชุดนี้ ({mean:+.3f} ต่อไม้) · CONSERV {c * 100:.2f}%")]
    return "\n".join(L + ["CONSERV ก่อนปัด: " + " · ".join(f"{a:.2f} → {c * 100:.2f}%" for (a, _s), c in zip(T, C))])


def edge(E, p, R):
    """edge_bar_mc.main() กับกำไรชุดนี้ → ข้อความที่เปลี่ยนเกณฑ์แล้ว"""
    w, vals, ruin, load = io.StringIO(), [], E._ruin, E.load
    def keep(*a, **k): x = ruin(*a, **k); vals.append(x[0]); return x
    E._ruin, E.load = keep, lambda: (p, R)
    try:
        with contextlib.redirect_stdout(w): E.main()
    finally: E._ruin, E.load = ruin, load
    return bar(w.getvalue(), p.mean(), vals)


def read(f):
    r = [x for x in csv.DictReader(y for y in io.open(f, encoding="utf-8") if not y.startswith("#")) if x["traded"] == "1"]; return np.array([float(x["pnl"]) for x in r]), np.array([float(x["R"]) for x in r])


def selftest():
    bad = []
    def ok(n, c): print("  OK " if c else "  BAD", n); bad.extend([] if c else [n])
    f = lambda p, R, s=100, up=None, dn=None, cap=9.: [bool(x) for x in path(*(np.array([np.zeros(len(p)) if v is None else v], float) for v in (p, R, up, dn)), s, cap)[:2, 0]]
    ok("แพ้รวมถึง 25% = หยุดทั้งสองแบบ", f([-10, -15], [1, 1]) == [True, True]); ok("แพ้ 24.9 = ไม่หยุด", f([-10, -14.9], [1, 1]) == [False, False])
    ok("ปิดบวกแต่แตะ −R ลึก 25 = หยุดเฉพาะแบบบน", f([5], [25]) == [False, True]); ok("วัดจากจุดสูงสุด ไม่ใช่ทุนเริ่ม: 100 → 140 → 105 = หยุดพอดี", f([40, -35], [1, 1]) == [True, True] and f([40, -34], [1, 1]) == [False, False])
    ok("ลอยขึ้น +40 แล้วปิด +4 (R 5) = หยุดเฉพาะแบบบน · ลอย +33 แล้วไม่ย้อนต่ำกว่าจุดเข้า = ไม่หยุด", f([4], [5], up=[40]) == [False, True] and f([4], [0], up=[33]) == [False, False])
    ok("จุดสูงสุดลอยของไม้แรกยังใช้กับไม้ที่สอง", f([20, -22], [0, 0], up=[30, 0]) == [False, False] and f([20, -23], [0, 0], up=[30, 0]) == [False, True])
    c = dict(h=np.array([11., 15, 12, 99]), l=np.array([9., 8, 5, 0])); ok("กำไรลอยรวมแท่งเข้าและแท่งออก ไม่รวมแท่งหลังออก", (best(c, 0, 2, 1, 10.), best(c, 0, 2, -1, 10.), best(c, 0, 0, 1, 12.)) == (5., 5., 0.))
    ok("จุดลอยลึกกว่า R นับในแบบบน", f([0], [5], dn=[25]) == [False, True] and f([0], [5], dn=[24]) == [False, False])
    k = path(np.array([[-30., -1, -1]]), np.array([[2.01, 2, 2]]), np.zeros((1, 3)), np.zeros((1, 3)), 100)[:, 0]; ok("เพดาน 2%: ไม้แรก R 2.01 ที่ทุน 100 ถูกข้าม ไม้ที่สอง R 2.00 เข้าได้ ไม้ที่สามถูกข้ามเพราะ equity เหลือ 99", k.tolist() == [0, 0, 2 / 3])
    c["ah"] = np.array([10., 13, 40, 99]); ok("ขาดทุนลอยไม่รวมแท่งออก", (worst(c, 0, 2, 1, 10.), worst(c, 0, 2, -1, 10.)) == (2., 3.))
    V = (.6, .4, .2, .09, .05, .0196, .009); H = "\n⭐ STRESS-test edge bar (5.6-7.0× v4)\n   ORIENTATION (mshift/blk20)=~$1.25/3.5×\nท้าย"; row = "".join(f"{a:>6.2f}{a / .5:>5.1f}{1.:>12.1f}%{v * 50:>10.1f}%{v * 100:>11.1f}%{v * 100:>8.1f}%\n" for a, v in zip((.5, .75, 1, 1.25, 1.5, 2, 2.5), V)); W = [x for v in V for x in (.01, v / 2, v)]; x = bar(row + H, .5, W + [0.])
    ok("เกณฑ์ใช้ค่าก่อนปัด: 1.96% ผ่านทั้งที่ตารางพิมพ์ 2.0% · ไม่เหลือข้อความตายตัว", "2.00 ดอลลาร์ต่อไม้ = 4.0 เท่า" in x and "5.6-7.0" not in x and "3.5×" not in x)
    try: bar(row + H, .5, W[3:] + W[:3]); z = False
    except AssertionError: z = True
    ok("ลำดับค่าจาก _ruin ไม่ตรงตาราง = หยุด", z)
    def slow(p, R, U, D, s, cap):
        e = top = hi = float(s); a = b = False; z = 0
        for x, r, u, d in zip(p, R, U, D):
            if r > cap * e: z += 1; continue
            hi = max(hi, e + u); b |= e - max(r, d) <= hi * .75; e += x; hi = max(hi, e); b |= e <= hi * .75; top = max(top, e); a |= e <= top * .75
        return [a, b, z / len(p)]
    g = np.random.default_rng(1); n = m = z = u = 0
    for q in range(500):
        p, R = g.normal(.3, 4, 60), g.uniform(2, 12, 60); U = np.maximum(p, 0) + g.uniform(0, 9, 60); D = g.uniform(0, 13, 60); s = int(g.integers(60, 400)); cap = (.02, .05, 9.)[q % 3]; a = path(p[None], R[None], U[None], D[None], s, cap)[:, 0].tolist(); n += a != slow(p, R, U, D, s, cap); m += a[0] and not a[1]; z += a[1]; u += 0 < a[2] < 1
    ok(f"เท่าวงวนทีละไม้ 500 เส้นทาง สามเพดาน (ต่าง {n} · หยุดแบบบน {z:.0f} · ข้ามบางไม้ {u}) และบนไม่ต่ำกว่าล่าง (ผิด {m})", n == m == 0 and 0 < z < 500 and u > 50)
    o = np.zeros(50); a = halt(np.full(50, -1.), np.ones(50), o, o, 100, 30, 5, 2000, cap=9.); b = halt(np.full(50, 1.), np.ones(50), o, o, 100, 30, 5, 2000); ok("แพ้ทุกไม้ = 1 · ชนะทุกไม้ R เล็ก = 0", a.tolist() == [1, 1, 0] and b.tolist() == [0, 0, 0])
    print("[askstop_ruin] selftest", "ALL PASS" if not bad else f"FAIL {bad}"); return 1 if bad else 0


def main(repo, out, ask=None):
    from pathlib import Path
    sys.path.insert(0, repo + "/Scripts"); import edge_bar_mc as E
    old = E.FACTS; fl = dict(zip(("เดิม", "แก้ stop"), facts(repo, out, ask))); T = {"เดิม": read(old), "แก้ stop": read(out)}; assert all(np.array_equal(T["เดิม"][1], v[1]) for v in T.values()), "R เปลี่ยน"
    print(f"กำไรรวม เดิม {T['เดิม'][0].sum():+.1f} · แก้ stop {T['แก้ stop'][0].sum():+.1f} · {len(T['เดิม'][0])} ไม้")
    for nm, f in (("เดิม", old), ("แก้ stop", Path(out))): E.FACTS = f; print(f"\n##### edge_bar_mc · facts {nm}\n{edge(E, *T[nm])}", flush=True)
    print("\n##### โอกาสที่ EA หยุดเพราะ equity ต่ำกว่าจุดสูงสุด 25% (ล่าง / บน · ข้าม = สัดส่วนไม้ที่ R เกิน 2% ของ equity จึงไม่เข้า)")
    for s in (100, 1000, 3000):
        for nm, (p, R) in T.items():
            up, dn = fl[nm]; h = path(p[None], R[None], up[None], dn[None], s)[:, 0]; print(f"ทุน {s} · {nm}: ลำดับจริง {'หยุด' if h[0] else 'ไม่หยุด'} / {'หยุด' if h[1] else 'ไม่หยุด'} (ข้าม {h[2]:.1%}) · " + " · ".join(f"{y} ปี ช่วงละ {b} ไม้ {v[0]:.3f} / {v[1]:.3f} (ข้าม {v[2]:.1%})" for y in (1, 5) for b in (20, 1) for v in [halt(p, R, up, dn, s, len(p) * y // 9, b)]), flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv[1:]
    if a == ["--selftest"]: sys.exit(selftest())
    if len(a) not in (2, 3): sys.exit(__doc__)
    main(*a)
