#!/usr/bin/env python3
"""[เลิกใช้ 27 ธ.ค. 2026 → r11_cells.py · ฑ6.130] r11_feats — ตัวแปร "รูปทางเดิน" ส่วนที่ไม่เส้นตรงของแผน r11 ร่าง 3 · --selftest ตรวจบนราคาสุ่มเท่านั้น ไม่เปิดราคาทอง
หน้าต่าง w = 15, 60, 240 แท่ง M1 ที่ปิดแล้ว · v = ความผันผวนต่อนาทีของ 1,440 แท่งก่อนหน้า · ทุกตัวต้องกลับเครื่องหมายเมื่อราคากลับหัว และต้องไม่ระเบิดเมื่อระยะเป็นศูนย์
z = ระยะสุทธิ ÷ (v√w) ตัดที่ ±5 (ตัวคุม เส้นตรง)
A ทิศ×tick   = z × log(tick ในหน้าต่าง ÷ tick ปกติของนาทีเดียวกัน 20 วันก่อน) ตัดที่ ±2 · คำทำนายหลัก: น้ำหนักติดลบ = tick มากแล้วราคากลับ
B ทิศ×ผันผวน = z × log(ความผันผวนในหน้าต่าง ÷ v) ตัดที่ ±2
C ความเรียบ  = z × |ระยะสุทธิ| ÷ ผลรวม |ก้าว|
D ก้าวใหญ่   = ก้าวที่ใหญ่สุดพร้อมเครื่องหมาย ÷ (v√w) ตัดที่ ±5
E ไส้        = (ไส้ล่าง − ไส้บนของทั้งหน้าต่าง) ÷ (v√w) ตัดที่ ±5 · มีทิศในตัว จึงไม่คูณทิศซ้ำ"""
import sys
import numpy as np
WS, DAY = (15, 60, 240), 1440


def roll(x, w): s = np.cumsum(np.r_[0., x]); o = np.full(len(x), np.nan); o[w - 1:] = s[w:] - s[:-w]; return o


def usual(t, v, back=20):
    """tick ปกติของนาทีนี้ = ค่าเฉลี่ยของนาทีเดียวกันใน back วันก่อนหน้าที่มีแท่ง · ไม่ใช้วันนี้"""
    o = np.full(len(t), np.nan); m = t % DAY; k = np.lexsort((t, m)); x, g = v[k], m[k]; s = np.cumsum(np.r_[0., x]); i = np.arange(len(x)); first = np.searchsorted(g, g); ok = i - back >= first
    o[k[ok]] = (s[i[ok]] - s[i[ok] - back]) / back; return o


def feats(t, P):
    """P = open high low close tick (ราคากลาง) → (แถว × ตัว), ชื่อ · แถว i ใช้แท่งถึง i เท่านั้น"""
    p = np.log(P[:4]); r = np.r_[0., np.diff(p[3])]; v = np.sqrt(roll(r * r, DAY) / DAY); v = np.r_[np.nan, v[:-1]]; u = usual(t, P[4]); X, n = [], []
    for w in WS:
        s = v * w ** .5; net = roll(r, w); z = np.clip(net / s, -5, 5); a = np.lib.stride_tricks.sliding_window_view(r, w); j = np.abs(a).argmax(1); big = np.full(len(r), np.nan); big[w - 1:] = a[np.arange(len(a)), j]
        hi = np.lib.stride_tricks.sliding_window_view(p[1], w).max(1); lo = np.lib.stride_tricks.sliding_window_view(p[2], w).min(1); o, c = p[0][:len(hi)], p[3][w - 1:]; wick = np.full(len(r), np.nan); wick[w - 1:] = (np.minimum(o, c) - lo) - (hi - np.maximum(o, c))
        with np.errstate(divide="ignore", invalid="ignore"): tick, vr = np.clip(np.log(roll(P[4], w) / roll(np.where(np.isfinite(u), u, 0), w)), -2, 2), np.clip(np.log(np.sqrt(roll(r * r, w) / w) / v), -2, 2)
        tick = np.where(roll(np.isfinite(u) * 1., w) == w, tick, np.nan)
        for q, x in (("คุม", z), ("A tick", z * tick), ("B ผันผวน", z * vr), ("C เรียบ", z * np.abs(net) / np.maximum(roll(np.abs(r), w), 1e-12)), ("D ก้าวใหญ่", np.clip(big / s, -5, 5)), ("E ไส้", np.clip(wick / s, -5, 5))): X.append(x); n.append(f"{q} {w}")
    return np.stack(X, 1), n


def world(rng, days=60):
    """ราคาสุ่มไม่มีทิศ: ความผันผวนเกาะกลุ่มและเปลี่ยนตามชั่วโมง หางหนา tick สูงเมื่อผันผวน ราคาปัดที่ $0.01"""
    m = np.arange(60, 1380); t = (np.arange(days)[:, None] * DAY + m).ravel(); h = np.zeros(days)
    for d in range(1, days): h[d] = .9 * h[d - 1] + .2 * rng.standard_normal()
    s = 2.5e-4 * np.exp(np.repeat(h, len(m)) + .5 * np.sin(np.tile(m, days) / DAY * 2 * np.pi)); q = s[:, None] / 2 * rng.standard_t(4, (len(t), 4)) / 2 ** .5
    path = np.cumsum(q.ravel()).reshape(len(t), 4); o = np.r_[0., path[:-1, 3]]; f = np.c_[o, path]; P = np.stack([o, f.max(1), f.min(1), path[:, 3]]); k = rng.poisson(40 * s / 2.5e-4) + 1.; return t, np.vstack([np.round(1500 * np.exp(P), 2), k])


def selftest():
    rng = np.random.default_rng(11); t, P = world(rng); X, n = feats(t, P); ok = np.isfinite(X).all(1); print("แถว", len(X), "ใช้ได้", int(ok.sum()), "ตัวแปร", len(n)); assert ok.sum() > .5 * len(X)
    G = np.vstack([1500 ** 2 / P[0], 1500 ** 2 / P[2], 1500 ** 2 / P[1], 1500 ** 2 / P[3], P[4]]); Y, _ = feats(t, G); bad = np.nanmax(np.abs(X[ok] + Y[ok]), 0); print("1 กลับราคาแล้วกลับเครื่องหมาย: ต่างมากสุด", f"{bad.max():.1e}"); assert bad.max() < 1e-6, dict(zip(n, bad))
    r = np.r_[0., np.diff(np.log(P[3]))]; k = np.flatnonzero(ok)[::7]; k = k[k >= 240]; L = np.stack([np.r_[np.zeros(j), r[:len(r) - j]][k] for j in range(240)], 1); L = L / np.nanmean(np.abs(r)); half = len(k) // 2; L = np.c_[L, X[k][:, [i for i, q in enumerate(n) if q.startswith("คุม")]]]
    b = np.linalg.solve(L[:half].T @ L[:half] + 1. * np.eye(L.shape[1]), L[:half].T @ X[k][:half]); e = X[k][half:] - L[half:] @ b; R2 = 1 - (e ** 2).mean(0) / X[k][half:].var(0); print("2 ทายจากผลตอบแทนย้อนหลัง 240 แท่งด้วยเส้นตรง (R² นอกตัวอย่าง): " + " · ".join(f"{q} {x:.2f}" for q, x in zip(n, R2)))
    assert all(x < .9 for q, x in zip(n, R2) if not q.startswith("คุม")), "มีตัวแปรที่เกือบเป็นเส้นตรง"
    F = P.copy(); F[:4, 40000:40300] = F[3, 40000]; Z, _ = feats(t, F); q = Z[40000:40300]; print("3 ราคานิ่ง 300 นาที: ค่ามากสุด", f"{np.abs(q).max():.2f}"); assert np.isfinite(q).all() and np.abs(q).max() <= 10
    c = 50001; A, _ = feats(t[:c], P[:, :c]); assert np.allclose(A, X[:c], equal_nan=True, atol=1e-9); print("4 ตัดอนาคตทิ้งแล้วแถวเดิมไม่เปลี่ยน")
    cor = np.corrcoef(X[ok].T); w = [(abs(cor[i, j]), n[i], n[j]) for i in range(len(n)) for j in range(i) if n[i].split()[-1] == n[j].split()[-1]]; print("คู่ที่ซ้ำกันสุดในหน้าต่างเดียว: " + " · ".join(f"{a}~{b} {x:.2f}" for x, a, b in sorted(w, reverse=True)[:4]))
    h = 15; y = np.full(len(r), np.nan); y[:-h - 1] = np.log(P[0])[h + 1:] - np.log(P[0])[1:-h]; T = []                                     # ผลหลังเข้า กลับเครื่องหมายทั้งวันเฉพาะผล ไม่กลับแท่ง
    pl = np.where(X[:, n.index("A tick 15")] > 0, 1., -1.) * np.nanstd(y) * .3; g = np.flatnonzero(ok & np.isfinite(y))[::15]; day = t[g] // DAY
    for s in range(200): f = rng.integers(0, 2, day.max() + 1) * 2 - 1; T.append(np.corrcoef(X[g, n.index("A tick 15")], (y[g] + pl[g]) * f[day])[0, 1])
    print(f"5 ฝังทิศแล้วกลับเครื่องหมายผลทั้งวัน: เดิม {np.corrcoef(X[g, n.index('A tick 15')], y[g] + pl[g])[0, 1]:+.3f} หลังกลับเฉลี่ย {np.mean(T):+.4f}"); assert abs(np.mean(T)) < .02
    print("SELFTEST PASS")


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]: selftest()
