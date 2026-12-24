# -*- coding: utf-8 -*-
"""tm1_rehearse — ซ้อม test() ของ TM-1 ทั้งเส้นบนผลที่สลับเครื่องหมายทั้งก้อน ก่อน freeze · ไม่ใช่ผลจริง ไม่ใช้ตัดสิน · สลับที่ load() จึงครอบทุกบรรทัดของ test()
usage: tm1_rehearse.py <โฟลเดอร์ Scripts> <ไฟล์ผลใหม่> <fix.csv>   (ไฟล์ผลต้องยังไม่มี)"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, tm1_turn_of_month as M; C = M.C; out, f = sys.argv[2:4]; real, SEED = C.load, 99213


def flipped(p): r, d = real(p); s = C.flips(np.random.default_rng(SEED), 1, M.blocks(d))[0]; assert .4 < (s < 0).mean() < .6; m = r.mean(); return (r - m) * s + m, d


C.load = flipped; keep = sys.stdout
with open(out, "x", encoding="utf-8") as sys.stdout: print(f"ซ้อมบนผลสลับเครื่องหมาย seed {SEED} · ไม่ใช่ผลจริง · " + M.freeze_line(f)); M.test(f)
sys.stdout = keep; t = open(out, encoding="utf-8").read(); print(t); assert len(t.strip().splitlines()) == 9; print("[tm1_rehearse] จบครบ · ผลดิบ", out)
