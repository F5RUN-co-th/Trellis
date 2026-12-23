"""after the seal: cert_report_v2 on two copies of the frozen clone, (i) c1full only, (ii) all chunks of readout 2. Expect the same output bytes as the two archived readouts."""
import difflib, hashlib, os, shutil, subprocess, sys, time
R = "/home/dev-ai/trellis-test"; B = f"{R}/probe_frz"; C = f"{B}/clone"; V2 = "Scripts/ad4_cert_out_v2"; PY = f"{R}/python/bin/python3.11"
sys.path.insert(0, f"{C}/Scripts"); import host19_state as S
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest(); ENV = {k: v for k, v in S.child_env("x", 0, 0, "x", "x").items() if not k.startswith("TRELLIS_")}
print("clone", subprocess.run(["git", "-C", C, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()); fail = 0
for name, base in (("i", f"{R}/report_d54e50e"), ("ii", f"{R}/report2_d54e50e")):
    d = f"{B}/rep_{name}"; os.makedirs(d)
    shutil.copytree(f"{C}/Scripts", f"{d}/Scripts", ignore=shutil.ignore_patterns("ad4_cert_out_v2"))
    for x in ("Plan", "Research"): shutil.copytree(f"{C}/{x}", f"{d}/{x}")
    os.symlink(f"{R}/run_7fe74e6/repo/D:", f"{d}/D:"); shutil.copytree(f"{base}/repo/{V2}", f"{d}/{V2}"); t0 = time.time(); o = f"{B}/rep_{name}.out"
    with open(o, "x") as f: rc = subprocess.run(["/usr/bin/nice", "-n", "19", PY, "-u", "-I", "-B", "Scripts/ad4_card.py", "cert_report_v2"], cwd=d, env=ENV, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT).returncode
    a, b = (open(p, encoding="utf-8", errors="replace").read().split("\n") for p in (f"{base}/cert_report_v2.out", o)); same = sha(o) == sha(f"{base}/cert_report_v2.out"); fail += not (same and rc == 0)
    print(name, f"rc={rc} {time.time()-t0:.0f}s same={same}", sha(o), "archived", sha(f"{base}/cert_report_v2.out"), flush=True)
    if not same: print("\n".join(x[:400] for x in list(difflib.unified_diff(a, b, lineterm="", n=0))[:12]))
print("end fail", fail)
