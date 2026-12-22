#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ce1_power_map — card CE-1: ขนาด edge ด้านทิศที่เล็กที่สุดซึ่ง pipeline ของ CLAIM-0010 จับได้ บนจำนวนไม้ที่มี (SEARCH · walk-exit จริง)
โลก = X + ทิศ v4 จริงอยู่ที่เดิม · คู่ (pL, pS, R) จริงถูกจัดใหม่ภายในกลุ่ม ปี × ทิศ v4 → ความสัมพันธ์ X↔payoff จริงถูกตัดทุกโลก (ไม่ใช่ผลทดสอบของข้อมูลจริง)
แกน LS: อันดับของ (pL−pS)/R จับกับ k = ρ·z + √(1−ρ²)·ε · z = normal score ของ score ในกลุ่ม (→ k ~ N(0,1) · δ คำนวณด้วย quadrature) · แกน FL: score คูณ −ทิศ v4
usage: ce1_power_map.py --selftest | --describe | --time | --report <v4 $/ไม้> <csv…> | <out.csv> <shard> <nshards> <draws> <draws_null>   (ไม่ทับไฟล์เดิม)"""
import io, os, sys, time
for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[_k] = "1"
import numpy as np
from scipy.special import ndtr, ndtri
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from direction_predictor import fit_signedR
from direction_at_real_exit import build_rows, sign_gate, _rng, TEST_YEARS
from dir_features import FEATS
ROOT = 20261222; RHOS = (0.1, 0.2, 0.3, 0.45, 0.65); ALPHA = 0.05; POWER = 0.80; NF = len(FEATS); MID = "2018"; PHI = -0.075   # PHI จาก --describe (1486 ไม้ · SEARCH)
EPS = ndtri((np.arange(400) + 0.5) / 400)                                   # จุด quadrature ของ ε


class Data: pass


def load():
    from brain_v1_run import load_ctx
    r = build_rows(load_ctx()); D = Data()
    D.X = np.array([x["feat"] for x in r], float); D.d = np.array([x["d"] for x in r]); D.yr = np.array([x["yr"] for x in r]); D.day = np.array([x["dayix"] for x in r])
    D.pay = np.array([(x["pL"], x["pS"], x["R"]) for x in r], float); D.emb = max(x["hold"] for x in r); return prep(D)


def prep(D):
    D.groups = [g for g in (np.where((D.yr == y) & (D.d == s))[0] for y in np.unique(D.yr) for s in (1, -1)) if len(g)]
    D.folds = [(tr, te) for Y in TEST_YEARS for te in [np.where(D.yr == Y)[0]] if len(te) >= 50 for tr in [np.where((D.yr < Y) & (D.day < D.day[te].min() - D.emb))[0]] if len(tr) >= 300]
    D.oos = np.concatenate([te for _, te in D.folds]); D.Z = (D.X - D.X.mean(0)) / (D.X.std(0) + 1e-9); return D


def configs():
    """รูปแบบสัญญาณทั้งหมด (ตรึงด้วย ROOT) · tdir คงที่ในกลุ่ม → ไม่ใช้เป็น score"""
    g = _rng("ce1_shapes", ROOT); out = [("S1", "LS", FEATS[k], ("lin", np.eye(NF)[k])) for k in range(1, NF)]
    W = [g.standard_normal(NF) * (np.arange(NF) > 0) for _ in range(10)]; P = [tuple(g.choice(np.arange(1, NF), 2, replace=False)) for _ in range(10)]
    out += [("S2", "LS", f"w{i}", ("lin", w)) for i, w in enumerate(W)] + [("S3", "LS", f"{FEATS[a]}*{FEATS[b]}", ("mul", (a, b))) for a, b in P]
    out += [("S4", "LS", f"w{i}_flip{MID}", ("era", w)) for i, w in enumerate(W)] + [("S5", "FL", FEATS[k], ("lin", np.eye(NF)[k])) for k in range(1, NF)]
    return out


def score(D, spec, axis):
    kind, a = spec; s = D.Z[:, a[0]] * D.Z[:, a[1]] if kind == "mul" else D.Z @ a
    if kind == "era": s = np.where(D.yr >= MID, -s, s)
    return -D.d * s if axis == "FL" else s


def world(D, s, rho, rng):
    """→ (pay ที่จัดใหม่, δ $/ไม้ บน OOS = มูลค่าของกติกาที่รู้ E[Δ$|score, กลุ่ม] ลบกติกาที่รู้แค่ E[Δ$|กลุ่ม] → เฉพาะส่วนที่มาจาก score)"""
    pay = np.empty_like(D.pay); best = np.zeros(len(D.d)); e = rng.standard_normal(len(D.d))
    for i in range(1, len(e)): e[i] = PHI * e[i - 1] + np.sqrt(1 - PHI ** 2) * e[i]   # noise มี ACF lag 1 เท่าของจริง (ลำดับแถว = เวลา) · marginal ยังเป็น N(0,1)
    for g in D.groups:
        m = len(g); src = D.pay[g]; v = (src[:, 0] - src[:, 1]) / src[:, 2]; src = src[np.argsort(v, kind="stable")]
        z = ndtri((np.argsort(np.lexsort((rng.random(m), s[g]))) + 0.5) / m)
        pay[g] = src[np.argsort(np.argsort(rho * z + np.sqrt(1 - rho ** 2) * e[g]))]
        dlt = -D.d[g[0]] * (src[:, 0] - src[:, 1])                          # Δ$ = ตรงข้าม v4 − v4 (ทิศคงที่ในกลุ่ม) เรียงตาม v
        u = ndtr(rho * z[:, None] + np.sqrt(1 - rho ** 2) * EPS[None, :]); best[g] = np.maximum(dlt[np.minimum((u * m).astype(int), m - 1)].mean(1), 0) - max(dlt.mean(), 0)
    return pay, float(best[D.oos].mean())


def lift(D, pay, dirs):
    p = pay[D.oos]; d = D.d[D.oos]; a = np.concatenate(dirs)
    return float((np.where(a == 1, p[:, 0], p[:, 1]) - np.where(d == 1, p[:, 0], p[:, 1])).mean())


def gate(X, y, days, rng, B=300):
    """= sign_gate() ของ direction_at_real_exit.py เมื่อหนึ่งวันมีหนึ่งไม้: สุ่มลำดับเดียวกัน แต่คิด corr จากจำนวนครั้งที่ถูกสุ่ม (matrix) · --selftest เทียบกับตัวเดิม"""
    n = len(y)
    if len(np.unique(days)) != n or (np.diff(days) < 0).any(): return sign_gate(X, y, days, rng, B)
    keep = np.zeros(X.shape[1], bool); y = y - y.mean()
    for k in range(X.shape[1]):
        x = X[:, k]
        if np.std(x) < 1e-12: continue
        x = x - x.mean(); C = np.bincount((rng.integers(0, n, size=(B, n)) + n * np.arange(B)[:, None]).ravel(), minlength=B * n).reshape(B, n) / n
        mx, my, xx, yy, xy = (C @ np.c_[x, y, x * x, y * y, x * y]).T
        lo, hi = np.percentile((xy - mx * my) / np.sqrt((xx - mx * mx) * (yy - my * my)), [2.5, 97.5]); keep[k] = lo > 0 or hi < 0
    return keep


def t_lin(D, pay, tag):
    """= wf() ของ direction_at_real_exit.py (gate → standardize → fit_signedR → p ≥ 0.5 · keep = 0 → ทิศ v4)"""
    rl, rs = pay[:, 0] / pay[:, 2], pay[:, 1] / pay[:, 2]; out = []
    for n, (tr, te) in enumerate(D.folds):
        keep = gate(D.X[tr], rl[tr] - rs[tr], D.day[tr], _rng(f"{tag}_g{n}", ROOT))
        if not keep.any(): out.append(D.d[te]); continue
        mu, sd = D.X[tr][:, keep].mean(0), D.X[tr][:, keep].std(0) + 1e-9
        A = lambda i: np.c_[np.ones(len(i)), (D.X[i][:, keep] - mu) / sd]
        out.append(np.where(1 / (1 + np.exp(-np.clip(A(te) @ fit_signedR(A(tr), rl[tr], rs[tr]), -30, 30))) >= 0.5, 1, -1))
    return lift(D, pay, out)


def t_gbm(D, pay, seed):
    """= gbm_eval() ของ direction_at_real_exit.py"""
    lib = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "pylib")   # .19: lightgbm แยกจาก python กลาง (ไม่แตะ venue ของ AD-4)
    if os.path.isdir(lib) and lib not in sys.path: sys.path.append(lib)
    import lightgbm as lgb                                                  # native API · param เท่ากับ LGBMClassifier ตัวเดิม (ไม่ต้องมี sklearn)
    v = pay[:, 0] / pay[:, 2] - pay[:, 1] / pay[:, 2]; out = []
    for tr, te in D.folds:
        P = dict(objective="binary", max_depth=3, num_leaves=31, learning_rate=0.05, min_data_in_leaf=max(20, len(tr) // 20), feature_fraction=0.8, verbosity=-1, seed=seed, num_threads=1)
        m = lgb.train(P, lgb.Dataset(D.X[tr], (v[tr] >= 0).astype(int), weight=np.abs(v[tr])), 150); out.append(np.where(m.predict(D.X[te]) > 0.5, 1, -1))
    return lift(D, pay, out)


def draw(D, c, rho, k):
    shape, axis, name, spec = c; tag = f"ce1_{shape}_{name}_{rho}_{k}"; rng = _rng(tag, ROOT); pay, dl = world(D, score(D, spec, axis), rho, rng)
    return dl, t_lin(D, pay, tag), t_gbm(D, pay, int(rng.integers(1 << 30)))


def jobs(n, n0):
    """null (ρ = 0) ไม่ขึ้นกับรูปแบบ → ใช้ชุดเดียว · เรียงสลับเพื่อให้ทุก shard หนักเท่ากัน"""
    C = configs(); return [(C[0], 0.0, k) for k in range(n0)] + [(c, r, k) for k in range(n) for r in RHOS for c in C]


def synth(n=1500):
    g = np.random.default_rng(1); D = Data(); D.X = g.standard_normal((n, NF)); D.d = np.where(g.random(n) < .5, 1, -1); D.X[:, 0] = D.d; D.yr = np.sort(np.array([str(2012 + i % 9) for i in range(n)])); D.day = np.arange(n); D.emb = 2
    R = g.uniform(4, 12, n); cur, opp = 0.38 + 6 * g.standard_t(5, n), -0.78 + 6 * g.standard_t(5, n); D.pay = np.c_[np.where(D.d == 1, cur, opp), np.where(D.d == 1, opp, cur), R]; return prep(D)


def mde(d, hit, a0):
    """δ ที่ power ถึง POWER: จุด (δ เฉลี่ยต่อ ρ, อัตราจับได้) + จุดเริ่ม (0, a0) → PAVA (ไม่ลดลง) → interpolate เชิงเส้น · ไม่ถึง = inf"""
    x = np.r_[0, d]; b = [[a0, 1e9, 1]] + [[h.mean(), len(h), 1] for h in hit]; i = 0
    while i < len(b) - 1:
        if b[i][0] <= b[i + 1][0]: i += 1; continue
        p, q = b[i], b.pop(i + 1); b[i] = [(p[0] * p[1] + q[0] * q[1]) / (p[1] + q[1]), p[1] + q[1], p[2] + q[2]]; i = max(i - 1, 0)
    y = np.repeat([v[0] for v in b], [v[2] for v in b]); j = np.argmax(y >= POWER)
    return np.inf if y[j] < POWER else float(x[j - 1] + (POWER - y[j - 1]) * (x[j] - x[j - 1]) / (y[j] - y[j - 1]))


def report(files, v4):
    """จับได้ = T_lin หรือ T_gbm เกิน quantile 1 − ALPHA/2 ของโลก ρ = 0 (ตัวละ ALPHA/2) · ตารางต่อรูปแบบ: MDE $/ไม้ · CI 95% (bootstrap draw) · เท่าของกำไรเฉลี่ย v4"""
    R = []; ends = 0
    for f in files:
        L = io.open(f, encoding="utf-8").read().splitlines(); assert L[-1] == f"# end {len(L) - 2}", f"{f} ไม่ครบ"; R += [l.split(",") for l in L[1:-1]]
    assert len({tuple(x[:5]) for x in R}) == len(R), "draw ซ้ำ"; g = np.random.default_rng(ROOT); T = np.array([x[5:] for x in R], float); rho = np.array([float(x[3]) for x in R]); key = np.array(["|".join(x[:3]) for x in R])
    nul = T[rho == 0][:, 1:]; c = np.quantile(nul, 1 - ALPHA / 2, axis=0); hit = (T[:, 1:] > c); any_ = hit.any(1); a0 = any_[rho == 0].mean()
    print(f"draws={len(R)} null={len(nul)} · T null เฉลี่ย {nul.mean(0).round(3)} sd {nul.std(0).round(3)} เกณฑ์ {c.round(3)} · false alarm รวม {a0:.3f} · v4 {v4:+.3f} $/ไม้\nรูปแบบ                                MDE80 $/ไม้ [CI95]        เท่าของ v4 · อัตราจับได้ต่อ ρ (lin/gbm/รวม) · δ ต่อ ρ")
    out = {}
    for k in sorted(set(key[rho > 0])):
        m = [np.where((key == k) & (rho == r_))[0] for r_ in sorted(set(rho[rho > 0]))]; d = [T[i, 0].mean() for i in m]; e = mde(d, [any_[i] for i in m], a0)
        bs = [mde(d, [any_[g.choice(i, len(i))] for i in m], a0) for _ in range(500)]; lo, hi = np.quantile(bs, [.025, .975], method="nearest"); out[k] = e
        print(f"{k:36s} {e:6.2f} [{lo:.2f}, {hi:.2f}]  {e / v4:5.1f}× · " + " ".join(f"{hit[i, 0].mean():.2f}/{hit[i, 1].mean():.2f}/{any_[i].mean():.2f}" for i in m) + " · " + " ".join(f"{x:.2f}" for x in d))
    for q in sorted({k[:2] for k in out}): v = [e for k, e in out.items() if k[:2] == q]; print(f"{q}: ดีสุด {min(v):.2f} กลาง {np.median(v):.2f} แย่สุด {max(v):.2f} $/ไม้ (n={len(v)})")
    return out


def selftest():
    D = synth(); bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    C = configs(); ok("66 รูปแบบ ชื่อไม่ซ้ำ", len(C) == 66 and len({c[:3] for c in C}) == 66); g = np.random.default_rng(2); v4 = lambda p: np.where(D.d == 1, p[:, 0], p[:, 1])
    for c in (C[2], C[20], C[30], C[40], C[50]):
        s = score(D, c[3], c[1]); dl = [np.mean([world(D, s, r, g)[1] for _ in range(3)]) for r in (0, .2, .45, .9)]; pay = world(D, s, .9, g)[0]
        ok(f"{c[0]}: ชุด payoff และกำไร v4 คงเดิมทุกกลุ่ม", all(np.array_equal(np.sort(pay[q], 0), np.sort(D.pay[q], 0)) and np.isclose(v4(pay)[q].sum(), v4(D.pay)[q].sum()) for q in D.groups))
        ok(f"{c[0]}: δ เพิ่มตาม ρ {np.round(dl, 2)}", dl[0] < .05 and dl[0] <= dl[1] <= dl[2] <= dl[3])
        # δ = มูลค่าที่กติกา oracle ได้จริง: ประเมินกติกา (E[Δ|score] > 0) บนโลกใหม่ที่ score เดิม
        E = np.mean([(lambda p: -D.d * (p[:, 0] - p[:, 1]))(world(D, s, .45, g)[0]) for _ in range(400)], 0); T = np.mean([(lambda p: -D.d * (p[:, 0] - p[:, 1]))(world(D, s, .45, g)[0]) for _ in range(400)], 0)
        B = np.zeros(len(E))
        for q in D.groups: B[q] = max((-D.d * (D.pay[:, 0] - D.pay[:, 1]))[q].mean(), 0)
        got = float((np.where(E > 0, T, 0) - B)[D.oos].mean()); ok(f"{c[0]}: δ quadrature {dl[2]:.2f} ≈ จำลอง {got:.2f}", abs(got - dl[2]) < .12)
    y = (D.pay[:, 0] - D.pay[:, 1]) / D.pay[:, 2] + 0.08 * D.X[:, 3] * 6; K = [(gate(D.X[:n], y[:n], D.day[:n], _rng(f"g{i}", i)), sign_gate(D.X[:n], y[:n], D.day[:n], _rng(f"g{i}", i))) for i, n in enumerate((400, 900))]
    ok(f"gate เร็ว = sign_gate เดิม (เลือก {[int(a.sum()) for a, _ in K]})", all(np.array_equal(a, b) for a, b in K) and sum(a.sum() for a, _ in K) > 0)
    ok("mde: จุดตัด 0.80 · ไม่ถึง = inf · PAVA", abs(mde([1, 2], [np.r_[np.ones(6), np.zeros(4)], np.ones(10)], .05) - 1.5) < 1e-9 and mde([1], [np.zeros(9)], .05) == np.inf and mde([1, 2, 3], [np.ones(10) * .5, np.ones(10) * .3, np.ones(10)], .05) > 2)
    v = lambda p: (p[:, 0] - p[:, 1]) / p[:, 2]; s = score(D, C[2][3], "LS"); ok("แกน LS: score สูง → long ดีกว่า", np.corrcoef(s, v(world(D, s, .9, g)[0]))[0, 1] > .5)
    f = score(D, C[50][3], "FL"); x = D.Z @ C[50][3][1]; p = world(D, f, .9, g)[0]; ok("แกน FL: score สูง → ฝั่งตรงข้าม v4 ดีกว่า", np.corrcoef(x, -D.d * v(p))[0, 1] > .5)
    s = score(D, C[2][3], "LS"); hi = [t_lin(D, world(D, s, .9, g)[0], f"st{i}") for i in range(3)]; lo = [t_lin(D, world(D, s, 0, g)[0], f"sn{i}") for i in range(3)]; ok(f"positive control: T_lin ขยับตาม δ {np.round(hi, 2)} vs {np.round(lo, 2)}", min(hi) > max(lo) + 1)
    ok("fold: train ก่อน test", all(max(D.yr[tr]) < min(D.yr[te]) for tr, te in D.folds)); print(f"[ce1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def describe(D):
    """ค่าที่ card ต้องใช้ก่อน freeze · ไม่แตะความสัมพันธ์ X↔payoff"""
    v = (D.pay[:, 0] - D.pay[:, 1]) / D.pay[:, 2]; r = v.copy(); cur = np.where(D.d == 1, D.pay[:, 0], D.pay[:, 1])
    for g in D.groups: r[g] -= r[g].mean()
    print(f"n={len(v)} OOS={len(D.oos)} folds={len(D.folds)} กลุ่ม={len(D.groups)} เล็กสุด={min(map(len, D.groups))} · v4 เฉลี่ย OOS {cur[D.oos].mean():+.3f} $/ไม้ · ทั้งช่วง {cur.mean():+.3f}")
    print("ACF ของ (long−short)/R หักค่าเฉลี่ยกลุ่ม lag 1-5:", np.round([np.corrcoef(r[:-L], r[L:])[0, 1] for L in range(1, 6)], 3), f"· ±1.96/√n = {1.96 / np.sqrt(len(v)):.3f}")


def main(a):
    if a[1:] == ["--selftest"]: return selftest()
    if a[1:2] == ["--report"] and len(a) > 3: report(a[3:], float(a[2])); return 0
    if len(a) not in (2, 6): print(__doc__); return 2
    D = load()
    if a[1] == "--describe": describe(D); return 0
    if a[1] == "--time":
        for c in (configs()[2], configs()[20], configs()[30]):
            t = time.time(); s = score(D, c[3], c[1]); p = world(D, s, .3, _rng("t", 1))[0]; t1 = time.time(); t_lin(D, p, "t"); t2 = time.time(); t_gbm(D, p, 1); print(f"{c[0]} world {t1-t:.2f}s lin {t2-t1:.2f}s gbm {time.time()-t2:.2f}s", flush=True)
        return 0
    sh, ns, n, n0 = map(int, a[2:]); J = jobs(n, n0)[sh::ns]
    with io.open(a[1], "x", encoding="utf-8", newline="\n") as f:
        f.write("shape,axis,name,rho,k,delta,t_lin,t_gbm\n")
        for c, r, k in J: x = draw(D, c, r, k); f.write(f"{c[0]},{c[1]},{c[2]},{r},{k}," + ",".join(f"{y:.6f}" for y in x) + "\n"); f.flush()
        f.write(f"# end {len(J)}\n")
    return 0


if __name__ == "__main__": sys.exit(main(sys.argv))
