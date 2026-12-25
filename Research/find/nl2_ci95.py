# -*- coding: utf-8 -*-
"""nl2_ci95 — ช่วง 95% พร้อมกัน 459 ช่องของ NL-2 จากผลดิบที่ปัดเลข [post-hoc · ค่าประมาณ] · ไม่อ่านราคา
se = ค่าที่จับได้ 80% / (3.79 + 0.8416) = กลับสูตร detect() ใน Scripts/nl2_windows.py · ขอบบน = |corr| + 3.79 × se · นับเฉพาะช่องที่ใบอ้าง (✓)
usage: nl2_ci95.py <nl2_test_result_712da0e.txt>"""
import re, sys
sys.stdout.reconfigure(encoding="utf-8")
C, Z = 3.79, 0.8416; BE = {"06–11": (.039, .029), "12–16": (.048, .040), "17–21": (.088, .082)}      # จุดคุ้มทุน, ขอบล่าง
R = re.findall(r"^(\S+) (\S+) corr ([+-][\d.]+) \(จับได้ ([\d.]+)( ✓)?\)", open(sys.argv[1], encoding="utf-8").read(), re.M); assert len(R) == 459, len(R)
U = [(w, abs(float(c)), float(d)) for w, _n, c, d, ok in R if ok]; assert len(U) == 263, len(U)
for k, name in ((0, "จุดคุ้มทุน"), (1, "ขอบล่าง")):
    for e in (0, -.0005, .0005):
        o = {w: [0, 0] for w in BE}
        for w, c, d in U: o[w][1] += 1; o[w][0] += c + C * (d + e) / (C + Z) < BE[w][k]
        print(f"{name} · เลื่อนค่าที่จับได้ {e:+.4f}: ตัดออก {sum(v[0] for v in o.values())} จาก {len(U)} · " + " · ".join(f"{w} {a}/{b}" for w, (a, b) in o.items()))
