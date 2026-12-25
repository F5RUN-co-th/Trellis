import numpy as np
rng=np.random.default_rng(1)
SDX=.926; SDR=.05
# return eq: r_t = b0 x_t + b1..b3 x + a1..a3 r ; x eq: d1..d3 x + c1..c3 r  (Table IA.1 gold)
B=[.031,-.002,-.001,-.001]; A=[-.061,-.026,-.012]; D=[.062,.030,.028]; C=[1.900,.681,.288]
def calc(B,A,D,C,R2r=.368,R2x=.027):
    # state [r1 r2 r3 x1 x2 x3]
    cx=np.array(C+D); cr=np.array(A+B[1:])+B[0]*cx
    F=np.zeros((6,6)); F[0]=cr;F[3]=cx;F[1,0]=F[2,1]=F[4,3]=F[5,4]=1
    sx2=SDX**2*(1-R2x); sr2=SDR**2*(1-R2r)
    Q=np.zeros((6,6)); Q[3,3]=sx2;Q[0,0]=B[0]**2*sx2+sr2;Q[0,3]=Q[3,0]=B[0]*sx2
    P=np.linalg.solve(np.eye(36)-np.kron(F,F),Q.ravel()).reshape(6,6)
    G=[P]                       # G[k]=E[s_t+k s_t']
    for k in range(400): G.append(F@G[-1])
    g=lambda i,j,k:G[k][i,j] if k>=0 else G[-k][j,i]   # E[i_{t+k} j_t]
    out={}
    for w,h in [(1,1),(1,5),(5,5),(1,15),(15,15),(30,30),(60,60)]:
        cov=sum(g(0,3,k+l) for k in range(1,h+1) for l in range(w))
        vx=sum(g(3,3,i-j) for i in range(w) for j in range(w)); vr=sum(g(0,0,i-j) for i in range(h) for j in range(h))
        out[w,h]=cov/np.sqrt(vx*vr)
    irf=[];s=np.zeros(6);s[0]=B[0]*np.sqrt(sx2);s[3]=np.sqrt(sx2);cum=0
    for k in range(8): cum+=s[0];irf.append(cum);s=F@s
    return out,irf,np.sqrt(P[0,0]),np.sqrt(P[3,3])
import itertools
base=B+A+D+C; h=.0005
o=calc(B,A,D,C)[0]
ext={k:[9,-9] for k in o}
for s in itertools.product((-h,h),repeat=7):   # corners of return-equation coefs
  for t in (-h,h):                              # imbalance-equation coefs moved together
    v=[a+b for a,b in zip(base,list(s)+[t]*6)]
    r=calc(v[:4],v[4:7],v[7:10],v[10:])[0]
    for k in o: ext[k]=[min(ext[k][0],r[k]),max(ext[k][1],r[k])]
infl=np.sqrt(.305/.695*926415)/99.8
print("robust/OLS se ratio, univariate gold",infl)
for k in o:
    m=max(map(abs,ext[k])); se=1.96*np.sqrt(max(k)/915852)
    print(k,"c %.4f"%o[k],"corner",np.round(ext[k],4),"g_all %.4f g10 %.4f"%(abs(o[k])*.798,abs(o[k])*2.024),"close: OLS %.3f robust-inflated %.3f"%((m+se)*2.892,(m+se*infl)*2.892))
