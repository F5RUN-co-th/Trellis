# -*- coding: utf-8 -*-
"""ms1_count — MS-1 post-hoc (เขียนหลังเห็นผล): จำนวนช่องที่ |t| > 2 ในผลจริง เทียบโลกสังเคราะห์ที่ไม่มีสัญญาณ
usage: ms1_count.py <ms1_test_result.txt> <w3/*.npz…>"""
import re, sys
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); t = np.concatenate([np.load(f)["t"] for f in sys.argv[2:]]); L = open(sys.argv[1], encoding="utf-8").read().splitlines()[1:]
o = [(l.split()[0], abs(float(re.search(r" t (\S+) p_family", l).group(1)))) for l in L]; assert len(o) == t.shape[1] == 204
for i, w in enumerate(("06–21", "12–16", "17–21", "ทั้งหมด")):
    c = (np.abs(t[:, i * 68:(i + 1) * 68] if i < 3 else t) > 2).sum(1); k = sum(v > 2 for q, v in o if q == w or i == 3); print(f"{w}: {k} ช่อง · โลกไม่มีสัญญาณ เฉลี่ย {c.mean():.1f} · q95 {np.quantile(c, .95):.0f} · มากเท่านี้ขึ้นไป {(c >= k).mean():.4f} ({len(t)} โลก)")
