#!/usr/bin/env python3
"""register_commit.py — git pre-commit / pre-merge-commit: บันทึกหลังจบ (วินสั่ง 2026-12-26) · อ่านจาก index ของ worktree ที่กำลัง commit
แตะ LEDGER หรือสมุด : ทุก CLAIM ต้องอยู่ในสมุด · branch เก่าที่ไม่มีสมุด ใช้สมุดของ repo หลัก
card/แผนวิจัยไฟล์ใหม่ (ไม่รวมไฟล์ที่มากับ merge) : ต้องยกคำถามของแถวในเล่ม 1 ที่ใกล้หัวเรื่องที่สุด (เครื่องเลือกจากสมุดก่อน commit นี้) มาไว้ในไฟล์ พร้อมบอกว่าครั้งนี้ต่างตรงไหน"""
import re, subprocess, sys
from pathlib import Path
MAIN = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(MAIN / "Scripts")); import register_find as R
CARD = re.compile(r"^Plan/[^/]*(card|goal)_[^/]*\.md$")
PLAN = re.compile(r"^Research/(.+/)?[^/]*_plan\.md$")   # แผนหาหัวข้อ: ตรวจเฉพาะหัวข้อ ทางไปเป็น EA
def git(*a):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *a], capture_output=True); return r.stdout.decode("utf-8") if r.returncode == 0 else None
def main():
    sys.stderr.reconfigure(encoding="utf-8"); st = [x.split("\t") for x in (git("diff", "--cached", "--name-status", "--no-renames") or "").splitlines()]; names = {x[-1] for x in st}; err = []
    get = lambda f, rev=":": git("show", f"{rev}{f}") or (MAIN / f).read_text(encoding="utf-8")
    if names & {R.BOOK, R.WEB, R.LEDGER}:
        e = R.check_text(get(R.BOOK), get(R.WEB), get(R.LEDGER))
        err += e if git("show", ":" + R.BOOK) else [x for x in e if x.endswith("ไม่มีในสมุด")]   # branch เก่ากว่าสมุด: LEDGER มีน้อยกว่าได้
    merged = lambda f: sys.argv[1:] == ["merge"] or git("cat-file", "-e", "MERGE_HEAD:" + f) is not None
    moved = {x[-1] for x in (l.split("\t") for l in (git("diff", "--cached", "--name-status", "-M") or "").splitlines()) if x[0][0] == "R"}
    new = [x[-1] for x in st if x[0] == "A" and not merged(x[-1]) and x[-1] not in moved]
    for f in [f for f in new if CARD.match(f) or PLAN.match(f)]:
        if not re.search(r"(?m)^#+ .*ทางไปเป็น EA", git("show", ":" + f)): err.append(f"{f}: ไม่มีหัวข้อ ทางไปเป็น EA (วินสั่ง 2026-12-26: งานวิจัยต้องแปลงเป็น EA ได้)")
    for f in [f for f in new if CARD.match(f)]:
        t = git("show", ":" + f); flat = re.sub(r"\s+", " ", t)
        head = re.search(r"(?m)^#\s+(.+)", t); hit = R.near(head[1] if head else t[:300], [(R.BOOK, R.rows_of(get(R.BOOK, "HEAD:")))], k=5, least=.15)
        if not hit: print(f"แจ้ง: {f} ไม่มีแถวในสมุดที่ใกล้หัวเรื่อง · ตรวจเองด้วย register_find.py และเขียนหัวเรื่องเป็นคำถามจริง", file=sys.stderr)
        for a, b, i, c in hit:
            q = re.sub(r"\s+", " ", c[0].split(" (")[0])[:60]
            if q not in flat: err.append(f"{f}: ยังไม่ได้เทียบกับ {b}:{i} \"{q}\"")
    if err: print("บันทึกหลังจบ / ค้นก่อนหา — ยัง commit ไม่ได้:\n" + "\n".join("- " + e for e in err[:12]), file=sys.stderr)
    return 1 if err else 0
try: raise SystemExit(main())
except Exception as x: print(f"register_commit ผิดพลาด ({type(x).__name__}: {x}) · ยัง commit ไม่ได้ · แจ้งวิน", file=sys.stderr); raise SystemExit(1)
