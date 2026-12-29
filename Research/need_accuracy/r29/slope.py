"""r29 แถว 321: แรงโตตามการคัดหรือเวลาถือไหม · แผน r29_math.md หัวข้อ 3 · usage: slope.py --selftest
แรง = กำไรก่อนต้นทุนต่อไม้ ÷ (ความผันผวนก่อนเข้า × √เวลาถือ) · ความชันถ่วงด้วยจำนวนไม้ · ความคลาดจากผลรวมรายวันที่รวมทุกระดับ (ไม้เดียวกันอยู่ได้หลายระดับ)"""
import os, sys
import numpy as np
from scipy.optimize import brentq
from scipy.stats import nct, t as T
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from habit import CLAIMS, SHARE
LEVELS, HOLDS = {.2: -3, .05: -1, .01: 1, .001: 3}, {5: -1, 15: 0, 60: 1}


def slope(sets, share=SHARE / CLAIMS, apart=False):
    """sets = [(คะแนนระดับ, วันของไม้, แรงของไม้)] → dict ความชัน ขอบ · apart = โค้ดผิดโดยตั้งใจ (คิดเหมือนแต่ละระดับไม่เกี่ยวกัน)"""
    sets = [x for x in sets if len(x[2]) >= 30]
    if len(sets) < 2: return dict(b=np.nan, lo=-np.inf, hi=np.inf, se=np.nan, days=0)
    z, n, m = np.array([x[0] for x in sets], float), np.array([len(x[2]) for x in sets], float), np.array([x[2].mean() for x in sets]); c = z - (n * z).sum() / n.sum(); a = n * c / (n * c * c).sum(); b = float((a * m).sum())
    d = np.concatenate([x[1] for x in sets]); y = np.concatenate([k / len(x[2]) * (x[2] - x[2].mean()) for k, x in zip(a, sets)]); u, i = np.unique(d, return_inverse=True); s = np.bincount(i, y); k = len(u); se = float(np.sqrt((y * y).sum() if apart else (s * s).sum() * k / (k - 1))); q = T.ppf(1 - share / 2, k - 1); return dict(b=b, se=se, days=k, crit=q, lo=b - q * se, hi=b + q * se)


def verdict(r): return "โตขึ้น" if r["lo"] > 0 else "ไม่โต" if r["hi"] <= 0 else "บอกไม่ได้"


def world(seed, rise=0., base=.05, days=1500, per=40):
    """คะแนนสุ่ม แรงเพิ่ม rise ต่อหนึ่งหน่วยคะแนนระดับ (ไม้ในระดับแคบได้แรงของระดับแคบ จึงปรับให้ค่าเฉลี่ยของทุกระดับเป็นเส้นตรง)"""
    g = np.random.default_rng([seed, 321]); d = np.repeat(np.arange(days), per); u = g.random(len(d)); tops = sorted(LEVELS, reverse=True); mean = [base + rise * LEVELS[p] for p in tops]; mu = np.zeros(len(d))
    for k, p in enumerate(tops): inner = tops[k + 1] if k + 1 < len(tops) else 0.; only = (mean[k] * p - (mean[k + 1] * inner if inner else 0)) / (p - inner); mu[(u <= p) & (u > inner)] = only
    x = mu + g.normal(0, 1, len(d)) + np.repeat(g.normal(0, .1, days), per); return [(LEVELS[p], d[u <= p], x[u <= p]) for p in tops]


def selftest(reps=200):
    se = float(np.sqrt(np.mean([slope(world(9000 + s))["se"] ** 2 for s in range(100)]))); r = slope(world(1)); df = r["days"] - 1; size = brentq(lambda x: nct.sf(r["crit"], df, x) - .9, r["crit"], r["crit"] + 6) * se; found = sum(slope(world(s, size))["lo"] > 0 for s in range(reps)); flat = [slope(world(5000 + s)) for s in range(reps)]; false = sum(x["lo"] > 0 or x["hi"] < 0 for x in flat); b = np.array([x["b"] for x in flat])
    ratio = b.std() / se; wrong = np.mean([slope(world(5000 + s), apart=True)["se"] for s in range(50)]) / b.std(); print(f"ฝังแรงโต {size:.4f} ต่อระดับ: เจอ {found} จาก {reps} · แรงเท่ากันทุกระดับ: แจ้งผิด {false} · ความคลาดจริงต่อที่คิด {ratio:.2f} · โค้ดผิดโดยตั้งใจให้ความคลาด {wrong:.2f} เท่าของจริง")
    ok = found >= .8 * reps and false <= 1 and .85 < ratio < 1.15; print("SELFTEST", "PASS" if ok else "FAIL"); return ok


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]: sys.exit(0 if selftest() else 1)
