# -*- coding: utf-8 -*-
"""sd1_feasible — ความไวของผลตอบแทน 1 และ 5 วันล่าสุด (ทอง ดอลลาร์ ดอกเบี้ย หุ้น น้ำมัน) ต่อทองวันถัดไป หลังหักแนวโน้ม 20/60/250 วันของทองและแนวโน้มดอลลาร์ · รายวัน 1979–2016 · sim
สัญญาณ ณ วัน i = ผลตอบแทน h วันล่าสุดหารความผันผวน 60 วันของตลาดนั้น ตัดที่ ±2 · เข้าที่ fixing i+1 ออก i+2 (เหมือน MX-1)
ใช้เฉพาะผลที่สลับเครื่องหมายทุกตลาดพร้อมกันรายวัน · ไม่พิมพ์ t ของข้อมูลจริง · usage: sd1_feasible.py <โฟลเดอร์ Scripts> <โฟลเดอร์ข้อมูล MX-1>"""
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, mx1_macro_trend as M
F, T = M.F, M.T; H = (1, 5); NM = ["ทอง", "ดอลลาร์"] + list(M.MK.values()); q = M.q252
yr, R, start, k = M.load(sys.argv[2]); E, m = M.center(R, start); V = np.stack([T.vols(e) for e in E]); vol = V[0]; i = T.days(R.shape[1]); S0 = [0, 0] + list(start); g = np.random.default_rng(4343)


def raw(c, j, h, t): return np.clip((c[..., t] - c[..., t - h]) / (np.maximum(V[j, t - T.V], 1e-9) * np.sqrt(h)), -2, 2)
def stats(B):
    Z, _X, y = M.parts(B, vol); return np.stack([F.stat(raw(F.level(B[:, j]), j, h, i)[:, s:], Z[:, s:], y[:, s:]) for j, s in enumerate(S0) for h in H], -1)


def inject(B, j, h, rho):
    """ทองของวันที่ถือ += rho × ความผันผวน × (สัญญาณ ÷ sd) · เดินทีละวันเพราะสัญญาณของทองเองเปลี่ยนตามผลที่ใส่"""
    B = B.copy(); s = S0[j]; c = F.level(B[:, j]); sd = raw(c, j, h, i[s:]).std()
    for t in i[s:]:
        x = raw(c, j, h, np.array([t]))[:, 0] / sd; B[:, 0, t + 1] += rho * vol[t - T.V] * x
        if j == 0: c[:, t + 2] = c[:, t + 1] + B[:, 0, t + 1]
    return B


def many(n, f=lambda B: B): return np.concatenate([np.abs(stats(f(M.flip(E, m, g, 50)))) for _ in range(n // 50)])
A = many(4000); cut = np.quantile(A.max(-1), .95); z = (many(2000).max(-1) > cut).mean(); print(f"วัน {len(i)} · ช่อง {A.shape[1]} · เกณฑ์ max|t| {cut:.3f} · เกณฑ์รายช่อง {np.quantile(A, .95, axis=0).round(2)} · ไม่ใส่สัญญาณพบ {z:.4f}", flush=True)
B = M.flip(E, m, g, 50)
for a, (j, h) in enumerate((j, h) for j in range(len(NM)) for h in H):
    x = raw(F.level(B[:, j]), j, h, i[S0[j]:]); x = x / x.std(); turn = np.abs(np.diff(x, axis=-1)).mean(); w = vol[i[S0[j]:] - T.V]; cost = .00015 * np.abs(np.diff(x / w, axis=-1)).mean() * q
    p = [(many(400, lambda B: inject(B, j, h, s / q))[:, a] > cut).mean() for s in (.4, .6, .8)]; print(f"{NM[j]} {h} วัน: หมุนต่อวัน {turn:.2f} · ต้นทุน 0.015% ต่อขา = {cost:.2f} ต่อปี · ช่องนี้พบที่ 0.4/0.6/0.8 ต่อปี = " + " / ".join(f"{v:.3f}" for v in p), flush=True)
