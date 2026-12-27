#!/usr/bin/env python3
"""r20_match — ปรับโลกจำลองให้วิธีสอนเดิมได้ผลดิบเท่าทอง (IN-2) ก่อน แล้วจึงวัดวิธีสอนใหม่ (แก้ K1 K3 K5 K6 ของ ฑ6.204) · ราคาจำลองล้วน
กฎ easy/hard จาก r20_label · rare/rare2 (ข้อเสนอ Engineer) แรงมากเฉพาะตอนราคาวิ่งผิดปกติ จังหวะแรงจึงหายาก
match = สอนแบบเดิมอย่างเดียว พิมพ์แรงผลดิบเทียบทอง · full = เพดานของโลกและทุกช่อง ใช้เกณฑ์คัดจากปีก่อนหน้าเท่านั้น
pick = เลือกช่องจากชุดสุ่มครึ่งแรก วัดค่ารอดจากครึ่งหลัง
usage: r20_match.py match|full|fade <easy|hard|rare|rare2> <แรง> <seed> | best <ไฟล์ match ...> | pick <ไฟล์ full ...> | fadesum <ไฟล์ fade ...>"""
import math
import sys
import numpy as np
import r20_label as R
Y = R.YR * R.DAY; GOLD = (.045, .077, .82, .62, .29); SE = (.014, .031, .15, .15, .15)   # in2_test.out:2-3 และสัดส่วนที่เหลือเมื่อช้า 1/2/4 นาที (r19_fast) · ความคลาดของการเข้าช้าตั้งเอง


def world(kind, amp, seed, years):
    if kind in ("easy", "hard", "null"): return R.world(kind, amp, seed, years)
    from scipy.signal import lfilter
    n = years * Y; g = np.random.default_rng(seed); u = (g.standard_t(4, n) / 2 ** .5).tolist(); vol = np.exp(lfilter([.016], [1, -.9995], g.normal(size=n))).tolist(); p = [0.] * (n + 1); mu = [0.] * n; f = sl = 1.; r5 = 5 ** .5
    for t in range(n):
        if t >= 240:
            c = (p[t] - p[t - 5]) / math.sqrt(sl) / r5; x = abs(c) - (1. if kind == "rare" else 1.5)
            if x > 0: mu[t] = -amp * math.copysign(min(x, 5.) * (1 if f > 1.21 * sl else .2) if kind == "rare" else min(x * x, 12.), c)
        x = vol[t] * (mu[t] + u[t]); p[t + 1] = p[t] + x; f += (x * x - f) / 10; sl += (x * x - sl) / 240
    return np.array(p), np.array(mu + [0.])


def train(X, v, p, end, H, gap):
    import lightgbm as lgb
    i = np.arange(300, end - 60, gap); y = np.clip((p[i + H] - p[i]) / (v[i] * H ** .5), -5, 5); return lgb.train(dict(R.LGB, min_data_in_leaf=1000 * 15 // gap), lgb.Dataset(X[i], y, params=dict(max_bin=63, verbose=-1)), 200)


def take(w, at, T, cut):
    k, last = [], -1
    for j in np.flatnonzero(w >= cut):
        if at[j] >= last: k.append(j); last = at[j] + T
    return np.array(k, int)


def run(mode, kind, amp, seed, test=7):
    p, mu = world(kind, amp, seed, R.TRAIN + test); X, v = R.features(p); end = R.TRAIN * Y; tag = f"{kind} {amp}|{seed}"
    at = np.arange(end + 240, len(p) - 61, 15); s = train(X, v, p, end, 15, 15).predict(X[at], num_threads=1)
    for q in (.05, .01):
        k = take(np.abs(s), at, 15, np.quantile(np.abs(s), 1 - q)); sg = np.sign(s[k]); a = p[at[k] + 15]; sd = (a - p[at[k]]).std()
        if q == .01: unit = 5.04 / sd
        print(f"MATCH|{tag}|{q}|" + "|".join(f"{(sg * (a - p[at[k] + d])).mean() / sd:.5f}" for d in (0, 1, 2, 4)), flush=True)
    if mode == "match": return
    at = np.arange(end + 240, len(p) - 61, 5); yr = np.minimum((at - end) // Y, test - 1); vd = v[at] * unit
    for name, H, gap in (("เดิม", 15, 15), ("เฉลย 5 ทุก 5", 5, 5), ("เฉลย 3 ทุก 1", 3, 1), ("รู้แรงจริง", 5, 0)):
        s = mu[at] * 5 ** .5 if not gap else train(X, v, p, end, H, gap).predict(X[at], num_threads=1); e = np.abs(s) * H ** .5 * vd
        for T in (3, 5, 8, 15):
            raw = (p[at + T] - p[at]) * unit
            for rank, w in (("แรง", np.abs(s)), ("เงิน", e), ("รอด", (e - .39) / vd ** 2)):
                for q in (.01, .003, .001):
                    cut = np.array([np.inf] + [np.quantile(w[yr == y - 1], 1 - q) for y in range(1, test)])[yr]; k = take(w - cut, at, T, 0); r = np.sign(s[k]) * raw[k]
                    print(f"CELL|{tag}|{name}|ถือ {T}|{rank}|{q}|{len(r)}|{r.sum():.3f}|{(r ** 2).sum():.3f}|{test - 1}", flush=True)



def fade(kind, amp, seed, years=8, per=615):
    """กติกาแบบ DB-1 ในโลกจำลอง: ราคาวิ่งทางเดียว 5 นาทีเกินเกณฑ์ (ตั้งให้ได้ราวปีละ 615 ครั้งเท่าทอง) แล้วเข้าสวน · ทันที หรือรอค่าวิ่งลดหนึ่งในสี่ของเกณฑ์จากยอด
    ทองจริง (CLAIM-0046 · 09–23 ทุกครั้ง): ถือ 5 นาที +0.022 (−0.027 ถึง +0.071) · 15 นาที +0.017 (−0.043 ถึง +0.077)"""
    p, mu = world(kind, amp, seed, years); X, v = R.features(p); c = X[:, R.WIN.index(5)]; n = len(p)
    def events(cut):
        out = []; i = 300
        while i < n - 80:
            if abs(c[i]) >= cut:
                j, top, d = i, abs(c[i]), np.sign(c[i])
                while j < min(i + 30, n - 80) and d * c[j] > top - cut / 4: top = max(top, d * c[j]); j += 1
                out.append((i, j, d)); i = j + 15
            else: i += 1
        return out
    lo, hi = 1., 12.
    for _ in range(12): m = (lo + hi) / 2; k = len(events(m)) / years; lo, hi = (m, hi) if k > per else (lo, m)
    e = np.array(events(hi)); d = e[:, 2]
    for name, col in (("ทันที", 0), ("รอถอย", 1)):
        a = e[:, col].astype(int)
        for T in (5, 15): r = -d * (p[a + T] - p[a]) ; print(f"FADE|{kind} {amp}|{seed}|{name}|ถือ {T}|{len(r) / years:.0f}|{r.mean() / r.std():.4f}|{hi:.2f}", flush=True)


def fadesum(files):
    D = {}
    for w, s, name, T, n, g, cut in lines(files, "FADE"): D.setdefault((w, name, T), []).append((float(n), float(g), float(cut)))
    print("ทองจริง DB-1 · ถือ 5 +0.022 (−0.027 ถึง +0.071) · ถือ 15 +0.017 (−0.043 ถึง +0.077)")
    for k, v in D.items(): v = np.array(v); print(" · ".join(k), f"· {v[:, 0].mean():.0f} ครั้ง/ปี · g {v[:, 1].mean():+.3f}±{v[:, 1].std(ddof=1) / len(v) ** .5:.3f} · เกณฑ์ {v[:, 2].mean():.1f} · seed {len(v)}")


def lines(files, head):
    for f in files:
        for x in open(f, encoding="utf-8"):
            if x.startswith(head + "|"): yield x.strip().split("|")[1:]


def best(files):
    D = {}
    for w, s, q, *g in lines(files, "MATCH"): D.setdefault(w, {}).setdefault(q, []).append([float(x) for x in g])
    out = []
    for w, d in D.items():
        a, b = np.mean(d["0.05"], 0), np.mean(d["0.01"], 0); v = (a[0], b[0], a[1] / a[0], a[2] / a[0], a[3] / a[0]); se = np.std(d["0.01"], 0, ddof=1)[0] / len(d["0.01"]) ** .5; out.append((sum(((x - g) / e) ** 2 for x, g, e in zip(v, GOLD, SE)), w, v, se, len(d["0.05"])))
    print("ทอง · กลุ่ม 5% 0.045 · 1% 0.077 · ช้า 1/2/4 เหลือ .82/.62/.29")
    for c, w, v, se, n in sorted(out): print(f"{w} · ห่างทอง {c:.2f} · 5% {v[0]:.3f} · 1% {v[1]:.3f}±{se:.3f} · เหลือ {v[2]:.2f}/{v[3]:.2f}/{v[4]:.2f} · seed {n}")


def pick(files):
    D = {}
    for w, s, *k, n, a, b, y in lines(files, "CELL"): D.setdefault(w, {}).setdefault(tuple(k), {})[int(s)] = [float(x) for x in (n, a, b, y)]

    def stat(c, seeds): n, a, b, y = np.sum([c[s] for s in seeds], 0); m = a / n; sd = (b / n - m * m) ** .5; return (m - .39) / sd ** 2 / .01956, m, sd, n / y, 1 / n ** .5
    show = lambda t: f"รอด {t[0]:+.2f}±{t[4] / t[2] / .01956:.2f} · g {t[1] / t[2]:.3f} · หลังต้นทุน ${t[1] - .39:+.2f} · แกว่ง ${t[2]:.2f} · {t[3]:.0f} ไม้/ปี"
    for w, cells in D.items():
        seeds = sorted(set().union(*cells.values())); h = len(seeds) // 2; A, B = seeds[:h], seeds[h:]; print(f"== {w} · ชุดสุ่ม {len(A)}+{len(B)}")
        for name in ("รู้แรงจริง", "เดิม", "เฉลย 5 ทุก 5", "เฉลย 3 ทุก 1"):
            c = {k: v for k, v in cells.items() if k[0] == name}; k = max(c, key=lambda k: stat(c[k], A)[0]); print(f"{name} · เลือกได้ {' '.join(k[1:])} · ครึ่งแรก {show(stat(c[k], A))} || ยืนยันครึ่งหลัง {show(stat(c[k], B))}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["best"]: best(a[1:])
    elif a[:1] == ["pick"]: pick(a[1:])
    elif a[:1] == ["fadesum"]: fadesum(a[1:])
    elif a[:1] == ["fade"] and len(a) == 4: fade(a[1], float(a[2]), int(a[3]))
    elif a and a[0] in ("match", "full") and len(a) == 4: run(a[0], a[1], float(a[2]), int(a[3]))
    else: sys.exit(__doc__)
