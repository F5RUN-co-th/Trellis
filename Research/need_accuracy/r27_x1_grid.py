# SIMULATED. Re-run of fair.py worlds with BOTH sides tuned. Grid chosen on odd seeds, scored on even seeds. 335 trades/yr, year 1 warm-up.
# clock: signal decay multiplier x hold, score raw or /sigma(hold) · variance: decay multiplier x budget multiplier, score raw
import sys, time, numpy as np
sys.path.insert(0, '/home/dev-ai/trellis-test/probe_r27/s1')
import fair as F
from flow import ar, decay, T
from math import sqrt
MD=(.35,.6,1.,1.6); HH=(10,19,35,60); MV=(.5,1.,2.,4.)
def one(rng,w,dec,df):
    dp=F.world(rng,w,dec,df); P=np.cumsum(dp); r2=dp*dp; R=np.cumsum(r2); f=sqrt(1-w)
    e=lambda n: decay(np.full(T,1./n),r2)/n+1e-9
    e10=e(10); L=np.c_[np.ones(T),np.log(e10),np.log(e(60)),np.log(e(360))]; last=T-30000; idx=np.arange(T)
    XC={m:-decay(np.full(T,F.KAP*f*m),dp) for m in MD}; XV={m:-decay(F.KAP*f*m*np.minimum(e10,40.),dp) for m in MD}
    EC={h:idx+h for h in HH}; EV={v:np.maximum(np.minimum(np.searchsorted(R,R+F.V*v),T-1),idx+1) for v in MV}; out={}
    for y in range(1,9):
        lo,hi=y*F.Y,min((y+1)*F.Y,last); p0=lo-F.Y; sl=slice(p0,hi); n=int(round(335/F.YR)); jobs=[]
        for h in HH:
            g=np.arange(1500,lo-h-1,h); B=np.linalg.lstsq(L[g],np.log(R[g+h]-R[g]+1e-9),rcond=None)[0]; sg=np.exp(L[sl]@B/2)
            for m in MD: c=XC[m][sl]; jobs+=[(('C_raw',m,h),c,abs(c),EC[h]),(('C_norm',m,h),c,abs(c)/sg,EC[h])]
        for v in MV:
            for m in MD: c=XV[m][sl]; jobs.append((('VV_raw',m,v),c,abs(c),EV[v]))
        for k,d,s,E in jobs:
            ex=E[sl]-p0; t=np.array(F.pick(s,lo-p0,hi-p0,ex,F.calib(s,0,F.Y,ex,n)),int)
            if len(t): j=np.minimum(ex[t]+p0,T-1); out.setdefault(k,[]).append(np.sign(d[t])*(P[j]-P[t+p0])*F.U)
    r={}
    for k,o in out.items(): a=np.concatenate(o); r[k]=(a.mean()/sqrt((a*a).mean()),a.mean(),sqrt((a*a).mean()))
    return r
NS=int(sys.argv[1]); t0=time.time()
for nm in sys.argv[2].split(','):
    w,dec,df=F.WORLDS[nm]; RR=[one(np.random.default_rng([11,s,'B0 B1 B2 B6 M H'.split().index(nm)]),w,dec,df) for s in range(1,NS+1)]
    K=list(RR[0]); A=np.array([[r[k][0] for k in K] for r in RR]); D=np.array([[r[k][1:] for k in K] for r in RR]); tr,te=A[::2],A[1::2]
    q=lambda ks: max(ks,key=lambda k: tr[:,K.index(k)].mean()); ck=[k for k in K if k[0][0]=='C']; vk=[k for k in K if k[0]=='VV_raw']
    c1=q([k for k in ck if k[1:]==(1.,19)]); v1=('VV_raw',1.,1.); c2,v2=q(ck),q(vk)
    print('##',nm,'seeds',NS,'minutes %.1f'%((time.time()-t0)/60))
    for lab,v,c in (('as in fair.py',v1,c1),('clock tuned',v1,c2),('variance tuned',v2,c1),('both tuned',v2,c2)):
        a,b=te[:,K.index(v)],te[:,K.index(c)]; d=a-b; s=1.96*d.std(ddof=1)/sqrt(len(d)); i=K.index(v); j=K.index(c)
        print('  %-14s %s %.4f vs %s %.4f ratio %.3f diff %+.4f [%+.4f, %+.4f] | rms $%.2f vs $%.2f gross $%.3f vs $%.3f'%(lab,v,a.mean(),c,b.mean(),a.mean()/b.mean(),d.mean(),d.mean()-s,d.mean()+s,D[:,i,1].mean(),D[:,j,1].mean(),D[:,i,0].mean(),D[:,j,0].mean()))
    for ks in (ck,vk): print('  top5 all seeds:',' '.join('%s %.4f'%(k,A[:,K.index(k)].mean()) for k in sorted(ks,key=lambda k:-A[:,K.index(k)].mean())[:5]))
    sys.stdout.flush()
