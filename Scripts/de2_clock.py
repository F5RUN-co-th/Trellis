#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""de2_clock — card DE-2: พิสูจน์นาฬิกาและระดับราคาของ M1 ด้วยราคา fixing รายวันของธนาคารกลางอังกฤษ (XUDLGPD · แหล่งอิสระ)
เทียบกับราคาที่ห่างออกไปหนึ่งชั่วโมงสองข้าง (ถ้านาฬิกาผิด ส่วนต่างที่นาทีคาดจะไม่ใช่ที่เล็กที่สุด)
หานาทีของ server (EET = ลอนดอน + 2 ชม. ทั้งปี) ที่ราคากลางใกล้ค่า fixing ที่สุด (มัธยฐานของส่วนต่างเป็น bp) แยกรายปีและแยกหนาว/ร้อน · ไม่คำนวณผลของกติกาใด
usage: de2_clock.py --selftest | <fix.csv> <นาทีที่คาด หรือ - > <ปีแรก> <ปีสุดท้าย> <m1.csv…> · exit 0 = ทุกปีในช่วงและทั้งสองฤดู: มีวันเทียบ ≥ 30 · นาทีที่ดีสุดอยู่ใน ±15 นาทีจากที่คาด · ส่วนต่างที่ ±60 นาทีทั้งสองข้าง ≥ 1.5 เท่าของที่นาทีคาด"""
import sys
from datetime import datetime
import numpy as np
TOL, RATIO, MIN_DAYS = 15, 1.5, 30


def fixes(path):
    out = {}
    for r in open(path, encoding="utf-8-sig").read().splitlines():
        p = r.split(",")
        try: out[int(np.datetime64(datetime.strptime(p[0].strip(), "%d %b %Y"), "D").astype(int))] = float(p[1])
        except (ValueError, IndexError): continue
    return out


def table(files, fix):
    """→ วัน และส่วนต่าง (bp) ของราคากลางตอนเปิดนาที m กับ fixing สำหรับ m = 0..1439 · ไม่มีแท่งใน 5 นาทีก่อนหน้า = nan"""
    L = [r.split("\t") for f in files for r in open(f, encoding="utf-8").read().splitlines()]; t = np.array([p[0].replace(".", "-") + "T" + p[1][:5] for p in L], "M8[m]").astype(np.int64); mid = np.array([float(p[2]) + float(p[8]) * .005 for p in L]); days = np.array(sorted(set((t // 1440).tolist()) & set(fix))); want = days[:, None] * 1440 + np.arange(1440); i = np.searchsorted(t, want, side="right") - 1; ok = (i >= 0) & (want - t[np.maximum(i, 0)] <= 5); F = np.array([fix[d] for d in days.tolist()])[:, None]; return days, np.where(ok, 1e4 * np.abs(mid[np.maximum(i, 0)] / F - 1), np.nan)


def best(E):
    n = np.isfinite(E).sum(0); m = np.full(E.shape[1], np.inf); k = n >= max(MIN_DAYS, .5 * len(E)); m[k] = np.nanmedian(E[:, k], 0); a = int(np.argmin(m)); return a, float(m[a]), int(n[a])


def judge(days, E, want, y0, y1):
    d = days.astype("M8[D]"); yr = d.astype("M8[Y]").astype(int) + 1970; mo = d.astype("M8[M]").astype(int) % 12 + 1; bad = 0; hh = lambda m: f"{m // 60:02d}:{m % 60:02d}"
    for y in range(y0, y1 + 1):
        row = []
        for s, k in (("หนาว", np.isin(mo, (11, 12, 1, 2))), ("ร้อน", np.isin(mo, (4, 5, 6, 7, 8, 9)))):
            k = k & (yr == y)
            if k.sum() < MIN_DAYS: row.append(f"{s} {k.sum()} วัน ✗ น้อยไป"); bad += 1; continue
            a, e, n = best(E[k]); w = a if want is None else want; Q = E[k][:, [w, w - 60, w + 60]]; full = np.isfinite(Q).sum(0).min() >= MIN_DAYS; c, u, v = np.nanmedian(Q, 0) if full else (np.nan,) * 3; r = np.min([u, v]) / c if full and c > 0 else (np.inf if full else np.nan); off = want is not None and not (abs(a - want) <= TOL and r >= RATIO); bad += bool(off); row.append(f"{s} {hh(a)} ต่าง {e:.1f} bp ห่าง 1 ชม. {r:.1f} เท่า ({n} วัน){' ✗' if off else ''}")
        print(y, " · ".join(row))
    a, e, n = best(E); print(f"รวม {hh(a)} = นาที {a} ต่าง {e:.1f} bp ({n} วัน)" + ("" if want is None else f" · {'FAIL' if bad else 'PASS'}")); return 1 if bad else 0


def selftest():
    import os, tempfile
    g = np.random.default_rng(1); d0 = int(np.datetime64("2004-01-01", "D").astype(int)); days = [d for d in range(d0, d0 + 366) if (d + 4) % 7 in range(1, 6)]; p = 400 * np.exp(np.cumsum(g.normal(0, 2e-4, (len(days), 1440)).ravel())).reshape(-1, 1440); bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    with tempfile.TemporaryDirectory() as td:
        def write(shift, hole=None): q = os.path.join(td, f"m{shift}{hole}.csv"); open(q, "w", encoding="utf-8").write("\n".join(f"{str(np.datetime64(d * 1440 + m + (shift if 120 <= j <= 190 else 0), 'm')).replace('-', '.').replace('T', chr(9))}:00\t{p[j, m]:.2f}\t0\t0\t0\t1\t0\t0" for j, d in enumerate(days) for m in range(60, 1300) if hole is None or not hole <= m < hole + 12)); return q
        fx = os.path.join(td, "f.csv"); open(fx, "w").write("DATE,X\n" + "\n".join(f"{np.datetime64(d, 'D').astype(object):%d %b %Y},{p[j, 1020]:.2f}" for j, d in enumerate(days))); F = fixes(fx); run = lambda s, w, y=2004: judge(*table([write(s)], F), w, 2004, y)
        ok("นาฬิกาถูก = ผ่าน", run(0, 1020) == 0); ok("ฤดูร้อนเลื่อน 60 นาที = ไม่ผ่าน", run(60, 1020) == 1); ok("คาดผิดเวลา = ไม่ผ่าน", run(0, 750) == 1); ok("ไม่มีแท่งที่ -60 หรือ +60 นาที = ไม่ผ่าน", all(judge(*table([write(0, h)], F), 1020, 2004, 2004) == 1 for h in (954, 1074))); ok("ปีในช่วงที่ไม่มีข้อมูล = ไม่ผ่าน", run(0, 1020, 2005) == 1)
    print(f"[de2_clock] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a == ["--selftest"]: sys.exit(selftest())
    if len(a) < 5: print(__doc__); sys.exit(2)
    sys.exit(judge(*table(a[4:], fixes(a[0])), None if a[1] == "-" else int(a[1]), int(a[2]), int(a[3])))
