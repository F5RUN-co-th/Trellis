# own recount from raw output (no import of the reviewed scripts)
import sys, math, numpy as np
from scipy.stats import norm
S=sys.argv[1]
def ruin(m,s,k,c=100.): return norm.cdf((-c-m*k)/(s*k**.5))+math.exp(max(-700,min(700,-2*c*m/s**2)))*norm.cdf((-c+m*k)/(s*k**.5))
def need(n,s,cost,floor):
    a,b=cost/s,5.
    for _ in range(45):
        q=(a+b)/2; m=q*s-cost
        if m>0 and ruin(m,s,5*n)<=.02 and m*n>=floor: b=q
        else: a=q
    return b
def share(rows,tag):   # rows: n, g, net, sd
    r=np.array(rows); o=[]
    for cost in (.39,.28):
        for fl in (132.5,0.): o.append(np.mean([g>=need(max(n,1),s,cost,fl) for n,g,_,s in r]))
    n=np.median(r[:,0]); sd=np.median(r[:,3]); sm=1/math.sqrt(3.5*n)
    print(f"{tag} worlds {len(r)} g {r[:,1].mean():.3f} spread between worlds {r[:,1].std(ddof=1):.3f} pure luck in 3.5 yr {sm:.3f} | line at median: full {need(n,sd,.39,132.5):.3f} survival only {need(n,sd,.39,0):.3f} | at .28: {need(n,sd,.28,132.5):.3f} {need(n,sd,.28,0):.3f} | above: .39 full {o[0]:.3f} surv {o[1]:.3f} | .28 full {o[2]:.3f} surv {o[3]:.3f}")
D={}
for l in open(S+"/sim.out"):
    if l.startswith("R|"):
        q=l.strip().split("|"); D.setdefault((q[1],q[2],q[3],int(q[4])<5000),[]).append([float(x) for x in q[-15:]])
c=[v for k,v in D.items() if k[0]=="avg" and k[3]]
C=np.quantile([x[0] for x in c[0]],.95); print("cut",round(C,3),"n",len(c[0]))
for k,v in D.items():
    if k[3]: continue
    a=np.array(v); ok=(a[:,0]>C)&(a[:,1]>1.645); print("\nSIM",k,len(a),"found",round((a[:,0]>C).mean(),3),"held",round(ok.mean(),3))
    if ok.sum()>9: share(a[ok][:,[6,7,8,9]]," held 1%"); share(a[ok][:,[10,11,12,13]]," held 2%")
def rd(f):
    E={}
    for l in open(f):
        q=l.strip().split(";")
        if q[0]=="C": E.setdefault(tuple(q[1:4]),{}).setdefault(q[5],{})[int(q[4])]=(q[6],[float(x) for x in q[7:]])
    return E
cal=list(rd(S+"/dense_cal.out").values())[0]; cut={k:np.quantile([x[1][0] for x in cal[k].values()],.95) for k in ("old","dense")}; print("\nDENSE cut",cut)
ff={"old":[],"dense":[]}
for w,d in rd(S+"/dense_eval.out").items():
    I=sorted(d["plain"]); print("\nDENSE",w,len(I)); T={}
    P=np.array([d["plain"][i][1] for i in I]); own=("|gold %s|<"%w[0])
    for k in ("old","dense"):
        a=np.array([d[k][i][1] for i in I]); f=a[:,0]>cut[k]; T[k]=np.where(f[:,None],a,P); e=np.mean([d[k][i][0].startswith(own) and h for i,h in zip(I,f)])
        if w[0] in ("null","avg","noise"): ff[k]+=list(f)
        print(k,"found",round(f.mean(),3),"exact window among all",round(e,3),"g1",round(T[k][:,2].mean(),4),"g2",round(T[k][:,7].mean(),4))
        share(T[k][:,[5,2,3,4]],"  1%"); share(T[k][:,[10,7,8,9]],"  2%")
    t=np.array([d["true"][i][1] for i in I]); share(t[:,[5,2,3,4]]," true 1%") if w[0]!="null" else 0
    z=T["dense"][:,2]-T["old"][:,2]; e=z.std(ddof=1)/len(z)**.5; print(" diff",round(z.mean(),4),round(z.mean()-1.96*e,4),round(z.mean()+1.96*e,4),"ratio to plain",round(T["dense"][:,2].mean()/P[:,2].mean(),2) if P[:,2].mean()>.005 else "")
for k in ff: x=np.array(ff[k]); print("false",k,len(x),round(x.mean(),4))
