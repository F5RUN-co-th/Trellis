"""s3k - does the learning curve follow rho^2/(1-rho^2) proportional to years? rho = corr / corr of the noise-free fit on ten years. usage: s3k.py FILES"""
import sys, math
sys.stdout.reconfigure(encoding="utf-8"); C = {}
for f in sys.argv[1:]:
    for x in open(f, encoding="utf-8"):
        if x.startswith("CURVE|"): _, w, s, n, y, c = x.strip().split("|"); C[s, n, float(y)] = float(c)
Y = (1.25, 2.5, 5., 10.)
for s in sorted({k[0] for k in C}):
    top = C[s, "O5", 10.]; odds = {n: [((C[s, n, y] / top) ** 2) / (1 - (C[s, n, y] / top) ** 2) for y in Y] for n in ("L5", "D5")}
    for n, o in odds.items(): print(f"seed {s} {n}: corr " + " ".join(f"{C[s, n, y]:.3f}" for y in Y) + " · share of ceiling " + " ".join(f"{C[s, n, y] / top:.2f}" for y in Y) + " · odds " + " ".join(f"{a:.2f}" for a in o) + f" · slope of log odds on log years {math.log(o[-1] / o[0]) / math.log(8):.2f} (theory 1)")
    print(f"seed {s}: D5 is worth this many times the data of L5: " + " ".join(f"{a / b:.2f}" for a, b in zip(odds["D5"], odds["L5"])) + f" · ceiling {top:.3f}")
