"""r3_drift_worlds.py — r3_drift_sim.py ใช้เวลาคืนตัวค่าเดียว ถ้าเปลี่ยนเวลาคืนตัวและจำนวนแรงต่อวันแล้วคำตอบเปลี่ยนไหม · ราคาสังเคราะห์ล้วน ไม่อ่านราคาจริง
โลก 0–5 Engineer เลือกจาก 120 แบบ เพราะใกล้ตัวเลขของงานวิจัย (ย้อน 78.1% b −0.19 R² 24.4%) · โลก 6 (คืน 20 นาที) Engineer เพิ่มเพื่อหาค่าสูงสุดที่ 15 และ 30 นาที · รันซ้ำที่นี่ด้วย seed อื่น · ใช้ดูความไวเท่านั้น ไม่ใช่เกณฑ์ตัดสิน
usage: r3_drift_worlds.py SESSIONS SEED เลขโลก [เลขโลก ...]"""
import sys, math
import numpy as np
from scipy.signal import lfilter
import r3_drift_sim as m
N, H, V = m.N, m.H, m.V
W = [("burst", .8, 12, .25, (2, 7)), ("burst", .8, 30, .35, (2, 7)), ("burst", .8, 30, .5, (3, 5)), ("burst", .8, 120, .65, (2, 7)), ("const", .8, 30, .5, (2, 7)), ("const", .8, 120, .8, (2, 7)), ("const", .8, 240, 1.0, (4, 10))]  # รูปแรง, แรงต่อวัน, เวลาคืน (x5 วินาที), rho, ขนาดแรง
def world(g, sh, rate, tau, rho, sz):
    K = int(min(12 * tau, 1500)); lv = lfilter([.02], [1, -.9995], g.normal(size=N + 4000))[4000:]; s = np.exp(lv - .2); d = g.standard_t(5, N) / math.sqrt(5 / 3) * s
    for _ in range(g.poisson(rate)):
        L = int(g.integers(24, 181)); t = int(g.integers(V, N - L - K - 1)); c = g.uniform(*sz) * (1 if g.random() < .5 else -1) * s[t] * math.sqrt(H); w = np.ones(L) if sh == "const" else np.arange(L, 0, -1) ** -.6
        d[t:t + L] += c * w / w.sum(); q = np.exp(-np.arange(K) / tau); d[t + L:t + L + K] -= rho * c * q / q.sum()
    return d
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); S, seed = int(sys.argv[1]), int(sys.argv[2])
    for k in map(int, sys.argv[3:]):
        g = np.random.default_rng([seed, k]); P = ([], []); C = {h: [] for h in m.HOLD}
        for _ in range(S):
            r = world(g, *W[k]); x = np.concatenate([[0], np.cumsum(r)]); T = m.tstat(r)
            for i in m.peak(T, 60):
                if i + 1 + H <= N: P[0].append(x[i + 1] - x[i + 1 - H]); P[1].append(x[i + 1 + H] - x[i + 1])
            for j, sg in m.first(T, 1.0):
                for h in C:
                    if j + 2 + h <= N: C[h].append(-sg * (x[j + 2 + h] - x[j + 2]))
        sh, rate, tau, rho, sz = W[k]
        print(f"โลก {k}: {sh} แรง {rate}/วัน คืน {tau * 5 / 60:g} นาที rho {rho} ขนาด {sz} · เลือกยอด {m.stat(*P)} · รอถอย 1.0 ที่ 5/15/30 นาที g " + " / ".join(f"{np.mean(v) / np.std(v):+.3f}" for v in C.values()) + f" (±{1.96 / math.sqrt(len(C[60])):.3f}) · เส้น 0.257 / 0.191 / 0.183", flush=True)
