import csv,sys,numpy as np
# recompute of CONSERV independent of edge_bar_mc: vectorised, winner-scaled IID only (the binding corner near 2%) · usage: askstop_ruin_seeds.py <day facts csv>
F=sys.argv[1]
r=[x for x in csv.DictReader(l for l in open(F,encoding='utf-8') if not l.startswith('#')) if x['traded']=='1']
p=np.array([float(x['pnl']) for x in r]);R=np.array([float(x['R']) for x in r]);n=len(p);H=int(n/9*5)
def ws(t):
    w=p>0;k=(t*n-p[~w].sum())/p[w].sum();q=p.copy();q[w]*=k;return q
def pr(q,seed,nb=20000):
    g=np.random.default_rng(seed);h=0
    for a in range(0,nb,1000):
        i=g.integers(0,n,(1000,H));s=q[i];c=100+np.cumsum(s,1)-s
        h+=((c-R[i]).min(1)<=1.30).sum()
    return h/nb
print('n',n,'mean %.4f'%p.mean(),'H',H)
sd=list(range(11,31));T=[1.75,1.9,2.0,2.1,2.25,2.5]
M=np.array([[pr(ws(t),s) for t in T] for s in sd])*100
for j,t in enumerate(T): print(f'${t:.2f} = {t/p.mean():.1f}x  mean {M[:,j].mean():.3f}%  sd {M[:,j].std(ddof=1):.3f}  range {M[:,j].min():.2f}-{M[:,j].max():.2f}  seeds<2%: {(M[:,j]<2).sum()}/{len(sd)}')
X=[np.interp(np.log(2),np.log(m)[::-1],T[::-1]) for m in M]
print('crossing $ mean %.3f range %.2f-%.2f = %.2fx (%.2f-%.2f)'%(np.mean(X),min(X),max(X),np.mean(X)/p.mean(),min(X)/p.mean(),max(X)/p.mean()))
