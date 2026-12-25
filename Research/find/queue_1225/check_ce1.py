#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ตรวจผล 0023 เทียบ csv เดิม s0-s5 (17840 โลก) · exit 0 = ผ่าน
usage: check_ce1.py old <csv ที่รันซ้ำ> -- <s0..s5>     ทุกค่าของทุกโลกต้องเท่าเดิม (ต่างไม่เกิน 1e-6)
       check_ce1.py new <csv ใหม่ทุกส่วน> -- <s0..s5>  ครบ 17840 โลก · corr ต่างจากเดิมไม่เกิน 0.01 ทุกโลก (คิดจากอันดับในกลุ่ม จึงขยับได้เฉพาะเมื่ออันดับที่เท่ากันเปลี่ยน) · δ ของโลก rho > 0 ต้องเปลี่ยนอย่างน้อย 99%"""
import sys

ALL, TOL, CORR = 17840, 1.01e-6, .01


def rows(files):
    R = {}
    for p in files:
        L = open(p, encoding="utf-8").read().splitlines()
        if not L or L[-1] != f"# end {len(L) - 2}": raise SystemExit(f"FAIL {p} ไม่ครบ")
        for x in L[1:-1]:
            x = x.split(","); k = tuple(x[:5])
            if k in R: raise SystemExit(f"FAIL โลกซ้ำ {k}")
            R[k] = [float(v) for v in x[5:]]
    return R


def main(a):
    if len(a) < 4 or a[0] not in ("old", "new") or "--" not in a: raise SystemExit(__doc__)
    i = a.index("--"); N, O = rows(a[1:i]), rows(a[i + 1:]); lost = [k for k in N if k not in O or len(N[k]) != len(O[k])]
    if len(O) != ALL or not N or lost: print(f"FAIL อ้างอิง {len(O)} โลก (ต้อง {ALL}) · ใหม่ {len(N)} · ไม่มีคู่ {len(lost)}"); return 1
    if a[0] == "old":
        bad = [k for k, v in N.items() if any(not abs(x - y) <= TOL for x, y in zip(v, O[k]))]; print(f"{'FAIL' if bad else 'PASS'} old: รันซ้ำ {len(N)} โลก · ไม่ตรง {len(bad)} {bad[:3]}"); return 1 if bad else 0
    d = [abs(v[-1] - O[k][-1]) for k, v in N.items()]; pos = [k for k in N if float(k[3]) > 0]; ch = sum(abs(N[k][0] - O[k][0]) > TOL for k in pos) / max(1, len(pos))
    ok = len(N) == ALL and all(x <= CORR for x in d) and ch >= .99; print(f"{'PASS' if ok else 'FAIL'} new: {len(N)} โลก · corr ต่างเกิน 1e-6 {sum(not x <= TOL for x in d)} โลก ต่างสุด {max(d):.6f} (เพดาน {CORR}) · δ เปลี่ยน {ch:.4f} ของโลก rho > 0"); return 0 if ok else 1


if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); sys.exit(main(sys.argv[1:]))
