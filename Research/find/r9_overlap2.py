# ตรวจ c ด้วยสูตรที่ผู้ตรวจเขียนเอง (in1_recompute.indicators) บนราคาสุ่มหลายแบบ รวมข้ามกรอบเวลา · ไม่เปิดราคาทอง
import sys, numpy as np
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import in1_recompute as I
def world(kind, rng, days=500):
    n = days * 1380; z = rng.normal(size=n); s = np.ones(n)
    if kind != "คงที่":
        d = np.zeros(days)
        for i in range(1, days): d[i] = .95 * d[i - 1] + .15 * rng.normal()
        h = .6 * np.sin(np.arange(1380) / 1380 * 2 * np.pi); s = np.exp(np.repeat(d, 1380) + np.tile(h, days))
    if kind == "ผันผวนเกาะกลุ่ม หางหนา": z = rng.standard_t(3, n) / np.sqrt(3)
    r = z * s * 3e-4
    if kind == "กลับตัว":
        r = r.copy()
        for h in range(60, n - 60, 60): r[h:h + 60] -= .1 * r[h - 60:h].sum() / 60
    q = 1500 * np.exp(np.cumsum(r)); return np.r_[1500., q[:-1]], q
for kind in ("คงที่", "ผันผวนเกาะกลุ่ม หางหนา", "กลับตัว"):
    o, q = world(kind, np.random.default_rng(77)); allx = []
    for m in (5, 15, 60, 240):
        k = len(q) // m; O = o[:k * m:m]; Q = q[:k * m].reshape(k, m); H = np.maximum(O, Q.max(1)); L = np.minimum(O, Q.min(1)); R = I.indicators(O, H, L, Q[:, -1]); X = np.array([x for n, x in R.items() if n.endswith("สถานะ")], float); X = X[(X != 0).mean(1) > .6]; w = 1200 // max(1, m // 60) if m >= 60 else 1500
        C = np.corrcoef(X[:, min(w, 400) if m == 240 else w:]); u = np.triu_indices(len(C), 1); end = np.arange(60, k * m + 1 if False else len(q), 60); idx = end // m - 1; allx.append(np.where(idx >= 0, X[:, np.maximum(idx, 0)], 0)[:, 1700:])
        print(kind, f"M{m} กติกา {len(X)} c {C[u].mean():.3f}", end=" · ")
    A = np.concatenate(allx); C = np.corrcoef(A); u = np.triu_indices(len(C), 1); g = np.repeat(range(4), [len(a) for a in allx]); cr = g[u[0]] != g[u[1]]; print(f"รวมสี่กรอบเวลา {len(A)} สัญญาณ c {C[u].mean():.3f} ข้ามกรอบ {C[u][cr].mean():.3f}")
