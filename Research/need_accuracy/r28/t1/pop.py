"""population analysis. All null draws: random sign per day on synthetic-world day sums (same dependence as the published test)."""
import numpy as np, sys, glob
sys.stdout.reconfigure(encoding='utf-8')
from parse import load
from scipy.optimize import minimize
from scipy.stats import norm
rng=np.random.default_rng(1)
R=load('.'); F=sorted(glob.glob('w_null_*.npz')); WW=[np.load(f) for f in F]; print('worlds',len(F))
real={x['name']:x for x in R if x['name'].startswith('ค') and x['f']!='in2'}
com=set(real)
for w in WW: com&=set(w['names'].tolist())
names=[n for n in real if n in com]; M=len(names); X=[real[n] for n in names]
g=np.array([x['g'] for x in X]); se=np.array([x['se'] for x in X]); t=g/se; hold=np.array([x['hold'] for x in X]); tf=np.array([x['tf'] or 0 for x in X]); N=np.array([x['N'] for x in X]); f1=np.array([x['f']=='in1' for x in X])
print('cells used',M,'IN-1',f1.sum(),'MA-1',(~f1).sum())
Us=[];Hs=[]
for w in WW:
    ix={n:i for i,n in enumerate(w['names'].tolist())}; j=[ix[n] for n in names]; Us.append(w['U'][j].T); Hs.append(w['H'][j])
def draws(U,n): return (rng.integers(0,2,(n,len(U)))*2.-1).astype(np.float32)@U
ND=400; Z=np.concatenate([draws(U,ND) for U in Us]); wid=np.repeat(np.arange(len(Us)),ND)
C=sum(U.T@U for U in Us)/len(Us); I=np.flatnonzero(f1)
np.savez('pack.npz',names=np.array(names),g=g,se=se,t=t,hold=hold,tf=tf,N=N,f1=f1,C=C,H=np.array(Hs),Z=Z,wid=wid)
C1=C[np.ix_(I,I)]; print(f'IN-1 mean corr {((C1.sum()-len(I))/len(I)/(len(I)-1)):+.3f} mean corr^2 {((C1**2).sum()-len(I))/len(I)/(len(I)-1):.4f} effective number for a variance = {len(I)**2/(C1**2).sum():.1f} of {len(I)}')
ev=np.linalg.eigvalsh(C1)[::-1]; print('eigenvalue share top 1,2,3,5,10,20,50:',(np.cumsum(ev)/ev.sum())[[0,1,2,4,9,19,49]].round(3))
def stat(T): a=np.abs(T); return np.stack([T.mean(-1),np.sqrt((T**2).mean(-1)),(a>2).mean(-1),(a>3).mean(-1),a.max(-1)],-1)
def show(nm,j):
    o=stat(t[j]); z=stat(Z[:,j]); o[0]=abs(o[0]); z[:,0]=abs(z[:,0]); print(f'{nm:22s} n{len(j):5d} | '+' | '.join(f'{a} {v:.3f} null50 {np.median(z[:,k]):.3f} null95 {np.quantile(z[:,k],.95):.3f} p {(z[:,k]>=v).mean():.3f}' for k,(a,v) in enumerate(zip(('|mean t|','rms t','f>2','f>3','max'),o))))
show('IN-1 all',I); show('MA-1 96',np.flatnonzero(~f1))
for m in (5,15,60,240):
    for h in (60,120,300): show(f'M{m} h{h}',np.flatnonzero(f1&(tf==m)&(hold==h)))
for ty in ('พลิก','สถานะ','เหตุการณ์'): show(ty,np.array([i for i in I if ty in names[i]]))
# ---- empirical Bayes estimators
GR=np.linspace(-.3,.3,121)
def tau_mom(g,s): return np.mean(g*g-s*s)
def npmle(g,s,it=300):
    L=np.exp(-.5*((g[:,None]-GR)/s[:,None])**2)/s[:,None]; p=np.full(len(GR),1/len(GR))
    for _ in range(it): r=L*p; r/=r.sum(1,keepdims=True); p=r.mean(0)
    return p,(L*p)@GR/((L*p).sum(1))
def slab(g,s):
    f=lambda a:-np.log((1/(1+np.exp(-a[0])))*norm.pdf(g,0,s)+(1-1/(1+np.exp(-a[0])))*norm.pdf(g,0,np.sqrt(s*s+np.exp(2*a[1])))).sum()
    b=min((minimize(f,x0,method='Nelder-Mead') for x0 in ((0,-3.5),(2,-3),(-2,-4))),key=lambda r:r.fun); return 1/(1+np.exp(-b.x[0])),np.exp(b.x[1])
def eb(gg,s):
    m=tau_mom(gg,s); p,post=npmle(gg,s); a,b=slab(gg,s); cdf=np.cumsum(p); q=np.abs(GR); return [np.sign(m)*abs(m)**.5,np.sqrt((p*GR**2).sum()),np.abs(post).max(),p[q>=.0499].sum(),p[q>=.0999].sum(),1-a,b]
L=('tau moment(signed)','NPMLE rms','NPMLE max|post mean|','mass |g|>=.05','mass |g|>=.10','slab share','slab sd')
s=se[I]; obs=eb(g[I],s); zz=np.array([eb(Z[k,I]*s,s) for k in range(0,len(Z),len(Z)//120)]); print('\nEB as if independent; obs vs what pure noise with same overlap gives')
for k,l in enumerate(L): print(f'  {l:24s} real {obs[k]:+.4f} | noise q05 {np.quantile(zz[:,k],.05):+.4f} q50 {np.median(zz[:,k]):+.4f} q95 {np.quantile(zz[:,k],.95):+.4f} | p {(zz[:,k]>=obs[k]).mean():.3f}')
p,_=npmle(g[I],s); print('  NPMLE real mass:',[(round(float(a),3),round(float(b),3)) for a,b in zip(GR,p) if b>.01])
# planted, independent-per-cell truth: slab share pi, sd b
print('\nplanted truth (independent across cells) + overlapping noise: recovered signed tau moment and slab')
for pi,b in ((1,.01),(1,.02),(.1,.05),(.02,.15)):
    o=[]
    for k in range(40): th=rng.normal(0,b,len(I))*(rng.random(len(I))<pi); o.append(eb(th+Z[rng.integers(len(Z)),I]*s,s)+[np.sqrt((th**2).mean())])
    o=np.array(o); print(f'  pi {pi} sd {b}: true rms {o[:,-1].mean():.4f} | tau q10/50/90 {np.quantile(o[:,0],[.1,.5,.9]).round(4)} | slab share {np.quantile(o[:,5],[.1,.5,.9]).round(3)} sd {np.quantile(o[:,6],[.1,.5,.9]).round(4)}')
# upper limit for tau if truth independent of noise: simple addition of tau^2
v0=np.array([tau_mom(Z[k,I]*s,s) for k in range(len(Z))]); m=tau_mom(g[I],s); print(f'\ntau^2 real {m:+.6f}; noise-only sd {v0.std():.6f}; 90% interval for tau^2 [{m-np.quantile(v0,.95):+.6f},{m-np.quantile(v0,.05):+.6f}] -> tau upper {max(m-np.quantile(v0,.05),0)**.5:.4f}, lower {max(m-np.quantile(v0,.95),0)**.5:.4f}')
for hh in (60,120,300):
    J=I[hold[I]==hh]; ss=se[J]; v=((Z[:,J]*ss)**2-ss**2).mean(1); m=(g[J]**2-ss**2).mean(); print(f'  hold {hh}: tau^2 {m:+.6f} p {(v>=m).mean():.3f} 90% tau [{max(m-np.quantile(v,.95),0)**.5:.4f},{max(m-np.quantile(v,.05),0)**.5:.4f}]')
