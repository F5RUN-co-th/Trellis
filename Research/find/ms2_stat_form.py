# -*- coding: utf-8 -*-
"""MS-2: สถิติผลรวมช่วง 90 วันสองสูตรบนข้อมูลที่มี (ผลสลับเครื่องหมายทั้งวันเสมอ ไม่ดูผลจริง) · เกณฑ์ Student t df = ช่วง-1 ทั้งคู่
ก = ผลรวม/sqrt(ผลรวมกำลังสอง) (ที่ใช้วัดตัวเลขใน card) · ข = Student t หักค่าเฉลี่ย · ข = ก*sqrt((n-1)/(n-ก^2)) จึงเรียงลำดับเหมือนกัน ต่างแค่เกณฑ์
usage: ms2_stat_form.py <โฟลเดอร์ Scripts> <npz...>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, ms2_run as M
from scipy.stats import t as td
S1, D = M.S1, M.D; X = D.load(sys.argv[2:]); m = np.ones(len(X["yr"]), bool); Z, S, z = M.score(X["X"], X["E"], X["R"], m); y = S1.outcome(X["P"], X["R"])[:, S1.K:]
T = M.daily(z, y)[0]; nm, lin, sq = M.singles(Z, S, z, y); g = np.random.default_rng(20270302); k = M.daily(z, y)[1]; e = (z != 0) & (y != 0); own = (z * z * e).sum(1)[k] * np.sqrt((y[e] ** 2).mean() / (z[e] ** 2).mean()); A = (.05, .025)
def forms(b): n = b.shape[1]; u = b.sum(1) / np.sqrt((b ** 2).sum(1)); return u, u * np.sqrt((n - 1) / (n - u ** 2))
for N in (1700, len(T)):
    s0 = np.arange(0, N, M.BLOCK); n = len(s0); cut = [td.ppf(1 - a, n - 1) for a in A]; leak = np.zeros((2, 5, len(nm), 2, 2)); pw = np.zeros((4, 2, 2)); R = 40
    for _ in range(R):
        F = np.add.reduceat(M.flips(g, T[:N], 1000), s0, 1)
        for j, (kn, P) in enumerate(M.KIND):
            L = (sq if kn == "โค้ง" else lin)[:N]
            if P: q = g.choice([-1., 1.], (1000, 1)) * np.cumprod(np.where(g.random((1000, N)) < 1 / P, -1., 1.), 1); G = np.stack([q[:, a:a + 90] @ L[a:a + 90] for a in s0], 1)
            else: G = np.add.reduceat(L, s0, 0)[None]
            for f, t in enumerate(forms(F[:, :, None] + .05 * G)):
                for i, c in enumerate(cut): leak[f, j, :, i, 0] += (t > c).mean(0) / R; leak[f, j, :, i, 1] += (t < -c).mean(0) / R
        for r, c0 in enumerate((0, .015, .02, .03)):
            for f, t in enumerate(forms(F - c0 * np.add.reduceat(own[:N], s0))):
                for i, c in enumerate(cut): pw[r, f, i] += (t < -c).mean() / R
    for f, name in enumerate(("ก ไม่หักค่าเฉลี่ย", "ข Student t")):
        v = np.stack([leak[f, j].mean(-1) if P else leak[f, j].max(-1) for j, (_n, P) in enumerate(M.KIND)]); print(f"{N} วัน {n} ช่วง | {name} | รั่วสูงสุดจาก {v[..., 0].size} แบบ corr 0.05: 5% {v[..., 0].max():.4f} · 2.5% {v[..., 1].max():.4f} | พบที่ corr 0/.015/.02/.03: 5% " + "/".join(f"{x:.3f}" for x in pw[:, f, 0]) + " · 2.5% " + "/".join(f"{x:.3f}" for x in pw[:, f, 1]), flush=True)
