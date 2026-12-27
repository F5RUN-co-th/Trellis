#!/usr/bin/env python3
"""r14_recheck — คำนวณผลขั้น A ซ้ำแบบแยก จากคำทำนายรายแถว (rows15.npz) โดยไม่ใช้ฟังก์ชันของ r14_curve.py หรือ r14_gate.py
usage: r14_recheck.py --selftest | <gate.json> <โฟลเดอร์ผลจริง>
ต่างจากตัวหลัก: คิดจากรายแถว ไม่ใช่ผลรวมรายสัปดาห์ · หาเส้นการเรียนรู้ด้วยการแก้ทีละค่า k แล้วซอยละเอียด · สุ่มสัปดาห์ด้วย seed อื่น"""
import json, os, sys
import numpy as np

PAIR, PARTS, LINE = ("EURUSD", "USDJPY"), ((.125, 8), (.25, 4), (.5, 2), (1., 1)), .040


def fit8(r):
    """เส้น r(m) = c² / ราก(c² + k/m) กับสี่จุด → ค่าที่ m = 8 · ค้นหยาบแล้วซอยรอบจุดที่ดีที่สุดห้ารอบ"""
    m = np.array([p for p, _ in PARTS]); lc, hc, lk, hk = .001, .15, -7., -1.
    for _ in range(6):
        c, k = np.meshgrid(np.linspace(lc, hc, 41), np.linspace(lk, hk, 41)); g = c[..., None] ** 2 / np.sqrt(c[..., None] ** 2 + 10 ** k[..., None] / m); e = ((g - r) ** 2).sum(-1); i = np.unravel_index(e.argmin(), e.shape); a, b = c[i], k[i]; dc, dk = (hc - lc) / 10, (hk - lk) / 10; lc, hc, lk, hk = max(.001, a - dc), min(.15, a + dc), max(-7., b - dk), min(-1., b + dk)
    return a * a / (a * a + 10 ** b / 8) ** .5


def corr(p, z, w): return (w * p * z).sum() / ((w * p * p).sum() * (w * z * z).sum()) ** .5


def measure(N, size, cnt):
    """cnt = จำนวนครั้งที่แต่ละสัปดาห์ถูกสุ่ม → r สี่จุด, r รวมสองตลาด"""
    W = {n: cnt[N[n + "|week"]].astype(float) for n in PAIR}
    f = lambda kind, p, d: np.mean([corr(N[f"{size}|{kind}|{p}|{d}|{n}"], N[n + "|z"], W[n]) for n in PAIR])
    return np.array([np.mean([f("เดี่ยว", p, d) for d in range(k)]) for p, k in PARTS]), f("รวม", 1., 0)


def answer(N, G, reps=300, seed=77):
    N = {k: np.asarray(N[k]) for k in (N.files if hasattr(N, "files") else N)}; lo = min(N[n + "|week"].min() for n in PAIR)
    for n in PAIR: N[n + "|week"] = N[n + "|week"] - lo
    top = max(N[n + "|week"].max() for n in PAIR) + 1; have = np.unique(np.concatenate([N[n + "|week"] for n in PAIR])); g = np.random.default_rng(seed); C = [np.ones(top, int)] + [np.bincount(g.choice(have, len(have)), minlength=top) for _ in range(reps)]; R = {}
    for size in ("เดิม", "ใหญ่"):
        V = [measure(N, size, c) for c in C]; far = np.array([fit8(r) for r, _ in V]); b = np.array([r[3] - r[2] for r, _ in V]); gain = np.array([q - r[3] for r, q in V]); R[size] = dict(r=V[0][0], far=(far[0], *np.quantile(far[1:], (.025, .975))), b=(b[0], *np.quantile(b[1:], (.025, .975))), gain=(gain[0], *np.quantile(gain[1:], (.025, .975))))
    near = min(G["b"], key=lambda n: abs(G["b"][n][0] - R["เดิม"]["r"][3])); kb = G["b"][near][1]; kb = kb if kb > 1.25 else 1.; hi = {s: v["far"][0] + (v["far"][2] - v["far"][0]) * G["k"] for s, v in R.items()}; o = R["เดิม"]
    if hi["เดิม"] < LINE and hi["ใหญ่"] < LINE: out = "ปิด"
    elif o["far"][0] >= LINE and o["b"][0] - (o["b"][0] - o["b"][1]) * kb > 0: out = "โตพอ แต่กฎต่างกันตามตลาด" if o["gain"][2] <= 0 else "โตพอ"
    else: out = "ยังบอกไม่ได้"
    return out, R, hi, near, kb


def show(out, R, hi, near, kb):
    for s, v in R.items(): print(f"{s}: r " + "/".join(f"{x:+.4f}" for x in v["r"]) + " · " + " · ".join(f"{n} {v[k][0]:+.4f} [{v[k][1]:+.4f}, {v[k][2]:+.4f}]" for n, k in (("b", "b"), ("ข้อมูล 8 เท่า", "far"), ("รวม−เดี่ยว", "gain"))) + f" · ขอบบนหลังคูณ {hi[s]:.4f}")
    print(f"ตัวคูณ b {kb:.3f} จากแบบ {near}\nคำตอบขั้น A (คำนวณซ้ำ): {out}")


def selftest():
    import r14_curve as M, r14_gate as Q
    bad = []; T = lambda n, c: (print(("PASS " if c else "FAIL ") + n, flush=True), c or bad.append(n)); g = np.random.default_rng(4); r = np.array([.0138, .018, .0224, .0266]); T(f"เส้นการเรียนรู้ตรงกับตัวหลัก {fit8(r):.4f}", abs(fit8(r) - M.curve(r[:, None])[0]) < 6e-4)
    for amp, k in ((.0, 1.), (.02, 1.), (.09, 1.)):
        Ds = M.toy(amp=amp, seed=9); key = [(z, a, p, d) for z in M.SIZE for a, p, n in [("เดี่ยว", p, n) for p, n in PARTS] + [("รวม", .5, 2), ("รวม", 1., 1)] for d in range(n)]
        out = {t: [np.sign(D["X"][:, 4]) * amp + g.normal(size=len(D["yr"])) * .15 / t[2] ** .5 for D in Ds] for t in key}; N = {f"{n}|{a}": D[a] for n, D in zip(PAIR, Ds) for a in ("week",)}; N.update({f"{n}|z": D["z"][15] for n, D in zip(PAIR, Ds)}); N.update({"|".join(map(str, t)) + f"|{n}": p for t, P in out.items() for n, p in zip(PAIR, P)})
        G = dict(k=k, b={"x": [.03, 1.1]}); mine, R, hi, _, _ = answer(N, G, 60); S = M.stats(M.sums(Ds, out, 15)); ref = Q.final(S, G); d = max(abs(R[z]["r"][i] - S[z]["r"][p][0]) for z in M.SIZE for i, (p, _) in enumerate(PARTS))
        T(f"แรง {amp}: r ตรงกัน (ต่างสูงสุด {d:.1e}) · คำตอบ {mine} / {ref[1]}", d < 1e-9 and mine == ref[1])
    print("SELFTEST", "FAIL " + str(bad) if bad else "PASS"); return bool(bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]: sys.exit(selftest())
    elif len(a) == 2: show(*answer(np.load(os.path.join(a[1], "rows15.npz")), json.load(open(a[0], encoding="utf-8"))))
    else: sys.exit(__doc__)
