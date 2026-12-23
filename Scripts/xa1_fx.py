#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xa1_fx — card XA-1: ค่าเงินระหว่างวัน (EURUSD USDJPY) บอกทิศทองจนถึงสิ้นวันเพิ่มจากตัวแปรของทองเองไหม (SEARCH 2012–2020 · sim)
เหตุการณ์ ผล exit null = DE-1 · การหักตัวแปรของทอง = สัมประสิทธิ์จาก 250 วันก่อนหน้า (rest) · สามช่วงของวัน = nl2_windows
usage: xa1_fx.py --selftest | prep <out.npz> <csv.gz…> | clock <fx.npz> <m1.csv…> | cover <fx.npz> <de1 npz…> | world <out.npz> <seed> <worlds> | sum <npz…> | power <fx.npz> <de1 npz…> | test <fx.npz> <out.txt> <de1 npz…>
clock และ cover ใช้เฉพาะผลที่เกิดพร้อมกันและจำนวนเหตุการณ์ · power ไม่พิมพ์ t เครื่องหมาย หรือช่องที่เด่น · test ต้องมีบรรทัด XA1-FREEZE ใน card และยังไม่มีไฟล์ผล"""
import gzip, os, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nl2_windows as N2
import numpy as np
N1, D = N2.N1, N2.D; CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_XA1_intraday_fx.md"); SEED = 20270105; SYM = ("EURUSD", "USDJPY"); OPEN0, STALE, LAG = 60, 5, 120; MINW, NPOW, COVER = 1000, 20000, .95; BE = N2.BE; W3 = [w for w, _ in N2.WINS]
FEAT = [f"{s} {k}" for s in SYM for k in ("60 นาที", "ตั้งแต่ 01:00")]; CELLS = [(w, f) for w in W3 for f in FEAT]; NF = len(FEAT); EET = ZoneInfo("EET"); BETA = (.5, -.4); RHO = .05; NLEAK = 4000


def server(u):
    """นาที UTC ตั้งแต่ 1970 → นาทีของ server (EET ตามเวลาออมแสงยุโรป เหมือนไฟล์ทอง)"""
    h, i = np.unique(u // 60, return_inverse=True); off = np.array([int(datetime.fromtimestamp(int(x) * 3600, timezone.utc).astimezone(EET).utcoffset().total_seconds()) // 60 for x in h]); return u + off[i]


def prep(out, files):
    o = {}
    for s in SYM:
        R = [r.split(",") for f in sorted(files) if os.path.basename(f).startswith(s) for r in gzip.open(f, "rt", encoding="utf-8").read().splitlines()[1:]]; t = np.array([f"{r[0][6:10]}-{r[0][:2]}-{r[0][3:5]}T{r[0][11:16]}" for r in R], "M8[m]").astype(np.int64); p = np.array([(float(r[4]) + float(r[8])) / 2 for r in R]); u, i = np.unique(t, return_index=True); t2, p2 = server(u), np.log(p[i]); j = np.argsort(t2, kind="stable"); t2, p2 = t2[j], p2[j]; k = np.r_[np.diff(t2) > 0, True]; o[s + "_t"], o[s + "_p"] = t2[k], p2[k]          # ชั่วโมงซ้ำตอนเลิกเวลาออมแสง (อาทิตย์ 03:00) เก็บแท่งหลัง
        print(f"{s}: {len(R)} แถว · นาทีซ้ำ {len(R) - len(u)} · {u.astype('M8[m]')[0]} ถึง {u.astype('M8[m]')[-1]} UTC · ผลตอบแทนนาทีเดียวใหญ่สุด {np.abs(np.diff(p2[k]))[np.diff(t2[k]) == 1].max() * 100:.2f}%")
    np.savez(out, **o)


def at(t, p, q):
    """ราคาที่รู้ ณ เวลา q: close ของแท่งล่าสุดที่จบไม่เกิน q (แท่งเริ่มที่ ≤ q−1) · เก่ากว่า STALE นาที = ไม่มีค่า"""
    i = np.searchsorted(t, q - 1, "right") - 1; ok = (i >= 0) & (q - 1 - t[np.maximum(i, 0)] <= STALE); return np.where(ok, p[np.maximum(i, 0)], np.nan)


def feats(Z, dts):
    """(วัน, 16 ชั่วโมง, 4)"""
    d = np.array(dts, "M8[D]").astype(np.int64)[:, None] * 1440; q = d + np.array(D.DAY)[None] * 60; X = []
    for s in SYM: t, p = Z[s + "_t"], Z[s + "_p"]; now = at(t, p, q); X += [now - at(t, p, q - 60), now - at(t, p, d + OPEN0)]
    return np.stack(X, -1)


def m1(files): L = [r.split("\t") for f in files for r in open(f, encoding="utf-8").read().splitlines()]; return np.array([r[0].replace(".", "-") + "T" + r[1][:5] for r in L], "M8[m]").astype(np.int64), np.log(np.array([float(r[5]) for r in L]))


def lags(t, p, u, v):
    """|corr| ของผลตอบแทนนาทีเดียวกัน ทองเทียบค่าเงินที่เลื่อน −LAG..LAG นาที"""
    a, n = min(t[0], u[0]), max(t[-1], u[-1]) + 1; G, F = np.full(n - a, np.nan), np.full(n - a, np.nan); G[t - a], F[u - a] = p, v; g, f = np.diff(G), np.diff(F); o = []
    for k in range(-LAG, LAG + 1): x, y = (g[LAG:-LAG], f[LAG + k:len(f) - LAG + k]); m = np.isfinite(x) & np.isfinite(y); o.append(abs(np.corrcoef(x[m], y[m])[0, 1]) if m.sum() > 1000 else np.nan)
    return np.array(o)


def clock(fx, files):
    Z = np.load(fx); t, p = m1(files); bad = 0; cut = lambda x, y, s: ((lambda d: ((d.astype("M8[Y]").astype(int) + 1970) == y) & (np.isin(d.astype("M8[M]").astype(int) % 12 + 1, (4, 5, 6, 7, 8, 9)) == s))(x.astype("M8[m]")))
    for y in range(2012, 2021):
        row = []
        for s, n in ((False, "หนาว"), (True, "ร้อน")):
            for q in SYM: u, v = Z[q + "_t"], Z[q + "_p"]; a, b = cut(t, y, s), cut(u, y, s); c = lags(t[a], p[a], u[b], v[b]); k = int(np.nanargmax(c)) - LAG; bad += q == "EURUSD" and k != 0; row.append(f"{n} {q} เลื่อน {k:+d} ({c[k + LAG]:.2f} · ที่ ±60: {max(c[LAG - 60], c[LAG + 60]):.2f})")
        print(y, " · ".join(row))
    print(f"[clock] {'PASS' if not bad else 'FAIL'}"); return 1 if bad else 0


def cover(fx, files):
    X = D.load(files); F = feats(np.load(fx), X["dts"]); ev = np.isfinite(X["P"][:, N2.K:]).all(2); ok = np.isfinite(F).all(2); bad = 0
    for y in np.unique(X["yr"]): m = X["yr"] == y; c = (ok & ev)[m].sum() / ev[m].sum(); bad += c < COVER; print(f"{y}: เหตุการณ์ {int(ev[m].sum())} · มีค่าเงินครบ {c:.4f}")
    print(f"[cover] {'PASS' if not bad else 'FAIL'}"); return 1 if bad else 0


def rest(Q, Z, win=D.WIN):
    """หักส่วนเชิงเส้นของคะแนนทอง Z (และค่าคงที่) ออกจาก Q ด้วยสัมประสิทธิ์จาก win วันก่อนหน้า · เหมือน nl1_pairs.rest แต่ไม่ใช้ประวัติทั้งหมด เพราะความสัมพันธ์ทองกับค่าเงินเปลี่ยนตามเวลา"""
    m = (Q != 0).any(2)[..., None]; W = np.concatenate([np.ones(Z.shape[:2] + (1,)), Z], 2) * m; S = [np.concatenate([np.zeros((1,) + v.shape[1:]), np.cumsum(v, 0)]) for v in (np.einsum("dsi,dsj->dij", W, W), np.einsum("dsi,dsk->dik", W, Q), m.any(1)[:, 0].astype(float))]; O = np.zeros_like(Q)
    for d in range(1, len(Q)):
        G, C, n = (v[d] - v[max(0, d - win)] for v in S)
        if n >= D.WARM: O[d] = np.where(Q[d] != 0, Q[d] - W[d] @ np.linalg.solve(G + 1e-6 * np.eye(W.shape[2]) * n, C), 0)
    return O


def resid(F, X):
    """คะแนนของค่าเงิน หักส่วนเชิงเส้นของคะแนนทอง 17 ตัวแปรในช่วงเดียวกัน (สัมประสิทธิ์จาก 250 วันก่อนหน้า) · ช่องที่ทองไม่มีเหตุการณ์ = ไม่มีค่า"""
    F = np.where(np.isfinite(X).all(2)[..., None] & np.isfinite(F).all(2)[..., None], F, np.nan); Z, Q = D.trail(X), D.trail(F); return Z, [rest(Q[:, s], Z[:, s]) for _, s in N2.WINS]


def code(): return D.sha((N2.code() + D.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n"))).encode())
def freeze_line(fx, files): return "XA1-FREEZE sha256 " + D.sha((code() + D.sha(open(fx, "rb").read()) + D.freeze_line(files)).encode())
def prepare(fx, files): X = D.load(files); y = (X["P"][..., 0] - X["P"][..., 1]) / X["R"][:, None]; return X, resid(feats(np.load(fx), X["dts"]), X["X"])[1], np.where(np.isfinite(y), y, 0)
def found(A, y, g): T, _ = N2.parts(A, y); return D.pval(D.null(T, g, 1000), D.tstat(T)).min()


SCEN = (("p0", "ค่าเงินขยับพร้อมทอง ไม่มีอะไรนำ"), ("p1", f"ทองทำนายตัวเองได้ (posrange และ ret60 corr {RHO})")); INJ = (("06–11", 0), ("12–16", 1), ("17–21", 2))


def world(path, seed, W):
    import de1_price_world as PW
    P = {k: [] for k, _ in SCEN}; H = []
    for w in range(W):
        g = np.random.default_rng([seed, w]); X, _E, Q, R, (o, h, l, c, fri, J, a, end) = PW.world(g, 1, .02); y = (Q[..., 0] - Q[..., 1]) / R[:, None]; y = np.where(np.isfinite(y), y, 0); r = np.diff(np.c_[o[J, :1], c[J]], axis=1); r = r / r.std(1, keepdims=True); F = []
        for b in BETA: b = (b - np.sign(b) * min(abs(b), .5) * (1 - np.cos(np.pi * np.arange(len(J)) / len(J))) / 2)[:, None]; s = np.c_[np.zeros(len(J)), np.cumsum(b * r + np.sqrt(1 - b * b) * g.normal(size=r.shape), 1)]; i = np.array(D.DAY) * 60 - PW.T0; F += [s[:, i] - s[:, i - 60], s[:, i]]          # s[:, k] = ระดับหลังแท่งที่ k จบ = เวลา 01:00 + k นาที
        Z, A = resid(np.stack(F, -1), X); P["p0"].append(found(A, y, g)); v = y.copy()
        for n in ("posrange", "ret60"):
            for q, s in N2.WINS: v = N2.put(v, q, Z[:, s, D.NAMES.index(n)], RHO)
        P["p1"].append(found(A, v, g)); T, N = N2.parts(A, y); det = N2.detect(T, N, D.null(T, g, 1000)); H.append([found(A, N2.put(y, q, A[W3.index(q)][..., j], det[W3.index(q) * NF + j]), g) <= D.ALPHA for q, j in INJ])
    np.savez(path, hit=H, code=code(), seed=seed, **P); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]; ok = True
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[xa1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    for k, name in SCEN: p = np.concatenate([z[k] for z in Z]); n = len(p); fa, top = (p <= D.ALPHA).mean(), D.ALPHA + 2 * np.sqrt(D.ALPHA * (1 - D.ALPHA) / n); ok &= n >= MINW and fa <= top; print(f"{name}: พบ {fa:.4f} จาก {n} โลก (เพดาน {top:.4f})")
    h = np.concatenate([z["hit"] for z in Z]).mean(0); ok &= (h >= .8 - 2 * np.sqrt(.16 / n)).all(); print("ใส่สัญญาณค่าเงินที่ corr จับได้: " + " · ".join(f"{q} {FEAT[j]} {x:.3f}" for (q, j), x in zip(INJ, h))); print(f"[xa1] {'PASS' if ok else 'FAIL'}"); return 0 if ok else 1


def leak(A, Z, Y, c, g, n):
    """อัตราพบผิดบนตัวแปรจริง เมื่อผลของทองสลับทั้งวันและทองทำนายตัวเองได้ (posrange และ ret60 corr RHO ทุกช่วง)"""
    hit = 0
    for _ in range(n):
        y = Y * (g.integers(0, 2, (len(Y), 1)) * 2. - 1)
        for k in ("posrange", "ret60"):
            for q, s in N2.WINS: y = N2.put(y, q, Z[:, s, D.NAMES.index(k)], RHO)
        hit += np.abs(D.tstat(N2.parts(A, y)[0])).max() > c
    return hit / n


def power(fx, files):
    """สลับฝั่งทั้งวันแล้วใส่ corr = จุดคุ้มทุนของช่วงทีละช่อง · ด่านการรั่วของทอง: พบผิด ≤ 5% + สอง se"""
    X, A, Y = prepare(fx, files); T, _n = N2.parts(A, Y); g = np.random.default_rng(SEED); c = np.quantile(D.null(T, g, NPOW), 1 - D.ALPHA); good = 0; print(f"[SIM-SEARCH] เกณฑ์ max|t| {c:.3f} ({len(CELLS)} ช่อง) · ไม่ใส่สัญญาณพบ {(D.null(T, g, NPOW) > c).mean():.4f}")
    for w, (n, s) in enumerate(N2.WINS):
        row = []; y = Y[:, N2.K:][:, s]
        for j in range(NF):
            x = A[w][..., j]; m = (x != 0) & (y != 0); G = BE[n] * np.sqrt((y[m] ** 2).mean() / (x[m] ** 2).mean()) * (x ** 2 * m).sum(1); t = T[:, w * NF + j]; hit = 0
            for _ in range(NPOW // 500): S = (g.integers(0, 2, (500, len(t))) * 2. - 1) * t + G; hit += (np.abs(S.sum(1)) > c * np.sqrt((S ** 2).sum(1))).sum()
            row.append(hit / NPOW)
        good += min(row) >= .8; print(f"{n} ที่จุดคุ้มทุน {BE[n]}: " + " · ".join(f"{f} {v:.3f}" for f, v in zip(FEAT, row)) + (" · ตอบได้" if min(row) >= .8 else " · ตอบไม่ได้"))
    top = D.ALPHA + 2 * np.sqrt(D.ALPHA * (1 - D.ALPHA) / NLEAK); fa = leak(A, D.trail(X["X"]), Y, c, g, NLEAK); print(f"การรั่วของทองบนตัวแปรจริง (posrange และ ret60 corr {RHO}): พบผิด {fa:.4f} จาก {NLEAK} ครั้ง (เพดาน {top:.4f}) {'PASS' if fa <= top else 'FAIL'}"); go = good and fa <= top
    print(freeze_line(fx, files) if go else "ไม่ผ่านด่าน = หยุด ไม่ test"); return 0 if go else 1


def test(fx, files):
    X, A, Y = prepare(fx, files); T, N = N2.parts(A, Y); t = D.tstat(T); p = D.pval(D.null(T, np.random.default_rng(SEED), 200000), t); print(f"max|t| = {np.abs(t).max():.3f} · p = {p.min():.5f} · {'พบ' if p.min() <= D.ALPHA else 'ไม่พบ'} (สูงสุดจาก {len(CELLS)} ช่อง · สองด้าน · สลับทั้งวัน 200,000 ครั้ง)")
    for i, q in enumerate(CELLS): y = [T[X["yr"] == k, i].sum() for k in np.unique(X["yr"])]; print(f"{q[0]} {q[1]}: corr {T[:, i].sum() / N[i]:+.4f} (คุ้มทุน {BE[q[0]]}) · t {t[i]:+.2f} · p ปรับแล้ว {p[i]:.4f} · ปีที่เครื่องหมายตรง {sum(np.sign(v) == np.sign(t[i]) for v in y)}/{len(y)}")


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    m = lambda s: int(np.datetime64(s, "m").astype(np.int64)); ok("เวลา server: หนาว +2 ร้อน +3 ตามยุโรป (สัปดาห์ที่สหรัฐเปลี่ยนก่อนยังเป็น +2)", [int(server(np.array([m(a)]))[0]) - m(a) for a in ("2015-01-05T10:00", "2015-07-06T10:00", "2015-03-16T10:00", "2015-10-28T10:00")] == [120, 180, 120, 120])
    t = np.array([10, 11, 12, 20]); p = np.array([1., 2., 3., 4.]); ok("ใช้เฉพาะแท่งที่จบแล้ว · ค่าค้างเกิน 5 นาทีไม่ใช้", np.array_equal(at(t, p, np.array([12, 13, 18, 19, 20, 21, 5])), [2, 3, 3, np.nan, np.nan, 4, np.nan], equal_nan=True))
    g = np.random.default_rng(2); d0 = m("2015-01-05T00:00"); T = np.arange(d0, d0 + 1440); Z = {s + k: v for s in SYM for k, v in (("_t", T), ("_p", np.cumsum(g.normal(0, 1e-4, 1440))))}; F = feats(Z, ["2015-01-05"]); P = Z["USDJPY_p"]; ok("ผลตอบแทน 60 นาทีและตั้งแต่ 01:00 ของคู่และชั่วโมงที่ถูก", F.shape == (1, 16, 4) and np.isclose(F[0, 4, 2], P[599] - P[539]) and np.isclose(F[0, 4, 3], P[599] - P[59]))
    Q = {k: v.copy() for k, v in Z.items()}; Q["EURUSD_p"][600:] += 1; H = feats(Q, ["2015-01-05"]); ok("ราคาหลังเวลาตัดสินใจไม่กระทบค่า", np.array_equal(F[0, :5], H[0, :5]) and not np.array_equal(F[0, 5], H[0, 5]))
    a = np.cumsum(g.normal(size=30000)); b = .5 * a + np.cumsum(g.normal(size=30000)); k = np.arange(30000); ok("หาส่วนต่างเวลาที่ใส่ไว้ 60 นาทีเจอ และ 0 เมื่อไม่เลื่อน", [int(np.nanargmax(lags(k, a, k + s, b))) - LAG for s in (0, 60, -7)] == [0, 60, -7])
    X = g.normal(size=(320, 16, len(D.USE))); F = .6 * X[..., :4] + .8 * g.normal(size=(320, 16, 4)); F[7, 3] = np.nan; Zs, A = resid(F, X); r = lambda x, z: np.corrcoef(x[200:].ravel(), z[200:].ravel())[0, 1]; s = N2.WINS[1][1]; ok(f"หักส่วนของทองแล้วความสัมพันธ์เหลือ {r(A[1][..., 0], Zs[:, s, 0]):+.2f} จาก {r(D.trail(F)[:, s, 0], Zs[:, s, 0]):+.2f}", abs(r(A[1][..., 0], Zs[:, s, 0])) < .08 < .4 < r(D.trail(F)[:, s, 0], Zs[:, s, 0]))
    n = 1800; w = np.cos(np.pi * np.arange(n) / 2338)[:, None, None]; X1 = g.normal(size=(n, 5, len(D.USE))); Q1 = w * X1[..., :1] + g.normal(size=(n, 5, 1)); left = lambda f: max(abs(np.corrcoef(f(Q1, X1)[i:i + 150, :, 0].ravel(), X1[i:i + 150, :, 0].ravel())[0, 1]) for i in (600, 1000, 1400, 1650)); a, b = left(rest), left(N1.rest); ok(f"ความสัมพันธ์กับทองเปลี่ยนตามเวลา: 250 วันเหลือ {a:.2f} แบบประวัติทั้งหมดเหลือ {b:.2f}", a < .25 < b)
    d = 700; W1 = np.c_[np.ones(250 * 5), X1[d - 250:d].reshape(-1, len(D.USE))]; ok("หักทอง = OLS จาก 250 วันก่อนหน้า", np.allclose(rest(Q1, X1)[d], Q1[d] - np.c_[np.ones(5), X1[d]] @ np.linalg.lstsq(W1, Q1[d - 250:d].reshape(-1, 1), rcond=None)[0], atol=1e-4))
    F2 = F.copy(); F2[250:] = 9; ok("คะแนนของวันก่อนหน้าไม่เปลี่ยนเมื่ออนาคตเปลี่ยน", all(np.array_equal(u[:250], v[:250]) for u, v in zip(A, resid(F2, X)[1]))); y = g.normal(size=(320, len(D.SLOTS))); T, _ = N2.parts(A, N2.put(y, "12–16", A[1][..., 1], .25)); ok("สัญญาณที่ใส่อยู่ในช่องที่ถูก", CELLS[int(np.abs(D.tstat(T)).argmax())] == ("12–16", FEAT[1]))
    print(f"[xa1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "prep" and len(f) > 1: prep(f[0], f[1:]); return 0
    if m in ("clock", "cover", "power") and len(f) > 1: return {"clock": clock, "cover": cover, "power": power}[m](f[0], f[1:])
    if m == "world" and len(f) == 3: world(f[0], int(f[1]), int(f[2])); return 0
    if m == "sum" and f: return total(f)
    if m == "test" and len(f) > 2:
        if freeze_line(f[0], f[2:]) not in open(CARD, encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด XA1-FREEZE ของ code + ข้อมูลชุดนี้ใน card"); return 2
        try: out = open(f[1], "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f[0], f[2:])
        finally: sys.stdout = keep; out.close()
        print(open(f[1], encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
