#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""in1_recompute — คำนวณผลใบ IN-1 ซ้ำโดยผู้ตรวจ (SIM-SEARCH ทอง M1 2012–2020)
ส่วนอิสระ (load, own): ไม่ import in1_path, in1_ind, TA-Lib · สูตรอินดิเคเตอร์ รูปแท่ง การเลือกไม้ การเรียน ก/ข และเส้นรอดเขียนใหม่ทั้งหมด
ส่วนไม่อิสระ (matrix): เมทริกซ์วัน × ช่องจาก in1_path.cells() · seeds, boot, cmp ใช้เลขสุ่มและวิธีของผู้ตรวจบนเมทริกซ์นั้นเพื่อหาค่าวิกฤต
usage: load M1DIR W | own W TF | matrix M1DIR W SCRIPTS PYLIB | seeds W | boot W | cmp W IN1_TEST.out"""
import math, os, re, sys
for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"): os.environ[k] = "1"
import numpy as np
PRICE, COST, YEAR = 4132.477, .39, 132.5
Phi = lambda x: .5 * math.erfc(-x / math.sqrt(2))


def load(src, W):
    T, P = [], []
    for y in range(2012, 2021):
        for l in open(os.path.join(src, f"XAUUSD_M1_{y}.csv"), "rb"):
            c = l.split(b"\t")
            if len(c) < 7 or not c[0][:4].isdigit(): continue
            assert int(c[0][:4]) == y; T.append(c[0] + b"T" + c[1][:5]); P.append(c[2:6])
    s = np.array([x.decode().replace(".", "-") for x in T], dtype="datetime64[m]").astype(np.int64); p = np.array(P).astype(float)
    assert (np.diff(s) > 0).all(); np.savez(os.path.join(W, "m1.npz"), t=s, p=p); print(len(s), np.datetime64(int(s[0]), "m"), np.datetime64(int(s[-1]), "m"))


# ---------- เครื่องมือ (เขียนเอง) ----------
def rolling(x, n, f):
    v = np.lib.stride_tricks.sliding_window_view(x, n); r = np.full(len(x), np.nan); r[n - 1:] = f(v); return r
def sma(x, n): return rolling(x, n, lambda v: v.mean(1))
def hi(x, n): return rolling(x, n, lambda v: v.max(1))
def lo(x, n): return rolling(x, n, lambda v: v.min(1))
def rec(x, n, a):
    """ค่าเฉลี่ยแบบเรียกซ้ำ เริ่มจากค่าเฉลี่ย n ตัวแรกที่มีค่า"""
    r = np.full(len(x), np.nan); s = int(np.argmax(np.isfinite(x))); y = x[s:s + n].mean(); r[s + n - 1] = y; out = []
    for v in x[s + n:].tolist(): y += a * (v - y); out.append(y)
    r[s + n:] = out; return r
def ema(x, n): return rec(x, n, 2 / (n + 1))
def wil(x, n): return rec(x, n, 1 / n)
def back(x, k=1): return np.r_[np.full(k, np.nan), x[:-k]]
def tr(H, L, C): p = back(C); r = np.maximum(H, p) - np.minimum(L, p); r[0] = np.nan; return r
def pm(a, b): return a.astype(int) - b.astype(int)
def state(x): return np.sign(np.round(np.nan_to_num(np.asarray(x, float)), 10)).astype(int)
def flip(x):
    out, held = [], 0
    for v in x.tolist():
        out.append(v if v and v != held else 0)
        if v: held = v
    return np.array(out)


def indicators(O, H, L, C):
    R = {}
    def both(n, x): x = state(x); R[n + " สถานะ"] = x; R[n + " พลิก"] = flip(x)
    with np.errstate(all="ignore"):
        for n in (10, 20, 50, 200): both(f"SMA{n}", C - sma(C, n))
        for n in (10, 50, 100, 200): both(f"EMA{n}", C - ema(C, n))
        e1 = ema(C, 14); e2 = ema(e1, 14); x = 3 * e1 - 3 * e2 + ema(e2, 14); R["TEMA14 เหตุการณ์"] = pm((O < x) & (C > x) & (x > back(x)), (O > x) & (C < x) & (x < back(x)))
        m = ema(C, 12) - ema(C, 26); both("MACD/สัญญาณ", m - ema(m, 9)); both("MACD/ศูนย์", m)
        d = np.r_[np.nan, np.diff(C)]; u, w = wil(np.maximum(d, 0), 14), wil(np.maximum(-d, 0), 14); r = 100 * u / (u + w); both("RSI 50", r - 50); R["RSI 30/70 เหตุการณ์"] = pm((r < 30) & (r > back(r)), (r > 70) & (r < back(r)))
        k = sma(100 * (C - lo(L, 5)) / (hi(H, 5) - lo(L, 5)), 3); D = sma(k, 3); both("Stoch K/D", k - D); R["Stoch 20/80 เหตุการณ์"] = pm((k < 20) & (D < 20) & (k - D > 1e-9), (k > 80) & (D > 80) & (D - k > 1e-9))
        M = sma(C, 20); sd = rolling(C - C.mean(), 20, lambda v: v.std(1)); R["Bollinger เหตุการณ์"] = pm(C < M - 2 * sd, C > M + 2 * sd)
        both("Momentum ศูนย์", np.r_[np.full(14, np.nan), C[14:] - C[:-14]])
        T = tr(H, L, C); a, b = np.r_[np.nan, np.diff(H)], np.r_[np.nan, -np.diff(L)]; p = np.where((a > b) & (a > 0), a, 0.); q = np.where((b > a) & (b > 0), b, 0.); p[0] = q[0] = np.nan
        s = wil(T, 14); P, Q = 100 * wil(p, 14) / s, 100 * wil(q, 14) / s; adx = wil(100 * np.abs(P - Q) / (P + Q), 14); up = (adx > 20) & (adx > back(adx)); both("DI", P - Q); both("DI+ADX>20", pm(up & (P > Q), up & (P < Q)))
        A = wil(T, 10); s1, s2 = hi(hi(H, 10) - A, 9), lo(lo(L, 10) + A, 9); both("Kroll", pm(C > np.maximum(s1, s2), C < np.minimum(s1, s2)))
        A = wil(T, 21).tolist(); side, ext, z = 0, 0., []
        for c, v in zip(C.tolist(), A):
            if v == v:
                if side == 0: side, ext = 1, c
                ext = max(ext, c) if side > 0 else min(ext, c)
                if side * (ext - c) > 3 * v: side, ext = -side, c
            z.append(side)
        both("ATR trail", np.array(z))
        pc = back(C); bp = C - np.minimum(L, pc); av = lambda n: rolling(np.nan_to_num(bp), n, lambda v: v.sum(1)) / rolling(np.nan_to_num(T), n, lambda v: v.sum(1)); x = 100 * (4 * av(7) + 2 * av(14) + av(28)) / 7; R["Ultimate เหตุการณ์"] = pm(x > 70, x < 30)
        body = np.abs(C - O); col = np.where(C >= O, 1, -1); top, bot = np.maximum(O, C), np.minimum(O, C); avg = back(sma(body, 10)); doji = back(sma(H - L, 10)) * .1; near = back(sma(H - L, 5)) * .2; b = back
        big1 = b(body, 2) > b(avg, 2); small, dj, last = b(body) <= b(avg), b(body) <= b(doji), body > avg
        gd, gu = b(top) < b(bot, 2), b(bot) > b(top, 2); dn = big1 & (b(col, 2) < 0) & gd & last & (col > 0) & (C > b(C, 2) + .3 * b(body, 2)); ue = big1 & (b(col, 2) > 0) & gu & last & (col < 0) & (C < b(C, 2) - .3 * b(body, 2))
        R["C MORNINGSTAR"] = pm(dn & small, dn & False); R["C MORNINGDOJISTAR"] = pm(dn & dj, dn & False); R["C EVENINGDOJISTAR"] = pm(ue & False, ue & dj)
        ins = (b(body) > b(avg)) & (body <= avg) & (top <= b(top)) & (bot >= b(bot)) & ((top < b(top)) | (bot > b(bot))); R["C HARAMI"] = np.where(ins, -np.nan_to_num(b(col)), 0).astype(int)
        two = (b(H, 2) < b(H, 3)) & (b(L, 2) > b(L, 3)) & (b(H) < b(H, 2)) & (b(L) > b(L, 2)); up = two & (H < b(H)) & (L < b(L)) & (b(C, 2) <= b(L, 2) + b(near, 2)); dn = two & (H > b(H)) & (L > b(L)) & (b(C, 2) >= b(H, 2) - b(near, 2))
    out, i0, s0 = [], -9, 0
    for i, (x, y) in enumerate(zip(up.tolist(), dn.tolist())):
        if x or y: s0 = 1 if x else -1; i0 = i; out.append(s0)
        elif i <= i0 + 3 and ((s0 > 0 and C[i] > H[i0 - 1]) or (s0 < 0 and C[i] < L[i0 - 1])): out.append(s0); i0 = -9
        else: out.append(0)
    R["C HIKKAKEMOD"] = np.array(out)
    return R


def own(W, m):
    z = np.load(os.path.join(W, "m1.npz")); t, p = z["t"], z["p"]; o = p[:, 0]; g = t // m; s = np.flatnonzero(np.r_[True, np.diff(g) > 0]); e = np.r_[s[1:], len(t)]
    O, C = o[s], p[e - 1, 3]; H, L = np.maximum.reduceat(p[:, 1], s), np.minimum.reduceat(p[:, 2], s); end = (g[s] + 1) * m; R = indicators(O, H, L, C); n = len(C)
    lr = np.r_[np.nan, np.log(C[1:] / C[:-1])]; X = np.full((n, 64), np.nan)
    for k in range(64): X[k:, k] = lr[:n - k]
    with np.errstate(all="ignore"): X = X / np.sqrt((X * X).mean(1))[:, None]
    up = C > O; days = np.unique(t // 1440); res = {}
    for hold in (60, 120, 300):
        i = np.searchsorted(t, end); q = i < len(t); i[~q] = 0; q &= t[i] - end <= 5; j = np.searchsorted(t, t[i] + hold); q &= j < len(t); j[j >= len(t)] = 0; q &= (t[j] - t[i] - hold <= 5) & (t[j] // 1440 == t[i] // 1440) & np.isfinite(X).all(1)
        r = o[j] / o[i] - 1; a, b = t[i], t[j]; yr = (a // 1440).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970

        def book(name, side):
            free, D, N, S = -1, {}, 0, 0.
            for k in np.flatnonzero(q & (side != 0)).tolist():
                if a[k] < free: continue
                free = b[k]; d = int(a[k] // 1440); D[d] = D.get(d, 0.) + side[k] * r[k]; N += 1; S += r[k] ** 2
            if N: v = np.zeros(len(days)); v[np.searchsorted(days, list(D))] = list(D.values()); res[f"{name}|M{m}|{hold}"] = (N, math.sqrt(S / N), v)
        for name, x in R.items(): book("ค " + name, x)
        for K in (1, 2, 3, 4, 6):
            code = np.zeros(n, int)
            for k in range(K): code += np.r_[np.zeros(k, bool), up[:n - k]].astype(int) << k
            A, B = np.zeros(n), np.zeros(n)
            for y in range(2013, 2021):
                tr_ = q & (yr < y); c = np.array([(tr_ & (code == u)).sum() for u in range(2 ** K)]); f = np.array([r[tr_ & (code == u)].sum() for u in range(2 ** K)]) / np.sqrt(np.maximum(c, 1)); od = np.argsort(-np.abs(f)); h = np.abs(f[od[min(int((np.cumsum(c[od]) / c.sum() < .1).sum()), 2 ** K - 1)]]); w = q & (yr == y); A[w] = np.sign(f[code[w]]); B[w] = A[w] * (np.abs(f[code[w]]) >= h)
            book(f"ก k={K} ทุกครั้ง", A.astype(int)); book(f"ก k={K} แรงสุด", B.astype(int))
        if m >= 15:
            A, B = np.zeros(n), np.zeros(n)
            for y in range(2013, 2021):
                tr_ = q & (yr < y); G = X[tr_]; M = G.T @ G; be = np.linalg.solve(M + np.eye(64) * np.trace(M) / 64, G.T @ r[tr_]); w = q & (yr == y); v = X[w] @ be; A[w] = np.sign(v); B[w] = np.sign(v) * (np.abs(v) >= np.quantile(np.abs(G @ be), .9))
            book("ข ทุกครั้ง", A.astype(int)); book("ข แรงสุด", B.astype(int))
    k = list(res); np.savez(os.path.join(W, f"own_{m}.npz"), name=np.array(k), N=np.array([res[x][0] for x in k]), S=np.array([res[x][1] for x in k]), D=np.array([res[x][2] for x in k]).T, span=(t[-1] - t[0]) / 1440 / 365.25); print("TF", m, "แท่ง", n, "ช่อง", len(k))


def line(S, N, years):
    """เส้นรอด: โอกาสล้าง $100 ใน 5 ปีไม่เกิน 2% (เดินสุ่มมีแนวโน้ม) และกำไรปีละ $132.5"""
    s, n = S * PRICE, N / years * 5; T = s * math.sqrt(n)
    def ruin(k): m = k * s; return Phi((-100 - m * n) / T) + math.exp(-2 * m * 100 / s ** 2) * Phi((-100 + m * n) / T)
    a, b = 0., 2.
    for _ in range(80): c = (a + b) / 2; a, b = (a, c) if ruin(c) < .02 else (c, b)
    return max(b + COST / s, YEAR / (N / years * s))


def matrix(src, W, scripts, lib):
    sys.path[:0] = [lib, scripts]; import in1_path as Q
    t, P = Q.load(src); n, D, N, S = Q.cells(t, P); np.savez(os.path.join(W, "full.npz"), name=np.array(n), D=D, N=N, S=S, span=(t[-1] - t[0]) / 1440 / 365.25); print(D.shape, n[:2], n[-2:])


def full(W):
    z = np.load(os.path.join(W, "full.npz")); n, D, N, S = [z[k] for k in ("name", "D", "N", "S")]; c = np.array([x[0] == "ค" for x in n]); years = float(z["span"]) - ~c; need = np.array([line(s, k, y) for s, k, y in zip(S, N, years)]); g = D.sum(0) / N / S; se = np.sqrt((D ** 2).sum(0)) / N / S
    return n, D, N, S, need, c, g, se


def maxt(D, rng, B, block=1):
    U = D / np.sqrt((D ** 2).sum(0)); k = np.arange(len(D)) // block; o = []
    for _ in range(0, B, 250): o.append(np.abs(np.where(rng.random((250, k[-1] + 1)) < .5, -1., 1.)[:, k] @ U).max(1))
    return np.concatenate(o)


def seeds(W):
    n, D, N, S, need, c, g, se = full(W); v = np.where(c, np.abs(g), g); r = (need - v) / se; o = np.argsort(r); tem = [i for i, x in enumerate(n) if "TEMA14" in x and "M5 " in x and x.endswith(" 60")]; print("ช่อง", len(n), "· TEMA14 =", [str(n[i]) for i in tem]); tem = tem[0]
    print("ค่าวิกฤตที่ทำให้ช่องเปลี่ยนจากปิดเป็นค้าง (15 ช่องแรก):"); [print(f"  {r[i]:.3f} {n[i]} · ไม้ {N[i]} · เส้น {need[i]:.3f}") for i in o[:15]]
    for lab, B, bl, S_ in (("รายวัน 2,000", 2000, 1, range(10)), ("รายวัน 20,000", 20000, 1, (991,)), ("ทีละ 5 วัน 2,000", 2000, 5, range(3)), ("ทีละ 21 วัน 2,000", 2000, 21, range(3))):
        q, k, p = [], [], []
        for s in S_: M = maxt(D, np.random.default_rng([777, s, bl]), B, bl); x = np.quantile(M, .95); q.append(x); k.append(int((r <= x).sum())); p.append((1 + (M >= abs(g[tem] / se[tem])).sum()) / (len(M) + 1))
        print(f"{lab} · {len(q)} ชุด: ค่าวิกฤต {min(q):.3f}–{max(q):.3f} · ค้าง {min(k)}–{max(k)} ช่อง · p ของ TEMA14 {min(p):.4f}–{max(p):.4f}", flush=True)
    x = v / need; i = int(np.argmax(x)); print("ช่องที่ g ถึงเส้น:", int((v >= need).sum()), "· ใกล้เส้นที่สุด", n[i], round(float(x[i]), 3)); u = S * PRICE; raw = v * u; h = 4.17 * se * u; i = np.argsort(-raw)[:3]; print("ก่อนต้นทุนต่อไม้สูงสุด (เลือกหลังเห็นผล):", [(str(n[k]), round(float(raw[k]), 2), int(N[k])) for k in i]); print("ช่องที่ค่ากลางเกิน $0.39:", int((raw > COST).sum()), "· ขอบล่างเกิน $0.39:", int((raw - h > COST).sum()), "· ขอบบนเกิน $0.39:", int((raw + h > COST).sum())); print("TEMA14 $ ต่อไม้", round(float(raw[tem]), 3), "ช่วง", round(float(raw[tem] - h[tem]), 3), round(float(raw[tem] + h[tem]), 3))


def boot(W):
    """ค่าวิกฤตอีกวิธี: สุ่มวันซ้ำ (bootstrap-t) ไม่สมมติว่าผลสมมาตรรอบศูนย์ · ความผันผวนต่อไม้คงที่"""
    n, D, N, S, need, c, g, se = full(W); rng = np.random.default_rng(4242); T = len(D); m = D.sum(0); sd = np.sqrt((D ** 2).sum(0) - m ** 2 / T); M = []; D2 = D ** 2
    for _ in range(8): w = rng.multinomial(T, np.full(T, 1 / T), 250).astype(float); a = w @ D; M.append(np.abs((a - m) / np.sqrt(np.maximum(w @ D2 - a ** 2 / T, 1e-30))).max(1))
    x = np.quantile(np.concatenate(M), .95); half = x * sd / N / S; v = np.where(c, np.abs(g), g); k = v + half >= need; print(f"สุ่มวันซ้ำ: ค่าวิกฤตสองฝั่ง {x:.3f} · ค้าง {int(k.sum())} จาก {len(n)} ช่อง · p ต่ำกว่า .05: {int((np.abs(m) / sd > x).sum())} ช่อง"); [print("  ค้าง", n[i], int(N[i]), f"g {g[i]:+.3f} ครึ่งช่วง {half[i]:.3f} เส้น {need[i]:.3f}") for i in np.flatnonzero(k)[:60]]


def cmp(W, path):
    ref = {}
    for l in open(path, encoding="utf-8"):
        m = re.match(r"(.+?) · ([\d,]+) ไม้ · แกว่ง ([\d.]+) bp · เส้น ([\d.]+) · จับได้ [\d.]+ · g (\S+) \[(\S+), (\S+)\] p (\S+) · (ปิด|ยังบอกไม่ได้|ผ่าน)", l)
        if m: ref[m[1]] = (int(m[2].replace(",", "")), *[float(m[k]) for k in range(3, 9)], m[9])
    print("ช่องใน in1_test.out", len(ref)); crit = float(np.quantile(maxt(np.load(os.path.join(W, "full.npz"))["D"], np.random.default_rng(31337), 10000), .95)); print(f"ค่าวิกฤตของผู้ตรวจ {crit:.3f} (เลขสุ่มของผู้ตรวจ บนเมทริกซ์ของ in1_path)"); tot = bad = same = 0; diff = []; show = []; miss = []
    for tf in (5, 15, 60, 240):
        z = np.load(os.path.join(W, f"own_{tf}.npz")); D = z["D"]
        for i, nm in enumerate(z["name"].tolist()):
            base, M, hold = nm.split("|"); part, body = base.split(" ", 1); hit = [k for k in ref if k[0] == part and re.search(rf"(?<![\w]){M}(?!\d)", k) and re.search(rf"ถือ {hold}(?!\d)", k) and all(re.search(r"(?<![\w>/+])" + re.escape(w) + r"(?![\w>/+])", k) for w in body.split())]
            N, S = int(z["N"][i]), float(z["S"][i]); years = float(z["span"]) - (part != "ค")
            if len(hit) != 1: miss.append((nm, N, len(hit))); continue
            R = ref[hit[0]]; g, se = D[:, i].sum() / N / S, math.sqrt((D[:, i] ** 2).sum()) / N / S; need = line(S, N, years); v = abs(g) if part == "ค" else g; w = "ผ่าน" if v >= need and abs(g) / se > crit else "ปิด" if v + crit * se < need else "ยังบอกไม่ได้"; tot += 1; ok = N == R[0] and abs(g - R[3]) < .00051; same += ok; bad += w != R[7]; diff.append((abs(g - R[3]), abs(N - R[0]) / R[0], abs(need - R[2])))
            if R[7] != "ปิด" or "TEMA" in nm or part != "ค" and tf == 60 and hold == "60" or not ok or w != R[7]: show.append(f"{'ตรง' if ok and w == R[7] else 'ต่าง'} · {hit[0]} · ไม้ {N}/{R[0]} · แกว่ง {S * 1e4:.1f}/{R[1]} · g {g:+.3f}/{R[3]:+.3f} · ช่วง [{g - crit * se:+.3f}, {g + crit * se:+.3f}]/[{R[4]:+.3f}, {R[5]:+.3f}] · เส้น {need:.3f}/{R[2]:.3f} · {w}/{R[7]}")
    print("รูปแบบ: ของผู้ตรวจ/ของ in1_test"); print("\n".join(show)); d = np.array(diff); print("จับคู่ไม่ได้", len(miss), miss[:40]); print(f"เทียบ {tot} ช่อง · จำนวนไม้และ g ตรงทุกหลักที่พิมพ์ {same} · คำตัดสินต่าง {bad} · g ต่างมากสุด {d[:, 0].max():.4f} · จำนวนไม้ต่างมากสุด {d[:, 1].max():.2%} · เส้นต่างมากสุด {d[:, 2].max():.4f}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); x = sys.argv[1:]; F = dict(load=load, own=lambda W, m: own(W, int(m)), matrix=matrix, seeds=seeds, boot=boot, cmp=cmp)
    if not x or x[0] not in F: raise SystemExit(__doc__)
    F[x[0]](*x[1:])
