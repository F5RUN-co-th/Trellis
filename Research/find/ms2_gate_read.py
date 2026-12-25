#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ms2_gate_read — อ่านคำตัดสินด่านโลกจำลองของ MS-2 (card §4 ข้อ 4 · กติกา tracker ฒ1.44)
usage: ms2_gate_read.py --selftest | <done.txt> <sum.out> <exit ของ sum>
PASS (exit 0) = ผ่าน · STOP (exit 3) = ไม่ผ่าน วาง MS2-STOP · TOOL (exit 2) = เครื่องมือหรือไฟล์ผิด หยุดหาเหตุ ไม่มีคำตัดสิน
ไม่อ่าน npz: ความถูกของ seed และ code ใน npz ตรวจโดย `ms2_run.py sum`"""
import itertools, re, sys
SEEDS = ("20270311", "20270312"); WORLDS = 1000
LINE = re.compile(r"\[ms2 โลกจำลอง\] (\d+) โลก · พบ (0\.\d{4}) ที่ 5% \(เพดาน (0\.\d{4})\) · .* · (PASS|FAIL)")


def decide(done, text, code):
    """done = ข้อความของ done.txt · text = stdout ของ sum · code = exit ของ sum → (คำตัดสิน, เหตุ)"""
    ends = re.findall(r"(?m)^(\S+) exit=(\S+)", done)
    if sorted(ends) != [(s, "0") for s in SEEDS]: return "TOOL", f"exit ของ world ไม่ใช่ 0 ครบสอง seed: {ends}"
    rows = [m for m in map(LINE.fullmatch, text.strip().splitlines()) if m]
    if len(rows) != 1 or len(text.strip().splitlines()) != 1: return "TOOL", "ไม่มีบรรทัดสรุปพอดีหนึ่งบรรทัด"
    n, rate, cap, word = rows[0].groups()
    if int(n) != WORLDS: return "TOOL", f"โลก {n} ไม่ใช่ {WORLDS}"
    if (word == "FAIL") != (float(rate) > float(cap)) or code != {"PASS": 0, "FAIL": 1}[word]: return "TOOL", f"บรรทัดสรุปขัดกันเอง: {rate} เพดาน {cap} {word} exit {code}"
    return ("PASS" if word == "PASS" else "STOP"), f"พบ {rate} เพดาน {cap}"


def selftest():
    row = lambda n, r, w: f"[ms2 โลกจำลอง] {n} โลก · พบ {r} ที่ 5% (เพดาน 0.0638) · ที่ 2.5% 0.0200 · ฝั่งบวกที่ 5% 0.0500 · t เฉลี่ย -0.020 (se 0.030) sd 1.000 · {w}\n"
    texts = {"ผ่าน": row(1000, "0.0630", "PASS"), "ไม่ผ่าน": row(1000, "0.0640", "FAIL"), "โลกขาด": row(999, "0.0500", "FAIL"), "โลกเกิน": row(2000, "0.0500", "PASS"), "คำขัดเลข ผ่าน": row(1000, "0.0700", "PASS"), "คำขัดเลข ไม่ผ่าน": row(1000, "0.0500", "FAIL"),
             "ไฟล์ผิดชุด": "[ms2] FAIL: npz จาก code อื่น หรือ seed ซ้ำ\n", "ว่าง": "", "traceback": "Traceback (most recent call last):\nValueError: x\n", "สองบรรทัด": row(1000, "0.0630", "PASS") + row(1000, "0.0640", "FAIL"), "มีคำเตือนนำ": "warning\n" + row(1000, "0.0630", "PASS")}
    ends = ["", "0", "1", "139"]; third = ["", "20271226 exit=0\n"]; count = {"PASS": [], "STOP": [], "TOOL": []}
    for (a, b), x, rep, (k, t), c in itertools.product(itertools.product(ends, ends), third, (False, True), texts.items(), (0, 1, 2)):
        done = "start 20270311 01:00:00\n" + "".join(f"{s} exit={e} 02:00:00\n" for s, e in zip(SEEDS, (a, b)) if e) + (f"{SEEDS[0]} exit={a} 02:00:00\n" if rep and a else "") + x
        v = decide(done, t, c)[0]; count[v].append((a, b, x, rep, k, c))
    want = {"PASS": [("0", "0", "", False, "ผ่าน", 0)], "STOP": [("0", "0", "", False, "ไม่ผ่าน", 1)]}
    n = sum(map(len, count.values())); bad = [k for k in want if count[k] != want[k]]
    print(f"[ms2_gate_read] {n} กรณี · PASS {len(count['PASS'])} · STOP {len(count['STOP'])} · TOOL {len(count['TOOL'])} · {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return int(bool(bad))


def main(v):
    sys.stdout.reconfigure(encoding="utf-8")
    if v == ["--selftest"]: return selftest()
    if len(v) != 3 or not v[2].isdigit(): print(__doc__); return 2
    word, why = decide(open(v[0], encoding="utf-8").read(), open(v[1], encoding="utf-8").read(), int(v[2])); print(f"{word}: {why}"); return {"PASS": 0, "STOP": 3, "TOOL": 2}[word]


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
