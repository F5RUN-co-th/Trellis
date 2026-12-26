"""r3_drift_sim.py — การย้อนหลัง drift burst ของทอง (Christensen, Oomen, Renò 2020 ตาราง 4: ย้อน 78.1% b −0.19 R² 24.4% ที่เกณฑ์ 4.0) มาจากการเลือกยอดที่รู้อนาคตเท่าไร
และถ้าผลจริง การเข้าเมื่อค่าข้ามเกณฑ์ครั้งแรก (ไม่รู้อนาคต) เหลือเท่าไร · ราคาสังเคราะห์ล้วน ไม่อ่านราคาจริง · usage: r3_drift_sim.py SHAPE(const|burst) SESSIONS SEED
โลก: ราคากลางทุก 5 วินาที ความผันผวนเปลี่ยนตามเวลา + หางหนา + แรงทางเดียวเป็นช่วงสุ่ม 2–15 นาที แล้วคืน rho ของระยะที่ถูกดัน (เวลาคืน 2.5 นาที) · rho 0 = ไม่มีการย้อนจริงเลย
เกณฑ์ที่ตรึงก่อนรัน (26 ธ.ค. 2026):
 A ปลอมจากวิธี: โลก rho 0 ให้ย้อน >= 75% และ b <= −0.16 และ R² >= 18% แบบใดแบบหนึ่ง → ใช้งานนี้เป็นหลักฐานไม่ได้ ไม่เขียนด่านต่อ
 B เหลือพอ: ที่ rho ซึ่งเลขแบบเลือกยอดใกล้งานที่สุด การเข้าแบบไม่รู้อนาคตถือ 5–30 นาที ได้ g >= 0.257 (เส้นไปต่อ 5 นาทีของ of1_plan) ทั้งสองรูปแรง → เขียนด่าน §4
 นอกนั้น = ยังบอกไม่ได้ รายงานตามจริง"""
import sys, math
import numpy as np
from scipy.signal import lfilter
N, H, V, CUT = 10260, 60, 300, 4.0       # 14.25 ชม. ต่อวัน · แรง 5 นาที · ความผันผวน 25 นาที · เกณฑ์ 4.0
HOLD = (60, 180, 360)                    # 5, 15, 30 นาที
def ew(x, h): a = math.exp(-1 / h); return lfilter([1.0], [1.0, -a], x)
def world(g, rho, shape, rate=1.5):
    lv = lfilter([.02], [1, -.9995], g.normal(size=N + 4000))[4000:]; s = np.exp(lv - .2); e = g.standard_t(5, N) / math.sqrt(5 / 3) * s; d = np.zeros(N)
    for _ in range(g.poisson(rate)):
        L = int(g.integers(24, 181)); t = int(g.integers(V, N - L - 400)); c = g.uniform(2, 7) * (1 if g.random() < .5 else -1) * s[t] * math.sqrt(H)   # ระยะที่ถูกดันรวม = 2–7 เท่าของความแกว่ง 5 นาที
        w = np.ones(L) if shape == "const" else (np.arange(L, 0, -1) ** -.6); d[t:t + L] += c * w / w.sum(); q = np.exp(-np.arange(400) / 30); d[t + L:t + L + 400] -= rho * c * q / q.sum()
    return e + d
def tstat(r):
    k = np.ones(N); a = ew(r, H) / ew(k, H) ; v = ew(r * r, V) / ew(k, V); T = a / np.sqrt(v) * math.sqrt(2 * H); T[:V] = 0; return T
def peak(T, w):
    """ยอดของ |T| ในช่วง ±w (รู้อนาคต) แบบงานต้นทาง"""
    A = np.abs(T); c = np.flatnonzero(A > CUT); out = []
    for i in c:
        if A[i] == A[max(0, i - w):i + w + 1].max(): out.append(i)
    return out
def first(T, give=None):
    """เข้าเมื่อข้ามเกณฑ์ครั้งแรก · give = รอให้ |T| ถอยจากยอดที่เห็นแล้วเท่านี้ก่อน · ครั้งถัดไปหลัง |T| กลับต่ำกว่า 1"""
    A = np.abs(T); out = []; i = 0
    while True:
        z = np.flatnonzero(A[i:] > CUT)
        if not len(z): return out
        j = i + int(z[0]); sg = np.sign(T[j]); b = np.flatnonzero(A[j:] < 1); e = j + int(b[0]) if len(b) else N
        if give is None: out.append((j, sg))
        else:
            m = np.maximum.accumulate(A[j:e]); f = np.flatnonzero(A[j:e] <= m - give)
            if len(f): out.append((j + int(f[0]), sg))
        i = e
        if i >= N: return out
def stat(a, b):
    a, b = np.array(a), np.array(b); r = np.corrcoef(a, b)[0, 1]; return f"n {len(a)} ย้อน {np.mean(a * b < 0):.1%} b {(a @ b) / (a @ a):+.3f} R² {r * r:.1%}"
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); shape, S, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    for rho in (None, 0, .1, .2, .3, .45):
        g = np.random.default_rng(seed); P = {w: ([], []) for w in (30, 60)}; C = {k: {h: [] for h in HOLD} for k in ("ข้ามครั้งแรก", "รอถอย 0.5", "รอถอย 1.0")}
        for _ in range(S):
            r = world(g, rho or 0, shape, 0 if rho is None else 1.5); x = np.concatenate([[0], np.cumsum(r)]); T = tstat(r)
            for w in P:
                for i in peak(T, w):
                    if i + 1 + H <= N: P[w][0].append(x[i + 1] - x[i + 1 - H]); P[w][1].append(x[i + 1 + H] - x[i + 1])
            for k, gv in (("ข้ามครั้งแรก", None), ("รอถอย 0.5", .5), ("รอถอย 1.0", 1.0)):
                for j, sg in first(T, gv):
                    for h in HOLD:
                        if j + 2 + h <= N: C[k][h].append(-sg * (x[j + 2 + h] - x[j + 2]))      # เข้าช้าไป 5 วินาที
        print(f"[{shape}] " + ("ไม่มีแรงเลย" if rho is None else f"rho {rho}"), "· เลือกยอด " + " · ".join(f"±{w * 5 / 60:g} นาที: " + (stat(*P[w]) if len(P[w][0]) > 20 else f"n {len(P[w][0])}") for w in P), flush=True)
        for k in C: print(f"    {k}: " + " · ".join(f"{h * 5 // 60} นาที n {len(v)} g {np.mean(v) / np.std(v):+.3f} (±{1.96 / math.sqrt(len(v)):.3f}) ถูก {np.mean(np.array(v) > 0):.0%}" for h, v in C[k].items() if len(v) > 20), flush=True)
