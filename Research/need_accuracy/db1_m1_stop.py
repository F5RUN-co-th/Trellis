# Engineer เขียน (26 ธ.ค. 2026) · ราคาและไม้สังเคราะห์ทั้งหมด · Claude รันซ้ำตรง · ผล = db1_m1_stop.out
import sys,io,math,contextlib,numpy as np
sys.dont_write_bytecode=True;sys.stdout.reconfigure(encoding='utf-8');R="D:/workspace/Doc/T.me/R&D/Trellis/";sys.path[:0]=[R+"Research/need_accuracy",R+"Scripts"]
import r3_drift_blind as z,r3_drift_sim as m,r3_drift_worlds as w,goal_measure as gm
from multiprocessing import Pool
def Tm(r,H=5,V=25):
    o=np.ones(len(r));v=m.ew(r*r,V)/m.ew(o,V);T=m.ew(r,H)/m.ew(o,H)/np.sqrt(np.maximum(v,1e-12))*math.sqrt(2*H);T[:V]=0;return T
def cross(A,cut,give):
    out=[];i=0
    while True:
        q=np.flatnonzero(A[i:]>cut)
        if not len(q):return out
        j=i+q[0];b=np.flatnonzero(A[j:]<1);e=j+b[0] if len(b) else len(A);f=np.flatnonzero(A[j:e]<=np.maximum.accumulate(A[j:e])-give)
        if len(f):out.append(j+f[0])
        i=e
        if i>=len(A):return out
def m1(a):
    k,S=a;g=np.random.default_rng([5,k]);C={};n5=0
    def add(nm,h,v):C.setdefault((nm,h),[]).append(v)
    for _ in range(S):
        r=w.world(g,*w.W[k]);x=np.concatenate([[0],np.cumsum(r)]);T=m.tstat(r);e5=[]
        for j,s in m.first(T,1.):
            e5.append(j+2)
            for h in (60,180,360):
                if j+2+h<=m.N:add('5 วินาที',h,-s*(x[j+2+h]-x[j+2]))
        y=x[::12];U=Tm(np.diff(y))
        for cut in(4.,3.5,3.):
            for j in cross(abs(U),cut,1.):
                i=(j+1)*12+1;s=np.sign(U[j])
                for h in (60,180,360):
                    if i+h<=m.N:add(f'M1 >{cut}',h,-s*(x[i+h]-x[i]))
                if cut==3.5:add('ตรงกัน',0,any(abs(i-q)<=24 for q in e5))
    return k,{q:(np.mean(v)/np.std(v) if q[1] else np.mean(v),len(v)/S*257) for q,v in C.items()}
if __name__=='__main__':
    print('== สัญญาณรายนาทีเทียบ 5 วินาที (โลกสังเคราะห์ 1200 วัน) g 5/15/30 และครั้ง/ปี')
    with Pool(7) as p:
        for k,C in p.map(m1,[(k,1200) for k in range(7)],chunksize=1):
            print(k,' | '.join(f"{nm}: "+'/'.join(f'{C[nm,h][0]:+.2f}' for h in(60,180,360))+f" n{C[nm,60][1]:.0f}" for nm in('5 วินาที','M1 >4.0','M1 >3.5','M1 >3.0')),f"ใกล้กัน {C['ตรงกัน',0][0]:.0%}")
    # stop: ไม้สมมติ sigma ที่ราคาจริง, การคืนตัวแบบเลขชี้กำลัง, หางหนา + ความผันผวนไม่เท่ากัน
    g=np.random.default_rng(3);n=60000;st=60
    print('== ผลของ stop k: (กำไร/แกว่งก่อนต้นทุนหลังมี stop, ถูกชน) sigma ถือ=1 กำไรจริง g=.25')
    lam=np.exp(.5*g.normal(size=n)-.125);e=g.standard_t(4,(n,st))/math.sqrt(2)/math.sqrt(st)*lam[:,None]
    for nm,t in(('คืนสม่ำเสมอ',None),('คืนเร็ว',10.)):
        d=np.ones(st) if t is None else np.exp(-np.arange(st)/t);p=np.cumsum(e+.27*d/d.sum()*lam[:,None],1)
        o=[]
        for K in(1,1.5,2,2.5,3,4,6):
            hit=(p<=-K*lam[:,None]);f=hit.any(1);q=np.where(f,p[np.arange(n),hit.argmax(1)],p[:,-1]);o.append((K,q,f.mean(),lam*K))
            print(f'  {nm} k{K}: g {q.mean()/q.std():.3f} ชน {f.mean():.1%} สองฝั่ง {(abs(p).max(1)>=K*lam).mean():.1%}',end='')
        print()
        if t is None:
            print('== goal_measure: ขอบบนโอกาสล้าง 5 ปี (โอกาสจุด) ตาม sigma$ และ k · 411 ไม้/ปี ต้นทุน .30 margin 1.75 · g ก่อนต้นทุน .25')
            for sg in(4.3,6.3,8.5):
                L=[]
                for K,q,f,s in o:
                    if K in(1.5,2,3,4,6):
                        W=468;c=8;i=g.integers(0,n,(W,c));pn=q[i]*sg-.3;wo=np.maximum(s[i]*sg+.3,-pn);cs=np.cumsum(pn,1);lo=np.minimum((cs-pn-wo-1.75).min(1),cs[:,-1]);r=gm.paths(cs[:,-1],lo,gm.draw(g,W,260,8000,1))[0].mean();r0=gm.paths(cs[:,-1],np.minimum(cs.min(1),0),gm.draw(g,W,260,8000,1))[0].mean();L.append(f'k{K} {r:.1%} (ไม่คิดแตะ {r0:.1%}) stop กลาง ${np.median(s)*sg:.0f} 99% ${np.quantile(s,.99)*sg:.0f}')
                print(f'  sigma ${sg}: '+' · '.join(L))
