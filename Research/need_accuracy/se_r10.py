"""ตรวจ r10 แยก · อ่าน in1_test.out เท่านั้น + ราคาสุ่ม"""
import re,sys,math
from collections import defaultdict
from statistics import NormalDist,median
import numpy as np
sys.stdout.reconfigure(encoding="utf-8");Z=NormalDist();P=4132.477;K=.39;Y=132.5;CR=4.17
def ruin(m,s,n,C=100.):a=s*math.sqrt(n);return Z.cdf((-C-m*n)/a)+math.exp(max(-700.,min(700.,-2*C*m/s**2)))*Z.cdf((-C+m*n)/a)
def bis(f,a,b,k=50):
    for _ in range(k):
        c=(a+b)/2
        if f(c):b=c
        else:a=c
    return b
def surv(s,n):return bis(lambda c:ruin(c*s,s,5*n)<.02,0.,3.,40)
def net(s,n):return max(surv(s,n)*s,Y/n-K)            # สุทธิ $ ต่อไม้ (กำไรปีใช้ก่อนต้นทุนตามสูตรเดิม)
def gross(s,n,c=K):return max(surv(s,n)*s+c,Y/n)
def cap(m,s,n):return bis(lambda C:ruin(m,s,5*n,C)<=.02,0.,1e6,60)
R=[];G=defaultdict(dict)
for l in open("D:/workspace/Doc/T.me/R&D/Trellis/Research/need_accuracy/in1_test.out",encoding="utf-8"):
    m=re.match(r"(.+?) M(\d+) ถือ (\d+)(.*?) · (\d+) ไม้ · แกว่ง ([\d.]+) bp · .*? · g (\S+) \[(\S+), (\S+)\] p (\S+)",l)
    if m:
        g,lo,hi=map(float,m.group(7,8,9));c=m[1][0];r=dict(k=l.split(" · ")[0],c=c,h=int(m[3]),n=int(m[5])/(9 if c=="ค" else 8),s=float(m[6])*P/1e4,g=g,d=(hi-lo)/2,p=float(m[10]));R.append(r);G[m[1],m[2],m[4]][r["h"]]=r
print("ช่อง",len(R))
e=[r["d"]*math.sqrt(r["n"]*(9 if r["c"]=="ค" else 8))/CR for r in R];print("se*sqrt(N) ค่ากลาง",round(float(np.median(e)),3),"ช่วง",round(min(e),2),round(max(e),2))
q=lambda x:1-Z.cdf(x)
print("\nA. ต3 แบบแรก (ไม้เท่าเดิม): เห็น / โชคคาด")
for F in (15,30):
    see=ex=0
    for r in R:
        L=gross(r["s"]*math.sqrt(F/r["h"]),r["n"])/r["s"];a=abs(r["g"]) if r["c"]=="ค" else r["g"];see+=a>=L;ex+=(2 if r["c"]=="ค" else 1)*q(L/(r["d"]/CR))
    print(F,see,round(ex,1))
print("\nB. ต3 แบบแก้: จำนวนไม้เพิ่ม 60/F เท่า, เพิ่มตามอัตราที่เห็นจากไม้ที่ถือ 60→120, ไม่เพิ่ม")
def nF(H,F):
    n=H[60]["n"]
    if 120 not in H:return n
    b=max(0,(1/H[120]["n"]-1/n)/60);return min(max(n,1/max(1/n-(60-F)*b,1e-9)),n*60/F)
for F in (15,30):
    for nm,fn in (("เพิ่มเต็ม",lambda H:H[60]["n"]*60/F),("เพิ่มตามที่เห็น",lambda H:nF(H,F)),("ไม่เพิ่ม",lambda H:H[60]["n"])):
        see=ex=up=0;top=[]
        for k,H in G.items():
            if 60 not in H:continue
            b=H[60];L=gross(b["s"]*math.sqrt(F/60),fn(H))
            for sd in((1,-1) if b["c"]=="ค" else (1,)):
                v=sd*b["g"]*b["s"];see+=v>=L;ex+=q(L/(b["s"]*b["d"]/CR));up+=min((sd*r["g"]+r["d"])*r["s"] for r in H.values())>=L;top.append((v/L," ".join(k),round(b["n"]),round(fn(H))))
        top.sort(reverse=True);print(F,nm,"ค่ากลางถึง",see,"โชคคาด",round(ex,2),"ขอบบนถึง",up,[(round(a,2),*x) for a,*x in top[:4]])
for nm in ("T26 ATR trail พลิก","T21 DI+ADX>20 พลิก","C 3LINESTRIKE","T30 Ichimoku ครบชุด สถานะ"):
    for k,H in G.items():
        if nm in k[0]+k[2] or nm in " ".join(k):print("  ",k,{h:(round(r["n"]),r["g"],round(r["g"]*r["s"],2),"z %.1f"%(r["g"]/r["d"]*CR)) for h,r in H.items()})
print("\nC. ต1: ให้จำนวนไม้เพิ่มเมื่อหดเวลา / ลดเมื่อยืดเกินเวลาที่มี")
M=(.25,.5,1,1.5,2,3,5,10,20)
for nm,f in(("เดิม",lambda n,k:n),("หดแล้วไม้เพิ่ม 1/k",lambda n,k:n/k if k<1 else n)):
    a=b=0
    for r in R:
        L=min(gross(r["s"]*math.sqrt(k),f(r["n"],k))/math.sqrt(k)/r["s"] if False else gross(r["s"]*math.sqrt(k),f(r["n"],k))/(r["s"]*k) for k in M)
        x=abs(r["g"]) if r["c"]=="ค" else r["g"];a+=x>=L;b+=x+r["d"]>=L
    print(nm,"ค่ากลางถึง",a,"ขอบบนถึง",b)
print("\nD. ทุน")
C=[];un=0
for r in R:
    x=abs(r["g"]) if r["c"]=="ค" else r["g"];m=x*r["s"]-K
    if m>0:C.append((cap(m,r["s"],r["n"]),m*r["n"],m,r,1.956*r["s"]**2/m))
c=sorted(x[0] for x in C);print("บวก",len(c),"min/median/mean",*(round(v) for v in(c[0],median(c),sum(c)/len(c))),"≤500",sum(v<=500 for v in c),"≤1000",sum(v<=1000 for v in c),"≤100",sum(v<=100 for v in c))
print("  กำไรปี ≥132.5:",sum(x[1]>=Y for x in C),"ทุนน้อยสุดในกลุ่มนี้",round(min(x[0] for x in C if x[1]>=Y)),"ค่ากลาง",round(median(x[0] for x in C if x[1]>=Y)))
print("  ทุนแบบไม่จำกัดเวลา: min/median/mean",round(min(x[4] for x in C)),round(median(x[4] for x in C)),round(sum(x[4] for x in C)/len(C)))
for r in R:
    if "MATCHINGLOW M240 ถือ 60" in r["k"] or "TASUKIGAP M5 ถือ 60" in r["k"]:
        m=abs(r["g"])*r["s"]-K;print("  ",r["k"],"5 ปี",round(cap(m,r["s"],r["n"])),"ไม่จำกัด",round(1.956*r["s"]**2/m),"ถ้าสุทธิ 0:",round(cap(0,r["s"],r["n"])),"สุทธิ -0.39:",round(cap(-K,r["s"],r["n"])))
for w in(CR,4.21):
    print("  โชคคาด วิกฤต",w,round(sum((2 if r["c"]=="ค" else 1)*q(K/r["s"]/(r["d"]/w)) for r in R)),"เห็น",len(c))
for h in(60,120,300):
    Q=[r for r in R if r["h"]==h];print("   ถือ",h,"เห็น",sum((abs(r["g"]) if r["c"]=="ค" else r["g"])*r["s"]>K for r in Q),"โชคคาด",round(sum((2 if r["c"]=="ค" else 1)*q(K/r["s"]/(r["d"]/CR)) for r in Q)),"จาก",len(Q))
z=np.array([r["g"]/r["d"]*CR for r in R if r["c"]=="ค"]);print("  z ส่วน ค: sd",round(z.std(),2),"|z|>2:",round((abs(z)>2).mean(),3))
print("  v4:")
for nm,m,s in(("2012-20",477.5/1487,7.7),("x2.5",2.5*477.5/1487,19.25),("x3 (≈4132)",3*477.5/1487,23.1)):
    n=1487/9;print("   ",nm,"ทุน",round(cap(m,s,n)),"โอกาสล้างที่ $100",round(ruin(m,s,5*n),2))
se=7.7/math.sqrt(1487);print("    ขอบล่าง 95% สุทธิ/ไม้",round(-92/1487,3),"P<=0 ปกติ",round(Z.cdf(-477.5/1487/se),3))
print("\nE. ต2 ถือหนึ่งวัน จำนวนไม้ต่อปีต่างกัน (ไม่มี stop)")
s60=median(r["s"] for r in R if r["h"]==60)
for h in(1380,6900):
    s=s60*math.sqrt(h/60)
    for n in(5,10,27,50,250):
        g=gross(s,n)/s;print(f"  {h//60} ชม. {n} ไม้/ปี g {g:.2f} ต่อปี {g*math.sqrt(n):.1f} ทายถูกราว {Z.cdf(g):.0%} กำไรก่อนต้นทุน ${g*s*n:.0f}/ปี")
print("\nF. ราคาสุ่ม: กำไร/ความแปรปรวน ต่อไม้ ตามวิธีออก (เส้นต้องการ 0.0196 ต่อ $ ทุกวิธี)")
g=np.random.default_rng(7);N,T=20000,600;eps=g.normal(size=(N,T));t=np.arange(T)
def path(fn):
    x=np.zeros((N,T));c=np.zeros(N)
    for i in range(T):c=c+fn(i,c)+eps[:,i];x[:,i]=c
    return x
W={"คงที่ .02":lambda i,c:.02,"เสื่อม .06 e^-t/60":lambda i,c:.06*math.exp(-i/60),"ได้แล้วคืน (+.05 60 ก้าว แล้ว -.05 60 ก้าว)":lambda i,c:.05 if i<60 else(-.05 if i<120 else 0),"ไปต่อตามทางที่วิ่ง ±.03 ไม่มีทิศตอนเข้า":lambda i,c:.03*np.sign(c),"คืนเข้าหาจุดเข้า ∓.03":lambda i,c:-.03*np.sign(c)}
first=lambda c:np.where(c.any(1),c.argmax(1),T-1)
for nm,fn in W.items():
    x=path(fn);tp=np.maximum.accumulate(np.maximum(x,0),1)
    X={"15":np.full(N,14),"60":np.full(N,59),"120":np.full(N,119),"600":np.full(N,T-1),"trail15":first(tp-x>=15),"stop15เป้า30":first((x<=-15)|(x>=30)),"stop30เป้า10":first((x<=-30)|(x>=10))}
    print(" ",nm," · ".join(f"{k} {x[np.arange(N),j].mean()/(j+1).mean():+.4f}" for k,j in X.items()))
