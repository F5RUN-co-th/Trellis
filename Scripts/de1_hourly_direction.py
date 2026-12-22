#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""de1_hourly_direction — card DE-1: ตัวแปร OHLC ที่รู้ ณ ชั่วโมงนั้นสัมพันธ์กับ "long ดีกว่า short" จนถึงสิ้นวันไหม (SEARCH 2012–2020 · sim)
เหตุการณ์ = ทุกชั่วโมง 02:00–21:00 ของทุกวัน ไม่ผูกกับการทะลุ · y = (long − short)/R ของ trig_trade (ไม้ค้าง = ปิดที่แท่งสุดท้ายของวัน)
x = normal score เทียบ 250 วันก่อนหน้าที่ชั่วโมงเดียวกัน · สถิติต่อช่อง = Σ_วัน (Σ_ชั่วโมง x·y) / รากของผลรวมกำลังสอง · null = สลับเครื่องหมาย y ทั้งวันทุกช่องพร้อมกัน · ตัดสินด้วย max |t|
usage: de1_hourly_direction.py --selftest | build <out.npz> <shard> <nshards> | power <npz…> | claim4 | test <npz…>
power ไม่คำนวณและไม่พิมพ์ t ของข้อมูลจริง · พิมพ์ FREEZE sha256 ของ code + npz · test ทำได้เมื่อบรรทัดนั้นอยู่ใน card และยังไม่มีไฟล์ผล"""
import hashlib, os, sys
for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[_k] = "1"
import numpy as np
from scipy.special import ndtri
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from dir_features import FEATS, compute_features, session_derived
USE = [i for i, f in enumerate(FEATS) if f not in ("tdir", "tdir_x_ret15")]    # tdir ไม่มีความหมายเมื่อไม่ผูกกับการทะลุ · tdir_x_ret15 ซ้ำ ret15
NAMES = [FEATS[i] for i in USE]; DAY = tuple(range(6, 22)); BLOCKS = (("ทั้งวัน", 6, 21), ("06–11", 6, 11), ("12–16", 12, 16), ("17–21", 17, 21))
OPEN = (2, 3, 4, 5); ONAMES = ["pd_ret", "pd_pos", "pd_range", "ret5d", "ret20d", "gap", "open_ret", "open_range", "open_pos", "o_dist_pdh", "o_dist_pdl"]   # ก่อน 06:00 ประวัติวันนี้ไม่ถึง 240 แท่ง → ใช้วันก่อนหน้า
SLOTS = OPEN + DAY; CELLS = [(b[0], n) for b in BLOCKS for n in NAMES] + [("02–05", n) for n in ONAMES]
CARD = 'TRELLIS-010_card_DE1_hourly_direction.md'; CODE = ('de1_hourly_direction', 'dir_features', 'opportunity_validation', 'opportunity_unit_v4', 'opportunity_unit_v3', 'brain_v1_run', 'discovery_probe', 'dual_asian_sim', 'entry_platform')
WIN, WARM, FULL = 250, 60, 600                                                 # หน้าต่างย้อนหลัง · ขั้นต่ำ · แท่งขั้นต่ำของวันก่อนหน้าที่นับว่าครบ
B = 4000; SEED = 20261222; ALPHA = 0.05; Z80 = 0.841621; EALL, E10 = 0.797885, 2.062713   # E|x| ของ normal: ทุกครั้ง · เฉพาะ |x| สูงสุด 10%


def sha(b): return hashlib.sha256(b).hexdigest()


def code_sha(): return sha("".join(sha(open(os.path.join(HERE, f + ".py"), "rb").read().replace(b"\r\n", b"\n")) for f in CODE).encode())


def unlisted():
    """script ของโปรเจกต์ที่โหลดอยู่จริงแต่ไม่อยู่ใน CODE (ต้องว่าง)"""
    f = [os.path.abspath(m.__file__) for m in list(sys.modules.values()) if getattr(m, "__file__", None)]; return sorted({os.path.basename(q)[:-3] for q in f if os.path.dirname(q) == HERE and q.endswith(".py")} - set(CODE))


def close_out(ctx, trig_trade):
    """trig_trade เดิม + ไม้ที่วันจบก่อนเวลาปิด → ปิดที่ close ของแท่งสุดท้ายของวัน (short จ่าย spread) · คืน (pnl, ปิดแบบนี้ไหม)"""
    from brain_v1_run import PT, SLIP_IN
    def f(iend, q0, d, R):
        p = trig_trade(ctx, iend, q0, d, R)
        if np.isfinite(p): return p, False
        q = iend - 1; ent = ctx["c"][q0] + ctx["sp"][q0] * PT + SLIP_IN if d == 1 else ctx["c"][q0] - SLIP_IN
        return ((ctx["c"][q] if d == 1 else ctx["c"][q] + ctx["sp"][q] * PT) - ent) * d, True
    return f


def slot_bar(tm, h, need):
    """แท่งสุดท้ายที่ปิดไม่เกินชั่วโมง h (เริ่มใน 5 นาทีก่อนชั่วโมง) และมีแท่งก่อนหน้าในวัน ≥ need → index หรือ None"""
    i = int(np.searchsorted(tm, h * 60)) - 1
    return i if i >= need and tm[i] >= h * 60 - 5 else None


def sessions(ctx):
    """ตารางรายวันจากแท่ง hour ≥ 1 เท่านั้น (แท่ง settlement ชั่วโมง 0 มีเฉพาะบางยุค)"""
    k = np.where(ctx["hour"] >= 1)[0]; u, f, n = np.unique(ctx["day"][k], return_index=True, return_counts=True)
    return dict(day=u, n=n, O=ctx["o"][k][f], C=ctx["c"][k][f + n - 1], H=np.maximum.reduceat(ctx["h"][k], f), L=np.minimum.reduceat(ctx["l"][k], f))


def open_feats(T, j, hh, ll, cc, a, R):
    """j = แถวของวันนี้ใน sessions · ใช้เฉพาะแถว < j, open แรกของวันนี้ และแท่ง ≤ a"""
    p = j - 1; O, H, L, C = T["O"], T["H"], T["L"], T["C"]; h, l = hh[:a + 1].max(), ll[:a + 1].min(); w = lambda x, lo, hi: (x - lo) / (hi - lo) if hi > lo else .5
    return [(C[p] - O[p]) / R, w(C[p], L[p], H[p]), (H[p] - L[p]) / R, (C[p] - C[p - 5]) / R, (C[p] - C[p - 20]) / R, (O[j] - C[p]) / R, (cc[a] - O[j]) / R, (h - l) / R, w(cc[a], l, h), (cc[a] - H[p]) / R, (cc[a] - L[p]) / R]


def rows(ctx, days, tr):
    """→ X (วัน, 16, 17) · E (วัน, 4, 11) · P (วัน, 20, long/short) · C = ปิดที่แท่งสุดท้าย · จำนวนที่ข้ามแยกเหตุ"""
    from opportunity_unit_v4 import make_triggers
    n = len(days); X = np.full((n, len(DAY), len(USE)), np.nan); E = np.full((n, len(OPEN), len(ONAMES)), np.nan); P = np.full((n, len(SLOTS), 2), np.nan); C = np.zeros((n, len(SLOTS)), bool); T = sessions(ctx)
    miss = {"ศุกร์หลัง 18:00": 0, "ไม่มีแท่งหรือประวัติวันนี้ไม่พอ": 0, "02–05 วันก่อนหน้าไม่ครบ": 0}
    for j, x in enumerate(days):
        gi = x["gi"]; tm = ctx["tmin"][gi] % 1440; lt, st = make_triggers(x["hh"], x["ll"], x["cc"], x["pdh"], x["pdl"], "both", 60); sd = session_derived(ctx["o"][gi], x["hh"], x["ll"], x["cc"]); t = int(np.searchsorted(T["day"], ctx["day"][gi[0]]))
        for s, h in enumerate(SLOTS):
            if ctx["dow"][gi[0]] == 5 and h > 18: miss["ศุกร์หลัง 18:00"] += 1; continue
            a = slot_bar(tm, h, 30 if h in OPEN else 240)
            if a is None: miss["ไม่มีแท่งหรือประวัติวันนี้ไม่พอ"] += 1; continue
            if h in OPEN:
                if t < 21 or T["n"][t - 1] < FULL: miss["02–05 วันก่อนหน้าไม่ครบ"] += 1; continue
                E[j, s] = open_feats(T, t, x["hh"], x["ll"], x["cc"], a, x["R"])
            else: X[j, s - len(OPEN)] = np.array(compute_features(x["hh"], x["ll"], x["cc"], lt, st, *sd, a, x["pdh"], x["pdl"], x["R"], 1), float)[USE]
            r = [tr(x["iend"], int(gi[a]), d, x["R"]) for d in (1, -1)]; P[j, s] = [q[0] for q in r]; C[j, s] = r[0][1] or r[1][1]
    return X, E, P, C, miss


def build(path, shard, ns):
    from brain_v1_run import load_ctx
    from opportunity_validation import build_days, trig_trade
    ctx = load_ctx(); every = build_days(ctx); days = every[shard::ns]; fast = {k: (v.tolist() if isinstance(v, np.ndarray) and k in ("o", "h", "l", "c", "sp", "hour", "dow") else v) for k, v in ctx.items()}
    X, E, P, C, miss = rows(ctx, days, close_out(fast, trig_trade)); assert not unlisted(), f"script นอก CODE: {unlisted()}"
    np.savez(path, X=X, E=E, P=P, C=C, R=np.array([x["R"] for x in days]), yr=np.array([int(x["yr"]) for x in days]), dts=np.array([x["dts"] for x in days]), part=np.array([shard, ns, len(every)]), code=code_sha())
    print(f"shard {shard}: วัน {len(days)} · เหตุการณ์ {int(np.isfinite(P[..., 0]).sum())} · ปิดที่แท่งสุดท้าย {int(C.sum())} · ข้าม {miss}")


def load(files):
    Z = [np.load(f) for f in files]; q = np.array([z["part"] for z in Z])
    assert sorted(q[:, 0]) == list(range(q[0, 1])) and (q[:, 1:] == q[0, 1:]).all(), "shard ไม่ครบหรือมาจากคนละชุด"; assert {str(z["code"]) for z in Z} == {code_sha()}, "npz สร้างจาก code อื่น"
    D = {k: np.concatenate([z[k] for z in Z]) for k in ("X", "E", "P", "C", "R", "yr", "dts")}; o = np.argsort(D["dts"]); D = {k: v[o] for k, v in D.items()}
    assert len(np.unique(D["dts"])) == len(D["dts"]) == q[0, 2], "จำนวนวันไม่ครบ"; assert D["yr"].min() >= 2012 and D["yr"].max() <= 2020, "นอก SEARCH"
    assert (np.concatenate([np.isfinite(D["E"]).all(2), np.isfinite(D["X"]).all(2)], 1) == np.isfinite(D["P"]).all(2)).all(), "ช่องว่างของ x กับ y ไม่ตรงกัน"; return D


def freeze_line(files): return "FREEZE sha256 " + sha((code_sha() + "".join(sorted(sha(open(f, "rb").read()) for f in files))).encode())


def trail(X):
    """normal score ของแต่ละช่องเทียบ WIN วันก่อนหน้าที่ชั่วโมงเดียวกัน (ไม่รวมวันนี้และอนาคต) · ประวัติ < WARM หรือไม่มีค่า = 0"""
    Z = np.zeros_like(X)
    for i in range(WARM, len(X)):
        q = X[max(0, i - WIN):i]; k = np.isfinite(q).sum(0); u = ((q < X[i]).sum(0) + .5 * (q == X[i]).sum(0) + .5) / (k + 1); Z[i] = np.where((k >= WARM) & np.isfinite(X[i]), ndtri(np.clip(u, 1e-9, 1 - 1e-9)), 0)
    return Z


def parts(X, E, Y):
    """ต่อวัน × ช่อง: Σ x·y และต่อช่อง: รากของ Σx²·Σy² (เฉพาะเหตุการณ์ที่มีคะแนน)"""
    T, N = [], []
    for Z, a, b in [(X, x - DAY[0] + len(OPEN), z - DAY[0] + len(OPEN) + 1) for _, x, z in BLOCKS] + [(E, 0, len(OPEN))]:
        o = 0 if Z is E else len(OPEN); z = Z[:, a - o:b - o]; y = Y[:, a:b]; T.append(np.einsum("dsk,ds->dk", z, y)); N.append(np.sqrt((z ** 2).sum((0, 1)) * np.einsum("dsk,ds->k", (z != 0).astype(float), y ** 2)))
    T = np.concatenate(T, 1); assert np.isfinite(T).all() and ((T ** 2).sum(0) > 0).all(), "มีช่องที่ไม่มีความแปรปรวนหรือมี nan"; return T, np.concatenate(N)


def null(T, rng, n=B):
    """max |t| เมื่อสลับเครื่องหมายทั้งวัน (ทุกช่องของวันเดียวกันสลับพร้อมกัน) · ตัวหารไม่เปลี่ยนตามการสลับ"""
    U = T / np.sqrt((T ** 2).sum(0)); return np.concatenate([np.abs((rng.integers(0, 2, (min(500, n - i), len(T))) * 2. - 1) @ U).max(1) for i in range(0, n, 500)])


def tstat(T): return T.sum(0) / np.sqrt((T ** 2).sum(0))


def pval(M, t): return (1 + (M[:, None] >= np.abs(np.atleast_1d(t))).sum(0)) / (len(M) + 1)


def prepare(files): D = load(files); y = (D["P"][..., 0] - D["P"][..., 1]) / D["R"][:, None]; return D, trail(D["X"]), trail(D["E"]), np.where(np.isfinite(y), y, 0)


def econ(P, R, Y, rho):
    """ต่อช่วงเวลา หน่วย R · โยนเหรียญ (เฉลี่ยสองฝั่ง) [CI95 สุ่มวัน] · corr คุ้มทุนและกำไรสุทธิที่ corr = rho เมื่อเทรดทุกครั้ง และเฉพาะ |x| สูงสุด 10% (x ~ normal · เส้นตรง)"""
    g = np.random.default_rng(SEED); o = []; F = P.mean(2) / R[:, None]
    for (n, a, z), r in zip(BLOCKS + (("02–05", 2, 5),), rho):
        q = slice(a - 2, z - 1); f = F[:, q]; ok = np.isfinite(f); c = ok.sum(1); t = np.where(ok, f, 0).sum(1); i = g.integers(0, len(c), (1000, len(c))); lo, hi = np.percentile(t[i].sum(1) / c[i].sum(1), [2.5, 97.5]); fl = t.sum() / c.sum(); sd = np.sqrt((Y[:, q][ok] ** 2).mean()); k = lambda e: e * sd / 2
        o.append(dict(block=n, n=int(c.sum()), floor=fl, lo=lo, hi=hi, usd=np.nanmean(P[:, q]), sd=sd, be_all=-fl / k(EALL), be_lo=max(-hi, 0) / k(EALL), be_hi=-lo / k(EALL), be_10=-fl / k(E10), net_all=fl + r * k(EALL), net_10=fl + r * k(E10)))
    return o


def power(files):
    D, X, E, Y = prepare(files); T, N = parts(X, E, Y); c = np.quantile(null(T, np.random.default_rng(SEED)), 1 - ALPHA); se = np.sqrt((T ** 2).sum(0)) / N; det = (c + Z80) * se
    print(f"[SIM-SEARCH] วัน {len(Y)} · เหตุการณ์ {int(np.isfinite(D['P'][..., 0]).sum())} · ปิดที่แท่งสุดท้ายของวัน {int(D['C'].sum())} · วันที่มีคะแนน {int((np.abs(X).sum((1, 2)) > 0).sum())} · เกณฑ์ max|t| {c:.2f} ({len(CELLS)} ช่อง · {B} การสลับ)"); med = []
    for b in [q[0] for q in BLOCKS] + ["02–05"]: i = [k for k, q in enumerate(CELLS) if q[0] == b]; med.append(np.median(det[i])); print(f"{b}: corr ที่จับได้ 80% " + " ".join(f"{CELLS[k][1]}={det[k]:.3f}" for k in i))
    for e in econ(D["P"], D["R"], Y, med): print(f"{e['block']} n={e['n']} โยนเหรียญ {e['floor']:+.4f} R [{e['lo']:+.4f}, {e['hi']:+.4f}] ({e['usd']:+.3f} $) sd {e['sd']:.3f} · corr คุ้มทุน ทุกครั้ง {e['be_all']:.3f} [{e['be_lo']:.3f}, {e['be_hi']:.3f}] / 10% {e['be_10']:.3f} · สุทธิที่ corr จับได้ (กลาง) {e['net_all']:+.4f} / {e['net_10']:+.4f}")
    print(freeze_line(files))


def test(files):
    D, X, E, Y = prepare(files); T, N = parts(X, E, Y); M = null(T, np.random.default_rng(SEED)); t = tstat(T); r = T.sum(0) / N; p = pval(M, t)
    print(f"max|t| = {np.abs(t).max():.2f} · p = {p.min():.4f} · {'พบความสัมพันธ์' if p.min() <= ALPHA else 'ไม่พบ'} (family {len(CELLS)} ช่อง)")
    for i in np.argsort(-np.abs(t)): y = [T[D["yr"] == q, i].sum() for q in np.unique(D["yr"])]; print(f"{CELLS[i][0]:8s} {CELLS[i][1]:12s} corr {r[i]:+.4f} t {t[i]:+.2f} p_family {p[i]:.3f} · ปีที่เครื่องหมายตรง {sum(np.sign(q) == np.sign(t[i]) for q in y)}/{len(y)}")
    return p.min()


def claim4():
    """ผลของวันที่จบก่อนเวลาปิดต่อ CLAIM-0004: 7 config เดิม ก่อน/หลังนับไม้ที่ trig_trade คืน nan · ไม่ตัดสินใหม่"""
    import opportunity_validation as O
    from brain_v1_run import load_ctx
    ctx = load_ctx(); days = O.build_days(ctx); old = O.trig_trade; fix = close_out(ctx, old)
    for fam, W in O.GRID:
        O.trig_trade = old; a = O.run_config(ctx, days, fam, W); O.trig_trade = lambda c_, *q: fix(*q)[0]; b = O.run_config(ctx, days, fam, W); O.trig_trade = old
        f = lambda T, k: (len(T), float(np.mean(T)), *O.boot_ci(T, np.random.default_rng(SEED), 2.5, 97.5)) if len(T) > 5 else (len(T), np.nan, np.nan, np.nan)
        for k, sel in (("ทั้งหมด", lambda t: True), ("opp", lambda t: t["opp"])): print(f"{fam}/W{W} {k}: เดิม n={f([t['pnl'] for t in a if sel(t)], k)[0]} " + "{:+.3f} [{:+.3f}, {:+.3f}]".format(*f([t["pnl"] for t in a if sel(t)], k)[1:]) + f" → นับครบ n={f([t['pnl'] for t in b if sel(t)], k)[0]} " + "{:+.3f} [{:+.3f}, {:+.3f}]".format(*f([t["pnl"] for t in b if sel(t)], k)[1:]))


def world(seed, rho):
    """โลกสุ่มเร็ว (selftest): x จำข้ามวัน · y หางหนา ซ้ำซ้อนภายในวัน ขนาดต่างตามปี · ช่องว่างวันศุกร์ → (p, ช่องที่ชี้, corr ที่จับได้, t) · โลกที่เริ่มจากราคา = de1_price_world.py"""
    g = np.random.default_rng(seed); N, S = 700, len(SLOTS); mk = lambda s, k: (lambda d: np.sqrt(.6) * d[:, None] + np.sqrt(.4) * g.normal(size=(N, s, k)))(ar(g.normal(size=(N, k)))); X, E = mk(len(DAY), len(USE)), mk(len(OPEN), len(ONAMES))
    e = np.sqrt(.5) * g.standard_t(4, size=(N, 1)) + np.sqrt(.5) * g.normal(size=(N, S)); y = e / e.std() * np.repeat([1, 2, 1, .5], 175)[:, None]; hole = (np.arange(N) % 5 == 4)[:, None] & (np.array(SLOTS) > 18); y[hole] = 0; X[hole[:, len(OPEN):]] = np.nan
    Zx = trail(X); z = Zx[..., 2]; v = y[:, len(OPEN):]; k = (v != 0) & (z != 0); y[:, len(OPEN):] = v + rho * np.sqrt((v[k] ** 2).mean() / (z[k] ** 2).mean()) * z * k
    T, Q = parts(Zx, trail(E), y); M = null(T, g, 500); t = tstat(T); return pval(M, t).min(), int(np.abs(t).argmax()), (np.quantile(M, .95) + Z80) * np.sqrt((T[:, 2] ** 2).sum()) / Q[2], t


def ar(d):
    for i in range(1, len(d)): d[i] = .5 * d[i - 1] + np.sqrt(.75) * d[i]
    return d


def toy_ctx(g, n=110):
    """ราคา M1 สังเคราะห์รูปแบบเดียวกับ load_ctx: 01:00–23:59 (ศุกร์ถึง 20:59) · ครึ่งแรกมีแท่ง settlement 00:00 · วันที่ 60 สั้น"""
    d0 = int(np.datetime64("2012-01-02", "D").astype(int)); t = []
    for i in range(n):
        d = d0 + i // 5 * 7 + i % 5; m = np.arange(60, 1260 if i % 5 == 4 else 1440)
        if i == 60: m = m[:200]
        t.append(d * 1440 + (np.r_[0, m] if i < n // 2 and i % 5 else m))
    t = np.concatenate(t); c = 1300 + np.cumsum(g.normal(size=len(t)) * .33); o = np.r_[1300, c[:-1]]; w = np.abs(g.normal(size=(2, len(t)))) * .1; day = t // 1440
    return dict(o=o, h=np.maximum(o, c) + w[0], l=np.minimum(o, c) - w[1], c=c, sp=np.full(len(t), 30.), tmin=t, hour=(t // 60) % 24, day=day, dow=(day + 4) % 7)


def selftest():
    import tempfile, types
    from multiprocessing import Pool
    from brain_v1_run import PT, SLIP_IN
    from opportunity_validation import build_days, trig_trade
    global CARD
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    tm = np.r_[60:600, 640:1320]; ok("slot_bar: ปิดพอดีชั่วโมง · ไม่มีแท่งใน 5 นาที = ข้าม · ประวัติไม่พอ = ข้าม", tm[slot_bar(tm, 7, 240)] == 419 and slot_bar(np.delete(tm, np.s_[530:540]), 10, 240) is None and slot_bar(tm, 5, 240) is None and tm[slot_bar(tm, 2, 30)] == 119 and tm[slot_bar(tm, 21, 240)] == 1259)
    c = dict(c=np.array([100., 101, 102, 103]), sp=np.full(4, 20.)); nan = close_out(c, lambda *a: np.nan); ok("close_out: long/short ที่แท่งสุดท้าย · ปกติไม่แตะ", np.isclose(nan(4, 0, 1, 1)[0], 3 - 20 * PT - SLIP_IN) and np.isclose(nan(4, 0, -1, 1)[0], -(3 + 20 * PT + SLIP_IN)) and nan(4, 0, 1, 1)[1] and close_out(c, lambda *a: 5.0)(4, 0, 1, 1) == (5.0, False))
    clean = unlisted(); sys.modules["_fake"] = types.SimpleNamespace(__file__=os.path.join(HERE, "not_listed.py")); seen = unlisted(); del sys.modules["_fake"]; ok("CODE ครอบทุก script ที่ build โหลด · script นอกรายการถูกจับ", clean == [] and seen == ["not_listed"])
    # เส้นทาง build ทั้งเส้น: เปลี่ยนทุกแท่งหลังจุดตัดสินใจ → x ถึงจุดนั้นต้องเท่าเดิม
    g = np.random.default_rng(5); ctx = toy_ctx(g); days = build_days(ctx); f = lambda q: rows(q, build_days(q), close_out(q, trig_trade)); X, E, P, C, miss = f(ctx); ok(f"rows: {int(np.isfinite(P[..., 0]).sum())} เหตุการณ์ · ช่องว่าง x = y · วันก่อนหน้าสั้นถูกข้าม 4 ชั่วโมง", (np.concatenate([np.isfinite(E).all(2), np.isfinite(X).all(2)], 1) == np.isfinite(P).all(2)).all() and miss["02–05 วันก่อนหน้าไม่ครบ"] >= 4 and np.isfinite(E).any() and np.isfinite(X).any())
    leak = []
    for j, h in ((40, 3), (45, 5), (70, 2), (50, 9), (75, 14), (80, 18)):
        cut = int(days[j]["gi"][slot_bar(ctx["tmin"][days[j]["gi"]] % 1440, h, 30)]); q = {k: v.copy() for k, v in ctx.items()}
        for k in "ohlc": q[k][cut + 1:] += 50
        X2, E2, *_ = f(q); s = SLOTS.index(h); leak.append(np.array_equal(E[:j], E2[:j], equal_nan=True) and np.array_equal(X[:j], X2[:j], equal_nan=True) and np.array_equal(E[j, :s + 1], E2[j, :s + 1], equal_nan=True) and np.array_equal(X[j, :max(0, s - 3)], X2[j, :max(0, s - 3)], equal_nan=True) and not np.array_equal(P, f(q)[2], equal_nan=True))
    ok("ไม่มี lookahead ตลอดเส้นทาง build (6 จุดตัด)", all(leak)); T = sessions(ctx); a = ctx["hour"] == 0; ok("sessions ไม่รวมแท่ง settlement ชั่วโมง 0", a.any() and T["n"].sum() == (~a).sum() and T["O"][1] == ctx["o"][(ctx["day"] == T["day"][1]) & ~a][0])
    Z = trail(X); X2 = X.copy(); X2[80:] = 9; ok("trail: เปลี่ยนอนาคตแล้วคะแนนเดิมไม่เปลี่ยน", np.array_equal(Z[:80], trail(X2)[:80]) and np.abs(Z).sum() > 0)
    with Pool(4) as pool:
        h0 = pool.starmap(world, [(100 + i, 0.) for i in range(400)]); fa = np.mean([w[0] <= .05 for w in h0]); ok(f"false alarm ที่ 5%: {fa:.3f} (400 โลก)", .02 <= fa <= .078)
        t = np.array([w[3] for w in h0]); ok(f"t ของแต่ละช่อง: sd {t.std(0).min():.2f}–{t.std(0).max():.2f} · เฉลี่ยห่างศูนย์สูงสุด {np.abs(t.mean(0)).max():.2f}", t.std(0).min() > .85 and t.std(0).max() < 1.15 and np.abs(t.mean(0)).max() < .2)
        det = float(np.mean([w[2] for w in h0[:20]])); h1 = pool.starmap(world, [(900 + i, det) for i in range(100)]); pw = np.mean([w[0] <= .05 for w in h1]); ok(f"power ที่ corr จับได้ ({det:.3f}) ≥ 80% (เห็นได้หลายช่วงเวลา จึงเกินได้): {pw:.2f}", pw >= .7)
    Zx, Ze, yy = trail(g.normal(size=(200, len(DAY), len(USE)))), trail(g.normal(size=(200, len(OPEN), len(ONAMES)))), g.normal(size=(200, len(SLOTS))); Ze[..., 5] = 0
    try: parts(Zx, Ze, yy); dead = False
    except AssertionError: dead = True
    ok("ช่องที่ไม่มีความแปรปรวน = หยุด ไม่ใช่ p ต่ำ", dead)
    big = world(5, 3 * det); ok("สัญญาณใหญ่: พบ และชี้ตัวแปรถูก", big[0] <= .05 and CELLS[big[1]][1] == NAMES[2])
    n = 40000; x = g.normal(size=(n, len(SLOTS))); y = 3 * (.1 * x + np.sqrt(.99) * g.normal(size=x.shape)); e = econ(np.stack([y / 2, -y / 2], 2) - .1, np.ones(n), y, [.1] * 5)[0]; v = np.sign(x) * y / 2 - .1; w = np.abs(x) > 1.6448536; ok(f"กำไรที่คาด {e['net_all']:.3f} / {e['net_10']:.3f} ≈ ได้จริง {v.mean():.3f} / {v[w].mean():.3f}", abs(e["net_all"] - v.mean()) < .01 and abs(e["net_10"] - v[w].mean()) < .03)
    e2 = econ(np.stack([y / 2, -y / 2], 2) - .2, np.ones(n), y, [.1] * 5); ok("ต้นทุนเพิ่ม → corr คุ้มทุนสูงขึ้น และสุทธิลดลง", e2[0]["be_all"] > e["be_all"] and e2[0]["net_all"] < e["net_all"] and e2[0]["net_10"] < e["net_10"])
    keep = CARD
    with tempfile.TemporaryDirectory() as td:
        fs = []; m = 40
        for q in range(3): fs.append(os.path.join(td, f"s{q}.npz")); np.savez(fs[-1], X=g.normal(size=(m, len(DAY), len(USE))), E=g.normal(size=(m, len(OPEN), len(ONAMES))), P=g.normal(size=(m, len(SLOTS), 2)), C=np.zeros((m, len(SLOTS)), bool), R=np.ones(m), yr=np.full(m, 2012), dts=np.array([str(np.datetime64("2012-01-01") + q + 3 * i) for i in range(m)]), part=np.array([q, 3, 3 * m]), code=code_sha())
        def dies(*q):
            try: load(list(q)); return False
            except AssertionError: return True
        out = os.path.join(td, "de1_test_result.txt"); CARD = os.path.join(td, "card.md"); open(CARD, "w").close(); ok("load: ครบ 3 shard ผ่าน · ขาดหรือซ้ำ = หยุด", len(load(fs)["yr"]) == 3 * m and dies(*fs[:2]) and dies(fs[0], fs[1], fs[1]))
        a = main(["", "test", *fs]) == 2 and not os.path.exists(out); open(CARD, "w").write(freeze_line(fs) + "\n"); b = main(["", "test", *fs[::-1]]) == 0 and os.path.getsize(out) > 0; ok("test: ไม่มีบรรทัด FREEZE = หยุดไม่สร้างไฟล์ · มี = รันได้ · รันซ้ำ = หยุด", a and b and main(["", "test", *fs]) == 2)
        z = dict(np.load(fs[2])); z["code"] = "x"; np.savez(fs[2], **z); ok("load: npz จาก code อื่น = หยุด", dies(*fs))
    CARD = keep; print(f"[de1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m = a[1] if len(a) > 1 else ""
    if m == "--selftest": return selftest()
    if m == "build" and len(a) == 5: build(a[2], int(a[3]), int(a[4])); return 0
    if m == "power" and len(a) > 2: power(a[2:]); return 0
    if m == "claim4": claim4(); return 0
    if m == "test" and len(a) > 2:
        if freeze_line(a[2:]) not in open(os.path.join(HERE, "..", "Plan", CARD), encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด FREEZE ของ code + npz ชุดนี้ใน card"); return 2
        try: out = open(os.path.join(os.path.dirname(os.path.abspath(a[2])), "de1_test_result.txt"), "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(a[2:])
        finally: sys.stdout = keep; out.close()
        print(open(out.name, encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
