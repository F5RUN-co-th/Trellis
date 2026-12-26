import math,sys
from statistics import NormalDist
sys.stdout.reconfigure(encoding="utf-8");Z=NormalDist();P=4132.477;bp=P/1e4;K=.39;A=.0114*P
def ruin(m,s,n,C):a=s*math.sqrt(n);return Z.cdf((-C-m*n)/a)+math.exp(max(-700.,min(700.,-2*C*m/s**2)))*Z.cdf((-C+m*n)/a)
def cap(m,s,n):
    if m<=0:return None
    a,b=0.,1e6
    for _ in range(60):
        c=(a+b)/2
        if ruin(m,s,5*n,c)>.02:a=c
        else:b=c
    return b
def show(nm,n,g,s,k=K):
    m=g-k;c=cap(m,s,n);print(f"{nm} · {n:.0f} ไม้/ปี · ก่อน ${g:.2f} แกว่ง ${s:.1f} g {g/s:.3f} · สุทธิ ${m:.2f}/ไม้ ${m*n:.0f}/ปี · ทุน {'-' if c is None else round(c)} · ล้างที่ $100 {ruin(m,s,5*n,100):.0%}")
print("ก. คิดซ้ำแถวของ Claude")
show("posrange",1146/9,(.02295+.019)*A,.02295/1.1086*math.sqrt(1146)*A)
show("เลขกลม",2528/9,.0178*A,.0178/2.25*math.sqrt(2528)*A)
show("18:00–02:00",250,3.6*bp,29.2*math.sqrt(475/235)*bp)
show("ลอนดอน",250,1.8*bp,45*math.sqrt(1.2)*bp)
show("ก่อนปิด",25,.086*16.7*bp,16.7*bp)
print("ข. แถวที่ตกไป (แกว่งขั้นต่ำของ paper_bcp x2.5 = ประมาณ)")
for nm,n,g,s in(("สวน 02–05 10% แรงสุด",102,.124,10.5),("สวน 02–05 5%",51,.141,10.5),("ret240 06–11 10%",153,.094,9.6),("ret240 ทั้งวัน 10%",393,.069,8.1)):show(nm,n,g*s*2.5,s*2.5)
sp=.02295/1.1086*math.sqrt(1146)*A;show("posrange 10% แรงสุด เชิงเส้น",1119/9,.122*sp,sp)
show("เลขกลม ถึงสิ้นวัน",2528/9,.0183*A,.0183/1.44*math.sqrt(2528)*A)
show("โตเกียวฤดูหนาว 1.9 bp",88,1.9*bp,11*bp);show("โตเกียวฤดูหนาว 2013–18 0.9 bp",88,.9*bp,11*bp)
print("ค. Donati Jung ที่ต้นทุนของเรา",round(K/bp,2),"bp =",round(K/bp*250/100,1),"%/ปี")
E=[12.48,14.36,19.63,10.66,9.71,17.72,21.30,22.04,9.31,18.00,9.98,10.56,7.07,3.92,11.89,14.65,-2.78,-10.36];S=[11.51,10.70,9.52,10.30,7.28,12.46,7.02,13.05,9.77,7.36,11.87,6.13,10.05,7.48,7.68,10.16,7.13,6.96]
for a,b,nm in((0,18,"2001–2018"),(0,12,"2001–2012"),(12,18,"2013–2018")):
    m=sum(E[a:b])/(b-a);se=math.sqrt(sum(x*x for x in S[a:b]))/(b-a);v=math.sqrt(sum(x*x for x in S[a:b])/(b-a));print(f"  East 17:00–03:00 {nm} {m:.1f}%/ปี ± {se:.1f} · {m*100/250:.2f} bp/วัน · แกว่งปีละ {v:.1f}%")
    show("   ",250,m*100/250*bp,v*100/math.sqrt(250)*bp)
for nm,r,v in(("ซื้อ 11:00–02:00 2001–18",18.6,None),("ซื้อ 11:00–02:00 2013–18",8.9,None),("ขาย 02:00–11:00 2001–18",10.0,None),("ขาย 02:00–11:00 2013–18",13.5,None)):
    s=(83.6 if "ซื้อ" in nm else 80)*bp;show("  "+nm,250,r*100/250*bp,s)
s=29.2*math.sqrt(475/235);se=s/math.sqrt(4500);print("ง. 18:00–02:00 3.6 bp t",round(3.6/se,1),"ขอบล่าง 95%",round(3.6-1.96*se,2),"bp");show("  ขอบล่าง",250,(3.6-1.96*se)*bp,s*bp)
print("จ. ขอบบนที่เคยใช้ปิดเพราะต่ำกว่าต้นทุน 0.0205R: LG-1 0.0164R =",round(.0164*A,2),"· FL-1 0.0151R =",round(.0151*A,2),"· ต้นทุนใหม่",K,"=",round(K/A,4),"R")
