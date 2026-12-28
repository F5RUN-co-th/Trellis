"""s2_sim - gate mix on simulated prices. No real prices are read.
usage: s2_sim.py test | run <world> <r> <p> <seed0> <n>"""
import sys, numpy as np
B,DY=60,250; Y0,YT,YV=1,5.25,3.5; D0=int(DY*Y0); DT=int(DY*(Y0+YT)); ND=int(DY*(Y0+YT+YV)); COST=.39; DOL=12e-4*4132.477
def ma(x,k): c=np.cumsum(np.r_[0.,x]); i=np.arange(1,len(x)+1); return (c[i]-c[np.maximum(i-k,0)])/np.minimum(i,k)
def world(kind,r,p,seed):
    """15 minute bars, 60 per day. yen residual u leads gold by one bar. gate = gold itself still over its last 4 bars (miss: 3 bars)"""
    g=np.random.default_rng(seed); n=ND*B; dv=np.zeros(ND); q=g.standard_normal(ND)
    for i in range(1,ND): dv[i]=.95*dv[i-1]+.11*q[i]
    lv=np.zeros(n); q=g.standard_normal(n)
    for i in range(1,n): lv[i]=.8*lv[i-1]+.18*q[i]
    tod=np.tile(np.exp(.35*np.cos(np.arange(B)/B*2*np.pi)),ND); sig=np.exp(np.repeat(dv,B)+lv)*tod
    e=g.standard_t(5,n)/np.sqrt(5/3); u=g.standard_t(5,n)/np.sqrt(5/3); yv=np.exp(.6*np.repeat(dv,B)+.2*g.standard_normal(n))*tod
    L=3 if kind=="miss" else 4; still=np.zeros(n,bool); z=e.copy()
    c=np.abs(np.convolve(e,np.ones(L))[:n]); thr=np.quantile(c,p)
    if kind in ("gate","miss","fade"):
        b=r/p; S=0.
        for i in range(n):
            if i and still[i-1] and not (kind=="fade" and i>=DT*B): z[i]+=b*u[i-1]
            S+=z[i]-(z[i-L] if i>=L else 0.); still[i]=abs(S)<thr
    elif kind=="noise": still=c<thr; z[1:]=z[1:]*np.where(still[:-1],2.,1.)+r*u[:-1]      # same slope everywhere, noise doubles in the still state
    elif kind=="avg": still=c<thr; z[1:]+=r*u[:-1]
    else: assert kind=="null"
    return z*sig, (-.29*z+np.sqrt(1-.29**2)*u)*yv, still
def build(G,F):
    """all from past prices only: signal s, next bar y in own past volatility, state variables"""
    n=len(G); vg=np.sqrt(ma(G*G,B*5)); vy=np.sqrt(ma(F*F,B*5)); g1=G/np.r_[vg[0],vg[:-1]]; f1=F/np.r_[vy[0],vy[:-1]]
    beta=ma(g1*f1,B*60)/ma(g1*g1,B*60); s=np.clip(f1-beta*g1,-6,6); s[:B]=1e-6; s=s/np.sqrt(ma(s*s,B*60)); y=np.clip(np.r_[G[1:],0]/vg,-8,8)
    R=lambda x,k: ma(x,k)*k**.5; X={}
    for k in (1,2,4,8,16,60): X[f"|gold {k}|"]=np.abs(R(g1,k))
    for k in (1,4,16): X[f"|yen {k}|"]=np.abs(R(f1,k))
    for k in (4,16,60): X[f"gold {k}"]=R(g1,k); X[f"agree {k}"]=R(g1,k)*np.sign(s)
    for k in (4,16,60): X[f"vol gold {k}"]=np.sqrt(ma(g1*g1,k)); X[f"vol yen {k}"]=np.sqrt(ma(f1*f1,k))
    X["|s|"]=np.abs(s); X["corr 60"]=ma(g1*f1,60); X["day vol"]=np.log(vg)-.5*np.log(ma(G*G,B*60))
    d=G.reshape(-1,B).cumsum(1).ravel(); X["|day move|"]=np.abs(d)/vg; X["day move agree"]=d/vg*np.sign(s); X["hour"]=np.tile(np.arange(B),n//B)+.0
    return s,y,vg,X
def gates(X):
    """each variable, both ends, share .5 .2 .1 .05; cut taken from the previous 250 days"""
    N,A=[],[]
    for k,x in X.items():
        o={}
        for d in range(D0,ND,DY):
            q=np.quantile(x[(d-DY)*B:d*B],[.05,.1,.2,.5,.8,.9,.95]); v=x[d*B:min(d+DY,ND)*B]
            for nm,c,lo in (("<5%",q[0],1),("<10%",q[1],1),("<20%",q[2],1),("<50%",q[3],1),(">80%",q[4],0),(">90%",q[5],0),(">95%",q[6],0)): o.setdefault(nm,[]).append(v<c if lo else v>=c)
        for nm,v in o.items(): N.append(k+nm); A.append(np.concatenate(v))
    return N,np.array(A,dtype=np.float32)
def tint(s,y,A):
    """t of (slope inside - average slope), whole days as units; main slope removed first"""
    n=len(s)//B*B; s,y,A=s[:n],y[:n],A[:,:n]; b=(s*y).sum()/(s*s).sum(); e=s*(y-b*s); w=(A@(s*s).astype(np.float32))/(s*s).sum()
    U=(A*e.astype(np.float32)).reshape(len(A),-1,B).sum(2)-w[:,None]*e.reshape(-1,B).sum(1)[None]
    return U.sum(1)/np.sqrt((U**2).sum(1)+1e-9),b
def one(kind,r,p,seed):
    G,F,on=world(kind,r,p,seed); s,y,vg,X=build(G,F); N,A=gates(X); i=slice(D0*B,None); s,y,vg,on=s[i],y[i],vg[i],on[i]; m=(DT-D0)*B; last=len(s)-1
    t,b=tint(s[:m],y[:m],A[:,:m]); j=int(np.abs(t).argmax()); t2=tint(s[m:last],y[m:last],A[j:j+1,m:last])[0][0]*np.sign(t[j])
    a=A[j]>0; tr=np.arange(len(s))<m; sl=lambda q: (s[q]*y[q]).sum()/(s[q]**2).sum(); b1,b0=sl(a&tr),sl(~a&tr)
    f=np.where(a,b1,b0)*s; dol=y*vg/vg.mean()*DOL; out=[]
    for q in (.01,.02):
        c=np.quantile(np.abs(f[:m]),1-q); k=np.where(np.abs(f[m:last])>=c)[0]+m; z=np.sign(f[k])*y[k]; dd=np.sign(f[k])*dol[k]
        out+=[len(k)/YV, z.mean()/z.std() if len(k)>9 else 0., dd.mean()-COST, dd.std()]
    c=np.quantile(np.abs(s[:m]),.99); k=np.where(np.abs(s[m:last])>=c)[0]+m; z=np.sign(b)*np.sign(s[k])*y[k]
    return [abs(t[j]),t2,np.corrcoef(a[:m],on[:m])[0,1],sl(np.arange(len(s))<last),b1,b0,*out,z.mean()/z.std()],N[j],len(N)
if __name__=="__main__":
    a=sys.argv[1:]
    if a[0]=="test":
        G,F,on=world("gate",.0138,.1,7); s,y,vg,X=build(G,F); c=(D0+50)*B; G2,F2=G.copy(),F.copy(); G2[c:]*=3; F2[c:]*=-2; s2,y2,v2,X2=build(G2,F2)
        ok=[bool(np.allclose(s[:c],s2[:c])),bool(np.allclose(vg[:c],v2[:c])),all(np.allclose(X[k][:c],X2[k][:c]) for k in X)]
        big,nm,M=one("gate",.05,.1,8); ok+=[bool(big[0]>8),nm.startswith("|gold 4|") and bool(big[2]>.3)]; nn=[one("null",0,.1,q)[0][3] for q in range(20,26)]; ok.append(bool(abs(np.mean(nn))<.004))
        print("forms",M,"share on",round(on.mean(),3),"best",nm,np.round(big,3),"SELFTEST","PASS" if all(ok) else "FAIL",ok)
    else:
        k,r,p,s0,n=a[1],float(a[2]),float(a[3]),int(a[4]),int(a[5])
        for q in range(s0,s0+n): v,nm,M=one(k,r,p,q); print(f"R|{k}|{r}|{p}|{q}|{M}|{nm}|"+"|".join(f"{x:.4f}" for x in v),flush=True)
