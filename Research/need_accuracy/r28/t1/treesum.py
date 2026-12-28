import sys,glob,collections,math
import numpy as np
from statistics import NormalDist
sys.stdout.reconfigure(encoding='utf-8'); D=collections.defaultdict(list); X=collections.defaultdict(list)
for f in sys.argv[1:]:
    for l in open(f):
        p=l.strip().split(','); k=(p[2],float(p[3]),p[4]); D[k].append((int(p[0]),float(p[8]),float(p[10]),float(p[5]),float(p[6]),int(p[7]),int(p[9]),int(p[11])))
UP=(.060,.068); GM=(.026,-.012); N=NormalDist()
def cl(v,s):
    u=sorted(set(s)); m=np.array([np.mean([a for a,b in zip(v,s) if b==q]) for q in u]); return m.mean(), m.std(ddof=1)/len(m)**.5
for k in sorted(D,key=lambda k:(k[0]!='none',k)):
    r=np.array(D[k]); o=[]
    for i,(u,g) in enumerate(zip(UP,GM)):
        v=r[:,1+i]; m,se=cl(v,r[:,0]); sd=v.std(ddof=1); o.append(f"{'5%' if i==0 else '1%'} mean {m:+.4f} ±{se:.4f} sd {sd:.4f} min {v.min():+.3f} max {v.max():+.3f} | above gold upper {int((v>u).sum())}/{len(v)} (normal fit {1-N.cdf((u-m)/sd):.0%}) | at or below gold measured {int((v<=g).sum())}/{len(v)}")
    print(f"{k[0]} G {k[1]} {k[2]} paths {len(set(r[:,0]))} worlds {len(r)} overlap trades/9y {r[:,5].mean():.0f} outside quiet {-r[:,3].mean():+.3f} late {-r[:,4].mean():+.3f} (+ follow)\n   "+'\n   '.join(o))
