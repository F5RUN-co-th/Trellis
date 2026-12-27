#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""in2_recompute — คำนวณผลใบ IN-2 ซ้ำโดยผู้ตรวจ (SIM-SEARCH ทอง M1 2012–2020)
อิสระ: อ่าน M1 ดิบ ราคากลาง เวลาเข้าออก การเลือกทีละไม้ กำไรต่อไม้ ความแกว่ง เส้นรอด เลขสุ่ม ช่วง p คำตัดสิน · ไม่ import in2_combo, in1_path, paper_bcp
ไม่อิสระ: เวลาและฝั่งของสัญญาณ (ตัวแปร โมเดล ระดับ 5%/1%) มาจาก layer1.npz
usage: in2_recompute.py M1DIR layer1.npz in2_test.out"""
import math, os, re, sys
for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"): os.environ[k] = "1"
import numpy as np
PRICE, COST, CAP, DAY = 4132.477, .39, 100., 1440
Phi = lambda x: .5 * math.erfc(-x / math.sqrt(2))
tval = lambda q: q.sum() / math.sqrt((q ** 2).sum())


def load(src):
    T, P = [], []
    for y in range(2012, 2021):
        with open(os.path.join(src, f"XAUUSD_M1_{y}.csv"), "rb") as f:
            for l in f:
                c = l.split(b"\t")
                if len(c) < 9 or not c[0][:4].isdigit(): continue
                assert int(c[0][:4]) == y; T.append(c[0] + b"T" + c[1][:5]); P.append((c[2], c[5], c[8]))
    t = np.array([x.decode().replace(".", "-") for x in T], dtype="datetime64[m]").astype(np.int64); p = np.array(P).astype(float)
    assert (np.diff(t) > 0).all(); return t, p[:, 0], p[:, 1], p[:, 2] * .01


def hit(m, s, n):
    """โอกาสที่ทุน CAP หมดภายใน n ไม้ · กำไรสุทธิ m แกว่ง s ต่อไม้ (การเดินแบบมีแนวโน้ม)"""
    r = s * math.sqrt(n); e = -2 * m * CAP / s ** 2; return Phi((-CAP - m * n) / r) + (math.exp(e) * Phi((-CAP + m * n) / r) if e < 700 else 1.)


def line(S, n5):
    s = S * PRICE; lo, hi = COST, COST + 3 * s
    for _ in range(80): g = (lo + hi) / 2; lo, hi = (g, hi) if hit(g - COST, s, n5) > .02 else (lo, g)
    return hi / s


def flips(D, rng, n, block=None):
    """max|t| ของการสลับเครื่องหมายทั้งวัน หรือทั้งก้อนเมื่อให้ block → (การกระจาย, t จริง)"""
    if block is not None: b = np.unique(block, return_inverse=True)[1]; V = np.zeros((b.max() + 1, D.shape[1])); np.add.at(V, b, D); D = V
    U = D / np.sqrt((D ** 2).sum(0)); return np.concatenate([np.abs(rng.choice((-1., 1.), (500, len(U))) @ U).max(1) for _ in range(n // 500)]), U.sum(0)


def main(src, npz, out):
    t, o, c, sp = load(src); L = np.load(npz); names = [str(x) for x in L["names"]]; mid, midc = o + sp / 2, c + sp / 2; at = lambda q: np.searchsorted(t, q)
    txt = [l for l in open(out, encoding="utf-8") if "· รอด:" in l]; assert len(txt) == 12; days = np.unique(t // DAY); yrs = (t[-1] - t[0]) / DAY / 365.25 - 1; first = int(np.datetime64("2013-01-01", "D").astype(int)) * DAY; R, D = [], []
    print(f"[SIM-SEARCH 2012–2020 · ผู้ตรวจ] แท่ง {len(t)} · วัน {len(days)} · ปีที่เทรด {yrs:.3f}")
    for i, n in enumerate(names):
        a, z, s, hold = L[f"{i}_a"], L[f"{i}_z"], L[f"{i}_side"].astype(int), int(L["hold"][i]); ia, iz, q = at(a), at(z), a // 15 * 15
        assert (t[ia] == a).all() and (t[iz] == z).all() and (np.diff(a) > 0).all() and a.min() >= first, n
        assert (a - q <= 5).all() and (at(q) == ia).all(), f"{n}: เข้าต้องเป็นนาทีแรกหลังแท่ง 15 นาทีปิด"
        assert (at(a + hold) == iz).all() and (z - a - hold <= 5).all() and (a // DAY == z // DAY).all(), f"{n}: เวลาออก"
        k, free = [], -1
        for j in range(len(a)):
            if a[j] >= free: k.append(j); free = z[j]
        k = np.array(k); same = all(np.array_equal(v[k], L[f"{i}_t_{w}"]) for v, w in ((a, "a"), (z, "z"), (s, "s"))); g = s[k] * (mid[iz[k]] / mid[ia[k]] - 1); S = math.sqrt((g ** 2).mean()); d = np.searchsorted(days, a[k] // DAY)
        D.append(np.bincount(d, g, len(days))); R.append(dict(n=n, N=len(k), S=S, g=g.mean() / S, a=a[k], z=z[k], s=s[k], r=g, ia=ia[k], iz=iz[k], d=d, same=same, err=np.abs(g - L[f"{i}_t_g"]).max() if same else np.inf))
    D = np.array(D).T; M, T = flips(D, np.random.default_rng(987654321), 40000); cr = np.quantile(M, .95); MW, TW = flips(D, np.random.default_rng(55), 20000, (days + 3) // 7); bad = 0
    print(f"ค่าวิกฤต สลับรายวัน {cr:.3f} · สลับทั้งสัปดาห์ {np.quantile(MW, .95):.3f}\n\n== 1. ตัดสิน 12 ช่อง (ผู้ตรวจ | in2_test.out)")
    for i, x in enumerate(R):
        se = math.sqrt((D[:, i] ** 2).sum()) / x["N"] / x["S"]; p, pw = ((1 + (m >= abs(v[i]) - 1e-9).sum()) / (len(m) + 1) for m, v in ((M, T), (MW, TW))); need, be, u = line(x["S"], x["N"] / yrs * 5), COST / (x["S"] * PRICE), x["g"] + cr * se
        v = ("ผ่านชั้น 1" if p <= .05 and x["g"] >= need else "ปิด" if u < need else "ยังบอกไม่ได้") + (" · มีสัญญาณ" if p <= .05 and x["g"] > 0 else "")
        w = re.search(r"· (\d+) ไม้ · แกว่ง ([\d.]+) bp · เส้นรอด ([\d.]+) .* g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\] p ([\d.]+) · รอด: (.*?) · กำไรต่อปี", txt[i])
        ok = txt[i].startswith(x["n"]) and x["same"] and x["err"] < 1e-9 and int(w[1]) == x["N"] and abs(float(w[2]) - x["S"] * 1e4) < .051 and abs(float(w[3]) - need) < .0011 and abs(float(w[4]) - x["g"]) < .0006 and abs(float(w[6]) - u) < .004 and w[8] == v; bad += not ok
        print(f"{x['n']} · {x['N']} ไม้ · {x['S'] * 1e4:.1f} bp · เส้น {need:.3f} · g {x['g']:+.3f} [{x['g'] - cr * se:+.3f}, {u:+.3f}] p {p:.4f} (สัปดาห์ {pw:.4f}) · {v} | {w[4]} [{w[5]}, {w[6]}] p {w[7]} {w[8]} · {'ตรง' if ok else 'ไม่ตรง'} · ไม้เท่ากัน {x['same']} ต่างสุดต่อไม้ {x['err']:.1e} · จุดคุ้มต้นทุน {be:.3f} ขอบบน{'ต่ำกว่า' if u < be else 'ยังถึง'}")
    print("ไม่ตรง", bad, "จาก 12")
    for i in (0, 1):
        x = R[i]; r, s, ia, iz, a = (x[k] for k in ("r", "s", "ia", "iz", "a")); dt = (a // DAY).astype("datetime64[D]"); Y, H, mo = dt.astype("datetime64[Y]").astype(int) + 1970, a // 60 % 24, dt.astype("datetime64[M]").astype(str); q = D[:, i]; e = np.argsort(-q)
        byday = lambda v, m=slice(None): np.bincount(x["d"][m], v[m], len(days)); one = lambda m: f"{r[m].mean() * 1e4:+.2f} bp g {r[m].mean() / math.sqrt((r[m] ** 2).mean()):+.3f} t {tval(byday(r, m)):+.2f} ({m.sum()})" if m.any() else "-"
        print(f"\n== 2. {x['n']} · กำไรเฉลี่ย {r.mean() * 1e4:+.3f} bp · ต้นทุนวันนี้ {COST / PRICE * 1e4:.3f} bp\nปี: " + " · ".join(f"{y} {one(Y == y)}" for y in range(2013, 2021)))
        print(f"ตัดปี 2020: {one(Y < 2020)} · ตัด มี.ค.–เม.ย. 2020: {one(~np.isin(mo, ['2020-03', '2020-04']))}")
        print("ตัดวันกำไรสูงสุด 1/5/10/20/50 วัน กำไรเหลือ " + " · ".join(f"{q[e[k:]].sum() / q.sum():.0%}" for k in (1, 5, 10, 20, 50)) + " · ตัดวันสุดขั้วข้างละ 10/20 เหลือ " + " · ".join(f"{q[e[k:-k]].sum() / q.sum():.0%} t {tval(q[e[k:-k]]):+.2f}" for k in (10, 20)))
        w = np.clip(r, *np.quantile(r, (.01, .99))); print(f"จำกัดหางข้างละ 1%: {w.mean() * 1e4:+.3f} bp t {tval(byday(w)):+.2f} · ทายถูก {(r > 0).mean():.2%} เสมอ {(r == 0).mean():.2%}")
        print("ชั่วโมง: " + " · ".join(f"{h:02d} {one(H == h)} ส่วน {r[H == h].sum() / r.sum():.0%}" for h in np.unique(H))); print(f"ฝั่ง: ซื้อ {one(s > 0)} · ขาย {one(s < 0)}")
        go = lambda P0, P1: s * (P1 / P0 - 1); bid, ask = o, o + sp
        for k, v in {"ราคากลาง": r, "bid ล้วน": go(bid[ia], bid[iz]), "ask ล้วน": go(ask[ia], ask[iz]), "กลางด้วย spread ของนาทีก่อนหน้า": go(o[ia] + sp[ia - 1] / 2, o[iz] + sp[iz - 1] / 2), "กลาง ณ ปิดนาทีก่อนหน้า": go(midc[ia - 1], midc[iz - 1]), "เข้าที่กลางปิดนาทีแรก": go(midc[ia], mid[iz])}.items(): print(f"  {k}: {v.mean() * 1e4:+.3f} bp t {tval(byday(v)):+.2f}")
        pay = np.where(s > 0, bid[iz] / ask[ia] - 1, 1 - ask[iz] / bid[ia]); rel = sp / mid; base = np.array([np.median(rel[t // 60 % 24 == h]) if (t // 60 % 24 == h).any() else np.nan for h in range(24)]); ratio = rel[ia] / base[H]; b = np.searchsorted(np.quantile(ratio, (.25, .5, .75, .95)), ratio, "right")
        print(f"  จ่าย spread ของปีนั้นจริง: {pay.mean() * 1e4:+.3f} bp · spread ตอนเข้าเฉลี่ย {rel[ia].mean() * 1e4:.2f} กลาง {np.median(rel[ia]) * 1e4:.2f} bp เทียบทุกนาที {rel.mean() * 1e4:.2f}\n  แบ่งตาม spread ตอนเข้าเทียบปกติของชั่วโมง ต่ำ→สูง (25/50/75/95%): " + " · ".join(one(b == k) for k in range(5)))
        print("  เข้าช้า 1–14 นาที ออกเวลาเดิม (bp): " + " ".join(f"{go(mid[np.minimum(at(a + k), iz)], mid[iz]).mean() * 1e4:+.2f}" for k in range(1, 15)))
        rng = np.random.default_rng(4); cnt = np.bincount(x["d"], minlength=len(days)); f = np.array([(lambda j: q[j].sum() / cnt[j].sum())(rng.integers(0, len(days), len(days))) for _ in range(4000)]); print(f"  สุ่มวันซ้ำ รายช่อง 95%: {np.quantile(f, .025) * 1e4:+.3f} ถึง {np.quantile(f, .975) * 1e4:+.3f} bp")
    print(f"\nไม้ของช่อง 1% ที่เข้าพร้อมไม้ของช่อง 5% {np.isin(R[1]['a'], R[0]['a']).mean():.0%} · สัญญาณ 1% อยู่ในสัญญาณ 5% {np.isin(L['1_a'], L['0_a']).mean():.0%}")
    Mz, Tz = flips(D[days < int(np.datetime64("2020-01-01", "D").astype(int))], np.random.default_rng(77), 40000); print("ตัดปี 2020 สลับใหม่ทั้ง 12 ช่อง p หลังแก้ (post-hoc): " + " · ".join(f"{n} {(1 + (Mz >= abs(v)).sum()) / (len(Mz) + 1):.4f}" for n, v in zip(names[:2], Tz)))


if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); main(*sys.argv[1:])
