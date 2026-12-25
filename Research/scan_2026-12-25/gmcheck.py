# HYPOTHETICAL trades only
import sys, numpy as np
sys.path.insert(0,sys.argv[1]); import goal_measure as G
from datetime import datetime,timedelta
def weekly(W,b,r,pw,rng):   # W: win prob per week -> pnl, low per week (sequential trades)
    x=np.where(rng.random((len(W),pw))<W[:,None],b*r,-r); c=np.cumsum(x,1)-x
    return x.sum(1),np.minimum((c-r-G.MARGIN).min(1),x.sum(1))
def regime(n,p,d,L,rng):    # persistent good/bad regimes, mean duration L weeks
    s=np.empty(n,int); s[0]=rng.integers(2); f=rng.random(n)<1/L
    for i in range(1,n): s[i]=1-s[i-1] if f[i] else s[i-1]
    return p+d*(2*s-1)
def truth(p,d,L,b,r,pw,N=4000):
    rng=np.random.default_rng(5);k=0
    for _ in range(N):
        a,l=weekly(regime(260,p,d,L,rng),b,r,pw,rng); k+=((100+np.cumsum(a)-a+l)<=0).any()
    return k/N
def rate(p,d,L,b,r,pw,n=468,reps=40):
    o=dict.fromkeys(("รอด","ไม่รอด","ยังบอกไม่ได้"),0)
    for s in range(reps):
        rng=np.random.default_rng(1000+s); a,l=weekly(regime(n,p,d,L,rng) if d else np.full(n,p),b,r,pw,rng)
        o[G.verdict(G.measure(a,l,n=1500,outer=80,inner=300))]+=1
    return o
sys.stdout.reconfigure(encoding="utf-8")
print("1 clustered regimes, 9y, 4/wk")
for p,d,L,b,r in ((.60,.10,26,1,5),(.60,.15,26,1,5),(.62,.15,26,1,5),(.47,.12,26,2,5),(.47,.15,26,2,5)):
    print(p,d,L,f"{b}:1 ${r}","true5y %.3f"%truth(p,d,L,b,r,4),rate(p,d,L,b,r,4),flush=True)
print("2 how good must it be, independent, other shapes")
for p,b,r,pw in ((.55,1,5,4),(.57,1,5,4),(.59,1,5,4),(.38,2,2,4),(.40,2,2,4),(.40,2,5,4),(.43,2,5,4),(.43,2,5,12),(.43,2,10,4),(.47,2,10,4)):
    print(p,f"{b}:1 ${r} {pw}/wk net {p*(1+b)-1:+.2f}R","true5y %.3f"%truth(p,0,1,b,r,pw),rate(p,0,1,b,r,pw),flush=True)
print("3 trade held over weekend overlapping next week")
t=datetime(2001,1,5,9); tr=[(t,t+timedelta(days=5),1,1.,60.,.01),(t+timedelta(days=4),t+timedelta(days=4,hours=2),1,1.,60.,.01)]
print("lows",G.weeks(tr,datetime(2001,1,1),datetime(2001,1,15))[1],"true combined",-(120+2*G.MARGIN))
print("4 capture counts losing trades")
a=datetime(2001,1,1); L=[(a+timedelta(days=7*i,hours=3+i%50),a+timedelta(days=7*i,hours=4+i%50),1,-5.,5.,.01) for i in range(100)]
print(G.capture(L,[(x[0],x[1],1) for x in L],a,a+timedelta(days=700)),"all trades lose")
