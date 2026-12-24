# -*- coding: utf-8 -*-
"""sv1_rehearse — ซ้อม test() ของ SV-1 ทั้งเส้นทางบนผลที่สลับเครื่องหมายทั้งวัน ก่อน freeze · ไม่ใช่ผลจริง ไม่ใช้ตัดสิน · ไม่แก้ sv1_silver / xa1_fx
usage: sv1_rehearse.py <โฟลเดอร์ Scripts> <ไฟล์ผลใหม่> <ag.npz> <de1 npz…>   (ไฟล์ผลต้องยังไม่มี)"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, sv1_silver as V
M = V.M; out, ag, files = sys.argv[2], sys.argv[3], sys.argv[4:]; real = M.prepare


def flipped(fx, f):
    X, A, Y = real(fx, f); s = np.random.default_rng(99111).integers(0, 2, len(Y)) * 2. - 1; W = Y * s.reshape((-1,) + (1,) * (Y.ndim - 1))
    assert .4 < (s < 0).mean() < .6 and not np.array_equal(W, Y, equal_nan=True); return X, A, W


M.prepare = flipped; keep = sys.stdout
with open(out, "x", encoding="utf-8") as sys.stdout: print("ซ้อมบนผลสลับเครื่องหมาย seed 99111 · ไม่ใช่ผลจริง · " + M.freeze_line(ag, files)); M.test(ag, files)
sys.stdout = keep; t = open(out, encoding="utf-8").read(); print(t); assert len(t.strip().splitlines()) == 2 + len(M.CELLS); print("[sv1_rehearse] จบครบ · ผลดิบ", out)
