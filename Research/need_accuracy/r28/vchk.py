# reviewer check of V under conditions the four worlds leave out; synthetic only
import sys,numpy as np
sys.path.insert(0,"/home/dev-ai/trellis-test/probe_r28/t3")
import j_sim as S
Q,M=S.Q,S.M;DAY=1440;ND=2313
def world(g,k):
    if k in(1,3,4): return S.world(g,k)
    t,P=S.world(g,2 if k=="news" else 1);L=np.log(P[:4]);d=t//DAY;m=t%DAY;u,i=np.unique(d,return_inverse=True)
    if k=="news":
        f=np.ones(len(t));nd=g.random(len(u))<.15;cr=g.random(len(u))<.006;tm=g.choice([630,930,1200],len(u));q=nd[i]&(m>=tm[i])&(m<tm[i]+30);f[q]=3;f[cr[i]]*=4
        r=np.diff(L[3],prepend=L[0][0])*f;j=nd[i]&(m==tm[i]);r[j]+=g.standard_normal(j.sum())*25*2.4e-4;mo=np.r_[True,np.diff(t)>DAY];r[mo]+=g.standard_t(3,mo.sum())*8*2.4e-4
        p=np.cumsum(r);o=np.r_[0.,p[:-1]];hi=np.maximum(o,p)+(L[1]-np.maximum(L[0],L[3]))*f;lo=np.minimum(o,p)-(np.minimum(L[0],L[3])-L[2])*f;return t,np.vstack([1400*np.exp(np.stack([o,hi,lo,p])-p.mean()),np.round(P[4]*f)])
    sh=g.random(len(u))<.12;keep=(g.random(len(t))>.08)&~(sh[i]&(m>420));return t[keep],P[:,keep]
out={};
for k in [int(x) if x.isdigit() else x for x in sys.argv[1].split(",")]:
  for seed in range(int(sys.argv[2])):
    g=np.random.default_rng([77,seed,{1:1,3:3,4:4,"news":5,"thin":6}[k]]);t,P=world(g,k);G=M.signals(t,P);dec,sig,(X,way,vol)=G;a,zc,r=Q.fills(t,P[0],dec,15);u=vol*15**.5;kk=np.maximum(np.searchsorted(t,dec)-1,9000);p=np.log(P[3])
    ok=np.isfinite(r)&np.isfinite(u)&(u>0)&(np.searchsorted(t,dec)>27800);sd=(r[ok]/u[ok]).std()
    def zz(w,b=0): z=np.where(ok,(p[kk-b]-p[kk-w])/(vol*(w-b)**.5),0.);return np.clip(z/z[ok].std(),-4,4)
    z=zz(60);z5=zz(5);E=np.where(ok,u*sd,0.);y=np.where(ok,r,0.);ud=np.unique(t//DAY);n=min(ND,len(ud));keep=np.sort(g.permutation(ud)[:n]);ok&=np.isin(dec//DAY,keep);di=np.searchsorted(keep,dec//DAY).clip(0,n-1)
    C=[x for x in sig if x.endswith("หน้าต่าง 60") and x[2] in "ABCF" and "20%" in x];I=[np.flatnonzero(ok&(sig[x]!=0)&(Q.take(a,zc,ok&(sig[x]!=0)))) for x in C];hr=(dec%DAY)//60
    dv=np.bincount(di,np.where(ok,np.log(np.where(u>0,u,1)),0),n)/np.maximum(np.bincount(di,ok*1.,n),1);dv=np.exp(-(dv-np.median(dv)));us=(hr>=15)&(hr<20)
    def V(v):
        q=[]
        for x,i in zip(C,I): h=sig[x][i]*v[i];N=len(i);s=np.sqrt((v[i]**2).mean());me=h.mean()/s;b=3.45*np.sqrt((np.bincount(di[i],h,n)**2).sum())/N/s;q.append(N*((np.round(me+b,3)-np.round(me-b,3))/2/3.45)**2)
        return np.mean(q)
    add=lambda nm,v:out.setdefault((str(k),nm),[]).append(v)
    for _ in range(25):
        st=np.where(np.cumsum(g.random(n)<np.log(2)/10)%2,1.,-1.);on=np.cumsum(g.random(n)<np.where(np.arange(n)%2,.1,.1))%10<3;e=z*E*st[di];yr=y*(g.integers(0,2,len(y))*2-1)
        add("0 flip rows",V(yr));add("J .09",V(yr+.09*e));add("J .104",V(yr+.104*e));add("J .12",V(yr+.12*e));add("J .156",V(yr+.156*e))
        for ro in(.12,.156,.2): add(f"J {ro} on 30% of days",V(yr+ro*e*on[di]));add(f"J {ro} only 15-20h",V(yr+ro*e*us))
        s2=np.where(hr<13,1.,np.where(g.random(n)<.5,1.,-1.)[di]);add("J .12 sign splits at 13h",V(yr+.12*e*s2))
        w=dv/np.sqrt((dv**2).mean());add("J .12 weaker on volatile days",V(yr+.12*e*w[di]))
        ys=y*np.where(g.random()<.5,1,-1) if 0 else y
        add("real y none",V(ys));add("real y J .09",V(ys+.09*e))
        for c in(-.03,-.06): add(f"real y J .09 + 5min fade {c}",V(ys+.09*e+c*z5*E));add(f"real y 5min fade {c}",V(ys+c*z5*E))
        add("real y J .09 + fade60 -.03",V(ys+.09*e-.03*z*E))
for (k,nm),v in out.items(): v=np.array(v);print(f"{k:5}|{nm:34}|mean {v.mean():.3f} sd {v.std():.3f} lo2.5 {np.quantile(v,.025):.3f} |P<1.035 {np.mean(v<1.035):.3f} P<1.128 {np.mean(v<1.128):.3f}")
