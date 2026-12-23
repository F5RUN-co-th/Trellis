#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""de2_run — card DE-2: ยืนยัน posrange ช่วง 12–16 บน M1 ที่ไม่เคยเห็น ด้วย code ของ DE-1 ที่ไม่แก้
ปฏิทินเลื่อนไปข้างหน้า 28 ปี (10,227 วัน = 1,461 สัปดาห์ · วันในสัปดาห์และปีอธิกสุรทินตรงเดิม) เพราะ build_days รับเฉพาะปี ≥ 2012 · `check` พิสูจน์บน SEARCH ว่าไม่เปลี่ยนค่า
usage: de2_run.py --selftest | build <out.npz> <shard> <nshards> <m1.csv…> | check <de1 npz…> -- <npz…> | cover <npz…> | power <npz…> | test <npz…>
cover และ power ไม่คำนวณและไม่พิมพ์ทิศของผล · test ต้องมีบรรทัด DE2-FREEZE ใน card และยังไม่มีไฟล์ผล"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import de1_hourly_direction as D
import numpy as np
CARD = "TRELLIS-010_card_DE2_run.md"; SEED = 20261223; SHIFT = 10227; YEARS = 28; H0, H1 = 12, 16; CUT = 1.645; RHO = (0., .03, .042, .059); SPAN = ("2003-05-05", "2010-12-31"); SHARE, HOURS, GAP = .8, .9, 5; LAST = 18627          # 2020-12-31


def code(): return D.sha((D.code_sha() + D.sha(open(os.path.join(HERE, "de2_run.py"), "rb").read().replace(b"\r\n", b"\n"))).encode())


def ctx_of(files):
    """ctx รูปแบบเดียวกับ load_ctx() จากไฟล์ M1 ที่ระบุ · ปฏิทินเลื่อน 28 ปี · เวลาต้องเพิ่มขึ้นเสมอ"""
    L = [r.split("\t") for f in files for r in open(f, encoding="utf-8").read().splitlines()]; t = np.array([p[0].replace(".", "-") + "T" + p[1][:5] for p in L], "M8[m]").astype(np.int64) + SHIFT * 1440; assert (np.diff(t) > 0).all(), "เวลาซ้ำหรือไม่เรียง"
    if t[-1] // 1440 - SHIFT > LAST: raise SystemExit("[de2] STOP: ไฟล์ M1 มีแท่งหลังปี 2020 (guard/lockbox)")
    A = np.array([[float(v) for v in (p[2], p[3], p[4], p[5], p[8])] for p in L]); day = t // 1440; return dict(t=t.astype("M8[m]"), tmin=t, o=A[:, 0], h=A[:, 1], l=A[:, 2], c=A[:, 3], sp=A[:, 4], hour=(t // 60) % 24, day=day, dow=(day + 4) % 7)


def info(ctx):
    """ต่อปีใน SPAN: ปี · สัดส่วนชั่วโมง 01–21 วันทำการที่มีแท่ง · แท่งต่อวัน · spread ($) · spread เทียบกรอบวัน (มัธยฐาน) · ปีที่ไม่มีแท่ง = 0"""
    t = ctx["tmin"] - SHIFT * 1440; day = t // 1440; hr = (t // 60) % 24; k0 = (hr >= 1) & (hr < 22) & (ctx["dow"] >= 1) & (ctx["dow"] <= 5); yr = t.astype("M8[m]").astype("M8[Y]").astype(int) + 1970; out = []
    for y, a, b in spans():
        k = k0 & (yr == y); r = [y, len(np.unique(t[k] // 60)) / (np.busday_count(a, b) * 21), 0, 0, 0]
        if k.any(): u, f, n = np.unique(day[k], return_index=True, return_counts=True); g = np.maximum.reduceat(ctx["h"][k], f) - np.minimum.reduceat(ctx["l"][k], f); s = np.median(ctx["sp"][k]) / 100; r[2:] = np.median(n), s, s / np.median(g)
        out.append(r)
    return np.array(out, float)


def spans():
    a, b = np.datetime64(SPAN[0]), np.datetime64(SPAN[1]) + 1; return [(y, max(a, np.datetime64(f"{y}-01-01")), min(b, np.datetime64(f"{y + 1}-01-01"))) for y in range(int(SPAN[0][:4]), int(SPAN[1][:4]) + 1)]


def build(path, shard, ns, files):
    from opportunity_validation import build_days, trig_trade
    ctx = ctx_of(files); every = build_days(ctx); days = every[shard::ns]; fast = {k: v.tolist() if k in ("o", "h", "l", "c", "sp", "hour", "dow") else v for k, v in ctx.items()}; X, E, P, C, miss = D.rows(ctx, days, D.close_out(fast, trig_trade))
    np.savez(path, info=info(ctx), bars=np.unique(ctx["day"]) - SHIFT, X=X, P=P, C=C, R=np.array([x["R"] for x in days]), day=np.array([int(np.datetime64(x["dts"], "D").astype(int)) - SHIFT for x in days]), part=np.array([shard, ns, len(every)]), code=code(), src=D.sha("".join(D.sha(open(f, "rb").read()) for f in files).encode()))
    print(f"shard {shard}: วัน {len(days)} · เหตุการณ์ {int(np.isfinite(P[..., 0]).sum())} · ปิดที่แท่งสุดท้าย {int(C.sum())} · ข้าม {miss}")


def load(files):
    Z = [np.load(f) for f in files]; q = np.array([z["part"] for z in Z]); assert sorted(q[:, 0]) == list(range(q[0, 1])) and (q[:, 1:] == q[0, 1:]).all(), "shard ไม่ครบ"; assert {str(z["code"]) for z in Z} == {code()} and len({str(z["src"]) for z in Z}) == 1, "code หรือข้อมูลคนละชุด"
    A = {k: np.concatenate([z[k] for z in Z]) for k in ("X", "P", "C", "R", "day")}; o = np.argsort(A["day"]); A = {k: v[o] for k, v in A.items()}; assert len(np.unique(A["day"])) == len(o) == q[0, 2], "จำนวนวันไม่ครบ"; A["info"], A["bars"] = Z[0]["info"], Z[0]["bars"]; A["yr"] = A["day"].astype("M8[D]").astype("M8[Y]").astype(int) + 1970; return A


def check(old, new):
    """SEARCH ผ่านปฏิทินที่เลื่อน ต้องเท่า npz ของ DE-1 ทุกค่า · ไม่พิมพ์ผลกำไร"""
    O, N = D.load(old), load(new); d = np.array([str(x) for x in N["day"].astype("M8[D]")]); m = d >= "2012"; same = list(d[m]) == list(O["dts"]); bad = [k for k in ("X", "P", "C", "R") if not (same and np.array_equal(O[k], N[k][m], equal_nan=k != "C"))]          # ปี 2011 มีเฉพาะฝั่งที่เลื่อนปฏิทิน (DE-1 ใช้เป็นประวัติของ R เท่านั้น)
    print(f"[check] วัน {m.sum()} (ก่อน 2012 อีก {(~m).sum()}) · วันตรงกัน {same} · ตารางที่ไม่ตรง {bad} · {'FAIL' if bad or not same else 'PASS'}"); return 1 if bad or not same else 0


def cell(A):
    """→ คะแนน posrange (วัน, 5) กำไรสองฝั่งต่อ R และ y · ไม่มีคะแนนหรือไม่มีไม้ = 0"""
    z = D.trail(A["X"])[..., D.NAMES.index("posrange")][:, H0 - D.DAY[0]:H1 - D.DAY[0] + 1]; k = len(D.OPEN) + H0 - D.DAY[0]; P = A["P"][:, k:k + H1 - H0 + 1] / A["R"][:, None, None]; ok = np.isfinite(P).all(2) & (z != 0); return np.where(ok, z, 0), np.where(ok[..., None], P, 0)


def share(A):
    """สัดส่วนของช่อง 12–16 (วันจันทร์–ศุกร์ในปฏิทิน) ที่มีเหตุการณ์ ทุกปีใน SPAN (ไม่มีแถว = 0) · ใช้เลือกปีแรก ไม่ใช้ผลกำไร"""
    k = len(D.OPEN) + H0 - D.DAY[0]; n = np.isfinite(A["P"][:, k:k + H1 - H0 + 1]).all(2).sum(1); return {y: n[A["yr"] == y].sum() / (np.busday_count(a, b) * (H1 - H0 + 1)) for y, a, b in spans()}


def hole(bars, a, b):
    """ช่วงวันทำการติดกันที่ยาวที่สุดใน [a, b) ที่ไม่มีแท่ง รวมหัวและท้ายช่วง → (จำนวนวัน, วันแรก) · 2011–2020 มากสุด 2"""
    d = np.arange(a, b); d = d[np.is_busday(d)]; no = ~np.isin(d.astype("M8[D]").astype(int), bars); n = best = 0; at = None
    for i, v in enumerate(no):
        n = n + 1 if v else 0
        if n > best: best, at = n, str(d[i - n + 1])
    return best, at


def use(A):
    """ปีแรกที่ใช้ = ปีแรกซึ่งปีนั้นและทุกปีหลังจากนั้นมีเหตุการณ์ ≥ SHARE และชั่วโมงที่มีแท่ง ≥ HOURS · ตัดหลังคำนวณคะแนนแล้ว (ปีก่อนหน้าเป็นประวัติได้)"""
    if not (A["day"] >= int(np.datetime64(SPAN[0], "D").astype(int))).all() or not (A["day"] <= int(np.datetime64(SPAN[1], "D").astype(int))).all(): raise SystemExit(f"[de2] STOP: มีวันนอกช่วง {SPAN[0]} ถึง {SPAN[1]}")
    s = share(A); hc = {int(r[0]): r[1] for r in A["info"]}; y0 = None
    for y in sorted(s, reverse=True):
        if s[y] < SHARE or hc[y] < HOURS: break
        y0 = y
    if y0 is None: raise SystemExit("[de2] STOP: ไม่มีปีที่ข้อมูลครบพอ")
    g, at = hole(A["bars"], [a for y, a, _b in spans() if y == y0][0], np.datetime64(SPAN[1]) + 1)
    if g > GAP: raise SystemExit(f"[de2] STOP: วันทำการไม่มีแท่งติดกัน {g} วัน เริ่ม {at} (เพดาน {GAP})")
    return y0, A["yr"] >= y0


def cover(files):
    A = load(files); s = share(A); [print(f"{int(r[0])}: ชั่วโมงที่มีแท่ง {r[1]:.3f} · แท่งต่อวัน {r[2]:.0f} · spread ${r[3]:.2f} = {r[4]:.4f} ของกรอบวัน") for r in A["info"]]; y0, m = use(A); print("สัดส่วนช่อง 12–16 ที่มีเหตุการณ์: " + " · ".join(f"{y} {v:.3f}" for y, v in s.items()) + f"\nปีแรกที่ใช้ {y0} · วัน {m.sum()} · R มัธยฐานรายปี ($): " + " · ".join(f"{y} {np.median(A['R'][A['yr'] == y]):.2f}" for y in np.unique(A["yr"])) + f" · ปิดที่แท่งสุดท้าย {int(A['C'][m].sum())} ไม้"); return 0


def day_sums(z, P):
    """รายวัน: ผลรวมคะแนน × y · กำไรสุทธิของกติกา |คะแนน| ≥ CUT · กำไรของการถือ long เวลาเดียวกัน · จำนวนไม้"""
    y = P[..., 0] - P[..., 1]; s = np.abs(z) >= CUT; net = np.where(z > 0, P[..., 0], P[..., 1]); return (z * y).sum(1), np.where(s, net, 0).sum(1), np.where(s, P[..., 0], 0).sum(1), s.sum(1)


def up(v): return v.mean() / (v.std(ddof=1) / np.sqrt(len(v)))


def flips(T, n, g): u = T / np.sqrt((T ** 2).sum()); return np.concatenate([(g.integers(0, 2, (min(1000, n - i), len(T))) * 2. - 1) @ u for i in range(0, n, 1000)])


def power(files):
    """ลบความสัมพันธ์จริงด้วยการสลับฝั่งทั้งวัน แล้วใส่ corr ที่รู้ค่า · ไม่พิมพ์ t หรือกำไรจริงของกติกา"""
    A = load(files); z, P = cell(A); y0, m = use(A); z, P = z[m], P[m]; g = np.random.default_rng(SEED + 1); ok = z != 0; y = P[..., 0] - P[..., 1]; sd, sx = (np.sqrt((v[ok] ** 2).mean()) for v in (y, z)); T = (z * y).sum(1); G = sd / sx * (z ** 2).sum(1); s = np.abs(z) >= CUT; cost = np.where(s, P.mean(2), 0).sum(1); half = np.where(s, np.sign(z) * y / 2, 0).sum(1); gain = np.where(s, np.abs(z), 0).sum(1) / sx * sd / 2; out = {}
    print(f"[DE-2] ปี {y0} ขึ้นไป · วัน {len(z)} · วันที่มีคะแนน {int(ok.any(1).sum())} · เหตุการณ์ {int(ok.sum())} · ไม้ของเกณฑ์รอง {int(s.sum())} · ต้นทุน (โยนเหรียญ) {-P[ok].mean():.4f} R")
    for r in RHO: f = g.integers(0, 2, (4000, len(z))) * 2. - 1; S = f * T + r * G; t = S.sum(1) / np.sqrt((S ** 2).sum(1)); N = cost + f * half + r * gain; q = N.mean(1) / (N.std(1, ddof=1) / np.sqrt(N.shape[1])); out[r] = (t > 1.645).mean(); print(f"corr {r}: เกณฑ์หลักผ่าน {out[r]:.3f} · เกณฑ์รอง (ก) ผ่าน {(q > 1.645).mean():.3f} · กำไรสุทธิคาด {(cost.sum() + r * gain.sum()) / max(s.sum(), 1):+.4f} R/ไม้")
    print(f"เงื่อนไข ≥ 0.80 ที่ corr 0.059: {'ผ่าน' if out[.059] >= .8 else 'ไม่ผ่าน = หยุด ไม่ test ไม่ลดเกณฑ์ ไม่เปลี่ยนช่วงปี'}"); print(freeze_line(files) if out[.059] >= .8 else "ไม่พิมพ์บรรทัด freeze"); return 0 if out[.059] >= .8 else 1


def freeze_line(files): return "DE2-FREEZE sha256 " + D.sha((code() + "".join(sorted(D.sha(open(f, "rb").read()) for f in files))).encode())


def test(files):
    A = load(files); z, P = cell(A); y0, m = use(A); z, P, yr = z[m], P[m], A["yr"][m]; T, net, lng, n = day_sums(z, P); y = P[..., 0] - P[..., 1]; t = T.sum() / np.sqrt((T ** 2).sum()); p = (1 + (flips(T, 200000, np.random.default_rng(SEED)) >= t).sum()) / 200001; c = T.sum() / np.sqrt((z ** 2).sum() * (y ** 2).sum()); print(f"[DE-2] ปี {y0} ขึ้นไป · วัน {len(T)} · เกณฑ์หลัก: t {t:+.2f} · p ด้านเดียว {p:.4f} · corr {c:+.4f} · {'ผ่าน' if p <= .05 else 'ไม่ผ่าน'}\nรายปี (Σ คะแนน × y): " + " · ".join(f"{q} {T[yr == q].sum():+.2f}" for q in np.unique(yr)))
    if p <= .05: a, b = up(net), up(net - lng); print(f"เกณฑ์รอง: ไม้ {n.sum()} · สุทธิ {net.sum() / n.sum():+.4f} R/ไม้ t {a:+.2f} · เทียบถือ long เวลาเดียวกัน {(net - lng).sum() / n.sum():+.4f} R/ไม้ t {b:+.2f} · {'ผ่าน' if min(a, b) > 1.645 else 'ไม่ผ่าน'}\nสุทธิรายปี (R): " + " · ".join(f"{q} {net[yr == q].sum():+.2f}" for q in np.unique(yr)))


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    import calendar, tempfile
    def ctx(*T):
        with tempfile.TemporaryDirectory() as q:
            p = os.path.join(q, "a.csv"); open(p, "w", encoding="utf-8").write("".join(f"{s}\t1\t2\t0\t1\t5\t0\t30\n" for s in T))
            try: return len(ctx_of([p])["o"])
            except SystemExit: return "หยุด"
    ok("ไฟล์ M1 ที่มีแท่งหลังปี 2020 = หยุดตั้งแต่อ่าน", [ctx("2005.01.03\t10:00:00", e) for e in ("2020.12.31\t23:59:00", "2021.01.01\t00:00:00", "2024.05.01\t10:00:00")] == [2, "หยุด", "หยุด"])
    a = np.arange(np.datetime64("2003-01-01"), np.datetime64("2021-01-01")); b = a + SHIFT; ymd = lambda v: [(int(str(x)[:4]), str(x)[4:]) for x in v]; ok("เลื่อน 28 ปี: วันเดือนและวันในสัปดาห์เดิมทุกวัน 2003–2020", all(q == (y + YEARS, r) for (y, r), q in zip(ymd(a), ymd(b))) and SHIFT % 7 == 0 and calendar.isleap(2032))
    g = np.random.default_rng(3); n = 2000; z = g.normal(size=(n, 5)) * (g.random((n, 5)) < .9); y = g.normal(size=(n, 5)); mk = lambda q: np.stack([q / 2 - .02, -q / 2 - .02], 2); T, net, lng, k = day_sums(z, mk(y)); i = np.argwhere(np.abs(z) >= CUT); ok("เกณฑ์รองตรงกับการนับทีละไม้", np.isclose(net.sum(), sum(np.sign(z[j, h]) * y[j, h] / 2 - .02 for j, h in i)) and np.isclose(lng.sum(), sum(y[j, h] / 2 - .02 for j, h in i)) and k.sum() == len(i))
    t = lambda r: (lambda S: S.sum() / np.sqrt((S ** 2).sum()))(day_sums(z, mk(y + r * z))[0]); F = flips(T, 20000, np.random.default_rng(1)); ok(f"null: 5% บน = {np.quantile(F, .95):.2f} · ใส่ผลบวก t {t(.1):+.1f} ผลลบ {t(-.1):+.1f}", abs(np.quantile(F, .95) - 1.645) < .06 and t(.1) > 5 and t(-.1) < -5)
    d = np.arange(np.datetime64("2004-01-01"), np.datetime64("2011-01-01")); d = d[np.is_busday(d)].astype(int); yr = d.astype("M8[D]").astype("M8[Y]").astype(int) + 1970; P = np.zeros((len(d), len(D.SLOTS), 2)); q = np.flatnonzero(yr == 2005); P[q[:len(q) // 2]] = np.nan; hc = np.array([[y, 1., 0, 0, 0] for y in range(2003, 2011)]); A = dict(P=P, day=d, yr=yr, info=hc, bars=np.arange(12000, 15100)); y0, m = use(A); ok("ปีแรกที่ใช้ = หลังปีที่ข้อมูลไม่ครบปีสุดท้าย", y0 == 2006 and set(yr[m]) == {2006, 2007, 2008, 2009, 2010} and abs(share(A)[2005] - .5) < .01 and share(A)[2003] == 0)
    def stop(A):
        try: return use(A)[0]
        except SystemExit: return "หยุด"
    out = lambda s: dict(A, day=np.r_[d[:-1], int(np.datetime64(s, "D").astype(int))]); ok("มีวันนอกช่วง (2011 · guard · ก่อน 2003-05-05) = หยุด", [stop(out(s)) for s in ("2010-12-31", "2011-01-03", "2021-06-01", "2003-05-02")] == [2006, "หยุด", "หยุด", "หยุด"])
    k = yr != 2008; low = hc.copy(); low[4, 1] = .89; ok("ปีที่ไม่มีแถวเลยหรือชั่วโมงขาดเกิน = ไม่ผ่าน", use(dict(P=P[k], day=d[k], yr=yr[k], info=hc, bars=A["bars"]))[0] == 2009 and stop(dict(P=P[yr < 2010], day=d[yr < 2010], yr=yr[yr < 2010], info=hc, bars=A["bars"])) == "หยุด" and use(dict(A, info=low))[0] == 2008); e = int(np.datetime64("2010-12-31", "D").astype(int)); cutb = lambda a, b: dict(A, bars=np.r_[np.arange(12000, a), np.arange(b, 15100)]); ok("วันทำการหายติดกันเกิน 5 หรือไฟล์จบก่อนกำหนด = หยุด · หายในปีที่ไม่ใช้ = ผ่าน", stop(cutb(e - 21, 15100)) == "หยุด" and stop(cutb(e - 600, e - 590)) == "หยุด" and stop(cutb(e - 600, e - 596)) == 2006 and stop(cutb(12600, 12700)) == 2006)
    print(f"[de2_run] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "build" and len(f) >= 4: build(f[0], int(f[1]), int(f[2]), f[3:]); return 0
    if m == "check" and "--" in f: i = f.index("--"); return check(f[:i], f[i + 1:])
    if m == "cover" and f: return cover(f)
    if m == "power" and f: return power(f)
    if m == "test" and f:
        if freeze_line(f) not in open(os.path.join(HERE, "..", "Plan", CARD), encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด DE2-FREEZE ของ code + npz ชุดนี้ใน card"); return 2
        try: out = open(os.path.join(os.path.dirname(os.path.abspath(f[0])), "de2_test_result.txt"), "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f)
        finally: sys.stdout = keep; out.close()
        print(open(out.name, encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
