"""db1_thin.py — ถ้าข้อมูลบางเท่าปี 2003–2010 สัญญาณ drift burst ยังเป็นชุดเดิมไหม และช่องกว้างกว่า 5 วินาทีทนกว่าไหม · ไม่พิมพ์ทิศหรือกำไร
usage: db1_thin.py <โฟลเดอร์ tick> | --selftest · สุ่มเก็บช่อง 5 วินาทีที่มี tick 55% (ปี 2007–2009 มีราว 53–56% ช่วงกลางวัน) เทียบชุดเต็ม · แรง 5 นาที ผันผวน 25 นาที เกณฑ์ 4.0 เท่าเดิม"""
import math, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r3_drift_blind as d
m = d.m; KEEP, STEPS, NEAR = .55, (1, 2, 3), 12          # NEAR = 1 นาที

def entries(k, p, step):
    """เลขช่อง 5 วินาทีของจุดเข้า เมื่อใช้ช่องกว้าง step × 5 วินาที"""
    m.H, m.V = 60 // step, 300 // step; q = k // step; e = np.append(q[1:] != q[:-1], True); q, x = q[e], p[e]; out = []; cut = np.flatnonzero(np.diff(q) > d.GAP // step) + 1
    for q0, x0 in zip(np.split(q, cut), np.split(x, cut)):
        if len(q0) < 2 or q0[-1] - q0[0] <= m.V: continue
        g = np.arange(q0[0], q0[-1] + 1); i = np.searchsorted(q0, g, side="right") - 1
        out += [(int(g[j]) + 1) * step for j in d.enter(np.concatenate([[0], d.tstat(np.diff(x0[i]))]), q0[i] == g)]
    m.H, m.V = 60, 300; return np.array(sorted(out), int)

def near(a, b):
    """สัดส่วนของ a ที่มี b ห่างไม่เกิน 1 นาที"""
    if not len(a) or not len(b): return 0.0
    i = np.searchsorted(b, a); return float((np.minimum(np.abs(a - b[np.clip(i, 0, len(b) - 1)]), np.abs(a - b[np.clip(i - 1, 0, len(b) - 1)])) <= NEAR).mean())

def year(path):
    k, p, _ = d.grid(path); w = np.random.default_rng((7, int(path[-8:-4]))).random(len(k)) < KEEP; out = []
    for s in STEPS: a, b = entries(k, p, s), entries(k[w], p[w], s); out.append((len(a), len(b), near(b, a) * len(b), near(a, b) * len(a)))
    return out

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]:
        g = np.random.default_rng(1); r = np.where(np.arange(60000) % 3000 < 60, .12, 0) * np.repeat(g.choice([-1, 1], 20), 3000) + g.normal(size=60000) * .05; x = 1500 + np.cumsum(r); k = np.arange(60000)
        a = entries(k, x, 1); T = np.concatenate([[0], d.tstat(np.diff(x))]); c = [a.tolist() == [j + 1 for j in d.enter(T, np.ones(60000, bool))], near(a, a) == 1, near(a, a + 13) == 0, len(entries(k, x, 3)) > 10, (m.H, m.V) == (60, 300)]
        print("SELFTEST", "PASS" if all(c) else f"FAIL {c}"); sys.exit(not all(c))
    if len(sys.argv) != 2: sys.exit(__doc__)
    with ProcessPoolExecutor(3) as ex: Z = np.array(list(ex.map(year, [os.path.join(sys.argv[1], f"XAUUSD_ticks_eet_{y}.csv") for y in d.YEARS])))
    for i, s in enumerate(STEPS): a, b, u, v = Z[:, i].sum(0); print(f"ช่อง {s * 5} วินาที: เต็มปีละ {a / 9:.0f} · บางปีละ {b / 9:.0f} · ของชุดบางที่ตรงกับชุดเต็ม {u / b:.0%} · ของชุดเต็มที่ชุดบางยังเจอ {v / a:.0%}")
