"""break the waiting-order rule of blind.py on purpose, one fault at a time, and name the checks that notice"""
import os, shutil, subprocess, sys
src = open("blind.py", encoding="utf8").read()
MUT = {"nothing broken": ("", ""),
       "waiting order cancelled after 5 minutes": ('if kind != "limit" or OPT["limitwait"]:', "if True:"),
       "no kind cancelled after 5 minutes": ('if kind != "limit" or OPT["limitwait"]:', "if False:"),
       "order alive one minute longer": ("last = sig + 13", "last = sig + 14"),
       "order dies one minute earlier": ("last = sig + 13", "last = sig + 12"),
       "end counted from the late minute": ("last = sig + 13", "last = now + 13"),
       "price from the bars before the late minute": ("es = np.searchsorted(t, sig) ", "es = np.searchsorted(t, now) "),
       "late minute ignored": ("e0 = np.searchsorted(t, now)", 'e0 = np.searchsorted(t, sig if kind == "limit" else now)')}
os.makedirs("mut", exist_ok=True)
for f in ("test_blind.py", "slip.csv"): shutil.copy(f, "mut")
for name, (a, b) in MUT.items():
    assert not a or src.count(a) == 1, name
    open("mut/blind.py", "w", encoding="utf8").write(src.replace(a, b) if a else src)
    r = subprocess.run([sys.executable, "-B", "test_blind.py"], cwd="mut", capture_output=True, text=True, encoding="utf8", env=dict(os.environ, PYTHONIOENCODING="utf8"))
    bad = [l[5:60] for l in r.stdout.splitlines() if l.startswith(("FAIL", "DIFF"))]
    print(f"{name}: exit {r.returncode},", len(bad), "lines", bad[:3], r.stderr[-200:], flush=True)
shutil.rmtree("mut")
