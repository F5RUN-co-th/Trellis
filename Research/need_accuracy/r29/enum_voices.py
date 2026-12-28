import itertools as I, numpy as np, sys
import voices as W, functools
from voices import combine
_f=W.independent; _c=functools.lru_cache(None)(lambda b,n:_f(np.frombuffer(b).reshape(n,n))); W.independent=lambda R:_c(np.ascontiguousarray(R).tobytes(),len(R))
part=sys.argv[1]
V=[.2,1,1.001,2,5]; r=[0,.2,.5,.8,.95,1.]; tol=1e-6
n=dict(dup=0,add=0,order=0,zero=0,low=0,cont=0,rho=0,sumcap=0); bad=dict.fromkeys(n,0); skip=0
def chk(k,c): n[k]+=1; bad[k]+=not c
for a,b,c in I.product(r,repeat=3) if part=="small" else ():
    R=np.array([[1,a,b],[a,1,c],[b,c,1.]])
    if np.linalg.eigvalsh(R)[0]<-1e-9: skip+=1; continue
    for v in I.product(V,repeat=3):
        x=combine(v,R); chk('low',x>=max(v)-tol); chk('sumcap',x<=sum(v)+tol); chk('add',x>=combine(v[:2],R[:2,:2])-tol)
        for k in range(3): ix=[0,1,2,k]; chk('dup',abs(combine([v[i] for i in ix],R[np.ix_(ix,ix)])-x)<1e-5)
        p=[2,0,1]; chk('order',abs(combine([v[i] for i in p],R[np.ix_(p,p)])-x)<tol)
        Z=np.eye(4); Z[:3,:3]=R; chk('zero',abs(combine(list(v)+[0],Z)-x)<tol)
        chk('cont',abs(combine([v[0]*1.001,v[1],v[2]],R)-x)<=.001*v[0]*3+tol)
rng=np.random.default_rng(1)
for _ in range(150 if part=="big" else 0):
    k=int(rng.integers(4,40)); R=np.clip(np.corrcoef(rng.standard_normal((k,6))@rng.standard_normal((6,60))+rng.standard_normal((k,60))),0,1); v=rng.exponential(1,k); x=combine(v,R); p=rng.permutation(k)
    chk('order',abs(combine(v[p],R[np.ix_(p,p)])-x)<1e-5); chk('low',x>=v.max()-tol); chk('sumcap',x<=v.sum()+tol)
for k,q in I.product(range(1,11),(0,.2,.5,.9,1)):
    R=np.full((k,k),float(q)); np.fill_diagonal(R,1); chk('rho',abs(combine([1.]*k,R)-k/(1+(k-1)*q))<1e-5)
print('checked',n); print('failed',bad,'| not a real correlation, skipped',skip)
f=lambda k,g:(lambda R:R)(np.array([[1. if i==j else g(min(i,j),max(i,j)) for j in range(k)] for i in range(k)]))
print('5 and .5x5 %.3f | 5 and 1x2 %.3f | one 2 of ten %.3f'%(combine([5]+[.5]*5,f(6,lambda i,j:0. if i==0 else 1.)),combine([5,1,1],f(3,lambda i,j:0. if i==0 else 1.)),combine([2]+[0]*9,f(10,lambda i,j:.5))))
R=np.array([[1,.1,.1],[.1,1,.9],[.1,.9,1]]); print('1,1,x',[round(combine([1,1,x],R),3) for x in(0,.5,1)]); sys.exit(any(bad.values()))
