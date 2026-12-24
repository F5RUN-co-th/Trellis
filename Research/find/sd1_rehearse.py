# -*- coding: utf-8 -*-
"""sd1_rehearse — ซ้อม test() ของ SD-1 ทั้งเส้นบนผลที่สลับเครื่องหมายทุกตลาดพร้อมกันรายวัน ก่อน freeze · ไม่ใช่ผลจริง ไม่ใช้ตัดสิน · สลับที่ load() จึงครอบทุกบรรทัด
usage: sd1_rehearse.py <โฟลเดอร์ Scripts> <ไฟล์ผลใหม่> <dir>   (ไฟล์ผลต้องยังไม่มี)"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, sd1_short_daily as S; M = S.M
out, d = sys.argv[2:4]; real, SEED = M.load, 99413


def flipped(p):
    yr, R, start, k = real(p); E, m = M.center(R, start); s = S.F.flips(np.random.default_rng(SEED), 1, R.shape[1])[0]; assert .45 < (s < 0).mean() < .55; return yr, E * s + m, start, k


M.load = flipped; keep = sys.stdout
with open(out, "x", encoding="utf-8") as sys.stdout: print(f"ซ้อมบนผลสลับเครื่องหมาย seed {SEED} · ไม่ใช่ผลจริง · " + S.freeze_line(d)); S.test(d)
sys.stdout = keep; t = open(out, encoding="utf-8").read(); print(t); assert len(t.strip().splitlines()) == 24; print("[sd1_rehearse] จบครบ · ผลดิบ", out)
