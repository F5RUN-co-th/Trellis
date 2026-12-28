"""T2-F3 one frozen signal, one 0.01-lot trade per chance, 700 chances a year, $100, five years counted from day one (waiting on paper is counted as time). 4000 worlds per cell, same draws for every method.
WORLD: mean swing $4.5. 'plain' = constant swing, no shocks, no slip. 'rough' = calm (0.7x, ~107 trades) and wild (1.6x, ~35 trades) spells with the same overall swing, 0.3% of trades lose an extra $15-45, real fills worse than paper by the slip. The strength label is before cost, slip and shocks (shocks take $0.09 a trade = .02 of strength). All sizes are GUESSES, not measured on gold.
SIGNALS: 0 .10 .162 .20 .28 constant; dies = .28 then 0 at a uniform random time; fades = .28 falling linearly to 0 in year 5.
METHODS, all frozen before the run:
 N    no guard, real from day one
 L291 register 291: real once exp(theta*paper net) reaches 50 (paper gain $100), never stops
 E1   as in t2_b2 (start e>=800, stop cusum .2 vs cost, h=5.5)
 E1s  same but e>=20, because there is one rule, not 40
 S3s  S3 with one signal (prior not spread over 40), all else as in t2_b2
 G    start as E1s; stop when the live record favours strength 0 over .28 by h=3. h set from capital, not from results: expected loss while detecting = h/(.28^2/2)*$0.39 = about $30.
CRITERION fixed before run, judged in rough world, slip $0.10, for each cost: a guard PASSES if (i) upper 95% ruin bound <=2% for all seven signals and (ii) at .28 it keeps >=70% of N's dollars. Also printed: does it beat N in dollars at .28 and .20.
FAVOURS: no-guard is favoured by constant .28; guards are favoured by dies and by paper trades being free; .28 being G's design value favours G at .28; no broker margin stop, which favours all."""
import numpy as np,time,sys
print(__doc__,flush=True);t0=time.time();NW,NY,Y,s=4000,700,5,4.5;T=NY*Y;TH=np.log(50)/100
SG=["0",".10",".162",".20",".28","dies","fades"];MT=["N","L291","E1","E1s","S3s","G"]
def up(k,n=NW,z=1.96):p=k/n;return (p+z*z/2/n+z*(p*(1-p)/n+z*z/4/n/n)**.5)/(1+z*z/n)
def gen(sig,rough,rng):
    e=rng.standard_normal((T,NW));t=np.arange(T)[:,None]
    if sig=="dies":g=np.where(t<rng.random(NW)*T,.28,0.)
    elif sig=="fades":g=.28*(1-t/T)*np.ones(NW)
    else:g=np.full((T,NW),float(sig))
    if not rough:return g+e
    pw=.2462;w=rng.random(NW)<pw;v=np.empty((T,NW));a,b=1/35.,1/35.*pw/(1-pw);r=rng.random((T,NW))
    for i in range(T):w=np.where(w,r[i]>a,r[i]<b);v[i]=np.where(w,1.6,.7)
    return (g/.9216+e)*v-(rng.random((T,NW))<.003)*(15+30*rng.random((T,NW)))/s
def run(y,c,slip):
    cs=c/s;sl=slip/s;n=len(MT);eq=np.full((n,NW),100.);dead=np.zeros((n,NW),bool);cnt=np.zeros((n,NW));first=np.full((n,NW),-1);live=np.zeros((n,NW),bool);live[0]=True;first[0]=0
    H=np.array([.15,.2,.28,.4])-cs;H=H[H>0];le={2:np.zeros((NW,len(H))),3:np.zeros((NW,len(H))),5:np.zeros((NW,len(H)))};cu=np.zeros((n,NW));p291=np.zeros(NW);dd=.2-cs
    line=c+TH/2*s*s;A=b=N0=0.;b=np.zeros(NW);W=np.zeros(NW);gm=.5**(1/NY);G=np.array([.05,.1,.2,.35]);R=np.zeros((NW,4))
    for t in range(T):
        x=y[t]-cs;xr=x-sl;want=W*s>line
        tr=live&~dead;tr[4]&=want;eq+=np.where(tr,xr*s,0);cnt+=tr;dead|=eq<=0
        # L291
        p291+=x*s;live[1]|=p291>=100
        for k,th in((2,800.),(3,20.),(5,20.)):
            L=live[k];o=np.where(L,xr,x);le[k]+=H*o[:,None]-H*H/2
            z=(dd*o-dd*dd/2) if k!=5 else .28*(o+cs)-.0392
            cu[k]=np.where(L,np.maximum(0,cu[k]-z),0);stop=L&(cu[k]>(5.5 if k!=5 else 3.));go=~L&(np.exp(np.minimum(le[k],600)).mean(1)>=th)
            le[k][stop]=0;cu[k]=np.where(stop,0,cu[k]);live[k]=(L&~stop)|go
        L=live[4];o=np.where(L,xr,x);R=np.where(want[:,None],np.minimum((1+R)*np.exp(np.minimum(G*o[:,None]-G*G/2,50)),1e200),R)
        cu[4]=np.where(L&want,np.maximum(0,cu[4]-(.1*o-.005)),cu[4]);stop=L&(cu[4]>3);go=~L&(R.mean(1)>2000);R[stop]=0;cu[4]=np.where(stop|go,0,cu[4]);live[4]=(L&~stop)|go
        b=b*gm+y[t];N0=N0*gm+1
        if t%50==49:z=b/N0;tau=np.maximum(z*z-1/N0,1e-6);W=b/(N0+1/tau)
        first=np.where((first<0)&live,t+1,first)
    eq=np.where(dead,0,eq);return eq,dead,cnt,first
sm={}
for c in(.39,.28):
    for env,slip in(("plain",0.),("rough",.05),("rough",.10),("rough",.15)):
        print(f"\n=== cost ${c} | {env} slip ${slip:.2f} ({time.time()-t0:.0f}s)\n signal method  ruin (upper95)   $/yr   ±2SE  trades/yr  ever real  median wait y  worst $")
        for i,sg in enumerate(SG):
            y=gen(sg,env=="rough",np.random.default_rng(7000+i));eq,d,cn,f=run(y,c,slip);P=(eq-100)/Y
            for m,nm in enumerate(MT):
                k=int(d[m].sum());sm[c,env,slip,sg,nm]=(up(k),P[m].mean());o=f[m]>=0
                print(f" {sg:6s} {nm:5s} {k/NW:7.2%} ({up(k):6.2%}) {P[m].mean():8.1f} {2*P[m].std()/NW**.5:6.1f} {cn[m].mean()/Y:7.0f} {o.mean():9.1%} {np.median(f[m][o])/NY if o.any() else float('nan'):10.2f} {eq[m].min()-100:+10.0f}",flush=True)
print("\nVERDICT (criterion above); other environments shown for information")
for c in(.39,.28):
    for env,slip in(("plain",0.),("rough",.05),("rough",.10),("rough",.15)):
        for nm in MT:
            bad=[f"{g}:{sm[c,env,slip,g,nm][0]:.1%}" for g in SG if sm[c,env,slip,g,nm][0]>.02];n28,m28=sm[c,env,slip,".28","N"][1],sm[c,env,slip,".28",nm][1]
            beat=[g for g in(".28",".20") if nm!="N" and sm[c,env,slip,g,nm][1]>sm[c,env,slip,g,"N"][1]]
            print(f" ${c} {env} slip {slip:.2f} {nm:5s} ruin too high in {bad} | keeps {m28/n28:.0%} at .28 | beats N in dollars at {beat} -> {'PASS' if not bad and m28>=.7*n28 else 'FAIL'}{' <== judged' if (env,slip)==('rough',.10) else ''}")
print(f"done {time.time()-t0:.0f}s")
