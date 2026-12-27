#!/usr/bin/env python3
"""r13_power — ผลที่ฝังใน r12_power_*.out ยังเห็นไหมเมื่อใช้ค่าวิกฤตร่วมของ 108 ช่อง · ประมาณ t = g × √ไม้ (ถือว่าไม้แต่ละไม้อิสระ · ค่าจริงของกระบวนการใช้ผลรวมรายวัน)
usage: r13_power.py <ค่าวิกฤต>"""
import os, re, sys
d = os.path.dirname(os.path.abspath(__file__)); crit = float(sys.argv[1]); bad = 0
for f, part in (("ka", "ก"), ("kha", "ข"), ("kho", "ค")):
    T, over, old = [], 0, []
    for q in open(os.path.join(d, f"r12_power_{f}.out"), encoding="utf-8"):
        if not q.startswith("โลก"): continue
        c = [(int(n), float(g), float(p)) for n, g, p in re.findall(r"(\d+) ไม้ g ([+-][\d.]+) \(ฝัง [\d.]+\) p×8 ([\d.]+)", q)]; assert len(c) == {"ก": 4, "ข": 2, "ค": 2}[part], q[:200]
        T.append(max(g * n ** .5 for n, g, _ in c)); old.append(any(p <= .05 and g > 0 for _, g, p in c))
    assert len(T) == 20; see = sum(t >= crit for t in T); bad += see < 10; print(f"{part}: เห็น {see}/20 ที่ค่าวิกฤต {crit} · t ต่ำสุดของโลก {min(T):.2f} · เดิม {sum(old)}/20")
print("PASS" if not bad else "FAIL"); sys.exit(bool(bad))
