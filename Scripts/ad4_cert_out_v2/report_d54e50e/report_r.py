# -*- coding: utf-8 -*-
"""cert_report_v2 + ad4_report_aux driver (AD-4 certify v2 · Progress Log 2026-12-22 pre-registration (a)-(d)).
Runs in a verified copy of run_d54e50e/repo. Prints only rc, timing, env keys, sha256 of files. Never prints report content."""
import hashlib, os, subprocess, sys, time
ROOT = "/home/dev-ai/trellis-test"
BASE = f"{ROOT}/report_d54e50e"
REPO = f"{BASE}/repo"
PY = f"{ROOT}/python/bin/python3.11"
sys.path.insert(0, f"{ROOT}/run_d54e50e/repo/Scripts")
import host19_state as S


def say(*a): print(time.strftime("%H:%M:%S", time.gmtime()), *a, flush=True)
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()


def run(args, out, env):
    avail, load1 = S.mem_load()
    say(f"MemAvailable_MB={avail} load1={load1}")
    if not (avail >= 8192 and load1 < 14): say("STOP resources below the runner gate"); return None
    t0 = time.time()
    with open(out, "x") as f:
        rc = subprocess.run(["/usr/bin/nice", "-n", "19", PY, "-u", "-I", "-B"] + args, cwd=REPO, env=env,
                            stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT).returncode
    say(f"{os.path.basename(out)}: rc={rc} {time.time()-t0:.0f}s sha256={sha(out)}")
    return rc


def main():
    say("driver sha256", sha(os.path.abspath(__file__)))
    env = {k: v for k, v in S.child_env("x", 0, 0, "x", "x").items() if not k.startswith("TRELLIS_")}
    say("env keys:", " ".join(sorted(env)))
    rep = f"{BASE}/cert_report_v2.out"
    rc = run(["Scripts/ad4_card.py", "cert_report_v2"], rep, env)
    if rc is None: return 76
    lines = open(rep, encoding="utf-8", errors="replace").read().split("\n")
    has_r6 = any(l.startswith("  R6 (N4") for l in lines)
    has_c1 = any(l.startswith("  null ของ main = c1full") for l in lines)
    say(f"aux gate: report_rc={rc} R6_line={has_r6} null_c1full_line={has_c1}")
    if not (rc == 0 and has_r6 and has_c1): say("aux not run"); return 0 if rc == 0 else 1
    arc = run([f"{REPO}/Scripts/ad4_report_aux.py", REPO], f"{BASE}/aux.out", env)
    if arc is None: return 76
    return 0


if __name__ == "__main__":
    rc = main(); say(f"exit {rc}"); sys.exit(rc)
