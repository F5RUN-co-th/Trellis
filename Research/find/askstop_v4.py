# -*- coding: utf-8 -*-
"""askstop_v4 — v4 2012–2020 (ไม้จาก h0_day_facts): SHORT โดน stop ที่ ask แทน bid · old = โค้ดเดิม · trig = แก้เฉพาะเงื่อนไข · full = แก้เงื่อนไขและราคาปิด (ask แตะ stop → ปิดที่ max(stop, ask open) + slip)
usage: askstop_v4.py <repo>"""
import sys, csv
sys.path.insert(0, sys.argv[1] + "/Scripts"); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import brain_v1_run as B
c0 = B.load_ctx(); o, h, l, c, sp, day, hour, dow = (c0[k] for k in ("o", "h", "l", "c", "sp", "day", "hour", "dow")); n = len(o)


def leg(k, d, ent, stop, R, mode, mult=1., slip=B.SLIP_STOP):
    best, q = ent, k + 1
    while q < n:
        s = sp[q] * B.PT * mult; a = s if d == -1 and mode != "old" else 0.          # a = ระยะที่ ask อยู่เหนือ bid ในเงื่อนไข
        if day[q] != day[k]:
            hit = o[q] <= stop if d == 1 else o[q] + a >= stop
            if d == 1: return o[q] - slip * hit - ent
            return ent - (o[q] + s + slip * hit)
        if (l[q] <= stop) if d == 1 else (h[q] + a >= stop):
            if d == 1: return min(stop, o[q]) - slip - ent
            return ent - (max(stop, o[q] + s) + slip if mode == "full" else max(stop, o[q]) + slip + s)
        if hour[q] >= (20 if dow[q] == 5 else 23): return c[q] - ent if d == 1 else ent - c[q] - s
        best = max(best, c[q]) if d == 1 else min(best, c[q])
        if (best - ent) * d >= R: stop = max(stop, best - R) if d == 1 else min(stop, best + R)
        q += 1
    raise SystemExit("eof")


F = [r for r in csv.DictReader(x for x in open(sys.argv[1] + "/Research/h0/h0_day_facts_2012_2020.csv", encoding="utf-8") if x[0] != "#") if r["traded"] == "1"]
def book(mode, mult=1., slip=B.SLIP_STOP):
    out = []
    for r in F:
        k = c0["pos"][r["date"] + "T" + r["entry_time"]]; d = int(r["dir"]); hi, lo = c0["lv"][r["date"]]; R = hi - lo; ent = o[k] + sp[k] * B.PT * mult + B.SLIP_IN if d == 1 else o[k] - B.SLIP_IN
        out.append(leg(k, d, ent, max(lo, ent - R) if d == 1 else min(hi, ent + R), R, mode, mult, slip))
    return np.array(out)


ref = np.array([float(r["pnl"]) for r in F]); d = np.array([int(r["dir"]) for r in F]); y = np.array([r["date"][:4] for r in F]); P = {m: book(m) for m in ("old", "trig", "full")}
print("ตรงกับ h0_day_facts (ต่างสุด)", round(np.abs(P["old"] - ref).max(), 4), "ไม้", len(ref))
def dd(p): e = np.cumsum(p); return (np.maximum.accumulate(np.r_[0, e]) - np.r_[0, e]).max()
for m, p in P.items(): ch = np.abs(p - P["old"]) > 1e-9; print(f"{m:5s} รวม {p.sum():+.1f} · SHORT {p[d == -1].sum():+.1f} · LONG {p[d == 1].sum():+.1f} · maxDD {dd(p):.1f} · เปลี่ยน {ch.sum()} ไม้ (แย่ลง {(p < P['old'] - 1e-9).sum()} ดีขึ้น {(p > P['old'] + 1e-9).sum()}) · รายปี " + " ".join(f"{k}:{p[y == k].sum():+.0f}" for k in np.unique(y)))
i = [r["date"] for r in F].index("2020-08-11"); print("2020-08-11", {m: round(p[i], 2) for m, p in P.items()})
for m in ("old", "trig", "full"): print(m, "spread x2", round(book(m, 2.).sum(), 1), "slip +0.50", round(book(m, 1., .53).sum(), 1))
g = np.random.default_rng(20261225)
for m, p in P.items(): b = p[g.integers(0, len(p), (20000, len(p)))].sum(1); print(m, "ช่วง 95% สุ่มไม้", np.percentile(b, [2.5, 97.5]).round(0), "P(<=0)", round((b <= 0).mean(), 3))
