import numpy as np, glob, sys, itertools
sys.stdout.reconfigure(encoding='utf-8'); from parse import load
rng=np.random.default_rng(11); W=[np.load(f) for f in sorted(glob.glob('v2_*.npz'))]; print('worlds',len(W)); R={x['name']:x for x in load('.') if x['f']!='in2' and x['name'].startswith('ค')}
com=set(R)
for w in W: com&=set(w['names'].tolist())
nm=[n for n in R if n in com]; g=np.array([R[n]['g'] for n in nm]); se=np.array([R[n]['se'] for n in nm]); f1=np.array([R[n]['f']=='in1' for n in nm]); t=g/se; Us=[];Hs=[]
for w in W: ix={n:i for i,n in enumerate(w['names'].tolist())}; j=[ix[n] for n in nm]; Us.append(w['U'][j].T); Hs.append(w['H'][j])
Z=np.concatenate([(rng.integers(0,2,(500,len(U)))*2.-1).astype(np.float32)@U for U in Us]); C=sum(U.T@U for U in Us)/len(Us); Hm=np.mean(Hs,0); I=np.flatnonzero(f1); J=np.flatnonzero(~f1); al=np.arange(len(nm)); nj=[nm[j] for j in J]; print('cells',len(I),len(J))
G_=Z*se
def pool(conds,ws,hs,side): return [j for j,n in zip(J,nj) if n[2] in conds and f' {side} 20% ' in n and int(n.split('หน้าต่าง ')[1].split()[0]) in ws and R[n]['hold'] in hs]
def wt(k): w=np.zeros(len(nm)); w[k]=1/se[k]**2; return w/w.sum()
def con(conds,ws,hs): return wt(pool(conds,ws,hs,'น้อย'))-wt(pool(conds,ws,hs,'มาก'))
sub=lambda s:[c for r in range(1,len(s)+1) for c in itertools.combinations(s,r)]
print('\nF1'); K=[(a,b,c) for a in sub('ABCF') for b in sub((15,60,240)) for c in sub((15,60))]; V=np.array([con(*k) for k in K]); zz=G_@V.T; sd=zz.std(0); tt=V@g/sd; mx=np.abs(zz/sd).max(1); print(f' family {len(K)}: luck max|t| median {np.median(mx):.2f} 95% {np.quantile(mx,.95):.2f} 99% {np.quantile(mx,.99):.2f}')
s1=[i for i,k in enumerate(K) if all(len(q)==1 for q in k)]; s2=[i for i in s1 if K[i][0][0]!='C']; m1=np.abs(zz[:,s2]/sd[s2]).max(1); print(f' {len(s2)} singles printed before (A,B,F): luck median {np.median(m1):.2f} 95% {np.quantile(m1,.95):.2f}')
s3=[i for i in s1 if K[i][0][0]=='C']; print(' C smooth singles (never shown before):',[(K[i][1][0],K[i][2][0],round(float(tt[i]),2)) for i in s3])
for i in np.argsort(-abs(tt))[:10]: print('  ',K[i],f'diff {V[i]@g:+.4f} t {tt[i]:+.2f} p(max) {(mx>=abs(tt[i])).mean():.4f}')
Qv=con('AB',(15,60),(15,60)); Lv=con('F',(15,60),(15,60)); sQ,sL=(G_@Qv).std(),(G_@Lv).std(); print(f' Q {Qv@g:+.4f} ± {sQ:.4f} t {Qv@g/sQ:+.2f} p(max) {(mx>=abs(Qv@g/sQ)).mean():.4f} | L {Lv@g:+.4f} ± {sL:.4f} t {Lv@g/sL:+.2f} p(max) {(mx>=abs(Lv@g/sL)).mean():.4f} | noise corr {np.corrcoef(G_@Qv,G_@Lv)[0,1]:+.2f}')
for nn,k in (('quiet A,B few',pool('AB',(15,60),(15,60),'น้อย')),('busy A,B many',pool('AB',(15,60),(15,60),'มาก')),('F many (late speed-up)',pool('F',(15,60),(15,60),'มาก')),('F few',pool('F',(15,60),(15,60),'น้อย'))): print(f'   {nn}: {wt(k)@g:+.4f} ± {(G_@wt(k)).std():.4f}')
print('\nF2'); out={}; luck=np.quantile(mx,.95)
for form,cols in (('z',slice(0,11)),('raw',slice(11,22))):
    for kn,idx in (('IN-1 (primary)',I),('IN-1+MA-1',al)):
        A=Hm[idx][:,cols]/se[idx,None]; S=C[np.ix_(idx,idx)]*.9+.1*np.eye(len(idx)); X=np.linalg.solve(S,A); G=np.linalg.solve(A.T@X,X.T); c=G@t[idx]; cz=Z[:,idx]@G.T
        if kn[-1]==')': out[form]=c; Vc=np.cov(cz.T)
        print(f' form {form} kernel {kn}: c '+' '.join(f'{a:+.4f}' for a in c)); print('     t '+' '.join(f'{a:+.2f}' for a in c/cz.std(0))); H=Hm[:,cols]
        for cn,v in (('Q quiet-busy',Qv),('L late few-many',Lv)):
            pr=v@H@c; pz=cz@(v@H); rem=v@g-pr; rz=G_@v-pz; pw=[v@h[:,cols]@c for h in Hs]; print(f'   {cn}: real {v@g:+.4f} linear {pr:+.4f} ± {pz.std():.4f} (per world {min(pw):+.4f}..{max(pw):+.4f}) share {pr/(v@g):.0%} | remainder {rem:+.4f} ± {rz.std():.4f} t {rem/rz.std():+.2f} luck line {luck:.2f}')
        if kn[-1]!=')': continue
        rr=t[J]-(H[J]@c)/se[J]; rzz=Z[:,J]-cz@(H[J]/se[J,None]).T; q=np.sqrt((rzz**2).mean(1)); print(f'   MA-1 rms t {np.sqrt((t[J]**2).mean()):.3f} after linear {np.sqrt((rr**2).mean()):.3f} null q95 {np.quantile(q,.95):.3f} p {(q>=np.sqrt((rr**2).mean())).mean():.4f}')
        # remainder of Q after also removing L remainder and the reverse: are they two effects
        dQ=G_@Qv-cz@(Qv@H); dL=G_@Lv-cz@(Lv@H); print(f'   remainders noise corr {np.corrcoef(dQ,dL)[0,1]:+.2f}')
np.savez('c_fit.npz',**out)
print('\nF3 inputs (overlap = quiet and late speed-up, same window)')
P=.4132477; mean=lambda key,n,k=None: np.mean([w[key][w['names'].tolist().index(n)] if k is None else w[key][w['names'].tolist().index(n)][k] for w in W])
def line(s,n,c): return (max(c+.01956*s*s,132.5/n+c)+1.645*s/(8*n)**.5)/s
for h in (15,60):
    for w in (15,60):
        nF=f'ค F ลำดับ มาก 20% หน้าต่าง {w} ถือ {h}'; b=pool('ABF',(w,),(h,),'น้อย')+pool('ABF',(w,),(h,),'มาก'); vb=wt(b); jF=nm.index(nF)
        for q,X in (('A tick','A&F'),('B ผันผวน','B&F')):
            nQ=f'ค {q} น้อย 20% หน้าต่าง {w} ถือ {h}'; jQ=nm.index(nQ); nX=f'ค X {X} หน้าต่าง {w} ถือ {h}'; v=-vb.copy(); v[jQ]+=1; v[jF]+=1; cen=-(v@g); u=np.zeros(len(nm)); u[jQ]=u[jF]=1; upA=-(u@g)+1.645*(G_@u).std()
            corr=np.sqrt(R[nQ]['N']/mean('N',nQ)*R[nF]['N']/mean('N',nF)); n=mean('N',nX)*corr/9; s=mean('S',nX)*1e4*np.sqrt(R[nQ]['sw']/mean('S',nQ)/1e4*R[nF]['sw']/mean('S',nF)/1e4)*P
            ub=[]
            for jj,nn in ((jQ,nQ),(jF,nF)): sh=n*9/R[nn]['N']; ub.append((-g[jj]+1.645*se[jj])*R[nn]['sw']*P/sh/s)
            cb=min((-g[jj])*R[nn]['sw']*P/(n*9/R[nn]['N'])/s for jj,nn in ((jQ,nQ),(jF,nF))); lin=np.mean([x['H'][x['names'].tolist().index(nX)][:11]@out['z'] for x in W])
            print(f' {q} & F w{w} h{h}: n/yr {n:.0f} swing ${s:.2f} | linear part {-lin:.4f} | central g {cen:.4f} ±{(G_@v).std():.4f} ${cen*s:.3f} | upper A {upA:.4f} ${upA*s:.3f} | extreme B centre {cb:.4f} upper {min(ub):.4f} ${min(ub)*s:.3f} | survival line {(.39+.01956*s*s)/s:.3f}/{(.28+.01956*s*s)/s:.3f} full {line(s,n,.39):.3f}/{line(s,n,.28):.3f}')
fb=sorted(glob.glob('fb_*.npz'))
if fb:
    print('\nF2 exact check, kernel really feeding back')
    for form,cols in (('z',slice(0,11)),('raw',slice(11,22))):
        D=[];E=[]
        for f in fb:
            if f'_{form}_' not in f: continue
            x=np.load(f); ix={n:i for i,n in enumerate(x['names'].tolist())}
            j=[ix[n] for n in nj]; D.append([(v[J]@(x['H'][j][:,cols]@x['c'])) for v in (Qv,Lv)]); E.append([(v[J]@x['g'][j]) for v in (Qv,Lv)])
        D,E=np.array(D),np.array(E); print(f' {form}: n {len(D)} | drift-only Q {D[:,0].mean():+.4f} ± {D[:,0].std(ddof=1)/len(D)**.5:.4f} L {D[:,1].mean():+.4f} ± {D[:,1].std(ddof=1)/len(D)**.5:.4f} | realised Q {E[:,0].mean():+.4f} ± {E[:,0].std(ddof=1)/len(E)**.5:.4f} L {E[:,1].mean():+.4f} ± {E[:,1].std(ddof=1)/len(E)**.5:.4f}')
