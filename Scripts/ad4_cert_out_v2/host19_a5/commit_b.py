# -*- coding: utf-8 -*-
"""commit_b — ส่วนที่เป็นเครื่องของ commit B (AD-4 freeze · แผน freeze-commit §4 §6): แก้ card → ad4_freeze --apply → pin_ad4 --seal → ตรวจ
usage  commit_b.py <repo> --also <archive ของ report ครั้งที่ 2> [--also …]   ของจริง: branch แยก · tree สะอาด · ไม่ commit ให้ · ไม่แตะ LEDGER/STATUS/preflight_ref
       commit_b.py --rehearse     ทำทั้งหมดบน clone ชั่วคราวพร้อม chunk ปลอมของ comparators แล้วลบ · ไม่แตะ repo นี้
ข้อความที่ใส่ card = code block ในแผน §6 (แหล่งเดียว) · <N> = เลขถัดไปจาก LEDGER · ข้อใดไม่ผ่าน = exit 1 หยุดทันที
ล้มกลางทางในโหมดจริง: card อาจถูกแก้ค้าง → ทิ้งการแก้ใน branch นั้นรวม Research/ad4_frozen_cert/ แล้วรันใหม่ · commit archive ของ report ครั้งที่ 2 ก่อนรัน (ต้องการ tree สะอาด)"""
import io, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); CARD = "Plan/TRELLIS-010_card_AD4_fine_cadence.md"; PLAN = "Plan/TRELLIS-010_AD4_freeze_commit_plan.md"


def rd(p): return io.open(p, encoding="utf-8", newline="").read()
def one(L, pre):
    i = [k for k, l in enumerate(L) if l.startswith(pre)]
    if len(i) != 1: raise SystemExit(f"card: พบ {len(i)} บรรทัดที่ขึ้นต้นด้วย {pre!r}")
    return i[0]


def edit_card(card, plan, n):
    """→ ข้อความ card ใหม่ (LF) · แตะเฉพาะ: หัวข้อ §8 · บรรทัดใต้หัวข้อ · บรรทัด N คงเดิม (:88)"""
    sec = plan.replace("\r\n", "\n").split("\n## 6. ")[1].split("\n## 7. residual")[0]; B = re.findall(r"^```\n(.*?)\n```$", sec, re.M | re.S)
    if len(B) != 4 or not B[0].startswith("## 8. PREDICTION") or not B[1].startswith("~~") or "7/40" not in B[2] or not B[3].startswith("[errata"): raise SystemExit("แผน §6: ไม่พบ 4 block ตามลำดับ")
    if B[0].count("<N>") != 1 or B[2].count("<N>") != 1 or "<N>" in B[1] + B[3]: raise SystemExit("แผน §6: จำนวน <N> ผิด")
    B = [b.replace("<N>/40", n) for b in B]; L = card.replace("\r\n", "\n").split("\n"); h = one(L, "## 8. PREDICTION — ยังไม่เขียน"); w = one(L, "เขียนหลัง design freeze + certify"); k = one(L, "- **N คงเดิม (ห้ามลด")
    if w != h + 1 or "~~" in L[w]: raise SystemExit("card: §8 ไม่อยู่ในรูปที่คาด")
    L[k] += " " + B[3]; L[h:w + 1] = B[0].split("\n") + ["~~" + L[w] + "~~ " + B[1].split("~~ ", 1)[1], B[2]]; return "\n".join(L)


def run(repo, *a):
    r = subprocess.run([sys.executable, "-B"] + list(a), cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONUTF8="1")); t = (r.stdout + r.stderr).strip().split("\n")
    print(f"  {'OK ' if r.returncode == 0 else 'BAD'} {' '.join(a[:2])} rc={r.returncode} · {t[-1][:200]}")
    if r.returncode: print("\n".join(t[-25:])); raise SystemExit(1)


GATE = """import sys; sys.path.insert(0, 'Scripts'); import ad4_card as C
fc = C.FROZEN_CERT; C.main_gate_pins(fc, C.FROZEN_DIR); assert len(fc['chunks_operative']) == 39 and len(fc['chunks_all']) == int(sys.argv[2]) and fc['charge'] == sys.argv[1], (len(fc['chunks_all']), fc['charge'])
print('gate ของ main derive จาก chunk ที่ pin ได้ค่าเท่า FROZEN_CERT')"""


def apply(repo, also):
    if subprocess.run(["git", "-C", repo, "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip(): raise SystemExit("tree ไม่สะอาด")
    sys.path.insert(0, os.path.join(repo, "Scripts")); import ad4_freeze as F
    if os.path.realpath(F.__file__) != os.path.realpath(os.path.join(repo, "Scripts", "ad4_freeze.py")): raise SystemExit("ad4_freeze มาจาก repo อื่น")
    n = F.next_charge(); p = os.path.join(repo, CARD); old = rd(p); new = edit_card(old, rd(os.path.join(repo, PLAN)), n); io.open(p, "w", encoding="utf-8", newline="").write(new.replace("\n", "\r\n") if "\r\n" in old else new); print("  OK  แก้ card · charge", n)
    run(repo, "Scripts/ad4_freeze.py", "--apply", *[x for d in also for x in ("--also", d)]); run(repo, "Scripts/pin_ad4.py", "--seal"); run(repo, "Scripts/pin_ad4.py", "--check"); run(repo, "-c", GATE, n, str(58 + sum(len(rd(os.path.join(d, "report_inputs.txt")).splitlines()) - 58 for d in also)));   # แต่ละไฟล์มี c1full 58 แถว
    run(repo, "Scripts/card_scan.py", os.path.join(repo, CARD).replace("\\", "/"), "--require-pin"); run(repo, "Scripts/ledger_check.py"); return n


def rehearse():
    top = tempfile.mkdtemp(prefix="trlrev.cb.")
    try:
        repo = os.path.join(top, "repo"); src = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); subprocess.run(["git", "clone", "-q", "--no-hardlinks", src, repo], check=True); sys.path.insert(0, os.path.join(repo, "Scripts")); import ad4_freeze as F
        d = os.path.join(top, "arch"); rows = [f"{h} run_d54e50e {n.replace('/', ' ')}" for n, h in F.build()["chunks_all"]]
        for v in ("c1restr", "blk7"): os.makedirs(f"{d}/{v}"); io.open(f"{d}/{v}/{v}_0.csv", "w").write(v); rows.append(f"{F.sha(f'{d}/{v}/{v}_0.csv')} shard_01 {v} {v}_0.csv")
        io.open(f"{d}/report_inputs.txt", "w").write("\n".join(rows) + "\n"); old = rd(os.path.join(repo, CARD)).replace("\r\n", "\n").split("\n"); n = apply(repo, [d]); new = rd(os.path.join(repo, CARD)).replace("\r\n", "\n").split("\n")
        import difflib; D = [x for x in difflib.unified_diff(old, new, lineterm="", n=0) if x[:1] in "+-" and x[:3] not in ("+++", "---")]; print(f"  card: ลบ {sum(x[0] == '-' for x in D)} บรรทัด เพิ่ม {sum(x[0] == '+' for x in D)} บรรทัด (คาด 3 และ 8)")
        for x in D: print("   ", x[:150], "…" if len(x) > 150 else "")
        ch = subprocess.run(["git", "-C", repo, "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.split("\n"); print("  ไฟล์ที่เปลี่ยน:", [c for c in ch if c]); good = [x[0] for x in D].count("-") == 3 and [x[0] for x in D].count("+") == 8
    finally: shutil.rmtree(top, ignore_errors=True)
    print(f"[commit_b] rehearse {'PASS' if good else 'FAIL'}"); return 0 if good else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv[1:]
    if a == ["--rehearse"]: sys.exit(rehearse())
    if len(a) < 3 or a[1::2] != ["--also"] * (len(a) // 2) or len(a) % 2 == 0: print(__doc__); sys.exit(2)
    apply(os.path.abspath(a[0]), a[2::2]); print("[commit_b] เสร็จส่วนเครื่อง · ต่อ: LEDGER · STATUS · preflight_ref · commit"); sys.exit(0)
