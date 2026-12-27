"""ตรวจข้ออ้างของ Engineer ต่อ r14_plan.md ร่าง 1 · สูตรบนกระดาษและเลขที่บันทึกแล้ว ไม่เปิดราคา
ส่วนทุน: แก้สมการล้าง (ตารางผลต่างของ V_t + n(mu V' + s^2/2 V'') = 0) เลือกความเข้มทุกเวลาและทุน"""
import re, math, numpy as np
from statistics import NormalDist
N = NormalDist(); C, COST, S, T, YR = 100, .39, 5., 5., 24000
top = lambda q: N.pdf(N.inv_cdf(1 - q / 2)) * 2 / q
def ruin(g, n, s, c=C, cost=COST, T=T):
    m = (g * s - cost) * n; v = s * math.sqrt(n * T)
    return N.cdf((-c - m * T) / v) + math.exp(min(50, -2 * m * c / (n * s * s))) * N.cdf((-c + m * T) / v)
def line(n, s):
    a, b = 0, 3
    for _ in range(60):
        k = (a + b) / 2; a, b = (k, b) if ruin(k, n, s) > .02 else (a, k)
    return b
print("P4 เส้นรอดห้าปี ตามจำนวนไม้")
for q in (.05, .01, .001):
    n = q * YR; best = min((line(n, s), s) for s in np.arange(2, 12.1, .25)); l = line(n, 4.47)
    print(f"  {q:.1%} {n:.0f} ไม้/ปี: แกว่ง $4.47 เส้น {l:.3f} r {l/top(q):.4f} กำไร ${(l*4.47-COST)*n:.0f}/ปี · ต่ำสุด {best[0]:.3f} ที่แกว่ง ${best[1]:.2f} r {best[0]/top(q):.4f}")
print("P5 แนวโน้มรายปี กลุ่ม 5%")
for f, key in (("in2_test.out", ("ต้นไม้ ถือ", "เส้นตรง ถือ")), ("ma1_test.out", ("วิธี ข",))):
    for x in open("Research/need_accuracy/" + f, encoding="utf-8"):
        if x.startswith(key) and "รายปี" in x and "1% ·" not in x:
            y = np.array([(int(a), float(b), int(c)) for a, b, c in re.findall(r"(20\d\d):([+-][\d.]+)\((\d+)\)", x)])
            z = []
            for d in (y, y[y[:, 0] < 2020]):
                w = d[:, 2]; t = d[:, 0] - (w * d[:, 0]).sum() / w.sum(); z.append((w * t * d[:, 1]).sum() / math.sqrt((w * t * t).sum()))
            print(f"  {x.split(' · ')[0]}: z {z[0]:+.2f} · ตัดปี 2020 {z[1]:+.2f}")
print("ทุนกับความเข้ม (แกว่ง $5)")
Q = np.array([.0005, .001, .002, .005, .01, .02, .05]); dx = 4.; x = np.arange(0, 2001, dx); i0 = int(C / dx)
def solve(r, K=None, fixed=None):
    n = Q * YR; mu = n * (np.array([r * top(q) for q in Q]) * S - COST); D = n * S * S / 2
    dt = .4 * dx * dx / (2 * D.max()); steps = int(T / dt) + 1; dt = T / steps
    R = np.zeros(len(x)); R[0] = 1; E = x.copy(); J = -E.copy(); J[0] = K or 1; col = np.arange(1, len(x) - 1)
    def L(V): return mu[:, None] * (V[2:] - V[:-2]) / (2 * dx) + D[:, None] * (V[2:] - 2 * V[1:-1] + V[:-2]) / dx ** 2
    for _ in range(steps):
        LR, LE = L(R), L(E)
        p = np.full(len(col), fixed) if fixed is not None else (LR if K is None else K * LR - LE).argmin(0)
        R[1:-1] += dt * LR[p, col - 1]; E[1:-1] += dt * LE[p, col - 1]
        R[-1] = R[-2]; E[-1] = E[-2] + dx
    return R[i0], E[i0] - C, p
print(f"  ตรวจสูตร r 0.04 1% ตลอด: ตาราง {solve(.04, fixed=4)[0]:.3f} สูตรปิด {ruin(.04*top(.01), 240, S):.3f}")
for r in (.019, .027, .035, .04, .045, .05, .06):
    fx = [(solve(r, fixed=i)[0], Q[i]) for i in range(len(Q))]; m = solve(r); out = f"  r {r:.3f}: คงที่ล้างต่ำสุด {min(fx)[0]:.1%} ที่ {min(fx)[1]:.2%} (1% ตลอด {fx[4][0]:.1%}) · ปรับตามทุน ล้างต่ำสุด {m[0]:.1%} กำไร ${m[1]:.0f}"
    ok = [(e, a, p) for a, e, p in (solve(r, K) for K in (300, 1000, 3000, 10000, 30000, 100000)) if a <= .0205]
    if ok:
        e, a, p = max(ok, key=lambda t: t[0]); out += f" · ล้าง {a:.1%} กำไรเฉลี่ยห้าปี ${e:.0f} · ความเข้มที่ทุน 100/200/400/800 = " + "/".join(f"{Q[p[int(c/dx)-1]]:.2%}" for c in (100, 200, 400, 800))
    print(out, flush=True)
