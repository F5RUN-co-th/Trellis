#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""al1_power — ขั้น 0 ของ card AL-1 แบบแบ่งขนาน: ตารางเดียวกับ `al1_recency.py power` (24 แถว × 100 ชุด · สลับ 200 ครั้ง · judge/inject/STILL/MOVE เดิมไม่แก้)
ต่างข้อเดียว: เลขสุ่มแยกตามแถวและก้อน แทนสายเดียวทั้งตาราง · ลบความสัมพันธ์จริงด้วยการสลับฝั่งทั้งวันก่อนใส่สัญญาณทุกชุด · ไม่คำนวณสถิติของข้อมูลจริง
sum: ต้องครบ 24 แถว × 100 · แถวที่ต้องไม่พบ > 5% + สอง se = exit 1 (หยุดหาสาเหตุ) · ความไวห่าง 80% ไม่เกินหนึ่ง se = ใกล้เส้น
usage: al1_power.py part <out.npz> <แถว> <ก้อน> <ชุด> <npz DE-1…> | sum <ผลทุกก้อน…> -- <npz DE-1…>"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "Scripts"))
import al1_recency as A, de1_hourly_direction as D
import numpy as np
ROWS = [(f, 0, r, up) for f, r, up in A.STILL] + [(f, L, r, 0.) for f, L, r in A.MOVE]; N, S = 100, len(A.STILL)


def part(out, i, c, n, files):
    _X, Zx, Ze, y = D.prepare(files); g = np.random.default_rng([A.SEED + 1, i, c]); f, L, r, up = ROWS[i]; t = time.time()
    p = [A.judge(Zx, Ze, A.inject(y * (g.integers(0, 2, len(y)) * 2. - 1)[:, None], Zx, g, f, L, r, up), g, 200)[0] for _ in range(n)]
    np.savez(out, p=p, row=i, chunk=c, line=A.freeze_line(files)); print(f"แถว {i} ก้อน {c}: {n} ชุด {time.time() - t:.0f} วิ", flush=True)


def total(outs, files):
    Z = [np.load(f) for f in outs]; key = [(int(z["row"]), int(z["chunk"])) for z in Z]; line = A.freeze_line(files)
    if len(set(key)) != len(key) or {str(z["line"]) for z in Z} != {line}: print("[al1-power] FAIL: ก้อนซ้ำ หรือมาจาก code/npz อื่น"); return 2
    P = [np.concatenate([z["p"] for z, k in zip(Z, key) if k[0] == i] or [[]]) for i in range(len(ROWS))]
    if any(len(p) != N for p in P): print(f"[al1-power] FAIL: ชุดไม่ครบ {[len(p) for p in P]}"); return 2
    top = .05 + 2 * np.sqrt(.05 * .95 / N); bad = 0
    for i, ((f, L, r, up), p) in enumerate(zip(ROWS, P)):
        q = np.mean(p <= .05); se = np.sqrt(q * (1 - q) / N)
        if i < S: bad += q > top; print(f"ต้องไม่พบ · {A.say(f)} คงที่ corr {r} ค่าคงที่ {up}: พบ {q:.2f}{' ✗' if q > top else ''}")
        else: print(f"ความไว · {A.say(f)} กลับเฉลี่ยทุก {L} วัน corr {r}: พบ {q:.2f} (se {se:.2f}) {'ใกล้เส้น' if abs(q - .8) <= se else 'ปิดได้ถ้าไม่พบ' if q > .8 else 'ยังไม่ตอบ'}")
    print(f"เพดานแถวที่ต้องไม่พบ {top:.3f} · {'FAIL' if bad else 'PASS'}"); print(line if not bad else "ไม่พิมพ์บรรทัด freeze"); return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv[1:]
    if a[:1] == ["part"] and len(a) > 5: part(a[1], int(a[2]), int(a[3]), int(a[4]), a[5:]); sys.exit(0)
    if a[:1] == ["sum"] and "--" in a: k = a.index("--"); sys.exit(total(a[1:k], a[k + 1:]))
    print(__doc__); sys.exit(2)
