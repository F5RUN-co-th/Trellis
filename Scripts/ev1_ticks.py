#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ev1_ticks — card EV-1: spread ของ tick แรกในนาทีเข้า จาก XAUUSD_ticks_eet_<ปี>.csv (มิลลิวินาทีตามนาฬิกา server · bid · ask · เรียงตามเวลา) ด้วยการค้นแบบแบ่งครึ่งบนตำแหน่งไฟล์
usage: ev1_ticks.py --selftest | <minutes.csv> <โฟลเดอร์ tick> <out.csv>
รันบนเครื่องที่เก็บ tick · ไม่มีผลกำไรหรือทิศ · exit 1 ถ้า bid ของ tick แรกไม่ตรงกับ open ของแท่ง M1 เกิน 1% ของนาที หรือไม่มี tick เกิน 1%"""
import calendar, os, sys, time


def line_at(f, pos):
    """บรรทัดเต็มแรกที่เริ่มที่หรือหลังตำแหน่ง pos → (ตำแหน่งเริ่ม, บรรทัด)"""
    f.seek(max(pos - 1, 0))
    if pos > 0: f.readline()
    p = f.tell(); return p, f.readline()


def ms(minute): return calendar.timegm(time.strptime(minute, "%Y-%m-%d %H:%M")) * 1000


def first_tick(f, size, start):
    """tick แรกที่เวลา ≥ start (มิลลิวินาที) → (bid, ask) ถ้าอยู่ในนาทีนั้น ไม่งั้น None"""
    lo, hi = 0, size
    while lo < hi:
        m = (lo + hi) // 2; _p, s = line_at(f, m)
        if s and int(s.split(b"\t")[0]) < start: lo = m + 1
        else: hi = m
    _p, s = line_at(f, lo)
    if not s: return None
    c = s.split(b"\t"); return (float(c[1]), float(c[2])) if start <= int(c[0]) < start + 60000 else None


def run(src, folder, out):
    rows = [r.split(",") for r in open(src, encoding="utf-8").read().splitlines()[1:]]; got, miss, off, F = [], 0, 0, {}
    for t, o, _s in rows:
        y = t[:4]
        if not "2012" <= y <= "2020": raise SystemExit("STOP นอก SEARCH")
        if y not in F: p = os.path.join(folder, f"XAUUSD_ticks_eet_{y}.csv"); F[y] = (open(p, "rb"), os.path.getsize(p))
        q = first_tick(*F[y], ms(t))
        if q is None: miss += 1; continue
        off += abs(q[0] - float(o)) > .011; got.append(f"{t},{(q[1] - q[0]) * 100:.1f}\n")
    n = len(rows); print(f"นาที {n} · ไม่มี tick {miss} · bid ของ tick แรกไม่ตรง open {off}")
    with open(out, "x", encoding="utf-8", newline="\n") as g: g.write("minute,spread\n" + "".join(got))
    return 1 if miss > .01 * n or off > .01 * n else 0


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        T = [(ms(f"2015-03-02 {h:02d}:{m:02d}") + s * 1000 + h, 1200 + h + m / 100, 1200.2 + h + m / 100 + s / 100 + .03) for h in range(1, 23) for m in range(60) if (h, m) != (5, 7) for s in (0, 3, 40)]
        with open(os.path.join(d, "XAUUSD_ticks_eet_2015.csv"), "w", newline="\n") as g: g.write("".join(f"{a}\t{x:.2f}\t{y:.2f}\n" for a, x, y in T))
        src, out = os.path.join(d, "m.csv"), os.path.join(d, "o.csv"); M = [(h, m) for h in range(1, 23) for m in range(60)]
        with open(src, "w") as g: g.write("minute,open,spread\n" + "".join(f"2015-03-02 {h:02d}:{m:02d},{1200 + h + m / 100:.2f},30\n" for h, m in M))
        e = run(src, d, out); R = open(out).read().splitlines()[1:]; ok = e == 0 and len(R) == len(M) - 1 and all(r.endswith(",23.0") for r in R) and not any("05:07" in r for r in R)
    print(f"[ev1_ticks] selftest {'ALL PASS' if ok else 'FAIL'}"); return 0 if ok else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]; sys.exit(selftest() if a == ["--selftest"] else run(*a) if len(a) == 3 else (print(__doc__), 2)[1])
