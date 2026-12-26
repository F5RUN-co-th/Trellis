"""db1_close.py — ปฏิทินปิดตลาดของ db1_drift_fade.py กันไม้ที่ข้อมูลขาดได้แค่ไหน · นับจากเวลาเท่านั้น ไม่พิมพ์ทิศ ราคา หรือกำไร · usage: db1_close.py <โฟลเดอร์ tick>"""
import os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "Scripts"))
import db1_drift_fade as f
def year(path):
    k, p, _ = f.d.grid(path); cut = np.flatnonzero(np.diff(k) > f.d.GAP) + 1; q = np.split(k, cut); o = []
    for n, (k0, p0) in enumerate(zip(q, np.split(p, cut))):
        if len(k0) < 2 or k0[-1] - k0[0] <= f.m.V: continue
        g = np.arange(k0[0], k0[-1] + 1); i = np.searchsorted(k0, g, side="right") - 1; x = p0[i]
        for j in f.d.enter(np.concatenate([[0], f.d.tstat(np.diff(x))]), k0[i] == g):
            E = int(g[j] + 2) * 5000; back = int(q[n + 1][0]) if n + 1 < len(q) else -1
            o.append([E, f.close_after(E)] + [int(j + 1 + h >= len(g)) for h in f.HOLD] + [(back - int(k0[-1])) * 5 // 60 if back > 0 else -1])
    return o
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(3) as ex: R = np.array(sum(ex.map(year, [os.path.join(sys.argv[1], f"XAUUSD_ticks_eet_{y}.csv") for y in f.YEARS]), []))
    for c, h in enumerate(f.HOLD):
        near = R[:, 0] + h * 5000 > R[:, 1]; gap = R[:, 2 + c] == 1; z = R[gap & ~near]
        print(f"ถือ {h * 5 // 60}: ข้อมูลขาดก่อนครบ {gap.sum()} · ปฏิทินกันได้ {(gap & near).sum()} · ปฏิทินห้ามเข้ารวม {near.sum()} จาก {len(R)} · ยังหลุด {len(z)}: " + " ".join(f"{f.when(a[0]):%Y-%m-%d %H:%M}(ขาด {a[5]} นาที)" for a in z))
