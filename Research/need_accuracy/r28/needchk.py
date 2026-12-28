# reviewer check: r needed with stronger groups than 5%; same filter as j_need.py ranking B and A
import sys,numpy as np
sys.path.insert(0,"/home/dev-ai/trellis-test/probe_r28/t3")
import j_sim as S
DAY=1440;RS=(.07,.08,.09,.10,.12);G={}
def line(s,n,c): return (max(c+.01956*s*s,132.5/n+c)+1.645*s/np.sqrt(8*n))/s
for w in(1,2,3):
  for seed in range(4):
    g0=np.random.default_rng([30,w,seed]);t,P=S.world(g0,w);p=np.log(P[3]);o=np.log(P[0]);r1=np.diff(p,prepend=p[0]);s2=np.cumsum(np.r_[0.,r1*r1]);d=t//DAY;i=np.flatnonzero((t%15==14)&(np.arange(len(t))>3000));i=i[i+16<len(t)];i=i[d[i+16]==d[i]]
    u=np.sqrt((s2[i+1]-s2[i+1-DAY])/DAY*15);q=np.sqrt((s2[i+1]-s2[i-59])/60*15);z=(p[i]-p[i-60])/u;z=np.clip(z/z.std(),-4,4);y=o[i+16]-o[i+1];sd=(y/u).std();_,di=np.unique(d[i],return_inverse=True);n=di.max()+1;f=np.searchsorted(di,np.arange(n+1))
    for h in(10,40,60,250):
      k=np.log(2)/h
      for r in RS:
        st=np.where(np.cumsum(g0.random(n)<k)%2,1.,-1.);v=y+r*st[di]*z*u*sd;inc=2*r*np.clip(z*v/(q*sd),-9,9);L=0.;T=np.zeros(len(y))
        for j in range(n):
            a,b=f[j],f[j+1];m=1/(1+np.exp(-L));m=m*(1-k)+(1-m)*k;L=np.log(m/(1-m));c=np.cumsum(inc[a:b]);T[a:b]=np.tanh((L+np.r_[0.,c[:-1]])/2);L=np.clip(L+c[-1],-30,30)
        for nm,x in(("A",T*z),("B",T*z*u/q)):
          for top in(.10,.05,.02,.01): e=np.abs(x)>=np.quantile(np.abs(x),1-top);b=np.sign(x[e])*v[e];s=np.sqrt((b*b).mean());G.setdefault((nm,h,r,top),[]).append((b.mean()/s,s/np.sqrt((y*y).mean()),e.sum()/(n/257),w))
# dollar swing: scale so that the plain 5% ranking A group has 4.88 dollars, as in lines (11.8 bp x 413)
for nm in "AB":
  for top in(.10,.05,.02,.01):
    for h in(10,40,60,250):
      R=[]
      ref=np.mean([x[1] for x in G["A",h,.09,.05]])
      for r in RS:
        x=np.array(G[nm,h,r,top]);sg=4.88*x[:,1].mean()/ref;nn=x[:,2].mean();R.append(f"r {r:.2f} g {x[:,0].mean():.3f} (best world {max(x[x[:,3]==w,0].mean() for w in(1,2,3)):.3f})")
      print(nm,f"top {top:.0%} H {h} swing ${sg:.2f} n/yr {nn:.0f} line .39 {line(sg,nn,.39):.3f} .28 {line(sg,nn,.28):.3f} | "+" ; ".join(R))
