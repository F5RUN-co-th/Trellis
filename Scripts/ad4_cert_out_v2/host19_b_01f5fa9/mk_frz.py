"""build run_01f5fa9 from a fresh clone + M1 of run_7fe74e6, sha256 of every file against the manifest. Refuses if the target exists."""
import hashlib, json, os, shutil, subprocess, sys
R = "/home/dev-ai/trellis-test"; P = f"{R}/probe_frz"; C = f"{P}/clone"; D = f"{R}/run_7fe74e6/repo"; M = f"{P}/manifest_01f5fa9.json"; t = f"{R}/run_01f5fa9"
if os.path.exists(t): print("STOP target exists", t); sys.exit(2)
head = subprocess.run(["git", "-C", C, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(); print("HEAD", head)
if not head.startswith("01f5fa9"): sys.exit(3)
m = json.load(open(M, encoding="utf-8"))["files"]; bad = []
for rel, h in m.items():
    d = f"{t}/repo/{rel}"; os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copyfile(f"{D if rel.startswith('D:/') else C}/{rel}", d)
    if hashlib.sha256(open(d, "rb").read()).hexdigest() != h: bad.append(rel)
shutil.copyfile(M, f"{t}/manifest.json"); n = sum(len(f) for _, _, f in os.walk(f"{t}/repo")); print(t, "files", len(m), "on disk", n, "mismatch", bad)
sys.exit(1 if bad or n != len(m) else 0)
