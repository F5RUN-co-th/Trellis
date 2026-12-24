# -*- coding: utf-8 -*-
"""tk1_rehearse — ซ้อม test() ของ TK-1 ทั้งเส้นบนผลที่สลับเครื่องหมายทั้งวัน ก่อน freeze · ไม่ใช่ผลจริง ไม่ใช้ตัดสิน · ไม่แก้ tk1_tokyo
สลับที่ outcome() จึงครอบทั้งผลหลัก แถวเว้นนาที วันใหญ่ และราคากลาง
usage: tk1_rehearse.py <โฟลเดอร์ Scripts> <ไฟล์ผลใหม่> <mk.npz> <M1 csv…>   (ไฟล์ผลต้องยังไม่มี)"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, tk1_tokyo as K; V = K.V
out, z, files = sys.argv[2], sys.argv[3], sys.argv[4:]; real, SEED = V.outcome, 99313


def flipped(G, R, gap=1): s = np.random.default_rng(SEED).integers(0, 2, len(R)) * 2. - 1; assert .4 < (s < 0).mean() < .6; return real(G, R, gap) * s[:, None, None]


V.outcome = flipped; assert V.prepare.__globals__["outcome"] is flipped; keep = sys.stdout
with open(out, "x", encoding="utf-8") as sys.stdout: print(f"ซ้อมบนผลสลับเครื่องหมาย seed {SEED} · ไม่ใช่ผลจริง · " + V.freeze_line(z, files)); V.test(z, files)
sys.stdout = keep; t = open(out, encoding="utf-8").read(); print(t); assert len(t.strip().splitlines()) >= 17; print("[tk1_rehearse] จบครบ · ผลดิบ", out)
