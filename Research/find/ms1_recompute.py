# -*- coding: utf-8 -*-
"""ms1_recompute - MS-1: คำนวณ t, corr, p, ช่องที่ปิดได้ และจำนวนช่อง |t| > 2 ซ้ำจาก npz ของ DE-1 โดยไม่ import script ใดของโปรเจกต์ (SEARCH 2012-2020 · sim)
usage: ms1_recompute.py <ms1_test_result.txt> <s0.npz> <s1.npz> <s2.npz>"""
import re, sys
import numpy as np
from scipy.stats import norm
sys.stdout.reconfigure(encoding="utf-8")
VAR = ["ret5", "ret15", "ret60", "ret240", "posrange", "dist_pdh", "dist_pdl", "vol30", "slope60", "trigpress", "ntrig30", "clv", "clv5", "upwick", "dnwick", "body", "pos_x_slope"]
STATE = ["ผันผวน20", "แรงแนวโน้ม20", "ทิศแนวโน้ม20", "กรอบเมื่อวาน"]; WIN = {"06–21": range(6, 22), "12–16": range(12, 17), "17–21": range(17, 22)}; BE = {"06–21": .049, "12–16": .048, "17–21": .088}
F = [np.load(f) for f in sys.argv[2:]]; order = np.argsort(np.concatenate([f["dts"] for f in F])); get = lambda k: np.concatenate([f[k] for f in F])[order]
X, E, P, R, yr = (get(k) for k in ("X", "E", "P", "R", "yr")); n = len(R); assert n == 2313 and X.shape[1:] == (16, 17) and yr.min() >= 2012 and yr.max() <= 2020
y = (P[:, 4:, 0] - P[:, 4:, 1]) / R[:, None]; y[~np.isfinite(y)] = 0                # 06:00-21:00 เท่านั้น


def score(v):
    """อันดับเทียบ 250 แถวก่อนหน้า (ต้องมีค่า >= 60) -> normal score · nan = ไม่มีคะแนน · คะแนน 0 พอดีนับเป็นไม่มี ตามนิยามเดิม"""
    o = np.full(n, np.nan)
    for i in range(60, n):
        h = v[max(0, i - 250):i]; h = h[~np.isnan(h)]
        if len(h) >= 60 and not np.isnan(v[i]): o[i] = norm.ppf((np.count_nonzero(h < v[i]) + .5 * np.count_nonzero(h == v[i]) + .5) / (len(h) + 1))
    o[o == 0] = np.nan; return o


Z = np.stack([np.stack([score(X[:, h, k]) for k in range(17)], 1) for h in range(16)], 1)
with np.errstate(all="ignore"): pr, r20 = (np.array([e[np.isfinite(e)].mean() if np.isfinite(e).any() else np.nan for e in E[:, :, k]]) * R for k in (2, 4))      # กรอบเมื่อวาน · ผลตอบแทน 20 วัน (ราคา)
avg = np.full(n, np.nan)
for i in range(19, n):
    q = pr[i - 19:i + 1]; q = q[np.isfinite(q)]
    if len(q) >= 10: avg[i] = q.mean()
S = [score(v) for v in (avg, np.abs(r20) / avg, r20 / avg, pr / avg)]
cells, T, C, SS = [], [], [], []
for w, hours in WIN.items():
    h = [q - 6 for q in hours]
    for j, s in enumerate(STATE):
        Q = np.stack([np.stack([score(Z[:, a, k] * S[j]) for k in range(17)], 1) for a in h], 1); use = np.isfinite(Q).any(2)
        B = np.column_stack([np.ones(use.sum()), np.nan_to_num(Z[:, h][use]), np.broadcast_to(np.nan_to_num(S[j])[:, None], use.shape)[use]]); q0 = np.nan_to_num(Q[use]); U, _r = np.linalg.qr(B); res = np.zeros(Q.shape); res[use] = np.where(np.isfinite(Q[use]), q0 - U @ (U.T @ q0), 0)
        for k, f in enumerate(VAR): z = res[:, :, k]; d = (z * y[:, h]).sum(1); T.append(d); cells.append((w, s, f)); SS.append(np.sqrt((z ** 2).sum() * (y[:, h][z != 0] ** 2).sum())); C.append(d.sum() / SS[-1])
T = np.array(T).T; C, SS = np.array(C), np.array(SS); sd = np.sqrt((T ** 2).sum(0)); t = T.sum(0) / sd
old = {}
for l in open(sys.argv[1], encoding="utf-8").read().splitlines()[1:]: m = re.match(r"(\S+) (\S+)×(\S+) corr (\S+) \(จับได้ (\S+?)( ✓)?\) t (\S+) p_family (\S+) · ปีที่เครื่องหมายตรง (\d+)/9", l); old[m.group(1), m.group(2), m.group(3)] = (float(m.group(4)), float(m.group(5)), bool(m.group(6)), float(m.group(7)), float(m.group(8)), int(m.group(9)))
assert set(old) == set(cells) and len(cells) == 204; O = np.array([old[c] for c in cells], float)
g = np.random.default_rng(555001); N = 200000; U = T / sd; mx, cnt, neg = [], [], []
for _ in range(N // 500): a = (g.integers(0, 2, (500, n)) * 2. - 1) @ U; b = np.abs(a); mx.append(b.max(1)); cnt.append(np.stack([(b[:, i * 68:(i + 1) * 68] > 2).sum(1) for i in range(3)], 1)); neg.append(np.maximum((a[:, :68] < -2).sum(1), (a[:, :68] > 2).sum(1)))
mx, cnt, neg = np.concatenate(mx), np.concatenate(cnt), np.concatenate(neg); pf = np.array([(1 + (mx >= abs(v)).sum()) / (N + 1) for v in t]); cut = np.quantile(mx, .95); det = (cut + norm.ppf(.8)) * sd / SS; years = np.array([sum(np.sign(T[yr == q, i].sum()) == np.sign(t[i]) for q in range(2012, 2021)) for i in range(204)])
b = int(np.abs(t).argmax()); print(f"max|t| {abs(t[b]):.3f} ที่ {cells[b]} · p {pf[b]:.5f} (se {np.sqrt(pf[b] * (1 - pf[b]) / N):.5f}) · เกณฑ์ {cut:.3f}")
print(f"ต่างจากไฟล์ผลสูงสุด: t {np.abs(t - O[:, 3]).max():.4f} · corr {np.abs(C - O[:, 0]).max():.5f} · จับได้ {np.abs(det - O[:, 1]).max():.4f} · p_family {np.abs(pf - O[:, 4]).max():.4f} · จำนวนปีไม่ตรง {(years != O[:, 5]).sum()} ช่อง")
be = np.array([BE[c[0]] for c in cells]); ok = det <= be; print("ช่องที่ปิดได้ไม่ตรงไฟล์ผล:", [(cells[i], round(float(det[i]), 4)) for i in np.flatnonzero(ok != (O[:, 2] == 1))])
for i, w in enumerate(WIN): s = slice(i * 68, (i + 1) * 68); d = det[s]; k = ok[s]; print(f"{w}: ปิดได้ {k.sum()} ({d[k].min():.4f}–{d[k].max():.4f}) · ช่องที่ปิดได้ห่างเส้นไม่เกิน 0.0005: {(k & (d > BE[w] - .0005)).sum()} · ที่ขอบล่าง 0.040/0.082: {[None, int((d <= .040).sum()), int((d <= .082).sum())][i]} · |corr| สูงสุด {np.abs(C[s]).max():.4f}")
real = np.array([(np.abs(t[i * 68:(i + 1) * 68]) > 2).sum() for i in range(3)])
for i, w in enumerate(WIN): c = cnt[:, i]; print(f"|t|>2 {w}: {real[i]} · สลับข้อมูลจริง เฉลี่ย {c.mean():.2f} q95 {np.quantile(c, .95):.0f} · มากเท่านี้ {(c >= real[i]).mean():.4f}")
c = cnt.sum(1); print(f"|t|>2 รวม: {real.sum()} · เฉลี่ย {c.mean():.2f} · มากเท่านี้ {(c >= real.sum()).mean():.4f}")
print(f"06–21 เครื่องหมายเดียวกัน: ลบ {(t[:68] < -2).sum()} บวก {(t[:68] > 2).sum()} · ฝั่งเดียวมากเท่านี้ {(neg >= max((t[:68] < -2).sum(), (t[:68] > 2).sum())).mean():.4f}")
rk = lambda v: np.array([(cnt[:, i] >= v[i]).mean() for i in range(3)]); tail = np.stack([np.array([(cnt[:, i] >= q).mean() for q in range(70)])[cnt[:, i]] for i in range(3)], 1).min(1); print(f"เลือกช่วงที่เด่นสุดจากสามช่วงหลังเห็นผล: มากเท่านี้ {(tail <= rk(real).min()).mean():.4f}")
ev = np.linalg.eigvalsh(U[:, :68].T @ U[:, :68]); print(f"จำนวนช่องอิสระเทียบเท่าใน 06–21 ราว {ev.sum() ** 2 / (ev ** 2).sum():.0f} จาก 68")
live = np.isfinite(X).all(2); print("คะแนนตัวแปรที่เป็น 0 พอดีจึงถูกทิ้ง (สัดส่วนหลัง 60 วันแรก):", {f: round(float(1 - np.isfinite(Z[60:, :, k])[live[60:]].mean()), 3) for k, f in enumerate(VAR) if 1 - np.isfinite(Z[60:, :, k])[live[60:]].mean() > .002})
