#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""al1_size — วินิจฉัย FAIL ของ `al1_recency.py sum` (0.077 > 0.075 ที่ 300 โลก): วัดอัตราพบผิดด้วยโลกใหม่ 1,500 โลก · ใช้ judge() ของ code เดิมไม่แก้
แถวที่วัด = สามแถวแรกของ STILL ที่รวมสองแถวที่ตก · การสลับ 200 ครั้ง (ระดับ 5% ตรงเท่ากับ 400: 10/201 = 0.0498)
กติกา (เขียนก่อนรัน): รวม w1 เดิม 300 โลก + ใหม่ 1,500 = 1,800 · ทุกแถว <= 5% + สอง se (0.060) = ไม่พบความเอนเอียงที่มีสาระ · แถวใดเกิน = เครื่องมือเอนเอียง ต้องแก้ code
usage: al1_size.py world <out.npz> <seed> <worlds> | sum <w1 npz…> -- <npz ใหม่…>"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "Scripts"))
import al1_recency as A, de1_hourly_direction as D
import numpy as np
ROWS = 3


def world(path, seed, W):
    import de1_price_world as PW
    out = []
    for w in range(W):
        g = np.random.default_rng([seed, w]); X, E, P, R, _ = PW.world(g, 1, .02); y = (P[..., 0] - P[..., 1]) / R[:, None]; y = np.where(np.isfinite(y), y, 0); Zx, Ze = D.trail(X), D.trail(E)
        out.append([A.judge(Zx, Ze, A.inject(y, Zx, g, f, 0, r, up), g, 200)[0] for f, r, up in A.STILL[:ROWS]])
    np.savez(path, still=out, seed=seed, code=A.code()); print(f"{path}: {W} โลก", flush=True)


def total(a):
    i = a.index("--"); old, new = ([np.load(f) for f in q] for q in (a[:i], a[i + 1:])); Z = old + new
    if {str(z["code"]) for z in Z} != {A.code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    P, Q = (np.concatenate([z["still"][:, :ROWS] for z in q]) <= .05 for q in (old, new)); H = np.concatenate([P, Q]); n = len(H); top = .05 + 2 * (.05 * .95 / n) ** .5; bad = H.mean(0) > top
    if len(P) != 300 or len(Q) != 1500: print(f"FAIL: จำนวนโลก {len(P)} + {len(Q)} ไม่ใช่ 300 + 1500"); return 1
    print(f"{n} โลก · เพดาน {top:.4f}")
    for k, (f, r, up) in enumerate(A.STILL[:ROWS]): print(f"{A.say(f)} คงที่ corr {r} ค่าคงที่ {up}: เดิม {P[:, k].mean():.3f} · ใหม่ {Q[:, k].mean():.4f} · รวม {H[:, k].mean():.4f}")
    print("เครื่องมือเอนเอียง" if bad.any() else "ไม่พบความเอนเอียงที่มีสาระ"); return int(bad.any())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv
    sys.exit(world(a[2], int(a[3]), int(a[4])) or 0 if a[1] == "world" else total(a[2:]))
