# -*- coding: utf-8 -*-
"""sv1_low — ความไวของ SV-1 ที่ขอบล่างของจุดคุ้มทุน (card SV-1 §5 กำหนดให้รายงานคู่) · เรียก power ของ xa1_fx ไม่แก้ เปลี่ยนเฉพาะขนาดสัญญาณ · ผลจริงสลับฝั่งทั้งวันเสมอ · ใช้รายงาน ไม่ใช่ด่าน
usage: sv1_low.py <โฟลเดอร์ Scripts> <ag.npz> <de1 npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import sv1_silver as V
M = V.M; M.BE = dict(zip([w for w, _ in M.N2.WINS], (.029, .040, .082))); assert list(M.BE) == list(V.N2.BE), "ชื่อช่วงไม่ตรง"
M.freeze_line = lambda *a: "(รายงานที่ขอบล่างเท่านั้น ไม่มีบรรทัด freeze)"; M.power(sys.argv[2], sys.argv[3:])
