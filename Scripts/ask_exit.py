#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ask_exit — exit ที่ SHORT โดน stop เมื่อราคา ask แตะ stop และปิดที่ max(stop, ask open) + slip · LONG เหมือนเดิมทุกค่า
ctx ต้องมี ao, ah = ask open และ ask high ของแท่ง (จาก tick) · approx(ctx) = ประมาณด้วย spread เฉลี่ยของแท่ง ใช้เฉพาะที่ไม่มี tick และต้องบอกในผล
trig = แทน opportunity_validation.trig_trade · walk = แทน ev1_events.walk · world = แทน de1_price_world.exits · usage: ask_exit.py --selftest"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def approx(ctx):
    s = np.asarray(ctx["sp"], float) * .01; return dict(ctx, ao=np.asarray(ctx["o"], float) + s, ah=np.asarray(ctx["h"], float) + s)


def trig(ctx, iend, q0, d, R):
    import opportunity_validation as O
    if d == 1: return O.trig_trade(ctx, iend, q0, d, R)
    c, sp, ao, ah, hour, dow = (ctx[k] for k in ("c", "sp", "ao", "ah", "hour", "dow")); ent = c[q0] - O.SLIP_IN; stop, best = ent + R, ent
    for q in range(q0 + 1, iend):
        if hour[q] >= (20 if dow[q] == 5 else 23): return ent - (c[q] + sp[q] * O.PT)
        if ah[q] >= stop: return ent - (max(stop, ao[q]) + O.SLIP_STOP)
        best = min(best, c[q])
        if ent - best >= O.A_ARM * R: stop = min(stop, best + O.D_TRAIL * R)
    return np.nan


def walk(ctx, s, fin, late, R, px=None, sp=None):
    """ลำดับการตรวจในแท่งเหมือน ev1_events.walk: ครบเวลา → สิ้นวัน (ไม่ใช่วันจบก่อนเวลา) → stop → แท่งสุดท้าย → เลื่อน stop"""
    import ev1_events as V
    day, two = (x.copy() for x in V.walk(ctx, s, fin, late, R, px, sp)); o, c, S, tm, ao, ah = (ctx[k] for k in ("o", "c", "sp", "tmin", "ao", "ah")); bid = o[s] if px is None else px
    for i, a in enumerate(np.asarray(s).tolist()):
        ent = bid[i] - V.SLIP_IN; stop, best, q, f, two_ = ent + R[i], ent, a, int(fin[i]), np.nan; end = tm[a] + V.HOLD
        while True:
            x = np.nan
            if np.isnan(two_) and tm[q] >= end: two_ = ent - (o[q] + S[q] * V.PT)
            if q >= f and not late[i]: x = ent - (c[q] + S[q] * V.PT)
            elif ah[q] >= stop: x = ent - (max(stop, ao[q]) + V.SLIP_STOP)
            elif q >= f: x = ent - (c[q] + S[q] * V.PT)
            if np.isfinite(x): day[i, 1] = x; two[i, 1] = x if np.isnan(two_) else two_; break
            best = min(best, c[q])
            if ent - best >= V.A_ARM * R[i]: stop = min(stop, best + V.D_TRAIL * R[i])
            q += 1
    return day, two


def world(P, R, raw):
    """ผลฝั่ง SHORT ของโลกราคาจาก de1_price_world.world (spread คงที่ จึงรู้ ask แน่นอน) · LONG คงเดิม"""
    import de1_price_world as W
    o, h, l, c, fri, J, a, end = raw; r = R[:, None]; sp = W.SPR * W.PT; ent = c[J][:, a] - W.SLIP_IN; stop = ent + r; best = ent.copy(); out = np.full(ent.shape, np.nan); fin = end[J][:, None]; live = np.isfinite(P[..., 1])
    for q in range(int(a[0]) + 1, W.NB):
        on = np.isnan(out) & (q > a)[None, :] & live; O, H, C = (v[J, q][:, None] for v in (o, h, c)); e = on & (q == fin); out = np.where(e, ent - (C + sp), out); on &= ~e
        k = on & (H + sp >= stop); out = np.where(k, ent - (np.maximum(stop, O + sp) + W.SLIP_STOP), out); on &= ~k; best = np.where(on, np.minimum(best, C), best); stop = np.where(on & (ent - best >= W.A_ARM * r), np.minimum(stop, best + W.D_TRAIL * r), stop)
    return np.stack([P[..., 0], out], -1)


def selftest():
    import opportunity_validation as O, ev1_events as V, de1_price_world as W; bad = []
    def ok(n, v): bad.extend([] if v else [n]); print("  OK " if v else "  BAD", n)
    def bars(rows, sp=30., **k): A = np.array(rows, float); n = len(A); return dict(o=A[:, 0], h=A[:, 1], l=A[:, 2], c=A[:, 3], sp=np.full(n, sp), hour=np.full(n, 10), dow=np.full(n, 2), tmin=np.arange(n) + 600, **k)
    flat = [100, 100, 100, 100]; near = lambda a, b: abs(a - b) < 1e-9; f = lambda rows, sp=30., n=None: trig(approx(bars(rows, sp)), n or len(rows), 0, -1, 1.)
    E = 100 - O.SLIP_IN; S = E + 1                                                    # ราคาเข้าและ stop ของ SHORT ที่ R = 1
    ok("ask แตะ stop แต่ bid ไม่แตะ = โดน ที่ stop + slip", near(f([flat, [100, 100.75, 100, 100], flat]), E - S - O.SLIP_STOP)); ok("โค้ดเดิมไม่โดนในแท่งเดียวกัน", np.isnan(O.trig_trade(bars([flat, [100, 100.75, 100, 100], flat]), 3, 0, -1, 1.)))
    ok("ask ไม่แตะ = ไม่โดน", np.isnan(f([flat, [100, 100.6, 100, 100]]))); ok("เปิดกระโดดข้าม stop = ปิดที่ ask open + slip", near(f([flat, [102, 102.5, 101, 102]]), E - 102.3 - O.SLIP_STOP))
    x = bars([flat, [100, 105, 100, 101]]); x["hour"][1] = 23; ok("แท่งเวลาปิด: ปิดก่อนตรวจ stop เหมือนเดิม", near(trig(approx(x), 2, 0, -1, 1.), E - 101.3)); y = approx(bars([flat, flat, flat])); y["ah"][1] = 101.5; ok("ใช้ ah จาก tick ไม่ใช่ค่าเฉลี่ย", near(trig(y, 3, 0, -1, 1.), E - S - O.SLIP_STOP))
    try: trig(bars([flat, flat]), 2, 0, -1, 1.); ok("ไม่มี ask = ต้องหยุด", False)
    except KeyError: ok("ไม่มี ask = หยุด", True)
    g = np.random.default_rng(5); n = diff = 0; e0 = e1 = 0.
    for _ in range(400):
        c = 1300 + np.cumsum(g.normal(size=300) * .5); o = np.r_[1300, c[:-1]] + g.normal(size=300) * .1; b = bars(np.c_[o, np.maximum(o, c) + np.abs(g.normal(size=300)) * .2, np.minimum(o, c) - np.abs(g.normal(size=300)) * .2, c]); z = approx(dict(b, sp=np.zeros(300))); w = approx(b); R = float(g.uniform(1, 6)); m = 300 if g.random() < .5 else int(g.integers(20, 300))
        a0, a1 = trig(z, m, 0, -1, R), O.trig_trade(z, m, 0, -1, R); e0 = max(e0, 0 if np.isnan(a0) and np.isnan(a1) else abs(a0 - a1)); l0, l1 = trig(w, m, 0, 1, R), O.trig_trade(w, m, 0, 1, R); e1 = max(e1, 0 if np.isnan(l0) and np.isnan(l1) else abs(l0 - l1)); s0, s1 = trig(w, m, 0, -1, R), O.trig_trade(w, m, 0, -1, R); diff += not (s0 == s1 or np.isnan(s0) and np.isnan(s1)); n += 1
    ok(f"spread 0: SHORT เท่าโค้ดเดิม · LONG เท่าเดิมทุกไม้ ({n} ไม้ · SHORT ที่ spread 0.30 ต่าง {diff})", e0 == 0 and e1 == 0 and diff > 50)
    for kind in ("clust", "jump"):
        ctx = V.scene(np.random.default_rng(11), kind, 200); tab = V.table(ctx); A = V.assemble(ctx, tab); k = V.walk; q = A["q"] + 1; j = A["j"]; fin, late = (np.array([t[u] for t in tab])[j] for u in ("fin", "late")); R = A["R"]
        z = approx(dict(ctx, sp=np.zeros(len(ctx["sp"])))); u, v = walk(z, q, fin, late, R), k(z, q, fin, late, R); ok(f"walk {kind}: spread 0 เท่า ev1_events ({len(q)} ไม้)", max(np.abs(a - b).max() for a, b in zip(u, v)) < 1e-9)
        w = approx(ctx); u, v = walk(w, q, fin, late, R), k(w, q, fin, late, R); ok(f"walk {kind}: LONG เท่าเดิม · SHORT ต่าง {np.mean(np.abs(u[0][:, 1] - v[0][:, 1]) > 1e-9):.3f}", all(np.array_equal(a[:, 0], b[:, 0]) for a, b in zip(u, v)))
        y = {t: (w[t].tolist() if isinstance(w[t], np.ndarray) else w[t]) for t in w}; f_ = V.D.close_out(y, trig); day = np.array([f_(int(e) + 1, int(a) - 1, -1, float(r))[0] for a, e, r in zip(q, fin, R)]); x = walk(w, q, fin, late, R, ctx["c"][q - 1])[0][:, 1]; ok(f"walk {kind}: ผลถึงสิ้นวันเท่า trig ทุกไม้เมื่อเข้าที่ราคาเดียวกัน ({len(q)} ไม้ · ต่างสุด {np.abs(day - x).max():.1e})", np.abs(day - x).max() < 1e-9)
    X, E_, P, R, raw = W.world(np.random.default_rng(1), 1, .02); N = world(P, R, raw); o, h, l, c, fri, J, a, end = raw; n = b = 0
    for i in np.random.default_rng(2).integers(0, len(J), 60):
        j = J[i]; e = end[j] + 1; x = approx(dict(o=o[j, :e], h=h[j, :e], l=l[j, :e], c=c[j, :e], sp=np.full(e, W.SPR), hour=(np.arange(e) + W.T0) // 60, dow=np.full(e, 5 if fri[j] else 1)))
        for s in range(len(a)):
            for z, d in enumerate((1, -1)):
                if np.isfinite(N[i, s, z]): n += 1; b += abs(trig(x, e, int(a[s]), d, R[i]) - N[i, s, z]) > 1e-9
    ok(f"โลกราคาเท่า trig ทุกไม้ ({n}) · SHORT ต่างจากเดิม {np.nanmean(np.abs(N[..., 1] - P[..., 1]) > 1e-9):.3f}", n > 500 and b == 0 and np.array_equal(np.isfinite(N), np.isfinite(P)))
    print(f"[ask_exit] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else (print(__doc__) or 2))
