#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ms2_gate_read — อ่านคำตัดสินด่านโลกจำลองของ MS-2 (card §4 ข้อ 4 · กติกา tracker ฒ1.44, ฒ1.45)
usage: ms2_gate_read.py --selftest | <done.txt> <sum.out> <exit ของ sum> <npz> <npz>
PASS (exit 0) = ผ่าน · STOP (exit 3) = ไม่ผ่าน วาง MS2-STOP · TOOL (exit 2) = เครื่องมือหรือไฟล์ผิด หยุดหาเหตุ ไม่มีคำตัดสิน
`ms2_run.py sum` ตรวจแค่ว่า code ตรงกันและ seed ไม่ซ้ำ · seed ที่ลงทะเบียน จำนวนโลกต่อ seed และค่าที่ไม่ใช่ตัวเลข ตรวจที่นี่ และอัตราใน sum.out ต้องตรงกับ npz สองไฟล์นี้"""
import itertools, re, sys, zipfile
import numpy as np
SEEDS = ("20270311", "20270312"); EACH = 500; WORLDS = 1000
CODE = "b372d3630e973612fcaf1fe46028011fea2191631d6a84ebcbbba70a7e73b003"      # code() ของ ms2_run.py ที่ 2646793
LINE = re.compile(r"\[ms2 โลกจำลอง\] (\d+) โลก · พบ ([01]\.\d{4}) ที่ 5% \(เพดาน (0\.\d{4})\) · .* · (PASS|FAIL)")


def source(Z):
    """Z = [(seed, code, t, p)] → "" = ชุดที่ลงทะเบียน · มิฉะนั้น = เหตุที่ใช้ไม่ได้"""
    if sorted(str(s) for s, _c, _t, _p in Z) != list(SEEDS): return "seed ไม่ใช่สองชุดที่กำหนด"
    if any(c != CODE for _s, c, _t, _p in Z): return "code ไม่ใช่ 2646793"
    if any(len(t) != EACH or len(p) != EACH for _s, _c, t, p in Z): return f"ไม่ครบ {EACH} โลกต่อ seed"
    return "" if all(np.isfinite(t).all() and np.isfinite(p).all() for _s, _c, t, p in Z) else "t หรือ p ไม่ใช่ตัวเลข"


def decide(done, text, code, Z):
    """done = ข้อความของ done.txt · text = stdout ของ sum · code = exit ของ sum · Z = npz → (คำตัดสิน, เหตุ)"""
    ends = re.findall(r"(?m)^(\S+) exit=(\S+)", done)
    if sorted(ends) != [(s, "0") for s in SEEDS]: return "TOOL", f"exit ของ world ไม่ใช่ 0 ครบสอง seed: {ends}"
    why = source(Z)
    if why: return "TOOL", "npz: " + why
    rows = [m for m in map(LINE.fullmatch, text.strip().splitlines()) if m]
    if len(rows) != 1 or len(text.strip().splitlines()) != 1: return "TOOL", "ไม่มีบรรทัดสรุปพอดีหนึ่งบรรทัด"
    n, rate, cap, word = rows[0].groups()
    if int(n) != WORLDS: return "TOOL", f"โลก {n} ไม่ใช่ {WORLDS}"
    mine = f"{(np.concatenate([p for _s, _c, _t, p in Z]) <= .05).mean():.4f}"
    if mine != rate: return "TOOL", f"อัตราในบรรทัดสรุป {rate} ไม่ตรงกับ npz {mine}"
    if (word == "FAIL") != (float(rate) > float(cap)) or code != {"PASS": 0, "FAIL": 1}[word]: return "TOOL", f"บรรทัดสรุปขัดกันเอง: {rate} เพดาน {cap} {word} exit {code}"
    return ("PASS" if word == "PASS" else "STOP"), f"พบ {rate} เพดาน {cap}"


def selftest():
    row = lambda n, r, w: f"[ms2 โลกจำลอง] {n} โลก · พบ {r} ที่ 5% (เพดาน 0.0638) · ที่ 2.5% 0.0200 · ฝั่งบวกที่ 5% 0.0500 · t เฉลี่ย -0.020 (se 0.030) sd 1.000 · {w}\n"
    texts = {"63": row(1000, "0.0630", "PASS"), "64": row(1000, "0.0640", "FAIL"), "1000": row(1000, "1.0000", "FAIL"), "โลกขาด": row(999, "0.0630", "FAIL"), "โลกเกิน": row(2000, "0.0630", "PASS"), "คำขัดเลข ผ่าน": row(1000, "0.0640", "PASS"), "คำขัดเลข ไม่ผ่าน": row(1000, "0.0630", "FAIL"),
             "ไฟล์ผิดชุด": "[ms2] FAIL: npz จาก code อื่น หรือ seed ซ้ำ\n", "ว่าง": "", "traceback": "Traceback (most recent call last):\nValueError: x\n", "สองบรรทัด": row(1000, "0.0630", "PASS") + row(1000, "0.0640", "FAIL"), "มีคำเตือนนำ": "warning\n" + row(1000, "0.0630", "PASS")}

    def files(k, seeds=SEEDS, n=(EACH, EACH), code=CODE, nan=""):
        p = np.r_[np.full(k, .01), np.full(sum(n) - k, .5)]; t = np.zeros(len(p))
        if nan: dict(t=t, p=p)[nan][-1] = np.nan
        c = n[0]; return [(int(seeds[0]), CODE, t[:c], p[:c]), (int(seeds[1]), code, t[c:], p[c:])]
    good = {f"ถูกชุด {k}": files(k) for k in (63, 64, 1000)}; good["สลับลำดับไฟล์ 63"] = files(63)[::-1]
    bad = {"seed ชุดอื่น": files(63, ("20271226", "20271227")), "seed ผิดหนึ่ง": files(63, (SEEDS[0], "20271226")), "seed ซ้ำ": files(63, (SEEDS[0],) * 2), "code อื่น": files(63, code="x"), "900/100": files(63, n=(900, 100)), "499 โลก": files(63, n=(500, 499)),
           "NaN ใน t": files(63, nan="t"), "NaN ใน p": files(63, nan="p"), "ไฟล์เดียว": files(63)[:1], "สามไฟล์": files(63) + files(63)[:1], "ไม่มีไฟล์": []}
    ends = ["", "0", "1", "139"]; third = ["", "20271226 exit=0\n"]; count = dict(PASS=0, STOP=0, TOOL=0); wrong = []
    for (a, b), x, rep, (k, t), c, (z, Z) in itertools.product(itertools.product(ends, ends), third, (False, True), texts.items(), (0, 1, 2), {**good, **bad}.items()):
        done = "start 20270311 01:00:00\n" + "".join(f"{s} exit={e} 02:00:00\n" for s, e in zip(SEEDS, (a, b)) if e) + (f"{SEEDS[0]} exit={a} 02:00:00\n" if rep and a else "") + x
        clean = (a, b, x, rep) == ("0", "0", "", False) and z in good and z.split()[-1] == k
        want = "PASS" if clean and k == "63" and c == 0 else "STOP" if clean and k in ("64", "1000") and c == 1 else "TOOL"
        v = decide(done, t, c, Z)[0]; count[v] += 1
        if v != want: wrong.append((a, b, x, rep, k, c, z, v, want))
    ok = not wrong and (count["PASS"], count["STOP"]) == (2, 2)
    print(f"[ms2_gate_read] {sum(count.values())} กรณี · PASS {count['PASS']} · STOP {count['STOP']} · TOOL {count['TOOL']} · {'ALL PASS' if ok else 'FAIL ' + str(wrong[:3])}"); return int(not ok)


def main(v):
    sys.stdout.reconfigure(encoding="utf-8")
    if v == ["--selftest"]: return selftest()
    if len(v) != 5 or not v[2].isdigit(): print(__doc__); return 2
    try:
        done, text = (open(f, encoding="utf-8").read() for f in v[:2]); Z = []
        for f in v[3:]:
            with np.load(f) as z: Z.append((int(z["seed"]), str(z["code"]), z["t"], z["p"]))
    except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile) as e: print(f"TOOL: อ่านไฟล์ไม่ได้ {type(e).__name__}: {e}"); return 2
    word, why = decide(done, text, int(v[2]), Z); print(f"{word}: {why}"); return {"PASS": 0, "STOP": 3, "TOOL": 2}[word]


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
