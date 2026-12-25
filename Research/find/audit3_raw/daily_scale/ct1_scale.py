"""วัดเองว่าป้ายความไวของ CT-1 ได้กำไรต่อความเสี่ยงต่อปีจริงเท่าไร · ข้อมูลสลับเครื่องหมายเท่านั้น ไม่พิมพ์ผลจริง
ต่างจาก script ของ Engineer: หักตัวควบคุมด้วย lstsq เอง ไม่ใช้ F.clear · seed ต่างกัน · วัดทั้งแบบคูณกับ y และแบบสัดส่วนของ corr"""
import sys, time; sys.path.insert(0, sys.argv[1])
import numpy as np, ct1_positions as C
F, T = C.F, C.T; t0 = time.time(); _y, R, x, G, k = C.load(sys.argv[2]); E, m, e, mx = C.center(R, x); vol = T.vols(E[0]); g = np.random.default_rng(909101); q = np.sqrt(252)
cut = np.quantile(C.null(R, x, G, g, 2000), .95); y0 = C.parts(*C.flip(E, m, e, mx, G, g, 20), vol, G)[2]; print(f"เกณฑ์ {cut:.3f} · E[y^2] {np.mean(y0 ** 2):.3f} · {time.time() - t0:.0f} วิ", flush=True)
for j, s in ((0, .7), (1, .7), (0, .88), (1, .77)):
    sr, hit = [], []
    for _ in range(6):
        W, v = C.flip(E, m, e, mx, G, g, 50); Q = C.inject(W, v, vol, G, j, s / q); Z, X, y = C.parts(Q, v, vol, G); hit += list(np.abs(C.stats(Q, v, vol, G)).max(-1) > cut)
        for b in range(0, 50, 5):
            Zb = Z[b] if Z.ndim == 3 else Z; A = np.c_[np.ones(len(Zb)), Zb]; xs = X[b] if X.ndim == 3 else X; a, c = (w - A @ np.linalg.lstsq(A, w, rcond=None)[0] for w in (xs[:, j], y[b])); p = a * c; sr.append(p.mean() / p.std() * q)
    print(f"{C.SIG[j]} ป้าย {s}: ได้จริง {np.mean(sr):.3f} (se {np.std(sr) / len(sr) ** .5:.3f}) · พบ {np.mean(hit):.3f} (se {(np.mean(hit) * (1 - np.mean(hit)) / len(hit)) ** .5:.3f}) · {time.time() - t0:.0f} วิ", flush=True)
