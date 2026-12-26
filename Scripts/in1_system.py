#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""in1_system — ใบ IN-1 ชั้น 2: ใส่ stop และต้นทุนจริงให้ไม้ของช่องที่ผ่านชั้น 1 แล้วเขียนไฟล์ให้ goal_measure.py (XAUUSD M1 · sim)
stop = ค่าน้อยกว่าระหว่าง K × ความผันผวน M1 24 ชั่วโมงล่าสุด × √เวลาถือ กับ $15 ที่ PRICE · ไม่ข้ามไม้เพราะ stop กว้าง · ไม่มีเป้ากำไร
ชน stop เมื่อราคากลางถึง stop หักครึ่ง spread · ปิดที่ราคาแย่กว่าระหว่างราคานั้นกับราคาเปิดของนาทีที่ชน แล้วหักระยะที่ราคาทะลุ stop ซึ่งสุ่มจากที่วัดจาก tick (Research/need_accuracy/in1_slip.csv) เลขสุ่มผูกกับนาทีเข้า จึงได้ผลเดิมทุกครั้ง
usage: in1_system.py --selftest | shape <โฟลเดอร์ M1>   (shape = วัดค่า K จากระยะที่ราคาไปถึง รายงานฝั่งที่มากกว่าเท่านั้น จึงไม่เห็นทิศ)"""
import csv, os, sys
from datetime import datetime, timedelta
import numpy as np
import in1_path as Q
K, CAP, VOLN, OPP_K, OPP_DAYS, OPP_HOLD, LOT = 2.0, 15.0, 1440, 3.0, 20, 60, .01   # K จาก shape (26 ธ.ค. 2026): ค่าน้อยสุดที่แตะฝั่งใดฝั่งหนึ่งไม่เกิน 10% ทั้งสามเวลาถือ
KGRID = (1.5, 2., 2.5, 3., 3.5, 4.)
iso = lambda m: (datetime(1970, 1, 1) + timedelta(minutes=int(m))).strftime("%Y-%m-%dT%H:%M:%S")


def spread(path=None):
    p = path or os.path.join(Q.ROOT, "Research", "need_accuracy", "db1_cost.csv"); r = {int(x["hour"]): float(x["spread"]) for x in csv.DictReader(open(p, encoding="utf-8"))}
    assert sorted(r) == list(range(24)) and min(r.values()) > 0; return np.array([r[h] for h in range(24)])


def slip(path=None):
    """ระยะที่ราคาทะลุ stop (bp) ที่ระดับ 0 ถึง 1"""
    p = path or os.path.join(Q.ROOT, "Research", "need_accuracy", "in1_slip.csv"); q = np.array([float(x["bp"]) for x in csv.DictReader(open(p, encoding="utf-8"))]); assert len(q) == 1001 and q[0] >= 0 and (np.diff(q) >= 0).all(); return q


def vol(P):
    """ความผันผวนต่อนาที (สัดส่วน) จาก VOLN แท่ง M1 ก่อนแถวนั้น"""
    r = np.r_[0., np.diff(np.log(P[3]))]; s = np.cumsum(np.r_[0., r * r]); n = len(r); i = np.arange(n); v = np.full(n, np.nan); k = i >= VOLN + 1; v[k] = np.sqrt((s[i[k]] - s[i[k] - VOLN]) / VOLN); return v


def trades(t, P, a, z, side, hold, K, price, cost, sl=np.zeros(1001)):
    """ทีละไม้จากทุกสัญญาณ: ไม้ก่อนปิดแล้ว (ครบเวลาหรือชน stop) จึงรับสัญญาณถัดไป → แถวไม้ (เข้า, ออก, ฝั่ง, pnl, worst, cost, stop, ราคาเข้า) เป็นดอลลาร์ที่ราคาเข้า ต่อ 1 ออนซ์"""
    v = vol(P); i, j = np.searchsorted(t, a), np.searchsorted(t, z); out = []; free = -1
    for i, j, s in zip(i.tolist(), j.tolist(), side.tolist()):
        if t[i] < free or not v[i] > 0: continue
        e = P[0][i]; c = cost[t[i] // 60 % 24]; half = c / 2 * e / price; dist = min(K * v[i] * hold ** .5, CAP / price) * e
        bad = e - P[2][i:j] if s > 0 else P[1][i:j] - e; h = np.flatnonzero(bad >= dist - half); x = j; mv = s * (P[0][j] - e)
        if len(h): x = i + int(h[0]); mv = min(-(dist - half), s * (P[0][x] - e)) - np.interp(int(t[i]) * 2654435761 % 2 ** 32 / 2 ** 32, np.linspace(0, 1, 1001), sl) * e / 1e4; adv = max(-mv, 0.)
        else: adv = max(float(bad.max()), -mv, 0.)
        free = t[x] + (1 if len(h) else 0); out.append((t[i], free, int(s), mv - c, adv + c, c, dist, e))
    return out


def chances(t, P, tr, hold=OPP_HOLD, start=0):
    """โอกาส = แท่ง 5 นาทีที่ขยับ ≥ 3 เท่าของค่ากลางชั่วโมงเดียวกันใน 20 วันก่อน · ยาว 60 นาที ไม่ซ้อนกัน · ฝั่ง = ทิศที่เกิดจริงใน 60 นาทีถัดมา · นับตั้งแต่นาที start (ข้อมูลก่อนนั้นใช้หาค่ากลางเท่านั้น)"""
    end, bo, _, _, bc, _ = Q.bars(t, P, 5); mv = np.abs(bc / bo - 1); day, hr = (end - 5) // 1440, (end - 5) // 60 % 24; a, z, r = Q.fills(t, P[0], end, OPP_HOLD); late = ~np.isfinite(Q.fills(t, P[0], end, hold)[2]); free = -1; hist = {h: [] for h in range(24)}; out = []
    T0 = np.array([x[0] for x in tr]); T1 = np.array([x[1] for x in tr]); f = np.flatnonzero(np.r_[True, (np.diff(day) != 0) | (np.diff(hr) != 0)]); g = np.r_[f[1:], len(day)]
    for u, w in zip(f.tolist(), g.tolist()):
        q = hist[hr[u]]
        if len(q) >= OPP_DAYS:
            m = np.median(np.concatenate(q[-OPP_DAYS:]))
            for k in (np.flatnonzero(mv[u:w] >= OPP_K * m) + u).tolist() if m > 0 else ():
                if not np.isfinite(r[k]) or a[k] < max(free, start): continue
                free = z[k]; b = np.searchsorted(T0, a[k], "right") - 1; held = b >= 0 and T1[b] > a[k]; out.append((a[k], z[k], 1 if r[k] >= 0 else -1, "" if held or ((T0 >= a[k]) & (T0 < z[k])).any() else "เวลาถือเลยเวลาตลาดปิด" if late[k] else "กติกาไม่มีสัญญาณในช่วงนี้"))
        q.append(mv[u:w]); hist[hr[u]] = q[-OPP_DAYS:]
    return out


def write(folder, tr, op):
    os.makedirs(folder); w = lambda n: csv.writer(open(os.path.join(folder, n), "w", encoding="utf-8", newline=""))
    x = w("trades.csv"); x.writerow("entry exit side pnl worst cost stop price lot".split()); x.writerows([iso(r[0]), iso(r[1]), r[2]] + [f"{v:.6f}" for v in r[3:]] + [LOT] for r in tr)
    x = w("opps.csv"); x.writerow("start end side why".split()); x.writerows([iso(r[0]), iso(r[1]), r[2], r[3]] for r in op)


def shape(folder, price):
    t, P = Q.load(folder); v = vol(P); end = Q.bars(t, P, 60)[0]; print("[SIM-SEARCH 2012–2020] ระยะที่ราคาไปถึง · ฝั่งที่มากกว่า ไม่บอกว่าฝั่งใด")
    for hold in Q.HOLDS:
        a, z, r = Q.fills(t, P[0], end, hold); ok = np.isfinite(r); a, z = a[ok], z[ok]; i, j = np.searchsorted(t, a), np.searchsorted(t, z); k = v[i] > 0; i, j = i[k], j[k]; e = P[0][i]; u = v[i] * hold ** .5 * e
        up = np.array([P[1][p:q].max() for p, q in zip(i, j)]) - e; dn = e - np.array([P[2][p:q].min() for p, q in zip(i, j)]); T = {c: max((up >= c * u).mean(), (dn >= c * u).mean()) for c in KGRID}; best = next((c for c in KGRID if T[c] <= .10), None)
        print(f"ถือ {hold}: {len(i)} ครั้ง · แตะ " + " ".join(f"{c}:{T[c]:.1%}" for c in KGRID) + f" · K = {best} · ระยะกลาง ${np.median(best * u / e) * price:.2f} · ชนเพดาน ${CAP:.0f} {np.mean(best * u / e * price > CAP):.0%} ของครั้ง · แตะ stop จริง {max((up >= np.minimum(best * u, CAP / price * e)).mean(), (dn >= np.minimum(best * u, CAP / price * e)).mean()):.1%}")


def selftest():
    import tempfile
    rng = np.random.default_rng(2); t, P = Q.world(rng, 60); cost = np.full(24, .4); i = 5000; P = P.copy(); a, z = np.array([t[i]]), np.array([t[i + 60]]); price = 1500.; lo = P[2].copy()
    v = vol(P)[i]; r = np.diff(np.log(P[3])); assert abs(v - np.sqrt((r[i - 1 - VOLN:i - 1] ** 2).mean())) < 1e-15, "ใช้แท่งก่อนเข้าเท่านั้น"
    W = P.copy(); W[1:3, i:i + 61] = W[0, i]; W[0, i:i + 61] = W[0, i]; W[3, i:i + 61] = W[0, i]; e = W[0, i]; x = trades(t, W, a, z, np.array([1]), 60, 3., price, cost)[0]; assert abs(x[3] + .4) < 1e-9 and x[1] == z[0] and abs(x[4] - .4) < 1e-9, "ราคานิ่ง = เสียต้นทุนพอดี"
    d = x[6]; assert abs(d - min(3 * v * 60 ** .5, .01) * e) < 1e-9; half = .2 * e / price; Y = W.copy(); Y[2, i + 7] = e - d + half - 1e-6; x = trades(t, Y, a, z, np.array([1]), 60, 3., price, cost)[0]; assert abs(x[3] + d - half + .4) < 1e-9 and x[1] == t[i + 7] + 1, "ชน stop ฝั่งซื้อ"
    Y = W.copy(); Y[2, i + 7] = e - d + half + 1e-6; assert trades(t, Y, a, z, np.array([1]), 60, 3., price, cost)[0][1] == z[0], "ห่างนิดเดียวไม่ชน"; Y = W.copy(); Y[:4, i + 9] = e + 2 * d; x = trades(t, Y, a, z, np.array([-1]), 60, 3., price, cost)[0]; assert abs(x[3] + 2 * d + .4) < 1e-9, "กระโดดข้าม stop ฝั่งขาย ปิดที่ราคาเปิด"
    Y = W.copy(); Y[2, i + 7] = e - 2 * d; m = np.array([0, 5, 8, 30]); x = trades(t, Y, t[i] + m, t[i] + m + 60, np.array([1, 1, -1, 1]), 60, 3., price, cost); assert [int(r[0] - t[i]) for r in x] == [0, 8], "หลังชน stop รับสัญญาณแรกที่มาถัดไป และข้ามระหว่างถือ"
    x = trades(t, W, a, z, np.array([1]), 60, 99., 4000., cost)[0]; assert abs(x[6] - CAP / 4000 * e) < 1e-9, "เพดาน $15"
    end, *_ = Q.bars(t, P, 60); a, z, r = Q.fills(t, P[0], end, 60); k = np.isfinite(r) & (end > t[3000]); tr = trades(t, P, a[k][::3], z[k][::3], np.where(np.arange(k.sum())[::3] % 2, 1, -1), 60, 3., 4132., cost); op = chances(t, P, tr); assert len(tr) > 100 and len(op) > 5 and all(op[n][1] <= op[n + 1][0] for n in range(len(op) - 1))
    A, B_ = trades(t, P, *(lambda u: (t[u], t[u] + 60))(np.arange(2000, 40000, 97)), np.ones(392, int), 60, 1., price, cost), trades(t, P, *(lambda u: (t[u], t[u] + 60))(np.arange(2000, 40000, 97)), np.ones(392, int), 60, 1., price, cost, np.linspace(0, 10, 1001))
    d = np.array([(x[3] - y[3]) / x[7] * 1e4 for x, y in zip(A, B_)]); hit = d > 1e-9; early = np.array([x[1] - x[0] < 60 for x in A]); assert [x[:3] for x in A] == [x[:3] for x in B_] and (np.abs(d[~hit]) < 1e-9).all() and not (early & ~hit & (d != 0)).any() and hit.sum() > 30 and (early <= hit).mean() > .98 and abs(d[hit].mean() - 5) < 1 and all(y[4] >= x[4] for x, y in zip(A, B_)), "หักระยะทะลุเฉพาะไม้ที่ชน stop และเฉลี่ยตรงตาราง"
    late = chances(t, P, tr, 60, int(t[40000])); assert late and min(x[0] for x in late) >= t[40000] and len(late) < len(op), "กรองวันเริ่ม"
    cut = chances(t[:60000], P[:, :60000], tr); last = t[60000 - 1] - 1440; assert [x for x in cut if x[0] < last] == [x for x in op if x[0] < last], "โอกาสต้องไม่ขึ้นกับข้อมูลหลังจากนั้น"
    f = os.path.join(tempfile.mkdtemp(), "o"); write(f, tr, op); sys.path.insert(0, Q.HERE); import goal_measure as G; rows = G.read(os.path.join(f, "trades.csv"), G.COLS); assert len(rows) == len(tr) and len(G.read(os.path.join(f, "opps.csv"), ("start", "end", "side", "why"))) == len(op); print("ไม้", len(tr), "โอกาส", len(op)); print("SELFTEST PASS")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); x = sys.argv[1:]
    if x == ["--selftest"]: selftest()
    elif len(x) == 2 and x[0] == "shape": shape(x[1], 4132.477)
    else: raise SystemExit(__doc__)
