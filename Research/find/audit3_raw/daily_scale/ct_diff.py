# สลับเครื่องหมายเท่านั้น: (1) วิธีของสองฝั่งบนชุดเดียวกัน (2) ค่าที่ได้จริงของสัญญาณ "การเปลี่ยน" ด้วยจำนวนครั้งมากขึ้น
import sys,time; sys.dont_write_bytecode=True; sys.path.insert(0,sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, ct1_positions as C; F,T=C.F,C.T; t0=time.time()
_y,R,x,G,k=C.load(sys.argv[2]); E,m,e,mx=C.center(R,x); vol=T.vols(E[0]); g=np.random.default_rng(5571); q=np.sqrt(252); sr=lambda u:u.mean(-1)/u.std(-1)*q
W,v=C.flip(E,m,e,mx,G,g,20); Q=C.inject(W,v,vol,G,1,.7/q); Z,X,y=C.parts(Q,v,vol,G); _b,(d,ee)=F.clear(Z,X[...,1],y); a=sr(d*ee); o=[]
for b in range(20):
    A=np.c_[np.ones(len(Z[b])),Z[b]]; p,c=(w-A@np.linalg.lstsq(A,w,rcond=None)[0] for w in (X[b][:,1],y[b])); u=p*c; o.append(u.mean()/u.std()*q)
print("ต่างสูงสุดของสองวิธีบนชุดเดียวกัน",np.abs(a-np.array(o)).max())
for s in (.7,.77):
    B=[]
    for _ in range(30):
        W,v=C.flip(E,m,e,mx,G,g,50); Z,X,y=C.parts(C.inject(W,v,vol,G,1,s/q),v,vol,G); _b,(d,ee)=F.clear(Z,X[...,1],y); B.append(sr(d*ee))
    B=np.concatenate(B); print("การเปลี่ยน ป้าย",s,f"ได้จริง {B.mean():.3f} (se {B.std()/len(B)**.5:.3f}, n {len(B)}) {time.time()-t0:.0f}s",flush=True)
