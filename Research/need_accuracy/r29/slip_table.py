"""รวมผล slip.py ทุกปีเป็นตาราง · usage: slip_table.py <โฟลเดอร์ .npy> → slip.csv (ระดับ × ระยะถือ, bp)"""
import os, sys
import numpy as np
from slip import HOLDS
R = np.concatenate([np.load(os.path.join(sys.argv[1], f"{y}.npy")) for y in range(2012, 2021)]); q = np.linspace(0, 1, 1001); T = []
print("ชน stop", len(R), "· bp ของราคาเข้า · รวมสองฝั่ง")
for h in HOLDS: x = R[R[:, 0] == h, 1]; assert len(x) > 1000 and (x >= 0).all(); T.append(np.quantile(x, q)); print(f"ถือ {h:>4}: {len(x):>6} ครั้ง · เฉลี่ย {x.mean():.3f} · 50% {np.quantile(x, .5):.3f} · 95% {np.quantile(x, .95):.3f} · 99% {np.quantile(x, .99):.3f} · มากสุด {x.max():.1f}")
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "slip.csv"), "w", encoding="utf-8", newline="\n").write("level," + ",".join(map(str, HOLDS)) + "\n" + "".join(f"{a:.3f}," + ",".join(f"{v:.4f}" for v in b) + "\n" for a, b in zip(q, np.array(T).T)))
