# -*- coding: utf-8 -*-
"""sd1_hac_check — ตรวจแยกโดย Claude: ถ้าผลทองวันติดกันสัมพันธ์กัน (MA(1) ที่ใส่เอง: เติมผลของวันก่อนวันเดียว) แต่วันที่ถือทำนายไม่ได้จากตลาดอื่น สถิติเดิมกับสถิติที่รวมสหสัมพันธ์ 5 วันพบผิดเท่าไร · ผลสลับเครื่องหมายเท่านั้น ไม่พิมพ์ค่าจริง
usage: sd1_hac_check.py <Scripts ของ SD-1> <ข้อมูล MX-1> <seed>"""
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, sd1_short_daily as S
M, T = S.M, S.T; yr, R, st, k = M.load(sys.argv[2]); E, m = M.center(R, st); vol = T.vols(E[0]); g = np.random.default_rng(int(sys.argv[3]))
def hac(q, K=5):
    n = q.shape[-1]; f = np.fft.rfft(q, 2 * n); a = np.fft.irfft(np.abs(f) ** 2)[..., :K + 1]; w = 1 - np.arange(K + 1) / (K + 1); return q.sum(-1) / np.sqrt((a * w * np.r_[1, np.full(K, 2)]).sum(-1))
def both(B): Q = S.scores(B, vol, st); return np.stack([np.stack([q.sum(-1) / np.sqrt((q ** 2).sum(-1)) for q in Q], -1), np.stack([hac(q) for q in Q], -1)])
def ma(B, r):
    B = B.copy(); e = B[:, 0] - m[0]; B[:, 0, 1:] += r * e[:, :-1]; return B
def many(n, f): return np.concatenate([both(f(M.flip(E, m, g, 50))) for _ in range(n // 50)], 1)
A = np.abs(many(4000, lambda B: B)); C = np.quantile(A.max(-1), .95, axis=1); print("เกณฑ์ เดิม/รวมสหสัมพันธ์", C.round(3))
for r in (0., .1, -.1): Z = np.abs(many(3000, lambda B: ma(B, r))).max(-1); print(f"สหสัมพันธ์วันก่อน {r:+.1f}: พบผิด เดิม {(Z[0] > C[0]).mean():.4f} · รวมสหสัมพันธ์ {(Z[1] > C[1]).mean():.4f}", flush=True)
