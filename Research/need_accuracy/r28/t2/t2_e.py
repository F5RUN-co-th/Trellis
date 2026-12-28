"""T2-E one problem or two steps? 10 inputs, 110,000 training bars (about 5 years of 15 min), test 400,000, true rule linear, trade SD $4.5 median with log-spread .5, cost .39, 40 worlds per case.
Plain: least squares on sigma-scaled move, then trade top 1% of |forecast|. Two-step: same forecast, decision by money: m-c-theta/2*s^2>0. Two-step half: same with forecast shrunk (James-Stein).
Joint: weights trained directly on after-cost utility (1-exp(-theta P))/theta with a soft trade switch, started from least squares, step count chosen on a held-out fifth.
CRITERION fixed before run: joint ADDS if test CE per bar beats two-step half by >=20% and >2SE at any R in .03,.06,.10, and does not trade at a loss (CE<0 by >2SE) at R=0. World favours both equally: linear, known sigma."""
import numpy as np
print(__doc__);TH=np.log(50)/100;c=.39;d=10;N,NT=110000,400000
u=lambda P:(1-np.exp(-TH*np.clip(P,-60,60)))/TH
def data(rng,w,n):
    x=rng.standard_normal((n,d));sg=4.5*np.exp(.5*rng.standard_normal(n));return x,sg,x@w+rng.standard_normal(n)
def ev(w,D):
    x,sg,y=D;f=x@w;t=np.abs(f)*sg-c-TH/2*sg*sg>0;P=(np.sign(f)*y*sg-c)[t];return u(P).sum()/len(y),t.mean(),P.mean()/P.std()+0 if t.sum()>1 else 0
def joint(w0,D):
    x,sg,y=D;k=int(.8*len(y));w=w0*1.;best=(ev(w,(x[k:],sg[k:],y[k:]))[0],w);xx,ss,yy=x[:k],sg[:k],y[:k];m=np.zeros(d);v=np.zeros(d);tau=.3
    for i in range(1,151):
        f=xx@w;up=1/(1+np.exp(-np.clip((f*ss-c-TH/2*ss*ss)/tau,-50,50)));dn=1/(1+np.exp(-np.clip((-f*ss-c-TH/2*ss*ss)/tau,-50,50)))
        g=((u(yy*ss-c)*up*(1-up)-u(-yy*ss-c)*dn*(1-dn))*ss/tau)@xx/k
        m=.9*m+.1*g;v=.99*v+.01*g*g;w=w+.002*(m/(1-.9**i))/(np.sqrt(v/(1-.99**i))+1e-9)
        if i%10==0:
            e=ev(w,(x[k:],sg[k:],y[k:]))[0]
            if e>best[0]:best=(e,w.copy())
    return best[1]
for R in(0,.03,.06,.10):
    A=[]
    for sd in range(40):
        rng=np.random.default_rng(1000*int(R*100)+sd);w=rng.standard_normal(d);w*=R/np.linalg.norm(w);D=data(rng,w,N);T=data(rng,w,NT)
        b=np.linalg.lstsq(D[0],D[2],rcond=None)[0];js=max(0,1-(d-2)/N/(b@b));j=joint(b,D)
        x,sg,y=T;f=x@b;t=np.abs(f)>=np.quantile(np.abs(f),.99);P=np.sign(f)*y*sg-c
        A.append([u(P[t]).sum()/NT,ev(b,T)[0],ev(b*js,T)[0],ev(j,T)[0],ev(w,T)[0],t.mean(),ev(b,T)[1],ev(b*js,T)[1],ev(j,T)[1],ev(w,T)[1]])
    A=np.array(A)*[1e4]*1;A[:,5:]/=1e4;D=A[:,3]-A[:,2];se=lambda v:v.std()/len(v)**.5
    print(f"R {R}: CE per 10,000 bars $ plain {A[:,0].mean():+.1f} two-step {A[:,1].mean():+.1f} shrunk {A[:,2].mean():+.1f} joint {A[:,3].mean():+.1f} truth known {A[:,4].mean():+.1f} | joint-shrunk {D.mean():+.1f} ±{se(D):.1f} | share traded {np.round(A[:,5:].mean(0)*100,2)}% | "+("joint ADDS" if R and D.mean()>2*se(D) and A[:,3].mean()>1.2*max(A[:,2].mean(),1e-9) else ("joint loses at zero" if not R and A[:,3].mean()<-2*se(A[:,3]) else "joint does not add")),flush=True)
