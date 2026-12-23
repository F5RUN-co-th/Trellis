# -*- coding: utf-8 -*-
"""ad4_freeze — สร้าง FROZEN_CERT ของ card AD-4 จาก output ที่ archive แล้ว (ไม่พิมพ์ค่าเอง · ไม่คำนวณสถิติ)
usage  python Scripts/ad4_freeze.py            พิมพ์ dict (ไม่เขียนไฟล์)
       python Scripts/ad4_freeze.py --apply    commit B เท่านั้น (วินสั่ง freeze): คัด chunk → Research/ad4_frozen_cert/ + เขียน FROZEN_CERT ลง ad4_card.py
ที่มา: คำตัดสิน = ข้อความ OPERATIVE ใน report_d54e50e/cert_report_v2.out · chunk = host19_d54e50e_a1/ ทุกไฟล์รวม h0pilot (sha เท่านั้น) (+ chunks_all จาก --also <dir> ที่มี <variant>/*.csv และ report_inputs.txt)
main ตรวจซ้ำอิสระ: ad4_card.main_gate_pins คำนวณคำตัดสินใหม่จาก chunk แล้วเทียบค่าที่คัดมานี้"""
import os, sys, io, re, json, hashlib, pprint, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
CERT = os.path.join(HERE, "ad4_cert_out_v2"); REPORT = os.path.join(CERT, "report_d54e50e", "cert_report_v2.out")
A1 = os.path.join(CERT, "host19_d54e50e_a1", "repo", "Scripts", "ad4_cert_out_v2"); DEST = os.path.join(ROOT, "Research", "ad4_frozen_cert", "c1full")
PROBES = (("h0cal", None, 0, "h0cal_0_1.csv"), ("flip", 0, 0, "flip_c0_0_1.csv"), ("stable", None, 0, "stable_0_1.csv"))   # card :114
OPERATIVE = re.compile(r"^(h0cal|h0val|flip_c[0-6])_\d+_\d+\.csv$")


def one(rx, txt):
    m = re.findall(rx, txt, re.M)
    if len(m) != 1: raise SystemExit(f"report: {rx!r} ต้องพบ 1 ที่ ได้ {len(m)}")
    return m[0]


def sha(p): return hashlib.sha256(io.open(p, "rb").read()).hexdigest()


def comparators(root, full):
    """chunk ของ comparator ใต้ root · ต้องเท่ากับ root/report_inputs.txt ของ cert_report_v2 ครั้งที่ 2 ทุกชื่อและ sha (รวมแถว c1full) · ไม่มีไฟล์หรือไม่ตรง = หยุด"""
    p = os.path.join(root, "report_inputs.txt")
    if not os.path.isfile(p): raise SystemExit(f"--also {root}: ไม่มี report_inputs.txt")
    want = sorted((f"{x[2]}/{x[3]}", x[0]) for x in (l.split() for l in io.open(p, encoding="utf-8").read().splitlines()))
    got = [(f"{v}/{fn}", sha(os.path.join(root, v, fn))) for v in ("c1restr", "blk7") if os.path.isdir(os.path.join(root, v)) for fn in sorted(os.listdir(os.path.join(root, v))) if fn.endswith(".csv")]
    if not got or sorted(got + list(full)) != want: raise SystemExit(f"--also {root}: chunk ({len(got)} + c1full {len(full)}) ไม่ตรงกับ report_inputs.txt ({len(want)})")
    print(f"# --also {root}: " + " · ".join(f"{v} {sum(n.startswith(v + '/') for n, _ in got)} chunk" for v in ("c1restr", "blk7")), file=sys.stderr); return got


def build(also=()):
    t = io.open(REPORT, encoding="utf-8").read()
    ks, col, el = one(r"^  eligibility c1full: ks_units=(-?\d+) vs .*RG12 collapse rows=(\d+) → (\w+)", t)
    var = one(r"^  null ของ main = (\w+) \(N5", t); q05, cap, a, thr = one(r"^  α\*_dec = min\(q05 pooled N=400 = ([\d.]+), ([\d.]+)\) = ([\d.]+) .*floor\(α\*·\(B0\+1\)\) = (\d+)$", t)
    det, br, charge = one(r"empirical max detection .* = ([\d.]+)% [<≥] .*\*\*(\S+) .*charge = \+1 ⇒ (\d+/40)$", t)
    if var != "c1full" or el != "eligible": raise SystemExit("report ไม่ใช่ c1full eligible")
    rank = round(float(det) / 100 * 50)
    if f"{rank / 50 * 100:.1f}" != det: raise SystemExit("detection ไม่ตรงจำนวนเต็มบน N=50")
    d = os.path.join(A1, var); fns = sorted(f for f in os.listdir(d) if OPERATIVE.match(f))
    heads = {fn: json.loads(io.open(os.path.join(d, fn), encoding="utf-8").readline()[2:]) for fn in fns}
    if {h["closure_sha"] for h in heads.values()} != {heads[fns[0]]["closure_sha"]}: raise SystemExit("chunk หลาย closure")
    probe = [(w, c, k, io.open(os.path.join(d, fn), encoding="utf-8").read().split("\n")[2]) for w, c, k, fn in PROBES]
    allc = [(f"{var}/{fn}", sha(os.path.join(d, fn))) for fn in sorted(os.listdir(d)) if fn.endswith(".csv")]
    full = list(allc)
    for root in also: allc += comparators(root, full)
    if len({n for n, _ in allc}) != len(allc): raise SystemExit("ชื่อ chunk ซ้ำระหว่าง --also")
    return {"null_of_main": var, "eligible": True, "ks_units": int(ks), "collapse_rows": int(col), "q05": float(q05), "alpha_dec": float(a), "thr_rank": int(thr), "max_det_rank": rank,
            "branch": br, "charge": charge, "closure_sha_cert": heads[fns[0]]["closure_sha"], "chunks_operative": [(fn, sha(os.path.join(d, fn))) for fn in fns], "chunks_all": allc, "probe3": probe}


def next_charge():
    """เลข budget ถัดไปจาก LEDGER ณ ตอน freeze · "7/40" ใน report = เลขที่จองไว้เดิม ถูกใช้ไปแล้ว (freeze-commit plan §0)"""
    n = [int(x) for x in re.findall(r"^- \*\*budget:\*\* \*\*(\d+)/40 family v3\*\*", io.open(os.path.join(ROOT, "Plan", "TRELLIS-010_LEDGER.md"), encoding="utf-8").read(), re.M)]
    if not n or n != sorted(set(n)) or max(n) >= 40: raise SystemExit(f"LEDGER: ลำดับ budget ผิด {n}")
    return f"{max(n) + 1}/40"


def main(argv):
    also = [argv[i + 1] for i, x in enumerate(argv) if x == "--also"]; fc = build(also); fc["charge"] = next_charge(); lit = "FROZEN_CERT = " + pprint.pformat(fc, width=170, sort_dicts=False)
    if "--apply" not in argv: print(lit); print(f"# operative {len(fc['chunks_operative'])} · all {len(fc['chunks_all'])}", file=sys.stderr); return 0
    p = os.path.join(HERE, "ad4_card.py"); s = io.open(p, encoding="utf-8").read(); m = re.findall(r"^FROZEN_CERT = \{\}.*$", s, re.M)
    if len(m) != 1: raise SystemExit("ad4_card.py: FROZEN_CERT ไม่ว่าง หรือไม่พบ")
    os.makedirs(DEST, exist_ok=False)
    for fn, h in fc["chunks_operative"]:
        shutil.copyfile(os.path.join(A1, fc["null_of_main"], fn), os.path.join(DEST, fn))
        if sha(os.path.join(DEST, fn)) != h: raise SystemExit(f"{fn}: สำเนาไม่ตรง")
    io.open(p, "w", encoding="utf-8", newline="\n").write(s.replace(m[0], lit + "   # สร้างโดย ad4_freeze.py --apply")); print(f"apply: {len(fc['chunks_operative'])} chunk → {DEST}"); return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); sys.exit(main(sys.argv[1:]))
