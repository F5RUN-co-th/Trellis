# สลับเครื่องหมายเท่านั้น: label เทียบค่าที่ได้จริงของ TD-1 FX-1 MX-1
import sys,time; sys.dont_write_bytecode=True; sys.path.insert(0,sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, mx1_macro_trend as M; F,T=M.F,M.T; t0=time.time(); d=sys.argv[2]; g=np.random.default_rng(5553); q=np.sqrt(252); sr=lambda u:u.mean(-1)/u.std(-1)*q
_y,lp=T.load(d+"/fix.csv"); r=np.diff(lp); m=r.mean(); e=r-m; A=[]
for _ in range(4): S,y=T.parts(*T.inject(e*F.flips(g,50,len(e)),m,.5/q)); A.append(sr((S-S.mean(-1,keepdims=True))*(y-y.mean(-1,keepdims=True))))
A=np.concatenate(A); print(f"TD label 0.5 ได้จริง {A.mean():.3f} (se {A.std()/len(A)**.5:.3f}) {time.time()-t0:.0f}s",flush=True)
_y,R,st,_k=M.load(d); E,mm=M.center(R,st); vol=T.vols(E[0]); A=[]
for _ in range(3):
    B=M.flip(E,mm,g,40); x=B[:,1]; a=F.inject(B[:,0]-mm[0],mm[0][0],x,vol,.5/q); D,G,y=F.parts(a,x,vol); _b,(u,v)=F.clear(G,D,y); A.append(sr(u*v))
A=np.concatenate(A); print(f"FX label 0.5 ได้จริง {A.mean():.3f} (se {A.std()/len(A)**.5:.3f}) {time.time()-t0:.0f}s",flush=True)
for j,n in enumerate(M.MK.values()):
    A=[];s=st[j];H=[]
    for _ in range(5):
        Q=M.inject(M.flip(E,mm,g,40),vol,st,j,.6/q); Z,X,y=M.parts(Q,vol); _b,(u,v)=F.clear(Z[:,s:],X[:,s:,j],y[:,s:]); A.append(sr(u*v))
    A=np.concatenate(A); print(f"MX {n} label 0.6 ได้จริง {A.mean():.3f} (se {A.std()/len(A)**.5:.3f}) {time.time()-t0:.0f}s",flush=True)
