#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""so1_session_open — card SO-1: ช่วงเปิดตลาด 02:00–05:00 ตัวแปรจากวันก่อนหน้าและแท่งแรกของวันบอกทิศ หรือบอกวันที่ exit นี้ทำกำไรได้ไม่ว่าฝั่งใด ไหม (SEARCH 2012–2020 · sim)
เครื่องมือสถิติ exit และการปิดไม้ค้าง = de1_hourly_direction.py (ไม่เขียนซ้ำ)
usage: so1_session_open.py --selftest | build <out.npz> | power <npz> | test <commit ที่ freeze> <npz>"""
import os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import de1_hourly_direction as D1
SLOTS = (2, 3, 4, 5); NEED = 30; B = 4000; SEED = 20261223
NAMES = ["pd_ret", "pd_pos", "pd_range", "ret5d", "ret20d", "gap", "open_ret", "open_range", "open_pos", "dist_pdh", "dist_pdl"]
TARGETS = ("ทิศ (long − short)/R", "สองฝั่ง (long + short)/2R")


def slot_bar(tm, h):
    i = int(np.searchsorted(tm, h * 60)) - 1
    return i if i + 1 >= NEED and tm[i] >= h * 60 - 5 else None


def feats(dO, dH, dL, dC, j, o0, hh, ll, cc, a, R):
    """j = ลำดับวันปัจจุบันในตารางรายวัน · ใช้เฉพาะวัน < j และแท่ง ≤ a ของวันนี้ · o0 = open แรกของวัน"""
    p = j - 1; H, L = hh[:a + 1].max(), ll[:a + 1].min(); w = lambda x, lo, hi: (x - lo) / (hi - lo) if hi > lo else .5
    return [(dC[p] - dO[p]) / R, w(dC[p], dL[p], dH[p]), (dH[p] - dL[p]) / R, (dC[p] - dC[p - 5]) / R, (dC[p] - dC[p - 20]) / R, (o0 - dC[p]) / R, (cc[a] - o0) / R, (H - L) / R, w(cc[a], L, H), (cc[a] - dH[p]) / R, (cc[a] - dL[p]) / R]


def build(path):
    from brain_v1_run import load_ctx
    from opportunity_validation import build_days, trig_trade
    ctx = load_ctx(); days = build_days(ctx); u, f = np.unique(ctx["day"], return_index=True); b = np.r_[f[1:], len(ctx["c"])]
    dO, dC = ctx["o"][f], ctx["c"][b - 1]; dH, dL = np.maximum.reduceat(ctx["h"], f), np.minimum.reduceat(ctx["l"], f)
    fast = {k: (v.tolist() if isinstance(v, np.ndarray) and k in ("o", "h", "l", "c", "sp", "hour", "dow") else v) for k, v in ctx.items()}; tr = D1.close_out(fast, trig_trade)
    n = len(days); X = np.full((n, len(SLOTS), len(NAMES)), np.nan); P = np.full((n, len(SLOTS), 2), np.nan); C = np.zeros((n, len(SLOTS)), bool); miss = 0
    for i, x in enumerate(days):
        gi = x["gi"]; j = int(np.searchsorted(u, ctx["day"][gi[0]])); tm = ctx["tmin"][gi] % 1440
        for s, h in enumerate(SLOTS):
            a = slot_bar(tm, h)
            if a is None or j < 21: miss += 1; continue
            X[i, s] = feats(dO, dH, dL, dC, j, dO[j], x["hh"], x["ll"], x["cc"], a, x["R"]); r = [tr(x["iend"], int(gi[a]), d, x["R"]) for d in (1, -1)]; P[i, s] = [q[0] for q in r]; C[i, s] = r[0][1] or r[1][1]
    np.savez(path, X=X, P=P, C=C, R=np.array([x["R"] for x in days]), yr=np.array([int(x["yr"]) for x in days]), dts=np.array([x["dts"] for x in days])); print(f"วัน {n} · เหตุการณ์ {int(np.isfinite(P[..., 0]).sum())} · ปิดที่แท่งสุดท้าย {int(C.sum())} · ข้าม {miss}")


def ys(P, R, yr): L, S = P[..., 0] / R[:, None], P[..., 1] / R[:, None]; return np.stack([D1.scores(L - S, yr), D1.scores((L + S) / 2, yr)], 2)


def corr(X, Y):
    x, y = X.reshape(-1, X.shape[2]), Y.reshape(-1, Y.shape[2]); return (y.T @ x) / np.sqrt(np.outer((y ** 2).sum(0), (x ** 2).sum(0)) + 1e-300)


def null(X, Y, yr, rng, n):
    G = [np.where(yr == y)[0] for y in np.unique(yr)]; out = []
    for _ in range(n):
        ix = np.arange(len(yr))
        for g in G: ix[g] = np.roll(g, int(rng.integers(1, len(g))))
        out.append(corr(X, Y[ix]))
    return np.array(out)


def prepare(f): D = D1.load([f]); return D, np.stack([D1.scores(D["X"][..., k], D["yr"]) for k in range(len(NAMES))], 2), ys(D["P"], D["R"], D["yr"])


def power(f):
    D, X, Y = prepare(f); N = null(X, Y, D["yr"], np.random.default_rng(SEED), B); m, s, M = D1.maxt(N); c = np.quantile(M, 1 - D1.ALPHA); det = (c + D1.Z80) * s
    print(f"[SIM-SEARCH] วัน {len(Y)} · เหตุการณ์ {int(np.isfinite(D['P'][..., 0]).sum())} · ปิดที่แท่งสุดท้าย {int(D['C'].sum())} · เกณฑ์ max|t| {c:.2f} ({s.size} ช่อง · {B} การเลื่อน)")
    for t, n in enumerate(TARGETS): print(f"{n}: corr ที่จับได้ 80% " + " ".join(f"{k}={v:.3f}" for k, v in zip(NAMES, det[t])))
    rng = np.random.default_rng(SEED)
    for u, V in (("R", D["P"] / D["R"][:, None, None]), ("$", D["P"])):
        F = V.mean(2); d = V[..., 0] - V[..., 1]; ok = np.isfinite(F); k = ok.sum(1); q = np.where(ok, F, 0).sum(1); i = rng.integers(0, len(k), (1000, len(k))); lo, hi = np.percentile(q[i].sum(1) / k[i].sum(1), [2.5, 97.5]); fl = q.sum() / k.sum(); a, b = np.nanstd(d) / 2, np.nanstd(F)
        print(f"[{u}] โยนเหรียญ {fl:+.4f} [{lo:+.4f}, {hi:+.4f}] · corr คุ้มทุน ทิศ: ทุกครั้ง {-fl / (a * D1.EALL):.3f} / 10% {-fl / (a * D1.E10):.3f} · สองฝั่ง (เทรด 10% บนสุด): {-fl / (b * D1.E10):.3f}")


def test(f):
    D, X, Y = prepare(f); N = null(X, Y, D["yr"], np.random.default_rng(SEED), B); m, s, M = D1.maxt(N); r = corr(X, Y); t = (r - m) / s; p = (1 + (M >= np.abs(t).max()).sum()) / (B + 1); print(f"max|t| = {np.abs(t).max():.2f} · p = {p:.4f} · {'พบความสัมพันธ์' if p <= D1.ALPHA else 'ไม่พบ'}")
    for i in np.argsort(-np.abs(t).ravel()): a, k = divmod(int(i), len(NAMES)); print(f"{TARGETS[a]:28s} {NAMES[k]:11s} corr {r[a, k]:+.4f} t {t[a, k]:+.2f} p_family {(1 + (M >= abs(t[a, k])).sum()) / (B + 1):.3f}")


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    tm = np.arange(60, 400); ok("slot_bar: ปิดพอดีชั่วโมง · ประวัติไม่พอ/ไม่มีแท่ง = ข้าม", tm[slot_bar(tm, 2)] == 119 and slot_bar(tm[40:], 2) is None and slot_bar(np.delete(tm, np.s_[110:120]), 3) is None)
    g = np.random.default_rng(3); d = [g.normal(100, 5, 40) for _ in range(4)]; hh, ll, cc = (g.normal(100, 1, 300) for _ in range(3)); base = feats(*d, 30, 100., hh, ll, cc, 59, 10.)
    e = [q.copy() for q in d]; h2, l2, c2 = hh.copy(), ll.copy(), cc.copy()
    for q in e: q[30:] = 999
    for q in (h2, l2, c2): q[60:] = 999
    ok("ตัวแปรไม่เปลี่ยนเมื่อเปลี่ยนข้อมูลหลังจุดตัดสินใจและข้อมูลรายวันของวันนี้", base == feats(*e, 30, 100., h2, l2, c2, 59, 10.)); h3 = hh.copy(); h3[59] = 999; ok("…แต่เปลี่ยนเมื่อแท่งตัดสินใจเปลี่ยน", base != feats(*d, 30, 100., h3, ll, cc, 59, 10.)); ok("จำนวนตัวแปรตรงชื่อ", len(base) == len(NAMES))
    yr = np.repeat(np.arange(2012, 2018), 150); n, S, F = len(yr), 4, len(NAMES)
    def world(rd, rf):
        z = g.normal(size=(n, F)); z[1:] = .7 * z[:-1] + np.sqrt(.51) * z[1:]; x = np.sqrt(.8) * z[:, None] + np.sqrt(.2) * g.normal(size=(n, S, F)); q = lambda r, k: r * x[..., k] + np.sqrt(1 - r * r) * (np.sqrt(.7) * g.normal(size=(n, 1)) + np.sqrt(.3) * g.normal(size=(n, S)))
        a, f = q(rd, 1), q(rf, 2); return x, np.stack([f + a / 2, f - a / 2], 2)
    def run(rd, rf):
        x, P = world(rd, rf); X = np.stack([D1.scores(x[..., k], yr) for k in range(F)], 2); Y = ys(P, np.ones(n), yr); m, s, M = D1.maxt(null(X, Y, yr, g, 200)); t = np.abs((corr(X, Y) - m) / s); return (1 + (M >= t.max()).sum()) / 201, divmod(int(t.argmax()), F), (np.quantile(M, .95) + D1.Z80) * s
    h = np.mean([run(0, 0)[0] <= .05 for _ in range(100)]); ok(f"false alarm ที่ 5%: {h:.3f}", h <= .1)
    det = run(0, 0)[2]
    for nm, a, c in (("ทิศ", (det[0, 1], 0), (0, 1)), ("สองฝั่ง", (0, det[1, 2]), (1, 2))):
        w = np.mean([run(*a)[0] <= .05 for _ in range(50)]); big = run(*(3 * q for q in a)); ok(f"{nm}: power ที่ corr จับได้ {w:.2f} · สัญญาณใหญ่ชี้ช่องถูก", .64 <= w <= .96 and big[0] <= .05 and big[1] == c)
    print(f"[so1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m = a[1] if len(a) > 1 else ""
    if m == "--selftest": return selftest()
    if m == "build" and len(a) == 3: build(a[2]); return 0
    if m == "power" and len(a) == 3: power(a[2]); return 0
    if m == "test" and len(a) == 4:
        git = lambda *q: subprocess.run(["git", "-C", HERE, *q], capture_output=True, text=True).stdout.strip()
        if git("rev-parse", "HEAD") != a[2] or git("status", "--porcelain", "--untracked-files=no"): print("STOP commit ไม่ตรงหรือไฟล์ถูกแก้"); return 2
        test(a[3]); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
