# -*- coding: utf-8 -*-
"""bd1_feasible — วัดความไวก่อนเปิด card BD-1: หลังวันที่ตลาดหนึ่งเคลื่อนเกิน 1.65 เท่าของ rms 60 วันก่อนหน้า ทองไปทางเดียวกันหรือสวนในช่วง fixing i+1 ถึง i+1+H ไหม (H = 1, 5) · ผลสลับเครื่องหมายเท่านั้น ไม่พิมพ์ค่าจริง
usage: bd1_feasible.py <Scripts> <ข้อมูล MX-1> <seed>"""
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, sd1_short_daily as S
F, T, M = S.F, S.T, S.M; HOLD = (1, 5); CUT = 1.65; SIZE = {1: (.10, .15, .20), 5: (.25, .35, .45)}; CELL = [(j, H) for j in range(5) for H in HOLD]; NAME = [f"{S.MK[j]} ถือ {H} วัน" for j, H in CELL]
_y, R, start, _k = M.load(sys.argv[2]); E, m = M.center(R, start); n = R.shape[1]; i = np.arange(max(T.LOOK), n - max(HOLD)); vol = T.vols(E[0]); g = np.random.default_rng(int(sys.argv[3])); s0 = S.first(start)


def events(B, j):
    """+1/−1 ในวันแรง และ 0 วันอื่น · วันล่าสุด = r[i−1] เทียบ rms ของ r[i−61 .. i−2]"""
    v = S.rms(B[:, j]); x = B[:, j][:, i - 1]; z = np.sign(x) * (np.abs(x) > CUT * v[:, i - 1 - T.V]); z[:, :s0[j]] = 0; return z


def stats(B):
    """t ของกำไรเฉลี่ยต่อวันแรง หลังหักค่าเฉลี่ยของทอง · ตัวหารรวมสหสัมพันธ์ H + 4 วัน เพราะการถือซ้อนกัน"""
    c = F.level(B[:, 0]); o = []
    for j, H in CELL:
        y = (c[:, i + 1 + H] - c[:, i + 1]) / vol[i - T.V]; q = events(B, j) * (y - y.mean(-1, keepdims=True)); K = H + 4
        s = (q ** 2).sum(-1) + 2 * sum((1 - k / (K + 1)) * (q[:, k:] * q[:, :-k]).sum(-1) for k in range(1, K + 1)); o.append(q.sum(-1) / np.sqrt(s))
    return np.stack(o, -1)


def inject(B, a, d):
    """เพิ่มผลรวม d เท่าของความผันผวนต่อวันแรง กระจายเท่ากันตลอดวันที่ถือ · ช่องของทองใช้วันแรงก่อนใส่ (ประมาณ)"""
    B = B.copy(); j, H = CELL[a]; z = events(B, j) * vol[i - T.V] * d / H
    for h in range(H): B[:, 0, i + 1 + h] += z
    return B


ev = [(events(M.flip(E, m, g, 20), j) != 0).sum(1).mean() for j in range(5)]; N = np.concatenate([np.abs(stats(M.flip(E, m, g, 50))).max(-1) for _ in range(200)]); cut = np.quantile(N, .95)
print(f"[SIM] {len(i)} วันตัดสิน · วันแรงต่อตลาด " + " / ".join(f"{x:.0f}" for x in ev) + f" · เกณฑ์ max|t| {cut:.3f} (สลับ 10,000)", flush=True)
for a, nm in enumerate(NAME): print(f"{nm}: " + " · ".join(f"{d} เท่าต่อครั้ง พบ {np.mean([(np.abs(stats(inject(M.flip(E, m, g, 50), a, d)))[:, a] > cut).mean() for _ in range(20)]):.3f}" for d in SIZE[CELL[a][1]]), flush=True)
print(f"ความผันผวนรายวันมัธยฐาน {np.median(vol) * 100:.2f}% · ต้นทุนไปกลับ 0.03% = {.0003 / np.median(vol):.3f} เท่า")
