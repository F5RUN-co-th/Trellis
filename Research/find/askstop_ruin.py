# -*- coding: utf-8 -*-
"""askstop_ruin — CLAIM-0001 ด้วยกำไร v4 ที่แก้ stop ฝั่ง SHORT และโอกาสที่ EA หยุดเองเมื่อ equity ต่ำกว่าจุดสูงสุด 25% (`Include/TrellisRisk.mqh:274`) · SEARCH 2012–2020 · post-hoc
usage: askstop_ruin.py --selftest | <repo> <ไฟล์ facts ฉบับแก้ที่จะสร้าง ต้องยังไม่มี> [โฟลเดอร์ ask_<ปี>.npz]     ไม่ให้โฟลเดอร์ = ค่าประมาณจาก spread เฉลี่ย
- `edge_bar_mc.main()` ของเดิมเรียกสองครั้ง: facts เดิม แล้ว facts ฉบับแก้ · ไม่แก้ไฟล์เดิมทั้ง script และ facts
  ตัดสองบรรทัดท้ายที่เป็นข้อความตายตัวของกำไรเดิม แล้วพิมพ์เกณฑ์ที่อ่านจากตารางของกำไรชุดนั้นแทน
- โอกาสหยุด: สุ่มไม้คืนที่ช่วงละ 20 ไม้และทีละไม้ · lot 0.01 คงที่ · EA วัดจุดสูงสุดจาก equity ที่รวมกำไรลอยทุก tick (`:262`)
  ล่าง = จุดสูงสุดและ equity ดูเฉพาะตอนปิดไม้ · บน = ทุกไม้ขึ้นไปถึงกำไรลอยสูงสุดก่อน แล้วแตะ −R ก่อนปิด (กำไรลอยใช้ราคา bid ดีสุดตั้งแต่แท่งเข้าถึงแท่งออก จึงไม่ต่ำกว่าของจริง)
- ไม่รวม: เพดานเสี่ยงต่อไม้ เพดานขาดทุนรายวัน และการหยุดหลังแพ้ติดกันของ EA · ไม่ใช่ผลจาก MT5"""
import contextlib, csv, io, os, re, sys
import numpy as np
HALT, NB, SEED = .25, 20000, 20271229


def halt(p, R, up, start, n, blk, nb=NB, seed=SEED):
    """→ (ล่าง, บน) = สัดส่วนเส้นทางที่ equity เคยต่ำกว่าจุดสูงสุดถึง 25%"""
    g = np.random.default_rng(seed); m = len(p); k = -(-n // blk); hit = np.zeros(2)
    for a in range(0, nb, 1000):
        s = g.integers(0, m - blk + 1, (min(1000, nb - a), k)); i = (s[..., None] + np.arange(blk)).reshape(len(s), -1)[:, :n]; hit += path(p[i], R[i], up[i], start).sum(1)
    return hit / nb


def path(p, R, up, start):
    """แถว = เส้นทาง · up = กำไรลอยสูงสุดของไม้ → (2, เส้นทาง) หยุดหรือไม่"""
    e = start + np.cumsum(p, 1); b = np.c_[np.full(len(e), float(start)), e[:, :-1]]; top = np.maximum.accumulate(b, 1); f = np.maximum.accumulate(np.maximum(b + up, np.maximum(b, e)), 1); g = np.maximum(np.c_[np.full(len(e), float(start)), f[:, :-1]], b + up)
    return np.stack([(e <= np.maximum(top, e) * (1 - HALT)).any(1), ((e <= f * (1 - HALT)) | (b - R <= g * (1 - HALT))).any(1)])


def best(ctx, k, q, s, ent):
    """กำไรลอยสูงสุดจาก bid ตั้งแต่แท่งเข้า k ถึงแท่งออก q (รวมทั้งสองแท่ง)"""
    return max(0., float(ctx["h"][k:q + 1].max()) - ent if s == 1 else ent - float(ctx["l"][k:q + 1].min()))


def facts(repo, out, ask):
    """facts ฉบับแก้: เปลี่ยนเฉพาะช่อง pnl ของไม้ที่เทรด · ผลเดิมต้องสร้างซ้ำได้ทุกไม้ก่อน"""
    import ask_exit as AX, ask_exit_v4 as V4, brain_v1_run as B, edge_bar_mc as E
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    ctx = B.load_ctx()
    if ask:
        Z = [np.load(f"{ask}/ask_{y}.npz") for y in range(2012, 2021)]; t, ao, ah = (np.concatenate([z[k] for z in Z]) for k in ("t", "ao", "ah")); q = AX.approx(ctx); n = len(ctx["o"]) - len(t); assert np.array_equal(t, ctx["tmin"][n:]), "นาทีของ ask ไม่ตรงกับ M1"; ctx = dict(ctx, ao=np.r_[q["ao"][:n], ao], ah=np.r_[q["ah"][:n], ah])
    else: ctx = AX.approx(ctx)
    AX.need(ctx); L = io.open(E.FACTS, encoding="utf-8", newline="").read().splitlines(); h = next(i for i, x in enumerate(L) if not x.startswith("#")); col = L[h].split(","); j = col.index("pnl"); ch = 0; up = [], []
    for i in range(h + 1, len(L)):
        if L[i].startswith("#") or not L[i]: continue
        r = next(csv.DictReader([L[h], L[i]]))
        if r["traded"] != "1": continue
        d = r["date"]; k = ctx["pos"][d + "T" + r["entry_time"]]; s = int(r["dir"]); hi, lo = ctx["lv"][d]; R = hi - lo; e = ctx["o"][k] + ctx["sp"][k] * B.PT + B.SLIP_IN if s == 1 else ctx["o"][k] - B.SLIP_IN; a = (ctx, k, s, e, max(lo, e - R) if s == 1 else min(hi, e + R), R); (qo, old), (qn, new) = V4.OLD(*a)[:2], V4.core(*a)[:2]; up[0].append(best(ctx, k, qo, s, e)); up[1].append(best(ctx, k, qn, s, e)); assert abs(old - float(r["pnl"])) < 2e-3, f"ไม้ {d} ไม่เท่า facts เดิม"
        ch += abs(old - new) > 1e-9; x = L[i].split(","); assert len(x) == len(col), "แถวมีเครื่องหมายจุลภาคในช่อง"; x[j] = repr(float(new)) if abs(old - new) > 1e-9 else x[j]; L[i] = ",".join(x)
    with io.open(out, "x", encoding="utf-8", newline="\n") as f: f.write("\n".join(L) + "\n")
    print(f"[facts] ask = {ask or 'ค่าประมาณ'} · เปลี่ยน {ch} ไม้ → {out}"); return [np.array(x) for x in up]


def bar(text, mean):
    """ตัดบรรทัดตายตัวของ edge_bar_mc แล้วต่อด้วยเกณฑ์ที่อ่านจากตาราง (ค่าแรกที่ CONSERV ต่ำกว่า 2%)"""
    L = text.splitlines(); fixed = [i for i, x in enumerate(L) if x.startswith("⭐ STRESS-test edge bar") or x.startswith("   ORIENTATION (mshift")]; assert len(fixed) == 2, "ข้อความของ edge_bar_mc เปลี่ยน"
    T = [(float(m[1]), float(m[2])) for x in L for m in [re.match(r"\s*(\d+\.\d\d)\s+\d+\.\d(?:\s+\d+\.\d%){3}\s+(\d+\.\d)%$", x)] if m]; assert len(T) == 7, "อ่านตารางไม่ครบ 7 แถว"
    t = next((a for a, c in T if c < 2), None); L[fixed[0]:fixed[1] + 1] = [f"⭐ เกณฑ์จากตารางนี้ (CONSERV < 2%): " + ("ไม่มีค่าใดในตาราง" if t is None else f"{t:.2f} ดอลลาร์ต่อไม้ = {t / mean:.1f} เท่าของ v4 ชุดนี้ ({mean:+.3f} ต่อไม้)")]; return "\n".join(L)


def read(f):
    r = [x for x in csv.DictReader(y for y in io.open(f, encoding="utf-8") if not y.startswith("#")) if x["traded"] == "1"]; return np.array([float(x["pnl"]) for x in r]), np.array([float(x["R"]) for x in r])


def selftest():
    bad = []
    def ok(n, c): print("  OK " if c else "  BAD", n); bad.extend([] if c else [n])
    f = lambda p, R, s=100, up=None: path(np.array([p], float), np.array([R], float), np.array([np.zeros(len(p)) if up is None else up], float), s)[:, 0].tolist()
    ok("แพ้รวมถึง 25% = หยุดทั้งสองแบบ", f([-10, -15], [1, 1]) == [True, True]); ok("แพ้ 24.9 = ไม่หยุด", f([-10, -14.9], [1, 1]) == [False, False])
    ok("ปิดบวกแต่แตะ −R ลึก 25 = หยุดเฉพาะแบบบน", f([5], [25]) == [False, True]); ok("วัดจากจุดสูงสุด ไม่ใช่ทุนเริ่ม: 100 → 140 → 105 = หยุดพอดี", f([40, -35], [1, 1]) == [True, True] and f([40, -34], [1, 1]) == [False, False])
    ok("ลอยขึ้น +40 แล้วปิด +4 (R 5) = หยุดเฉพาะแบบบน · ลอย +33 แล้วไม่ย้อนต่ำกว่าจุดเข้า = ไม่หยุด", f([4], [5], up=[40]) == [False, True] and f([4], [0], up=[33]) == [False, False])
    ok("จุดสูงสุดลอยของไม้แรกยังใช้กับไม้ที่สอง", f([20, -22], [0, 0], up=[30, 0]) == [False, False] and f([20, -23], [0, 0], up=[30, 0]) == [False, True])
    c = dict(h=np.array([11., 15, 12, 99]), l=np.array([9., 8, 5, 0])); ok("กำไรลอยรวมแท่งเข้าและแท่งออก ไม่รวมแท่งหลังออก", (best(c, 0, 2, 1, 10.), best(c, 0, 2, -1, 10.), best(c, 0, 0, 1, 12.)) == (5., 5., 0.))
    row = "".join(f"{a:>6.2f}{a/.5:>5.1f}{9.:>12.1f}%{9.:>10.1f}%{9.:>11.1f}%{v:>8.1f}%\n" for a, v in ((.5, 60), (.75, 40), (1, 20), (1.25, 9), (1.5, 5), (2, 2.1), (2.5, .9))); x = bar(row + "\n⭐ STRESS-test edge bar (5.6-7.0× v4)\n   ORIENTATION (mshift/blk20)=~$1.25/3.5×\nท้าย", .5)
    ok("เกณฑ์มาจากตาราง ไม่เหลือข้อความตายตัว", "2.50 ดอลลาร์ต่อไม้ = 5.0 เท่า" in x and "5.6-7.0" not in x and "3.5×" not in x and x.endswith("ท้าย"))
    def slow(p, R, U, s):
        e = top = hi = float(s); a = b = False
        for x, r, u in zip(p, R, U): hi = max(hi, e + u); b |= e - r <= hi * .75; e += x; hi = max(hi, e); b |= e <= hi * .75; top = max(top, e); a |= e <= top * .75
        return [a, b]
    g = np.random.default_rng(1); n = m = z = 0
    for _ in range(500): p, R = g.normal(.3, 4, 60), g.uniform(2, 12, 60); U = np.maximum(p, 0) + g.uniform(0, 9, 60); s = int(g.integers(60, 400)); a = f(p, R, s, U); n += a != slow(p, R, U, s); m += a[0] and not a[1]; z += a[1]
    ok(f"เท่าวงวนทีละไม้ 500 เส้นทาง (ต่าง {n} · หยุดแบบบน {z}) และบนไม่ต่ำกว่าล่าง (ผิด {m})", n == m == 0 and 0 < z < 500)
    o = np.zeros(50); a = halt(np.full(50, -1.), np.ones(50), o, 100, 30, 5, 2000); b = halt(np.full(50, 1.), np.ones(50), o, 100, 30, 5, 2000); ok("แพ้ทุกไม้ = 1 · ชนะทุกไม้ R เล็ก = 0", a.tolist() == [1, 1] and b.tolist() == [0, 0])
    print("[askstop_ruin] selftest", "ALL PASS" if not bad else f"FAIL {bad}"); return 1 if bad else 0


def main(repo, out, ask=None):
    from pathlib import Path
    sys.path.insert(0, repo + "/Scripts"); import edge_bar_mc as E
    old = E.FACTS; up = dict(zip(("เดิม", "แก้ stop"), facts(repo, out, ask))); T = {"เดิม": read(old), "แก้ stop": read(out)}; assert all(np.array_equal(T["เดิม"][1], v[1]) for v in T.values()), "R เปลี่ยน"
    print(f"กำไรรวม เดิม {T['เดิม'][0].sum():+.1f} · แก้ stop {T['แก้ stop'][0].sum():+.1f} · {len(T['เดิม'][0])} ไม้")
    for nm, f in (("เดิม", old), ("แก้ stop", Path(out))):
        E.FACTS = f; E.load = lambda nm=nm: T[nm]; w = io.StringIO()
        with contextlib.redirect_stdout(w): E.main()
        print(f"\n##### edge_bar_mc · facts {nm}\n{bar(w.getvalue(), T[nm][0].mean())}", flush=True)
    print("\n##### โอกาสที่ EA หยุดเพราะ equity ต่ำกว่าจุดสูงสุด 25% (ล่าง / บน)")
    for s in (100, 1000, 3000):
        for nm, (p, R) in T.items():
            u = up[nm]; h = path(p[None], R[None], u[None], s)[:, 0]; print(f"ทุน {s} · {nm}: ลำดับจริง {'หยุด' if h[0] else 'ไม่หยุด'} / {'หยุด' if h[1] else 'ไม่หยุด'} · " + " · ".join(f"{y} ปี ช่วงละ {b} ไม้ {v[0]:.3f} / {v[1]:.3f}" for y in (1, 5) for b in (20, 1) for v in [halt(p, R, u, s, len(p) * y // 9, b)]), flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv[1:]
    if a == ["--selftest"]: sys.exit(selftest())
    if len(a) not in (2, 3): sys.exit(__doc__)
    main(*a)
