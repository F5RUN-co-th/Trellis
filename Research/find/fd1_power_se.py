# -*- coding: utf-8 -*-
"""Engineer: วัดความไว FD-1 แยก ไม่ import module ของโครงการ · ผลสลับเครื่องหมายเท่านั้น · usage: <fix.csv> <seed> <โหมด cut|1|5|noise> [cut]"""
import csv, sys, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
p = np.log([float(b) for a, b in list(csv.reader(open(sys.argv[1], encoding="utf-8")))[1:] if b.strip()]); r = np.diff(p); n = len(r); mu = r.mean(); e = r - mu; g = np.random.default_rng(int(sys.argv[2])); mode = sys.argv[3]
I = np.arange(250, n - 1); s2 = np.convolve(e ** 2, np.ones(60))[59:n]; vol = np.sqrt(s2[I - 60] / 60); q252 = 252 ** .5; B = 50
def cs(a): return np.concatenate([np.zeros((len(a), 1)), a.cumsum(1)], 1)
def x_of(c, c2, h, t): return np.clip((c[:, t] - c[:, t - h]) / np.sqrt((c2[:, t] - c2[:, t - 60]) / 60 * h), -2, 2)
def ev(R, ctrl=True):
    """→ t (B,2) · ค่ากลางหลังหัก (ต่อปี) · กำไรต่อความเสี่ยงของ x·y ก่อนหัก (หักค่าเฉลี่ย x และ y)"""
    c, c2 = cs(R), cs(R ** 2); X = [x_of(c, c2, h, I) for h in (1, 5)]; y = R[:, I] / vol; t = np.empty((len(R), 2)); est = t.copy(); raw = t.copy()
    for b in range(len(R)):
        Z = np.column_stack([np.ones(len(I))] + ([np.sign(c[b, I] - c[b, I - L]) for L in (20, 60, 250)] if ctrl else [])); Q = np.linalg.qr(Z)[0]; V = np.column_stack([X[0][b], X[1][b], y[b]]); W = V - Q @ (Q.T @ V); D = V - V.mean(0)
        for a in (0, 1): q = W[:, a] * W[:, 2]; t[b, a] = q.sum() / np.sqrt(q @ q); est[b, a] = q.mean() / np.sqrt((q * q).mean()) * q252; w = D[:, a] * D[:, 2]; raw[b, a] = w.mean() / w.std() * q252
    return t, est, raw
def draw(): return e * np.where(g.random((B, n)) < .5, -1., 1.) + mu
def put(R, h, sr):
    R = R.copy(); c, c2 = cs(R), cs(R ** 2); sd = x_of(c, c2, h, I).std(); c0 = c2.copy()
    for k, i in enumerate(I): R[:, i] += sr / q252 * vol[k] * x_of(c, c0, h, np.array([i]))[:, 0] / sd; c[:, i + 1] = c[:, i] + R[:, i]
    return R
def run(N, f, ctrl=True): z = [ev(f(draw()), ctrl) for _ in range(N // B)]; return [np.concatenate(a) for a in zip(*z)]
if mode == "cut":
    t = run(20000, lambda R: R)[0]; c = np.quantile(np.abs(t).max(1), .95); z = np.abs(run(5000, lambda R: R)[0]).max(1); print(f"วันตัดสิน {len(I)} · เกณฑ์สูงสุดสองช่อง {c:.3f} · เกณฑ์ช่องเดียว {np.quantile(np.abs(t[:, 0]), .95):.3f} / {np.quantile(np.abs(t[:, 1]), .95):.3f} · ไม่ใส่พบ {(z > c).mean():.4f}")
    t = run(6000, lambda R: R, False)[0]; print(f"ไม่หักแนวโน้ม: เกณฑ์ {np.quantile(np.abs(t).max(1), .95):.3f}")
elif mode in "15":
    h = int(mode); a = (h == 5) * 1; C = float(sys.argv[4])
    for sr, N in ((.6, 6000), (.65, 2000)):
        t, est, raw = run(N, lambda R: put(R, h, sr)); k = np.abs(t); print(f"{h} วัน ใส่ {sr}: ช่องนี้พบ {(k[:, a] > C).mean():.4f} · ช่องใดก็ได้พบ {(k.max(1) > C).mean():.4f} (se {(.19 / N) ** .5:.4f}) · ได้จริงก่อนหักแนวโน้ม {raw[:, a].mean():.3f} · หลังหัก {est[:, a].mean():.3f} · เกณฑ์ {C - .02:.3f} / {C + .02:.3f} ได้ {(k[:, a] > C - .02).mean():.3f} / {(k[:, a] > C + .02).mean():.3f}", flush=True)
    t = run(2000, lambda R: put(R, h, .6), False)[0]; print(f"{h} วัน ใส่ 0.6 ไม่หักแนวโน้ม: ช่องนี้พบที่เกณฑ์เดียวกัน {(np.abs(t[:, a]) > C).mean():.3f}")
else:
    C = float(sys.argv[4]); w = np.r_[np.full(250, vol[0]), vol, vol[-1]][:n + 1]
    w = np.concatenate([np.full(250, vol[0]), vol, np.full(n + 1 - 250 - len(vol), vol[-1])])
    for f, ph in ((.1, 0.), (.2, 0.), (.2, .8)):
        def noisy(R):
            z = g.normal(size=(B, n + 1)) * f
            if ph:
                for i in range(1, n + 1): z[:, i] = ph * z[:, i - 1] + (1 - ph ** 2) ** .5 * z[:, i]
            return R + np.diff(z * w, axis=1)
        t, est, _ = run(1500, noisy); print(f"ราคาคลาดเคลื่อน {f} เท่าของความผันผวนรายวัน{' (คลาดต่อเนื่องข้ามวัน 0.8)' if ph else ' (อิสระรายวัน)'}: ค่ากลาง 1 วัน {est[:, 0].mean():+.3f} · 5 วัน {est[:, 1].mean():+.3f} · พบ {(np.abs(t).max(1) > C).mean():.3f}", flush=True)
    def stale(R): S = R.copy(); S[:, 1:] = .9 * R[:, 1:] + .1 * R[:, :-1]; return S
    t, est, _ = run(1500, stale); print(f"ราคาปรับตัวช้า (10% ของการเคลื่อนมาในวันถัดไป): ค่ากลาง 1 วัน {est[:, 0].mean():+.3f} · 5 วัน {est[:, 1].mean():+.3f} · พบ {(np.abs(t).max(1) > C).mean():.3f}")
