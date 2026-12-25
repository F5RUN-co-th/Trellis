# -*- coding: utf-8 -*-
"""gt1_rehearse — ซ้อม test() ของ GT-1 ทั้งเส้นทางบนผลที่สลับเครื่องหมายทั้งวัน ก่อน freeze · ไม่ใช่ผลจริง ไม่ใช้ตัดสิน · ไม่แก้ gt1_triples
usage: gt1_rehearse.py <โฟลเดอร์ Scripts> <โฟลเดอร์ผลใหม่> <de1 npz…>   (โฟลเดอร์ผลต้องยังไม่มี)"""
import os, sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, gt1_triples as G
out, files = sys.argv[2], sys.argv[3:]; os.makedirs(out); real, save = G.data, np.savez


def flipped(f):
    X, (y, d, n, *r) = real(f); s = np.random.default_rng(99110).integers(0, 2, n) * 2. - 1; v = y * s[d]
    assert .4 < (s < 0).mean() < .6 and not np.array_equal(v, y); return X, (v, d, n, *r)


def to_out(path, **k): save(os.path.join(out, "rehearse_" + os.path.basename(path)), **k)


G.data = flipped; G.np.savez = to_out; keep = sys.stdout
with open(os.path.join(out, "rehearse_result.txt"), "x", encoding="utf-8") as sys.stdout: print("ซ้อมบนผลสลับเครื่องหมาย seed 99110 · ไม่ใช่ผลจริง · code " + G.code()); G.test(files)
sys.stdout = keep; print(open(os.path.join(out, "rehearse_result.txt"), encoding="utf-8").read()); z = np.load(os.path.join(out, "rehearse_gt1_cells.npz")); assert len(z["t"]) == len(G.CELL) and np.isfinite(z["t"]).all(); print("[gt1_rehearse] จบครบ · ผลดิบอยู่ที่", out)
