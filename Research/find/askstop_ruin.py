# -*- coding: utf-8 -*-
"""askstop_ruin — CLAIM-0001 ด้วยกำไร v4 ที่แก้ stop ฝั่ง SHORT และโอกาสที่ EA หยุดเองเมื่อ equity ต่ำกว่าจุดสูงสุด 25% (`Include/TrellisRisk.mqh:274`) · SEARCH 2012–2020 · post-hoc
usage: askstop_ruin.py --selftest | <repo> <ไฟล์ facts ฉบับแก้ที่จะสร้าง ต้องยังไม่มี> [โฟลเดอร์ ask_<ปี>.npz]     ไม่ให้โฟลเดอร์ = ค่าประมาณจาก spread เฉลี่ย
- `edge_bar_mc.main()` ของเดิมเรียกสองครั้ง: facts เดิม แล้ว facts ฉบับแก้ · ไม่แก้ไฟล์เดิมทั้ง script และ facts
- โอกาสหยุด: สุ่มไม้คืนที่ช่วงละ 20 ไม้และทีละไม้ · ล่าง = ดูเฉพาะตอนปิดไม้ · บน = ทุกไม้แตะ −R ก่อนปิด (แบบเดียวกับ edge_bar_mc) · lot 0.01 คงที่
- ไม่รวม: เพดานเสี่ยงต่อไม้ เพดานขาดทุนรายวัน และการหยุดหลังแพ้ติดกันของ EA · ไม่ใช่ผลจาก MT5"""
import csv, io, os, sys
import numpy as np
HALT, NB, SEED = .25, 20000, 20271229


def halt(p, R, start, n, blk, nb=NB, seed=SEED):
    """→ (ดูเฉพาะตอนปิด, แตะ −R ก่อนปิดทุกไม้) = สัดส่วนเส้นทางที่ equity เคยต่ำกว่าจุดสูงสุดของ equity ที่ปิดแล้วถึง 25%"""
    g = np.random.default_rng(seed); m = len(p); k = -(-n // blk); hit = np.zeros(2)
    for a in range(0, nb, 1000):
        s = g.integers(0, m - blk + 1, (min(1000, nb - a), k)); i = (s[..., None] + np.arange(blk)).reshape(len(s), -1)[:, :n]; hit += path(p[i], R[i], start).sum(1)
    return hit / nb


def path(p, R, start):
    """แถว = เส้นทาง → (2, เส้นทาง) หยุดหรือไม่"""
    e = start + np.cumsum(p, 1); b = np.c_[np.full(len(e), float(start)), e[:, :-1]]; top = np.maximum.accumulate(b, 1); hi = np.maximum(top, e)
    c = e <= hi * (1 - HALT); return np.stack([c.any(1), (c | (b - R <= top * (1 - HALT))).any(1)])


def facts(repo, out, ask):
    """facts ฉบับแก้: เปลี่ยนเฉพาะช่อง pnl ของไม้ที่เทรด · ผลเดิมต้องสร้างซ้ำได้ทุกไม้ก่อน"""
    import ask_exit as AX, ask_exit_v4 as V4, brain_v1_run as B, edge_bar_mc as E
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    ctx = B.load_ctx()
    if ask:
        Z = [np.load(f"{ask}/ask_{y}.npz") for y in range(2012, 2021)]; t, ao, ah = (np.concatenate([z[k] for z in Z]) for k in ("t", "ao", "ah")); q = AX.approx(ctx); n = len(ctx["o"]) - len(t); assert np.array_equal(t, ctx["tmin"][n:]), "นาทีของ ask ไม่ตรงกับ M1"; ctx = dict(ctx, ao=np.r_[q["ao"][:n], ao], ah=np.r_[q["ah"][:n], ah])
    else: ctx = AX.approx(ctx)
    AX.need(ctx); L = io.open(E.FACTS, encoding="utf-8", newline="").read().splitlines(); h = next(i for i, x in enumerate(L) if not x.startswith("#")); col = L[h].split(","); j = col.index("pnl"); ch = 0
    for i in range(h + 1, len(L)):
        if L[i].startswith("#") or not L[i]: continue
        r = next(csv.DictReader([L[h], L[i]]))
        if r["traded"] != "1": continue
        d = r["date"]; k = ctx["pos"][d + "T" + r["entry_time"]]; s = int(r["dir"]); hi, lo = ctx["lv"][d]; R = hi - lo; e = ctx["o"][k] + ctx["sp"][k] * B.PT + B.SLIP_IN if s == 1 else ctx["o"][k] - B.SLIP_IN; a = (ctx, k, s, e, max(lo, e - R) if s == 1 else min(hi, e + R), R); old, new = V4.OLD(*a)[1], V4.core(*a)[1]; assert abs(old - float(r["pnl"])) < 2e-3, f"ไม้ {d} ไม่เท่า facts เดิม"
        ch += abs(old - new) > 1e-9; x = L[i].split(","); assert len(x) == len(col), "แถวมีเครื่องหมายจุลภาคในช่อง"; x[j] = repr(float(new)) if abs(old - new) > 1e-9 else x[j]; L[i] = ",".join(x)
    with io.open(out, "x", encoding="utf-8", newline="\n") as f: f.write("\n".join(L) + "\n")
    print(f"[facts] ask = {ask or 'ค่าประมาณ'} · เปลี่ยน {ch} ไม้ → {out}")


def read(f):
    r = [x for x in csv.DictReader(y for y in io.open(f, encoding="utf-8") if not y.startswith("#")) if x["traded"] == "1"]; return np.array([float(x["pnl"]) for x in r]), np.array([float(x["R"]) for x in r])


def selftest():
    bad = []
    def ok(n, c): print("  OK " if c else "  BAD", n); bad.extend([] if c else [n])
    f = lambda p, R, s=100: path(np.array([p], float), np.array([R], float), s)[:, 0].tolist()
    ok("แพ้รวมถึง 25% = หยุดทั้งสองแบบ", f([-10, -15], [1, 1]) == [True, True]); ok("แพ้ 24.9 = ไม่หยุด", f([-10, -14.9], [1, 1]) == [False, False])
    ok("ปิดบวกแต่แตะ −R ลึก 25 = หยุดเฉพาะแบบบน", f([5], [25]) == [False, True]); ok("วัดจากจุดสูงสุด ไม่ใช่ทุนเริ่ม: 100 → 140 → 105 = หยุดพอดี", f([40, -35], [1, 1]) == [True, True] and f([40, -34], [1, 1]) == [False, False])
    ok("จุดสูงสุดของไม้เดียวกันไม่นับก่อนปิด", f([40], [20]) == [False, False])
    def slow(p, R, s):
        e = top = float(s); a = b = False
        for x, r in zip(p, R): b |= e - r <= top * .75; e += x; top = max(top, e); a |= e <= top * .75
        return [a, a or b]
    g = np.random.default_rng(1); n = 0
    for _ in range(500): p, R = g.normal(.3, 6, 60), g.uniform(2, 12, 60); n += f(p, R) != slow(p, R, 100)
    ok(f"เท่าวงวนทีละไม้ 500 เส้นทาง (ต่าง {n})", n == 0)
    a = halt(np.full(50, -1.), np.ones(50), 100, 30, 5, 2000); b = halt(np.full(50, 1.), np.ones(50), 100, 30, 5, 2000); ok("แพ้ทุกไม้ = 1 · ชนะทุกไม้ R เล็ก = 0", a.tolist() == [1, 1] and b.tolist() == [0, 0])
    print("[askstop_ruin] selftest", "ALL PASS" if not bad else f"FAIL {bad}"); return 1 if bad else 0


def main(repo, out, ask=None):
    from pathlib import Path
    sys.path.insert(0, repo + "/Scripts"); import edge_bar_mc as E
    old = E.FACTS; facts(repo, out, ask); T = {"เดิม": read(old), "แก้ stop": read(out)}; assert all(np.array_equal(T["เดิม"][1], v[1]) for v in T.values()), "R เปลี่ยน"
    print(f"กำไรรวม เดิม {T['เดิม'][0].sum():+.1f} · แก้ stop {T['แก้ stop'][0].sum():+.1f} · {len(T['เดิม'][0])} ไม้")
    for nm, f in (("เดิม", old), ("แก้ stop", Path(out))): print(f"\n##### edge_bar_mc · facts {nm}"); E.FACTS = f; E.load = lambda nm=nm: T[nm]; E.main()
    print("\n##### โอกาสที่ EA หยุดเพราะ equity ต่ำกว่าจุดสูงสุด 25% (ล่าง = ตอนปิดไม้ · บน = ทุกไม้แตะ −R)")
    for s in (100, 1000, 3000):
        for nm, (p, R) in T.items():
            h = path(p[None], R[None], s)[:, 0]; print(f"ทุน {s} · {nm}: ลำดับจริง {'หยุด' if h[0] else 'ไม่หยุด'} / {'หยุด' if h[1] else 'ไม่หยุด'} · " + " · ".join(f"{y} ปี ช่วงละ {b} ไม้ {v[0]:.3f} / {v[1]:.3f}" for y in (1, 5) for b in (20, 1) for v in [halt(p, R, s, len(p) * y // 9, b)]), flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv[1:]
    if a == ["--selftest"]: sys.exit(selftest())
    if len(a) not in (2, 3): sys.exit(__doc__)
    main(*a)
