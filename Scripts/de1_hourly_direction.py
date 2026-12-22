#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""de1_hourly_direction — card DE-1: ตัวแปร OHLC ที่รู้ ณ ชั่วโมงนั้นสัมพันธ์กับ "long ดีกว่า short" จนถึงสิ้นวันไหม (SEARCH 2012–2020 · sim)
เหตุการณ์ = ทุกชั่วโมง 06:00–21:00 ของทุกวัน ไม่ผูกกับการทะลุ · y = (long − short)/R ของ trig_trade (ไม้ค้าง = ปิดที่แท่งสุดท้ายของวัน)
null = เลื่อนวันของ y แบบวนภายในปี (อิสระต่อปี) → คงความซ้ำซ้อนภายในวันและข้ามวันของทั้งสองฝั่ง · สถิติ = max |t| ของ 17 ตัวแปร × 4 ช่วงเวลา
usage: de1_hourly_direction.py --selftest | build <out.npz> <shard> <nshards> | power <npz…> | claim4 | test <commit ที่ freeze> <npz…>
power ไม่คำนวณคู่จริงของวันเดียวกัน (การเลื่อนไม่มีค่า 0) · test ทำได้เมื่อ HEAD = commit ที่ให้ และไฟล์ที่ track ไม่ถูกแก้"""
import os, subprocess, sys
for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[_k] = "1"
import numpy as np
from scipy.special import ndtri
from scipy.stats import rankdata
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from dir_features import FEATS, compute_features, session_derived
USE = [i for i, f in enumerate(FEATS) if f not in ("tdir", "tdir_x_ret15")]    # tdir ไม่มีความหมายเมื่อไม่ผูกกับการทะลุ · tdir_x_ret15 ซ้ำ ret15
NAMES = [FEATS[i] for i in USE]; SLOTS = tuple(range(6, 22)); BLOCKS = (("ทั้งวัน", 6, 21), ("06–11", 6, 11), ("12–16", 12, 16), ("17–21", 17, 21))
B = 4000; SEED = 20261222; ALPHA = 0.05; Z80 = 0.841621; EALL, E10 = 0.797885, 2.062713   # E|x| ของ normal: ทุกครั้ง · เฉพาะ |x| สูงสุด 10%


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
    ctx = load_ctx(); days = build_days(ctx)[shard::ns]; fast = {k: (v.tolist() if isinstance(v, np.ndarray) and k in ("o", "h", "l", "c", "sp", "hour", "dow") else v) for k, v in ctx.items()}; tr = close_out(fast, trig_trade)
    n = len(days); X = np.full((n, len(SLOTS), len(USE)), np.nan); P = np.full((n, len(SLOTS), 2), np.nan); C = np.zeros((n, len(SLOTS)), bool); miss = {"ศุกร์หลัง 18:00": 0, "ไม่มีแท่งหรือประวัติไม่ถึง 240 แท่ง": 0}
    for j, x in enumerate(days):
        gi = x["gi"]; tm = ctx["tmin"][gi] % 1440; oo = ctx["o"][gi]; lt, st = make_triggers(x["hh"], x["ll"], x["cc"], x["pdh"], x["pdl"], "both", 60); sd = session_derived(oo, x["hh"], x["ll"], x["cc"])
        for s, h in enumerate(SLOTS):
            if ctx["dow"][gi[0]] == 5 and h > 18: miss["ศุกร์หลัง 18:00"] += 1; continue
            a = slot_bar(tm, h)
            if a is None: miss["ไม่มีแท่งหรือประวัติไม่ถึง 240 แท่ง"] += 1; continue
            X[j, s] = np.array(compute_features(x["hh"], x["ll"], x["cc"], lt, st, *sd, a, x["pdh"], x["pdl"], x["R"], 1), float)[USE]
            r = [tr(x["iend"], int(gi[a]), d, x["R"]) for d in (1, -1)]; P[j, s] = [q[0] for q in r]; C[j, s] = r[0][1] or r[1][1]
    np.savez(path, X=X, P=P, C=C, R=np.array([x["R"] for x in days]), yr=np.array([int(x["yr"]) for x in days]), dts=np.array([x["dts"] for x in days])); print(f"shard {shard}: วัน {n} · เหตุการณ์ {int(np.isfinite(P[..., 0]).sum())} · ปิดที่แท่งสุดท้าย {int(C.sum())} · ข้าม {miss}")


def load(files):
    Z = [np.load(f) for f in files]; D = {k: np.concatenate([z[k] for z in Z]) for k in ("X", "P", "C", "R", "yr", "dts")}; o = np.argsort(D["dts"]); D = {k: v[o] for k, v in D.items()}
    assert len(np.unique(D["dts"])) == len(D["dts"]), "วันซ้ำ"; assert D["yr"].min() >= 2012 and D["yr"].max() <= 2020, "นอก SEARCH"; return D


def scores(V, yr):
    """normal score ภายใน ปี × ชั่วโมง → ผลของปี ชั่วโมง และขนาดผันผวนถูกตัด · ช่องว่าง = 0"""
    out = np.zeros_like(V)
    for y in np.unique(yr):
        for s in range(V.shape[1]):
            i = np.where((yr == y) & np.isfinite(V[:, s]))[0]
            if len(i) > 1: z = ndtri((rankdata(V[i, s]) - 0.5) / len(i)); out[i, s] = z - z.mean()
    return out


def corr(X, Y):
    """X (วัน, ชม., ตัวแปร) · Y (วัน, ชม.) → corr ต่อ (ช่วงเวลา, ตัวแปร)"""
    out = []
    for _, a, b in BLOCKS: s = slice(a - SLOTS[0], b - SLOTS[0] + 1); x = X[:, s].reshape(-1, X.shape[2]); y = Y[:, s].ravel(); out.append(x.T @ y / np.sqrt((x ** 2).sum(0) * (y ** 2).sum() + 1e-300))
    return np.array(out)


def null(X, Y, yr, rng, n=B):
    G = [np.where(yr == y)[0] for y in np.unique(yr)]; out = []
    for _ in range(n):
        ix = np.arange(len(yr))
        for g in G: ix[g] = np.roll(g, int(rng.integers(1, len(g))))           # ไม่มีการเลื่อน 0 = ไม่เห็นคู่จริง
        out.append(corr(X, Y[ix]))
    return np.array(out)


def maxt(N):
    m, s = N.mean(0), N.std(0); return m, s, np.abs((N - m) / s).max((1, 2))


def econ(P, R, rho):
    """ต่อช่วงเวลา · หน่วย R และ $ · โยนเหรียญ (เฉลี่ยสองฝั่ง) [CI95 สุ่มวัน] · corr คุ้มทุนและกำไรสุทธิที่ corr = rho เมื่อเทรดทุกครั้ง และเฉพาะ |x| สูงสุด 10%"""
    g = np.random.default_rng(SEED); o = []
    for b, (n, a, z) in enumerate(BLOCKS):
        Q = P[:, a - SLOTS[0]:z - SLOTS[0] + 1]
        for u, V in (("R", Q / R[:, None, None]), ("$", Q)):
            f = V.mean(2); d = V[..., 0] - V[..., 1]; ok = np.isfinite(f); c = ok.sum(1); t = np.where(ok, f, 0).sum(1); i = g.integers(0, len(c), (1000, len(c))); lo, hi = np.percentile(t[i].sum(1) / c[i].sum(1), [2.5, 97.5]); fl = t.sum() / c.sum(); sd = np.nanstd(d)
            gain = lambda k: k * sd / 2; o.append(dict(block=n, unit=u, n=int(c.sum()), floor=fl, lo=lo, hi=hi, sd=sd, be_all=-fl / gain(EALL), be_10=-fl / gain(E10), net_all=fl + rho[b] * gain(EALL), net_10=fl + rho[b] * gain(E10)))
    return o


def prepare(files):
    D = load(files); Y = (D["P"][..., 0] - D["P"][..., 1]) / D["R"][:, None]; X = np.stack([scores(D["X"][..., k], D["yr"]) for k in range(len(USE))], 2); return D, X, scores(Y, D["yr"])


def power(files):
    D, X, Y = prepare(files); N = null(X, Y, D["yr"], np.random.default_rng(SEED)); m, s, M = maxt(N); c = np.quantile(M, 1 - ALPHA); det = (c + Z80) * s
    print(f"[SIM-SEARCH] วัน {len(Y)} · เหตุการณ์ {int(np.isfinite(D['P'][..., 0]).sum())} · ปิดที่แท่งสุดท้ายของวัน {int(D['C'].sum())} · เกณฑ์ max|t| {c:.2f} ({len(BLOCKS) * len(USE)} ช่อง · {B} การเลื่อน)")
    for b, (n, *_q) in enumerate(BLOCKS): print(f"{n}: corr ที่จับได้ 80% " + " ".join(f"{k}={v:.3f}" for k, v in zip(NAMES, det[b])) + f" · n ใช้ได้จริง {int(1 / s[b].max() ** 2)}–{int(1 / s[b].min() ** 2)}")
    for e in econ(D["P"], D["R"], np.median(det, 1)): print(f"{e['block']} [{e['unit']}] n={e['n']} โยนเหรียญ {e['floor']:+.4f} [{e['lo']:+.4f}, {e['hi']:+.4f}] sd {e['sd']:.3f} · corr คุ้มทุน ทุกครั้ง {e['be_all']:.3f} / 10% {e['be_10']:.3f} · สุทธิที่ corr จับได้ (กลาง) {e['net_all']:+.4f} / {e['net_10']:+.4f}")
    return N


def test(files):
    D, X, Y = prepare(files); N = null(X, Y, D["yr"], np.random.default_rng(SEED)); m, s, M = maxt(N); r = corr(X, Y); t = (r - m) / s; T = np.abs(t).max(); p = (1 + (M >= T).sum()) / (len(M) + 1)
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


def selftest():
    global B
    bad = []; keep, B = B, 400
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    tm = np.r_[60:600, 640:1320]; ok("slot_bar: ปิดพอดีชั่วโมง · ไม่มีแท่งใน 5 นาที = ข้าม · ประวัติไม่พอ = ข้าม", tm[slot_bar(tm, 7)] == 419 and slot_bar(tm, 10) == 539 and slot_bar(np.delete(tm, np.s_[530:540]), 10) is None and slot_bar(tm, 5) is None and tm[slot_bar(tm, 21)] == 1259)
    from brain_v1_run import PT, SLIP_IN
    c = dict(c=np.array([100., 101, 102, 103]), sp=np.full(4, 20.)); nan = close_out(c, lambda *a: np.nan); ok("close_out: long/short ที่แท่งสุดท้าย · ปกติไม่แตะ", np.isclose(nan(4, 0, 1, 1)[0], 3 - 20 * PT - SLIP_IN) and np.isclose(nan(4, 0, -1, 1)[0], -(3 + 20 * PT + SLIP_IN)) and nan(4, 0, 1, 1)[1] and close_out(c, lambda *a: 5.0)(4, 0, 1, 1) == (5.0, False))
    g = np.random.default_rng(5); yr = np.repeat(np.arange(2012, 2018), 120); n, S, F = len(yr), len(SLOTS), len(USE)
    def world(rho, k=2):                                                     # x: ส่วนคงที่ทั้งวัน (จำข้ามวัน) + ภายในวัน · y: ซ้ำซ้อนภายในวันสูง
        dd = g.normal(size=(n, F)); dd[1:] = .5 * dd[:-1] + np.sqrt(.75) * dd[1:]; x = np.sqrt(.6) * dd[:, None] + np.sqrt(.4) * g.normal(size=(n, S, F)); e = np.sqrt(.5) * g.normal(size=(n, 1)) + np.sqrt(.5) * g.normal(size=(n, S)); return x, rho * x[..., k] + np.sqrt(1 - rho ** 2) * e
    def pv(rho):
        x, y = world(rho); y[g.random(y.shape) < .05] = np.nan; Xs = np.stack([scores(x[..., k], yr) for k in range(F)], 2); Ys = scores(y, yr); N = null(Xs, Ys, yr, g, 200); m, s, M = maxt(N); t = np.abs((corr(Xs, Ys) - m) / s); return (1 + (M >= t.max()).sum()) / 201, int(np.argmax(t)) % F, (np.quantile(M, .95) + Z80) * s[0, 2]
    h0 = [pv(0)[0] for _ in range(60)]; ok(f"false alarm ที่ 5%: {np.mean(np.array(h0) <= .05):.3f}", np.mean(np.array(h0) <= .05) <= .117)
    det = pv(0)[2]; h1 = [pv(det) for _ in range(40)]; pw = np.mean([p <= .05 for p, *_q in h1]); ok(f"power ที่ corr จับได้ ({det:.3f}) ≥ 80% (สัญญาณเดียวเห็นได้หลายช่วงเวลา จึงเกินได้): {pw:.2f}", pw >= .67)
    big = pv(3 * det); ok("สัญญาณใหญ่: พบ และชี้ตัวแปรถูก", big[0] <= .05 and big[1] == 2)
    G = np.arange(10); ok("การเลื่อนไม่มีค่า 0", all(int(g.integers(1, 10)) > 0 for _ in range(200)))
    P = g.normal(size=(300, S, 2)) - .1; e0, e1 = econ(P, np.ones(300), [.05] * 4), econ(P - .05, np.ones(300), [.05] * 4); ok("ต้นทุนเพิ่ม → corr คุ้มทุนสูงขึ้น และสุทธิลดลงทุกช่อง", all(b["be_all"] > a["be_all"] and b["net_all"] < a["net_all"] and b["net_10"] < a["net_10"] for a, b in zip(e0, e1)))
    x = g.normal(size=1000000); q = 4 * (.1 * x + np.sqrt(.99) * g.normal(size=1000000)); w = np.sign(x) * q / .4; top = np.abs(x) > 1.6448536
    ok(f"กำไรต่อ corr: ทุกครั้ง {w.mean():.3f} ≈ {EALL:.3f} · 10% {w[top].mean():.3f} ≈ {E10:.3f}", abs(w.mean() - EALL) < .04 and abs(w[top].mean() - E10) < .13)
    B = keep; print(f"[de1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m = a[1] if len(a) > 1 else ""
    if m == "--selftest": return selftest()
    if m == "build" and len(a) == 5: build(a[2], int(a[3]), int(a[4])); return 0
    if m == "power" and len(a) > 2: power(a[2:]); return 0
    if m == "claim4": claim4(); return 0
    if m == "test" and len(a) > 3:
        git = lambda *q: subprocess.run(["git", "-C", HERE, *q], capture_output=True, text=True).stdout.strip()
        if git("rev-parse", "HEAD") != a[2] or git("status", "--porcelain", "--untracked-files=no"): print("STOP commit ไม่ตรงหรือไฟล์ถูกแก้"); return 2
        test(a[3:]); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
