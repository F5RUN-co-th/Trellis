"""linear-law fit: every rule's strength = H c, c = drift per minute (in sigma) per unit of standardised past return in a lag band. usage: kern.py"""
import numpy as np, glob, sys
sys.stdout.reconfigure(encoding='utf-8'); from parse import load
rng=np.random.default_rng(2); P=np.load('pack.npz'); names=P['names'].tolist(); g,se,t,hold,tf,f1,C,H,Z,wid=[P[k] for k in ('g','se','t','hold','tf','f1','C','H','Z','wid')]; I=np.flatnonzero(f1); J=np.flatnonzero(~f1)
ED=[0,5,15,30,60,120,240,480,1380,4140,13800]; lab=[f'{a}-{b}' for a,b in zip(ED[:-1],ED[1:])]+['const']; Hm=H.mean(0); print('sensitivity agreement across worlds (corr per band):',[round(float(np.corrcoef(H[0][:,k],H[1][:,k])[0,1]),2) for k in range(H.shape[2])])
def setup(idx,bands,ridge=.1):
    A=Hm[np.ix_(idx,bands)]/se[idx,None]; S=C[np.ix_(idx,idx)]*(1-ridge)+ridge*np.eye(len(idx)); W=np.linalg.solve(S,A); G=np.linalg.solve(A.T@W,W.T); return A,G,S
def report(nm,idx,bands,ridge=.1):
    A,G,S=setup(idx,bands,ridge); c=G@t[idx]; cz=Z[:,idx]@G.T; V=np.cov(cz.T).reshape(len(bands),-1); q=c@np.linalg.solve(V,c); qz=np.einsum('ij,jk,ik->i',cz,np.linalg.inv(V),cz); print(f'\n{nm} ridge {ridge}: chi2 {q:.1f} on {len(bands)} · p {(qz>=q).mean():.4f}')
    for k,b in enumerate(bands): print(f'  lag {lab[b]:>10s} min: c {c[k]:+.5f} ± {V[k,k]**.5:.5f} t {c[k]/V[k,k]**.5:+.2f}')
    r=t[idx]-A@c; rz=Z[:,idx]-cz@A.T; print(f'  rms t before {np.sqrt((t[idx]**2).mean()):.3f} (null {np.sqrt((Z[:,idx]**2).mean(1)).mean():.3f}) after {np.sqrt((r**2).mean()):.3f} | null after: median {np.median(np.sqrt((rz**2).mean(1))):.3f} q95 {np.quantile(np.sqrt((rz**2).mean(1)),.95):.3f} p {(np.sqrt((rz**2).mean(1))>=np.sqrt((r**2).mean())).mean():.4f} | max|resid| {abs(r).max():.2f} null q95 {np.quantile(abs(rz).max(1),.95):.2f}')
    return c,V,cz,A,G
al=list(range(11))
print('--- validation: planted law recovered through one world (world-specific sensitivity) + noise')
for c0 in (np.r_[[-.004,-.003,-.002,-.001],[0]*3,[.001,.001,.001],0.],np.zeros(11)):
    A,G,S=setup(I,al); V=np.cov((Z[:,I]@G.T).T); e=[]
    for r in range(300): w=rng.integers(H.shape[0]); e.append(G@(H[w][I]@c0/se[I]+Z[rng.integers(len(Z)),I]))
    e=np.array(e); print('  truth',c0.round(4)); print('  mean ',e.mean(0).round(4)); print('  cover 95%',(abs(e-c0)<1.96*np.sqrt(np.diag(V))).mean(0).round(2))
for f in sorted(glob.glob('w_fade_*.npz')+glob.glob('w_trend_*.npz')):
    w=np.load(f); ix={n:i for i,n in enumerate(w['names'].tolist())}; k=np.array([i for i in I if names[i] in ix]); jj=[ix[names[i]] for i in k]; tw=w['U'][jj].sum(1); A,G,S=setup(k,al); V=np.cov((Z[:,k]@G.T).T); hl=30. if 'fade' in f else 600.; al_=1-.5**(1/hl); ll=np.arange(13800); ker=float(w['C'])*al_*(1-al_)**ll; tr=[ker[a:b].sum()/(b-a)**.5 for a,b in zip(ED[:-1],ED[1:])]
    print(f' true feedback world {f}: fit',(G@tw).round(4),'\n    projected truth',np.round(tr,4),' se',np.sqrt(np.diag(V)).round(4), 'rms t',round(float(np.sqrt((tw**2).mean())),2))
print('\n--- REAL'); 
for rd in (.03,.1,.3): out=report('IN-1 all bands',I,al,rd)
c,V,cz,A,G=report('IN-1',I,al,.1); report('IN-1 hold 60 only',I[hold[I]==60],al); report('IN-1 hold 300 only',I[hold[I]==300],al); report('MA-1 96 cells',J,al); report('IN-1 + MA-1',np.r_[I,J],al)
# MA-1 predicted from the law fitted on IN-1
pj=Hm[J]@c/se[J]; pz=cz@(Hm[J]/se[J,None]).T; r=(pj*t[J]).sum()/np.sqrt((pj**2).sum()*(t[J]**2).sum()); rz=(pz*Z[:,J]).sum(1)/np.sqrt((pz**2).sum(1)*(Z[:,J]**2).sum(1)); print(f'\nMA-1 predicted by IN-1 law: uncentred corr {r:+.3f}; noise alone (same bars overlap) median {np.median(rz):+.3f} q95 {np.quantile(rz,.95):+.3f} p {(rz>=r).mean():.3f}')
# ceiling of any linear price rule: R(h)
def ceil(c,h):
    k=np.zeros(ED[-1]+h)
    for (a,b),v in zip(zip(ED[:-1],ED[1:]),c[:10]): k[a:b]=v/(b-a)**.5
    s=np.cumsum(np.r_[0,k]); L=ED[-1]; a=s[h:h+L]-s[:L]; return np.sqrt((a**2).sum()/h)
Lc=np.linalg.cholesky(V); PICK={'5%':2.34,'1%':2.89,'0.1%':3.55}
print('\nceiling of a linear price rule by holding time. raw = plugged estimate (biased up); null = what noise alone gives; upper = largest true R whose estimate would be this low 5% of the time (law shape = estimate or random)')
for h in (5,15,30,60,120,300):
    raw=ceil(c,h); nz=np.array([ceil(x,h) for x in cz[::16]]); d=raw/1; deb=max(raw**2-np.mean(nz**2),0)**.5
    up=None
    for m in np.arange(0,4,.1):
        rr=[]
        for q in range(150):
            u=Lc@rng.normal(size=11); u=u/ceil(u,h)*raw*m if q%2 else c*m; rr.append(ceil(u+Lc@rng.normal(size=11),h))
        if np.quantile(rr,.05)>raw: up=m*raw; break
    print(f'  hold {h:3d}: raw R {raw:.4f} null median {np.median(nz):.4f} q95 {np.quantile(nz,.95):.4f} p {(nz>=raw).mean():.3f} debiased {deb:.4f} upper {up if up is None else round(up,4)} -> g '+' '.join(f'{k} {v*deb:.3f}/{v*(up or 0):.3f}' for k,v in PICK.items()))
np.savez('law.npz',c=c,V=V)
