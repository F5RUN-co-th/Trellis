"""s2_coef - can a learner of b(X) alone, y = b(X) s + noise, beat the fixed list of states? simulated prices only.
PRIMARY (fixed before evaluation seeds): in 'miss' and 'soft', later top 1% g averaged over ALL worlds >= 1.5 x fixed list averaged the same way,
 paired 95% lower bound of the difference > 0, false-find rate in null, avg, noise <= 5% within simulation error (cut-off from avg seeds 1-400).
 same way = a world where the method finds nothing trades the plain signal. 'always' = no such rule, reported beside it.
finding statistic of a learner = whole-day t of its out-of-fold b(X) (3 time blocks in the search period), one sided. later period never used to fit, cut or decide.
seeds: development 3001-3010 (settings), calibration 1-400, evaluation 5001+ (same as s2_sim).
usage: test | dev <first tree setting> <first ridge setting> | choose <dev.out> | run <world> <r> <p> <seed0> <n> <free 0/1>"""
import sys, json, os, numpy as np, lightgbm as lgb, s2_sim as S
from s2_paper0 import need
B=S.B; HERE=os.path.dirname(os.path.abspath(__file__)); SET=os.path.join(HERE,"coef_settings.json")
TREES=[dict(depth=d,rounds=n,leaf=m) for d in (2,3) for n in (40,120) for m in (500,2000)]+[dict(depth=d,rounds=n,leaf=m) for d in (1,2,3) for n in (5,10,20,40) for m in (2000,6000) if not (n==40 and m==2000 and d>1)]; RIDGE=[1e2,3e2,1e3,3e3,1e4,3e4,1e5,3e5,1e6,3e6]   # second half of each list added after the first grid chose its own edge; development seeds only
FREE=dict(objective="regression",learning_rate=.03,num_leaves=15,min_data_in_leaf=1000,feature_fraction=.5,bagging_fraction=.7,bagging_freq=1,lambda_l2=10.,verbose=-1,num_threads=1,seed=1)
def world(kind,r,p,seed):
    """old kinds = s2_sim.world unchanged. soft: slope fades smoothly with |gold last 4 bars|, same average r and same total strength r/sqrt(p) as the hard gate.
    small: gate, and the whole next bar (noise and effect) is 0.7 as large when gold was still. returns prices and the true slope for each bar"""
    if kind not in ("soft","small"):
        G,F,on=S.world(kind,r,p,seed); on=on.astype(float)
        if kind=="fade": on[S.DT*B-1:]=0
        return G,F,(on*r/p if kind in ("gate","miss","fade") else np.full(len(G),0. if kind=="null" else r)),on
    g=np.random.default_rng(seed); n=S.ND*B; dv=np.zeros(S.ND); q=g.standard_normal(S.ND)      # same draws and order as s2_sim.world
    for i in range(1,S.ND): dv[i]=.95*dv[i-1]+.11*q[i]
    lv=np.zeros(n); q=g.standard_normal(n)
    for i in range(1,n): lv[i]=.8*lv[i-1]+.18*q[i]
    tod=np.tile(np.exp(.35*np.cos(np.arange(B)/B*2*np.pi)),S.ND); sig=np.exp(np.repeat(dv,B)+lv)*tod
    e=g.standard_t(5,n)/np.sqrt(5/3); u=g.standard_t(5,n)/np.sqrt(5/3); yv=np.exp(.6*np.repeat(dv,B)+.2*g.standard_normal(n))*tod
    c=np.abs(np.convolve(e,np.ones(4))[:n]); z=e.copy(); mu=np.zeros(n); T=0.; thr=np.quantile(c,p)
    if kind=="soft":
        a,b=.01,3.
        for _ in range(40):
            h=(a+b)/2; w=np.exp(-.5*(c/h)**2); a,b=(h,b) if (w*w).mean()/w.mean()**2>1/p else (a,h)
        m=np.exp(-.5*(c/h)**2).mean(); f=lambda x: r*np.exp(-.5*(x/h)**2)/m
    else: f=lambda x: r/p if abs(x)<thr else 0.
    for i in range(n):
        if i:
            z[i]+=mu[i-1]*u[i-1]
            if kind=="small" and mu[i-1]>0: z[i]*=.7
        T+=z[i]-(z[i-4] if i>=4 else 0.); mu[i]=f(T)
    return z*sig, (-.29*z+np.sqrt(1-.29**2)*u)*yv, mu, mu>0
def basis(X,m):
    """rank in the search period, then straight pieces with knots; one block per variable"""
    o=[]
    for x in X.T:
        g=np.quantile(x[:m],np.linspace(0,1,201)); u=np.interp(x,np.maximum.accumulate(g)+np.arange(201)*1e-9,np.linspace(0,1,201))
        o+=[u]+[np.maximum(u-k,0) for k in (.1,.2,.5,.8,.9)]
    P=np.column_stack(o).astype(np.float32); c,d=P[:m].mean(0),P[:m].std(0)+1e-9; return (P-c)/d
def fit_tree(X,s,y,Q,k):
    q=np.where(np.abs(s)<.01,.01,s); P=dict(objective="regression",learning_rate=.05,max_depth=k["depth"],num_leaves=2**k["depth"],min_data_in_leaf=k["leaf"],lambda_l2=50.,feature_fraction=.5,bagging_fraction=.7,bagging_freq=1,max_bin=63,seed=1,num_threads=1,verbose=-1)
    b=lgb.train(P,lgb.Dataset(X,y/q,weight=q*q),k["rounds"]); return [b.predict(z,num_threads=1) for z in Q]
def fit_ridge(Z,s,y,Q,lam):
    A=np.column_stack([np.ones(len(s),np.float32),Z])*s[:,None].astype(np.float32); H=(A.T@A).astype(float); H[np.arange(1,len(H)),np.arange(1,len(H))]+=lam; w=np.linalg.solve(H,(A.T@y.astype(np.float32)).astype(float)); return [w[0]+z@w[1:] for z in Q]
def cross(fit,X,s,y,m,k):
    """out-of-fold b on the search period (3 time blocks, one day dropped each side) and b on the later period from the whole search period"""
    o=np.zeros(m); e=np.linspace(0,m//B,4).astype(int)*B; i=np.arange(m)
    for a,b in zip(e[:-1],e[1:]): t=(i<a-B)|(i>=b+B); o[a:b]=fit(X[:m][t],s[:m][t],y[:m][t],[X[a:b]],k)[0]
    return o,fit(X[:m],s[:m],y[:m],[X[m:]],k)[0]
def tstat(s,y,b): return float(S.tint(s,y,(b-b.mean())[None].astype(np.float32))[0][0]) if b.std()>1e-9 else 0.
def data(kind,r,p,seed):
    G,F,mu,on=world(kind,r,p,seed); s,y,vg,X=S.build(G,F); N,A=S.gates(X); i=slice(S.D0*B,None); X=np.column_stack(list(X.values())).astype(np.float32)[i]
    return s[i],y[i],vg[i],X,N,A,mu[i],on[i].astype(bool),(S.DT-S.D0)*B,G[i]
def score(ftr,fte,y,dol,m,cut=None):
    """top 1% by the search-period cut: g, g one bar later, net dollars, sd dollars, trades a year, above the line"""
    c=np.quantile(np.abs(ftr),.99) if cut is None else cut; L=len(y)-2-m; k=np.where(np.abs(fte[:L])>=c)[0]
    if len(k)<10: return [0.,0.,0.,0.,len(k)/S.YV,0.]
    d=np.sign(fte[k]); z,l,w=d*y[m+k],d*y[m+k+1],d*dol[m+k]; g=z.mean()/z.std(); n=len(k)/S.YV
    return [g,l.mean()/l.std(),w.mean()-S.COST,w.std(),n,float(g>=need(max(n,1),w.std()))]
def one(kind,r,p,seed,free):
    s,y,vg,X,N,A,mu,on,m,G=data(kind,r,p,seed); dol=y*vg/vg.mean()*S.DOL; K=json.load(open(SET)); o={}
    b=(s[:m]*y[:m]).sum()/(s[:m]**2).sum(); o["plain"]=[0.]+score(b*s[:m],b*s[m:],y,dol,m)
    t,_=S.tint(s[:m],y[:m],A[:,:m]); j=int(np.abs(t).argmax()); a=A[j]>0; sl=lambda q:(s[:m][q]*y[:m][q]).sum()/(s[:m][q]**2).sum(); f=np.where(a,sl(a[:m]),sl(~a[:m]))*s
    o["list"]=[abs(float(t[j]))]+score(f[:m],f[m:],y,dol,m)
    for nm,fit,Z,k in (("coef tree",fit_tree,X,K["tree"]),("coef ridge",fit_ridge,basis(X,m),K["ridge"])): u,v=cross(fit,Z,s,y,m,k); o[nm]=[tstat(s[:m],y[:m],u)]+score(u*s[:m],v*s[m:],y,dol,m)
    if free: Z=np.column_stack([s,X]); q=lgb.train(FREE,lgb.Dataset(Z[:m],y[:m]),200).predict(Z[m:],num_threads=1); o["free tree"]=[0.]+score(None,q,y,dol,m,np.quantile(np.abs(q),.99))   # cut from the later period itself, as in s2_tree
    q=mu*s; o["true b"]=[0.]+(score(q[:m],q[m:],y,dol,m) if kind!="null" else [0.]*6)
    v=np.isfinite(G); return o,[float(on.mean()),float((s*y).mean()/(s.std()*y.std())),float(y[:-1][on[:-1]].std()/y.std()) if on.any() else 1.]
if __name__=="__main__":
    a=sys.argv[1:]
    if a[0]=="dev":
        for kind in ("gate","miss","soft"):
            for q in range(3001,3011):
                s,y,vg,X,N,A,mu,on,m,G=data(kind,.0138,.1,q); Z=basis(X,m); tr=(mu*s)[m:]
                for nm,fit,W,ks in (("tree",fit_tree,X,TREES),("ridge",fit_ridge,Z,RIDGE)):
                    for i,k in list(enumerate(ks))[int(a[1]) if nm=="tree" else int(a[2]):]: v=fit(W[:m],s[:m],y[:m],[W[m:]],k)[0]; print(f"D|{nm}|{i}|{kind}|{q}|{np.corrcoef(v*s[m:],tr)[0,1]:.4f}",flush=True)
    elif a[0]=="choose":
        D={}
        for l in open(a[1]): q=l.strip().split("|"); D.setdefault((q[1],int(q[2])),{}).setdefault(q[3],[]).append(float(q[5]))
        for k,v in D.items(): print(k,TREES[k[1]] if k[0]=="tree" else RIDGE[k[1]],{w:round(float(np.mean(x)),3) for w,x in v.items()},"mean",round(float(np.mean([np.mean(x) for x in v.values()])),4))
        best={n:max((np.mean([np.mean(x) for x in v.values()]),k[1]) for k,v in D.items() if k[0]==n)[1] for n in ("tree","ridge")}
        assert not os.path.exists(SET),"settings already fixed"; json.dump(dict(tree=TREES[best["tree"]],ridge=RIDGE[best["ridge"]]),open(SET,"w")); print("FIXED",open(SET).read())
    elif a[0]=="test":
        ok=[]; G,F,on=S.world("gate",.0138,.1,7); g2=world("gate",.0138,.1,7); ok.append(np.array_equal(G,g2[0]))
        s,y,vg,X,N,A,mu,on,m,G=data("soft",.05,.1,8); ok.append(abs(mu.mean()-.05)<.01); ok.append(abs((mu**2).mean()/mu.mean()**2-10)<1.5); print("soft mean slope",mu.mean(),"concentration",(mu**2).mean()/mu.mean()**2)
        Z=basis(X,m); t1=[tstat(s[:m],y[:m],cross(f,W,s,y,m,k)[0]) for f,W,k in ((fit_tree,X,TREES[0]),(fit_ridge,Z,1e3))]; ok.append(min(t1)>5)
        y2=y.copy(); y2[m:]=9.; ok.append(all(np.array_equal(cross(f,W,s,y,m,k)[1],cross(f,W,s,y2,m,k)[1]) for f,W,k in ((fit_tree,X,TREES[0]),(fit_ridge,Z,1e3))))
        rng=np.random.default_rng(3); q=rng.permutation(m//B); t0=[]
        for _ in range(8): sg=np.repeat(rng.integers(0,2,m//B)*2-1,B); t0.append(tstat(s[:m],y[:m]*sg,cross(fit_ridge,Z,s,np.r_[y[:m]*sg,y[m:]],m,1e3)[0]))
        ok.append(abs(np.mean(t0))<1.5); print("t with effect",t1,"day signs shuffled",np.round(t0,1)); print("SELFTEST","PASS" if all(ok) else "FAIL",ok)
    else:
        k,r,p,s0,n,fr=a[1],float(a[2]),float(a[3]),int(a[4]),int(a[5]),int(a[6])
        for q in range(s0,s0+n):
            o,x=one(k,r,p,q,fr); print("X;%s;%s;%s;%d;"%(k,r,p,q)+";".join(f"{v:.4f}" for v in x),flush=True)
            for nm,v in o.items(): print("C;%s;%s;%s;%d;%s;"%(k,r,p,q,nm)+";".join(f"{z:.4f}" for z in v),flush=True)
