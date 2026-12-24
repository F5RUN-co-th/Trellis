# -*- coding: utf-8 -*-
"""fl1_rehearse — ซ้อม test() ของ FL-1 ทั้งเส้นบนผลที่สลับเครื่องหมายทั้งวัน ก่อน freeze · ไม่ใช่ผลจริง ไม่ใช้ตัดสิน · ไม่แก้ fl1_fx_lead / lg1_lead
สลับที่ outcome() จึงครอบทั้งผลหลักและแถวเว้น 2, 3 นาที
usage: fl1_rehearse.py <โฟลเดอร์ Scripts> <ไฟล์ผลใหม่> <fx.npz> <M1 csv…>   (ไฟล์ผลต้องยังไม่มี)"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, fl1_fx_lead as FL; V = FL.V
out, ag, files = sys.argv[2], sys.argv[3], sys.argv[4:]; real, SEED = V.outcome, 99113


def flipped(G, R, gap=1): s = np.random.default_rng(SEED).integers(0, 2, len(R)) * 2. - 1; assert .4 < (s < 0).mean() < .6; return real(G, R, gap) * s[:, None, None]


V.outcome = flipped; keep = sys.stdout
with open(out, "x", encoding="utf-8") as sys.stdout: print(f"ซ้อมบนผลสลับเครื่องหมาย seed {SEED} · ไม่ใช่ผลจริง · " + V.freeze_line(ag, files)); V.test(ag, files)
sys.stdout = keep; t = open(out, encoding="utf-8").read(); print(t); assert len(t.strip().splitlines()) >= 2 + len(V.CELLS); print("[fl1_rehearse] จบครบ · ผลดิบ", out)
