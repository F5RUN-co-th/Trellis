# -*- coding: utf-8 -*-
"""Rec-4 (card AD-4 :91/:114): repeat 3 pinned draws in a copy of the repo outside the run dir, compare whole-file sha256.
Registered: Progress Log 2026-12-22. r2 = reuse existing copy (first attempt stopped at resource gate, no draw run). Never prints p/obs or log content. Reads run_d54e50e only."""
import hashlib, json, os, re, shutil, subprocess, sys, time
ROOT = "/home/dev-ai/trellis-test"
SRC = f"{ROOT}/run_d54e50e/repo"
PROBE = f"{ROOT}/probe_rec4_d54e50e"
DST = f"{PROBE}/repo"
PY = f"{ROOT}/python/bin/python3.11"
OUT = "Scripts/ad4_cert_out_v2"
DRAWS = [("h0cal", ["c1full", "h0cal", "0", "1"], "h0cal_0_1.csv"),
         ("flip_c0", ["c1full", "flip", "0", "0", "1"], "flip_c0_0_1.csv"),
         ("stable", ["c1full", "stable", "0", "1"], "stable_0_1.csv")]
sys.path.insert(0, f"{SRC}/Scripts")
import host19_state as S


def say(*a): print(time.strftime("%H:%M:%S", time.gmtime()), *a, flush=True)
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    # r2: reuse the copy made at 03:20:15 (manifest 34/34) · re-verify below · c1full must still be absent
    if not os.path.isdir(DST): say("STOP copy missing"); return 2
    if os.path.exists(os.path.join(DST, OUT, "c1full")): say("STOP c1full already present in copy"); return 2
    man = json.load(open(f"{ROOT}/run_d54e50e/manifest.json", encoding="utf-8"))["files"]
    bad = [f for f, h in man.items() if sha(os.path.join(DST, f)) != h]
    say(f"copy: manifest files {len(man)} mismatched {len(bad)} c1full_absent={not os.path.exists(os.path.join(DST, OUT, 'c1full'))}")
    if bad: say("STOP copy differs from manifest:", *bad); return 2
    env = {k: v for k, v in S.child_env("x", 0, 0, "x", "x").items() if not k.startswith("TRELLIS_")}
    say("env keys:", " ".join(sorted(env)))
    ok = 0
    for name, args, fn in DRAWS:
        avail, load1 = S.mem_load()
        say(f"{name}: MemAvailable_MB={avail} load1={load1}")
        if not (avail >= 8192 and load1 < 14): say("STOP resources below the runner gate"); return 76
        log = f"{PROBE}/cert_v2.rec4r2_{name}.log"
        t0 = time.time()
        with open(log, "x") as f:
            rc = subprocess.run(["/usr/bin/nice", "-n", "19", "/usr/bin/time", "-v", PY, "-u", "-I", "-B", "Scripts/ad4_card.py", "cert_v2"] + args,
                                cwd=DST, env=env, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT).returncode
        dt = time.time() - t0
        if rc != 0:
            m = re.findall(r"^([A-Za-z_][\w.]*(?:Error|Exception|Exit|Interrupt))\b", open(log, encoding="utf-8", errors="replace").read(), re.M)
            say(f"STOP {name}: rc={rc} exception={m[-1] if m else 'none found'} {dt:.0f}s"); return 1
        a, b = os.path.join(SRC, OUT, "c1full", fn), os.path.join(DST, OUT, "c1full", fn)
        ha, hb = sha(a), sha(b)
        say(f"{name}: rc=0 {dt:.0f}s sha256 original={ha} repeat={hb} -> {'MATCH' if ha == hb else 'DIFFERENT'}")
        if ha != hb:
            la, lb = (open(p, encoding="utf-8").read().split("\n") for p in (a, b))
            ja, jb = json.loads(la[0][2:]), json.loads(lb[0][2:])
            say("header fields that differ:", *[k for k in sorted(set(ja) | set(jb)) if ja.get(k) != jb.get(k)], "| schema equal:", la[1] == lb[1], "| rows equal:", la[2:] == lb[2:])
        else: ok += 1
        if dt > 600: say("STOP draw took longer than 10 minutes"); return 3
    say(f"Rec-4: {ok}/{len(DRAWS)} MATCH -> {'PASS' if ok == len(DRAWS) else 'FAIL'}")
    return 0 if ok == len(DRAWS) else 1


if __name__ == "__main__":
    rc = main(); say(f"exit {rc}"); sys.exit(rc)
