# (b) Engineer P1 with other seeds; (g) gold 2012-2020: ratio top/second of the news-minute profile for 12 first Fridays, and for 12 second/third Fridays (no payroll number). size only, no direction, no FX
import sys,os; sys.path.insert(0,sys.argv[1])
import numpy as np, fl2_confirm as C
from datetime import date
src=open(sys.argv[2],encoding="utf-8").read(); a=src.index("def world("); b=src.index("def quiet("); V=C.V; exec(src[a:b])  # r4.py = ส่วนต้นของ fl2_round3.txt
n=1300
for k,q in ((1,0.),(1,.3),(1,.6)):
    t=[]
    for G,S,g in [world(n,25122700+r) for r in range(8)]:
        H=np.where(g.random(G.shape)<q,np.c_[G[:,:1],G[:,:-1]],G); t.append(st(H,tuple(early(s,k) for s in S)))
    print(f"P1 gold {k} min late, one-minute-old price prob {q}: t {np.round(t,2)} found {np.mean(np.array(t)<-1.645):.2f}",flush=True)
A={1:[],2:[],3:[]}
for y in range(2012,2021):
    g=C.gold([f"../probe_de2/m1/XAUUSD_M1_{y}.csv"],0,99999); B={1:[],2:[],3:[]}
    for G,k in zip(g["G"],g["day"]):
        d=date.fromordinal(719163+int(k)); w=(d.day-1)//7+1
        if d.weekday()!=4 or w>3: continue
        m=510+60*(7+(C.last(y,3)<=d<C.last(y,10))-(C.us(y)[0]<=d<C.us(y)[1])); x=np.abs(G[m-60:m+61]-G[m-61:m+60])
        if np.isfinite(x).sum()>=60 and np.nansum(x)>0: B[w].append(np.where(np.isfinite(x),x,0)/np.nanmean(x))
    for w in B: A[w].append(np.array(B[w]))
R=np.random.default_rng(25122701)
def row(P): o=np.argsort(-P); return int(o[0])-60,P[o[0]]/P[o[1]]
print("consecutive 12 first Fridays:",[(l,round(float(r),2)) for l,r in (row(np.concatenate(A[1])[i:i+12].mean(0)) for i in range(0,len(np.concatenate(A[1]))-11,12))])
T=(1.0,1.1,1.2,1.3,1.5,2.)
for w in (1,2,3):
    for k in (5,8,12):
        Z=[row(r[R.choice(len(r),k,True)].mean(0)) for r in A[w] for _ in range(300)]; L=np.array([z[0] for z in Z]); Q=np.array([z[1] for z in Z])
        print(f"Friday {w}, {k} days drawn within a year: clear at 0 / clear elsewhere by ratio "+" ".join(f"{h}:{((L==0)&(Q>=h)).mean():.3f}/{((L!=0)&(Q>=h)).mean():.3f}" for h in T),flush=True)
Z=[row(A[1][8][R.choice(12,12,True)].mean(0)) for _ in range(2000)]; L=np.array([z[0] for z in Z]); Q=np.array([z[1] for z in Z]); print("2020 only:"," ".join(f"{h}:{((L==0)&(Q>=h)).mean():.3f}/{((L!=0)&(Q>=h)).mean():.3f}" for h in T), "elsewhere at",np.unique(L[(L!=0)&(Q>=1.2)],return_counts=True))
