# -*- coding: utf-8 -*-
"""A5 on the commit to merge (review G1-G4): independent parts side by side, each part waits for load < 9. Runs the committed clone only. Prints rc, summary lines, sha256. Never prints report or chunk content."""
import hashlib, json, os, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
ROOT = "/home/dev-ai/trellis-test"; BASE = f"{ROOT}/probe_a5_7fe74e6"; FULL = f"{BASE}/full"; OUT = f"{BASE}/out"; PY = f"{ROOT}/python/bin/python3.11"; OLD = f"{ROOT}/run_d54e50e/repo/Scripts"
sys.path.insert(0, f"{FULL}/Scripts")
import host19_state as S
ENV = {k: v for k, v in S.child_env("x", 0, 0, "x", "x").items() if not k.startswith("TRELLIS_")}
def say(*a): print(time.strftime("%H:%M:%S", time.gmtime()), *a, flush=True)
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def run(name, args, cwd=FULL, tail=1, flt=None):
    while os.getloadavg()[0] >= 9: time.sleep(5)
    t0 = time.time(); p = f"{OUT}/{name}.out"
    with open(p, "x") as f: rc = subprocess.run(["/usr/bin/nice", "-n", "19", PY, "-u", "-I", "-B"] + args, cwd=cwd, env=ENV, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT).returncode
    L = [l.rstrip() for l in open(p, encoding="utf-8", errors="replace") if l.strip()]
    say(f"{name}: rc={rc} {time.time()-t0:.0f}s" + "".join("\n      " + l[:200] for l in ((flt(L) if flt else []) + L[-tail:] if tail else (flt(L) if flt else [])))); return rc
JUDGE = """import sys,json,hashlib
sys.path.insert(0,sys.argv[1]); import host19_state as S, host19_accept as A
ok=[]
for rd in sys.argv[4:]:
    try: st,n=S.judge(rd,A.resolve_b_start(rd)[0],json.loads(sys.argv[3]),*sys.argv[2].split(','))
    except Exception as e: st,n=type(e).__name__,[str(e)]
    print(rd.split('ad4_cert_out_v2/')[1],st,len(n),hashlib.sha256(json.dumps(n,ensure_ascii=False).encode()).hexdigest()[:16])
"""
def judge_all():
    A = f"{FULL}/Scripts/ad4_cert_out_v2"; dirs = sorted(d for d, s, _ in os.walk(A) if "run" in s and os.path.basename(d).startswith(("host19_", "run_")))
    tags = json.dumps([f"ad4_rg14_w{k}" for k in range(50, 100)]); key = "98f2e73b2202f77d29c102e27103afa57cca9ff39fd837fb11ce0ebddaf82bbb,9ed0224ca89c7d90058532f60383629b6db88e171d3d70140361fa1e384f1ace"
    r = [subprocess.run([PY, "-I", "-B", "-c", JUDGE, s, key, tags] + dirs, capture_output=True, text=True, env=ENV) for s in (OLD, f"{FULL}/Scripts")]
    say(f"judge old/new: dirs={len(dirs)} rc={[x.returncode for x in r]} same={r[0].stdout == r[1].stdout and len(r[0].stdout) > 0}"); print(r[0].stdout + r[0].stderr[-500:]); print("" if r[0].stdout == r[1].stdout else "NEW\n" + r[1].stdout + r[1].stderr[-500:])
def report_again():
    R = f"{BASE}/rep"; shutil.copytree(f"{FULL}/Scripts", f"{R}/Scripts", ignore=shutil.ignore_patterns("ad4_cert_out_v2")); shutil.copytree(f"{FULL}/Plan", f"{R}/Plan"); shutil.copytree(f"{FULL}/Research", f"{R}/Research"); os.symlink(f"{FULL}/D:", f"{R}/D:")
    shutil.copytree(f"{FULL}/Scripts/ad4_cert_out_v2/host19_d54e50e_a1/repo/Scripts/ad4_cert_out_v2/c1full", f"{R}/Scripts/ad4_cert_out_v2/c1full")
    run("cert_report_v2", ["Scripts/ad4_card.py", "cert_report_v2"], cwd=R, tail=0); say("cert_report_v2 sha256", sha(f"{OUT}/cert_report_v2.out"), "expected ec9fcde2a6543ec36d3d4d6dea329e71218f89f069bf2b45819345f8e3e0a8fd")
def runner():
    D = f"{ROOT}/run_7fe74e6"
    for m in ("preflight", "regress", "main"):
        rc = run("run_" + m, [f"{D}/repo/Scripts/host19_run.py", D, m], tail=3)
        if rc != (77 if m == "main" else 0): say("STOP runner", m, rc); return
    say("main before rg14 = gate 77")
def main():
    say("HEAD", subprocess.run(["git", "-C", FULL, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(), "load", S.mem_load()); os.makedirs(OUT, exist_ok=True)
    bad = lambda L: [l for l in L if "BAD" in l or "TOOL" in l or "FAIL" in l][:12]
    J = [("accept_self", ["Scripts/host19_accept.py", "--selftest"], bad), ("cert_plan_self", ["Scripts/cert_plan.py", "--selftest"], None), ("cert_shards_self", ["Scripts/cert_shards.py", "--selftest"], None), ("watch_self", ["Scripts/host19_watch.py", "--selftest"], None),
         ("report_fixture", ["Scripts/ad4_report_fixture.py"], None), ("enum", ["Scripts/host19_main_enum.py"], None), ("real", ["Scripts/host19_main_real.py"], bad), ("accept_mut", ["Scripts/host19_accept.py", "--mutation"], bad)]
    J += [(f"real_mut{i}", ["Scripts/host19_main_real.py", "--mutation", f"{i}/4"], lambda L: L) for i in range(4)] + [(f"enum_mut{i}", ["Scripts/host19_main_enum.py", "--mutation", f"{i}/4"], bad) for i in range(4)] + [(f"cert_plan_mut{i}", ["Scripts/cert_plan.py", "--mutation", f"{i}/4"], bad) for i in range(4)]
    with ThreadPoolExecutor(5) as ex:
        r = ex.submit(runner); f = [ex.submit(judge_all), ex.submit(report_again)] + [ex.submit(run, n, a, FULL, 1, b) for n, a, b in J]
        rcs = [x.result() for x in f][2:]; r.result()
    # last: this fixture gives its children a fake TRELLIS_RUN_ID, which the orphan gate of any runner start would refuse
    while not os.path.exists(f"{ROOT}/shard_91/run_rg14/run/rg14.1.log") or not os.path.exists(f"{ROOT}/shard_00/run_a3/run/rg14.1.log"): time.sleep(10)
    rcs.append(run("fixture_probe", ["Scripts/ad4_main_fixture.py", "--probe"], flt=bad)); say("summary", len(rcs), "tests, non-zero:", sum(x != 0 for x in rcs))
if __name__ == "__main__": main(); say("end")
