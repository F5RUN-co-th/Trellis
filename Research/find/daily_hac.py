# -*- coding: utf-8 -*-
"""daily_hac — ตรวจความทนทานของ CLAIM-0030 (TD-1), 0031 (FX-1), 0032 (MX-1) เมื่อตัวหารของ t รวมสหสัมพันธ์ของคะแนน 5 วัน (Bartlett) ทั้งค่าจริงและ null · post-hoc ไม่ใช้เปลี่ยนคำตัดสินที่ลงทะเบียน · ไม่พิมพ์สหสัมพันธ์รายวันของทอง
usage: daily_hac.py <Scripts> <ข้อมูล MX-1> <td|fx|mx> <seed> <จำนวน>"""
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, mx1_macro_trend as M
F, T = M.F, M.T; d, which, seed, n = sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]); g = np.random.default_rng(seed); K = 5
def two(q):
    v = (q ** 2).sum(-1); h = v + 2 * sum((1 - k / (K + 1)) * (q[..., k:] * q[..., :-k]).sum(-1) for k in range(1, K + 1)); s = q.sum(-1); return np.stack([s / np.sqrt(v), s / np.sqrt(h)])
if which == "td":
    _y, c = T.load(d + "/fix.csv"); r = np.diff(c); m = r.mean(); e = r - m; vol = T.vols(e)
    def f(R): S, y = T.parts(R, vol); return two((S - S.mean(-1, keepdims=True)) * (y - y.mean(-1, keepdims=True)))
    t = f(r); N = np.concatenate([f(e * F.flips(g, 50, len(e)) + m) for _ in range(n // 50)], -1); p = [T.pval(a, b) for a, b in zip(N, t)]; lab = "TD-1 ด้านเดียว"
else:
    _y, R, st, _k = M.load(d); E, m = M.center(R, st); vol = T.vols(E[0])
    if which == "fx":
        def f(B): D, G, y = F.parts(B[..., 0, :], B[..., 1, :], vol); _b, (u, e) = F.clear(G, D, y); return two(u * e)
        t = f(R); N = np.concatenate([f(M.flip(E, m, g, 50)) for _ in range(n // 50)], -1); p = [(T.pval(a, b), T.pval(np.abs(a), abs(b))) for a, b in zip(N, t)]; lab = "FX-1 (ด้านเดียว, สองด้าน) · หักแนวโน้มทองแบบเดียวกับ card · ช่วงวันของ MX-1"
    else:
        def f(B): Z, X, y = M.parts(B, vol); return np.stack([two((lambda b: b[0] * b[1])(F.clear(Z[..., s:, :], X[..., s:, j], y[..., s:])[1])) for j, s in enumerate(st)], -1)
        t = np.abs(f(R)).max(-1); N = np.concatenate([np.abs(f(M.flip(E, m, g, 50))).max(-1) for _ in range(n // 50)], -1); p = [T.pval(a, b) for a, b in zip(N, t)]; lab = "MX-1 max สามตลาด"
print(f"{lab}: t เดิม {float(t[0]):+.3f} p {p[0]} · t รวมสหสัมพันธ์ {float(t[1]):+.3f} p {p[1]} · สลับ {N.shape[-1]} ครั้ง")
