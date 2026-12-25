#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""0023 old: ทุกโลกที่รันซ้ำต้องเท่าไฟล์เดิม (ต่างไม่เกิน 1e-6 ต่อค่า) · usage: check_ce1.py <csv ที่รันซ้ำ> <s0.csv ... s5.csv>   exit 0 = ตรง"""
import sys


def rows(p):
    L = open(p, encoding="utf-8").read().splitlines()
    if L[-1] != f"# end {len(L) - 2}": raise SystemExit(f"ไม่ตรง: {p} ไม่ครบ")
    return {tuple(x.split(",")[:5]): [float(v) for v in x.split(",")[5:]] for x in L[1:-1]}


new, ref = rows(sys.argv[1]), {}
for p in sys.argv[2:]: ref.update(rows(p))
bad = [k for k, v in new.items() if k not in ref or len(v) != len(ref[k]) or any(not abs(a - b) <= 1.01e-6 for a, b in zip(v, ref[k]))]
print(f"รันซ้ำ {len(new)} โลก · อ้างอิง {len(ref)} · ไม่ตรง {len(bad)} {bad[:3]}"); sys.exit(1 if bad or not new or len(ref) != 17840 else 0)
