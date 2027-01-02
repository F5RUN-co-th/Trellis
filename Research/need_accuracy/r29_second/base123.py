"""base123.py: base gold price of the rehearsal, as base122.py, without walking S and A0 a second time with the old slow code.
That check passed for the same walking code in st105 (S and A0 equal in every value); the gold run never does it either (ga1_open.compute: check only on made-up prices).
usage: base123.py run <5 data> <out> <seed> <effect>"""
import os, subprocess, sys
sys.path.insert(0, os.path.abspath("Scripts")); import ga1_open as G
whole = G.together; G.together = lambda d, check=False: whole(d, check=False)
if sys.argv[1] == "run":
    G.PRICES = G.PRICES[:1]; assert G.PRICES == (("ฐาน", 1.),); G.spawn = lambda k, *a: subprocess.run([sys.executable, "-B", os.path.abspath(__file__), *a], env=dict(os.environ, R29_PRICE=repr(G.BASE * k), PYTHONUTF8="1")).returncode; sys.exit(G.main(["fake", *sys.argv[2:10]]))
assert sys.argv[1] == "_one"; sys.exit(G.main(sys.argv[1:]))
