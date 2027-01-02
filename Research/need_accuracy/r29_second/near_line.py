"""How often a formula with no profit, a near target and a far stop (wins 1 in two of three days, loses 2 in one) is called a profit, against the chance that was set, at the critical value of GA-1 and at 1.15 times it (the label "close to the line" of r29_before_open.md item 12).
Exact binomial sum, one trade a day, days independent. No gold, no simulated price. usage: near_line.py"""
import numpy as np
from scipy import stats
A = .02 / (5442 + 2867) / 2                                                     # one side: SHARE of pool I over its number of tests (run29.SHARE, run29.PRIOR)


def times(n, wider):
    k = np.arange(n + 1); mean = (k - 2 * (n - k)) / n; sd = np.sqrt(np.maximum((k + 4 * (n - k)) / n - mean ** 2, 0) * n / (n - 1))
    with np.errstate(divide="ignore"): t = np.where(sd > 0, mean / np.where(sd > 0, sd, 1) * np.sqrt(n), np.sign(mean) * np.inf)
    return stats.binom.pmf(k, n, 2 / 3)[t > stats.t.isf(A, n - 1) * wider].sum() / A


print("days | times the chance that was set | after x 1.15")
for n in (30, 50, 100, 150, 200, 300, 500, 1000): print(f"{n} | {times(n, 1):.2f} | {times(n, 1.15):.2f}")
