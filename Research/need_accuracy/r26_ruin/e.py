import math,numpy as np
TH=math.log(50)/100;Y=132.5;MIN=252*23*60
g=np.linspace(-5,5,101);d=g[1]-g[0];n=len(g)
def Tm(phi):
    s=math.sqrt(1-phi*phi)
    ed=np.concatenate([[-99],(g[1:]+g[:-1])/2,[99]])
    from math import erf
    cdf=np.vectorize(lambda x:.5*(1+erf(x/2**.5)))
    A=cdf((ed[None]-phi*g[:,None])/s);return np.diff(A,axis=1)
def ctrl(s,T,sig,c,dt):
    best=(-1e9,)
    M=np.exp(-TH*s*g+TH*TH*sig*sig*dt/2)
    for b in np.arange(.6,4.7,.2):
        up=g>=b-1e-9
        # flat chain hitting |z|>=b ; fold to long
        fl=np.abs(g)<b-1e-9
        Tff=T[np.ix_(fl,fl)];Tfe=T[np.ix_(fl,up)]+T[np.ix_(fl,g<=-b+1e-9)][:,::-1]
        H=np.linalg.solve(np.eye(fl.sum())-Tff,np.column_stack([Tfe,np.ones(fl.sum())]))
        for a in np.arange(-.6,b+.01,.3):
            lo=g>=a-1e-9
            Tl=T[np.ix_(lo,lo)];k=lo.sum();q=T[lo].sum(1)-Tl.sum(1)
            A=M[lo,None]*Tl
            if np.abs(np.linalg.eigvals(A)).max()>=.9999: continue
            F=np.linalg.solve(np.eye(k)-A,M[lo]*q)
            # expected drift, time, exit distribution
            ex=~lo
            R=np.linalg.solve(np.eye(k)-Tl,np.column_stack([s*g[lo],np.ones(k),T[np.ix_(lo,ex)]]))
            # exit dist -> next entry dist (|z|>=b on exit immediately enters opposite)
            nu=np.zeros(k);iu=np.where(up[lo])[0]
            nxt=np.zeros((ex.sum(),len(iu)));wt=np.zeros(ex.sum());ge=g[ex];idf=np.cumsum(fl)-1
            for i,j in enumerate(np.where(ex)[0]):
                if fl[j]: nxt[i]=H[idf[j],:-1];wt[i]=H[idf[j],-1]
                else:
                    t=np.where(np.isclose(g[up],abs(g[j])))[0]
                    nxt[i,t]=1
            P=R[iu][:,2:]@nxt
            v=np.ones(len(iu))/len(iu)
            for _ in range(200): v=v@P;v/=v.sum()
            cyc=v@R[iu][:,1]+v@R[iu][:,2:]@wt
            net=v@R[iu][:,0]-c
            if v@F[iu]*math.exp(TH*c)<=1 and net/cyc*MIN/dt>best[0]: best=(net/cyc*MIN/dt,b,a,net,MIN/dt/cyc,v@R[iu][:,1]*dt)
    return best
def shot(s,T,sig,c,dt):
    best=(-1e9,)
    Hs=[h for h in(1,2,3,4,5,7,10,15,20,30,45,60,90,120,180) if h%dt==0]
    tab={};F=np.ones(n);R=np.zeros(n);P=np.eye(n);M=np.exp(-TH*s*g+TH*TH*sig*sig*dt/2)
    for h in range(1,int(max(Hs)/dt)+1):
        F=M*(T@F);R=s*g+T@R;P=P@T
        if h*dt in Hs: tab[h*dt]=(F.copy(),R.copy(),P.copy())
    for b in np.arange(.6,4.7,.2):
        up=g>=b-1e-9;fl=np.abs(g)<b-1e-9
        H=np.linalg.solve(np.eye(fl.sum())-T[np.ix_(fl,fl)],np.column_stack([T[np.ix_(fl,up)]+T[np.ix_(fl,g<=-b+1e-9)][:,::-1],np.ones(fl.sum())]))
        full=np.zeros((n,up.sum()));w=np.zeros(n);full[fl]=H[:,:-1];w[fl]=H[:,-1]
        full[up]=np.eye(up.sum());full[g<=-b+1e-9]=np.eye(up.sum())[::-1]
        for h,(F,R,P) in tab.items():
            Q=P[up]@full;v=np.ones(up.sum())/up.sum()
            for _ in range(200): v=v@Q;v/=v.sum()
            cyc=h/dt+v@P[up]@w;net=v@R[up]-c
            if v@F[up]*math.exp(TH*c)<=1 and net/cyc*MIN/dt>best[0]: best=(net/cyc*MIN/dt,b,h,net,MIN/dt/cyc,h)
    return best
sig=1.05
import sys
for half in(3,10,30,60):
    dt=1 if half<=10 else 5; phi=.5**(dt/half);T=Tm(phi)
    for c in(.39,.28,.16):
        out=[]
        for f in(shot,ctrl):
            a,b=0,.6*dt
            for _ in range(11):
                m=(a+b)/2;r=f(m,T,sig,c,dt)
                if r[0]>=Y:b=m;br=r
                else:a=m
            k=int(15/dt);r15=b*sum(phi**i for i in range(k))/(sig*math.sqrt(15))
            pk=max(b*sum(phi**i for i in range(j))/(sig*math.sqrt(j*dt)) for j in range(1,60))
            out.append((r15,pk,br))
        print("half",half,"c",c,"| fixed r15 %.4f peak r %.4f"%out[0][:2],"b %.1f hold %.0f net %.2f N %.0f"%(out[0][2][1],out[0][2][2],out[0][2][3],out[0][2][4]),"| control r15 %.4f"%out[1][0],"b %.1f a %.1f net %.2f N %.0f avg hold %.0f"%out[1][2][1:],"| change %.0f%%"%(100*(out[1][0]/out[0][0]-1)),flush=True)
