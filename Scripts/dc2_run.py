#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dc2_run — ช่อง D/2ชม ของ EV-1 (ราคาย้อนสวนหลังแท่งยืนยัน DC) บน M1 ก่อนปี 2011 (sim) · นิยาม exit และ null = ev1_events ไม่แก้ · ปฏิทินที่เลื่อน = de2_run
usage: dc2_run.py --selftest | check <ev1 npz> <ev1 tick.csv> <m1.csv…> | build <out.npz> <โฟลเดอร์ tick ดิบ> <m1.csv…> | cover <npz> <de2 npz…> | power <npz> <de2 npz…> | test <npz> <de2 npz…>
cover และ power ไม่พิมพ์ทิศหรือผล · test เปิดได้ตามลำดับใน pre2011_seq เท่านั้น"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import de2_data as DD, de2_run as R2, ev1_events as E1
import numpy as np
from datetime import datetime, timedelta, timezone
D = R2.D; CARD = "TRELLIS-010_card_DC2_run.md"; SEED = 20270304; LEVEL = .05; NEED = .8; MU = .0037; SHARE = .8; FULL = .8; PART = ((60, 480), (480, 1260)); K = E1.KIND.index("D"); COL = ("w", "R", "two", "pos", "r60", "sp", "tmin")


def code(): return D.sha((R2.code() + E1.code() + "".join(D.sha(open(os.path.join(HERE, f), "rb").read().replace(b"\r\n", b"\n")) for f in ("de2_data.py", "dc2_run.py", "dc2_delay.py"))).encode())
def freeze_line(files): return "DC2-FREEZE sha256 " + D.sha((code() + str(LEVEL) + "".join(sorted(D.sha(open(f, "rb").read()) for f in files))).encode())



def first_ticks(folder, minutes):
    """นาทีตามเวลา server → (bid, spread เป็น point) ของ tick แรกที่ไม่เสียในนาทีนั้น · ตัด tick เสียแบบเดียวกับ de2_data.m1 (ย้อนหลายชั่วโมงจนครบ H tick · ชั่วโมงถัดไปหนึ่งชั่วโมง)"""
    have = sorted(datetime.strptime(y + f[:7], "%Y%m%d_%H") for y in os.listdir(folder) if y.isdigit() for f in os.listdir(os.path.join(folder, y)) if f.endswith(".bi5")); at = {t: i for i, t in enumerate(have)}; H = DD.RUN + 1; out, want = {}, {}
    raw = lambda i: DD.decode(open(DD.path(folder, have[i]) + ".bi5", "rb").read()) if 0 <= i < len(have) else np.empty(0, DD.REC); cents = lambda v: float(f"{int(v) * .001:.2f}")
    for m in minutes: u = (datetime(1970, 1, 1) + timedelta(minutes=int(m))).replace(tzinfo=DD.EET).astimezone(timezone.utc).replace(tzinfo=None); want.setdefault(u.replace(minute=0), []).append((u.minute, int(m)))
    for h, L in want.items():
        if h not in at: continue
        i = at[h]; a, k, b, n = raw(i - 1)[-H:], raw(i), raw(i + 1)[:H], i - 2
        while len(a) < H and n >= 0: a = np.concatenate([raw(n), a])[-H:]; n -= 1
        k = k[~DD.broken(np.concatenate([a, k, b]))[len(a):len(a) + len(k)]]; ms = k["ms"].astype(np.int64)
        for q, m in L:
            j = int(np.searchsorted(ms, q * 60000))
            if j < len(ms) and ms[j] < (q + 1) * 60000: b0, a0 = cents(k["bid"][j]), cents(k["ask"][j]); out[m] = (b0, round((a0 - b0) * 100, 1))
    return out


def day_cover(ctx, tab):
    """ต่อวัน: สัดส่วนนาทีที่มีแท่งใน 01–08 และ 08–21 (ศุกร์ถึง 18:00)"""
    out = []
    for x in tab: t = ctx["tmin"][x["a"]:x["b"]] % 1440; out.append([((t >= a) & (t < min(b, 1080 if x["dow"] == 5 else b))).sum() / (min(b, 1080 if x["dow"] == 5 else b) - a) for a, b in PART])
    return np.array(out)


def redo(ctx, tab, A):
    """ctx มี ask = คำนวณผลสองฝั่งใหม่ด้วย ask_exit.walk (two0 = ผลด้วย exit เดิม รายงานอย่างเดียว) · ไม่มี ask = ผลเดิม"""
    if "ao" not in ctx: return A
    import ask_exit as AX
    fin, late = (np.array([x[k] for x in tab])[A["j"]] for k in ("fin", "late")); day, two = AX.walk(ctx, A["q"] + 1, fin, late, A["R"], None, A["sp"]); return dict(A, day=day, two=two, two0=A["two"])


def rows(ctx, tick=None):
    """→ แถวเหตุการณ์ D ตาม EV-1 + วันจริง (เลื่อนกลับ) · tick = {นาทีที่เลื่อนแล้ว: spread}"""
    tab = E1.table(ctx); A = redo(ctx, tab, E1.assemble(ctx, tab, tick)); m = A["kind"] == K; B = {k: A[k][m] for k in COL + ("two0",) if k in A}; return dict(B, j=A["j"][m], date=A["date"] - R2.SHIFT, tmin=B["tmin"] - R2.SHIFT * 1440, avg=ctx["sp"][A["q"][m] + 1], open=ctx["o"][A["q"][m] + 1], full=day_cover(ctx, tab))


def check(old, tick, files):
    """2012–2020 ผ่านทางนี้ต้องเท่าแถว D ของ npz ที่ freeze ของ EV-1 ทุกค่า · t ผ่าน daily และ tval ต้องเท่า CLAIM-0026 (SEARCH เปิดผลแล้ว)"""
    O = dict(np.load(old)); m = O["kind"] == K; T = {int(np.datetime64(r.split(",")[0].replace(" ", "T"), "m").astype(int)) + R2.SHIFT * 1440: float(r.split(",")[1]) for r in open(tick, encoding="utf-8").read().splitlines()[1:]}
    N = rows(R2.ctx_of(files, False), T); n = N["date"][N["j"]] >= int(np.datetime64("2012-01-01", "D").astype(int)); bad = [k for k in COL if not np.array_equal(O[k][m], N[k][n])] + ([] if np.array_equal(O["date"][O["j"][m]], N["date"][N["j"][n]]) else ["วัน"]); t = tval(daily(N, 2012)[0]); bad += [] if round(t, 2) == -3.54 else ["t"]
    d = N["date"].astype("M8[D]").astype("M8[Y]").astype(int) + 1970; f = (N["full"] >= FULL).all(1); print(f"[dc2 check] เหตุการณ์ {int(m.sum())} · t บน SEARCH {t:+.3f} (CLAIM-0026: -3.54) · ที่ไม่ตรง {bad} · {'FAIL' if bad else 'PASS'}\nวันที่ครบ (นาทีที่มีแท่ง ≥ {FULL} ทั้งสองช่วง) ต่อวันทำการ: " + " · ".join(f"{y} {f[d == y].sum() / np.busday_count(f'{y}-01-01', f'{y + 1}-01-01'):.3f}" for y in np.unique(d))); return 1 if bad else 0


def build(path, folder, files):
    ctx = R2.ctx_of(files, True); A = rows(ctx); T = first_ticks(folder, np.unique(A["tmin"])); hit = np.array([t in T for t in A["tmin"].tolist()]); off = np.array([abs(T[t][0] - o) > .011 for t, o in zip(A["tmin"].tolist(), A["open"]) if t in T]); print(f"เหตุการณ์ {len(hit)} · ไม่มี tick {int((~hit).sum())} · bid ของ tick แรกไม่ตรง open {int(off.sum())}")
    if (~hit).any() or off.any(): raise SystemExit("[dc2] STOP: tick ดิบไม่ตรงกับ M1 (M1 ต้องสร้างจาก tick ชุดเดียวกัน)")
    A = rows(ctx, {t + R2.SHIFT * 1440: s for t, (_b, s) in T.items()}); np.savez(path, exit="ask", code=code(), src=D.sha("".join(D.sha(open(f, "rb").read()) for f in files).encode()), **A); print(f"{path}: วัน {len(A['date'])}")


def load(f, de2):
    """→ แถวที่ใช้ ปีแรก และผลรวมรายวัน (ทิศตาม DC × y) กับจำนวนไม้ต่อวัน · ปีแรก = ที่ช้ากว่าระหว่าง DE-2 กับความครบของวันในใบนี้"""
    A = dict(np.load(f)); assert str(A["code"]) == code() and str(A["exit"]) == "ask" and "two0" in A, "npz สร้างจาก code หรือ exit อื่น"; B = R2.load(de2); assert str(A["src"]) == str(np.load(de2[0])["src"]), "M1 คนละชุดกับ DE-2"; y0, s = pick(A, R2.use(B)[0]); return A, y0, s


def pick(A, first):
    yr = A["date"].astype("M8[D]").astype("M8[Y]").astype(int) + 1970; ok = (A["full"] >= FULL).all(1); s = {y: ok[yr == y].sum() / np.busday_count(a, b) for y, a, b in R2.spans()}; y1 = None
    for y in sorted(s, reverse=True):
        if s[y] < SHARE: break
        y1 = y
    if y1 is None: raise SystemExit("[dc2] STOP: ไม่มีปีที่วันครบพอ")
    return max(first, y1), s


def daily(A, y0):
    yr = A["date"].astype("M8[D]").astype("M8[Y]").astype(int) + 1970; n = len(yr); y = (A["two"][:, 0] - A["two"][:, 1]) / A["R"]; T = np.bincount(A["j"], A["w"] * y, n); N = np.bincount(A["j"], minlength=n); k = (yr >= y0) & (N > 0); return T[k], N[k], yr[k], k


def decide(T):
    """→ t และ p ด้านเดียว (ทิศลบ = ย้อน) · ใช้โดย test, check และ selftest"""
    t = tval(T); g = np.random.default_rng(SEED); return t, (1 + sum(int((tval(flips(g, T, 1000)) <= t).sum()) for _ in range(200))) / 200001


def tval(S): return S.sum(-1) / np.sqrt((S ** 2).sum(-1))
def flips(g, T, B): return (g.integers(0, 2, (B, len(T))) * 2. - 1) * T


def find(T, N, mu, g, B=20000):
    """อัตราพบ (ด้านเดียว ทิศย้อน) เมื่อใส่ผลย้อน mu R/ไม้ในผลที่สลับเครื่องหมายทั้งวัน → ที่ 5% และ 2.5%"""
    t = np.concatenate([tval(flips(g, T, 2000) - 2 * mu * N) for _ in range(B // 2000)]); return (t < -1.645).mean(), (t < -1.96).mean()


def cover(f, de2): A, y0, s = load(f, de2); T, N, _y, _k = daily(A, y0); print("วันที่ครบต่อวันทำการ: " + " · ".join(f"{y} {v:.3f}" for y, v in s.items()) + f"\nปีแรกที่ใช้ {y0} · วันที่มีเหตุการณ์ {len(T)} · เหตุการณ์ {int(N.sum())} ({N.mean():.1f} ต่อวัน)"); return 0


def power(f, de2):
    A, y0, _s = load(f, de2); T, N, _y, k = daily(A, y0); g = np.random.default_rng(SEED + 1); m = k[A["j"]]; c = -(A["two"][m].mean(1) / A["R"][m]).mean(); out = 0; print(f"[DC2] ปี {y0} ขึ้นไป · วัน {len(T)} · เหตุการณ์ {int(N.sum())} · ต้นทุน (โยนเหรียญ) {c:.4f} R/ไม้")
    for mu in (0, MU / 2, .75 * MU, MU): a, b = find(T, N, mu, g); out = a if LEVEL == .05 else b; print(f"ผลย้อน {mu:.4f} R/ไม้: พบ {a:.3f} ที่ 5% · {b:.3f} ที่ 2.5%")
    ok = out >= NEED; print(f"ระดับ {LEVEL}: {'ผ่าน' if ok else 'ไม่ผ่าน = หยุด ไม่ test'} (ต้อง ≥ {NEED} ที่ {MU})"); print(freeze_line([f] + de2) if ok else R2.Q.stop_line("DC2", out, R2.base(A["src"]), freeze_line([f] + de2))); return 0 if ok else 1


def test(f, de2):
    A, y0, _s = load(f, de2); T, N, yr, k = daily(A, y0); t, p = decide(T); m = k[A["j"]]; w = A["w"][m]; P = A["two"][m] / A["R"][m][:, None]; net = np.where(w > 0, P[:, 1], P[:, 0]); r = E1.partial(dict(A, kind=np.zeros(len(A["j"]))), m, "2ชม")
    print(f"[DC2] ปี {y0} ขึ้นไป · วัน {len(T)} · ไม้ {int(N.sum())} · t {t:+.2f} · p ด้านเดียว (ย้อน) {p:.5f} · {'ผ่าน' if p <= LEVEL else 'ไม่ผ่าน'} ที่ {LEVEL} · ย้อนเฉลี่ย {-T.sum() / N.sum() / 2:+.4f} R/ไม้ก่อนต้นทุน · t หลังหัก posrange, ret60 {r:+.2f}\nเทรดสวนหลังต้นทุน {net.mean():+.4f} R/ไม้ (รายงานอย่างเดียว) · รายปี (Σ ทิศ × y): " + " · ".join(f"{q} {T[yr == q].sum():+.2f}" for q in np.unique(yr)))
    print(f"ด้วย exit เดิม (รายงานอย่างเดียว): t {tval(daily(dict(A, two=A['two0']), y0)[0]):+.2f}"); return p <= LEVEL


def selftest():
    import lzma, tempfile
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    g = np.random.default_rng(9); ctx = E1.scene(g, "jump", 300); A = rows(ctx); B = E1.assemble(ctx, E1.table(ctx)); m = B["kind"] == K; ok(f"แถว D ({m.sum()}) เท่า EV-1 และวันที่เลื่อนกลับ", m.sum() > 300 and np.array_equal(A["two"], B["two"][m]) and np.array_equal(A["date"] + R2.SHIFT, B["date"])); ok("วันครบ = 1 เมื่อมีทุกนาที", np.allclose(A["full"], 1))
    T2 = rows(ctx, {int(t) + R2.SHIFT * 1440: 500. for t in A["tmin"]}); ok("spread ของ tick แรกเข้าถึงกำไรทุกไม้", (T2["sp"] == 500).all() and (T2["two"][:, 0] < A["two"][:, 0]).mean() > .99)
    import ask_exit as AX
    Q = rows(AX.approx(ctx)); s = np.abs(Q["two"][:, 1] - A["two"][:, 1]) > 1e-9; ok(f"ctx มี ask: LONG และ two0 เท่าเดิมทุกไม้ · SHORT เปลี่ยน {s.mean():.3f} · ไม่มี ask = ไม่มี two0", np.array_equal(Q["two0"], A["two"]) and np.array_equal(Q["two"][:, 0], A["two"][:, 0]) and s.any() and "two0" not in A and all(np.array_equal(Q[k], A[k]) for k in COL if k != "two"))
    n = 1700; N = g.poisson(7, n); T = g.normal(size=n) * np.sqrt(N) * .27; a = find(T, N, 0, g); b = find(T, N, .02, g); c = find(T, N, -.02, g); ok(f"ไม่มีผล {a[0]:.3f} / {a[1]:.3f} · ผลย้อนพบ {b[0]:.2f} · ผลไปต่อพบ {c[0]:.2f}", abs(a[0] - .05) < .01 and abs(a[1] - .025) < .006 and b[0] > .9 and c[0] < .01)
    d = np.arange(np.datetime64("2003-05-05"), np.datetime64("2011-01-01")); d = d[np.is_busday(d)].astype(int); yr = d.astype("M8[D]").astype("M8[Y]").astype(int) + 1970; F = np.ones((len(d), 2)); F[np.flatnonzero(yr == 2005)[:80], 1] = .5; Q = dict(date=d, full=F); ok("ปีที่วันไม่ครบถูกตัด และใช้ปีที่ช้ากว่า DE-2", pick(Q, 2003)[0] == 2006 and pick(Q, 2008)[0] == 2008)
    n = 1500; yr = np.repeat(np.arange(2003, 2009), 250); d = np.array([(np.datetime64(f"{y}-01-01") + i).astype(int) for y in range(2003, 2009) for i in range(250)]); j = np.repeat(np.arange(n), 4); w = g.choice([-1., 1.], 4 * n); R = 1 + g.random(4 * n)
    def made(mu, early=0.): y = 2 * w * np.where(yr[j] < 2005, early, mu) + g.normal(size=4 * n) * .3; return dict(date=d, j=j, w=w, R=R, two=np.c_[y * R / 2, -y * R / 2])
    r = [decide(daily(made(*a), 2005)[0]) for a in ((-.03,), (.03,), (0., -1.))]; ok(f"เส้นทางตัดสิน: ย้อน p {r[0][1]:.5f} · ไปต่อ p {r[1][1]:.5f} · ผลเฉพาะปีที่ถูกตัด p {r[2][1]:.3f}", r[0][0] < 0 and r[0][1] < .001 and r[1][0] > 0 and r[1][1] > .999 and r[2][1] > .01)
    T, N, _y, k = daily(made(-.03), 2005); ok("รายวัน: เฉพาะปีที่ใช้ วันละ 4 ไม้", len(T) == 1000 and (N == 4).all() and k.sum() == 1000)
    with tempfile.TemporaryDirectory() as q:
        os.makedirs(os.path.join(q, "2005"))
        def put(h, bid): k = np.zeros(len(bid), DD.REC); k["ms"] = 1000 * np.arange(len(bid)); k["bid"] = bid; k["ask"] = k["bid"] + 450; open(DD.path(q, datetime(2005, 7, 5, h)) + ".bi5", "wb").write(lzma.compress(k.tobytes(), lzma.FORMAT_ALONE)); return k
        L = [put(7, [430000] * 5), put(8, [380000]), put(9, [380000, 380000, 430000, 430000, 430000, 430000])]; x = DD.broken(np.concatenate(L)); s0 = int(np.datetime64("2005-07-05T12:00", "m").astype(int)); ok("กลุ่ม tick เสียที่คร่อมชั่วโมงซึ่งมีหนึ่ง tick ถูกตัดเหมือน m1", x.tolist() == [False] * 5 + [True] * 3 + [False] * 4 and first_ticks(q, [s0]) == {s0: (430.0, 45.0)})
    with tempfile.TemporaryDirectory() as q:
        os.makedirs(os.path.join(q, "2005")); k = np.zeros(6, DD.REC); k["ms"] = [500, 61000, 61500, 62000, 180000, 181000]; k["bid"] = [430000, 430100, 460000, 430110, 430200, 430210]; k["ask"] = k["bid"] + 450; h = datetime(2005, 7, 5, 9); open(DD.path(q, h) + ".bi5", "wb").write(lzma.compress(k.tobytes(), lzma.FORMAT_ALONE)); s0 = int(np.datetime64("2005-07-05T12:00", "m").astype(int)); r = first_ticks(q, [s0, s0 + 1, s0 + 2, s0 + 3, s0 + 60]); ok("tick แรกของนาที: 09:00 UTC = 12:00 server ฤดูร้อน · นาทีไม่มี tick = ไม่มีค่า", r == {s0: (430.0, 45.0), s0 + 1: (430.1, 45.0), s0 + 3: (430.2, 45.0)})
        k["bid"][1] = 460000; k["ask"] = k["bid"] + 450; open(DD.path(q, h) + ".bi5", "wb").write(lzma.compress(k.tobytes(), lzma.FORMAT_ALONE)); ok("tick แรกที่เสียถูกข้าม", first_ticks(q, [s0 + 1]) == {s0 + 1: (430.11, 45.0)})
    print(f"[dc2_run] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "check" and len(f) >= 3: return check(f[0], f[1], f[2:])
    if m == "build" and len(f) >= 3: build(f[0], f[1], f[2:]); return 0
    if m == "cover" and len(f) >= 2: return cover(f[0], f[1:])
    if m == "power" and len(f) >= 2: return power(f[0], f[1:])
    if m == "test" and len(f) >= 2:
        return R2.Q.run("DC2", freeze_line(f), R2.base(np.load(f[0])["src"]), lambda: test(f[0], f[1:]))
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
