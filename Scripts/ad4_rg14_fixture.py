# -*- coding: utf-8 -*-
"""ad4_rg14_fixture — rg14 แบบขนาน = แบบทีละงานทุกค่า (ยกเว้น closure_sha) · ลูกล้มต้องไม่ผ่านเงียบ (synthetic เท่านั้น · สำเนา Scripts ใน tmp ที่ลด B0/จำนวน world · ไม่แตะ run dir จริง)
usage: ad4_rg14_fixture.py            exit 0 ผ่าน / 1 ไม่ผ่าน"""
import io, json, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); N = 5; T = [f"ad4_rg14_w{k}" for k in range(50, 50 + N)]
KEY = '    w = as_ad4(synth_stable_world(ad, _rng(tag, PERM_ROOT), rho=0.10, nsig=4)); w.build_exp_caches()\n    rng = _rng(f"{tag}_p", PERM_ROOT)\n'
CASES = [("serial", 1, None), ("par3", 3, None), ("par5", 5, None), ("resume", 3, "resume"),
         ("assert", 3, f'    if tag == "{T[1]}": raise AssertionError("RG14 x: แขน Alt-2 collapse (n_distinct=1) — FAIL-loud")\n'),
         ("memory", 3, f'    if tag == "{T[1]}": raise MemoryError("x")\n'), ("die", 3, f'    if tag == "{T[1]}": os._exit(9)\n'),
         ("silent", 3, f'    if tag == "{T[1]}": os._exit(0)\n'), ("other", 3, f'    if tag == "{T[1]}": raise ValueError("x")\n'), ("parent", 3, f'    if tag == "{T[0]}": raise ValueError("x")\n'),
         ("oomkid", 3, "OOM")]


def build(d, inject):
    """repo จำลอง: code ของ clone นี้ (B0 = 3 · N world) + ข้อมูลเดิมผ่าน symlink"""
    os.makedirs(d); s = f"{d}/Scripts"; shutil.copytree(HERE, s, ignore=shutil.ignore_patterns("ad4_cert_out*", "__pycache__"))
    for x in os.listdir(REPO):
        if x not in ("Scripts", ".git"): os.symlink(f"{REPO}/{x}", f"{d}/{x}")
    p = f"{s}/ad4_card.py"; c = io.open(p, encoding="utf-8").read()
    for a, b in ((r"^B0_CAL = 99$", "B0_CAL = 3"), (r"^RG14_TAGS   = .*$", f"RG14_TAGS = {tuple(T)!r}")):
        c, k = re.subn(a, b, c, flags=re.M); assert k == 1, (a, k)
    if inject == "OOM": assert c.count("rc_ = p.wait()") == 1; c = c.replace("rc_ = p.wait()", "rc_ = -p.wait()"); inject = f'    if tag == "{T[1]}": os._exit(9)\n'   # จำลอง returncode -9 โดยไม่ส่ง signal
    if inject: assert c.count(KEY) == 1; c = c.replace(KEY, KEY + inject)
    io.open(p, "w", encoding="utf-8", newline="\n").write(c); return s


def run(root, name, W, inject, ck=None):
    s = build(f"{root}/{name}", None if inject == "resume" else inject); cp = f"{s}/ad4_cert_out_v2/rg14/checkpoint_v6.json"
    if ck: os.makedirs(os.path.dirname(cp)); io.open(cp, "w", encoding="utf-8").write(json.dumps(ck))
    r = subprocess.run([sys.executable, "-u", "-I", "-B", f"{s}/ad4_card.py", "rg14", f"--workers={W}"], cwd=f"{root}/{name}", stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    e = json.load(io.open(cp, encoding="utf-8")) if os.path.exists(cp) else {}
    live = sorted(re.findall(r"world (\d+)/\d+ (Δsd=\S+ Δq95=\S+ · distinct \S+ atom \S+)", r.stdout))
    tb = [l for l in r.stdout.splitlines() if re.match(r"^\w[\w.]*(Error|Exception)\b", l)]
    fin = [l for l in r.stdout.splitlines() if l.startswith("[RG14] Δ")]
    return dict(rc=r.returncode, ck={k: {f: v for f, v in x.items() if f != "closure_sha"} for k, x in e.items()}, raw=e, live=live, tb=tb[-1] if tb else "", fin=fin, receipt=os.path.exists(f"{s}/ad4_cert_out_v2/regress_receipt.json"), tail=r.stdout[-400:])


def main():
    root = tempfile.mkdtemp(prefix="trlrev.rg14_", dir="/tmp"); bad = 0
    def ok(name, c, info=""):
        nonlocal bad; bad += not c; print(f"  {'OK ' if c else 'BAD'} {name} {info if not c else ''}", flush=True)
    try:
        with ThreadPoolExecutor(3) as ex: R = dict(zip([c[0] for c in CASES if c[0] != "resume"], ex.map(lambda c: run(root, *c), [c for c in CASES if c[0] != "resume"])))
        a = R["serial"]; ok("serial ครบ", set(a["ck"]) == set(T) and len(a["live"]) == N, a["tail"])
        R["resume"] = run(root, "resume", 3, "resume", {k: a["raw"][k] for k in (T[0], T[3])})
        for n in ("par3", "par5"): ok(f"{n} = serial ทุกค่า", all(R[n][f] == a[f] for f in ("ck", "live", "fin", "rc", "tb", "receipt")), R[n]["tail"])
        x = R["resume"]; ok("resume = serial · บรรทัดสดเฉพาะ world ที่คำนวณ", x["ck"] == a["ck"] and x["fin"] == a["fin"] and len(x["live"]) == N - 2, x["tail"])
        for n, tb in (("assert", "AssertionError: RG14 x: แขน Alt-2 collapse (n_distinct=1)"), ("memory", "MemoryError: x"), ("die", "RuntimeError: RG14 worker rc=9"), ("silent", "RuntimeError: RG14 worker rc=0"), ("other", "RuntimeError: x"), ("parent", "ValueError: x")):
            x = R[n]; ok(f"{n}: rc 1 · ชนิดของ error ตรง · ไม่มี receipt · world อื่นไม่เพี้ยน", x["rc"] == 1 and x["tb"].startswith(tb) and not x["receipt"] and not x["fin"] and all(a["ck"][k] == v for k, v in x["ck"].items()), (x["tb"], x["tail"]))
        ok("parent: ลูกหยุดหลัง world ปัจจุบัน (ไม่เริ่ม world ถัดไป)", T[4] not in R["parent"]["ck"], sorted(R["parent"]["ck"]))
        x = R["oomkid"]; ok("oomkid: rc 137 · ไม่มี receipt", x["rc"] == 137 and not x["receipt"] and not x["fin"], (x["rc"], x["tail"]))
    finally: shutil.rmtree(root, ignore_errors=True)
    print(f"[rg14 fixture] {'ALL PASS' if not bad else f'FAIL {bad}'}"); return 1 if bad else 0


if __name__ == "__main__": sys.exit(main())
