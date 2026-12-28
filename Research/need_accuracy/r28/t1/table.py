import sys; sys.stdout.reconfigure(encoding='utf-8'); sys.path.insert(0,sys.argv[1])
from parse import load; import numpy as np
P=.4132477; pick={.05:2.34,.01:2.89,.001:3.55}
def line(s,n,c): return (max(c+.01956*s*s,132.5/n+c)+1.645*s/(8*n)**.5)/s
def surv(s,c): return (c+.01956*s*s)/s
# holding time: debiased R, upper R (extra.out section G); swing bp = IN-2 linear/tree typical all-time swing (10.3,19.3,44.2); decisions per year from non-overlap in IN-2 counts
R={15:(.0144,.0182,10.3,{.05:9323/8,.01:1917/8}),60:(.0144,.0225,19.3,{.05:4850/8,.01:1130/8}),300:(.0153,.0377,44.2,{.05:1657/8,.01:437/8})}
for h,(r,u,bp,n) in R.items():
    s=bp*P
    for p in n: print(f'hold {h} swing ${s:.2f} top {p:.0%} n/yr {n[p]:.0f}: g central {r*pick[p]:.3f} upper {u*pick[p]:.3f} | survival line .39/.28 {surv(s,.39):.3f}/{surv(s,.28):.3f} | full need {line(s,n[p],.39):.3f}/{line(s,n[p],.28):.3f}')
print('R needed at the lowest survival line:',{p:(round(.175/k,4),round(.148/k,4)) for p,k in pick.items()})
print('R a new independent source must bring next to price 0.0144, top 1%:',round((.0606**2-.0144**2)**.5,4),round((.0512**2-.0144**2)**.5,4))
L=[x for x in load('Research/need_accuracy') if x['f']=='in1' and x['name'][0]=='ค']; N=np.array([x['N'] for x in L])
print('trades law: tau*sqrt(N)')
for a,b,t,lo,hi in ((227,3818,.000442**.5,.0121,.0257),(3818,9130,.000093**.5,.0030,.0120),(9130,21984,.000025**.5,0,.0075),(21984,50860,.000025**.5,0,.0062)):
    k=N[(N>=a)&(N<=b)]; m=np.exp(np.log(k).mean()); print(f'  N~{m:.0f} tau {t:.4f} [{lo},{hi}] tau*sqrt(N) {t*m**.5:.2f} [{lo*m**.5:.2f},{hi*m**.5:.2f}]')
for c in (.6,.8,1.1):
    print(f'  tau=c/sqrt(N9), c={c}:', ' '.join(f'{n}/yr tau {c/(9*n)**.5:.3f} need {min(line(s,n,.39) for s in np.arange(1,60,.25)):.2f}' for n in (3,10,30,100,300)))
q=[x for x in load('Research/need_accuracy') if x['f']=='ma1' and x['name'][2] in 'AB' and 'น้อย 20%' in x['name'] and '240' not in x['name']]
print('quiet fade cells: $ per trade',[(x['name'][2:]+'',round(-x['g']*x['sw']*P,3)) for x in q],'mean',{h:round(np.mean([-x['g']*x['sw']*P for x in q if x['hold']==h]),3) for h in (15,60)})
w=(.0144**2+.2*.0254**2)**.5; print('gated two-speed, R upper guess if quiet gate covers 20% of time and nothing is shared:',round(w,4),{p:round(w*k,3) for p,k in pick.items()})
