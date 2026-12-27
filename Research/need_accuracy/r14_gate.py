#!/usr/bin/env python3
"""r14_gate — ด่านซ้อมของ r14 แบบให้คะแนนเทียบเฉลยของโลกนั้นเอง (ฑ6.188) · อ่านเฉพาะไฟล์ผลซ้อม ไม่มีทิศจริง
usage: r14_gate.py --selftest | --power | score <โฟลเดอร์ผลซ้อม> <gate.json ที่จะเขียน> | verdict <gate.json> <โฟลเดอร์ผลจริง>
verdict = คำตอบขั้น A ที่เดียว: อ่าน curve15.npz ที่ r14_curve.py test บันทึก คูณครึ่งช่วงของ r8 และ b ตาม gate.json แล้วเรียก decide() เดิม
z = (ค่าทาย − เฉลย) ÷ (ความกว้างช่วง 95% ÷ 3.92) · ขอบบนของ rms(z) = rms × √(n ÷ ไคสแควร์ที่ 5%)
ขอบบนไม่เกิน 1.25 = ใช้ช่วงเดิม · เกิน 1.25 ถึง 2 = คูณครึ่งช่วงของค่าทายด้วยขอบบนนั้น ทั้งในด่านและตอนอ่านผลจริง · เกิน 2 = ไม่ผ่าน"""
import hashlib, json, os, re, sys
import numpy as np

NEED, FAR, KEEP, STOP = .040, .036, 1.25, 2.
CODE = "ab11c0a3f71fe5e3894563f13b251e26cf5b68c10136394a9fc50eeac323e547"
OLD = {"h_hard05a": ("hard", .05, 9500, 12), "h_hard05b": ("hard", .05, 9600, 12), "h_hard04": ("hard", .04, 9200, 8), "h_split2": ("split", .06, 9400, 3)}
NEW = {"h_hard06b": ("hard", .06, 9700, 12), "h_hard06c": ("hard", .06, 9800, 12), "h_hard06d": ("hard", .06, 9900, 12)}
FLAT = {"h_easy": ("easy", .035, 8000, 12), "h_null1": ("null", 0., 8100, 3), "h_null2": ("null", 0., 9300, 3)}      # เฉลยเท่ากันทุกโลก ใช้ด่านเดิม


def chi5(n): return n * (1 - 2 / (9 * n) - 1.6449 * (2 / (9 * n)) ** .5) ** 3


def judge(far, lo, hi, true, new):
    """→ {ชื่อข้อ: (ค่า, ผ่านไหม)}, ตัวคูณครึ่งช่วง"""
    z = (far - true) / ((hi - lo) / 3.92); n = len(z); up = float(np.sqrt((z * z).mean() * n / chi5(n))); k = 1. if up <= KEEP else up; top = far + (hi - far) * k
    a, b = float(z[~new].mean()), float(z[new].mean()); miss, shut, yes = int((true > top).sum()), int(((top < NEED) & (true >= NEED)).sum()), int(((far >= NEED) & (true < FAR)).sum())
    return {"ขอบบนอัตราคลาดไม่เกิน 2": (up, up <= STOP), "เอียง 35 โลกเดิมไม่เกิน 0.5": (a, abs(a) <= .5), "เอียง hard 0.06 ไม่เกิน 0.5": (b, abs(b) <= .5), "เฉลยเหนือขอบบนไม่เกิน 4": (miss, miss <= 4), "ปิดผิดไม่เกิน 1": (shut, shut <= 1), "โตพอผิดไม่เกิน 1": (yes, yes <= 1)}, k


def widen(S, k, kb):
    f = lambda v, m: (v[0], v[0] - (v[0] - v[1]) * m, v[0] + (v[2] - v[0]) * m)
    return {z: dict(s, far=f(s["far"], k), b=f(s["b"], kb)) for z, s in S.items()}


def spread(J):
    """→ (r เฉลี่ยของแบบ, ส่วนเบี่ยงเบนของ b ข้ามโลก ÷ ในโลก)"""
    b = np.array([j["b"] for j in J]); return float(np.mean([j["r"][0] for j in J])), float(b[:, 0].std(ddof=1) / ((b[:, 2] - b[:, 1]) / 3.92).mean())


def pick(table, r):
    """ตัวคูณ b จากแบบที่ r ข้อมูลทั้งหมดใกล้ผลจริงที่สุด · อัตราไม่เกิน 1.25 = 1"""
    n, (_, q) = min(table.items(), key=lambda t: abs(t[1][0] - r)); return n, (1. if q <= KEEP else q)


def final(S, G):
    import r14_curve as R
    n, kb = pick(G["b"], S["เดิม"]["r"][1.][0]); W = widen(S, G["k"], kb); return R.decide(S), R.decide(W), W, n, kb


def verdict(js, folder):
    import r14_curve as R
    h = hashlib.sha256(open(js, "rb").read()).hexdigest(); own = hashlib.sha256(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")).hexdigest(); G = json.load(open(js, encoding="utf-8")); line = [x for x in open(R.PLAN, encoding="utf-8") if x.startswith("**สถานะ:** FREEZE")]
    if R.sha() != CODE or not G["pass"] or not (line and h in line[0] and own in line[0]): sys.exit("STOP: ด่านไม่ผ่าน หรือ gate.json / code ไม่ตรงกับบรรทัด FREEZE")
    N = np.load(os.path.join(folder, "curve15.npz")); S = R.stats({(a, b, float(c), int(d)): N[k] for k in N.files for a, b, c, d in [k.split("|")]}); raw, out, W, n, kb = final(S, G)
    print(f"ตัวคูณ r8 {G['k']:.3f} · ตัวคูณ b {kb:.3f} จากแบบ {n}\nก่อนคูณ (ไม่ใช้ตัดสิน): {raw} · {R.show(S)}\nคำตอบขั้น A: {out}\n{R.show(W)}")


def selftest():
    import tempfile, r14_curve as R
    bad = []; T = lambda n, c: (print(("PASS " if c else "FAIL ") + n), c or bad.append(n)); mk = lambda f, b: dict(far=f, b=b, r={p: (.027, .024, .030) for p in R.DRAWS}, gain=(.002, 0, .004)); tab = {"easy": (.027, 1.1), "hard": (.034, 1.6)}
    S = {z: mk((.033, .028, .038), (.004, .001, .007)) for z in R.SIZE}; a = final(S, dict(k=1., b=tab)); b = final(S, dict(k=1.5, b=tab)); T("คูณแล้วคำตอบเปลี่ยนจากปิดเป็นยังบอกไม่ได้", (a[0], a[1], b[0], b[1]) == ("ปิด", "ปิด", "ปิด", "ยังบอกไม่ได้"))
    S = {z: mk((.045, .040, .050), (.004, .001, .007)) for z in R.SIZE}; T("ตัวคูณ b ทำให้โตพอเป็นยังบอกไม่ได้", [final(S, dict(k=1., b={"x": (.03, q)}))[1] for q in (1.2, 1.6)] == ["โตพอ", "ยังบอกไม่ได้"]); T("เลือกแบบที่ r ใกล้ที่สุด", pick(tab, .028) == ("easy", 1.) and pick(tab, .033) == ("hard", 1.6))
    g = np.random.default_rng(1); Q = {(z, k, p, d): np.abs(g.normal(size=(60, 2, 3))) for z in R.SIZE for k, p, d in [("เดี่ยว", p, d) for p, n in R.DRAWS.items() for d in range(n)] + [("รวม", .5, 0), ("รวม", .5, 1), ("รวม", 1., 0)]}
    with tempfile.TemporaryDirectory() as t:
        np.savez(os.path.join(t, "c.npz"), **{"|".join(map(str, k)): v for k, v in Q.items()}); N = np.load(os.path.join(t, "c.npz")); B = {(a, b, float(c), int(d)): N[k] for k in N.files for a, b, c, d in [k.split("|")]}; T("อ่านไฟล์กลับได้ผลเดิม", R.stats(B) == R.stats(Q)); N.close()
    new = np.r_[np.zeros(35, bool), np.ones(36, bool)]; t = np.full(71, .03); e = np.tile([.0025, -.0025], 36)[:71]; r, k = judge(t + e, t + e - .0049, t + e + .0049, t, new); T(f"เครื่องมือตรง ผ่านและคูณ {k:.2f}", all(v[1] for v in r.values()) and k == 1); r, _ = judge(t - .002, t - .0069, t + .0029, t, new); T("เครื่องมือเอียง ไม่ผ่าน", not r["เอียง hard 0.06 ไม่เกิน 0.5"][1]); T("ไคสแควร์", abs(chi5(71) - 52.6) < .01)
    print("SELFTEST", "FAIL " + str(bad) if bad else "PASS"); return bool(bad)


def power(reps=10000, w=.0025):
    g = np.random.default_rng(1); new = np.r_[np.zeros(35, bool), np.ones(36, bool)]; print("ผ่านครบ · ผ่านโดยไม่ต้องคูณช่วง · ตัวคูณกลาง · ปิดผิดที่เฉลย 0.040 พอดีหลังคูณ")
    for name, s0, s1, bias in (("ดี", 1, 1, 0), ("ช่วงแคบ 1.25", 1.25, 1.25, 0), ("ช่วงแคบ 1.5", 1.5, 1.5, 0), ("เสียเฉพาะ hard 0.06 แคบ 1.5", 1, 1.5, 0), ("ทายต่ำไป 0.0015", 1, 1, -.0015), ("ทายต่ำไป 0.003", 1, 1, -.003), ("ทายสูงไป 0.003", 1, 1, .003)):
        ok, same, K = 0, 0, []
        for _ in range(reps):
            t = np.r_[g.normal(.034, .0032, 24), g.normal(.027, .003, 8), g.normal(.042, .0014, 3), g.normal(.0421, .0025, 36)]; f = t + bias + g.normal(size=71) * w * np.where(new, s1, s0); r, k = judge(f, f - 1.96 * w, f + 1.96 * w, t, new); p = all(v[1] for v in r.values()); ok += p; same += p and k == 1; K += [k] if p else []
        from statistics import NormalDist
        print(f"{name}: {ok / reps:.0%} · {same / reps:.0%} · " + (f"{np.median(K):.2f} · {NormalDist().cdf((-1.96 * w * np.median(K) - bias) / (w * s1)):.1%}" if K else "–"))
    import r14_curve as R
    for name, m, s, n in (("hard 0.04 แปดโลก", .029, .0030, 8), ("hard 0.04 แปดโลก", .029, .0039, 8), ("hard 0.05 24 โลก", .0345, .0030, 24)): print(f"ด่านเดิม {name} ค่าทายกระจาย {s}: เครื่องมือดีผ่าน {np.mean([R.tail(g.normal(m, s, n), NEED)[1] <= .05 for _ in range(1000)]):.0%}")
    print("71 โลก rms ที่ยังไม่ต้องคูณ ไม่เกิน %.3f" % (KEEP * (chi5(71) / 71) ** .5))


def read(folder, plan):
    out = {}
    for f, (kind, size, seed, n) in plan.items():
        b = open(os.path.join(folder, f + ".out"), "rb").read(); x = b.decode(); h = re.search(r"^worlds (\S+) ฝัง (\S+) · seed (\d+) · code (\w+)", x); J = [json.loads(v[2:]) for v in x.splitlines() if v.startswith("J ")]
        assert h and (h[1], float(h[2]), int(h[3]), h[4], len(J)) == (kind, size, seed, CODE, n) and "\nสรุป" in x, f"{f} ไม่ตรงรายการหรือยังไม่ครบ"; print(f, n, "โลก sha256", hashlib.sha256(b).hexdigest()); out[f] = J
    return out


def score(folder, js):
    import r14_curve as R
    assert R.sha() == CODE, "r14_curve.py ไม่ใช่ code ที่ซ้อม"
    A, B, F = read(folder, OLD), read(folder, NEW), read(folder, FLAT); J = [j for v in (*A.values(), *B.values()) for j in v]; new = np.r_[np.zeros(35, bool), np.ones(36, bool)]; assert len(J) == 71
    f = np.array([j["far"] for j in J]); r, k = judge(f[:, 0], f[:, 1], f[:, 2], np.array([j["r8"] for j in J]), new); good = True
    for kind in ("easy", "null"):
        v = [j for w in F.values() for j in w if j["kind"] == kind]; u = min((R.tail([j["far"][0] for j in v], NEED), R.tail([j["b"][1] for j in v], 0)), key=lambda t: t[1]); r[f"{kind} โตพอผิด ขอบบนไม่เกิน 5%"] = (u[1], u[1] <= .05)
    for name, (v, p) in r.items(): good &= bool(p); print(("PASS " if p else "FAIL ") + name + f": {v:.3f}")
    for size in (.04, .05, .06):
        g = np.array([j["far"] for j in J if (j["kind"], j["size"]) == ("hard", size)]); print(f"ด่านเดิม hard {size} รายงานคู่ ไม่ใช้ตัดสิน: โตพอ ขอบบน {R.tail(g[:, 0], NEED)[1]:.1%} · ปิด ขอบบน {R.tail(g[:, 2], NEED, False)[1]:.1%}")
    t = np.array([j["r8"] for j in J]); z = (f[:, 0] - t) / ((f[:, 2] - f[:, 1]) / 3.92); c = (t >= .0395) & (t <= .043); print(f"รายงานคู่: โลกที่เฉลยถึง 0.040 {int((t >= NEED).sum())} · ค่าเฉลี่ย z เมื่อเฉลย 0.0395–0.043 {z[c].mean():+.2f} ({int(c.sum())} โลก)")
    types = {}
    for v in (A, B, F):
        for w in v.values(): types.setdefault(f"{w[0]['kind']} {w[0]['size']}", []).extend(w)
    tab = {n: spread(w) for n, w in types.items()}; print("ตัวคูณ b ของแต่ละแบบ (r เฉลี่ย, อัตรา): " + " · ".join(f"{n} {a:.4f}, {q:.2f}" for n, (a, q) in tab.items()))
    with open(js, "x", encoding="utf-8", newline="\n") as h: json.dump({"pass": good, "k": k, "b": tab}, h, ensure_ascii=False)
    print(f"ตัวคูณครึ่งช่วงของค่าทายที่ข้อมูล 8 เท่า: {k:.3f} · gate.json sha256 {hashlib.sha256(open(js, 'rb').read()).hexdigest()}\nGATE", "PASS" if good else "FAIL"); return not good


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--power"]: power()
    elif a == ["--selftest"]: sys.exit(selftest())
    elif len(a) == 3 and a[0] == "score": sys.exit(score(a[1], a[2]))
    elif len(a) == 3 and a[0] == "verdict": verdict(a[1], a[2])
    else: sys.exit(__doc__)
