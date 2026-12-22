# -*- coding: utf-8 -*-
"""env ของ run_d54e50e_c2 = env ที่ Rec-4b วัดไหม (แผน freeze-commit §1 · 3 draw ก่อน comparators) · fingerprint เทียบด้วย host19_state.fp_diff ตัวเดียวกับ R15-6
อ้างอิง = venue ของ gate 77 seq 164 (2026-12-22 08:22:36 UTC · 7 นาทีก่อน Rec-4b) · exit 0 เท่ากัน / 1 ต่าง → ต้องรัน 3 draw ใหม่ / 2 tool (รวมยังไม่มี attempt: fp_diff คืน [] = ผ่านทั้งที่ยังไม่วัด)
usage: chk_env_c2.py [<root>]   ข้อจำกัด: FP_KEYS ไม่ครอบ kernel"""
import hashlib, os, sys
R = sys.argv[1] if len(sys.argv) > 1 else "/home/dev-ai/trellis-test"; NEW = f"{R}/run_d54e50e_c2"
REF = f"{R}/run_d54e50e/run/venue.0399a437-4c74-4e9d-b576-69c9339df428.json"; PIN = "2528fca7f5a4fee425c4c1156f10706791fc57293d5505d8cab8b98332e414e3"
sys.path.insert(0, f"{NEW}/repo/Scripts")
try:
    import host19_state as S
    if hashlib.sha256(open(REF, "rb").read()).hexdigest() != PIN: raise ValueError("venue อ้างอิง: sha ไม่ตรง")
    atts = S.read_attempts(NEW)
    if not atts: raise ValueError("run dir ใหม่ยังไม่มี attempt")
    d = S.fp_diff(S.read_json(REF), atts)
except Exception as e: print(f"[chk_env] TOOL {type(e).__name__}: {e}"); sys.exit(2)
print(f"[chk_env] {'เท่ากับ env ของ Rec-4b' if not d else 'ต่าง: ' + ','.join(d)}"); sys.exit(1 if d else 0)
