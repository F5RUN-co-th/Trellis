#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""de2_clock — card DE-2: พิสูจน์นาฬิกาและระดับราคาของ M1 ด้วยราคา fixing รายวันของธนาคารกลางอังกฤษ (XUDLGPD · แหล่งอิสระ)
หานาทีของ server (EET = ลอนดอน + 2 ชม. ทั้งปี) ที่ราคากลางใกล้ค่า fixing ที่สุด (มัธยฐานของส่วนต่างเป็น bp) แยกรายปีและแยกหนาว/ร้อน · ไม่คำนวณผลของกติกาใด
usage: de2_clock.py --selftest | <fix.csv> <นาทีที่คาด> <m1.csv…>      (นาทีที่คาด = - เมื่อใช้หานาทีจากข้อมูลที่รู้นาฬิกาแล้ว) · exit 0 = ทุกปีและทุกฤดูอยู่ใน ±5 นาที และส่วนต่างมัธยฐาน ≤ 10 bp"""
import sys
from datetime import datetime
import numpy as np
TOL, BP, MIN_DAYS = 5, 10., 40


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


def judge(days, E, want):
    d = days.astype("M8[D]"); yr = d.astype("M8[Y]").astype(int) + 1970; mo = d.astype("M8[M]").astype(int) % 12 + 1; bad = 0; hh = lambda m: f"{m // 60:02d}:{m % 60:02d}"
    for y in np.unique(yr):
        row = []
        for s, k in (("หนาว", np.isin(mo, (11, 12, 1, 2))), ("ร้อน", np.isin(mo, (4, 5, 6, 7, 8, 9)))):
            k = k & (yr == y)
            if k.sum() < MIN_DAYS: row.append(f"{s} {k.sum()} วัน (น้อยไป)"); continue
            a, e, n = best(E[k]); off = want is not None and (abs(a - want) > TOL or e > BP); bad += off; row.append(f"{s} {hh(a)} ต่าง {e:.1f} bp ({n} วัน){' ✗' if off else ''}")
        print(y, " · ".join(row))
    a, e, n = best(E); print(f"รวม {hh(a)} = นาที {a} ต่าง {e:.1f} bp ({n} วัน)" + ("" if want is None else f" · {'FAIL' if bad else 'PASS'}")); return 1 if bad else 0


def selftest():
    import os, tempfile
    g = np.random.default_rng(1); d0 = int(np.datetime64("2004-01-01", "D").astype(int)); days = [d for d in range(d0, d0 + 366) if (d + 4) % 7 in range(1, 6)]; p = 400 * np.exp(np.cumsum(g.normal(0, 2e-4, (len(days), 1440)).ravel())).reshape(-1, 1440); bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    with tempfile.TemporaryDirectory() as td:
        def write(shift): q = os.path.join(td, f"m{shift}.csv"); open(q, "w", encoding="utf-8").write("\n".join(f"{str(np.datetime64(d * 1440 + m + (shift if 120 <= j <= 190 else 0), 'm')).replace('-', '.').replace('T', chr(9))}:00\t{p[j, m]:.2f}\t0\t0\t0\t1\t0\t0" for j, d in enumerate(days) for m in range(60, 1300))); return q
        fx = os.path.join(td, "f.csv"); open(fx, "w").write("DATE,X\n" + "\n".join(f"{np.datetime64(d, 'D').astype(object):%d %b %Y},{p[j, 1020]:.2f}" for j, d in enumerate(days))); F = fixes(fx); run = lambda s, w: judge(*table([write(s)], F), w)
        ok("นาฬิกาถูก = ผ่าน", run(0, 1020) == 0); ok("ฤดูร้อนเลื่อน 60 นาที = ไม่ผ่าน", run(60, 1020) == 1); ok("คาดผิดเวลา = ไม่ผ่าน", run(0, 750) == 1)
    print(f"[de2_clock] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a == ["--selftest"]: sys.exit(selftest())
    if len(a) < 3: print(__doc__); sys.exit(2)
    sys.exit(judge(*table(a[2:], fixes(a[0])), None if a[1] == "-" else int(a[1])))
