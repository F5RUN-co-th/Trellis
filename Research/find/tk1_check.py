# -*- coding: utf-8 -*-
"""tk1_check — ขนาด จุดคุ้มทุน และความไวรายช่องของ TK-1 ด้วย code ของใบ · ใช้ขนาดและผลสลับเครื่องหมายเท่านั้น ไม่พิมพ์ทิศจริง
usage: tk1_check.py <โฟลเดอร์ Scripts> <mk.npz> <M1 csv…>"""
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, tk1_tokyo as K; V, D = K.V, K.D
d, A, B, Y, _Z, cost = V.prepare(sys.argv[2], sys.argv[3:]); T, _N = V.parts(A, Y); T2, n, k = V.tails(A, B, Y, cost); g = np.random.default_rng(4242); c, c2 = (np.quantile(D.null(x, g, 60000), .95) for x in (T, T2)); h = c2 * np.sqrt((T2 ** 2).sum(0)) / n
P = {r: np.mean(np.concatenate([np.abs(t) > c for t in V.shifted(T, V.inject(A, A, Y, r), g, 4000)]), 0) for r in (.02, .04, .05)}; day = K.days(sys.argv[3:])
for i, (q, (a, s, x, y)) in enumerate(zip(V.NAME, V.split(A, Y))):
    b = B[:, s, a] & (x != 0); f = np.abs(x[b]).mean() / np.sqrt((x[x != 0] ** 2).mean()); sd = np.sqrt((y[x != 0] ** 2).mean()); w = T[:, i] ** 2; j = w.argmax()
    print(f"{q}: ตัวคูณ {f:.3f} · คุ้มทุน {k[i] / (f * sd):.4f} · ครึ่งช่วง {h[i]:.4f} ต้นทุน {k[i]:.4f} R · พบที่ 0.02 / 0.04 / 0.05 = {P[.02][i]:.3f} / {P[.04][i]:.3f} / {P[.05][i]:.3f} · วันใหญ่สุด {day[j]} ครอง {w[j] / w.sum():.2f}")
