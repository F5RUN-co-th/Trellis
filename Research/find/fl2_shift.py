# false positives when FX clock is early by s minutes (same-minute relation only, no lead) and what the clock gate says
import sys, io, contextlib
sys.path.insert(0, sys.argv[1])
import numpy as np, fl2_confirm as C
V=C.V; K=C.K
S0=int(sys.argv[2]) if len(sys.argv)>2 else 100
def world(n,seed,b=(.35,-.25)):
    g=np.random.default_rng(seed); e=g.normal(0,3e-4,(n,1440)); f=lambda r:np.cumsum(r*e+np.sqrt(1-r*r)*g.normal(0,3e-4,(n,1440)),1); return np.cumsum(e,1)+7,(f(b[0]),f(b[1])),g
def stat(G,S):
    w=G.max(1)-G.min(1); R=np.array([np.median(w[i-14:i]) if i>=14 else np.nan for i in range(len(w))])
    d=dict(G=G[14:],S=tuple(s[14:] for s in S),R=R[14:],yr=np.full(len(G)-14,2010)); T=C.daysums(d,2010)[2]; return C.tee(C.join(T))
early=lambda s,k: np.c_[s[:,k:],np.repeat(s[:,-1:],k,1)] if k else s
n,reps=1300,6
for k in (0,1,2,3,5,10,15):
    t=[stat(G,tuple(early(s,k) for s in S)) for r in range(reps) for G,S,_ in [world(n,S0+r)]]; print(f"FX labelled {k} min early: t {np.round(t,2)} found(t<-1.645) {np.mean(np.array(t)<-1.645):.2f}",flush=True)
for k,q in ((1,1.),(2,.3),(3,.3),(5,.1)):
    t=[]
    for r in range(reps): G,S,g=world(n,S0+r); H=np.where(g.random(G.shape)<q,np.c_[np.repeat(G[:,:1],k,1),G[:,:-k]],G); t.append(stat(H,S))
    print(f"gold minute shows price {k} min old with prob {q}: t {np.round(t,2)} found {np.mean(np.array(t)<-1.645):.2f}",flush=True)
g=np.random.default_rng(2); d0=int(np.datetime64("2008-01-01","D").astype(int)); nd=366; p=np.cumsum(g.normal(0,1e-4,nd*1440)); t=d0*1440+np.arange(nd*1440); fix={d0+i:float(np.exp(p[i*1440+1079])) for i in range(nd)}
for k in (0,2,5,10,14,15,16,20,30):
    o=io.StringIO()
    with contextlib.redirect_stdout(o): r=K.judge(*C.table(t-k,p,fix),1080,2008,2008)
    print(f"clock gate, FX {k} min early all year: {'PASS' if r==0 else 'FAIL'}",flush=True)
