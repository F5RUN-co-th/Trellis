#!/usr/bin/env python3
"""r14_gate — ด่านซ้อมของ r14 แบบให้คะแนนเทียบเฉลยของโลกนั้นเอง (ฑ6.188) · อ่านเฉพาะไฟล์ผลซ้อม ไม่มีทิศจริง
usage: r14_gate.py --power | score <โฟลเดอร์ผลซ้อม>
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


def score(folder):
    import r14_curve as R
    assert R.sha() == CODE, "r14_curve.py ไม่ใช่ code ที่ซ้อม"
    A, B, F = read(folder, OLD), read(folder, NEW), read(folder, FLAT); J = [j for v in (*A.values(), *B.values()) for j in v]; new = np.r_[np.zeros(35, bool), np.ones(36, bool)]; assert len(J) == 71
    f = np.array([j["far"] for j in J]); r, k = judge(f[:, 0], f[:, 1], f[:, 2], np.array([j["r8"] for j in J]), new); good = True
    for kind in ("easy", "null"):
        v = [j for w in F.values() for j in w if j["kind"] == kind]; u = min((R.tail([j["far"][0] for j in v], NEED), R.tail([j["b"][1] for j in v], 0)), key=lambda t: t[1]); r[f"{kind} โตพอผิด ขอบบนไม่เกิน 5%"] = (u[1], u[1] <= .05)
    for name, (v, p) in r.items(): good &= bool(p); print(("PASS " if p else "FAIL ") + name + f": {v:.3f}")
    for size in (.04, .05, .06):
        g = np.array([j["far"] for j in J if (j["kind"], j["size"]) == ("hard", size)]); print(f"ด่านเดิม hard {size} รายงานคู่ ไม่ใช้ตัดสิน: โตพอ ขอบบน {R.tail(g[:, 0], NEED)[1]:.1%} · ปิด ขอบบน {R.tail(g[:, 2], NEED, False)[1]:.1%}")
    print(f"ตัวคูณครึ่งช่วงของค่าทายที่ข้อมูล 8 เท่า: {k:.3f}\nGATE", "PASS" if good else "FAIL"); return not good


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--power"]: power()
    elif len(a) == 2 and a[0] == "score": sys.exit(score(a[1]))
    else: sys.exit(__doc__)
