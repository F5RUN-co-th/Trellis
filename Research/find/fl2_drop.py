"""FL-2 (synthetic เท่านั้น): ถ้าผล "พบ" ต้องยืนได้เมื่อตัดช่วง 125 วันใดๆ ออก (เลื่อนทีละ 21) → ความไวที่เสีย และสัดส่วนผลปลอมจากนาฬิกาผิดชั่วคราวที่ถอนได้
usage: python fl2_drop.py <โฟลเดอร์ Scripts> <จำนวนวัน> <จำนวนโลก> <seed แรก>"""
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, fl2_confirm as C
n, W, s0 = map(int, sys.argv[2:5]); CUT, L, STEP = -1.645, 125, 21
def world(seed, b=(.35, -.25)):
    g = np.random.default_rng(seed); e = g.normal(0, 3e-4, (n + 14, 1440)); f = lambda r: np.cumsum(r * e + np.sqrt(1 - r * r) * g.normal(0, 3e-4, e.shape), 1); return np.cumsum(e, 1) + 7, [f(b[0]), f(b[1])]
def sums(G, S):
    w = G.max(1) - G.min(1); R = np.array([np.median(w[i - 14:i]) if i >= 14 else np.nan for i in range(len(w))]); return C.daysums(dict(G=G[14:], S=tuple(s[14:] for s in S), R=R[14:], yr=np.full(len(G) - 14, 2010)), 2010)[:3]
def stat(T):
    """T: (..., วัน, 2) → t เต็ม และ t ที่แย่ที่สุดเมื่อตัดช่วงออก · รวมสองช่องและหารใหม่ทุกครั้งเหมือน join/tee"""
    a = sorted({*range(0, T.shape[-2] - L + 1, STEP), T.shape[-2] - L}); a = np.array(a); c = lambda x: np.concatenate([np.zeros_like(x[..., :1]), np.cumsum(x, -1)], -1); cut = lambda x: (lambda k: np.concatenate([k[..., -1:], k[..., -1:] - (k[..., a + L] - k[..., a])], -1))(c(x))
    x, y = T[..., 0], T[..., 1]; r1, r2 = np.sqrt(cut(x * x)), np.sqrt(cut(y * y)); t = (cut(x) / r1 + cut(y) / r2) / np.sqrt(2 + 2 * cut(x * y) / (r1 * r2)); return t[..., 0], t[..., 1:].max(-1)
late = lambda G, k: np.c_[np.repeat(G[:, :1], k, 1), G[:, :-k]]
def gold_late(k, *seg):
    def f(G, S, a):
        H = G.copy()
        for o, d in seg: H[a + o:a + o + d] = late(G[a + o:a + o + d], k)
        return H, S
    return f, max(o + d for o, d in seg)
def morning(k, d):
    def f(G, S, a):
        Z = [s.copy() for s in S]
        for z in Z: z[a:a + d, :750] = z[a:a + d, k:750 + k].copy()
        return G, Z
    return f, d
F = {"ไม่มีความผิด": (lambda G, S, a: (G, S), 1)} | {f"ทองช้า {k} นาที {d} วัน": gold_late(k, (0, d)) for k in (2, 10) for d in (63, 125, 190, 250)} | {"ทองช้า 10 นาที 63 วันสองช่วงห่างกัน 400": gold_late(10, (0, 63), (463, 63)), "ค่าเงินเร็ว 10 นาทีก่อน 12:30 150 วัน": morning(10, 150), "ทองช้า 2 นาทีทุกวัน": gold_late(2, (0, n - 1))}
O, P = {k: [] for k in F}, []
for w in range(W):
    G, S = world(s0 + w); g = np.random.default_rng(s0 + 10**6 + w); A, Y, T = sums(G, S)
    a, b = stat(T); assert abs(a - C.tee(C.join(T))) < 1e-9 and abs(stat(T)[1] - max(C.tee(C.join(np.delete(T, np.s_[i:i + L], 0))) for i in sorted({*range(0, len(T) - L + 1, STEP), len(T) - L}))) < 1e-9
    r = []
    for q in (0., 2 / 3, 1.):
        f = g.integers(0, 2, (500, len(T), 1)) * 2. - 1; t, u = stat(f * T + (C.signal(A, Y, [q * v for v in C.RHO]) if q else 0)); r += [(t <= CUT).mean(), (u <= CUT).mean()]
    P.append(r)
    for k, (f, d) in F.items(): O[k].append(stat(sums(*f(G, S, 14 + int(g.integers(0, n - d))))[2]))
P = np.array(P); print(f"{n} วัน · {W} โลก · seed {s0}")
for i, q in enumerate(("ไม่มีสัญญาณ", "ครึ่งหนึ่งของ FL-1", "สามในสี่")): print(f"{q}: พบ {P[:, 2 * i].mean():.3f} · พบและยืนเมื่อตัดช่วง {P[:, 2 * i + 1].mean():.3f}")
for k, v in O.items(): v = np.array(v); print(f"{k}: t เปลี่ยน {np.mean(v[:, 0] - np.array(O['ไม่มีความผิด'])[:, 0]):+.2f} · พบ {np.mean(v[:, 0] <= CUT):.2f} · พบและยืนเมื่อตัดช่วง {np.mean((v[:, 0] <= CUT) & (v[:, 1] <= CUT)):.2f}")
