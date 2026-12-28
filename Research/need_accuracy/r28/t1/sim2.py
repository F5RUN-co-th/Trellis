"""synthetic only. usage: sim2.py tune | world <seed> <hl> <sd> | fb <seed> <hl> <sd>
world: null path, IN-1 + MA-1 cells + overlap cells, sensitivity to each lag band in two forms. fb: fitted kernel (c_fit.npz) really feeding back, MA-1 cells only."""
import os, sys, time
import numpy as np
B = "/home/dev-ai/trellis-test/probe_r28/t1/code"; sys.path[:0] = [B + "/Scripts", B + "/Research/need_accuracy"]
import in1_path as Q, r11_cells as R
from scipy.signal import lfilter
np.seterr(all="ignore"); n = 1380; EDGE = [0, 5, 15, 30, 60, 120, 240, 480, 1380, 1380 * 3, 1380 * 10]
hour = np.array([.6, .7, .7, .75, .7, .65, .7, .9, 1.1, 1.15, 1.1, 1.0, 1.05, 1.2, 1.6, 1.7, 1.6, 1.35, 1.1, .85, .75, .7, .6]); hour = hour / np.sqrt((hour ** 2).mean())
def ar(rng, m, phi, sd): return lfilter([1], [1, -phi], rng.normal(0, sd * (1 - phi ** 2) ** .5, m))
def path(seed, hl, sd, days, form=None, c=None):
    rng = np.random.default_rng(90000 + seed); m = days * n; a = ar(rng, days, .97, .35); s = np.exp(np.repeat(a, n)) * np.tile(np.repeat(hour, 60), days) * 2.4e-4
    if sd: s = s * np.exp(ar(rng, m, .5 ** (1 / hl), sd) - sd ** 2)
    e = rng.standard_t(5, m) / np.sqrt(5 / 3)
    if form is None: x = s * e
    else:                               # exact feedback
        S = s.tolist(); E = e.tolist(); cs = [0.] * (m + 1); x = [0.] * m; b = [(lo, hi, float(v) / (hi - lo) ** .5) for lo, hi, v in zip(EDGE[:-1], EDGE[1:], c)]; k0 = float(c[10])
        for i in range(m):
            d = k0 if form == "z" else 0.
            for lo, hi, v in b:
                if i > lo: d += v * (cs[i - lo] - (cs[i - hi] if i > hi else 0.))
            if form == "z": z = E[i] + d; x[i] = S[i] * z; cs[i + 1] = cs[i] + z
            else: x[i] = S[i] * (E[i] + k0) + d; cs[i + 1] = cs[i] + x[i]
        x = np.array(x)
    wd = np.array([d for d in range(15340, 15340 + 2 * days) if (d + 3) % 7 < 5][:days]); t = (wd[:, None] * 1440 + 60 + np.arange(n)).ravel(); q = np.log(1500) + np.cumsum(x); o = np.exp(np.r_[np.log(1500), q[:-1]]); cl = np.exp(q); w1, w2 = np.abs(rng.normal(0, .5, (2, m))) * s
    P = np.stack([o, np.maximum(o, cl) * (1 + w1), np.minimum(o, cl) * (1 - w2), cl, np.maximum(1, rng.poisson(60 * s / 2.4e-4 * np.exp(rng.normal(0, .3, m)))).astype(float)]); return t, P, x, s
def bases(x, s):
    out = []; idx = np.arange(len(x))
    for z, sc in ((x / s, s), (x, 1.)):
        cs = np.cumsum(np.r_[0., z])
        for lo, hi in zip(EDGE[:-1], EDGE[1:]): out.append(np.r_[0., np.cumsum((cs[np.maximum(idx - lo, 0)] - cs[np.maximum(idx - hi, 0)]) / np.sqrt(hi - lo) * sc)])
        out.append(np.r_[0., np.cumsum(s)])
    return np.array(out)                 # 22 rows: z form 11, raw form 11
def run(t, P, G, in1):
    dy = np.unique(t // 1440); L = {k: [] for k in "names N S U H g".split()}
    def cells(end, sg, hold, tag):
        a, z, r = Q.fills(t, P[0], end, hold); ok = np.isfinite(r); ia, iz = np.searchsorted(t, a), np.minimum(np.searchsorted(t, z), len(t) - 1); Y = None if G is None else np.where(ok, G[:, iz] - G[:, ia], 0.); dd = np.searchsorted(dy, a // 1440).clip(0, len(dy) - 1)
        for nm, s in sg:
            k = Q.take(a, z, ok & (s != 0)); m = int(k.sum())
            if m < 50: continue
            y = np.sign(s[k]) * r[k]; sw = np.sqrt((r[k] ** 2).mean()); D = np.bincount(dd[k], y, len(dy)); L["names"].append(f"{nm} {tag}ถือ {hold}"); L["N"].append(m); L["S"].append(sw); L["U"].append((D / np.sqrt((D ** 2).sum())).astype(np.float32)); L["g"].append(y.mean() / sw); L["H"].append(np.zeros(22) if Y is None else (Y[:, k] @ np.sign(s[k])) / m / sw)
    if in1:
        from in1_ind import signals
        for m in Q.TFS:
            end, *b = Q.bars(t, P, m); s = signals(*b, end); good = np.arange(len(end)) > Q.L; q = [("ค " + a, np.where(good, v, 0).astype(np.int8)) for a, v in s.items()]; del s
            for h in Q.HOLDS: cells(end, q, h, f"M{m} ")
    dec, sg, _ = R.signals(t, P); sg = {a: np.nan_to_num(b) for a, b in sg.items()}
    for w in (15, 60):
        A, V, F = (sg[f"ค {u} หน้าต่าง {w}"] for u in ("A tick น้อย 20%", "B ผันผวน น้อย 20%", "F ลำดับ มาก 20%")); sg[f"ค X A&F หน้าต่าง {w}"] = A * (F != 0); sg[f"ค X B&F หน้าต่าง {w}"] = V * (F != 0); sg[f"ค X AB&F หน้าต่าง {w}"] = A * (F != 0) * (V != 0); sg[f"ค X A|B&F หน้าต่าง {w}"] = np.where(A != 0, A, V) * (F != 0)
    for h in R.HOLDS: cells(dec, sg.items(), h, "")
    return {k: np.array(v) for k, v in L.items()}
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); T0 = time.time(); mode = sys.argv[1]
    if mode == "tune":
        from parse import load
        real = {x["name"]: x for x in load(".") if x["f"] == "ma1" and x["name"][2] in "ABF" and " 20%" in x["name"]}
        for hl, sd in ((60, 0.), (30, .4), (60, .4), (120, .4), (60, .6), (120, .6), (240, .6)):
            t, P, x, s = path(1, hl, sd, 700); r = run(t, P, None, False); ix = {a: i for i, a in enumerate(r["names"].tolist())}; e = np.array([np.log(r["S"][ix[a]] * 1e4 / v["sw"]) for a, v in real.items()]); print(f"hl {hl} sd {sd}: rms log error after common scale {e.std():.3f} mean {e.mean():+.3f} | N ratio median", round(float(np.median([r["N"][ix[a]] * 2317 / 700 / v["N"] for a, v in real.items()])), 2), flush=True)
    elif mode == "world":
        sd_, hl, sd = int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]); t, P, x, s = path(sd_, hl, sd, 2317); r = run(t, P, bases(x, s), True); np.savez(f"v2_{sd_}.npz", **r); print("world", sd_, len(r["names"]), round(time.time() - T0), flush=True)
    else:
        sd_, hl, sd, form = int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]; c = np.load("c_fit.npz")[form]; t, P, x, s = path(sd_, hl, sd, 2317, form, c); r = run(t, P, bases(x, s), False); np.savez(f"fb_{form}_{sd_}.npz", c=c, **r); print("fb", form, sd_, round(time.time() - T0), flush=True)
