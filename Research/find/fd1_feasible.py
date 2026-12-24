# -*- coding: utf-8 -*-
"""fd1_feasible — วัดความไวก่อนเปิด card FD-1: ผลตอบแทน 1 หรือ 5 วันล่าสุดของทองเอง ทายทิศของทองช่วง fixing วัน i ถึง i+1 (เข้าทันทีหลัง fixing ที่ใช้เป็นสัญญาณ) เกินกว่าแนวโน้ม 20/60/250 วันไหม · ผลสลับเครื่องหมายเท่านั้น ไม่พิมพ์ค่าจริง
usage: fd1_feasible.py <Scripts> <fix.csv ของ CLAIM-0030> <seed>"""
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, fx1_dollar_lead as F
T = F.T; H = (1, 5); yr, lp = T.load(sys.argv[2]); r = np.diff(lp); m = r.mean(); e = r - m; vol = T.vols(e); n = len(r); i = T.days(n); g = np.random.default_rng(int(sys.argv[3])); q252 = F.q252


def rms(x): c = F.level(x ** 2); return np.sqrt(np.maximum((c[..., T.V:] - c[..., :-T.V]) / T.V, 1e-12))
def sig(c, v, h, i): return np.clip((c[..., i] - c[..., i - h]) / (v[..., i - T.V] * np.sqrt(h)), -2, 2)          # ใช้ผลตอบแทนถึง i-1 = ราคาถึง fixing i
def stats(R):
    c, v = F.level(R), rms(R); _b, u = F.clear(F.signs(c, i), *[sig(c, v, h, i) for h in H], R[..., i] / vol[i - T.V]); q = u[:-1] * u[-1]; return np.moveaxis(q.sum(-1) / np.sqrt((q ** 2).sum(-1)), 0, -1)          # R[i] = fixing i ถึง i+1


def flip(B): return e * F.flips(g, B, n) + m
def inject(R, h, rho):
    c, v = F.level(R), rms(R); sd = sig(c, v, h, i).std(); R = R.copy()
    for t in i: R[:, t] += rho * vol[t - T.V] * sig(c, v, h, np.array([t]))[:, 0] / sd; c[:, t + 1] = c[:, t] + R[:, t]
    return R


N = np.concatenate([np.abs(stats(flip(100))).max(-1) for _ in range(100)]); cut = np.quantile(N, .95); print(f"[SIM] {n} ผลตอบแทน · {len(i)} วันตัดสิน · 2 ช่อง · เกณฑ์ max|t| {cut:.3f} (สลับ 10,000)", flush=True)
for a, h in enumerate(H):
    x = sig(F.level(r), rms(r), h, i) / vol[i - T.V]; w = np.abs(np.diff(np.r_[0., x])); cost = w.mean() / np.sqrt(((x * r[i]) ** 2).mean()) * q252 * .00015
    print(f"{h} วัน · ต้นทุน 0.015% ต่อขา กินราว {cost:.2f} ต่อปี · พบ " + " · ".join(f"{s} ต่อปี {np.mean([(np.abs(stats(inject(flip(100), h, s / q252)))[:, a] > cut).mean() for _ in range(10)]):.3f}" for s in (.4, .5, .6, .7)), flush=True)
