"""T2-B learning while running. 40 rules, 700 chances a year, sigma $4.5, cost $0.39, one 0.01-lot trade per chance, $100, 1 year on paper then 5 years real. 400 worlds.
CRITERION fixed before run: a method ADDS only if (i) no-signal world: ruin<=2% and mean loss<=$10 over 5y; (ii) ruin<=2% in every world;
(iii) mean $/yr >= 1.2 x the better of P0,P2 and difference >2 SE in at least two of W1,W5,W6. World favours the learners: gaussian, iid, rule list contains the true rules, paper fills equal real fills."""
import numpy as np,sys,time
print(__doc__);t0=time.time()
NW,M,NY,WU,Y,s,c=400,40,700,700,5,4.5,.39;T=WU+Y*NY;cs=c/s;TH=np.log(50)/100;line=c+TH/2*s*s
def world(w,rng):
    rho=.37 if w in("W2","W3") else 0.
    f=rng.standard_normal((T,NW,1));S=np.sign(np.sqrt(rho)*f+np.sqrt(1-rho)*rng.standard_normal((T,NW,M))).astype(np.int8)
    B=np.zeros((T,NW,M),np.float32)
    if w in("W1","W6"):B[:,:,:2]=.28
    if w=="W2":B[:,:,:4]=.12
    if w=="W3":
        rs=2/np.pi*np.arcsin(rho);B[:]=.05/(1+(M-1)*rs)
    if w=="W4":B[:]=.05
    if w=="W6":B[WU+NY:]=0
    if w=="W5":
        for j in range(2):
            cur=rng.integers(0,M,NW);p=1-.5**(1/NY)
            for t in range(T):
                ch=rng.random(NW)<p;cur=np.where(ch,rng.integers(0,M,NW),cur);B[t,np.arange(NW),cur]=.28
    y=(B*S).sum(2)+rng.standard_normal((T,NW));return S,y
desc={"W0":"no signal","W1":"2 of 40 rules at .28 forever","W2":"4 rules (b=.12 each), overlap .37","W3":"all 40 at .05, overlap .37","W4":"all 40 at .05, no overlap","W5":"2 good at .28, identity changes, half life 1y","W6":"2 at .28 that die after 1st real year"}
meth=["P0 pick best of paper year, keep","P1 equal vote","P2 best of last year, always trade","H1 hedge vote, always trade","H2 fixed-share hedge with cash","S1 shrunk regression, trade above line","S2 same, 1y memory","E1 e-value start + cusum stop","P0s P0 + cusum stop, repick best of last year"]
def run(w,seed):
    S,y=world(w,np.random.default_rng(seed));I=np.arange(NW)
    X=S*y[:,:,None]-cs            # net payoff in sigma units
    act=np.zeros((len(meth),T,NW),np.int8)
    cum=np.zeros((T+1,NW,M));np.cumsum(X,0,out=cum[1:])
    best0=cum[WU].argmax(1)
    eta=np.sqrt(2*np.log(M)/(Y*NY));lw=np.zeros((NW,M));lf=np.zeros((NW,M+1));lf[:,M]=0;al=1/NY
    A=[np.zeros((NW,M,M)) for _ in range(2)];b=[np.zeros((NW,M)) for _ in range(2)];n=[0.,0.];W=[np.zeros((NW,M)) for _ in range(2)]
    G=np.array([.15,.2,.28,.4])-cs;le=np.zeros((NW,M,4));on=np.full(NW,-1);cu=np.zeros(NW);d0=.2-cs;h=5.5
    pk=best0.copy();cp=np.zeros(NW);wait=np.zeros(NW,int)
    for t in range(T):
        st=S[t].astype(float);r=t>=WU
        if r:
            act[0,t]=S[t,I,best0];act[1,t]=np.sign(st.sum(1));act[2,t]=S[t,I,(cum[t]-cum[t-WU]).argmax(1)]
            wt=np.exp(lw-lw.max(1,keepdims=True));act[3,t]=np.sign((wt*st).sum(1))
            wf=np.exp(lf-lf.max(1,keepdims=True));wf/=wf.sum(1,keepdims=True);v=(wf[:,:M]*st).sum(1);act[4,t]=np.where(np.abs(v)>wf[:,M],np.sign(v),0)
            for k in range(2):
                m=(W[k]*st).sum(1)*s;act[5+k,t]=np.where(np.abs(m)>line,np.sign(m),0)
            act[7,t]=np.where(on>=0,S[t,I,np.maximum(on,0)],0);act[8,t]=np.where(wait>0,0,S[t,I,pk])
        x=X[t]
        lw+=eta*x;lf[:,:M]+=eta*x;p=np.exp(lf-lf.max(1,keepdims=True));p/=p.sum(1,keepdims=True);lf=np.log((1-al)*p+al/(M+1))
        for k,g in enumerate((1.,.5**(1/NY))):
            A[k]=A[k]*g if g<1 else A[k]
            b[k]=b[k]*g+st*y[t][:,None];n[k]=n[k]*g+1
        if t%50==49:
            Q=S[t-49:t+1].astype(float).transpose(1,0,2);QQ=Q.transpose(0,2,1)@Q
            A[0]+=QQ;A[1]+=QQ
            for k in range(2):
                z=b[k]/n[k];tau=np.maximum((z**2).mean(1)-1/n[k],1e-6)   # prior variance by moments
                # overlap: prior on coefficients, tau scaled down by mean square signal overlap is ignored (stated)
                W[k]=np.linalg.solve(A[k]+(1/tau)[:,None,None]*np.eye(M),b[k][:,:,None])[:,:,0]
        le+=G*x[:,:,None]-G**2/2
        # E1
        ev=np.log(np.exp(np.minimum(le,600)).mean(2));cand=ev.argmax(1);start=(on<0)&(ev[I,cand]>np.log(M/.05))
        xo=x[I,np.maximum(on,0)];cu=np.where(on>=0,np.maximum(0,cu-(d0*xo-d0*d0/2)),0)
        stop=(on>=0)&(cu>h)&r
        if stop.any(): le[stop]=0
        on=np.where(stop,-1,np.where(start,cand,on));cu=np.where(stop|start,0,cu)
        # P0s
        if r:
            a=wait==0;cp=np.where(a,np.maximum(0,cp-(d0*x[I,pk]-d0*d0/2)),0);sp=a&(cp>h);wait=np.where(sp,NY//2,np.maximum(wait-1,0))
            re=(wait==1);pk=np.where(re,(cum[t+1]-cum[max(t+1-NY,0)]).argmax(1),pk);cp=np.where(sp,0,cp)
    P=(act*y[None]-(act!=0)*cs)*s;P=P[:,WU:];eq=100+np.cumsum(P,1);dead=np.maximum.accumulate(eq<=0,1)
    end=np.where(dead[:,-1],0,eq[:,-1])-100;alive=~np.concatenate([np.zeros((len(meth),1,NW),bool),dead[:,:-1]],1)
    return end/Y,dead[:,-1],((act[:,WU:]!=0)&alive).sum(1)/Y
res={}
for w in desc:
    e,d,k=run(w,int(w[1])+100);res[w]=(e,d,k);print(f"\n{w} {desc[w]}  ({time.time()-t0:.0f}s)")
    for i,m in enumerate(meth):print(f"  {m:48s} ${e[i].mean():8.1f}/yr ±{e[i].std()/NW**.5:4.1f} ruin {d[i].mean():6.1%} trades/yr {k[i].mean():4.0f}",flush=True)
print("\nVERDICT")
for i in range(3,len(meth)):
    a=res["W0"][1][i].mean()<=.02 and res["W0"][0][i].mean()*Y>=-10;b_=all(res[w][1][i].mean()<=.02 for w in desc);n=0
    for w in("W1","W5","W6"):
        j=max((0,2),key=lambda j:res[w][0][j].mean());D=res[w][0][i]-res[w][0][j];n+=(D.mean()>2*D.std()/NW**.5) and res[w][0][i].mean()>=1.2*res[w][0][j].mean()
    print(f"  {meth[i]:48s} (i) {a} (ii) {b_} (iii) {n}/3 ->",'ADDS' if a and b_ and n>=2 else 'does not meet criterion')
