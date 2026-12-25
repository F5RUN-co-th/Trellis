# EV-2 post-hoc description only: net CI by day bootstrap, trimmed-day t, per year
import numpy as np
A=np.load("real.npz"); m=A["kind"]==0; j,w,R=(A[k][m] for k in ("j","w","R")); yr=np.array([str(np.datetime64(int(d),"D"))[:4] for d in A["date"]]).astype(int); g=np.random.default_rng(1)
for n in ("two","day"):
    P=A[n][m]/R[:,None]; gr=w*(P[:,0]-P[:,1])/2; net=np.where(w>0,P[:,0],P[:,1]); N=len(A["date"]); S,V,C=(np.bincount(j,x,N) for x in (gr,net,np.ones(len(j)))); d=np.flatnonzero(C); t=lambda x:x.sum()/np.sqrt((x**2).sum())
    i=g.choice(d,(10000,len(d))); q=lambda X:np.percentile(X[i].sum(1)/C[i].sum(1),[2.5,97.5]).round(4)
    print(n,"gross %.4f CI"%gr.mean(),q(S),"net %.4f CI"%net.mean(),q(V),"t %.3f"%t(S)); o=np.argsort(-np.abs(S)); b=np.argsort(-S)
    print("  drop largest |day| 20: t %.2f"%t(np.delete(S,o[:20])),"| best 1/5: %.2f %.2f"%(t(np.delete(S,b[:1])),t(np.delete(S,b[:5]))),"| signs of those 20:",int((S[o[:20]]>0).sum()),"up")
    print("  year",{int(y):round(S[yr==y].sum()/C[yr==y].sum(),3) for y in np.unique(yr)})
