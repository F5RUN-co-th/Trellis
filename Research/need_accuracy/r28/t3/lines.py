"""arithmetic only: survival+profit line (common.md formula) and learnable part, no prices"""
import math
def need(s,n,c): return max(c+.01956*s*s, 132.5/n+c)+1.645*s/math.sqrt(8*n)
print("line in g at sigma $ and trades per year")
for s in (2.6,3.3,4.47,5.0):
    for n in (500,1160,250): print(f"sigma {s} n {n}: $0.39 {need(s,n,.39)/s:.3f}  $0.28 {need(s,n,.28)/s:.3f}")
# r -> g of the 5% / 1% strongest for a Gaussian signal
from statistics import NormalDist
N=NormalDist()
for top in (.05,.01):
    q=N.inv_cdf(1-top/2); m=2*N.pdf(q)/top
    print(f"top {top:.0%}: mean |z| {m:.2f}; r needed for g .175 {.175/m:.3f}; g at r .019 {.019*m:.3f}; r .0138 {.0138*m:.3f}; r .05 {.05*m:.3f}")
