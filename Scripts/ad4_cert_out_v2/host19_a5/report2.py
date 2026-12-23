# -*- coding: utf-8 -*-
"""report2 — cert_report_v2 ครั้งที่ 2 ของ AD-4 (freeze-commit plan §1 C7) · รันบน .19 หลัง cert_shards check ผ่าน
usage  python -I -B report2.py <variant ที่ครบ …>      (c1restr blk7) | --selftest
1) สำเนาใหม่ของ report_d54e50e/repo (ชุดที่รันครั้งแรก) ต้องเท่าต้นทางทุกไฟล์ และ chunk c1full = run_d54e50e ทุกไฟล์  2) เพิ่ม chunk ของ variant ตาม shards_out/report_inputs_<variant>.txt (sha ตรง)
3) รัน cert_report_v2  4) เกณฑ์ (ก) สี่บรรทัด OPERATIVE ของ c1full เท่าครั้งแรกทุกตัวอักษร (ค) epoch เดียว 9ed0224ca8 จำนวน series = 12 + 10 ต่อ variant · ไม่มี [staging] · ทุก variant ที่ใส่มีบรรทัด eligibility
ไม่พิมพ์เนื้อหารายงาน พิมพ์เฉพาะชื่อเกณฑ์กับ PASS/FAIL และ sha256 · exit 0 ผ่าน / 1 เกณฑ์ไม่ผ่าน / 2 เตรียมไม่ครบ (ยังไม่รัน) / 76 เครื่องแน่น (ยังไม่รัน) · ไม่รันซ้ำเอง"""
import hashlib, os, shutil, subprocess, sys, time
ROOT = "/home/dev-ai/trellis-test"; FIRST = f"{ROOT}/report_d54e50e"; RUN = f"{ROOT}/run_d54e50e/repo"; SH = f"{ROOT}/shards_out"; BASE = f"{ROOT}/report2_d54e50e"; PY = f"{ROOT}/python/bin/python3.11"
FIRST_SHA = "ec9fcde2a6543ec36d3d4d6dea329e71218f89f069bf2b45819345f8e3e0a8fd"; V2 = "Scripts/ad4_cert_out_v2"; ALLOWED = ("c1restr", "blk7"); N_FULL = 58
HEADS = ("  eligibility c1full:", "  null ของ main", "  α*_dec = ", "  R6 "); EPOCH = "epoch table (closure_sha → series): "


def say(*a): print(time.strftime("%H:%M:%S", time.gmtime()), *a, flush=True)
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def tree(d): return {os.path.relpath(os.path.join(r, f), d): sha(os.path.join(r, f)) for r, _, fs in os.walk(d) for f in fs}


def judge(first, second, variants):
    """→ [(เกณฑ์, ผ่านไหม)] จากข้อความของรายงานสองครั้ง"""
    a, b = first.split("\n"), second.split("\n"); pick = lambda L, h: [x for x in L if x.startswith(h)]; ep = [x.split(EPOCH)[1].strip() for x in b if EPOCH in x]
    r = [(f"(ก) บรรทัด '{h.strip()}' เท่าครั้งแรก", len(pick(a, h)) == 1 and pick(a, h) == pick(b, h)) for h in HEADS]
    r += [("(ค) epoch เดียว จำนวน series ตรง", ep == [f"9ed0224ca8…: {12 + 10 * len(variants)} series"]), ("ไม่มี [staging]", "[staging]" not in second and "(staging" not in second)]
    return r + [(f"มีผล eligibility ของ {v} (descriptive)", len([x for x in pick(b, f"  eligibility {v}: ") if "ks_units=" in x]) == 1) for v in variants]


def build(variants):
    """เตรียมสำเนา → [ข้อความผิด]"""
    if os.path.exists(BASE): return [f"มี {BASE} อยู่แล้ว"]
    if sha(f"{FIRST}/cert_report_v2.out") != FIRST_SHA: return ["output ครั้งแรกไม่ตรง sha ที่ archive"]
    src = tree(f"{FIRST}/repo"); full = {k: v for k, v in tree(f"{RUN}/{V2}/c1full").items()}; msgs = []
    if any(k.startswith(f"{V2}/{v}/") for k in src for v in ALLOWED): msgs.append("สำเนาครั้งแรกมี comparator อยู่แล้ว")
    if {k[len(V2) + 8:]: v for k, v in src.items() if k.startswith(f"{V2}/c1full/")} != full or len([k for k in full if k.endswith(".csv")]) != N_FULL: msgs.append("chunk c1full ไม่เท่ากับ run_d54e50e")
    rows = []
    for v in variants:
        p = f"{SH}/report_inputs_{v}.txt"
        if not os.path.exists(p): msgs.append(f"ไม่มี {p} (cert_shards check ยังไม่ผ่าน)"); continue
        L = [x.split() for x in open(p, encoding="utf-8").read().splitlines()]; rows += L
        if not L or any(x[2] != v for x in L) or len({x[3] for x in L}) != len(L): msgs.append(f"{p} ผิดรูปแบบ")
    if msgs: return msgs
    shutil.copytree(f"{FIRST}/repo", f"{BASE}/repo", symlinks=True)
    if tree(f"{BASE}/repo") != src: return ["สำเนาไม่เท่าต้นทาง"]
    for h, shard, v, f in rows:
        d = f"{BASE}/repo/{V2}/{v}"; os.makedirs(d, exist_ok=True); shutil.copyfile(f"{ROOT}/{shard}/run_a3/repo/{V2}/{v}/{f}", f"{d}/{f}")
        if sha(f"{d}/{f}") != h: msgs.append(f"{v}/{f} sha ไม่ตรง")
    with open(f"{BASE}/report_inputs.txt", "x", encoding="utf-8") as g: g.write("".join(f"{h} run_d54e50e c1full {k}\n" for k, h in sorted(full.items())) + "".join(" ".join(x) + "\n" for x in rows))
    return msgs


def main(variants):
    if not variants or any(v not in ALLOWED for v in variants) or len(set(variants)) != len(variants): print(__doc__); return 2
    say("driver sha256", sha(os.path.abspath(__file__))); sys.path.insert(0, f"{RUN}/Scripts"); import host19_state as S
    avail, load1 = S.mem_load(); say(f"MemAvailable_MB={avail} load1={load1}")
    if not (avail >= 8192 and load1 < 14): say("STOP เครื่องแน่น ยังไม่รัน"); return 76
    bad = build(variants)
    if bad: say("STOP เตรียมไม่ครบ", bad); return 2
    env = {k: v for k, v in S.child_env("x", 0, 0, "x", "x").items() if not k.startswith("TRELLIS_")}; out = f"{BASE}/cert_report_v2.out"; t0 = time.time()
    with open(out, "x") as f: rc = subprocess.run(["/usr/bin/nice", "-n", "19", PY, "-u", "-I", "-B", "Scripts/ad4_card.py", "cert_report_v2"], cwd=f"{BASE}/repo", env=env, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT).returncode
    say(f"cert_report_v2 rc={rc} {time.time() - t0:.0f}s sha256={sha(out)} · inputs sha256={sha(f'{BASE}/report_inputs.txt')}"); R = judge(open(f"{FIRST}/cert_report_v2.out", encoding="utf-8").read(), open(out, encoding="utf-8", errors="replace").read(), variants)
    for n, ok in R: say("PASS" if ok else "FAIL", n)
    good = rc == 0 and all(ok for _, ok in R); say(f"[report2] {'PASS' if good else 'FAIL'}"); return 0 if good else 1


def selftest():
    a = "\n".join(["  eligibility c1full: ks_units=1 x", "  eligibility c1restr: ยังไม่มี h0cal+h0val ครบ", "  null ของ main = c1full (N5)", "  α*_dec = min(1)", "  R6 (N4) y", "NO " + EPOCH + "9ed0224ca8…: 12 series"]); b = a.replace("c1restr: ยังไม่มี h0cal+h0val ครบ", "c1restr: ks_units=9 z").replace("12 series", "22 series"); g = lambda x, v=("c1restr",): all(ok for _, ok in judge(a, x, v)); bad = []
    for n, c in (("ครบและเท่าเดิม = ผ่าน", g(b)), ("c1full เปลี่ยนหนึ่งตัวอักษร = ตก", not g(b.replace("ks_units=1 x", "ks_units=2 x"))), ("α* เปลี่ยน = ตก", not g(b.replace("min(1)", "min(2)"))), ("R6 เปลี่ยน = ตก", not g(b.replace("(N4) y", "(N4) n"))), ("null เปลี่ยน = ตก", not g(b.replace("main = c1full", "main = blk7"))), ("บรรทัดซ้ำ = ตก", not g(b + "\n  R6 (N4) y")), ("สอง epoch = ตก", not g(b.replace("22 series", "21 series · abc: 1 series"))), ("จำนวน series ผิด = ตก", not g(b.replace("22 series", "21 series"))), ("staging = ตก", not g(b + "\n  [staging] cell 0")), ("variant ไม่มีผล = ตก", not g(a.replace("12 series", "22 series"))), ("comparator INELIGIBLE ไม่ทำให้ตก", g(b.replace("ks_units=9 z", "ks_units=9999 INELIGIBLE")))):
        print("  OK " if c else "  BAD", n); bad += [] if c else [n]
    print(f"[report2] selftest {'ALL PASS' if not bad else 'FAIL'}"); return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:]))
