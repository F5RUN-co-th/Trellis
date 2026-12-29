"""r29 แถว 20, 105: ทองวิ่งต่อหรือย้อนเองหลังขยับ m นาทีไหม · แผน r29_math.md หัวข้อ 2 · ดอลลาร์ต่อ 0.01 lot ก่อนต้นทุน
ขาแรก = ปิดของนาที q-1 ลบปิดของนาที q-1-m · ขาหลัง = เปิดของนาที q+m ลบเปิดของนาที q · q ทุก m นาที ไม่ซ้อนกัน · ความคลาดรายสัปดาห์ · usage: habit.py --selftest"""
import os, sys
import numpy as np
from scipy.optimize import brentq
from scipy.stats import nct, t as T
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from market import DAY, PRICE
SPANS, SHARE, CLAIMS, GAP = (1, 5, 15, 60, 240), .004, 61, 5                                                         # ส่วนแบ่งและจำนวนประโยคของชุดเทียบ (แผนหัวข้อ 10)


def moves(t, P, m, skip=0, bad=False):
    """→ นาที q, ผล · skip = เว้นกี่นาทีก่อนเริ่มขาหลัง · bad = โค้ดผิดโดยตั้งใจ (ใช้ราคาปิดจุดเดียวกันสองขา)"""
    q = np.arange((t[0] // m + 1) * m, t[-1], m); at = lambda x: np.minimum(np.searchsorted(t, x), len(t) - 1); a, b, c, d = (at(x) for x in (q - 1 - m, q - 1, q + skip, q + skip + m))
    wide = np.r_[0, np.cumsum(np.diff(t) > GAP)]; ok = (t[a] == q - 1 - m) & (t[b] == q - 1) & (t[c] == q + skip) & (t[d] == q + skip + m) & (wide[a] == wide[d])
    s = np.sign(P[3][b] - P[3][a]); p0, p1 = (P[3][b], P[3][np.maximum(d - 1, 0)]) if bad else (P[0][c], P[0][d]); ok &= s != 0; return q[ok], (s * (p1 - p0) / p0 * PRICE)[ok]


def reading(q, x, share=SHARE / CLAIMS):
    """→ dict เฉลี่ย ขอบล่าง ขอบบน จำนวน · สัปดาห์เริ่มวันจันทร์ (1 ม.ค. 1970 = พฤหัส)"""
    w = np.unique((q // DAY + 3) // 7, return_inverse=True)[1]; n, k = len(x), w.max() + 1; g = x.mean(); s = np.bincount(w, x - g); se = np.sqrt((s * s).sum() * k / (k - 1)) / n; c = T.ppf(1 - share / 2, k - 1); return dict(n=n, weeks=int(k), mean=g, se=se, crit=c, lo=g - c * se, hi=g + c * se)


def verdict(r, cost=(.28, .39)):
    """→ (มีนิสัยไหม, ขนาดเกินต้นทุนไหม)"""
    way = "วิ่งต่อ" if r["lo"] > 0 else "ย้อน" if r["hi"] < 0 else f"ไม่พบ ขนาดไม่เกิน ${max(r['hi'], -r['lo']):.3f}"
    near, far = (r["lo"], r["hi"]) if r["mean"] > 0 else (-r["hi"], -r["lo"]); return way, "เกินต้นทุน" if near > cost[1] else "ไม่เกินต้นทุน" if max(r["hi"], -r["lo"]) <= cost[0] else "บอกไม่ได้"


def table(t, P, first=2012, last=2020):
    yr = lambda q: q.astype("M8[m]").astype("M8[Y]").astype(int) + 1970; out = []
    for m in SPANS:
        for skip in (0, 1):
            q, x = moves(t, P, m, skip); k = (yr(q) >= first) & (yr(q) <= last); r = reading(q[k], x[k]); out.append((m, skip, r, verdict(r), {int(y): float(x[yr(q) == y].mean()) for y in np.unique(yr(q[k]))}))
    return out


def world(seed, n=40 * 7 * DAY, m=0, push=0., noise=0., v=2e-4):
    """ราคาจำลองทุกนาที · push = ดอลลาร์ที่ช่วง m นาทีถัดไปเดินตามเครื่องหมายช่วงก่อน · noise = ความคลาดชั่วขณะที่ราคาปิดและเปิดถัดไปใช้ร่วมกัน"""
    g = np.random.default_rng([seed, 29]); r = g.normal(0, v, n)
    if push:
        e = r.reshape(-1, m); b = e.sum(1); add = push / PRICE; s = 0.
        out = b.tolist()
        for i in range(len(out)): out[i] += add * s; s = 1. if out[i] > 0 else -1.
        e += ((np.array(out) - b) / m)[:, None]; r = e.ravel()
    c = np.cumsum(r) + np.log(1500); z = c + (g.normal(0, noise, n) if noise else 0); o = np.r_[c[0], z[:-1]]; return np.arange(n) + 20000 * 7 * DAY, np.exp(np.stack([o, np.maximum(o, z), np.minimum(o, z), z]))


def planted(m, weeks=40, v=2e-4, find=.9):
    """ขนาดที่ต้องฝังให้เจอ 90% พอดี · จากความคลาดจริงของโลกจำลอง (สูตร) และ t ที่ความคลาดต้องประมาณเอง · เดิมใช้ความคลาดกลางของ 5 โลก ซึ่งเล็กไป 8% ที่ 15 นาที"""
    c = T.ppf(1 - SHARE / CLAIMS / 2, weeks - 1); return brentq(lambda d: nct.sf(c, weeks - 1, d) - find, c, c + 6) * v * m ** .5 * PRICE / (weeks * 7 * DAY / m) ** .5


def selftest(reps=200, base=20000):
    miss = lambda k, need: f"{k} จาก {reps} · ต้อง{need}"; bad = []
    for m in SPANS:
        size = planted(m)
        for sign, want in ((1, "วิ่งต่อ"), (-1, "ย้อน")):
            k = sum(verdict(reading(*moves(*world(base + s, m=m, push=sign * size), m)))[0] == want for s in range(reps)); print(f"ฝัง{want} {m} นาที ${size:.3f}: เจอ {miss(k, 'อย่างน้อย 80%')}", flush=True); bad += [("ฝัง", m, want)] * (k < .8 * reps)
    flat = {(m, s): 0 for m in SPANS for s in (0, 1)}; dirty = dict(flat); wrong = 0
    for s in range(reps):
        for name, w in ((flat, world(s + 5000)), (dirty, world(s + 7000, noise=1e-4))):
            for m, k in name: name[m, k] += verdict(reading(*moves(*w, m, k)))[0] in ("วิ่งต่อ", "ย้อน")
        wrong += verdict(reading(*moves(*w, 1, 0, True)))[0] == "ย้อน"
    print("เส้นสุ่ม แจ้งผิดต่อระยะและการเว้น", flat, "\nมีความคลาดชั่วขณะ", dirty); bad += [("สุ่ม", k) for k, n in flat.items() if n > 1] + [("คลาดแล้วเว้น", k) for k, n in dirty.items() if k[1] and n > 1]
    print(f"โค้ดผิดโดยตั้งใจ (ราคาจุดเดียวสองขา) ถูกจับ {wrong} จาก {reps}"); bad += ["จับโค้ดผิดไม่ได้"] * (wrong < .95 * reps)
    t, P = world(3, 20 * 7 * DAY); q, x = moves(t, P, 15); Z = P.copy(); h = len(t) // 2; Z[:, h:] *= 1.01; a, b = moves(t, Z, 15); k = q + 15 < t[h]; assert np.array_equal(x[k], b[:k.sum()])
    cut = np.r_[np.arange(5000), np.arange(5007, len(t))]; q2, _ = moves(t[cut], P[:, cut], 15); assert not ((q2 - 16 < t[5000] - 1) & (q2 + 15 > t[5006])).any(), "ข้ามช่องว่างราคา"
    print("SELFTEST", "FAIL " + str(bad) if bad else "PASS"); return not bad


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]: sys.exit(0 if selftest() else 1)
