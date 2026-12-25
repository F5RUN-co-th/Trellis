#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ask_exit_v4 — exit ฝั่ง SHORT ที่ตรวจ stop ด้วย ask สำหรับ v4 และใบที่ใช้ทางออกของ v4 (แยกไฟล์จาก ask_exit เพราะ sha ของไฟล์นั้นผูกกับใบก่อนปี 2011)
core = แทน brain_v1_run._walk_core · sim_day = แทน discovery_probe.sim_day · bar_mfe = แทน opportunity_unit_v4.bar_mfe · LONG เรียก code เดิม · usage: ask_exit_v4.py --selftest"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ask_exit as AX
import brain_v1_run as B
OLD = B._walk_core


def core(ctx, k, d, ent, stop0, R, trail_on=True, ts_on=False):
    """→ (แท่งที่ออก กำไร เหตุ armed raised uw30 d30) ลำดับเดิม: ข้ามวัน → stop → สิ้นวัน → 30 นาที → trail · spread 0 ทั้งชุดใช้ bid แทน ask ได้"""
    if d == 1: return OLD(ctx, k, d, ent, stop0, R, trail_on, ts_on)
    if "ao" not in ctx:
        if np.any(np.asarray(ctx["sp"], float) != 0): raise SystemExit("[ask_exit_v4] STOP: ไม่มี ask")
        ctx = dict(ctx, ao=ctx["o"], ah=ctx["h"])
    o, c, sp, ao, ah, tm, hour, day, dow = (ctx[x] for x in ("o", "c", "sp", "ao", "ah", "tmin", "hour", "day", "dow")); stop, best, armed, done, uw, d30 = stop0, ent, False, False, None, None
    out = lambda q, x, why: (q, ent - x, why, armed, stop != stop0, uw, d30)
    for q in range(k + 1, len(o)):
        if day[q] != day[k]: return out(q, ao[q] + B.SLIP_STOP, "stop") if ao[q] >= stop else out(q, o[q] + sp[q] * B.PT, "catchup")
        if ah[q] >= stop: return out(q, max(stop, ao[q]) + B.SLIP_STOP, "stop")
        if hour[q] >= (20 if dow[q] == 5 else 23): return out(q, c[q] + sp[q] * B.PT, "eod")
        if not done and tm[q] >= tm[k] + B.TS_MIN:
            done, d30 = True, ent - c[q]; uw = d30 <= 0
            if ts_on and uw: return out(q, c[q] + sp[q] * B.PT, "tstop")
        best = min(best, c[q])
        if ent - best >= B.A * R:
            armed = True
            if trail_on: stop = min(stop, best + B.D_TRAIL * R)
    return len(o) - 1, np.nan, "eof", armed, stop != stop0, uw, d30


def sim_day(ctx, i0, i1, phi, plo, R):
    """หลังเจอสัญญาณแล้ว กติกาออกของ discovery_probe เหมือน trig_trade ทุกข้อ จึงเรียก ask_exit.trig จากแท่งสัญญาณ"""
    import discovery_probe as Q
    r = Q._old_sim(ctx, i0, i1, phi, plo, R) if hasattr(Q, "_old_sim") else Q.sim_day(ctx, i0, i1, phi, plo, R)
    if r[2] != -1: return r
    q = next(i for i in range(i0, i1) if 1 <= ctx["hour"][i] < 22 and (ctx["c"][i] > phi or ctx["c"][i] < plo)); x = AX.trig(ctx, i1, q, -1, R); return x, ("eof" if np.isnan(x) else "ask"), -1


def bar_mfe(h, l, c, R, H=None, stopmult=1.0, ah=None):
    """ระยะที่ได้สูงสุดก่อนโดน stop · SHORT โดน stop เมื่อ ask high ห่างจากราคาเข้าถึงระยะ stop · ระยะที่ได้ใช้ bid ตามนิยามเดิม"""
    import opportunity_unit_v4 as U
    H = U.H if H is None else H; old = getattr(U, "_old_mfe", U.bar_mfe); ml, ms = old(h, l, c, R, H=H, stopmult=stopmult)
    if ah is None: raise SystemExit("[ask_exit_v4] STOP: bar_mfe ไม่มี ask")
    m = len(c); dead = np.zeros(m, bool); fav = np.zeros(m); k = stopmult * R
    for j in range(1, min(H, m)):
        i = np.arange(m - j); hit = ah[i + j] - c[i] >= k; up = ~dead[i] & ~hit; fav[i[up]] = np.maximum(fav[i[up]], c[i[up]] - l[i[up] + j]); dead[i[hit]] = True
        if dead.all(): break
    return ml, fav / R


def trade_R(hh, ll, cc, i, d, R, cost, ah, sp):
    """แทน direction_predictor.trade_R ฝั่ง SHORT: stop เมื่อ ask high · เป้าเมื่อ bid low + spread · ปิดที่ระดับ stop หรือเป้าจึงไม่หัก spread ซ้ำ (cost เดิมรวม spread ตอนเข้าไว้) · สิ้นวันหัก cost เต็มตามเดิม"""
    import direction_predictor as P
    if d == 1: return P._old_trade(hh, ll, cc, i, d, R, cost) if hasattr(P, "_old_trade") else P.trade_R(hh, ll, cc, i, d, R, cost)
    e = cc[i]; k = cost - sp[i] * B.PT / R; st = np.flatnonzero(ah[i + 1:] - e >= P.STOP * R); tg = np.flatnonzero(e - (ll[i + 1:] + sp[i + 1:] * B.PT) >= P.T_TGT * R); a, b = (v[0] if len(v) else len(cc) for v in (st, tg))
    return (e - cc[-1]) / R - cost if a == b == len(cc) else -P.STOP - k if a <= b else P.T_TGT - k      # แตะทั้งคู่ในแท่งเดียว = stop ตามกติกาเดิม


def residual_mfe(h, l, c, t, d, R, ah):
    """แทน opportunity_unit_v3.residual_mfe: SHORT หยุดเมื่อ ask high ห่างจากราคาเข้าถึง R"""
    import opportunity_unit_v3 as W
    if d == 1: return W.residual_mfe(h, l, c, t, d, R)
    e = min(t + W.H, len(c)); k = np.flatnonzero(ah[t + 1:e] - c[t] >= R); q = t + 1 + k[0] if len(k) else e; return max(0., float((c[t] - l[t + 1:q]).max())) / R if q > t + 1 else 0.


def big(z, g, n=4):
    """ใส่แท่งใหญ่ที่แตะได้ทั้งสองฝั่ง"""
    i = g.integers(5, len(z["c"]), n); w = g.uniform(3, 12, n); z["h"][i] += w; z["l"][i] -= w; return z


def selftest():
    import opportunity_unit_v4 as U, discovery_probe as Q; bad = []; g = np.random.default_rng(3)
    def ok(n, v): bad.extend([] if v else [n]); print("  OK " if v else "  BAD", n, flush=True)
    def path(n, sp, days=2, start=600): c = 1300 + np.cumsum(g.normal(size=n) * .5); o = np.r_[1300, c[:-1]] + g.normal(size=n) * .3; t = np.arange(n) * (days * 1440 // n) + start + 1440 * 15000; return dict(o=o, h=np.maximum(o, c) + np.abs(g.normal(size=n)) * .2, l=np.minimum(o, c) - np.abs(g.normal(size=n)) * .2, c=c, sp=np.full(n, float(sp)), tmin=t, hour=t // 60 % 24, day=t // 1440, dow=(t // 1440 + 4) % 7)
    same = lambda a, b: a[0] == b[0] and a[2:6] == b[2:6] and np.isclose(a[1], b[1], atol=1e-9, equal_nan=True) and (a[6] == b[6] or np.isclose(a[6], b[6])); n0 = n1 = df = 0; why = {}
    for i in range(1500):
        z = path(400, 0); z = z if i % 2 else {k: v[z["hour"] < 20] for k, v in z.items()}; R = float(g.uniform(1, 12)); d = 1 if g.random() < .5 else -1; a = (z, 0, d, float(z["c"][0]), float(z["c"][0]) - d * R * g.uniform(.5, 1), R, g.random() < .8, g.random() < .5); u, v = core(*a), OLD(*a); n0 += not same(u, v); why[v[2]] = why.get(v[2], 0) + (d == -1)
        w = AX.approx(dict(z, sp=np.full(len(z["o"]), 40.))); u, v = core(w, *a[1:]), OLD(w, *a[1:]); n1 += d == 1 and not same(u, v); df += d == -1 and not same(u, v)
    ok(f"spread 0 เท่า code เดิมทุกค่า 1,500 ไม้ (SHORT ตามเหตุที่ออก {why}) · LONG เท่าเดิมที่ spread 0.40 · SHORT ต่าง {df}", n0 == 0 and n1 == 0 and df > 100 and min(why.get(k, 0) for k in ("stop", "catchup", "eod", "tstop")) >= 5)
    f = lambda x: core(AX.approx(x), 0, -1, 100., 101., 1.); e = lambda rows, day: dict(zip("ohlc", np.array(rows, float).T), sp=np.full(len(rows), 30.), tmin=np.arange(len(rows)), hour=np.full(len(rows), 10), day=np.array(day), dow=np.full(len(rows), 2)); F = [100.] * 4
    a, b, c = f(e([F, [100.8, 100.8, 100.8, 100.8]], [0, 1])), f(e([F, [100.5, 100.9, 100.5, 100.5]], [0, 1])), f(e([F, [100, 100.75, 100, 100]], [0, 0])); ok("ข้ามวัน: ask open เกิน stop = ปิดที่ ask open + slip · ไม่เกิน = ปิดที่ bid open + spread เฉลี่ย (นิยามเดิม) แม้ ask high เกินภายหลัง · วันเดียวกัน = stop + slip", a[2] == "stop" and np.isclose(a[1], 100 - 101.1 - B.SLIP_STOP) and b[2] == "catchup" and np.isclose(b[1], 100 - 100.8) and c[2] == "stop" and np.isclose(c[1], -1 - B.SLIP_STOP))
    try: core(path(20, 30), 0, -1, 1300., 1301., 1.); r = False
    except SystemExit: r = True
    ok("ไม่มี ask และ spread ไม่เป็นศูนย์ = หยุด", r); n = m = ch = 0
    for _ in range(400):
        z = path(300, 0, 1, 60); R = float(g.uniform(1, 6)); a = (0, 300, 1300 + g.uniform(1, 4), 1300 - g.uniform(1, 4), R); u, v = sim_day(AX.approx(z), *a), Q.sim_day(z, *a); n += not (u[2] == v[2] and np.isclose(u[0], v[0], equal_nan=True)); w = AX.approx(dict(z, sp=np.full(300, 40.))); u, v = sim_day(w, *a), Q.sim_day(w, *a); m += v[2] == 1 and u != v; ch += v[2] == -1 and not np.isclose(u[0], v[0], equal_nan=True)
    ok(f"sim_day: spread 0 เท่าเดิมทุกวัน · LONG เท่าเดิม · SHORT ต่าง {ch}", n == 0 and m == 0 and ch > 20); z = path(300, 0); u, v = bar_mfe(z["h"], z["l"], z["c"], 3., ah=z["h"]), U.bar_mfe(z["h"], z["l"], z["c"], 3.); w = bar_mfe(z["h"], z["l"], z["c"], 3., ah=z["h"] + .4); ok("bar_mfe: spread 0 เท่าเดิม · spread มากขึ้น SHORT ได้ไม่มากกว่าเดิม", np.allclose(u[0], v[0]) and np.allclose(u[1], v[1]) and (w[1] <= v[1] + 1e-12).all() and (w[1] < v[1]).any() and np.array_equal(w[0], v[0]))
    import direction_predictor as P, opportunity_unit_v3 as W; n = ch = both = rs = rc = 0
    for _ in range(600):
        z = path(300, 0, 1, 60); z = big(z, g) if _ % 2 else z; R = float(g.uniform(1, 8)); i = int(g.integers(0, 250)); a = (z["h"], z["l"], z["c"], i, -1, R); u = np.flatnonzero(z["h"][i + 1:] - z["c"][i] >= R); v = np.flatnonzero(z["c"][i] - z["l"][i + 1:] >= 1.5 * R); both += bool(len(u) and len(v) and u[0] == v[0]); x, y = residual_mfe(*a, z["h"]), W.residual_mfe(*a); rs += not np.isclose(x, y); rc += residual_mfe(*a, z["h"] + .4) < y - 1e-12; n += not np.isclose(trade_R(*a, .05, z["h"], z["sp"]), P.trade_R(*a, .05)); s = np.full(300, 40.); u, v = trade_R(*a, .05 + .4 / R, z["h"] + .4, s), P.trade_R(*a, .05 + .4 / R); ch += not np.isclose(u, v)
    e0 = [100.] * 3; x = [trade_R(np.array(h), np.array(l), np.array([100, 100, c]), 0, -1, 1., .4, np.array(h) + .3, np.full(3, 30.)) for h, l, c in (([100, 100.7, 100], e0, 100), (e0, [100, 98.2, 98.2], 98.2), (e0, [100, 98.3, 98.3], 98.3))]; ok(f"residual_mfe: spread 0 เท่าเดิม 600 ครั้ง · ask สูงขึ้นทำให้ได้น้อยลง {rc} ครั้ง", rs == 0 and rc > 10); ok(f"trade_R: spread 0 เท่าเดิม 600 ไม้ (แตะ stop และเป้าในแท่งเดียว {both}) · spread 0.40 ต่าง {ch} · stop และเป้าไม่หัก spread ซ้ำ · ขาดเป้าเพราะ spread = สิ้นวันหักเต็ม", n == 0 and both >= 20 and ch > 50 and np.allclose(x, [-1.1, 1.4, 1.3]))
    print(f"[ask_exit_v4] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else (print(__doc__) or 2))
