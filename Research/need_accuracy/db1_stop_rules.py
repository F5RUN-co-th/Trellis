# Engineer เขียน (26 ธ.ค. 2026) · ราคาและไม้สังเคราะห์ทั้งหมด
"""s1 ปรับตัวแบบใหม่ (เพิ่มแรงดึงกลับ + ความหนาหาง) แล้วหาค่าเสียมากสุดของแต่ละกติกาเทียบกติกาที่ดีสุดในโลกเดียวกัน · ไม่อ่านราคาจริง"""
import sys,math,numpy as np
sys.dont_write_bytecode=True;sys.stdout.reconfigure(encoding='utf-8');sys.path.insert(0,"D:/workspace/Doc/T.me/R&D/Trellis/Scripts")
import goal_measure as gm
from multiprocessing import Pool
from scipy.signal import lfilter
KS=[1.5,2,2.5,3,3.5,4,5,6];REAL={5:[.410,.234,.145,.090,.060,.039,.020,.012],15:[.355,.196,.113,.070,.049,.033,.018,.011],30:[.326,.175,.103,.063,.039,.027,.012,.009]}
Q={5:(16.8,35.1,76.2,7.6,63.3,12.05),15:(29.1,60.8,131.9,12.2,94.4,17.6),30:(41.2,85.9,186.5,16.5,115.8,21.5)};ST=60
def base(h,p,PER,NW,seed=1):
    mu,s,th,df=p;N=PER*NW;g=np.random.default_rng([seed,h]);wk=np.repeat(g.normal(size=NW),PER);a=g.normal(size=N);z=math.sqrt(.5)*(wk+a)
    V=Q[h][0]/3*np.exp(.58*z+.10*(np.abs(z)>1.8)*z);S=np.exp(mu+s*g.normal(size=N));e=g.standard_t(df,(N,ST))/math.sqrt(df/(df-2)*ST)
    return V,(V*S)[:,None]*lfilter([1],[1,-(1-th)],e,axis=1)
def stats(V,P):
    X=np.abs(P).max(1);z=X/V;return [(z>=k).mean() for k in KS],np.median(X),np.quantile(X,.99),P[:,-1].std()
def sc(a):
    h,p=a;r,m,q,s=stats(*base(h,p,8,1500));return sum(math.log((x+3e-4)/y)**2 for x,y in zip(r,REAL[h]))+2*math.log(m/Q[h][3])**2+math.log(q/Q[h][4])**2+2*math.log(s/Q[h][5])**2
def drift(i):
    t=np.arange(ST);d=[np.ones(ST),np.exp(-t/10.),np.where(t<20,-1.,1.25)][i];return d/d.sum()
RULES=[('k',k,None) for k in(1.5,2,2.5,3)]+[('ตัดที่',2,c) for c in(5,10,15)]+[('ข้าม',2,c) for c in(10,15,20)]+[('ข้าม',3,c) for c in(10,15,20)]
def trade(P,V,price,r,PER,cost=.33):
    kind,k,c=r;u=price/1e4;sd=k*V*u;take=np.ones(len(V),bool)
    if kind=='ตัดที่':sd=np.minimum(sd,c)
    if kind=='ข้าม':take=sd<=c
    X=P*u;hit=X-cost/2<=-sd[:,None];f=hit.any(1);i=np.where(f,hit.argmax(1),ST-1);R=np.arange(len(V));q=X[R,i];lx=np.minimum.accumulate(X,1)[R,i]
    A=np.where(take,q-cost,0.).reshape(-1,PER);B=np.where(take,np.maximum(sd,-lx)+cost+price/gm.LEV,0.).reshape(-1,PER);cs=np.cumsum(A,1)
    return q[take],cs[:,-1],np.minimum((cs-A-B).min(1),cs[:,-1]),1-take.mean()
def job(a):
    h,p,PER,i,price=a;NW=3000;V,P0=base(h,p,PER,NW,5);D=np.cumsum(drift(i))[None]*(V/V.mean())[:,None]*P0[:,-1].std();IDX=gm.draw(np.random.default_rng(7),NW,260,2000,1);o=[]
    ru=lambda w,l:gm.paths(w,l,IDX)[0].mean()
    for r in RULES:
        q,w,l,sk=trade(P0+.25*D,V,price,r,PER);R=ru(w,l);lo,hi=0,1.
        for _ in range(8):
            m=(lo+hi)/2;_,w2,l2,_=trade(P0+m*D,V,price,r,PER);lo,hi=(lo,m) if ru(w2,l2)<.02 else (m,hi)
        o.append((q.mean()/q.std(),w.mean(),R,hi,sk))
    return a,o
if __name__=='__main__':
    g=np.random.default_rng(3);C=[(float(g.uniform(-.4,.6)),float(g.uniform(.15,.8)),float(g.uniform(0,.05)),float(g.choice([2.5,3,4,6]))) for _ in range(260)]
    with Pool(9) as pl:
        F={}
        for h in(5,15,30):
            v=pl.map(sc,[(h,c) for c in C],chunksize=8);F[h]=C[int(np.argmin(v))];V,P=base(h,F[h],8,6000,9);r,m,q,s=stats(V,P)
            print(f'ถือ {h} (mu,s,ดึงกลับ,df)=',[round(x,3) for x in F[h]]);print('   จำลอง '+' '.join(f'{x:.3f}' for x in r)+f' | กลาง {m:.1f} 99% {q:.1f} rms {s:.1f} | stop k3 {np.median(3*V):.1f}/{np.quantile(3*V,.9):.1f}/{np.quantile(3*V,.99):.1f}');print('   จริง   '+' '.join(f'{x:.3f}' for x in REAL[h])+f' | {Q[h]}')
        J=[(h,F[h],PER,i,p) for h in(5,15,30) for PER in(8,4) for i in(0,1,2) for p in(1400,2500,3500,4500)];O=dict(pl.map(job,J,chunksize=1))
    reg={r:[] for r in RULES}
    for h in(5,15,30):
        for PER in(8,4):
            for p in(1400,2500,3500,4500):
                Z=[O[(h,F[h],PER,i,p)] for i in(0,1,2)]
                print(f'ถือ {h} · {PER*52} ไม้/ปี · ${p} | g ดิบที่ต้องมีให้ล้าง<2% (แย่สุดใน 3 ทางคืน) · ล้างที่ g .25 แย่สุด · g หลัง stop แย่สุด · $/สัปดาห์กลาง · ข้าม')
                bst=[min(z[j][3] for j in range(len(RULES))) for z in Z]
                for j,r in enumerate(RULES):
                    reg[r].append(max(z[j][3]-b for z,b in zip(Z,bst)));print(f"   {r[0]} {r[1]}{'' if r[2] is None else ' $'+str(r[2])}: {max(z[j][3] for z in Z):.2f} · {max(z[j][2] for z in Z):.1%} · {min(z[j][0] for z in Z):.2f} · {sorted(z[j][1] for z in Z)[1]:.1f} · {Z[0][j][4]:.0%}")
    print('ค่าเสียสูงสุดของ g ที่ต้องมี เทียบกติกาดีสุดในโลกเดียวกัน: ทุกโลก | เฉพาะถือ 5 | 15 | 30')
    for r in RULES:v=np.array(reg[r]);print('  ',r,f'{v.max():.2f} | '+' | '.join(f'{v[i:i+8].max():.2f}' for i in(0,8,16)))
