#!/usr/bin/env python3
"""r14_curve — ขั้น A ของ r14_plan.md: ข้อมูลเรียนมากขึ้นทำให้แรงของสัญญาณโตไหม · EURUSD และ USDJPY เท่านั้น ไม่อ่านไฟล์ทอง
usage: r14_curve.py --selftest | time <fx.npz> | worlds <fx.npz> <null|hard|easy|split> <r ที่ฝัง> <จำนวนโลก> <seed> | test <fx.npz> <โฟลเดอร์ผล>
worlds = ราคาจริงที่สลับเครื่องหมายผลทั้งวันก่อนเรียน จึงไม่เห็นทิศจริง แล้วฝังกฎ · test = เปิดทิศจริงครั้งเดียว ต้องมีสถานะ FREEZE ในแผน
ปีแบ่งสามกลุ่มสลับกัน วัดหนึ่งกลุ่ม เรียนสองกลุ่ม เว้นหนึ่งสัปดาห์รอบปีที่วัด · สุ่มสัปดาห์เรียน 1/8 1/4 1/2 และทั้งหมด 8 4 2 1 ชุด
r = ผลรวม(ทำนาย × ผล) / ราก(ผลรวมทำนาย² × ผลรวมผล²) ไม่ลบค่าเฉลี่ย · ผลที่ใช้วัดเข้าช้า 1 นาที · ช่วง 95% จากสุ่มสัปดาห์ซ้ำ สองตลาดใช้สัปดาห์เดียวกัน"""
import hashlib, os, sys, time
import numpy as np
import r12_cells as N, in2_combo as C, in1_path as Q
NAMES, DRAWS, SEED, NEED, BOOT, CAP = ("EURUSD", "USDJPY"), {.125: 8, .25: 4, .5: 2, 1.: 1}, 20261228, .040, 2000, 2 ** .5
SIZE = {"เดิม": (15, 200), "ใหญ่": (63, 400)}; HERE = os.path.dirname(os.path.abspath(__file__)); PLAN = os.path.join(HERE, "r14_plan.md")


def prep(M):
    """→ ตัวแปร ผลที่เรียน ผลที่วัด (ช้า 1 นาที) หันตามทิศ 15 นาที หารความผันผวนแล้ว"""
    X, way, ok = N.shape(M); D = dict(X=X, week=(M["day"] + 3) // 7, day=M["day"], yr=M["yr"], y={}, z={}); keep = ok.copy()
    k = np.searchsorted(M["t"], M["dec"] + 1) - 1; fresh = M["t"][np.maximum(k, 0)] >= M["dec"]
    for h in N.HOLDS:
        s = way / (M["V"] * h ** .5); j = np.searchsorted(M["t"], M["dec"] + h) - 1; D["y"][h] = np.clip(M["r"][h] * s, -5, 5); D["z"][h] = np.where(fresh & np.isfinite(M["r"][h]), (M["c"][j] - M["c"][k]) * s, np.nan)
    keep &= np.isfinite(D["y"][15]) & np.isfinite(D["z"][15]); D["y"][60] = np.where(np.isfinite(D["z"][60]), D["y"][60], np.nan); i = np.flatnonzero(keep)
    return dict(X=X[i], way=way[i], week=D["week"][i], day=D["day"][i], yr=D["yr"][i], y={h: v[i] for h, v in D["y"].items()}, z={h: v[i] for h, v in D["z"].items()})


def load(fx):
    F = np.load(fx); Ms = []
    for s in NAMES:
        u, c = F[s + "_t"], F[s + "_p"]; yr = u // 1440; k = (yr >= np.datetime64("2012-01-01").astype("datetime64[D]").astype(int)) & (yr < np.datetime64("2021-01-01").astype("datetime64[D]").astype(int)); u, c = u[k], c[k]
        assert k.sum() > 2e6 and (np.diff(u) > 0).all(), s; Ms.append(prep(N.market(u, c, np.unique(u // 15 * 15) + 15)))
    return Ms


def split(D, f):
    """แถววัด และแถวเรียนที่ห่างปีที่วัดเกินหนึ่งสัปดาห์"""
    te = (D["yr"] - 2012) % 3 == f; w = np.unique(D["week"][te]); return te, ~te & ~np.isin(D["week"], np.concatenate([w - 1, w, w + 1]))


def fit(X, y, wt, size, least):
    import lightgbm as lgb; leaves, rounds = SIZE[size]; p = dict(C.LGB, num_leaves=leaves, min_data_in_leaf=max(20, int(round(least))))
    return lgb.train(p, lgb.Dataset(X, y, weight=wt, params=dict(max_bin=63, verbose=-1)), rounds)


def run(Ds, h, sizes, seed, pool=True):
    """→ {(โมเดล, แบบเรียน, ส่วน, ชุด): [คำทำนายของแต่ละตลาด]}, ใบเฉลี่ย"""
    out, leaf = {}, {}; rng = np.random.default_rng(seed); G = [np.isfinite(D["y"][h]) for D in Ds]
    for f in range(3):
        S = [split(D, f) for D in Ds]; W = np.unique(np.concatenate([D["week"][s[1]] for D, s in zip(Ds, S)]))
        for part, n in DRAWS.items():
            for d in range(n):
                use = W if part == 1 else rng.choice(W, int(round(part * len(W))), replace=False); I = [np.flatnonzero(s[1] & g & np.isin(D["week"], use)) for D, s, g in zip(Ds, S, G)]; full = [(s[1] & g).sum() for s, g in zip(S, G)]
                jobs = [("เดี่ยว", m, [m]) for m in range(len(Ds))] + ([("รวม", None, list(range(len(Ds))))] if pool and part >= .5 else [])
                for size in sizes:
                    for kind, m, src in jobs:
                        X = np.concatenate([Ds[a]["X"][I[a]] for a in src]); y = np.concatenate([Ds[a]["y"][h][I[a]] for a in src]).astype(np.float32); tot = len(y); wt = np.concatenate([np.full(len(I[a]), tot / len(src) / len(I[a])) for a in src]).astype(np.float32)
                        b = fit(X, y, wt, size, 1000 * tot / np.mean([full[a] for a in src])); leaf.setdefault((size, kind, part), []).append(b.num_trees() and np.mean([t["num_leaves"] for t in b.dump_model()["tree_info"][:20]]))
                        for a in ([m] if m is not None else src):
                            P = out.setdefault((size, kind, part, d), [np.full(len(D["yr"]), np.nan) for D in Ds]); te = S[a][0]; P[a][te] = b.predict(Ds[a]["X"][te], num_threads=1)
    return out, {k: float(np.mean(v)) for k, v in leaf.items()}


def sums(Ds, out, h):
    """→ {กุญแจ: (สัปดาห์ × ตลาด × 3)} ผลรวม ทำนาย×ผล, ทำนาย², ผล²"""
    lo = min(D["week"].min() for D in Ds); n = max(D["week"].max() for D in Ds) - lo + 1; R = {}
    for key, P in out.items():
        A = np.zeros((n, len(Ds), 3))
        for a, (D, p) in enumerate(zip(Ds, P)):
            z = D["z"][h]; g = np.isfinite(p) & np.isfinite(z); w = D["week"][g] - lo
            for c, v in enumerate((p[g] * z[g], p[g] ** 2, z[g] ** 2)): A[:, a, c] = np.bincount(w, v, n)
        R[key] = A
    return R


def rs(R, size, kind, part, W):
    """r เฉลี่ยสองตลาดและทุกชุดสุ่ม สำหรับน้ำหนักสัปดาห์ W (ครั้ง × สัปดาห์)"""
    v = []
    for k, A in R.items():
        if k[:3] == (size, kind, part): T = np.tensordot(W, A, 1); v.append((T[..., 0] / np.sqrt(np.maximum(T[..., 1] * T[..., 2], 1e-30))).mean(1))
    return np.mean(v, 0)


def top(r, half):
    """ขอบที่ข้อมูล 8 เท่า: โตต่อหนึ่งเท่าตัวไม่เกินที่เพิ่งเห็น และไม่เกินราก 2"""
    r = np.maximum(r, 0); q = np.where(half > 0, r / np.where(half > 0, half, 1), CAP); return r * np.minimum(q, CAP) ** 3


def stats(R, seed=SEED):
    n = len(next(iter(R.values()))); live = np.flatnonzero(next(iter(R.values()))[..., 2].sum(1) > 0); g = np.random.default_rng(seed); W = np.zeros((BOOT + 1, n)); W[0] = 1
    for b in range(1, BOOT + 1): W[b] = np.bincount(g.choice(live, len(live)), minlength=n)
    S = {}; q = lambda v: (float(v[0]), *map(float, np.quantile(v[1:], (.025, .975))))
    for size in dict.fromkeys(k[0] for k in R):
        one, half = rs(R, size, "เดี่ยว", 1., W), rs(R, size, "เดี่ยว", .5, W); S[size] = dict(r={p: q(rs(R, size, "เดี่ยว", p, W)) for p in DRAWS}, b=q(one - half), far=q(one + 3 * (one - half)), top=q(top(one, half)))
        if any(k[1] == "รวม" for k in R): S[size]["pool"] = q(rs(R, size, "รวม", 1., W)); S[size]["gain"] = q(rs(R, size, "รวม", 1., W) - one); S[size]["same"] = q(rs(R, size, "รวม", .5, W) - one)
    return S


def decide(S):
    """ตารางตัดสินของแผน §4"""
    if all(s["top"][2] < NEED for s in S.values()): return "ปิด"
    s = S["เดิม"]
    if s["far"][0] >= NEED and s["b"][1] > 0: return "โตพอ แต่กฎต่างกันตามตลาด" if s["gain"][2] <= 0 else "โตพอ"
    return "ยังบอกไม่ได้"


def show(S):
    f = lambda v: f"{v[0]:+.4f} [{v[1]:+.4f}, {v[2]:+.4f}]"
    return " · ".join(f"{z}: r " + "/".join(f"{s['r'][p][0]:+.4f}" for p in DRAWS) + f" b {f(s['b'])} r+3b {s['far'][0]:+.4f} ขอบบน {s['top'][2]:.4f} รวม−เดี่ยว {f(s['gain'])}" for z, s in S.items())


# ---------- โลกที่ไม่เห็นทิศจริง ----------
def rule(X, kind, g):
    """กฎที่ฝัง: easy = ตัวแปรเดียว · hard = กล่องสุ่ม 400 กล่อง กล่องละสามตัวแปร ต้องใช้ข้อมูลมากจึงเรียนได้"""
    if kind == "easy": x = X[:, 4]; return np.where(x > np.nanmedian(x), 1., -1.)
    U = np.stack([np.where(np.isfinite(x), np.searchsorted(np.sort(x[np.isfinite(x)][::7]), x) / max(1, np.isfinite(x).sum() / 7), .5) for x in X.T], 1).astype(np.float32); s = np.zeros(len(X))
    for _ in range(400): c = g.choice(X.shape[1], 3, replace=False); a = g.random(3) * .5; s += g.choice((-1, 1)) * ((U[:, c] >= a) & (U[:, c] < a + .5)).all(1)
    return (s - s.mean()) / s.std()


def world(Ds, kind, size, seed):
    g = np.random.default_rng(seed); lo = min(D["day"].min() for D in Ds); f = g.integers(0, 2, max(D["day"].max() for D in Ds) - lo + 1) * 2 - 1; out = []; base = int(g.integers(1 << 30))
    for a, D in enumerate(Ds):
        s = f[D["day"] - lo]; E = dict(D); add = {h: 0. for h in N.HOLDS}
        if kind != "null": v = rule(D["X"], "easy" if kind == "easy" else "hard", np.random.default_rng(base + (a if kind == "split" else 0))); add = {h: size * np.nanstd(D["z"][h]) * v for h in N.HOLDS}
        E["y"] = {h: D["y"][h] * s + add[h] for h in N.HOLDS}; E["z"] = {h: D["z"][h] * s + add[h] for h in N.HOLDS}; out.append(E)
    return out


def worlds(fx, kind, size, n, seed):
    # ต้นไม้ใหญ่รันเฉพาะโลก hard ที่ต้นไม้เดิมปิด: "โตพอ" ดูต้นไม้เดิมอย่างเดียว และ "ปิด" ต้องปิดทั้งคู่ คำตอบจึงเท่ากับรันครบ · โลกอื่นรายงานว่า "ต้นไม้เดิมปิด"
    Ds = load(fx); got = {}; print(f"worlds {kind} ฝัง {size} · seed {seed} · code {sha()}", flush=True)
    for k in range(n):
        t0 = time.time(); E = world(Ds, kind, size, [seed, k]); S = stats(sums(E, run(E, 15, ["เดิม"], [seed, k, 1])[0], 15)); v = decide(S)
        if v == "ปิด" and kind == "hard": S.update(stats(sums(E, run(E, 15, ["ใหญ่"], [seed, k, 1])[0], 15))); v = decide(S)
        elif v == "ปิด": v = "ต้นไม้เดิมปิด"
        got[v] = got.get(v, 0) + 1; print(f"โลก {k} {kind} {size}: {v} · {show(S)} · {time.time() - t0:.0f} วินาที", flush=True)
    print(f"สรุป {kind} {size}: " + " · ".join(f"{a} {b}/{n}" for a, b in got.items()))


def sha(): return hashlib.sha256(b"".join(open(p, "rb").read().replace(b"\r\n", b"\n") for p in (os.path.join(HERE, "r14_curve.py"), os.path.join(HERE, "r12_cells.py"), C.__file__, Q.__file__))).hexdigest()


def test(fx, folder):
    if not any(x.startswith("**สถานะ:** FREEZE") for x in open(PLAN, encoding="utf-8")): sys.exit("STOP: แผนยังไม่ FREEZE")
    os.makedirs(folder); Ds = load(fx); print(f"[SIM ค่าเงิน 2012–2020] test · code {sha()} · fx {hashlib.sha256(open(fx, 'rb').read()).hexdigest()} · แถว {[len(D['yr']) for D in Ds]}", flush=True)
    out, leaf = run(Ds, 15, list(SIZE), SEED); R = sums(Ds, out, 15); np.savez(os.path.join(folder, "curve15.npz"), **{"|".join(map(str, k)): v for k, v in R.items()}); S = stats(R); print(f"ผลขั้น A: {decide(S)}\n{show(S)}", flush=True)
    for z, s in S.items():
        for p, v in s["r"].items(): print(f"{z} เดี่ยว ข้อมูล {p}: r {v[0]:+.4f} [{v[1]:+.4f}, {v[2]:+.4f}] · ใบ {leaf[(z, 'เดี่ยว', p)]:.0f}")
        print(f"{z} รวมสองตลาด ทั้งหมด: r {s['pool'][0]:+.4f} [{s['pool'][1]:+.4f}, {s['pool'][2]:+.4f}] · แถวเท่ากันแต่สองตลาด ลบ ตลาดเดียว {s['same'][0]:+.4f} [{s['same'][1]:+.4f}, {s['same'][2]:+.4f}]")
    W = np.ones((1, len(next(iter(R.values())))))
    for a, s in enumerate(NAMES): print(f"{s}: " + " · ".join(f"{z} {p}: {rs({k: v[:, a:a + 1] for k, v in R.items()}, z, 'เดี่ยว', p, W)[0]:+.4f}" for z in SIZE for p in DRAWS))
    for z in SIZE:
        for q in (.05, .01):
            g = []
            for D, p in zip(Ds, out[(z, "เดี่ยว", 1., 0)]):
                v = []
                for f in range(3): te = np.flatnonzero((D["yr"] - 2012) % 3 == f); i = te[np.abs(p[te]) >= np.quantile(np.abs(p[te]), 1 - q)]; v.append(np.sign(p[i]) * D["z"][15][i])
                v = np.concatenate(v); g.append(v.mean() / v.std())
            print(f"{z} กลุ่มแรงสุด {q:.0%}: g {np.mean(g):+.4f} · คาดจาก r ถ้าแจกแจงปกติ {S[z]['r'][1.][0] * {.05: 2.34, .01: 2.89}[q]:+.4f}")
    R = sums(Ds, run(Ds, 60, ["เดิม"], SEED)[0], 60); np.savez(os.path.join(folder, "curve60.npz"), **{"|".join(map(str, k)): v for k, v in R.items()}); print("ถือ 60 รายงานคู่ ไม่ใช้ตัดสิน: " + show(stats(R)))


def toy(n=260, seed=1, amp=.0):
    g = np.random.default_rng(seed); Ds = []
    for _ in range(2):
        day = np.repeat(np.arange(15340, 15340 + n * 12), 12); X = g.normal(size=(len(day), 15)).astype(np.float32); y = g.normal(size=len(day)) + amp * np.sign(X[:, 4]); yr = day.astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970; Ds.append(dict(X=X, way=np.ones(len(day)), week=(day + 3) // 7, day=day, yr=yr, y={15: y, 60: y}, z={15: y, 60: y}))
    return Ds


def selftest():
    bad = []; T = lambda n, c: (print(("PASS " if c else "FAIL ") + n, flush=True), c or bad.append(n))
    Ds = toy(amp=.1); te, tr = split(Ds[0], 1); w = Ds[0]["week"]; T("ชุดเรียนห่างชุดวัดเกินหนึ่งสัปดาห์", min(np.abs(np.unique(w[tr])[:, None] - np.unique(w[te])[None]).min(), 9) >= 2 and not (te & tr).any())
    old = dict(SIZE); SIZE.update({"เดิม": (7, 60), "ใหญ่": (15, 30)}); out, leaf = run(Ds, 15, list(SIZE), 3); S = stats(sums(Ds, out, 15)); T(f"ฝัง 0.1 ได้ r {S['เดิม']['r'][1.][0]:.3f}", .06 < S["เดิม"]["r"][1.][0] < .12); T("ทุกแถวที่วัดมีคำทำนายครั้งเดียว", all(np.isfinite(p).all() for P in out.values() for p in P))
    Z = toy(amp=0., seed=5); S0 = stats(sums(Z, run(Z, 15, ["เดิม"], 3)[0], 15)); T(f"ไม่ฝัง ช่วง r รวมศูนย์ {S0['เดิม']['r'][1.]}", S0["เดิม"]["r"][1.][1] < 0 < S0["เดิม"]["r"][1.][2]); SIZE.update(old)
    p, z = np.full(1000, .5), np.r_[np.ones(600), -np.ones(400)]; D = [dict(week=np.arange(1000) // 50, z={15: z})]; R = sums(D, {("เดิม", "เดี่ยว", 1., 0): [p]}, 15); T("r ไม่ลบค่าเฉลี่ย", abs(rs(R, "เดิม", "เดี่ยว", 1., np.ones((1, 20)))[0] - .2) < 1e-9)
    T("ขอบ 8 เท่า", np.allclose(top(np.array([.015, .02, .03, -.01, .01]), np.array([.0107, .02, .025, .01, -.01])), [.0413, .02, .0518, 0, .0283], atol=1e-4))
    mk = lambda t, far, b, gain: dict(top=(0, 0, t), far=(far, 0, 0), b=(0, b, 0), gain=(0, 0, gain)); A = mk(.03, .02, -.1, .1)
    T("ตารางตัดสิน", [decide(dict(เดิม=a, ใหญ่=b)) for a, b in ((A, A), (A, mk(.05, 0, 0, 0)), (mk(.06, .045, .001, .1), A), (mk(.06, .045, .001, -.001), A), (mk(.06, .045, -.001, .1), A))] == ["ปิด", "ยังบอกไม่ได้", "โตพอ", "โตพอ แต่กฎต่างกันตามตลาด", "ยังบอกไม่ได้"])
    t = np.arange(15340 * 1440, 15346 * 1440); c = np.cumsum(np.random.default_rng(2).normal(0, 1e-4, len(t))); M = N.market(t, c, np.unique(t // 15 * 15) + 15); P = prep(M); d = 15343 * 1440 + 600; i = np.flatnonzero(P["day"] == 15343); X, way, ok = N.shape(M); a = np.flatnonzero(M["dec"] == d)[0]; b = i[np.searchsorted(M["dec"][np.isin(M["day"], [15343]) & ok & np.isfinite(M["r"][15])], d)]
    want = (c[np.flatnonzero(t == d + 14)[0]] - c[np.flatnonzero(t == d)[0]]) * way[a] / (M["V"][a] * 15 ** .5); T("ผลที่วัดเริ่มหลังตัดสินใจ 1 นาที", abs(P["z"][15][b] - want) < 1e-9)
    f = world(Ds, "null", 0, 1); T("โลกสุ่มกลับเครื่องหมายทั้งวันพร้อมกันสองตลาด", all(len(np.unique((e["y"][15] / D["y"][15])[D["day"] == q].round(6))) == 1 for e, D in zip(f, Ds) for q in np.unique(D["day"])[:40]) and np.allclose((f[0]["y"][15] / Ds[0]["y"][15])[::12], (f[1]["y"][15] / Ds[1]["y"][15])[::12]))
    print("SELFTEST", "FAIL " + str(bad) if bad else "PASS"); return bool(bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]: sys.exit(selftest())
    elif len(a) == 2 and a[0] == "time":
        Ds = load(a[1]); E = world(Ds, "null", 0, 0); print([len(D["yr"]) for D in Ds]); t0 = time.time()
        for z in SIZE: run(E, 15, [z], 0); print(z, f"{time.time() - t0:.0f} วินาที", flush=True); t0 = time.time()
    elif len(a) == 6 and a[0] == "worlds" and a[2] in ("null", "hard", "easy", "split"): worlds(a[1], a[2], float(a[3]), int(a[4]), int(a[5]))
    elif len(a) == 3 and a[0] == "test": test(a[1], a[2])
    else: sys.exit(__doc__)
