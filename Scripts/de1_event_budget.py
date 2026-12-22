#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""de1_event_budget — card DE-1: ชุดเหตุการณ์แต่ละแบบให้ข้อมูลเรื่องทิศพอไหม และต้องทายทิศแม่นแค่ไหนจึงคุ้มต้นทุน (SEARCH 2012–2020 · sim)
ไม่ใช้ตัวแปรทำนายใดเลย: วัดเฉพาะจำนวนเหตุการณ์ ผลของสองฝั่ง และความซ้ำซ้อนภายในวัน · exit/ต้นทุน/R = trig_trade และ build_days ของ opportunity_validation.py
usage: de1_event_budget.py --selftest | <FIRST|TRIG60|HOUR>"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SETS = ("FIRST", "TRIG60", "HOUR"); GAP = 60; Z = 1.959964 + 0.841621          # Z: สองด้าน 5% · power 80%
NB = 1000; SEED = 20261222


def pick(kind, on, tmin, last):
    """ตำแหน่งแท่งของเหตุการณ์ในหนึ่งวัน (รู้ ณ close ของแท่งนั้น) · on = แท่งที่ trigger ฝั่งเดียว · last = แท่งสุดท้ายที่เข้าได้"""
    if kind == "HOUR": c = [i for i in range(last + 1) if (tmin[i] + 1) % 60 == 0]
    else: c = [i for i in np.where(on)[0] if i <= last]
    if kind == "FIRST": return c[:1]
    if kind == "HOUR": return c
    out = []
    for i in c:
        if not out or tmin[i] - tmin[out[-1]] >= GAP: out.append(int(i))
    return out


def budget(pL, pS, day, rng):
    """→ dict · diff = long − short (หักค่าเฉลี่ย) · floor = เฉลี่ยสองฝั่ง (โยนเหรียญ) · deff = ความซ้ำซ้อนภายในวันกรณีแย่สุด (ตัวแปรคงที่ทั้งวัน)
    rho_det = corr เล็กสุดที่จับได้ (n_eff แย่สุด .. n) · rho_be = corr ที่กำไรเฉลี่ยเหนือโยนเหรียญ = ต้นทุน เมื่อเทรดทุกเหตุการณ์ (กำไร = E|E[diff|x]|/2 · normal)"""
    d = pL - pS; e = d - d.mean(); u, k = np.unique(day, return_inverse=True); s = np.bincount(k, e); deff = max((s ** 2).sum() / (e ** 2).sum(), 1.0); n = len(d)
    fl = (pL + pS) / 2; sf, c = np.bincount(k, fl), np.bincount(k); i = rng.integers(0, len(u), (NB, len(u))); ci = np.percentile(sf[i].sum(1) / c[i].sum(1), [2.5, 97.5])
    be = max(-fl.mean(), 0) / (np.sqrt(2 / np.pi) * d.std() / 2)
    return dict(n=n, days=len(u), deff=deff, neff=n / deff, floor=fl.mean(), lo=ci[0], hi=ci[1], sd=d.std(), det_worst=Z / np.sqrt(n / deff), det_best=Z / np.sqrt(n), rho_be=be)


def show(kind, b):
    print(f"{kind}: เหตุการณ์ {b['n']} · วัน {b['days']} · ซ้ำซ้อนภายในวัน (แย่สุด) {b['deff']:.2f} · n ใช้ได้จริง {b['neff']:.0f}–{b['n']}\n"
          f"  โยนเหรียญ {b['floor']:+.3f} $/ไม้ [{b['lo']:+.3f}, {b['hi']:+.3f}] · sd(long − short) {b['sd']:.2f}\n"
          f"  corr ที่จับได้ {b['det_best']:.3f}–{b['det_worst']:.3f} · corr ที่คุ้มต้นทุน {b['rho_be']:.3f}")


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    t = np.arange(600, 1000); on = np.zeros(400, bool); on[[5, 30, 64, 65, 130, 399]] = True
    ok("FIRST", pick("FIRST", on, t, 390) == [5]); ok("TRIG60 เว้น ≥ 60 นาที · ไม่เกิน last", pick("TRIG60", on, t, 390) == [5, 65, 130]); ok("HOUR = close ครบชั่วโมง", [int(t[i] + 1) % 60 for i in pick("HOUR", on, t, 390)] == [0] * 6)
    g = np.random.default_rng(1); m, k = 3000, 6; day = np.repeat(np.arange(m), k); x = g.normal(size=m * k)
    for r_, want in ((0.0, 1.0), (1.0, 6.0), (.5, 3.5)):
        q = np.sqrt(r_) * np.repeat(g.normal(size=m), k) + np.sqrt(1 - r_) * g.normal(size=m * k); b = budget(q - .1, -q - .1, day, g); ok(f"deff {r_}: {b['deff']:.2f} ≈ {want}", abs(b["deff"] - want) < .3)
    # corr ที่คุ้มต้นทุน: ทายทิศด้วยตัวแปรที่ corr เท่านั้นพอดี → กำไรเฉลี่ยใกล้ 0
    n = 400000; x = g.normal(size=n); b0 = budget(*(lambda q: (q / 2 - .2, -q / 2 - .2))(4 * g.normal(size=n)), np.arange(n), g); r_ = b0["rho_be"]; q = 4 * (r_ * x + np.sqrt(1 - r_ ** 2) * g.normal(size=n)); ok(f"corr คุ้มทุน {r_:.3f} → กำไร {np.mean(np.sign(x) * q / 2 - .2):+.3f} ≈ 0", abs(np.mean(np.sign(x) * q / 2 - .2)) < .02)
    # corr ที่จับได้: power ≈ 80%
    n = 800; r_ = Z / np.sqrt(n); h = np.mean([abs(np.corrcoef(x_, r_ * x_ + np.sqrt(1 - r_ ** 2) * g.normal(size=n))[0, 1]) * np.sqrt(n) > 1.96 for x_ in g.normal(size=(4000, n))]); ok(f"power ที่ corr จับได้ {h:.2f}", abs(h - .8) < .03)
    print(f"[de1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if a[1:] == ["--selftest"]: return selftest()
    if len(a) != 2 or a[1] not in SETS: print(__doc__); return 2
    from brain_v1_run import load_ctx
    from opportunity_unit_v4 import make_triggers
    from opportunity_validation import build_days, trig_trade
    ctx = load_ctx(); L, S, D = [], [], []; drop = 0; days = build_days(ctx)
    for j, x in enumerate(days):
        gi = x["gi"]; lt, st = make_triggers(x["hh"], x["ll"], x["cc"], x["pdh"], x["pdl"], "both", 60); eod = 20 if ctx["dow"][gi[0]] == 5 else 23
        last = np.where(ctx["hour"][gi] < min(eod - 1, 22))[0]
        if not len(last): continue
        for i in pick(a[1], lt != st, ctx["tmin"][gi], int(last[-1])):
            p = [trig_trade(ctx, x["iend"], int(gi[i]), s, x["R"]) for s in (1, -1)]
            if not np.isfinite(p).all(): drop += 1; continue
            L.append(p[0]); S.append(p[1]); D.append(j)
    print(f"[SIM-SEARCH 2012–2020] วันที่ใช้ได้ {len(days)} · เหตุการณ์ที่ไม่มีราคาปิดท้ายวัน (ตัดทิ้ง) {drop}"); show(a[1], budget(np.array(L), np.array(S), np.array(D), np.random.default_rng(SEED))); return 0


if __name__ == "__main__": sys.exit(main(sys.argv))
