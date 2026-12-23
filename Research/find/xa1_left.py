# -*- coding: utf-8 -*-
"""xa1_left — ความสัมพันธ์ที่เหลือกับทอง (posrange ret60 slope60 · ค่าสูงสุด) หลังหักสองวิธี: ตัวแปรจริงเทียบโลกจำลอง · ไม่ใช้ผลของทองเลย
usage: xa1_left.py <โฟลเดอร์ Scripts> <xa1_fx|sv1_silver> <จำนวนโลก> <ตัวแปร.npz> <de1 npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); import numpy as np, xa1_fx as M
if sys.argv[2] != "xa1_fx": __import__(sys.argv[2])
sys.stdout.reconfigure(encoding="utf-8"); D, N2 = M.D, M.N2; new = M.rest


def left(Z, A):
    o = 0
    for (_, s), a in zip(N2.WINS, A):
        for j in range(a.shape[-1]):
            for n in ("posrange", "ret60", "slope60"): z = Z[:, s, D.NAMES.index(n)]; k = (a[..., j] != 0) & (z != 0); o = max(o, abs(np.corrcoef(a[..., j][k], z[k])[0, 1]))
    return o


def both(F, X):
    r = []
    for f in (M.N1.rest, new): M.rest = f; r.append(left(*M.resid(F, X)))
    return r


X = D.load(sys.argv[5:]); print("ตัวแปรจริง: เดิม %.3f · 250 วัน %.3f" % tuple(both(M.feats(np.load(sys.argv[4]), X["dts"]), X["X"])), flush=True); keep = M.resid; got = []


class Stop(Exception): pass


def spy(F, x): got.append((F, x)); raise Stop


for seed in range(int(sys.argv[3])):
    M.resid = spy
    try: M.world("/dev/null", 9000 + seed, 1)
    except Stop: pass
M.resid = keep; r = np.array([both(*v) for v in got]); print(f"โลกจำลอง {len(r)} โลก: เดิม {r[:, 0].mean():.3f} · 250 วัน {r[:, 1].mean():.3f}")
