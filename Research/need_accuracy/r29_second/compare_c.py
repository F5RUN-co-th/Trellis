"""blind.py with the switch for system C off = the version before; switched on, everything else stays the same
the small made-up market of main_check.py"""
import os, sys, pickle, subprocess, shutil, numpy as np
sys.argv = ["x", "mutants"]
exec(open("test_blind_s.py", encoding="utf8").read().split("\nif not QUIET:\n    bad, cnt")[0])
M, C, W, H = world(np.random.default_rng(8))
for c in C: c.update(first=2015, learn=c["id"] < 2, report=False, hold=45, id="c%d" % c["id"])
pickle.dump(dict(t=M.t, P=np.array([M.O, M.H, M.L, M.C]), sp=np.random.default_rng(1).uniform(.2, .4, M.n), hours=M.hours, news=[np.zeros(0, int)] * 3, C=C,
                 count=dict(I=1, O=1), rnd=np.c_[W[:, 0], np.zeros(12)]), open("c_in.pkl", "wb"))
def go(prog, alt=""):
    r = subprocess.run([sys.executable, "-B", prog, "c_in.pkl", "c_out.pkl"], env=dict(os.environ, ALT=alt, PYTHONIOENCODING="utf8", SLIP="slip.csv"), capture_output=True)
    assert r.returncode == 0, r.stderr.decode()
    return pickle.load(open("c_out.pkl", "rb"))
old, new, on = go("before_judge/blind.py"), go("blind.py"), go("blind.py", "sysc=1")
same = repr(old) == repr(new); c = {k: v for k, v in on["system"].items() if k[1] == "C"}; on["system"] = {k: v for k, v in on["system"].items() if k[1] != "C"}
print("off = before:", same, "| on, the rest the same:", repr(on) == repr(old), "| trades of C", [len(v) for v in c.values()], "of B", [len(v) for k, v in old["system"].items() if k[1] == "B"])
os.remove("c_in.pkl"); os.remove("c_out.pkl"); sys.exit(int(not same or repr(on) != repr(old) or len(c) != 2))
