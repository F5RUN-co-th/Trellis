import numpy as np, glob, sys
sys.stdout.reconfigure(encoding='utf-8'); from parse import load
rng=np.random.default_rng(3); P=np.load('pack.npz'); names=P['names'].tolist(); g,se,t,hold,tf,N,f1,C,H,Z=[P[k] for k in ('g','se','t','hold','tf','N','f1','C','H','Z')]; I=np.flatnonzero(f1); J=np.flatnonzero(~f1); Hm=H.mean(0)
ED=[0,5,15,30,60,120,240,480,1380,4140,13800]
def setup(idx,ridge=.1):
    A=Hm[idx]/se[idx,None]; S=C[np.ix_(idx,idx)]*(1-ridge)+ridge*np.eye(len(idx)); W=np.linalg.solve(S,A); return A,np.linalg.solve(A.T@W,W.T)
print('A. exact feedback worlds (new, stable): kernel c*(1-al)^lag')
for f in sorted(glob.glob('w_fade_1*.npz')+glob.glob('w_trend_1*.npz')):
    w=np.load(f); ix={n:i for i,n in enumerate(w['names'].tolist())}; k=np.array([i for i in I if names[i] in ix]); jj=[ix[names[i]] for i in k]; tw=w['U'][jj].sum(1); A,G=setup(k); sd=(Z[:,k]@G.T).std(0); hl=30. if 'fade' in f else 600.; a=1-.5**(1/hl); ker=float(w['C'])*(1-a)**np.arange(13800); tr=np.array([ker[x:y].sum()/(y-x)**.5 for x,y in zip(ED[:-1],ED[1:])]); e=G@tw
    print(' ',f,'C',float(w['C']),'\n   fit  ',e[:10].round(4),'\n   truth',tr.round(4),'\n   z    ',((e[:10]-tr)/sd[:10]).round(1))
print('\nB. how many truly strong cells could hide (random IN-1 cells given true |g|=G, rest zero + same noise). statistic = share with |t|>3.5')
o=(abs(t[I])>3.5).mean(); print(' observed share',round(o,5),'cells',int(round(o*len(I))))
for G0 in (.1,.148,.175,.28):
    for pi in (.001,.002,.003,.005,.01,.02,.03):
        T=[]
        for r in range(300): th=G0*np.sign(rng.normal(size=len(I)))*(rng.random(len(I))<pi)/se[I]; T.append((abs(Z[rng.integers(len(Z)),I]+th)>3.5).mean())
        if np.quantile(T,.05)>o: print(f'  true |g|={G0}: at most {pi:.1%} of cells ({pi*len(I):.0f})'); break
    else: print(f'  true |g|={G0}: more than 3% possible')
big=se[I]<=.175/(3.5+.84); print('  cells where 0.175 would have |t|>3.5 with 80% chance:',int(big.sum()),'of',len(I))
print('\nC. oriented strength: orientation = side relative to the last 60 minutes (from the synthetic sensitivity). + = follow, - = fade')
o60=np.sign((Hm[:,1:4]*np.sqrt([10,15,30])).sum(1)); oL=np.sign((Hm[:,5:7]*np.sqrt([120,240])).sum(1))
for nm,o in (('last 5-60 min',o60),('last 2-8 hours',oL)):
    for m in (5,15,60,240):
        for h in (60,120,300):
            k=np.flatnonzero(f1&(tf==m)&(hold==h)); w=1/se[k]**2; w/=w.sum(); e=(w*o[k]*g[k]).sum(); z=(Z[:,k]*se[k]*o[k])@w; print(f'  {nm} M{m} h{h}: {e:+.4f} ± {z.std():.4f} t {e/z.std():+.2f}')
print('\nD. spread of true strength (tau) by trade count and by swing, IN-1')
sw=se*np.sqrt(N)
for nm,v in (('trades per 9y',N),):
    q=np.quantile(v[I],[0,.25,.5,.75,1])
    for a,b in zip(q[:-1],q[1:]):
        k=I[(v[I]>=a)&(v[I]<=b)]; s=se[k]; m=(g[k]**2-s**2).mean(); z=((Z[:,k]*s)**2-s**2).mean(1); print(f'  {nm} {a:.0f}-{b:.0f}: tau2 {m:+.6f} p {(z>=m).mean():.3f} tau 90% [{max(m-np.quantile(z,.95),0)**.5:.4f},{max(m-np.quantile(z,.05),0)**.5:.4f}]')
print('\nE. MA-1 states: quiet versus busy runs (follow +, fade -)')
nj=[names[j] for j in J]
def con(nm,A,B):
    a=[J[i] for i,n in enumerate(nj) if A(n)]; b=[J[i] for i,n in enumerate(nj) if B(n)]
    def wm(X,k): w=1/se[k]**2; return X[...,k]@(w/w.sum())
    G=Z*se; ea,eb=wm(g,a),wm(g,b); za,zb=wm(G,a),wm(G,b); print(f'  {nm}: first {ea:+.4f}±{za.std():.4f} second {eb:+.4f}±{zb.std():.4f} diff {ea-eb:+.4f}±{(za-zb).std():.4f} t {(ea-eb)/(za-zb).std():+.2f} (n {len(a)},{len(b)})')
for s,l in (('A ','tick'),('B ','volatility'),('F ','late speed-up')):
    for w in (15,60,240):
        for h in (15,60): con(f'{l} few20 vs many20 window {w} hold {h}',lambda n:n.startswith('ค '+s) and 'น้อย 20%' in n and n.endswith(f'หน้าต่าง {w} ถือ {h}'),lambda n:n.startswith('ค '+s) and 'มาก 20%' in n and n.endswith(f'หน้าต่าง {w} ถือ {h}'))
con('tick+vol, windows 15,60, holds 15,60: quiet vs busy',lambda n:n[2] in 'AB' and 'น้อย 20%' in n and '240' not in n,lambda n:n[2] in 'AB' and 'มาก 20%' in n and '240' not in n)
R={x['name']:x for x in load('.')}
print('\nF. MA-1 fade cells: strength when entry is one minute later, relative to on-time'); 
for thr in (0,2): k=[n for n in nj if R[n]['g']<0 and R[n]['t']<-thr and R[n]['hold']==15]; print(f'  t<-{thr}, n {len(k)}: on time {np.mean([-R[n]["g"] for n in k]):.4f} late {np.mean([R[n]["late"] for n in k]):.4f}')
print('\nG. ceiling with the last 5 minutes removed, delay, and smallest R this method would have seen')
def ceil(c,h,d=0,no5=False):
    k=np.zeros(ED[-1]+h+d)
    for (a,b),v in zip(zip(ED[:-1],ED[1:]),c[:10]): k[a:b]=v/(b-a)**.5
    if no5: k[:5]=0
    s=np.cumsum(np.r_[0,k]); L=ED[-1]; a=s[h+d:h+d+L]-s[d:d+L]; return np.sqrt((a**2).sum()/h)
A,G=setup(np.r_[I,J]); c=G@t[np.r_[I,J]]; cz=Z[:,np.r_[I,J]]@G.T; print('  joint IN-1+MA-1 law')
for h in (3,5,15,30,60,120,300):
    for nm,kw in (('all',{}),('no last 5m',dict(no5=True)),('1 min late',dict(d=1))):
        raw=ceil(c,h,**kw); nz=np.array([ceil(x,h,**kw) for x in cz[::12]]); deb=max(raw**2-(nz**2).mean(),0)**.5
        if nm=='all':
            q=np.quantile(nz,.95); see=next((m*raw for m in np.arange(0,5,.1) if np.mean([ceil(c*m+cz[i],h)>q for i in range(0,len(cz),20)])>=.8),np.nan); up=next((m*raw for m in np.arange(0,5,.1) if np.quantile([ceil(c*m+cz[i],h) for i in range(0,len(cz),20)],.05)>raw),np.nan)
            print(f'  hold {h} {nm}: raw {raw:.4f} debiased {deb:.4f} p {(nz>=raw).mean():.4f} upper95 {up:.4f} smallest seen 80% {see:.4f}')
        else: print(f'  hold {h} {nm}: raw {raw:.4f} debiased {deb:.4f} p {(nz>=raw).mean():.4f}')
