#!/usr/bin/env python3
"""m4_news_spread — spread และขนาดการแกว่งของทองรอบเวลาข่าวสหรัฐ ปี 2012–2020 (ฑ6.180 · ไม่พิมพ์ ไม่เก็บทิศ)
คำถาม: หลังข่าวกี่นาที spread กลับมาปกติ และต้องใช้แรงต่อไม้เท่าไรจึงรอดด้วยทุน $100 ถ้าคิดต้นทุนจริงช่วงนั้น
วันจ้างงาน = กติกาประกาศของ BLS (ศุกร์ที่สามหลังสัปดาห์ที่มีวันที่ 12 ของเดือนก่อน) + ข้อยกเว้นปีใหม่ 4 ก.ค. และปิดหน่วยงานปี 2013
spread = ค่าเฉลี่ยของนาทีจากแท่ง M1 (หน่วย 0.01 ดอลลาร์ · ผู้ให้ข้อมูล Dukascopy ไม่ใช่ Exness) · จึงรายงานเป็น "กี่เท่าของปกติวันเดียวกัน"
เส้นรอด: แกว่งและต้นทุนย้ายไปราคา $4,132 · ต้นทุน = $0.39 × จำนวนเท่าของ spread (ครึ่งตอนเข้า ครึ่งตอนออก) · โอกาสล้าง 5 ปีไม่เกิน 2%
usage: m4_news_spread.py <โฟลเดอร์ M1> | --selftest"""
import datetime as dt, math, os, sys, tempfile
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, "..", "..", "Scripts")]
from r10_capital_fn import PRICE, COST, ruin
AFTER, HOLD, ENTRY = (-5, -1, 0, 1, 2, 3, 5, 10, 15, 30), (5, 15, 60), (1, 3, 5, 15)
SLOT = (("จ้างงาน 8:30", 510, 1), ("วันอื่น 8:30", 510, 0), ("ทุกวัน 9:15", 555, None), ("ทุกวัน 10:00", 600, None), ("ทุกวัน 14:00", 840, None))


def ny0(d):
    """นาทีของ server ที่ 00:00 New York · server = EET ตาม DST ยุโรป (สูตรเดียวกับ ev1_events.ny)"""
    sun = lambda m, k: next(x for x in (dt.date(d.year, m, k) + dt.timedelta(i) for i in range(7)) if x.weekday() == 6)
    return 60 * (7 + (sun(3, 25) <= d < sun(10, 25)) - (sun(3, 8) <= d < sun(11, 1)))


def payroll():
    out = set()
    for i in range(108):
        y, m = 2012 + i // 12, i % 12 + 1; r = dt.date(y - (m == 1), 12 if m == 1 else m - 1, 12); sat = r + dt.timedelta((5 - r.weekday()) % 7); d = sat + dt.timedelta(20)
        if m == 1 and d.day <= 3: d += dt.timedelta(7)
        if m == 7 and d.day in (3, 4): d -= dt.timedelta(1)
        out.add({dt.date(2013, 10, 4): dt.date(2013, 10, 22), dt.date(2013, 11, 1): dt.date(2013, 11, 8)}.get(d, d))
    return out


def load(path):
    """{วัน: (ราคาเปิด, ราคาปิด, spread) ยาว 1440 นาที · ไม่มีแท่ง = nan}"""
    D = {}
    for l in open(path):
        f = l.split("\t"); d = f[0]; k = int(f[1][:2]) * 60 + int(f[1][3:5])
        if d not in D: D[d] = np.full((3, 1440), np.nan)
        D[d][:, k] = float(f[2]), float(f[5]), float(f[8]) / 100
    return {dt.date(*map(int, d.split("."))): v for d, v in D.items()}


def rows(D, pay, at, want):
    """ต่อวัน: จำนวนเท่าของ spread ตาม AFTER, spread ปกติ, ราคา, ระยะขยับสัมบูรณ์และเท่าของต้นทุนตาม ENTRY × HOLD"""
    S, M, C, d_ = [], [], [], []
    for d, v in sorted(D.items()):
        if d.weekday() > 4 or (want is not None and (d in pay) != bool(want)): continue
        z = ny0(d) + at; o, c, s = v; base = np.nanmedian(s[z - 30:z - 10]) if np.isfinite(s[z - 30:z - 10]).sum() >= 15 else np.nan
        if not base > 0 or not np.isfinite(s[z]) or not np.isfinite(o[z]): continue
        S.append([s[z + a] / base for a in AFTER] + [base, o[z]]); d_.append(d)
        M.append([[abs(c[z + e + h - 1] - o[z + e]) / o[z] for h in HOLD] for e in ENTRY]); C.append([[(s[z + e] + s[z + e + h - 1]) / 2 / base for h in HOLD] for e in ENTRY])
    return np.array(S), np.array(M), np.array(C), d_


def line(s, c, per):
    """แรงต่อไม้ก่อนต้นทุนที่น้อยที่สุดซึ่งสุทธิบวกและโอกาสล้าง 5 ปีไม่เกิน 2%"""
    a, b = c / s, 20.
    for _ in range(50): g = (a + b) / 2; a, b = (a, g) if ruin(g * s - c, s, 5 * per, 100) <= .02 else (g, b)
    return b


def report(D, pay):
    for name, at, want in SLOT:
        S, M, C, d = rows(D, pay, at, want); n = len(S); per = n / 9
        print(f"\n## {name} นิวยอร์ก · {n} วัน · spread ปกติก่อนข่าว กลาง ${np.median(S[:, -2]):.3f} = {np.median(S[:, -2] / S[:, -1]) * 1e4:.2f} bp")
        print("| นาทีหลังข่าว | " + " | ".join(map(str, AFTER)) + " |\n|" + "---|" * (len(AFTER) + 1))
        for q, t in ((.5, "เท่าของปกติ ค่ากลาง"), (.9, "90%"), (1., "มากสุด")): print(f"| {t} | " + " | ".join(f"{x:.1f}" for x in np.nanquantile(S[:, :len(AFTER)], q, axis=0)) + " |")
        if per > 60: continue
        print("| เข้านาทีที่ | ถือ | แกว่งที่ $4,132 | ต้นทุนเฉลี่ย (เท่า) | เส้นรอด ต้นทุนจริง | เส้นรอด ต้นทุนปกติ | พิสูจน์ได้ 80% |\n|---|---|---|---|---|---|---|")
        for i, e in enumerate(ENTRY):
            for j, h in enumerate(HOLD):
                m = M[:, i, j]; ok = np.isfinite(m) & np.isfinite(C[:, i, j]); s = math.sqrt((m[ok] ** 2).mean()) * PRICE; x = C[ok, i, j].mean(); p = ok.sum() / 9
                print(f"| {e} | {h} | ${s:.2f} | ${COST * x:.2f} ({x:.1f}) | {line(s, COST * x, p):.3f} | {line(s, COST, p):.3f} | {2.487 / math.sqrt(ok.sum()):.2f} |")


def selftest():
    bad = []
    def ok(n, c, i=""): print(("ok   " if c else "FAIL ") + n, i); bad.extend([] if c else [n])
    P = payroll(); y = lambda *a: dt.date(*a)
    ok("108 เดือน", len(P) == 108); ok("วันจ้างงานที่รู้แน่", all(d in P for d in (y(2012, 1, 6), y(2013, 3, 8), y(2013, 10, 22), y(2013, 11, 8), y(2014, 1, 10), y(2014, 7, 3), y(2015, 1, 9), y(2016, 1, 8), y(2018, 3, 9), y(2019, 3, 8), y(2020, 1, 10), y(2020, 7, 2), y(2020, 12, 4))))
    ok("นาฬิกา ปกติ 7 ชม. สัปดาห์ DST ไม่ตรงกัน 6 ชม.", [ny0(y(2015, *a)) // 60 for a in ((1, 9), (3, 12), (4, 1), (10, 28), (11, 5))] == [7, 6, 7, 6, 7])
    g = np.random.default_rng(1); D = {}
    for i in range(3288):
        d = y(2012, 1, 1) + dt.timedelta(i)
        if d.weekday() > 4: continue
        o = 1400 + np.cumsum(g.normal(0, .3, 1441)); s = np.full(1440, .3); z = ny0(d) + 510
        if d in P: s[z:z + 3] = [1.5, .9, .6]; o[z + 1:] += g.choice([-1, 1]) * 8
        D[d] = np.array([o[:-1], o[1:], s])
    S, M, C, _ = rows(D, P, 510, 1); ok("วันจ้างงานครบ", len(S) == 108, len(S)); ok("spread กลับปกติที่นาทีที่ 3", np.allclose(np.median(S[:, 1:6], 0), [1, 5, 3, 2, 1]), np.median(S[:, 1:6], 0))
    ok("ต้นทุนเข้านาทีที่ 1 = (3+1)/2 เท่า", np.allclose(C[:, 0, 0], 2)); ok("ก้าวใหญ่ตอนข่าวไม่รวมในแกว่งหลังเข้า", abs(math.sqrt((M[:, 0, 1] ** 2).mean()) * 1400 / (.3 * 15 ** .5) - 1) < .25)
    F = {d: np.array([2800 - v[0], 2800 - v[1], v[2]]) for d, v in D.items()}; q = rows(F, P, 510, 1)[1]; ok("กลับราคาแล้วขนาดแทบไม่เปลี่ยน", np.allclose(np.sqrt((q ** 2).mean(0)), np.sqrt((M ** 2).mean(0)), rtol=.05))
    ok("วันอื่นไม่ถ่าง", np.allclose(np.median(rows(D, P, 510, 0)[0][:, :10], 0), 1)); c = line(9, .39, 12); ok("เส้น: ที่เส้นล้าง 2% ต่ำกว่าเส้นล้างเกินหรือไม่กำไร", ruin(c * 9 - .39, 9, 60, 100) <= .0201 and (ruin(c * 9 * .99 - .39, 9, 60, 100) > .02 or c * .99 * 9 <= .39), c)
    with tempfile.TemporaryDirectory() as t:
        f = os.path.join(t, "x"); open(f, "w").write("2015.01.02\t15:30:00\t1183.95\t1184.23\t1183.23\t1183.41\t38\t0\t30\n"); v = load(f)[y(2015, 1, 2)]; ok("อ่านไฟล์: เวลา เปิด ปิด spread $0.30", np.allclose(v[:, 930], (1183.95, 1183.41, .3)) and np.isfinite(v).sum() == 3)
    print("SELFTEST", "FAIL " + str(bad) if bad else "PASS"); return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]: raise SystemExit(selftest())
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    D = {}
    for y in range(2012, 2021): D.update(load(os.path.join(sys.argv[1], f"XAUUSD_M1_{y}.csv")))
    print(f"[SIM-SEARCH 2012–2020] วันที่มีราคา {len(D)} · ไม่พิมพ์ทิศ"); report(D, payroll())
