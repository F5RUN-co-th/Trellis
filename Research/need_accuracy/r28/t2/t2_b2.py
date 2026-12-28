"""T2-B2 second run, new random worlds. Reason (after seeing run 1): S2 (shrunk regression, 1 year memory) kept W0 safe but was ruined 19.5% in W3. New method S3 = S2 stays on paper; real money only while S2's own paper record beats cost (restarting e-value, threshold 2000 signals), back to paper by cusum.
CRITERION fixed before this run: S3 ADDS if (i) no-signal ruin<=2% and loss<=$10 over 5y, (ii) ruin<=2% in every world including one rule at .05,.10,.162,.20,.28, (iii) in W5 and W6 mean $/yr >=1.2 x the better of P0 and P2 and >2SE. Also reported against S2. 400 worlds. Favourable: gaussian, iid, true rule is in the list, paper fills equal real fills."""
import re,numpy as np,time
src=open('t2_b.py',encoding='utf8').read();src=src[src.index('import numpy'):src.index('desc=')].replace('print(__doc__);','');exec(src);print(__doc__)
base=world
def world2(w,rng):
    if w[0]=="W":return base(w,rng)
    g=float(w[1:]);S=np.sign(rng.standard_normal((T,NW,M))).astype(np.int8);return S,g*S[:,:,0]+rng.standard_normal((T,NW))
nm=["P0 best of paper year, keep","P2 best of last year","S2 shrunk, 1y memory","S3 S2 + own paper record gate","E1 e-value per rule + stop"]
def run(w,seed):
    S,y=world2(w,np.random.default_rng(seed));I=np.arange(NW);X=S*y[:,:,None]-cs;cum=np.zeros((T+1,NW,M));np.cumsum(X,0,out=cum[1:]);best0=cum[WU].argmax(1)
    act=np.zeros((5,T,NW),np.int8);A=np.zeros((NW,M,M));b=np.zeros((NW,M));n=0.;W=np.zeros((NW,M));gm=.5**(1/NY)
    G=np.array([.05,.1,.2,.35]);R=np.zeros((NW,4));live=np.zeros(NW,bool);cu=np.zeros(NW);d0=.1;first=np.full(NW,-1)
    H=np.array([.15,.2,.28,.4])-cs;le=np.zeros((NW,M,4));on=np.full(NW,-1);ce=np.zeros(NW);dd=.2-cs
    for t in range(T):
        st=S[t].astype(float);m=(W*st).sum(1)*s;a=np.where(np.abs(m)>line,np.sign(m),0)
        act[0,t]=S[t,I,best0];act[1,t]=S[t,I,(cum[t]-cum[max(t-NY,0)]).argmax(1)];act[2,t]=a;act[3,t]=np.where(live,a,0);act[4,t]=np.where(on>=0,S[t,I,np.maximum(on,0)],0)
        u=a!=0;x=a*y[t]-cs
        R=np.where(u[:,None],(1+R)*np.exp(np.minimum(G*x[:,None]-G**2/2,50)),R);R=np.minimum(R,1e200)
        cu=np.where(live&u,np.maximum(0,cu-(d0*x-d0*d0/2)),cu);stop=live&(cu>3);go=~live&(R.mean(1)>2000)
        first=np.where(go&(first<0),t,first);R[stop]=0;cu=np.where(stop|go,0,cu);live=(live&~stop)|go
        b=b*gm+st*y[t][:,None];n=n*gm+1;A*=gm
        if t%50==49:
            Q=S[t-49:t+1].astype(float).transpose(1,0,2);A+=Q.transpose(0,2,1)@Q;z=b/n;tau=np.maximum((z**2).mean(1)-1/n,1e-6);W=np.linalg.solve(A+(1/tau)[:,None,None]*np.eye(M),b[:,:,None])[:,:,0]
        le+=H*X[t][:,:,None]-H**2/2;ev=np.log(np.exp(np.minimum(le,600)).mean(2));cand=ev.argmax(1);start=(on<0)&(ev[I,cand]>np.log(M/.05))
        ce=np.where(on>=0,np.maximum(0,ce-(dd*X[t][I,np.maximum(on,0)]-dd*dd/2)),0);sp=(on>=0)&(ce>5.5)&(t>=WU)
        if sp.any():le[sp]=0
        on=np.where(sp,-1,np.where(start,cand,on))
    P=((act*y[None]-(act!=0)*cs)*s)[:,WU:];eq=100+np.cumsum(P,1);dead=np.maximum.accumulate(eq<=0,1);end=np.where(dead[:,-1],0,eq[:,-1])-100
    al=~np.concatenate([np.zeros((5,1,NW),bool),dead[:,:-1]],1);return end/Y,dead[:,-1],((act[:,WU:]!=0)&al).sum(1)/Y,first
D={"W0":"no signal","g0.05":"one rule .05","g0.10":"one rule .10","g0.162":"one rule .162","g0.20":"one rule .20","g0.28":"one rule .28","W2":"4 overlapping rules .12","W3":"40 rules .05 overlap .37","W4":"40 rules .05 none","W5":"good rules change, half life 1y","W6":"good rules die after 1st real year"};res={}
for k,w in enumerate(D):
    e,d,q,f=res[w]=run(w,900+k);print(f"\n{w} {D[w]} | S3 went live in {(f>=0).mean():.0%} of worlds, median start {np.median(f[f>=0])/NY if (f>=0).any() else float('nan'):.2f}y from day one")
    for i,m in enumerate(nm):print(f"  {m:34s} ${e[i].mean():7.1f}/yr ±{e[i].std()/20:4.1f} ruin {d[i].mean():6.1%} trades/yr {q[i].mean():4.0f} worst world {e[i].min()*Y:+.0f}",flush=True)
for i in(2,3,4):
    a=res["W0"][1][i].mean()<=.02 and res["W0"][0][i].mean()*Y>=-10;bb=[w for w in D if res[w][1][i].mean()>.02];n=0
    for w in("W5","W6"):
        j=max((0,1),key=lambda j:res[w][0][j].mean());d=res[w][0][i]-res[w][0][j];n+=d.mean()>2*d.std()/20 and res[w][0][i].mean()>=1.2*res[w][0][j].mean()
    print(nm[i],"(i)",a,"(ii) fails in",bb,"(iii)",n,"/2 ->","ADDS" if a and not bb and n==2 else "does not meet criterion")
