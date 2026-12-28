"""c_s3 - Claude's own recount of the S3 confirmation from raw USE lines, and the gold line at two costs. Does not import s3e.
usage: c_s3.py FILES"""
import sys, math, statistics as st
T = 2.0687; D = {}
for f in sys.argv[1:]:
    for l in open(f, encoding="utf-8"):
        q = l.strip().split("|")
        if q[0] == "USE": D[(q[3], q[4], q[5], q[6], int(q[2]))] = [float(x) for x in q[7:]]
S = sorted({k[4] for k in D}); print("seeds", len(S), "rows", len(D))
ci = lambda x: (st.mean(x), T * st.stdev(x) / len(x) ** .5)
get = lambda m, step, w, stop, i: [D[(m, step, w, stop, s)][i] for s in S]
usd = lambda m, step, c=.39: [D[(m, step, "700", "1", s)][0] * (D[(m, step, "700", "1", s)][3] - c) for s in S]
a, b = usd("L5", "1"), usd("L5", "5")
print("a paired", "%.1f +- %.1f" % ci([x - y for x, y in zip(a, b)])); r = ci([100 * x for x in get("L5", "1", "700", "1", 7)]); print("b ruin %.2f +- %.2f upper %.2f" % (*r, sum(r))); print("c money %.1f +- %.1f" % ci(a))
for m in ("L5", "D5"):
    w = get(m, "1", "700", "1", 6); v = get(m, "1", "700", "1", 7); print(m, "worst trade", min(w), "seeds with a trade below -$35:", sum(x < -35 for x in w), "below -$50:", sum(x < -50 for x in w), "seeds with ruin above 2%:", sum(x > .02 for x in v))
g = lambda m, step: st.mean(D[(m, step, "700", "1", s)][3] / D[(m, step, "700", "1", s)][2] ** .5 for s in S)
up = g("L5", "1") / g("L5", "5"); print("gain in strength every 1 / every 5: %.3f" % up)
for c in (.39, .28):
    for sd in (2.9, 3.3):
        print(f"cost {c} spread per trade {sd}: survival line {(c + .01956 * sd ** 2) / sd:.3f} | with $132.5 a year at 700 trades {max(c + .01956 * sd ** 2, 132.5 / 700 + c) / sd:.3f}")
for nm, q in (("gold short label, all years", (.133, .059, .185)), ("gold hold 5, without 2020", (.090, .011, .158))): print(nm, "x gain:", " ".join(f"{x * up:.3f}" for x in q))
