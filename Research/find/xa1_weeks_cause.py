"""XA-1: เวลาของค่าเงินตรงกับทองไหม วัดจากขนาดการขยับรายนาที (ไม่ขึ้นกับทิศ) รายสัปดาห์
usage (จากราก repo): python Research/find/xa1_weeks_cause.py <fx.npz> <m1.csv…>"""
import sys
sys.path.insert(0, "Scripts"); sys.stdout.reconfigure(encoding="utf-8")
from datetime import date, timedelta
import numpy as np
import xa1_fx as M
L = M.LAG; Z = np.load(sys.argv[1]); t, p = M.m1(sys.argv[2:]); w0 = lambda x: (x // 1440 + 3) // 7; WEAK = {"2013-03-25", "2016-06-27", "2019-09-09", "2019-10-21"}


def size(t, p, a):
    """|ผลตอบแทน| รายนาทีบนตาราง 7 วัน → อันดับ หักค่าเฉลี่ยของนาทีเดียวกันในสัปดาห์"""
    x = np.full(7 * 1440 + 1, np.nan); x[t - a] = p; r = np.abs(np.diff(x)); m = np.isfinite(r); r[m] = np.argsort(np.argsort(r[m])) / m.sum(); d = r.reshape(7, 1440); n = np.isfinite(d).sum(0); return (d - np.where(n > 0, np.nansum(d, 0) / np.maximum(n, 1), np.nan)).ravel()


def best(g, f):
    c = []
    for k in range(-L, L + 1): x, y = g[L:-L], f[L + k:len(f) - L + k]; m = np.isfinite(x) & np.isfinite(y); c.append(np.corrcoef(x[m], y[m])[0, 1] if m.sum() > 500 else np.nan)
    c = np.array(c); return int(np.nanargmax(c)) - L, c


wt = w0(t); W = {s: w0(Z[s + "_t"]) for s in M.SYM}; n = 0; off = {s: [] for s in M.SYM}; both = []; row = []
for w in np.unique(wt):
    a = (int(w) * 7 - 3) * 1440; i = slice(*np.searchsorted(wt, [w, w + 1])); g = size(t[i], p[i], a); mon = str(date(1970, 1, 1) + timedelta(days=int(w) * 7 - 3)); r = []; n += 1
    for s in M.SYM:
        j = slice(*np.searchsorted(W[s], [w, w + 1])); k, c = best(g, size(Z[s + "_t"][j], Z[s + "_p"][j], a)); r.append((k, c[k + L], c[L], np.nanmax(c[[L - 60, L + 60]]))); off[s] += [mon] if k else []
    both += [mon] if r[0][0] and r[1][0] else []
    if mon in WEAK or r[0][0] or r[1][0]: print(mon, "[ไม่ผ่าน ก2]" if mon in WEAK else "", " · ".join(f"{s} ส่วนต่าง {k} {b:.3f} (ที่ 0 {z:.3f} · ±60 {m:.3f})" for s, (k, b, z, m) in zip(M.SYM, r))); row += [mon in WEAK and (r[0][0] or r[1][0])]
print(f"สัปดาห์ {n} · ไม่ใช่ 0: " + " · ".join(f"{s} {len(v)}" for s, v in off.items()) + f" · ทั้งสองคู่ {both}"); ok = not any(row) and not both; print("[cause]", "เวลาถูกทุกสัปดาห์ที่ต้องตรวจ" if ok else "ยังไม่ชัด"); sys.exit(0 if ok else 1)
