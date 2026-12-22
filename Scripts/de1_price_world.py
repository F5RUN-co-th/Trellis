#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""de1_price_world — สอบเทียบสถิติของ card DE-1 บนราคา M1 ที่ไม่มีอะไรให้ทำนาย (martingale) ด้วยตัวแปรและ exit จริง · synthetic
usage: de1_price_world.py check | <out.npz> <seed> <worlds> <vol เกาะกลุ่ม 0/1> <drift ต่อวัน หน่วย sd> | sum <npz…>
check = exit แบบทำพร้อมกันทั้งตารางเทียบ trig_trade ทีละไม้ · แต่ละโลกวัดทั้งแบบไม่มีสัญญาณ และแบบใส่สัญญาณทีละช่อง (INJ) ขนาดเท่า corr ที่จับได้ 80% ของโลกนั้น · sum = false alarm/power ต่อฉาก และ t เฉลี่ยต่อช่อง"""
import os, sys, time
for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[_k] = "1"
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import de1_hourly_direction as D
from dir_features import compute_features, session_derived
from opportunity_unit_v4 import make_triggers
from opportunity_validation import trig_trade, A_ARM, D_TRAIL
from brain_v1_run import PT, SLIP_IN, SLIP_STOP
ND, W0, T0, NB, SPR = 9 * 257, 25, 60, 1321, 30.                              # 9 ปี · อุ่นเครื่อง 25 วัน · 01:00–23:00 (ศุกร์ถึง 20:00)


def world(g, clust, drift):
    n = ND + W0; z = np.zeros(n)
    for i in range(1, n): z[i] = .95 * z[i - 1] + np.sqrt(1 - .95 ** 2) * g.normal()
    sg = 12 * np.exp(.35 * z * clust) / np.sqrt(NB * 4); st = (g.normal(size=(n, NB * 4)) + drift / np.sqrt(NB * 4)) * sg[:, None]; fri = np.arange(n) % 5 == 4; st[fri, (1201 - T0) * 4:] = 0; gap = g.normal(size=n) * sg * np.sqrt(NB * 4) * .05   # gap ข้ามคืนเล็ก
    p = 1300 + np.cumsum(st.ravel()).reshape(n, NB, 4) + np.cumsum(gap)[:, None, None]; c = p[:, :, 3]; o = np.r_[1300., c.ravel()[:-1]].reshape(n, NB); o[:, 0] += gap; h, l = np.maximum(o, p.max(2)), np.minimum(o, p.min(2)); end = np.where(fri, 1200, 1380) - T0
    H, L = h.max(1), l.min(1); R = np.array([(H - L)[max(0, i - 14):i].mean() if i else 1. for i in range(n)]); T = dict(O=o[:, 0], C=c[:, -1], H=H, L=L); J = np.arange(W0, n); S = D.SLOTS; k = len(D.OPEN); a = np.array([s * 60 - 1 - T0 for s in S]); X = np.full((ND, len(D.DAY), len(D.USE)), np.nan); E = np.full((ND, k, len(D.ONAMES)), np.nan); live = ~(fri[J][:, None] & (np.array(S) > 18))
    for i, j in enumerate(J):
        e = min(1320 - T0, end[j] + 1); hh, ll, cc = h[j, :e], l[j, :e], c[j, :e]; lt, sh = make_triggers(hh, ll, cc, H[j - 1], L[j - 1], "both", 60); sd = session_derived(o[j, :e], hh, ll, cc)
        for s in range(len(S)):
            if s < k: E[i, s] = D.open_feats(T, j, hh, ll, cc, int(a[s]), R[j])
            elif live[i, s]: X[i, s - k] = np.array(compute_features(hh, ll, cc, lt, sh, *sd, int(a[s]), H[j - 1], L[j - 1], R[j], 1), float)[D.USE]
    return X, E, exits(o, h, l, c, J, a, end, R, live), R[J], (o, h, l, c, fri, J, a, end)


def exits(o, h, l, c, J, a, end, R, live):
    """กติกาเดียวกับ trig_trade ทุกวัน × ชั่วโมง × ฝั่งพร้อมกัน"""
    r = R[J][:, None, None]; d = np.array([1., -1.])[None, None]; c0 = c[J][:, a][:, :, None]; sp = SPR * PT; ent = np.where(d == 1, c0 + sp + SLIP_IN, c0 - SLIP_IN); stop = ent - d * r; best = ent.copy(); out = np.full(ent.shape, np.nan); fin = end[J][:, None, None]
    for q in range(int(a[0]) + 1, NB):
        on = np.isnan(out) & (q > a)[None, :, None] & live[:, :, None]; oq, hq, lq, cq = (v[J, q][:, None, None] for v in (o, h, l, c)); eod = on & (q == fin); out = np.where(eod, (np.where(d == 1, cq, cq + sp) - ent) * d, out); on &= ~eod
        hit = on & np.where(d == 1, lq <= stop, hq >= stop); px = np.where(d == 1, np.minimum(stop, oq), np.maximum(stop, oq)) - SLIP_STOP * d; out = np.where(hit, (np.where(d == 1, px, px + sp) - ent) * d, out); on &= ~hit
        best = np.where(on, np.where(d == 1, np.maximum(best, cq), np.minimum(best, cq)), best); ns = best - d * D_TRAIL * r; arm = on & ((best - ent) * d >= A_ARM * r); stop = np.where(arm, np.where(d == 1, np.maximum(stop, ns), np.minimum(stop, ns)), stop)
    return out


def check():
    g = np.random.default_rng(1); X, E, P, R, (o, h, l, c, fri, J, a, end) = world(g, 1, 0); n = bad = 0
    for i in g.integers(0, ND, 150):
        j = J[i]; e = end[j] + 1; ctx = dict(o=o[j, :e], h=h[j, :e], l=l[j, :e], c=c[j, :e], sp=np.full(e, SPR), hour=(np.arange(e) + T0) // 60, dow=np.full(e, 5 if fri[j] else 1))
        for s in range(len(a)):
            for z, d in enumerate((1, -1)):
                if np.isfinite(P[i, s, z]): n += 1; bad += abs(trig_trade(ctx, e, int(a[s]), d, R[i]) - P[i, s, z]) > 1e-9
    y = (P[..., 0] - P[..., 1]) / R[:, None]; print(f"exit เทียบ trig_trade: {n} ไม้ ไม่ตรง {bad} · โยนเหรียญ {np.nanmean(P / R[:, None, None]):+.4f} R · sd (long − short)/R {np.nanstd(y):.3f}"); return 1 if bad else 0


SCEN = {"vol 1 drift 0.02": 300, "vol 0 drift 0.0": 100}                      # ฉากที่ต้องครบ : จำนวนโลกขั้นต่ำ
INJ = [("ทั้งวัน", "ret60"), ("ทั้งวัน", "dist_pdh"), ("02–05", "ret5d"), ("02–05", "open_ret")]


def run(path, seed, W, clust, drift):
    t0 = time.time(); p, ts, hit, k = [], [], [], len(D.OPEN)
    for w in range(W):
        g = np.random.default_rng([seed, w]); X, E, P, R, _ = world(g, clust, drift); y = (P[..., 0] - P[..., 1]) / R[:, None]; y = np.where(np.isfinite(y), y, 0); Zx, Ze = D.trail(X), D.trail(E)
        T, N = D.parts(Zx, Ze, y); M = D.null(T, g, 1000); t = D.tstat(T); ts.append(t); p.append(D.pval(M, t).min()); det = (np.quantile(M, .95) + D.Z80) * np.sqrt((T ** 2).sum(0)) / N; h = []
        for b, f in INJ:
            q = slice(0, k) if b == "02–05" else slice(k, None); z = Ze[..., D.ONAMES.index(f)] if b == "02–05" else Zx[..., D.NAMES.index(f)]; v = y.copy(); m = (v[:, q] != 0) & (z != 0); v[:, q] += det[D.CELLS.index((b, f))] * np.sqrt((y[:, q][m] ** 2).mean()) / np.sqrt((z[m] ** 2).mean()) * z * m; U, _N = D.parts(Zx, Ze, v); h.append(D.pval(D.null(U, g, 500), D.tstat(U)).min() <= .05)
        hit.append(h)
    np.savez(path, p=p, t=ts, hit=hit, key=f"vol {clust} drift {drift}", code=D.code_sha(), seed=seed); print(f"{path}: {W} โลก {time.time() - t0:.0f}s", flush=True); return 0


def total(files):
    Z = [np.load(f) for f in files]; bad = 0; allp = []; allm = []; se = lambda q, n: np.sqrt(q * (1 - q) / n)
    if {str(z["code"]) for z in Z} != {D.code_sha()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[price_world] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    lack = [k for k, n in SCEN.items() if sum(len(z["p"]) for z in Z if str(z["key"]) == k) < n]
    if lack: print(f"[price_world] FAIL: ฉากไม่ครบหรือโลกไม่ถึงขั้นต่ำ {lack}"); return 1
    for k in sorted({str(z["key"]) for z in Z}):
        p, t, h = (np.concatenate([z[c] for z in Z if str(z["key"]) == k]) for c in ("p", "t", "hit")); n = len(p); fa = np.mean(p <= .05); weak = h.mean(0) < .8 - 2 * se(.8, n); bad += (fa > .05 + 2 * se(.05, n)) + weak.any(); allp.append(p); allm.append(t.mean(0)); m, s = t.mean(0), t.std(0); i = np.argsort(-np.abs(m))[:4]
        print(f"{k}: false alarm {fa:.3f} จาก {n} โลก (se {se(.05, n):.3f}) · sd ของ t {s.min():.2f}–{s.max():.2f} · t เฉลี่ยห่างศูนย์สุด " + " ".join(f"{D.CELLS[q][0]}/{D.CELLS[q][1]}={m[q]:+.2f}" for q in i))
        print("   power ที่ corr จับได้: " + " · ".join(f"{b}/{f} {q:.2f}" for (b, f), q in zip(INJ, h.mean(0))))
    p = np.concatenate(allp); print(f"รวมทุกฉาก: false alarm {np.mean(p <= .05):.3f} จาก {len(p)} โลก · rms ของ t เฉลี่ยต่อช่อง " + " ".join(f"{np.sqrt((q ** 2).mean()):.3f}" for q in allm)); bad += np.mean(p <= .05) > .05 + 2 * se(.05, len(p))
    print("[price_world] " + ("PASS" if not bad else "FAIL")); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    if a[1:] == ["check"]: return check()
    if len(a) > 2 and a[1] == "sum": return total(a[2:])
    if len(a) == 6: return run(a[1], int(a[2]), int(a[3]), int(a[4]), float(a[5]))
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
