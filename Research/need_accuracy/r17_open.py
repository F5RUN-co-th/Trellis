#!/usr/bin/env python3
"""r17_open — กติกาวันโกโทบิของ USDJPY (arXiv 2301.13204) ยังมีแรงไหมในปี 2012–2017 ที่งานไม่ได้ใช้ และแรงพอให้ทองถึงเส้นไหม
อ่าน USDJPY อย่างเดียว ไม่อ่านไฟล์ทอง · ค่าของทองยกจาก r17_yen.out · กติกาตัดสินอยู่ใน r17_plan.md
usage: r17_open.py --selftest | blind <fx.npz> | power <fx.npz> <จำนวนโลก> | test <fx.npz>     test เปิดทิศครั้งเดียว ต้องมีสถานะ FREEZE และ sha ของไฟล์นี้ในแผน"""
import datetime as dt, hashlib, os, re, sys
import numpy as np
from r10_capital_fn import COST
from r17_yen import gotobi, lines, price, server

HERE = os.path.dirname(os.path.abspath(__file__)); PLAN = os.path.join(HERE, "r17_plan.md"); FXSHA = "d096d1b7"; SEED, BOOT = 20261229, 4000
GOLD = {"ก": (.609, .699, 13.82), "ข": (.426, .649, 10.33)}      # |ρ| ค่ากลาง, |ρ| ขอบบน, ทองแกว่ง $ · r17_yen.out แถวโกโทบิ ช่วงหนึ่ง / ช่วงสอง
OUT, SAME = (2012, 2017), (2018, 2020); RULE = ("ตัดทางใดก็ได้", "ตัดขึ้นเท่านั้น"); PAPER = {"ก": (65, .68), "ข": (113, .57)}


def holidays(y):
    """วันหยุดญี่ปุ่นปี 2012–2020"""
    D = dt.date; mon = lambda m, n: D(y, m, 1) + dt.timedelta(days=(7 - D(y, m, 1).weekday()) % 7 + 7 * (n - 1)); eq = lambda b: int(b + .242194 * (y - 1980) - (y - 1980) // 4)
    H = {D(y, 1, 1), mon(1, 2), D(y, 2, 11), D(y, 3, eq(20.8431)), D(y, 4, 29), D(y, 5, 3), D(y, 5, 4), D(y, 5, 5), mon(9, 3), D(y, 9, eq(23.2488)), D(y, 11, 3), D(y, 11, 23)}
    H |= {D(y, 12, 23)} if y <= 2018 else {D(y, 2, 23)} if y == 2020 else set(); H |= {D(2020, 7, 23), D(2020, 7, 24), D(2020, 8, 10)} if y == 2020 else {mon(7, 3), mon(10, 2)} | ({D(y, 8, 11)} if y >= 2016 else set())
    if y == 2019: H |= {D(2019, 5, 1), D(2019, 10, 22), D(2019, 4, 30), D(2019, 5, 2)}
    for d in sorted(H):
        if d.weekday() == 6:
            while d in H: d += dt.timedelta(days=1)
            H.add(d)
    for d in list(H):
        if d + dt.timedelta(days=2) in H and d.weekday() < 5 and (d + dt.timedelta(days=1)).weekday() != 6: H.add(d + dt.timedelta(days=1))
    return H | {D(y, 1, 2), D(y, 1, 3), D(y, 12, 31)}      # ธนาคารญี่ปุ่นปิด


def trades(t, p, days, both=True):
    """→ [(วัน, ขา, ผลตอบแทน log ก่อนต้นทุน)] · ก ซื้อเมื่อเส้นเฉลี่ย 25 ตัดเส้น 100 นาที (both = ทางใดก็ได้ ไม่งั้นเฉพาะตัดขึ้น) ระหว่าง 02:30–03:00 โตเกียว เข้าหนึ่งนาทีหลังแท่งที่ตัดปิด ออก 09:55
    ข ขาย 09:55 ออก 12:00 เมื่อราคา 09:00 สูงกว่า 03:00 · เส้นเฉลี่ยใช้ 100 แท่งล่าสุดที่มีจริง"""
    c = np.r_[0., np.cumsum(p)]; ma = lambda i, n: (c[i + 1] - c[i + 1 - n]) / n; at = lambda d, off, h, m, s=5: float(price(t, p, [server(d, off, h, m)], s)[0]); out = []
    for d in days:
        a, b = server(d, -1, 17, 30), server(d, -1, 18, 0); i = np.arange(np.searchsorted(t, a), np.searchsorted(t, b)); e, f = at(d, 0, 0, 55), at(d, 0, 3, 0)
        if len(i) >= 15 and i[0] > 100:
            up = (ma(i, 25) > ma(i, 100)) & (ma(i - 1, 25) <= ma(i - 1, 100))
            if both: up |= (ma(i, 25) <= ma(i, 100)) & (ma(i - 1, 25) > ma(i - 1, 100))
            if up.any():
                k = t[i[np.flatnonzero(up)[0]]] + 2; q = float(price(t, p, [k], 5)[0]); out += [(d, "ก", np.log(e / q))] if np.isfinite(e + q) else []
        x, y = at(d, -1, 18, 0), at(d, 0, 0, 0)
        if np.isfinite(x + y + e + f) and y > x: out.append((d, "ข", np.log(e / f)))
    return out


def stats(R, W=None):
    """→ {ขา: (จำนวน, g)} · W = น้ำหนักรายวัน"""
    o = {}
    for leg in GOLD:
        v = np.array([r for _, l, r in R if l == leg]); w = np.ones(len(v)) if W is None else W[[i for i, (_, l, _) in enumerate(R) if l == leg]]; n = w.sum(); m = (w * v).sum() / n; o[leg] = (n, m / ((w * (v - m) ** 2).sum() / n) ** .5)
    return o


def gold(S, years, k):
    """แรงรวมของทองที่อนุมานได้ (ก่อนต้นทุน) → (g, เส้นรอด, เส้นกำไร) · k 0 = |ρ| ค่ากลาง 1 = ขอบบน · สมมติว่าผลมาทางเยนอย่างเดียว"""
    n = sum(S[l][0] for l in GOLD); m = sum(S[l][0] * S[l][1] * GOLD[l][k] * GOLD[l][2] for l in GOLD) / n; s = (sum(S[l][0] * GOLD[l][2] ** 2 for l in GOLD) / n) ** .5; return (m / s, *lines(s, n / years))


def final(words): return words[0] if len(set(words)) == 1 else "ยังบอกไม่ได้"


def judge(R, years, boot=BOOT, seed=SEED):
    days = sorted({d for d, _, _ in R}); ix = {d: i for i, d in enumerate(days)}; I = np.array([ix[d] for d, _, _ in R]); q = np.random.default_rng(seed); S = stats(R); mid, live, pay = gold(S, years, 0); need = max(live, pay); B = [[], []]
    L = np.array([l == "ก" for _, l, _ in R]); v = np.array([r for *_, r in R]); C = q.multinomial(len(days), np.ones(len(days)) / len(days), boot)[:, I]
    G = {}
    for l, u in (("ก", L), ("ข", ~L)): w = C[:, u]; n = w.sum(1); m = w @ v[u] / n; G[l] = (n, m / (w @ v[u] ** 2 / n - m ** 2) ** .5)
    n = G["ก"][0] + G["ข"][0]
    for k in (0, 1): B[k] = sum(G[l][0] * G[l][1] * GOLD[l][k] * GOLD[l][2] for l in GOLD) / n / (sum(G[l][0] * GOLD[l][2] ** 2 for l in GOLD) / n) ** .5
    hi, lo = np.quantile(B[1], .975), np.quantile(B[0], .025); word = "ปิด" if hi < need else "ไปต่อ" if mid >= need and lo > 0 else "ยังบอกไม่ได้"
    return word, S, mid, lo, hi, live, pay


def data(fx):
    b = open(fx, "rb").read(); assert hashlib.sha256(b).hexdigest().startswith(FXSHA), "STOP fx.npz ไม่ใช่ไฟล์เดิม"; F = np.load(fx); t, p = F["USDJPY_t"], F["USDJPY_p"]; off = frozenset().union(*(holidays(y) for y in range(2012, 2021))); lo, hi = OUT[0], SAME[1]
    k = (t >= server(dt.date(lo, 1, 1), 0, 0, 0)) & (t < server(dt.date(hi, 12, 31), 0, 12, 0)); t, p = t[k], p[k]; g = sorted(gotobi(lo, hi, off)); return {(k, w): [r for r in trades(t, p, g, k == RULE[0]) if w[0] <= r[0].year <= w[1]] for k in RULE for w in (OUT, SAME)}


def flipped(R, q, g=0.):
    """สุ่มเครื่องหมายผลรายวัน แล้วฝังแรง g (เท่าของความแกว่ง) → ไม่เห็นทิศจริง"""
    f = {d: q.integers(0, 2) * 2 - 1 for d in {r[0] for r in R}}; s = {l: np.sqrt(np.mean([r ** 2 for _, a, r in R if a == l])) for l in GOLD}; return [(d, l, f[d] * r + g * s[l]) for d, l, r in R]


def main(cmd, fx, n=0):
    if cmd == "test":
        txt = open(PLAN, encoding="utf-8").read(); me = hashlib.sha256(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")).hexdigest()
        if not re.search(r"^\*\*สถานะ:\*\* FREEZE", txt, re.M) or me not in txt: raise SystemExit("STOP แผนยังไม่ FREEZE หรือ sha ไม่ตรง " + me)
    D = data(fx); print(f"[SIM M1 USDJPY ราคากลาง ก่อนต้นทุน] {cmd}")
    if cmd == "blind":
        for (k, w), R in D.items(): print(k, w, {l: (sum(a == l for _, a, _ in R), f"แกว่ง {np.std(np.abs([r for _, a, r in R if a == l])) * 1e4:.1f} bp (ของขนาด)") for l in GOLD}, "วัน", len({r[0] for r in R}), "· งาน 2018–2020:", {l: PAPER[l][0] for l in PAPER} if w == SAME else "")
        for k in RULE:
          S = {l: (sum(a == l for _, a, _ in D[k, OUT]), 1.) for l in GOLD}; g, a, b = gold(S, 6, 1); print(f"{k}: ถ้าเยนมี g 1.0 ทุกขา ทองได้ {g:.3f} (ขอบบน) {gold(S, 6, 0)[0]:.3f} (ค่ากลาง) · เส้นรอด {a:.3f} เส้นกำไร {b:.3f} → เยนต้องมี g {max(a, b) / g:.3f} / {max(a, b) / gold(S, 6, 0)[0]:.3f}")
    elif cmd == "power":
        for g in (0., .1, .235, .35, .47, .6):
            W = [final([judge(flipped(D[k, OUT], np.random.default_rng((SEED, i)), g), 6, 400, i)[0] for k in RULE]) for i in range(int(n))]; print(f"g จริงของเยน {g:.3f}: " + " ".join(f"{k} {W.count(k) / len(W):.1%}" for k in ("ปิด", "ยังบอกไม่ได้", "ไปต่อ")), flush=True)
    else:
        got = []
        for k, w, y in [(k, w, y) for k in RULE for w, y in ((OUT, 6), (SAME, 3))]:
            X = D[k, w]; word, S, mid, lo, hi, live, pay = judge(X, y); got += [word] if w == OUT else []; print(f"{k} · ปี {w[0]}–{w[1]}: " + " · ".join(f"ขา {l} {S[l][0]:.0f} ไม้ g {S[l][1]:+.3f} ชนะ {np.mean([r > 0 for _, a, r in X if a == l]):.0%}" for l in GOLD) + f" · ทองที่อนุมานได้ {mid:+.3f} [ล่าง {lo:+.3f} บน {hi:+.3f}] เส้นรอด {live:.3f} เส้นกำไร {pay:.3f}" + (f" → {word}" if w == OUT else " (ตรวจว่ากติกาตรงงาน ไม่ใช้ตัดสิน)"))
            print("  รายปี g ก/ข: " + " ".join(f"{a}:" + "/".join(f"{np.mean(v) / np.std(v):+.2f}" for v in ([r for d, l, r in X if d.year == a and l == g] for g in GOLD)) for a in range(w[0], w[1] + 1)))
        print("คำตัดสิน:", final(got))


def selftest():
    bad = []; T = lambda n, c: (print(("PASS " if c else "FAIL ") + n), c or bad.append(n)); D = dt.date
    H = {y: holidays(y) for y in range(2012, 2021)}; T("วันหยุดที่รู้คำตอบ", all(d in H[d.year] for d in (D(2015, 9, 22), D(2012, 3, 20), D(2013, 5, 6), D(2016, 8, 11), D(2019, 10, 22), D(2016, 3, 21), D(2014, 11, 24), D(2020, 2, 24), D(2015, 9, 23))) and all(d not in H[d.year] for d in (D(2015, 8, 11), D(2015, 6, 10), D(2019, 12, 23), D(2014, 9, 22))))
    q = np.random.default_rng(3); days = sorted(gotobi(2012, 2017)); ds = days[:60]; t = np.arange(server(ds[0], -2, 0, 0), server(ds[-1], 1, 0, 0)); p = 100 * np.exp(q.normal(size=len(t)).cumsum() * 1e-4)
    for d in ds[::2]: i = np.searchsorted(t, server(d, -1, 18, 0)); j = np.searchsorted(t, server(d, 0, 0, 0)); k = np.searchsorted(t, server(d, 0, 0, 55)); z = np.searchsorted(t, server(d, 0, 3, 0)); r = np.zeros(len(t)); r[i:j] = .004 / (j - i); r[k:z] = -.003 / (z - k); p = p * np.exp(r.cumsum())
    R = trades(t, p, ds); T("ตัดขึ้นเป็นส่วนย่อยของตัดทางใดก็ได้", {x[0] for x in trades(t, p, ds, False) if x[1] == "ก"} <= {x[0] for x in R if x[1] == "ก"}); T("สองนิยามไม่ตรงกัน = ยังบอกไม่ได้", final(["ปิด", "ไปต่อ"]) == "ยังบอกไม่ได้" and final(["ปิด", "ปิด"]) == "ปิด"); B = {d for d, l, _ in R if l == "ข"}; T("ฝังขึ้นก่อน 09:00 และลงหลัง 09:55 → ขา ข ได้กำไร", len(B & set(ds[::2])) >= 27 and np.mean([r for d, l, r in R if l == "ข" and d in set(ds[::2])]) > .002)
    cut = trades(t, np.where(t >= server(ds[10], -1, 18, 0), np.nan_to_num(p) * 1.01, p), ds[:11]); T("ราคาหลังจุดตัดสินไม่เปลี่ยนสัญญาณขา ก", [x[:2] for x in cut if x[1] == "ก"] == [x[:2] for x in R if x[1] == "ก" and x[0] <= ds[10]])
    s = np.full(200, 100.); s[150:] = np.linspace(100, 101, 50); a = server(ds[0], -1, 17, 30); u = np.arange(a - 130, a - 130 + 200); full = np.r_[s, np.full(1200, 101.)]; uu = np.arange(u[0], u[0] + 1400); x, z = ([r for r in trades(uu, v, ds[:1], False) if r[1] == "ก"] for v in (full, 200 - full)); j = 150 + int(np.argmax(np.array([full[k - 24:k + 1].mean() > full[k - 99:k + 1].mean() + 1e-12 for k in range(150, 200)]))); T("ตัดขึ้นในหน้าต่าง = เข้าที่ราคาปิดของแท่งถัดไป ตัดลง = ไม่เข้า", len(x) == 1 and not z and np.isclose(x[0][2], np.log(101 / full[j + 1])))
    base = [(d, l, v) for d in days for l, v in zip("กข", q.normal(size=2) * 1e-3)]; T("ไม่มีแรง = ปิด", judge(flipped(base, q), 6, 500)[0] == "ปิด"); T("แรง 0.8 = ไปต่อ", judge(flipped(base, q, .8), 6, 500)[0] == "ไปต่อ")
    z = flipped(base, q, .2); a, b = judge(z, 6, 500), stats(z); W = np.ones(len(z)); T("น้ำหนักหนึ่งได้ค่าเดิม", all(np.isclose(stats(z, W)[l][1], b[l][1]) for l in GOLD)); T("ขอบล่าง < กลาง < บน", a[3] < a[2] < a[4])
    print("SELFTEST", "FAIL " + str(bad) if bad else "PASS"); return bool(bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]: sys.exit(selftest())
    if len(a) == (3 if a[:1] == ["power"] else 2) and a[0] in ("blind", "power", "test"): sys.exit(main(*a))
    sys.exit(__doc__)
