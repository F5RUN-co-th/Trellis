"""need(n, sd) copied from s2_paper.py so that importing it prints nothing"""
import math
from statistics import NormalDist
cdf=NormalDist().cdf
def ruin(m,s,k,c=100.): return cdf((-c-m*k)/(s*k**.5))+math.exp(min(700,max(-700,-2*c*m/s**2)))*cdf((-c+m*k)/(s*k**.5))
def need(n,s,cost=.39):
    a,b=0.,5.
    for _ in range(60):
        q=(a+b)/2; m=q*s-cost
        ok=m>0 and ruin(m,s,5*n)<=.02 and m*n>=132.5
        a,b=(a,q) if ok else (q,b)
    return b
