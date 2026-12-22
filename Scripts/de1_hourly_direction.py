#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""de1_hourly_direction — card DE-1: ตัวแปร OHLC ที่รู้ ณ ชั่วโมงนั้นสัมพันธ์กับ "long ดีกว่า short" จนถึงสิ้นวันไหม (SEARCH 2012–2020 · sim)
เหตุการณ์ = ทุกชั่วโมง 06:00–21:00 ของทุกวัน ไม่ผูกกับการทะลุ · y = (long − short)/R ของ trig_trade (ไม้ค้าง = ปิดที่แท่งสุดท้ายของวัน)
null = เลื่อนวันของ y แบบวนภายในปี (อิสระต่อปี) → คงความซ้ำซ้อนภายในวันและข้ามวันของทั้งสองฝั่ง · สถิติ = max |t| ของ 17 ตัวแปร × 4 ช่วงเวลา
usage: de1_hourly_direction.py --selftest | build <out.npz> <shard> <nshards> | power <npz…> | claim4 | test <npz…>
power ไม่คำนวณและไม่พิมพ์คู่จริงของวันเดียวกัน · power พิมพ์ FREEZE sha256 ของ code + npz · test ทำได้เมื่อบรรทัดนั้นอยู่ใน card และยังไม่มีไฟล์ผล"""
import hashlib, os, sys
for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[_k] = "1"
import numpy as np
from scipy.special import ndtri
from scipy.stats import rankdata
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from dir_features import FEATS, compute_features, session_derived
USE = [i for i, f in enumerate(FEATS) if f not in ("tdir", "tdir_x_ret15")]    # tdir ไม่มีความหมายเมื่อไม่ผูกกับการทะลุ · tdir_x_ret15 ซ้ำ ret15
NAMES = [FEATS[i] for i in USE]; SLOTS = tuple(range(6, 22)); BLOCKS = (("ทั้งวัน", 6, 21), ("06–11", 6, 11), ("12–16", 12, 16), ("17–21", 17, 21))
CARD = 'TRELLIS-010_card_DE1_hourly_direction.md'; CODE = ('de1_hourly_direction', 'dir_features', 'opportunity_validation', 'opportunity_unit_v4', 'opportunity_unit_v3', 'brain_v1_run', 'discovery_probe', 'dual_asian_sim', 'entry_platform')
GUARD = 5                                                                      # เลื่อนอย่างน้อย 5 วันทั้งสองทาง: dist_pdh/dist_pdl วันนี้ขึ้นกับเมื่อวานโดยนิยาม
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


def slot_bar(tm, h):
    """แท่งสุดท้ายที่ปิดไม่เกินชั่วโมง h (เริ่มใน 5 นาทีก่อนชั่วโมง) → index หรือ None"""
    i = int(np.searchsorted(tm, h * 60)) - 1
    return i if i >= 240 and tm[i] >= h * 60 - 5 else None


def build(path, shard, ns):
    from brain_v1_run import load_ctx
    from opportunity_unit_v4 import make_triggers
    from opportunity_validation import build_days, trig_trade
    ctx = load_ctx(); every = build_days(ctx); days = every[shard::ns]; fast = {k: (v.tolist() if isinstance(v, np.ndarray) and k in ("o", "h", "l", "c", "sp", "hour", "dow") else v) for k, v in ctx.items()}; tr = close_out(fast, trig_trade)
    n = len(days); X = np.full((n, len(SLOTS), len(USE)), np.nan); P = np.full((n, len(SLOTS), 2), np.nan); C = np.zeros((n, len(SLOTS)), bool); miss = {"ศุกร์หลัง 18:00": 0, "ไม่มีแท่งหรือประวัติไม่ถึง 240 แท่ง": 0}
    for j, x in enumerate(days):
        gi = x["gi"]; tm = ctx["tmin"][gi] % 1440; oo = ctx["o"][gi]; lt, st = make_triggers(x["hh"], x["ll"], x["cc"], x["pdh"], x["pdl"], "both", 60); sd = session_derived(oo, x["hh"], x["ll"], x["cc"])
        for s, h in enumerate(SLOTS):
            if ctx["dow"][gi[0]] == 5 and h > 18: miss["ศุกร์หลัง 18:00"] += 1; continue
            a = slot_bar(tm, h)
            if a is None: miss["ไม่มีแท่งหรือประวัติไม่ถึง 240 แท่ง"] += 1; continue
            X[j, s] = np.array(compute_features(x["hh"], x["ll"], x["cc"], lt, st, *sd, a, x["pdh"], x["pdl"], x["R"], 1), float)[USE]
            r = [tr(x["iend"], int(gi[a]), d, x["R"]) for d in (1, -1)]; P[j, s] = [q[0] for q in r]; C[j, s] = r[0][1] or r[1][1]
    assert not unlisted(), f"script นอก CODE: {unlisted()}"
    np.savez(path, X=X, P=P, C=C, R=np.array([x["R"] for x in days]), yr=np.array([int(x["yr"]) for x in days]), dts=np.array([x["dts"] for x in days]), part=np.array([shard, ns, len(every)]), code=code_sha()); print(f"shard {shard}: วัน {n} · เหตุการณ์ {int(np.isfinite(P[..., 0]).sum())} · ปิดที่แท่งสุดท้าย {int(C.sum())} · ข้าม {miss}")


def load(files):
    Z = [np.load(f) for f in files]; q = np.array([z["part"] for z in Z])
    assert sorted(q[:, 0]) == list(range(q[0, 1])) and (q[:, 1:] == q[0, 1:]).all(), "shard ไม่ครบหรือมาจากคนละชุด"; assert {str(z["code"]) for z in Z} == {code_sha()}, "npz สร้างจาก code อื่น"
    D = {k: np.concatenate([z[k] for z in Z]) for k in ("X", "P", "C", "R", "yr", "dts")}; o = np.argsort(D["dts"]); D = {k: v[o] for k, v in D.items()}
    assert len(np.unique(D["dts"])) == len(D["dts"]) == q[0, 2], "จำนวนวันไม่ครบ"; assert D["yr"].min() >= 2012 and D["yr"].max() <= 2020, "นอก SEARCH"
    assert (np.isfinite(D["X"]).all(2) == np.isfinite(D["P"]).all(2)).all(), "ช่องว่างของ x กับ y ไม่ตรงกัน"; return D


def freeze_line(files): return "FREEZE sha256 " + sha((code_sha() + "".join(sorted(sha(open(f, "rb").read()) for f in files))).encode())


def scores(V, yr):
    """normal score ภายใน ปี × ชั่วโมง → ผลของปี ชั่วโมง และขนาดผันผวนถูกตัด · ช่องว่าง = 0"""
    out = np.zeros_like(V)
    for y in np.unique(yr):
        for s in range(V.shape[1]):
            i = np.where((yr == y) & np.isfinite(V[:, s]))[0]
            if len(i) > 1: z = ndtri((rankdata(V[i, s]) - 0.5) / len(i)); out[i, s] = z - z.mean()
    return out


def corr(X, Y, Mx, My):
    """X (วัน, ชม., ตัวแปร) · Y (วัน, ชม.) · Mx/My = ช่องที่มีค่า → corr ต่อ (ช่วงเวลา, ตัวแปร) · ตัวหารใช้เฉพาะช่องที่มีค่าทั้งสองฝั่ง"""
    out = []
    for _, a, b in BLOCKS: s = slice(a - SLOTS[0], b - SLOTS[0] + 1); x = X[:, s].reshape(-1, X.shape[2]); y = Y[:, s].ravel(); out.append(x.T @ y / np.sqrt(((x ** 2).T @ My[:, s].ravel()) * (y ** 2 @ Mx[:, s].ravel()) + 1e-300))
    return np.array(out)


def shift(yr, rng):
    ix = np.arange(len(yr))
    for y in np.unique(yr): g = np.where(yr == y)[0]; ix[g] = np.roll(g, int(rng.integers(GUARD, len(g) - GUARD + 1)))
    return ix


def null(X, Y, M, yr, rng, n=B):
    M = M.astype(float); out = []
    for _ in range(n): ix = shift(yr, rng); out.append(corr(X, Y[ix], M, M[ix]))
    return np.array(out)


def maxt(N):
    m, s = N.mean(0), N.std(0); return m, s, np.abs((N - m) / s).max((1, 2))


def econ(P, R, Y, rho):
    """ต่อช่วงเวลา · หน่วย R และ $ · โยนเหรียญ (เฉลี่ยสองฝั่ง) [CI95 สุ่มวัน] · corr คุ้มทุนและกำไรสุทธิที่ corr = rho เมื่อเทรดทุกครั้ง และเฉพาะ |x| สูงสุด 10%
    Y = normal score ของ y · ตัวแปลง corr แบบอันดับเป็นกำไร = ความชันของผลต่างดิบต่อ score (ไม่ใช่ sd รวม ซึ่งนับความต่างระหว่างปีด้วย)"""
    g = np.random.default_rng(SEED); o = []
    for b, (n, a, z) in enumerate(BLOCKS):
        Q = P[:, a - SLOTS[0]:z - SLOTS[0] + 1]; q = Y[:, a - SLOTS[0]:z - SLOTS[0] + 1]
        for u, V in (("R", Q / R[:, None, None]), ("$", Q)):
            f = V.mean(2); d = V[..., 0] - V[..., 1]; ok = np.isfinite(f); c = ok.sum(1); t = np.where(ok, f, 0).sum(1); i = g.integers(0, len(c), (1000, len(c))); lo, hi = np.percentile(t[i].sum(1) / c[i].sum(1), [2.5, 97.5]); fl = t.sum() / c.sum(); sd = np.nansum(q * d) / (q[ok] ** 2).sum()
            gain = lambda k: k * sd / 2; o.append(dict(block=n, unit=u, n=int(c.sum()), floor=fl, lo=lo, hi=hi, sd=sd, be_all=-fl / gain(EALL), be_lo=max(-hi, 0) / gain(EALL), be_hi=-lo / gain(EALL), be_10=-fl / gain(E10), net_all=fl + rho[b] * gain(EALL), net_10=fl + rho[b] * gain(E10)))
    return o


def prepare(files):
    D = load(files); Y = (D["P"][..., 0] - D["P"][..., 1]) / D["R"][:, None]; X = np.stack([scores(D["X"][..., k], D["yr"]) for k in range(len(USE))], 2); return D, X, scores(Y, D["yr"]), np.isfinite(Y)


def power(files):
    D, X, Y, Q = prepare(files); N = null(X, Y, Q, D["yr"], np.random.default_rng(SEED)); m, s, M = maxt(N); c = np.quantile(M, 1 - ALPHA); det = (c + Z80) * s
    print(f"[SIM-SEARCH] วัน {len(Y)} · เหตุการณ์ {int(np.isfinite(D['P'][..., 0]).sum())} · ปิดที่แท่งสุดท้ายของวัน {int(D['C'].sum())} · เกณฑ์ max|t| {c:.2f} ({len(BLOCKS) * len(USE)} ช่อง · {B} การเลื่อน)")
    for b, (n, *_q) in enumerate(BLOCKS): print(f"{n}: corr ที่จับได้ 80% " + " ".join(f"{k}={v:.3f}" for k, v in zip(NAMES, det[b])) + f" · n ใช้ได้จริง {int(1 / s[b].max() ** 2)}–{int(1 / s[b].min() ** 2)}")
    for e in econ(D["P"], D["R"], Y, np.median(det, 1)): print(f"{e['block']} [{e['unit']}] n={e['n']} โยนเหรียญ {e['floor']:+.4f} [{e['lo']:+.4f}, {e['hi']:+.4f}] ผลต่างต่อ score {e['sd']:.3f} · corr คุ้มทุน ทุกครั้ง {e['be_all']:.3f} [{e['be_lo']:.3f}, {e['be_hi']:.3f}] / 10% {e['be_10']:.3f} · สุทธิที่ corr จับได้ (กลาง) {e['net_all']:+.4f} / {e['net_10']:+.4f}")
    print(freeze_line(files)); return N


def test(files):
    D, X, Y, Q = prepare(files); N = null(X, Y, Q, D["yr"], np.random.default_rng(SEED)); m, s, M = maxt(N); r = corr(X, Y, Q.astype(float), Q.astype(float)); t = (r - m) / s; T = np.abs(t).max(); p = (1 + (M >= T).sum()) / (len(M) + 1)
    print(f"max|t| = {T:.2f} · p = {p:.4f} · {'พบความสัมพันธ์' if p <= ALPHA else 'ไม่พบ'} (family {t.size} ช่อง)")
    for i in np.argsort(-np.abs(t).ravel()): b, k = divmod(int(i), len(USE)); print(f"{BLOCKS[b][0]:8s} {NAMES[k]:12s} corr {r[b, k]:+.4f} t {t[b, k]:+.2f} p_family {(1 + (M >= abs(t[b, k])).sum()) / (len(M) + 1):.3f}")
    return p


def claim4():
    """ผลของวันที่จบก่อนเวลาปิดต่อ CLAIM-0004: 7 config เดิม ก่อน/หลังนับไม้ที่ trig_trade คืน nan · ไม่ตัดสินใหม่"""
    import opportunity_validation as O
    from brain_v1_run import load_ctx
    ctx = load_ctx(); days = O.build_days(ctx); old = O.trig_trade; fix = close_out(ctx, old)
    for fam, W in O.GRID:
        O.trig_trade = old; a = O.run_config(ctx, days, fam, W); O.trig_trade = lambda c_, *q: fix(*q)[0]; b = O.run_config(ctx, days, fam, W); O.trig_trade = old
        f = lambda T, k: (len(T), float(np.mean(T)), *O.boot_ci(T, np.random.default_rng(SEED), 2.5, 97.5)) if len(T) > 5 else (len(T), np.nan, np.nan, np.nan)
        for k, sel in (("ทั้งหมด", lambda t: True), ("opp", lambda t: t["opp"])): print(f"{fam}/W{W} {k}: เดิม n={f([t['pnl'] for t in a if sel(t)], k)[0]} " + "{:+.3f} [{:+.3f}, {:+.3f}]".format(*f([t["pnl"] for t in a if sel(t)], k)[1:]) + f" → นับครบ n={f([t['pnl'] for t in b if sel(t)], k)[0]} " + "{:+.3f} [{:+.3f}, {:+.3f}]".format(*f([t["pnl"] for t in b if sel(t)], k)[1:]))


def world(seed, rho, n=200):
    """โลกสังเคราะห์ (selftest): x จำข้ามวัน · y ซ้ำซ้อนภายในวัน · ช่องว่างวันศุกร์หลัง 18:00 ทั้งสองฝั่ง → (p, ตัวแปรที่ชี้, corr ที่จับได้, t)"""
    g = np.random.default_rng(seed); yr = np.repeat(np.arange(2012, 2018), 120); N, S, F = len(yr), len(SLOTS), len(USE)
    dd = g.normal(size=(N, F)); dd[1:] = .5 * dd[:-1] + np.sqrt(.75) * dd[1:]; x = np.sqrt(.6) * dd[:, None] + np.sqrt(.4) * g.normal(size=(N, S, F)); y = rho * x[..., 2] + np.sqrt(1 - rho ** 2) * (np.sqrt(.5) * g.normal(size=(N, 1)) + np.sqrt(.5) * g.normal(size=(N, S)))
    fri = np.arange(N) % 5 == 4; hole = fri[:, None] & (np.array(SLOTS) > 18); y[hole] = np.nan; x[hole] = np.nan; M = np.isfinite(y); X = np.stack([scores(x[..., k], yr) for k in range(F)], 2); Y = scores(y, yr)
    m, s, T = maxt(null(X, Y, M, yr, g, n)); t = (corr(X, Y, M.astype(float), M.astype(float)) - m) / s; a = np.abs(t); return (1 + (T >= a.max()).sum()) / (n + 1), int(a.argmax()) % F, (np.quantile(T, .95) + Z80) * s[0, 2], t


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    tm = np.r_[60:600, 640:1320]; ok("slot_bar: ปิดพอดีชั่วโมง · ไม่มีแท่งใน 5 นาที = ข้าม · ประวัติไม่พอ = ข้าม", tm[slot_bar(tm, 7)] == 419 and slot_bar(tm, 10) == 539 and slot_bar(np.delete(tm, np.s_[530:540]), 10) is None and slot_bar(tm, 5) is None and tm[slot_bar(tm, 21)] == 1259)
    from brain_v1_run import PT, SLIP_IN
    c = dict(c=np.array([100., 101, 102, 103]), sp=np.full(4, 20.)); nan = close_out(c, lambda *a: np.nan); ok("close_out: long/short ที่แท่งสุดท้าย · ปกติไม่แตะ", np.isclose(nan(4, 0, 1, 1)[0], 3 - 20 * PT - SLIP_IN) and np.isclose(nan(4, 0, -1, 1)[0], -(3 + 20 * PT + SLIP_IN)) and nan(4, 0, 1, 1)[1] and close_out(c, lambda *a: 5.0)(4, 0, 1, 1) == (5.0, False))
    from multiprocessing import Pool
    with Pool(4) as pool:
        h0 = pool.starmap(world, [(100 + i, 0.) for i in range(240)]); fa = np.mean([w[0] <= .05 for w in h0]); ok(f"false alarm ที่ 5%: {fa:.3f} (240 โลก)", fa <= .083)
        sd = np.array([w[3] for w in h0]).std(0).mean(1); ok("sd ของ t คู่จริงต่อช่วงเวลา ≈ 1 (มีช่องว่างวันศุกร์): " + " ".join(f"{q:.2f}" for q in sd), (np.abs(sd - 1) < .08).all())
        det = float(np.mean([w[2] for w in h0[:20]])); h1 = pool.starmap(world, [(900 + i, det) for i in range(60)]); pw = np.mean([w[0] <= .05 for w in h1]); ok(f"power ที่ corr จับได้ ({det:.3f}) ≥ 80% (สัญญาณเดียวเห็นได้หลายช่วงเวลา จึงเกินได้): {pw:.2f}", pw >= .7)
    big = world(5, 3 * det); ok("สัญญาณใหญ่: พบ และชี้ตัวแปรถูก", big[0] <= .05 and big[1] == 2)
    g = np.random.default_rng(5); S = len(SLOTS); yr = np.repeat([2012, 2013], [40, 25]); lag = set()
    for _ in range(3000): ix = shift(yr, g); lag |= {(int(y), int((np.arange(65) - ix)[yr == y][-1]) % int((yr == y).sum())) for y in (2012, 2013)}
    ok("การเลื่อน = 5 ถึง L−5 วันครบทุกค่า และอยู่ในปีเดิม", lag == {(2012, k) for k in range(5, 36)} | {(2013, k) for k in range(5, 21)})
    y = scores(np.repeat(g.normal(size=(65, 1)), S, 1), yr); ok("null() ไม่มีคู่จริง", np.abs(null(np.repeat(y[:, :, None], 2, 2), y, np.ones((65, S), bool), yr, g, 500)).max() < .9)
    n = 6000; yy = np.repeat(np.arange(2012, 2018), 1000); x = g.normal(size=(n, S)); k = np.repeat([1, 1, 2, 2, 5, 5], 1000)[:, None] * np.linspace(1, 3, S); d = k * (.1 * x + np.sqrt(.99) * g.normal(size=(n, S))); P = np.stack([d / 2, -d / 2], 2); e = econ(P, np.ones(n), scores(d, yy), [.1] * 4)[0]; got = (np.sign(x) * d / 2).mean(); ok(f"กำไรที่คาดเมื่อ sd ต่างกันตามปีและชั่วโมง {e['net_all']:.3f} ≈ ได้จริง {got:.3f}", abs(e["net_all"] / got - 1) < .06)
    import tempfile, types, opportunity_validation
    clean = unlisted(); sys.modules["_fake"] = types.SimpleNamespace(__file__=os.path.join(HERE, "not_listed.py")); seen = unlisted(); del sys.modules["_fake"]; ok("CODE ครอบทุก script ที่ build โหลด · script นอกรายการถูกจับ", clean == [] and seen == ["not_listed"])
    with tempfile.TemporaryDirectory() as td:
        fs = []
        for q in range(3): m = 4; f = os.path.join(td, f"s{q}.npz"); np.savez(f, X=np.zeros((m, S, len(USE))), P=np.zeros((m, S, 2)), C=np.zeros((m, S), bool), R=np.ones(m), yr=np.full(m, 2012), dts=np.array([f"2012-01-{q * 4 + i + 1:02d}" for i in range(m)]), part=np.array([q, 3, 12]), code=code_sha()); fs.append(f)
        def dies(*q):
            try: load(list(q)); return False
            except AssertionError: return True
        ok("load: ครบ 3 shard ผ่าน · ขาดหรือซ้ำ = หยุด", len(load(fs)["yr"]) == 12 and dies(*fs[:2]) and dies(fs[0], fs[1], fs[1]))
        z = dict(np.load(fs[2])); z["code"] = "x"; np.savez(fs[2], **z); ok("load: npz จาก code อื่น = หยุด", dies(*fs)); ok("test: ไม่มีบรรทัด FREEZE ใน card = STOP และไม่สร้างไฟล์ผล", main(["", "test", *fs]) == 2 and not os.path.exists(os.path.join(td, "de1_test_result.txt")))
    P = g.normal(size=(300, S, 2)) - .1; y = scores(P[..., 0] - P[..., 1], np.full(300, 2012)); e0, e1 = econ(P, np.ones(300), y, [.05] * 4), econ(P - .05, np.ones(300), y, [.05] * 4); ok("ต้นทุนเพิ่ม → corr คุ้มทุนสูงขึ้น และสุทธิลดลงทุกช่อง", all(b["be_all"] > a["be_all"] and b["net_all"] < a["net_all"] and b["net_10"] < a["net_10"] for a, b in zip(e0, e1)))
    x = g.normal(size=1000000); q = 4 * (.1 * x + np.sqrt(.99) * g.normal(size=1000000)); w = np.sign(x) * q / .4; top = np.abs(x) > 1.6448536
    ok(f"กำไรต่อ corr: ทุกครั้ง {w.mean():.3f} ≈ {EALL:.3f} · 10% {w[top].mean():.3f} ≈ {E10:.3f}", abs(w.mean() - EALL) < .04 and abs(w[top].mean() - E10) < .13)
    print(f"[de1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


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
