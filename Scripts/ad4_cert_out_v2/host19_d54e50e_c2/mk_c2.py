# -*- coding: utf-8 -*-
"""Build run_d54e50e_c2 from run_d54e50e: copy only the manifest files, verify every sha256. Refuses if the target exists."""
import hashlib, json, os, shutil, sys
R = "/home/dev-ai/trellis-test"; A, B = f"{R}/run_d54e50e", f"{R}/run_d54e50e_c2"
if os.path.exists(B): print("STOP target exists"); sys.exit(2)
MAN = "144cb0491de3b514453a15024365dcee7a7c68fb75d317330f88b50db21ae2df"   # host19_d54e50e_a1/SHA256SUMS
if hashlib.sha256(open(f"{A}/manifest.json", "rb").read()).hexdigest() != MAN: print("STOP manifest sha"); sys.exit(2)
m = json.load(open(f"{A}/manifest.json", encoding="utf-8")); bad = []
for rel, h in m["files"].items():
    d = f"{B}/repo/{rel}"; os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copyfile(f"{A}/repo/{rel}", d)
    if hashlib.sha256(open(d, "rb").read()).hexdigest() != h: bad.append(rel)
shutil.copyfile(f"{A}/manifest.json", f"{B}/manifest.json"); n = sum(len(f) for _, _, f in os.walk(f"{B}/repo"))
print("files", len(m["files"]), "on disk", n, "mismatch", bad, "manifest", hashlib.sha256(open(f"{B}/manifest.json", "rb").read()).hexdigest()); sys.exit(1 if bad or n != len(m["files"]) else 0)
