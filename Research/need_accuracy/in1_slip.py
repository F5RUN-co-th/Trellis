#!/usr/bin/env python3
"""in1_slip — ใบ IN-1: ราคาทะลุ stop ไปเท่าไร วัดจาก tick ปี 2012–2020 แบบรวมสองฝั่ง ไม่แยกฝั่ง จึงไม่เห็นทิศ
จำลองเข้าทุกต้นชั่วโมง วาง stop สองฝั่งตามกติกาของ in1_system.py · ส่วนเกิน = tick แรกที่ถึง stop เทียบกับราคาปิดที่ sim ใช้ (แย่กว่าระหว่าง stop กับราคาแรกของนาทีนั้น) เป็น bp ของราคาเข้า
ตั้งไว้ก่อนเห็นเลข: ใช้ระดับ 95% ทุกครั้ง · เปลี่ยนหลังเห็นเลข (ไม่เห็นทิศ): เฉลี่ย 1.3 bp แต่ 95% = 5.6 และมากสุด 152 ค่าเดียวจึงคิดขาดทุนปกติสูงเกินและไม่เห็นหาง → เขียนการกระจายทั้งชุดลง CSV ให้ sim สุ่มต่อไม้
usage: in1_slip.py <โฟลเดอร์ tick> <CSV ผล> | --selftest"""
import os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Scripts")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import in1_system as Y
from in1_path import HOLDS
from r7_lines import PRICE
MIN = 60000


def measure(T, X, cost):
    """T = ms, X = ราคากลาง → แถว (เวลาถือ, ส่วนเกิน bp) ทุกครั้งที่ชน stop และจำนวนครั้งที่ลอง"""
    m = T // MIN; f = np.flatnonzero(np.r_[True, m[1:] != m[:-1]]); t = m[f]; c = X[np.r_[f[1:], len(X)] - 1]; v = Y.vol(np.stack([c] * 4)); out = []; n = 0
    for i in np.flatnonzero(np.r_[False, t[1:] // 60 != t[:-1] // 60]).tolist():
        if not v[i] > 0 or t[i] % 60 > 5: continue
        a = f[i]; e = X[a]; half = cost[t[i] // 60 % 24] / 2 * e / PRICE
        for h in HOLDS:
            if (t[i] + h) // 1440 != t[i] // 1440: continue
            b = np.searchsorted(T, (t[i] + h) * MIN); d = min(Y.K * v[i] * h ** .5, Y.CAP / PRICE) * e - half; q = X[a:b]
            for s in (1, -1):
                n += 1; bad = s * (e - q); k = int(np.argmax(bad >= d))
                if bad[k] < d: continue
                j = f[np.searchsorted(f, a + k, "right") - 1] - a; out.append((h, (bad[k] - max(d, bad[j] if j <= k else d)) / e * 1e4))
    return np.array(out).reshape(-1, 2), n


def year(z):
    path, cost = z; T, X = [], []
    for c in pd.read_csv(path, sep="\t", header=None, names=["t", "b", "a"], dtype={"t": np.int64, "b": np.float64, "a": np.float64}, chunksize=4_000_000): T.append(c.t.to_numpy()); X.append(((c.b + c.a) / 2).to_numpy(np.float32))
    T, X = np.concatenate(T), np.concatenate(X).astype(np.float64); assert (np.diff(T) >= 0).all(), path; return measure(T, X, cost)


def selftest():
    g = np.random.default_rng(1); n = 3000 * 60; T = (np.arange(n) * 1000 + 26280000 * MIN).astype(np.int64); X = 1500 * np.exp(np.cumsum(g.normal(0, 2e-5, n))); cost = np.full(24, .3)
    r, k = measure(T, X, cost); assert len(r) > 5 and k > 60 and (r[:, 1] >= 0).all() and r[:, 1].max() < 2, (len(r), k, r[:, 1].max())
    Z = X.copy(); Z[2000 * 60 + 30:] *= .98; q, _ = measure(T, Z, cost); assert q[:, 1].max() > 50, "ราคากระโดดกลางนาทีต้องเห็นส่วนเกิน"
    Z = X.copy(); Z[2000 * 60:] *= .98; q, _ = measure(T, Z, cost); assert q[:, 1].max() < 2, "กระโดดตรงต้นนาที sim คิดไว้แล้ว ต้องไม่นับซ้ำ"; print("SELFTEST PASS", len(r), k)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]: selftest(); sys.exit()
    with ProcessPoolExecutor(2) as ex: Z = list(ex.map(year, [(os.path.join(sys.argv[1], f"XAUUSD_ticks_eet_{y}.csv"), Y.spread()) for y in range(2012, 2021)]))
    R = np.concatenate([z[0] for z in Z]); print("ลอง", sum(z[1] for z in Z), "· ชน stop", len(R), "· รายปี", [len(z[0]) for z in Z]); use = 0.
    for h in HOLDS: x = R[R[:, 0] == h, 1]; use = max(use, np.quantile(x, .95)); print(f"ถือ {h}: {len(x)} ครั้ง · เฉลี่ย {x.mean():.3f} bp · 50% {np.quantile(x, .5):.3f} · 95% {np.quantile(x, .95):.3f} · 99% {np.quantile(x, .99):.3f} · มากสุด {x.max():.1f}")
    print(f"ระดับ 95% {use:.3f} bp = ${use * PRICE / 1e4:.3f} · เฉลี่ย {R[:, 1].mean():.3f} bp = ${R[:, 1].mean() * PRICE / 1e4:.3f} · มากสุด ${R[:, 1].max() * PRICE / 1e4:.2f} ที่ราคา ${PRICE}")
    q = np.linspace(0, 1, 1001); open(sys.argv[2], "w", encoding="utf-8", newline="\n").write("level,bp\n" + "".join(f"{a:.3f},{b:.4f}\n" for a, b in zip(q, np.quantile(R[:, 1], q))))
