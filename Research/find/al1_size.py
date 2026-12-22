#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""al1_size — วินิจฉัย FAIL ของ `al1_recency.py sum` (0.077 > 0.075 ที่ 300 โลก): วัดอัตราพบผิดด้วยโลกใหม่ 1,500 โลก · ใช้ judge() ของ code เดิมไม่แก้
แถวที่วัด = สามแถวแรกของ STILL ที่รวมสองแถวที่ตก และแถวสุดท้าย (3 ตัว corr 0.08 = ความสัมพันธ์คงที่มากที่สุด) · การสลับ 200 ครั้ง (ระดับ 5% ตรงเท่ากับ 400: 10/201 = 0.0498)
กติกา (เขียนก่อนเปิดผล · ตัดสินครั้งเดียว ห้ามต่ออีกรอบ): รวม w1 เดิม 300 โลก + ใหม่ 1,500 = 1,800
  exit 0 ทุกแถวของชุดรวม <= 5% + สอง se (0.060) = ไม่พบความเอนเอียงที่ใหญ่กว่าราว 0.065
  exit 3 ชุดรวมเกิน แต่ชุดใหม่ทุกแถว <= 5% + สอง se (0.061) = ก้ำกึ่ง → เส้นตัดสินของ test = ค่าต่ำสุดของ 0.05 กับ percentile 5 ของ p ในแถวที่แย่สุด (1,800 โลก)
  exit 1 ชุดใหม่เองเกิน = เอนเอียง → หยุดหากลไก
usage: al1_size.py --selftest | world <out.npz> <seed> <worlds> | sum <w1 npz…> -- <npz ใหม่…>"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "Scripts"))
import al1_recency as A, de1_hourly_direction as D
import numpy as np
ROWS = [0, 1, 2, 5]


def world(path, seed, W):
    import de1_price_world as PW
    out = []
    for w in range(W):
        g = np.random.default_rng([seed, w]); X, E, P, R, _ = PW.world(g, 1, .02); y = (P[..., 0] - P[..., 1]) / R[:, None]; y = np.where(np.isfinite(y), y, 0); Zx, Ze = D.trail(X), D.trail(E)
        out.append([A.judge(Zx, Ze, A.inject(y, Zx, g, f, 0, r, up), g, 200)[0] for f, r, up in (A.STILL[k] for k in ROWS)])
    np.savez(path, still=out, seed=seed, code=A.code()); print(f"{path}: {W} โลก", flush=True)


def total(a):
    i = a.index("--"); old, new = ([np.load(f) for f in q] for q in (a[:i], a[i + 1:])); Z = old + new
    if {str(z["code"]) for z in Z} != {A.code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    P, Q = np.concatenate([z["still"][:, ROWS] for z in old]), np.concatenate([z["still"] for z in new])
    if P.shape != (300, len(ROWS)) or Q.shape != (1500, len(ROWS)): print(f"FAIL: ขนาด {P.shape} + {Q.shape} ไม่ใช่ 300 + 1500 โลก"); return 1
    rc, top, new_top, line = verdict(P, Q); print(f"เพดานชุดรวม {top:.4f} · ชุดใหม่ {new_top:.4f}")
    for k, i in enumerate(ROWS): f, r, up = A.STILL[i]; q = Q[:, k]; print(f"{A.say(f)} คงที่ corr {r} ค่าคงที่ {up}: เดิม {(P[:, k] <= .05).mean():.3f} · ใหม่ {(q <= .05).mean():.4f} · รวม {(np.r_[P[:, k], q] <= .05).mean():.4f} · p เฉลี่ยชุดใหม่ {q.mean():.4f} (se {q.std() / len(q) ** .5:.4f} · ควรราว 0.5)")
    print({0: "ไม่พบความเอนเอียงที่ใหญ่กว่าราว 0.065", 3: f"ก้ำกึ่ง: เส้นตัดสินของ test = {line:.4f}", 1: "เอนเอียง: หยุดหากลไก"}[rc]); return rc


def verdict(P, Q):
    H = np.concatenate([P, Q]); cap = lambda n: .05 + 2 * (.05 * .95 / n) ** .5; top, new_top = cap(len(H)), cap(len(Q)); line = min(.05, float(np.quantile(H, .05, axis=0, method="lower").min()))
    return (0 if ((H <= .05).mean(0) <= top).all() else 3 if ((Q <= .05).mean(0) <= new_top).all() else 1), top, new_top, line


def selftest():
    mk = lambda n, k: np.r_[np.full(k, .04), np.full(n - k, .5)][:, None]; got = [verdict(mk(300, a), mk(1500, b))[0] for a, b in ((15, 75), (23, 85), (23, 86), (23, 91), (15, 92), (23, 92))]
    print("กติกา", got); return int(got != [0, 0, 3, 3, 0, 1])

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv
    sys.exit(selftest() if a[1] == "--selftest" else world(a[2], int(a[3]), int(a[4])) or 0 if a[1] == "world" else total(a[2:]))
