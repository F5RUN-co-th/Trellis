# minimal r (corr of signal with result) for survive (E e^{-thX}<=1 over chosen trades) AND >= $132.5/yr, slot every 5 min
import math,numpy as np
TH=math.log(50)/100;Y=132.5;N=252*23*12
z=np.linspace(0,5.5,1101);pz=2*np.exp(-z*z/2)/math.sqrt(2*math.pi)*(z[1]-z[0])
u=np.linspace(-3.5,3.5,71);pu=np.exp(-u*u/2);pu/=pu.sum()
def cell(r,med,v,cs):
    S=med*np.exp(v*u)[None,:,None];C=np.array([a for a,_ in cs])[None,None];W=pz[:,None,None]*pu[None,:,None]*np.array([b for _,b in cs])[None,None]
    mu=r*z[:,None,None]*S+0*C;S,C=np.broadcast_arrays(S+0*mu,C+0*mu);W=np.broadcast_to(W,mu.shape)
    return mu,S,C,W,mu-C,np.expm1(-TH*(mu-C)+TH*TH*S*S/2)
def ok(sel,net,e,W): return (W[sel]*net[sel]).sum()*N>=Y and (W[sel]*e[sel]).sum()<=0
def feas(r,how,med,v,cs):
    mu,S,C,W,net,e=cell(r,med,v,cs)
    if how=="CE": # knapsack: rank by net / max(e,0)
        base=(net>0)&(e<=0); 
        if not base.any(): return False
        x=(net>0)&(e>0);o=np.argsort(-(net[x]/e[x]));w=W[x][o];E=(W[base]*e[base]).sum()+np.cumsum(w*e[x][o]);G=(W[base]*net[base]).sum()+np.cumsum(w*net[x][o])
        k=(E<=0).sum();tot=(W[base]*net[base]).sum() if k==0 else G[k-1];return tot*N>=Y
    sc={"z":mu/S,"money":net,"net/S":net/S}[how]
    o=np.argsort(-sc.ravel());w=W.ravel()[o];G=np.cumsum(w*net.ravel()[o])*N;E=np.cumsum(w*e.ravel()[o])
    return bool(((G>=Y)&(E<=0)).any())
def need(*a):
    lo,hi=.0,.3
    for _ in range(13):
        m=(lo+hi)/2
        if feas(m,*a):hi=m
        else:lo=m
    return hi
sc={"c .39":[(.39,1)],"c .28":[(.28,1)],"c .39 +-: .27/.39/.47 (10/60/30%)":[(.27,.1),(.39,.6),(.47,.3)],".16/.28/.36 (10/60/30%)":[(.16,.1),(.28,.6),(.36,.3)],".16/.28/.36 (1/69/30%)":[(.16,.01),(.28,.69),(.36,.3)]}
for med in(2.35,2.6,4.47):
  for v in(0,.35,.5,.7):
    for k,cs in sc.items():
        if len(cs)>1 and (med!=2.6 or v not in(0,.5)):continue
        q=[need(h,med,v,cs) for h in("z","money","net/S","CE")];print("med",med,"dispersion",v,k," z %.4f money %.4f net/S %.4f CE %.4f"%tuple(q),"CE vs z %.0f%%, vs net/S %.0f%%"%(100*(q[3]/q[0]-1),100*(q[3]/q[2]-1)))
