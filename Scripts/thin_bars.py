#!/usr/bin/env python3
"""thin_bars.py — ตัดแท่ง M1 แบบสุ่มให้จำนวนนาทีรายชั่วโมงเท่าอีกช่วงหนึ่ง (ชุดแท่งบางของขั้น 5 · Plan/TRELLIS-010_goal_system.md §1)
usage: thin_bars.py TARGET.csv OUTDIR ROUND SOURCE.csv [SOURCE.csv ...] | --selftest
TARGET = แท่ง 2003-08-01 ถึง 2010-12-31 · SOURCE = แท่ง 2012–2020 · ROUND = เลขรอบสุ่ม 1, 2, … (seed = 20261226 + ROUND)
แต่ละสัปดาห์ของ SOURCE ได้ปีต้นแบบหนึ่งปีจาก TARGET ตามสัดส่วนวันทำการของปีนั้น · โอกาสเก็บแท่งของชั่วโมง h = นาทีเฉลี่ยต่อวันทำการของปีต้นแบบ ÷ ของ SOURCE ทุกไฟล์รวมกัน (ไม่เกิน 1) · บรรทัดที่เก็บไว้เหมือนเดิมทุก byte
ใช้เฉพาะวันเวลาและจำนวนแท่ง ไม่อ่านราคา · ข้อเสีย: ตัดแบบอิสระรายนาที จึงไม่จำลองช่วงหรือวันที่ขาดยาวผิดปกติ · ชั่วโมงที่ SOURCE บางกว่า TARGET เพิ่มแท่งไม่ได้"""
import os, sys, tempfile
from datetime import date
import numpy as np
BASE = 20261226

def read(path):
    L = open(path, "rb").read().splitlines(True)
    if not L: raise SystemExit(f"STOP {path}: ว่าง")
    d, h = [], []
    for i, r in enumerate(L, 1):
        try: d.append(date(int(r[0:4]), int(r[5:7]), int(r[8:10])).toordinal()); h.append(int(r[11:13])); assert r[10:11] == b"\t" and 0 <= h[-1] < 24
        except Exception: raise SystemExit(f"STOP {path} แถว {i}: อ่านวันเวลาไม่ได้")
    return L, np.array(d), np.array(h)

def per_hour(d, h):
    """นาทีเฉลี่ยต่อวันจันทร์–ศุกร์ที่มีแท่ง"""
    k = (d - 1) % 7 < 5; return np.bincount(h[k], minlength=24) / max(1, len(np.unique(d[k])))

def rates(target, source):
    t, s = per_hour(*target), per_hour(*source); return np.where(s > 0, np.minimum(1.0, t / np.where(s > 0, s, 1)), 1.0), t, s

def by_year(T, S):
    """โอกาสเก็บแท่งรายชั่วโมงของแต่ละปีใน TARGET และสัดส่วนวันทำการของปีนั้น"""
    u, i = np.unique(T[0], return_inverse=True); y = np.array([date.fromordinal(int(x)).year for x in u]); Y = np.unique(y)
    n = np.array([((y == a) & ((u - 1) % 7 < 5)).sum() for a in Y]); return np.array([rates((T[0][y[i] == a], T[1][y[i] == a]), S)[0] for a in Y]), n / n.sum()

def main(v):
    sys.stdout.reconfigure(encoding="utf-8")
    if v == ["--selftest"]: return selftest()
    if len(v) < 4 or int(v[2]) < 1: print(__doc__); return 2
    out, k, src = v[1], int(v[2]), sorted(v[3:]); names = [os.path.basename(f) for f in src]
    if len(set(names)) != len(names): raise SystemExit("STOP ชื่อไฟล์ซ้ำ")
    if os.path.isdir(out) and os.listdir(out): raise SystemExit(f"STOP {out} ไม่ว่าง")
    os.makedirs(out, exist_ok=True); T = read(v[0])[1:]; X = [read(f) for f in src]; D = [np.unique(x[1]) for x in X]
    if len(np.unique(np.concatenate(D))) != sum(map(len, D)): raise SystemExit("STOP วันซ้ำข้ามไฟล์")
    if max(x[-1] for x in D) > date(2020, 12, 31).toordinal(): raise SystemExit("STOP ต้นทางเกินปี 2020")
    S = tuple(np.concatenate([x[i] for x in X]) for i in (1, 2)); g = np.random.default_rng(BASE + k); kept = []
    q, wt = by_year(T, S); wk = np.unique((S[0] - 1) // 7); n = np.floor(np.cumsum(wt) * len(wk) + .5).astype(int); pick = g.permutation(np.repeat(np.arange(len(wt)), np.diff(np.r_[0, n])))   # สัปดาห์ละหนึ่งปีต้นแบบ ตามสัดส่วนวันของแต่ละปี
    s = per_hour(*S); t = per_hour(*T); goal = np.bincount(pick, minlength=len(wt)) / len(wk) @ (q * s)
    for f, (L, d, h) in zip(names, X):
        m = g.random(len(L)) < q[pick[np.searchsorted(wk, (d - 1) // 7)], h]; open(os.path.join(out, f), "wb").write(b"".join(L[i] for i in np.flatnonzero(m))); kept.append((d[m], h[m])); print(f"{f}: {len(L)} -> {int(m.sum())}")
    z = per_hour(np.concatenate([x[0] for x in kept]), np.concatenate([x[1] for x in kept]))
    for i in range(24): print(f"{i:02d} เป้า {t[i]:5.1f} ต้นทาง {s[i]:5.1f} ได้ {z[i]:5.1f}")
    gap = np.abs(z - goal).max(); print(f"ต่างจากเป้ามากสุด {gap:.2f} นาทีต่อชั่วโมง"); return 0 if gap < 1 else 1

def selftest():
    bad = []
    def ok(n, c, i=""): print(("ok   " if c else "FAIL ") + n, i); bad.extend([] if c else [n])
    def make(path, days, mins, first=date(2015, 1, 5), mode="wb"):
        with open(path, mode) as f:
            n = 0; o = first.toordinal()
            while n < days:
                y = date.fromordinal(o); o += 1
                if y.weekday() > 4: continue
                n += 1
                for h in range(24):
                    for m in range(mins(h)): f.write(f"{y:%Y.%m.%d}\t{h:02d}:{m:02d}:00\t1\t1\t1\t1\t1\t0\t1\r\n".encode())
    with tempfile.TemporaryDirectory() as d:
        P = lambda n: os.path.join(d, n); make(P("t.csv"), 100, lambda h: 0 if h == 23 else 10 + h); make(P("s1.csv"), 200, lambda h: 60 if h != 5 else 5); make(P("s2.csv"), 200, lambda h: 60 if h != 5 else 5, date(2016, 1, 4))
        ok("ได้จำนวนตามเป้า", main([P("t.csv"), P("o1"), "1", P("s1.csv"), P("s2.csv")]) == 0)
        L = open(P("s1.csv"), "rb").read().splitlines(True); a = open(P("o1/s1.csv"), "rb").read().splitlines(True); it = iter(L)
        ok("บรรทัดที่เก็บเหมือนเดิมและเรียงเดิม", all(x in it for x in a)); ok("ชั่วโมงที่เป้าไม่มีแท่งถูกตัดหมด", not any(x[11:13] == b"23" for x in a))
        ok("ชั่วโมงที่ต้นทางบางกว่าเป้าเก็บครบ", sum(x[11:13] == b"05" for x in a) == 1000)
        main([P("t.csv"), P("o2"), "1", P("s1.csv"), P("s2.csv")]); main([P("t.csv"), P("o3"), "2", P("s1.csv"), P("s2.csv")]); r = lambda n: open(P(n + "/s1.csv"), "rb").read()
        ok("seed เดิมได้ผลเดิม seed ใหม่ต่างกัน", r("o1") == r("o2") != r("o3"))
        make(P("y.csv"), 100, lambda h: 10, date(2003, 8, 4)); make(P("y.csv"), 100, lambda h: 50, date(2004, 1, 5), "ab"); main([P("y.csv"), P("o4"), "1", P("s1.csv")])
        _, dd, _ = read(P("o4/s1.csv")); w = np.bincount((dd - 1) // 7 - (dd.min() - 1) // 7) / 5 / 23; ok("สัปดาห์บางและหนาตามปีต้นแบบ", ((abs(w - 10) < 4).sum(), (abs(w - 50) < 4).sum()) == (20, 20), np.round(np.sort(w)[[0, 19, 20, 39]], 1))
        make(P("dup.csv"), 5, lambda h: 60); make(P("late.csv"), 5, lambda h: 60, date(2020, 12, 30))
        for name, a in (("โฟลเดอร์ไม่ว่างต้องหยุด", [P("t.csv"), P("o1"), "1", P("s1.csv")]), ("วันซ้ำข้ามไฟล์ต้องหยุด", [P("t.csv"), P("o5"), "1", P("s1.csv"), P("dup.csv")]), ("ข้อมูลหลังปี 2020 ต้องหยุด", [P("t.csv"), P("o6"), "1", P("late.csv")])):
            try: main(a); ok(name, False)
            except SystemExit as e: ok(name, True, e)
    print("SELFTEST", "FAIL " + str(bad) if bad else "PASS"); return 1 if bad else 0

if __name__ == "__main__": raise SystemExit(main(sys.argv[1:]))
