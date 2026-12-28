#!/usr/bin/env python3
"""c_v.py - lines and strengths quoted for the volatility-fund question (M14). Plain arithmetic, no prices."""
import math
def line(s, n, c): return (max(c+.01956*s*s, 132.5/n+c)+1.645*s/math.sqrt(8*n))/s
print("proxy strength from t and trades: up day", round(1.36/59**.5, 3), "down day", round(.73/74**.5, 3), "trades a year", round(133/11.25, 1))
for h, k in (("4h", 16), ("8h", 32), ("23h", 92), ("5d", 460)):
    s = 2.9*k**.5; print(h, f"s {s:.1f}", " ".join(f"n{n}: {line(s, n, .39):.2f}/{line(s, n, .28):.2f}" for n in (12, 25, 50)))
for n in (12, 25, 50):
    for c in (.39, .28): v = min((line(s/10, n, c), s/10) for s in range(10, 1500)); print(f"lowest line n {n} cost {c}: {v[0]:.3f} at s {v[1]:.1f}")
