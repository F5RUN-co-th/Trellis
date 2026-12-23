# -*- coding: utf-8 -*-
"""freeze_test — ad4_freeze --also ต้องหยุดเมื่อ chunk ไม่ตรงกับ report_inputs.txt · ใช้ไฟล์ปลอมใน tempdir · ไม่เรียก --apply"""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..")); sys.stdout.reconfigure(encoding="utf-8")
import ad4_freeze as F
base = F.build()["chunks_all"]; bad = 0


def case(name, want, edit):
    global bad
    with tempfile.TemporaryDirectory() as d:
        for v in ("c1restr", "blk7"): os.mkdir(f"{d}/{v}"); open(f"{d}/{v}/{v}_0.csv", "w").write(v)
        rows = [f"{h} run_d54e50e {n.replace('/', ' ')}" for n, h in base] + [f"{F.sha(f'{d}/{v}/{v}_0.csv')} shard_01 {v} {v}_0.csv" for v in ("c1restr", "blk7")]; open(f"{d}/report_inputs.txt", "w").write("\n".join(rows) + "\n"); arg = edit(d) or [d]
        try: got = len(F.build(arg)["chunks_all"]) - len(base)
        except SystemExit as e: got = "หยุด"
    ok = got == want; bad += not ok; print("  OK " if ok else "  BAD", name, got)


def rewrite(d, f): p = f"{d}/report_inputs.txt"; L = open(p).read().splitlines(); open(p, "w").write("\n".join(f(L)) + "\n")
case("ครบและตรง", 2, lambda d: None); case("path ผิด", "หยุด", lambda d: ["/no/such/dir"]); case("ไม่มี report_inputs.txt", "หยุด", lambda d: os.remove(f"{d}/report_inputs.txt")); case("chunk หาย", "หยุด", lambda d: os.remove(f"{d}/blk7/blk7_0.csv")); case("chunk เกิน", "หยุด", lambda d: open(f"{d}/blk7/x.csv", "w").close())
case("เนื้อหาเปลี่ยน", "หยุด", lambda d: open(f"{d}/blk7/blk7_0.csv", "a").write("x") and None); case("แถว c1full หาย", "หยุด", lambda d: rewrite(d, lambda L: L[1:])); case("ใส่โฟลเดอร์เดิมสองครั้ง", "หยุด", lambda d: [d, d]); case("variant เดียวที่ครบ", 1, lambda d: (os.remove(f"{d}/blk7/blk7_0.csv"), rewrite(d, lambda L: L[:-1])) and None)
print("next_charge", F.next_charge()); print(f"[freeze_test] {'ALL PASS' if not bad else 'FAIL'}"); sys.exit(1 if bad else 0)
