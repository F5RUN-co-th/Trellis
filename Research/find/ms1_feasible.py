# -*- coding: utf-8 -*-
"""ms1_feasible — ก่อนเขียน card: ถ้าทิศของตัวแปรรายชั่วโมงขึ้นกับสภาพตลาดหลายวัน เราจับ corr เท่าไรได้ (SEARCH 2012–2020 · sim)
พิมพ์เฉพาะ corr ที่จับได้ 80% (จากขนาดของผลรวมรายวันและการสลับเครื่องหมายทั้งวัน) และความซ้ำซ้อนของสภาพตลาด · ไม่พิมพ์ t เครื่องหมาย หรือช่องที่เด่นของข้อมูลจริง
usage: ms1_feasible.py <Scripts> <npz…>"""
import sys
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, nl1_pairs as N1
D = N1.D; X = D.load(sys.argv[2:]); R = X["R"]; e = {n: np.nanmedian(np.where(np.isfinite(X["E"][..., i]), X["E"][..., i], np.nan), 1) * R for i, n in enumerate(D.ONAMES)}
Zx = D.trail(X["X"]); y = (X["P"][..., 0] - X["P"][..., 1]) / R[:, None]; y = np.where(np.isfinite(y), y, 0); n = len(y); k = len(D.OPEN)
rng20 = np.array([np.nanmean(e["pd_range"][max(0, i - 19):i + 1]) for i in range(n)])      # pd_range ของวันนี้ = วันก่อนหน้า จึงรู้ก่อนเปิดวัน
S = {"ความผันผวน 20 วัน": rng20, "ความแรงแนวโน้ม 20 วัน": np.abs(e["ret20d"]) / rng20, "ทิศแนวโน้ม 20 วัน": e["ret20d"] / rng20, "กรอบเมื่อวานเทียบ 20 วัน": e["pd_range"] / rng20}
s = np.stack([D.trail(v[:, None, None])[:, 0, 0] for v in S.values()], 1); print("วันที่มีค่า", (s != 0).mean(0).round(3)); print("corr ระหว่างสภาพตลาด\n", np.corrcoef(s[250:].T).round(2))
W = [(b, slice(a - D.DAY[0], z - D.DAY[0] + 1)) for b, a, z in D.BLOCKS]; T, N, L = [], [], []
for j, nm in enumerate(S):
    Q = np.where((Zx != 0) & (s[:, j] != 0)[:, None, None], Zx * s[:, j][:, None, None], np.nan); A = N1.rest(D.trail(Q), Zx)
    for b, w in W: z = A[:, w]; v = y[:, k:][:, w]; T.append(np.einsum("dsk,ds->dk", z, v)); N.append(np.sqrt((z ** 2).sum((0, 1)) * np.einsum("dsk,ds->k", (z != 0).astype(float), v ** 2))); L.append((nm, b))
T1 = np.concatenate(T, 1); M = D.null(T1, np.random.default_rng(20270201)); c = np.quantile(M, .95); print(f"{T1.shape[1]} ช่อง · เกณฑ์ max|t| {c:.2f} · คุ้มทุนทุกครั้ง/10%: ทั้งวัน 0.049/0.019 · 06–11 0.039/0.015 · 12–16 0.048/0.019 · 17–21 0.088/0.034 (card DE-1 §9)")
for (nm, b), t, m in zip(L, T, N): d = (c + D.Z80) * np.sqrt((t ** 2).sum(0)) / m; print(f"{nm} · {b}: จับได้ กลาง {np.median(d):.3f} ({d.min():.3f}–{d.max():.3f})")
