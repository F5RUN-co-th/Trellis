#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ma1_recompute — คำนวณผลชั้น 1 ของใบ MA-1 ซ้ำ (SIM-SEARCH ทอง M1 2012–2020) · เขียนก่อนเปิดผล
อิสระ: อ่าน M1 ดิบ ราคากลาง เวลาเข้าออก การเลือกทีละไม้ กำไรต่อไม้ ความแกว่ง เส้นรอด เลขสุ่ม ช่วง p คำตัดสิน เข้าช้า 1 นาที ผลของใบ · ใช้ตัวช่วยของ in2_recompute ซึ่งไม่ import code ของใบ
ไม่อิสระ: เวลาและฝั่งของสัญญาณ (สภาพ โมเดล สูตร) มาจาก layer1.npz
usage: ma1_recompute.py M1DIR layer1.npz ma1_test.out"""
import math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from in2_recompute import load, line, flips, tval, PRICE, COST, DAY
import numpy as np
Z80 = .8416


def main(src, npz, out):
    t, o, c, sp = load(src); L = np.load(npz); names = [str(x) for x in L["names"]]; mid = o + sp / 2; at = lambda q: np.searchsorted(t, q); text = open(out, encoding="utf-8").read().splitlines(); assert len(names) == 108
    days = np.unique(t // DAY); span = (t[-1] - t[0]) / DAY / 365.25; day = lambda x: int(np.datetime64(x, "D").astype(int)); R, D = [], []
    for i, n in enumerate(names):
        rule = n[0] == "ค"; gap, first = (60 / 252, int(days[60])) if rule else (2., day("2014-01-01")) if "สูตร" in n else (1., day("2013-01-01")); x = dict(n=n, rule=rule, N=0, same=True, err=0.); R.append(x)
        a, z, s, hold = L[f"{i}_a"], L[f"{i}_z"], L[f"{i}_side"].astype(int), int(L["hold"][i]); assert hold == int(n.split("ถือ ")[1].split()[0])
        if not len(a): D.append(None); continue
        ia, iz, q = at(a), at(z), a // 15 * 15; assert (t[ia] == a).all() and (t[iz] == z).all() and (np.diff(a) > 0).all() and a.min() // DAY >= first, n
        assert (a - q <= 5).all() and (at(q) == ia).all() and (at(a + hold) == iz).all() and (z - a - hold <= 5).all() and (a // DAY == z // DAY).all(), n
        k, free = [], -1
        for j in range(len(a)):
            if a[j] >= free: k.append(j); free = z[j]
        k = np.array(k); g = s[k] * (mid[iz[k]] / mid[ia[k]] - 1); S = math.sqrt((g ** 2).mean()); d = np.searchsorted(days, a[k] // DAY); same = all(np.array_equal(v[k], L[f"{i}_t_{w}"]) for v, w in ((a, "a"), (z, "z"), (s, "s")))
        u = np.minimum(at(a[k] + 1), len(t) - 1); late = (s[k] * (mid[iz[k]] / mid[u] - 1)).mean() / S; q = np.bincount(d, g, len(days)); D.append(q); x.update(N=len(k), S=S, g=g.mean() / S, late=late, need=line(S, len(k) / (span - gap) * 5), se=math.sqrt((q ** 2).sum()) / len(k) / S, bp=g.mean() * 1e4, r=g, d=d, q=q, yr=(a[k] // DAY).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970, same=same, err=np.abs(g - L[f"{i}_t_g"]).max() if same else np.inf)
    live = [i for i, q in enumerate(D) if q is not None]; E = np.array([D[i] for i in live]).T; M, T = flips(E, np.random.default_rng(987654321), 40000); cr = np.quantile(M, .95); MW, TW = flips(E, np.random.default_rng(55), 20000, (days + 3) // 7); bad = []
    print(f"[SIM-SEARCH 2012–2020 · คำนวณซ้ำ] แท่ง {len(t)} · วัน {len(days)} · ช่องที่มีไม้ {len(live)} · ค่าวิกฤต สลับรายวัน {cr:.3f} · สลับทั้งสัปดาห์ {np.quantile(MW, .95):.3f}")
    for j, i in enumerate(live):
        x = R[i]; side = -1 if x["rule"] and float(re.search(r" g ([+-][\d.]+) \[", next(l for l in text if l.startswith(x["n"] + " · ")))[1]) < 0 else 1   # ฝั่งสวน: ไม้ใน layer1 กลับฝั่งแล้ว
        l = next(l for l in text if l.startswith(x["n"] + " · ")); w = re.search(r"· (\d+) ไม้ · แกว่ง ([\d.]+) bp · เส้นรอด ([\d.]+) · จับได้ ([\d.]+) · g ([+-][\d.]+) \[.*?\] p ([\d.]+) · เข้าช้า 1 นาที ([+-][\d.]+) · spread [\d.]+ เท่า · (.*)$", l)
        p, pw = ((1 + (m >= abs(v[j]) - 1e-9).sum()) / (len(m) + 1) for m, v in ((M, T), (MW, TW))); up = x["g"] + cr * x["se"]; sig = p <= .05 and x["g"] > 0; v = "ผ่านชั้น 1" if sig and x["g"] >= x["need"] and x["late"] >= x["need"] else "ปิด" if up < x["need"] else "ยังบอกไม่ได้"
        x.update(p=p, pw=pw, v=v, sig=sig, see=(cr + Z80) * x["se"] <= x["need"], up=up, side=side, ok=x["same"] and x["err"] < 1e-9 and int(w[1]) == x["N"] and abs(float(w[2]) - x["S"] * 1e4) < .051 and abs(float(w[3]) - x["need"]) < .0011 and abs(float(w[5]) * side - x["g"]) < .0006 and abs(float(w[7]) - x["late"]) < .0006 and abs(float(w[6]) - p) < .01 and w[8].startswith(v) and (x["rule"] or side == 1)); x["ok"] or bad.append((x["n"], w[8], v))
    print(f"ไม่ตรง {len(bad)} จาก {len(live)}: {bad}"); V = [x for x in R if x["N"]]; eye = [x for x in V if x["see"]]
    print("ผลของใบชั้น 1:", "มีช่องผ่านชั้น 1" if any(x["v"] == "ผ่านชั้น 1" for x in V) else "ไม่ผ่าน (ปิดครบทุกช่องที่จับได้)" if eye and all(x["v"] == "ปิด" for x in eye) else "ยังบอกไม่ได้", "| ผลที่พิมพ์:", *[l for l in text if l.startswith("ผลชั้น 1 ของใบ")]); print(f"จับได้ {len(eye)} ช่อง · ปิด {sum(x['v'] == 'ปิด' for x in V)} · p ≤ 0.05 {sum(x['p'] <= .05 for x in V)} · จับไม่ได้ {[x['n'] for x in V if not x['see']]} · ไม่มีไม้ {[x['n'] for x in R if not x['N']]}")
    z = np.array([math.erfc(abs(tval(x["q"])) / math.sqrt(2)) for x in V]); e = np.argsort(z); m = len(z); bh = np.minimum.accumulate((z[e] * m / np.arange(1, m + 1))[::-1])[::-1]; cm = sum(1 / k for k in range(1, m + 1))
    for h, k in enumerate(e[:15]):
        x = V[k]; f = np.sort(x["q"])[::-1]; print(f"{x['n']}{' (สวน)' if x['side'] < 0 else ''} · {x['N']} ไม้ · g {x['g']:+.3f} ขอบบน {x['up']:+.3f} เส้น {x['need']:.3f} · {x['bp']:+.3f} bp ต้นทุน {COST / PRICE * 1e4:.3f} · เข้าช้า 1 นาที {x['late']:+.3f} · p {x['p']:.4f} สัปดาห์ {x['pw']:.4f} · BH q {min(1, bh[h]):.3f} BY q {min(1, bh[h] * cm):.3f} · ตัด 10 วันดีสุดเหลือ {f[10:].sum() / f.sum():.0%} · {x['v']}\n    ปี: " + " ".join(f"{y}:{x['r'][x['yr'] == y].mean() * 1e4:+.2f}" for y in np.unique(x["yr"])))


if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); main(*sys.argv[1:])
