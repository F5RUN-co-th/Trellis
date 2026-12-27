#!/usr/bin/env python3
"""r20_label — สอนโมเดลด้วยเฉลยที่สั้นลงและจุดเรียนที่ถี่ขึ้น ได้แรงต่อไม้เพิ่มไหม เมื่อจำนวนปีของข้อมูลเท่าเดิม
ราคาจำลองล้วน ไม่อ่านราคาจริง · ความผันผวนเปลี่ยนตามเวลา หาง t4 · ฝังกฎที่ขึ้นกับรูปราคาไม่กี่นาทีล่าสุด กำไรจึงหมดเองเมื่อรูปเปลี่ยน
โลก easy = กฎเดียว · hard = แปดกฎอ่อน แต่ละกฎเป็นผลร่วมของสองตัวแปร · null = ไม่มีกฎ
สอนห้าปี วัดสามปีที่ไม่เห็น ตัดสินใจทุก 15 นาที (วัดเหมือนกันทุกแบบ) · g = กำไรก่อนต้นทุน ÷ ความแกว่ง ของกลุ่มแรงสุดเมื่อถือ T นาที · เข้าที่ราคา ณ นาทีที่ตัดสินใจ (EA จริงช้ากว่าเล็กน้อย) ไม่ทับช่วงกัน
usage: r20_label.py paper | selftest | sum <ไฟล์ผล ...> | fine <โลก> <แรง> <seed> | finesum <ไฟล์ผล ...> | run <easy|hard|null> <แรงกฎต่อนาที> <seed>"""
import math
import sys
import numpy as np
DAY, YR, TRAIN, TEST = 1380, 252, 5, 3; WIN = (1, 2, 3, 5, 8, 15, 30, 60, 120, 240); VOL = (5, 15, 60, 240)
LGB = dict(objective="regression", learning_rate=.03, num_leaves=15, min_data_in_leaf=1000, feature_fraction=.5, bagging_fraction=.5, bagging_freq=1, lambda_l2=10., max_bin=63, seed=1, deterministic=True, force_row_wise=True, num_threads=1, verbose=-1)
WAYS = (("เดิม: เฉลย 15 จุดทุก 15", 15, 15), ("เฉลย 5 จุดทุก 15", 5, 15), ("เฉลย 15 จุดทุก 5", 15, 5), ("เฉลย 5 จุดทุก 5", 5, 5), ("เฉลย 3 จุดทุก 3", 3, 3))


def world(kind, amp, seed, years):
    """→ log ราคาทุกนาที, แรงจริงต่อนาทีเป็นเท่าของความแกว่ง ณ เวลานั้น · a b c d e = ก้าวย้อนหลัง 1 3 5 15 60 นาทีหารความผันผวน · q = ความผันผวนสั้นเทียบยาว"""
    n = years * YR * DAY; g = np.random.default_rng(seed); u = (g.standard_t(4, n) / 2 ** .5).tolist(); w = g.normal(size=n)
    from scipy.signal import lfilter
    vol = np.exp(lfilter([.016], [1, -.9995], w)).tolist(); p = [0.] * (n + 1); mu = [0.] * n; f = sl = 1.; tanh, root = math.tanh, math.sqrt; r3, r5, r15, r60 = 3 ** .5, 5 ** .5, 15 ** .5, 60 ** .5; sg = lambda v: 1. if v > 0 else -1.
    for t in range(n):
        if t >= 240 and kind != "null":
            v = root(sl); P = p[t]; c = (P - p[t - 5]) / v / r5; q = root(f / sl)
            if kind == "easy": m = -tanh(c) * (1.6 if q > 1.1 else .4)
            else: a = (P - p[t - 1]) / v; b = (P - p[t - 3]) / v / r3; d = (P - p[t - 15]) / v / r15; e = (P - p[t - 60]) / v / r60; m = (-tanh(c) * (q > 1.1) + sg(a) * (abs(d) > 1) - sg(b) * (abs(e) < .5) + sg(d) * (q < .9) - tanh(e) * (abs(c) > 1) + sg(a * c) * sg(d) * .7 + sg(b) * (d * e < 0) - sg(d) * (abs(a) > 1.5)) / 2.2
            mu[t] = amp * m
        x = vol[t] * (mu[t] + u[t]); p[t + 1] = p[t] + x; f += (x * x - f) / 10; sl += (x * x - sl) / 240
    return np.array(p), np.array(mu + [0.])


def features(p):
    n = len(p); d = np.diff(p, prepend=p[0]); c2 = np.cumsum(d * d); back = lambda x, w: x - np.concatenate([np.full(w, np.nan), x[:-w]]); v = np.sqrt(back(c2, 240) / 240); v[~(v > 0)] = np.nan
    return np.stack([back(p, w) / (v * w ** .5) for w in WIN] + [np.sqrt(back(c2, w) / w) / v for w in VOL], 1).astype(np.float32), v


def score(pred, p, v, at, T, q, late=0):
    """กลุ่มแรงสุด q ของจุดตัดสินใจ at · late = เข้าช้ากี่นาทีโดยออกเวลาเดิม (หารด้วยความแกว่งเต็มไม้เหมือน in2_combo) · ไม่เข้าซ้อนไม้เดิม → g, คลาดมาตรฐาน, จำนวนไม้"""
    cut = np.quantile(np.abs(pred), 1 - q); k = np.flatnonzero(np.abs(pred) >= cut); keep = []; last = -1
    for i in k:
        if at[i] >= last and at[i] + T < len(p): keep.append(i); last = at[i] + T
    k = np.array(keep); f = lambda j: np.sign(pred[k]) * (p[at[k] + T] - p[at[k] + j]) / (v[at[k]] * T ** .5); return f(late).mean() / f(0).std(), 1 / len(k) ** .5, len(k)


def run(kind, amp, seed):
    import lightgbm as lgb
    p, mu = world(kind, amp, seed, TRAIN + TEST); X, v = features(p); end = TRAIN * YR * DAY; at = np.arange(end + 240, len(p) - 61, 15)
    out = {}
    for name, H, gap in WAYS:
        i = np.arange(300, end - 60, gap); y = np.clip((p[i + H] - p[i]) / (v[i] * H ** .5), -5, 5); m = dict(LGB, min_data_in_leaf=1000 * 15 // gap)
        b = lgb.train(m, lgb.Dataset(X[i], y, params=dict(max_bin=63, verbose=-1)), 200); s = b.predict(X[at], num_threads=1)
        for T in (3, 5, 15):
            for q in (.05, .01): out[name, T, q] = score(s, p, v, at, T, q)
        true = mu[at]; out[name, "corr"] = np.corrcoef(s, true)[0, 1] if amp and kind != "null" else 0.
        out[name, "late"] = [score(s, p, v, at, 15, .05, d)[0] for d in (1, 2, 4)]
        print(f"{kind} {amp} {seed} · {name} · ช้า 1/2/4 " + "/".join(f"{x:+.3f}" for x in out[name, "late"]) + f" · ตรงกับแรงจริง {out[name, 'corr']:.3f} · " + " · ".join(f"ถือ {T} {q:.0%} g {out[name, T, q][0]:+.3f}±{out[name, T, q][1]:.3f}" for T in (3, 5, 15) for q in (.05, .01)), flush=True)
    for T in (3, 5, 15):
        if kind != "null": print(f"{kind} {amp} {seed} · รู้แรงจริงทุกอย่าง · ถือ {T} " + " · ".join(f"{q:.0%} g {score(mu[at], p, v, at, T, q)[0]:+.3f}" for q in (.05, .01)), flush=True)



def fine(kind, amp, seed, test=6):
    """ตัดสินใจทุก 5 นาทีแทน 15 แล้วคัดเข้มขึ้น · จัดอันดับด้วยแรงที่ทาย หรือกำไรที่คาดเป็นเงิน (แรงที่ทาย x ความผันผวนตอนนั้น)
    รอด = กำไรหลังต้นทุน $0.39 ต่อไม้ ÷ ความแปรปรวน ÷ 0.01956 · ตั้งแต่ 1 ขึ้นไป = โอกาสล้างจากทุน $100 ไม่เกินเส้นเดิมของโครงการ (สูตรเดียวกับ 0.39/แกว่ง + 0.01956 x แกว่ง)
    หน่วยเงินตั้งจากไม้ของวิธีเดิม ถือ 15 กลุ่ม 1% ให้แกว่ง $5.04 เท่า IN-2"""
    import lightgbm as lgb
    p, mu = world(kind, amp, seed, TRAIN + test); X, v = features(p); end = TRAIN * YR * DAY; unit = None
    for name, H, gap, dec in (("เดิม 15/15", 15, 15, 15), ("เฉลย 5 ทุก 5", 5, 5, 5), ("เฉลย 3 ทุก 1", 3, 1, 5)):
        i = np.arange(300, end - 60, gap); y = np.clip((p[i + H] - p[i]) / (v[i] * H ** .5), -5, 5); b = lgb.train(dict(LGB, min_data_in_leaf=1000 * 15 // gap), lgb.Dataset(X[i], y, params=dict(max_bin=63, verbose=-1)), 200); at = np.arange(end + 240, len(p) - 61, dec); s = b.predict(X[at], num_threads=1)
        for T in (3, 5, 8, 15):
            raw = p[at + T] - p[at]
            if unit is None: k = np.abs(s) >= np.quantile(np.abs(s), .99); unit = 5.04 / (p[at[k] + 15] - p[at[k]]).std()
            for rank, w in (("แรง", np.abs(s)), ("เงิน", np.abs(s) * v[at])):
                for q in (.01, .003, .001):
                    keep = []; last = -1
                    for j in np.flatnonzero(w >= np.quantile(w, 1 - q)):
                        if at[j] >= last: keep.append(j); last = at[j] + T
                    r = np.sign(s[keep]) * raw[keep] * unit; print(f"FINE|{kind} {amp}|{seed}|{name}|ถือ {T}|{rank}|{q}|{len(r) / test:.0f}|{r.mean():.4f}|{(r ** 2).mean():.4f}", flush=True)


def finesum(files):
    """รวมทุก seed: กำไรเฉลี่ยและความแปรปรวนถ่วงด้วยจำนวนไม้ · คลาดมาตรฐานคิดจากแกว่งต่อไม้"""
    D = {}
    for f in files:
        for x in open(f, encoding="utf-8"):
            if x.startswith("FINE|"): c = x.strip().split("|"); D.setdefault((c[1],) + tuple(c[3:7]), []).append([float(z) for z in c[7:]])
    for k, a in D.items(): a = np.array(a); n = a[:, 0].sum() * 6; m = (a[:, 0] * a[:, 1]).sum() / a[:, 0].sum(); sd = ((a[:, 0] * a[:, 2]).sum() / a[:, 0].sum() - m * m) ** .5; e = sd / n ** .5; print(" · ".join(k), f"· {a[:, 0].mean():.0f} ไม้/ปี · แกว่ง ${sd:.2f} · g {m / sd:+.3f}±{n ** -.5:.3f} · หลังต้นทุน ${m - .39:+.2f}±{e:.2f} · เส้น {.39 / sd + .01956 * sd:.3f} · รอด {(m - .39) / sd ** 2 / .01956:+.2f} · seed {len(a)}")


def paper():
    """คิดจากเลขที่บันทึกแล้ว: ถ้าข้อมูลมีค่าเท่าเดิม M เท่า g ของทองที่ถือ 5 นาทีเป็นเท่าไร · ชุด (r จริง, k) ที่เข้ากับผลรายปีของ IN-2 (สูตรเดียวกับ r14_learning)"""
    import re
    from pathlib import Path
    from statistics import NormalDist
    N = NormalDist(); top = lambda q: N.pdf(N.inv_cdf(1 - q / 2)) * 2 / q; out = lambda r, k, n: r * r / math.sqrt(r * r + k / n); h = 2.7
    s = next(x for x in (Path(__file__).parent / "in2_test.out").read_text(encoding="utf-8").splitlines() if x.startswith("ต้นไม้ ถือ 15 แรงสุด 5%") and "รายปี" in x); Y = [(int(a), float(b), int(c)) for a, b, c in re.findall(r"(20\d\d):([+-][\d.]+)\((\d+)\)", s)]
    f = lambda T: 1 - .5 ** (T / h); up = f(5) / f(15) * 3 ** .5; print(f"แรงต่อไม้เมื่อถือ 5 แทน 15: x{up:.2f} · ข้อมูลเทียบเท่าจากเฉลย 5 นาที x{up ** 2:.2f} · จากจุดเรียนถี่ 3 เท่า ไม่เกิน x3")
    sd = 12.2 * .4132477 / 3 ** .5
    for name, Z in (("ทุกปี", Y), ("ไม่รวม 2020", Y[:-1])):
        B = [(sum((g - top(.05) * out(r / 1000, k, 24000 * (y - 2012))) ** 2 * n for y, g, n in Z), r / 1000, k) for r in range(1, 101) for k in [0] + [10 ** (j / 10) for j in range(1, 61)]]; m = min(B); ok = [b for b in B if b[0] - m[0] < 5.99]
        for M in (1, 1.6, 3, 4.7):
            v = [up * out(b[1], b[2], 192000 * M) for b in ok]; c = up * out(m[1], m[2], 192000 * M); print(f"{name} · ข้อมูลเทียบเท่า x{M}: ถือ 5 นาที g 1% {top(.01) * c:.3f} ({top(.01) * min(v):.3f}–{top(.01) * max(v):.3f}) · 0.1% {top(.001) * c:.3f} ({top(.001) * min(v):.3f}–{top(.001) * max(v):.3f}) · เส้นรอด {.39 / sd + .01956 * sd:.3f} ที่แกว่ง ${sd:.1f}")



def total(files):
    """รวมทุก seed ของโลกและแรงเดียวกัน · คลาดมาตรฐานคิดจากความต่างระหว่าง seed"""
    import re
    D = {}
    for f in files:
        for x in open(f, encoding="utf-8"):
            c = x.strip().split(" · "); w = tuple(c[0].split()[:2]); d = D.setdefault((w, c[1]), {})
            for m in re.finditer(r"(\d+)% g ([+-][\d.]+)", x): T = re.findall(r"ถือ (\d+)", x[:m.start()])[-1]; d.setdefault(f"ถือ {T} {m[1]}%", []).append(float(m[2]))
            m = re.search(r"ช้า 1/2/4 (\S+)", x); m and [d.setdefault(f"ช้า {j}", []).append(float(v)) for j, v in zip((1, 2, 4), m[1].split("/"))]; m = re.search(r"แรงจริง ([\d.]+)", x); m and d.setdefault("ตรง", []).append(float(m[1]))
    for (w, name), d in D.items(): print(" ".join(w), "·", name, "·", " · ".join(f"{k} {np.mean(v):.3f}±{np.std(v, ddof=1) / len(v) ** .5:.3f}" for k, v in d.items() if len(v) > 1), "· seed", max(map(len, d.values())))


def selftest():
    bad = []; T = lambda n, c: (print(("PASS " if c else "FAIL ") + n), c or bad.append(n)); p, mu = world("easy", .05, 3, 1); X, v = features(p); t = 5000
    T("ตัวแปรไม่ใช้อนาคต", np.array_equal(features(p[:t + 1])[0][t], X[t])); T("ก้าว 5 นาทีถูก", abs(X[t, 3] - (p[t] - p[t - 5]) / (v[t] * 5 ** .5)) < 1e-4)
    r = np.diff(p); T("แรงจริงมีทิศเดียวกับนาทีถัดไป", (mu[300:-1] * r[300:]).mean() > 0); q, m0 = world("null", .05, 3, 1); T("โลกว่างไม่มีแรง", not m0.any())
    at = np.arange(300, len(p) - 61, 15); g, se, n = score(mu[at], p, v, at, 5, .05); T(f"รู้แรงจริงได้กำไร g {g:.3f}", g > 3 * se); g, se, n = score(np.random.default_rng(1).normal(size=len(at)), q, features(q)[1], at, 5, .2); T(f"ทายมั่วได้ศูนย์ {g:+.3f}±{se:.3f}", abs(g) < 3 * se)
    print("SELFTEST", "FAIL " + str(bad) if bad else "PASS"); return bool(bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["paper"]: paper()
    elif a == ["selftest"]: sys.exit(selftest())
    elif a[:1] == ["finesum"]: finesum(a[1:])
    elif a[:1] == ["fine"] and len(a) == 4: fine(a[1], float(a[2]), int(a[3]))
    elif a[:1] == ["sum"]: total(a[1:])
    elif a[:1] == ["run"] and len(a) == 4: run(a[1], float(a[2]), int(a[3]))
    else: sys.exit(__doc__)
