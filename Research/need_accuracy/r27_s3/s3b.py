"""s3b - paper bounds, formulas only, no prices.
R = true correlation per 5-minute decision with the best possible prediction from the features, K = effective number of free parameters, N = independent 5-minute rows (69552 a year), G = information gain of the label over the plain non-overlapping label.
fixed rule:   rho^2 = 1/(1 + K/(N G R^2))        learned r = R x rho
moving rule:  rho^2 = 1 - (sqrt(1+2x)-1)/x,  x = R^2 n G h/(K ln2)  (weights AR with half life h years, n rows a year; steady state of the Kalman filter)
content:      N R^2 / 2 nats = how many distinct rules (e to that power) the record can tell apart, one test"""
import math, sys, numpy as np
sys.stdout.reconfigure(encoding="utf-8"); n = 1380 * 252 / 5; Y = 9
fixed = lambda R, K, N: (1 / (1 + K / (N * R * R))) ** .5
def moving(R, K, h): x = R * R * n * h / (K * math.log(2)); return max(0, 1 - (math.sqrt(1 + 2 * x) - 1) / x) ** .5
print("rows in 9 years", round(n * Y)); print("content of 9 years in nats (bits):", " · ".join(f"R {r}: {n * Y * r * r / 2:.0f} ({n * Y * r * r / 2 / math.log(2):.0f})" for r in (.005, .01, .02, .03, .06, .1)))
print("\nlearned r out of R, 9 years, G = 1 | G = 3")
for R in (.01, .02, .03, .061, .083, .109):
    print(f"R {R:.3f}: " + " · ".join(f"K {K}: {R * fixed(R, K, n * Y):.4f} | {R * fixed(R, K, 3 * n * Y):.4f}" for K in (30, 300, 3000, 30000)))
print("\nlearned r when weights move (steady state), half life 0.25 | 1 | 5 years")
for R in (.02, .03, .061, .083, .109): print(f"R {R:.3f}: " + " · ".join(f"K {K}: " + " | ".join(f"{R * moving(R, K, h):.4f}" for h in (.25, 1, 5)) for K in (30, 300, 3000)))
print("\ntrue R needed so that the learned r reaches the 5-minute need of r26_rank5 (0.061 best case, 0.083 middle, 0.109 low spread)")
for need in (.061, .0835, .109):
    f = lambda K, N: math.sqrt((need ** 2 + math.sqrt(need ** 4 + 4 * need ** 2 * K / N)) / 2); print(f"need {need}: " + " · ".join(f"K {K}: G1 {f(K, n * Y):.3f} G3 {f(K, 3 * n * Y):.3f}" for K in (30, 300, 3000, 30000)))
# self check of the moving formula against a direct filter
g = np.random.default_rng(1); K, R, h = 300, .06, 1.; V = R * R / K; lam = math.log(2) / (h * n); P = V
for _ in range(int(20 * n)): P = P * (1 - 2 * lam) + 2 * lam * V; P = P / (1 + P)
print(f"\ncheck moving: filter {math.sqrt(1 - P / V):.4f} formula {moving(R, K, h):.4f}")
z = g.standard_t(4, 10 ** 6) / 2 ** .5; print(f"check t4 information: theory {20 / 14:.4f}, simulated {np.mean((5 * z / (2 + z * z)) ** 2):.4f}")
