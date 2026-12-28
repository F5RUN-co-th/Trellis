"""s2_coefsum <cal> <eval> <sim.out>: totals of s2_coef runs. cut-offs: 95% point in avg seeds 1-400; list keeps 3.623 (sim.out, 1000 worlds)"""
import sys, numpy as np
def rd(f):
    D={}
    for l in open(f):
        q=l.strip().split(";")
        if q[0]=="C": D.setdefault(tuple(q[1:4]),{}).setdefault(q[5],{})[int(q[4])]=[float(x) for x in q[6:]]
        elif q[0]=="X": D.setdefault(tuple(q[1:4]),{}).setdefault("X",{})[int(q[4])]=[float(x) for x in q[5:]]
        elif l.strip()!="DONE": sys.exit("bad line "+l)
    return D
c=next(iter(rd(sys.argv[1]).values())); cut={"list":3.623}
for k in ("coef tree","coef ridge"): v=np.array([x[0] for x in c[k].values()]); cut[k]=float(np.quantile(v,.95)); b=np.random.default_rng(1).choice(v,(2000,len(v))); print(k,"calibration",len(v),"cut",round(cut[k],3),"95% range",np.quantile(np.quantile(b,.95,1),[.025,.975]).round(2))
print("list, same calibration worlds, share above 3.623:",np.mean([x[0]>3.623 for x in c["list"].values()]))
old={}
for l in open(sys.argv[3]):
    if l.startswith("R|"): q=l.strip().split("|"); old[(q[1],float(q[2]),float(q[3]),int(q[4]))]=(float(q[-15]),float(q[-8]))
bad=tot=0; F={}; m=lambda x: f"{x.mean():.3f}±{1.96*x.std(ddof=1)/len(x)**.5:.3f}"
for w,d in rd(sys.argv[2]).items():
    S=sorted(d["plain"]); P=np.array([d["plain"][s] for s in S]); L={}; x=np.array([d["X"][s] for s in S]).mean(0); print(f"\n== {w} n {len(S)} | share on {x[0]:.3f} average r {x[1]:.4f} next-bar size in state {x[2]:.2f}"); T={"plain":P}
    for s in S:
        k=(w[0],float(w[1]),float(w[2]),s)
        if k in old: tot+=1; bad+=abs(old[k][0]-d["list"][s][0])>.001 or abs(old[k][1]-d["list"][s][1])>.02
    for k in ("list","coef tree","coef ridge"): a=np.array([d[k][s] for s in S]); f=a[:,0]>cut[k]; F.setdefault(k,{})[w[0],w[1],w[2]]=f; T[k]=np.where(f[:,None],a,P); T[k+" always"]=a; L[k]=f
    T["true b"]=np.array([d["true b"][s] for s in S])
    for k,a in T.items(): print(f"{k:18s} "+(f"found {L[k].mean():.3f} " if k in L else " "*12)+f"g {m(a[:,1])} | a bar late {m(a[:,2])} | net $ {m(a[:,3])} sd {a[:,4].mean():.2f} n/yr {a[:,5].mean():.0f} | above line {a[:,6].mean():.3f}")
    for k in ("coef tree","coef ridge"):
        for q in ("",) if w[0]=="null" else (""," always"): z=T[k+q][:,1]-T["list"][:,1]; e=z.std(ddof=1)/len(z)**.5; print(f"  {k+q} - list: {z.mean():+.4f} [{z.mean()-1.96*e:+.4f}, {z.mean()+1.96*e:+.4f}] ratio {T[k+q][:,1].mean()/T['list'][:,1].mean():.2f} smallest difference seen 80% {2.8*e:.4f}")
    if "free tree" in d: s=[i for i in S if i in d["free tree"]]; a=np.array([d["free tree"][i] for i in s]); ix=[S.index(i) for i in s]; print(f"free tree n {len(s)} g {m(a[:,1])} a bar late {m(a[:,2])} net $ {m(a[:,3])} above line {a[:,6].mean():.3f} | same seeds: "+" ".join(f"{k} {T[k][ix,1].mean():.3f}" for k in ("plain","list","coef tree always","coef ridge always")))
print("\nlist agrees with s2_sim on",tot-bad,"of",tot)
for k,v in F.items(): z=np.concatenate([f for w,f in v.items() if w[0] in ("null","avg","noise")]); print(k,"false finds, null+avg+noise",z.mean().round(4),"±",round(1.96*(z.mean()*(1-z.mean())/len(z))**.5,4),"n",len(z))
