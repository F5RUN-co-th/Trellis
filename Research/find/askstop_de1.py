# -*- coding: utf-8 -*-
"""askstop_de1 — DE-1 (79 ช่อง): ตัวแปรเดิมจาก npz ที่ freeze · คำนวณผลฝั่ง SHORT ใหม่ด้วย stop ที่ ask (trig = เงื่อนไขอย่างเดียว · full = รวมราคาปิด) แล้วรันสถิติเดิม · post-hoc บน SEARCH ที่เปิดผลแล้ว
usage: askstop_de1.py <repo ของ DE-1> <npz…>"""
import sys, io, contextlib
sys.path.insert(0, sys.argv[1] + "/Scripts"); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import de1_hourly_direction as D, brain_v1_run as B, opportunity_validation as O, discovery_probe as Q
Z = [np.load(f) for f in sys.argv[2:]]; V = {k: np.concatenate([z[k] for z in Z]) for k in ("X", "E", "P", "C", "R", "yr", "dts")}; j = np.argsort(V["dts"]); V = {k: v[j] for k, v in V.items()}
ctx = B.load_ctx(); days = {x["dts"]: x for x in O.build_days(ctx)}; o, h, l, c, sp, hour, dow = (ctx[k].tolist() for k in ("o", "h", "l", "c", "sp", "hour", "dow")); PT = B.PT


def short(iend, q0, R, mode):
    ent = c[q0] - B.SLIP_IN; stop, best = ent + R, ent
    for q in range(q0 + 1, iend):
        s = sp[q] * PT
        if hour[q] >= (20 if dow[q] == 5 else 23): return ent - c[q] - s
        if h[q] + (0 if mode == "old" else s) >= stop: return ent - (max(stop, o[q] + s) + B.SLIP_STOP if mode == "full" else max(stop, o[q]) + B.SLIP_STOP + s)
        best = min(best, c[q])
        if ent - best >= Q.A_ARM * R: stop = min(stop, best + Q.D_TRAIL * R)
    return ent - c[iend - 1] - sp[iend - 1] * PT


N = {m: V["P"].copy() for m in ("old", "trig", "full")}
for i, k in enumerate(V["dts"].tolist()):
    x = days[k]; gi = x["gi"]; tm = ctx["tmin"][gi] % 1440
    for s, hh in enumerate(D.SLOTS):
        if not np.isfinite(V["P"][i, s, 1]): continue
        a = D.slot_bar(tm, hh, 30 if hh in D.OPEN else 240)
        for m in N: N[m][i, s, 1] = short(x["iend"], int(gi[a]), x["R"], m)
ok = np.isfinite(V["P"][..., 1]); print("วัน", len(V["R"]), "เหตุการณ์", int(ok.sum()), "· old ต่างจาก npz สูงสุด", float(np.abs(N["old"] - V["P"])[ok].max()))
X, E = D.trail(V["X"]), D.trail(V["E"]); base = None
for m, P in N.items():
    y = (P[..., 0] - P[..., 1]) / V["R"][:, None]; Y = np.where(np.isfinite(y), y, 0); T, S = D.parts(X, E, Y); t = D.tstat(T); p = D.pval(np.concatenate([D.null(T, np.random.default_rng(9000 + i), 20000) for i in range(5)]), t); df = (P[..., 1] - N["old"][..., 1])[ok] / np.repeat(V["R"][:, None], ok.shape[1], 1)[ok]; top = np.argsort(-np.abs(t))[:4]
    print(f"{m:5s} SHORT เปลี่ยน {np.mean(np.abs(df) > 1e-9):.3f} ของเหตุการณ์ · เฉลี่ย {df.mean():+.5f} R · max|t| {np.abs(t).max():.3f} p {p.min():.4f} (100,000 ครั้ง) · " + " · ".join(f"{D.CELLS[i][0]} {D.CELLS[i][1]} t {t[i]:+.3f} p {p[i]:.4f}" for i in top)); base = t if base is None else base; print("      |t| เปลี่ยนมากสุดจากทุกช่อง", round(float(np.abs(t - base).max()), 3))
    for e in D.econ(P, V["R"], Y, T.sum(0)[:4] * 0): print(f"      {e['block']} โยนเหรียญ {e['floor']:+.4f} R [{e['lo']:+.4f}, {e['hi']:+.4f}] · corr คุ้มทุน ทุกครั้ง {e['be_all']:.4f} / 10% {e['be_10']:.4f}")
