# light arithmetic on saved results: selectivity law, year law. All SE treat pairs as independent unless said.
import sys; sys.stdout.reconfigure(encoding='utf-8'); sys.path.insert(0,sys.argv[1])
from parse import load; import numpy as np, re, math
from statistics import NormalDist
ND=NormalDist()
def m(p): return ND.pdf(ND.inv_cdf(1-p/2))/(p/2)
R=load('Research/need_accuracy'); D={(x['f'],x['name']):x for x in R}
print('mean |z| in the top p:',{p:round(m(p),2) for p in (1,.2,.05,.02,.01,.001,.0001)})
def pair(f,a,b,pa,pb,lab):
    x,y=D[f,a],D[f,b]; Ra,Rb=x['g']/m(pa),y['g']/m(pb); sa,sb=x['se']/m(pa),y['se']/m(pb); return x,y,Ra,sa,Rb,sb
rows=[]
for f in ('in2','ma1'):
    for (ff,n) in D:
        if ff==f and n.endswith('แรงสุด 5%'):
            x,y,Ra,sa,Rb,sb=pair(f,n,n[:-2]+'1%',.05,.01,n); rows.append((f,n,Ra,sa,Rb,sb,x['g'],y['g'],x['se'],y['se'])); print(f'{f} {n}: implied R 5% {Ra:+.4f}±{sa:.4f} 1% {Rb:+.4f}±{sb:.4f}')
a=np.array([r[2:] for r in rows]); wa,wb=1/a[:,1]**2,1/a[:,3]**2
print(f'pooled implied R: 5% {np.sum(wa*a[:,0])/wa.sum():.4f}±{wa.sum()**-.5:.4f} (se optimistic, cells overlap) 1% {np.sum(wb*a[:,2])/wb.sum():.4f}±{wb.sum()**-.5:.4f}')
g5,g1=(a[:,4]/a[:,6]**2).sum()/(1/a[:,6]**2).sum(),(a[:,5]/a[:,7]**2).sum()/(1/a[:,7]**2).sum(); print('pooled g 5%',g5.round(4),'1%',g1.round(4),'ratio',(g1/g5).round(2),'normal law ratio',round(m(.01)/m(.05),2))
# IN-2 only
i=[k for k,r in enumerate(rows) if r[0]=='in2']; b=a[i]
for nm,ii in (('IN-2 all',i),('IN-2 hold15',[k for k in i if 'ถือ 15' in rows[k][1]]),('all but best cell pair',list(range(1,len(rows))))):
    b=a[ii]; s5=(1/b[:,6]**2).sum()**-.5; s1=(1/b[:,7]**2).sum()**-.5; h5=(b[:,4]/b[:,6]**2).sum()*s5**2; h1=(b[:,5]/b[:,7]**2).sum()*s1**2; print(f'{nm}: g5 {h5:.4f}±{s5:.4f} g1 {h1:.4f}±{s1:.4f} | R from both {((h5*m(.05)/s5**2+h1*m(.01)/s1**2)/(m(.05)**2/s5**2+m(.01)**2/s1**2)):.4f}')
print('MA-1 condition cells: signed 2% vs 20% (sign taken from the 20% cell, so 20% value is biased up and 2% is not)')
for h in (15,60):
    num=den=0; q=[]
    for (f,n),x in D.items():
        if f=='ma1' and 'มาก 20%' in n and x['hold']==h: y=D[f,n.replace('มาก 20%','มาก 2%')]; sg=np.sign(x['g']); q.append((abs(x['g']),x['se'],sg*y['g'],y['se']))
    q=np.array(q); w=1/q[:,3]**2; print(f' hold {h}: |g| 20% {np.average(q[:,0],weights=1/q[:,1]**2):.4f} · 2% same sign {np.average(q[:,2],weights=w):+.4f} ± {w.sum()**-.5:.4f} (n {len(q)})')
# years: g by year for tree 5% hold15 vs others
print('years, weighted by trades, 12 IN-2 cells')
Y={}
for l in open('Research/need_accuracy/in2_test.out',encoding='utf-8'):
    if 'รายปี g' in l:
        for y,gg,n in re.findall(r'(20\d\d):([+-][\d.]+)\((\d+)\)',l): Y.setdefault((y,l.split(' · ')[0].split(' แรงสุด')[1]),[]).append((float(gg),int(n)))
for p in (' 5%',' 1%'): print(p,{y:(round(sum(a*b for a,b in v)/sum(b for a,b in v),3),round(sum(b for a,b in v)**-.5,3)) for (y,q),v in Y.items() if q==p})
for need,c in ((.175,.39),(.148,.28)):
    for r in (.0192,.0267): print(f'line {need} (cost {c}) with R {r}: mean |z| needed {need/r:.1f} ->', 'top share',next((f'{10**-k:.0e}' for k in np.arange(1,40,.5) if m(10**-k)>=need/r),'below 1e-40'))
