# -*- coding: utf-8 -*-
"""mk_a3.py seed|smoke : build shard_00/run_a3, or two smoke run dirs under shard_90 and shard_91 (all manifest files, sha checked). Source = clone (git) + M1 data of run_d54e50e. Refuses if the target exists."""
import hashlib, json, os, shutil, sys
R = "/home/dev-ai/trellis-test"; C = f"{R}/probe_a3/clone"; D = f"{R}/run_d54e50e/repo"; M = f"{R}/probe_a3/manifest_a3.json"
def build(t):
    if os.path.exists(t): print("STOP target exists", t); sys.exit(2)
    m = json.load(open(M, encoding="utf-8"))["files"]; bad = []
    for rel, h in m.items():
        d = f"{t}/repo/{rel}"; os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copyfile(f"{D if rel.startswith('D:/') else C}/{rel}", d)
        if hashlib.sha256(open(d, "rb").read()).hexdigest() != h: bad.append(rel)
    shutil.copyfile(M, f"{t}/manifest.json"); n = sum(len(f) for _, _, f in os.walk(f"{t}/repo")); print(t, "files", len(m), "on disk", n, "mismatch", bad)
    if bad or n != len(m): sys.exit(1)
if sys.argv[1] == "seed": build(f"{R}/shard_00/run_a3")
elif sys.argv[1] == "smoke": [build(f"{R}/shard_{i}/run_smoke_a3") for i in (90, 91)]
