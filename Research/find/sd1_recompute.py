# -*- coding: utf-8 -*-
"""sd1_recompute — Engineer คำนวณ SD-1 ซ้ำจาก CSV ดิบ ไม่ import module ของโครงการ
usage: sd1_recompute.py <ข้อมูล MX-1> <ไฟล์ผลของ test> null <seed> <จำนวน> <out.npz> | sum <npz…> | post <seed>
คำนวณทีละชุดสลับด้วย QR (ไม่ใช่สูตร batch ของโครงการ) · post = ตรวจหลังเห็นผล ในช่องเดิม"""
import csv, os, re, sys
from datetime import datetime, date
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
D, RES, MODE = sys.argv[1:4]
def read(f, fmt):
    o = {}
    for a, *b in list(csv.reader(open(os.path.join(D, f), encoding="utf-8")))[1:]:
        if b and b[0].strip() not in ("", "."): o[datetime.strptime(a, fmt).date()] = float(b[0])
    return o
gold = read("fix.csv", "%d %b %Y"); fx = {c: read(f"s_XUDL{c}.csv", "%d %b %Y") for c in ("USS", "JYD", "SFD", "ERD")}
day = sorted(d for d in gold if all(d in v for v in fx.values())); N = len(day)
assert day[0] == date(1979, 1, 2) and day[-1] == date(2016, 12, 30), (day[0], day[-1])
lev = [np.log([gold[d] for d in day]), (-np.log([fx["USS"][d] for d in day]) + sum(np.log([fx[c][d] for d in day]) for c in ("JYD", "SFD", "ERD"))) / 4]
age = []
for c, lg in (("DGS10", 0), ("NASDAQCOM", 1), ("DCOILWTICO", 1)):
    s = read(c + ".csv", "%Y-%m-%d"); k = sorted(s); out = []; ag = []; p = -1
    for d in day:
        while p + 1 < len(k) and k[p + 1] <= d: p += 1
        out.append(np.nan if p < 0 else (np.log(s[k[p]]) if lg else s[k[p]])); ag.append(0 if p < 0 else (d - k[p]).days)
    lev.append(np.array(out)); age.append(ag)
r = np.array([np.diff(x) for x in lev]); beg = [int(np.isnan(x).sum()) for x in lev]; r = np.nan_to_num(r); n = r.shape[1]
mu = np.array([r[j, beg[j]:].mean() for j in range(5)]); e = r - mu[:, None]
for j in range(5): e[j, :beg[j]] = 0
mm = r - e
I = np.arange(250, n - 1); roll = lambda a, w: np.concatenate([np.full(w, np.nan), np.lib.stride_tricks.sliding_window_view(a, w).sum(1)])   # ตัวที่ i = ผลรวม w ตัวที่จบก่อน i
vol = np.sqrt(roll(e[0] ** 2, 60)[I] / 60)
CELL = [(j, h) for j in range(5) for h in (1, 5)]; NM = [f"{a} {h} วัน" for a in ("ทอง", "ดอลลาร์", "ดอกเบี้ย", "หุ้น", "น้ำมัน") for h in (1, 5)]; q252 = 252 ** .5
def sig(a, h): return np.clip(roll(a, h)[I] / np.sqrt(roll(a ** 2, 60)[I] / 60 * h), -2, 2)
def score(A, norm=True, ctrl=True, ret=None):
    y = (A[0] if ret is None else ret)[I + 1] / (vol if norm else 1.)
    Z = np.column_stack([np.ones(len(I))] + ([np.sign(roll(A[0], L)[I]) for L in (20, 60, 250)] + [sum(np.sign(roll(A[1], L)[I]) for L in (20, 60, 250))] if ctrl else [])); o = [None] * 10
    for s in sorted(set(beg)):
        c = [k for k, (j, _h) in enumerate(CELL) if beg[j] == s]; V = np.column_stack([sig(A[CELL[k][0]], CELL[k][1])[s:] for k in c] + [y[s:]]); Q, _ = np.linalg.qr(Z[s:]); V = V - Q @ (Q.T @ V)
        for a, k in enumerate(c): o[k] = V[:, a] * V[:, -1]
    return o
def lrv(q, K=5): return q @ q + 2 * sum((1 - k / (K + 1)) * (q[k:] @ q[:-k]) for k in range(1, K + 1))
def tt(q, K=5): return q.sum() / np.sqrt(lrv(q, K))
Q = score(r); t = np.array([tt(q) for q in Q])
if MODE == "null":
    g = np.random.default_rng(int(sys.argv[4])); m = int(sys.argv[5]); T = np.empty((m, 10)); DEC = np.empty((m, 10)); 
    Y = np.array([day[i + 2].year for i in I])
    for b in range(m):
        q = score(e * np.where(g.random(n) < .5, -1., 1.) + mm); T[b] = [tt(x) for x in q]
        DEC[b] = [sum(tt(x[w]) ** 2 for z in (1979, 1989, 1999, 2009) for w in [(Y[beg[j]:] >= z) & (Y[beg[j]:] < z + 10)] if w.sum() > 250) for (j, _h), x in zip(CELL, q)]
    np.savez(sys.argv[6], T=T, DEC=DEC, seed=int(sys.argv[4])); sys.exit()
if MODE == "sum":
    F = [np.load(f) for f in sys.argv[4:]]; txt = open(RES, encoding="utf-8").read(); S = [np.abs(z["T"]).max(1) for z in F]; A = np.concatenate(S); cut = np.quantile(A, .95); bad = []
    print(f"{n} ผลตอบแทน {day[0]} ถึง {day[-1]} · วันตัดสิน {len(I)} · น้ำมันเริ่ม {day[beg[4]]} · สลับ {len(A)} ครั้ง")
    P = lambda x: (1 + (A >= x).sum()) / (1 + len(A)); print(f"max|t| {np.abs(t).max():.3f} · p {P(np.abs(t).max()):.4f} · รายชุดเลขสุ่ม " + " · ".join(f"seed {int(z['seed'])}: p {(1 + (s >= np.abs(t).max()).sum()) / (1 + len(s)):.4f} เกณฑ์ {np.quantile(s, .95):.3f}" for z, s in zip(F, S)) + f" · เกณฑ์รวม {cut:.3f}")
    Y = np.array([day[i + 2].year for i in I]); C = 2.797
    for k, ((j, h), nm, q) in enumerate(zip(CELL, NM, Q)):
        s = beg[j]; u = q252 / len(q) ** .5; b = q.sum() / (q @ q) ** .5 * u; w = [c * (lrv(q) / (q @ q)) ** .5 * u for c in (C, cut)]; L = [x for x in txt.splitlines() if x.startswith(nm)]; v = [float(x) for x in re.findall(r"[+-]?\d+\.\d+", L[0])]
        x = np.sign(t[k]) * sig(r[j], h)[s:] / vol[s:]; tu = np.abs(np.diff(x, prepend=0.)); net = [((z := x * r[0][I + 1][s:] - c * tu).mean() / z.std() * q252) for c in (0., .00015, .0005)]; y = Y[s:]; dec = [tt(q[(y >= z) & (y < z + 10)]) for z in (1979, 1989, 1999, 2009)]
        v2 = [float(x) for x in re.findall(r"= ([+-]\d+\.\d+)", L[1])] + [float(x) for x in re.findall(r"[+-]\d+\.\d+", L[1].split("t ราย 10 ปี")[1])]
        mine = [t[k], b, b - w[0], b + w[0]]; ref = [v[0], v[2], v[3], v[4]]; d1 = max(abs(a - c) for a, c in zip(mine, ref)); d2 = max(abs(a - c) for a, c in zip(net + dec, v2)); bad += [nm] * (d1 > .0011 or d2 > .0051 or len(v2) != 7)
        print(f"{nm}: t {t[k]:+.3f} · p ปรับแล้ว {P(abs(t[k])):.4f} (test {v[1]:.4f}) · {b:+.3f} · ใช้เกณฑ์ 2.797: {b - w[0]:+.3f} ถึง {b + w[0]:+.3f} · เกณฑ์ของผม: {b - w[1]:+.3f} ถึง {b + w[1]:+.3f} · ต้นทุน " + " / ".join(f"{z:+.2f}" for z in net) + " · ราย 10 ปี " + " / ".join(f"{z:+.2f}" for z in dec) + f" · ต่างจาก test สูงสุด {d1:.4f} / {d2:.4f}")
    print("ตรงกับ test ทุกตัว" if not bad else f"ไม่ตรง {bad}")
    Dn = np.concatenate([z["DEC"] for z in F]); do = np.array([sum(tt(q[(Y[beg[j]:] >= z) & (Y[beg[j]:] < z + 10)]) ** 2 for z in (1979, 1989, 1999, 2009)) for (j, _h), q in zip(CELL, Q)])
    print(f"[post-hoc] ผลรวม t² ราย 10 ปี ทั้ง 10 ช่อง {do.sum():.1f} · p {(1 + (Dn.sum(1) >= do.sum()).sum()) / (1 + len(Dn)):.3f} · ช่องสูงสุด {NM[do.argmax()]} {do.max():.1f} · p {(1 + (Dn.max(1) >= do.max()).sum()) / (1 + len(Dn)):.3f}")
if MODE == "post":
    show = lambda nm, qs, K=5: print(f"[post-hoc] {nm}: " + " · ".join(f"{tt(q, K):+.2f}" for q in qs) + f" · max|t| {max(abs(tt(q, K)) for q in qs):.2f}")
    print("ลำดับช่อง:", " · ".join(NM)); show("ตาม card", Q)
    for K in (0, 1, 10, 20): show(f"ตัวหารรวมสหสัมพันธ์ {K} วัน", Q, K)
    show("ไม่หารความผันผวน", score(r, norm=False)); show("ไม่หักแนวโน้ม (หักค่าเฉลี่ยอย่างเดียว)", score(r, ctrl=False))
    z = e[0]; print("[post-hoc] สหสัมพันธ์ผลทองหารความผันผวน ห่าง 1–5 วัน:", [round(float(np.corrcoef((y := z[I + 1] / vol)[k:], y[:-k])[0, 1]), 3) for k in range(1, 6)], "se", round(len(I) ** -.5, 3))
    print("[post-hoc] ส่วนแบ่งของคะแนน² จาก 10 วันแรงสุดต่อช่อง:", [round(float(np.sort(q ** 2)[-10:].sum() / (q @ q)), 3) for q in Q])
    show("ตัด 10 วันที่คะแนนแรงสุดต่อช่อง", [q[np.argsort(np.abs(q))[:-10]] for q in Q])
    c5 = np.clip(r[0], None, None).copy(); c5[I + 1] = np.clip(r[0][I + 1] / vol, -4, 4) * vol; show("ตัดผลทองที่ ±4 เท่าของความผันผวน", score(r, ret=c5))
    ag = np.array(age); mk = [np.ones(len(I), bool)] * 4 + [ag[a][I] == 0 for a in (0, 0, 1, 1, 2, 2)]; print("[post-hoc] วันที่ค่าตลาดเป็นค่าเก่า ณ วันตัดสิน:", [int((ag[a][I] > 0).sum()) for a in range(3)]); show("เฉพาะวันที่ค่าตลาดเป็นของวันนั้น", [q[(np.ones(len(I), bool) if j < 2 else ag[j - 2][I] == 0)[beg[j]:]] for (j, _h), q in zip(CELL, Q)])
    gap = np.array([(day[i + 2] - day[i + 1]).days for i in I]); show("เฉพาะช่วงถือไม่เกิน 4 วันปฏิทิน", [q[gap[beg[j]:] <= 4] for (j, _h), q in zip(CELL, Q)])
    g = np.random.default_rng(int(sys.argv[4])); m = len(I); lo = []
    for k, q in enumerate(Q):
        B = []
        for _ in range(2000):
            st = g.integers(0, len(q), len(q) // 20 + 1); ix = ((st[:, None] + np.arange(20)) % len(q)).ravel()[:len(q)]; x = q[ix]; B.append(x.mean() / (x @ x / len(x)) ** .5 * q252)
        se = np.std(B); u = q252 / len(q) ** .5; lo.append(f"{NM[k]} {se:.3f}/{(lrv(q) / (q @ q)) ** .5 * u:.3f}")
    print("[post-hoc] se ของค่ากลาง: สุ่มก้อน 20 วัน / สูตรของใบ:", " · ".join(lo))
