#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ตรวจผลรัน 0020 และ 0034 ก่อนใช้ · usage: check_d.py <0020|0034> <old|new> <ไฟล์ผล> <ไฟล์อ้างอิง>
0034 old: เทียบ recompute.out ทั้งไฟล์ (เลขต่างไม่เกิน 1e-9 · ยกเว้นวินาที) · 0034 new: เกณฑ์ ฑ6.25 · 0020 old: เลขใน CLAIM · 0020 new: SETUP, acf และ α* เท่ากับไฟล์ old
exit 0 = ใช้ได้ · 1 = ไม่ตรง"""
import re, sys
card, mode, out, ref = sys.argv[1:5]; T = open(out, encoding="utf-8").read(); REF = open(ref, encoding="utf-8").read(); bad = []
NUM = r"-?\d+(?:\.\d+)?(?:e[-+]?\d+)?"


def need(ok, what):
    print(("ตรง " if ok else "ไม่ตรง ") + what)
    if not ok: bad.append(what)


def line(t, start):
    L = [x for x in t.splitlines() if x.startswith(start)]
    if len(L) != 1: raise SystemExit(f"ไม่ตรง พบ {len(L)} บรรทัดที่ขึ้นต้นด้วย {start!r} ต้อง 1")
    return L[0]


def same(a, b):                                                                     # ข้อความเท่ากัน และเลขทุกตัวต่างไม่เกิน 1e-9
    a, b = (re.sub(r"[\d.]+s for ", "", x) for x in (a, b)); x, y = re.findall(NUM, a), re.findall(NUM, b)
    return re.sub(NUM, "#", a) == re.sub(NUM, "#", b) and all(abs(float(p) - float(q)) <= 1e-9 for p, q in zip(x, y))


if card == "0034":
    H = ["frozen data_hash", "rows 1486", "rows 610", "draws compared", "null >= S1:"]
    if mode == "old":
        need(line(T, H[0]) == line(REF, H[0]), "data_hash และ closure เท่ากันทุกตัวอักษร")
        for h in H[1:]: need(same(line(T, h), line(REF, h)), h)
    else:
        a, b = line(T, H[0]).split(), line(REF, H[0]).split(); need(a[2] != b[2], "data_hash เปลี่ยน"); need(a[4] == b[4], "closure เท่าเดิม")
        m = re.fullmatch(rf"rows 1486 max abs payoff diff own vs frozen ({NUM}) ({NUM}) embargo 2 2", line(T, H[1])); need(bool(m) and max(map(float, m.groups())) <= 1e-9, "payoff สองทางต่างไม่เกิน 1e-9 · 1486 แถว · embargo 2 2")
        line(T, H[2]); m = re.fullmatch(rf"draws compared with frozen code 5 same shifts True max abs diff ({NUM})", line(T, H[3])); need(bool(m) and float(m[1]) <= 1e-9, "ชุดสลับเท่ากับ code ที่ freeze")
        need(not re.search(r"\bnan\b", T), "ไม่มี nan")
        need(bool(re.match(r"null >= S1: \d+ of 1000 p ", line(T, H[4]))), "ครบ 1,000 ชุด")
elif card == "0020":
    if mode == "old":
        for s in ("q05=0.060 → α*_decision=min(q05,0.05)=0.050", "= -0.6395 $/ไม้ (descriptive", "[DIAG K=600 · not-powered] S1 = -0.1611", "null-mean (H0 center) = -0.1559", "null-q95 +0.2560 ", "p = 0.9650 (B=1000)"): need(T.count(s) >= 1, s)
        pf = [float(x) for x in re.findall(r"'20\d\d': (?:np\.float64\()?(-?\d+\.\d+)", line(T, "[per-fold descriptive]"))]; need([round(x, 4) for x in pf] == [0.3057, -0.1325, -0.5036, -0.7278, -2.1271], "ค่ารายปี")
    else:
        need("ค่าประมาณ · v4 เดิม +532.8 ใหม่ +477.5 · เปลี่ยน 513 ไม้" in T, "exit ใหม่ถูกใช้")          # เลขของ ask ค่าประมาณเท่านั้น
        need(not re.search(r"\bnan\b", T), "ไม่มี nan")
        for h in ("[SETUP]", "[acf]", "[thr derived==FROZEN"): need(line(T, h) == line(REF, h), h + " เท่ากับ old")
        need(bool(re.search(r"\(B=(1000|5000)\)", line(T, "[S1 inference"))), "จำนวนชุดสลับตามที่ลงทะเบียน")
else: sys.exit(__doc__)
sys.exit(1 if bad else 0)
