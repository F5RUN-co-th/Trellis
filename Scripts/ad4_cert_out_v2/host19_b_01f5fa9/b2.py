"""tests of the shared B-part rule on the committed clone (probe_b2/full). Independent tests side by side, each waits for load < 9. Prints rc, failures, last line."""
import hashlib, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
ROOT = "/home/dev-ai/trellis-test"; BASE = f"{ROOT}/probe_b2"; FULL = f"{BASE}/full"; OUT = f"{BASE}/out"; PY = f"{ROOT}/python/bin/python3.11"; OLD = f"{ROOT}/probe_b1/clone/Scripts"
sys.path.insert(0, f"{FULL}/Scripts")
import host19_state as S
ENV = {k: v for k, v in S.child_env("x", 0, 0, "x", "x").items() if not k.startswith("TRELLIS_")}
def say(*a): print(time.strftime("%H:%M:%S", time.gmtime()), *a, flush=True)
def run(name, args):
    while os.getloadavg()[0] >= 9: time.sleep(3)
    t0 = time.time(); p = f"{OUT}/{name}.out"
    with open(p, "x") as f: rc = subprocess.run(["/usr/bin/nice", "-n", "19", PY, "-u", "-I", "-B"] + args, cwd=FULL, env=ENV, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT).returncode
    L = [l.rstrip() for l in open(p, encoding="utf-8", errors="replace") if l.strip()]; bad = [l for l in L if "BAD" in l or "TOOL" in l or "Traceback" in l][:12]
    say(f"{name}: rc={rc} {time.time()-t0:.0f}s" + "".join("\n      " + l[:220] for l in bad + L[-1:])); return rc
JUDGE = """import sys,json,hashlib
sys.path.insert(0,sys.argv[1]); import host19_state as S, host19_accept as A
for rd in sys.argv[4:]:
    try: st,n=S.judge(rd,A.resolve_b_start(rd)[0],json.loads(sys.argv[3]),*sys.argv[2].split(','))
    except Exception as e: st,n=type(e).__name__,[str(e)]
    print(rd.split('ad4_cert_out_v2/')[1],st,len(n),hashlib.sha256(json.dumps(n,ensure_ascii=False).encode()).hexdigest()[:16])
"""
def judge_all():
    A = f"{FULL}/Scripts/ad4_cert_out_v2"; dirs = sorted(d for d, s, _ in os.walk(A) if "run" in s and os.path.basename(d).startswith(("host19_", "run_")))
    tags = json.dumps([f"ad4_rg14_w{k}" for k in range(50, 100)]); key = "98f2e73b2202f77d29c102e27103afa57cca9ff39fd837fb11ce0ebddaf82bbb,9ed0224ca89c7d90058532f60383629b6db88e171d3d70140361fa1e384f1ace"
    r = [subprocess.run([PY, "-I", "-B", "-c", JUDGE, s, key, tags] + dirs, capture_output=True, text=True, env=ENV) for s in (OLD, f"{FULL}/Scripts")]
    same = r[0].stdout == r[1].stdout and len(r[0].stdout) > 0; say(f"judge old/new: dirs={len(dirs)} same={same}\n" + r[1].stdout + r[1].stderr[-400:]); return 0 if same and dirs else 1
say("HEAD", subprocess.run(["git", "-C", FULL, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(), "load", os.getloadavg()[0]); os.makedirs(OUT)
J = [("accept_self", ["Scripts/host19_accept.py", "--selftest"]), ("cert_plan_self", ["Scripts/cert_plan.py", "--selftest"]), ("cert_shards_self", ["Scripts/cert_shards.py", "--selftest"]), ("watch_self", ["Scripts/host19_watch.py", "--selftest"]), ("enum", ["Scripts/host19_main_enum.py"]), ("real", ["Scripts/host19_main_real.py"]), ("accept_mut", ["Scripts/host19_accept.py", "--mutation"])]
J += [(f"real_mut{i}", ["Scripts/host19_main_real.py", "--mutation", f"{i}/4"]) for i in range(4)] + [(f"cert_plan_mut{i}", ["Scripts/cert_plan.py", "--mutation", f"{i}/4"]) for i in range(4)]
with ThreadPoolExecutor(6) as ex: rc = [x.result() for x in [ex.submit(judge_all)] + [ex.submit(run, *j) for j in J]]
say("summary", len(rc), "tests, non-zero:", sum(x != 0 for x in rc))
