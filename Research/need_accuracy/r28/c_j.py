# Claude: arithmetic recheck of Engineer points J1 J2 J5 J7 J8. No prices, saved numbers only.
import re,math; from math import sqrt,exp
def line(s,n,c): return (max(c+.01956*s*s,132.5/n+c)+1.645*s/sqrt(8*n))/s
print("J1 r a new source needs beside base .0237, top 1% (mean|z| 2.892), hold 15, 240 trades/yr, swing 4.26")
for c in(.39,.28):
    need=line(4.26,240,c); R=need/2.892; b=.0237; ind=sqrt(R*R-b*b); opp=(-b+sqrt(b*b-4*(b*b-.75*R*R)))/2
    print(f" ${c}: line {need:.3f} total r {R:.4f} | no overlap {ind:.3f} | opposed .5 {opp:.3f}")
R=sqrt(.056**2+.0237**2); print(" r .056 earns per year $0.39/$0.28",[round((R*2.892*4.26-c)*240) for c in(.39,.28)])
print("J2 price-only: lowest agreement needed at the price-only upper bound of each tau (t4b_joint.out)")
def th(w,tau,h,rho=1,d=0):
    q=exp(-1/tau); vp=w/(1-q*q); return rho*exp(-d/tau)*sqrt(vp)*(1-q**h)/sqrt((1-w)*h+2*vp*(1-q**h))
H=(5,10,15,20,30,37,45,60,90,120,180,240,360)
def rho(w,tau,c): return min(line(2.9*sqrt(h/15),.1*252*1380/h,c)/(2.024*th(w,tau,h,1,1)) for h in H)
hi=dict(re.findall(r"tau +(\d+) \| price .*? hi ([\d.]+) \| comex",open("Research/need_accuracy/r28/t4b_joint.out",encoding="utf8").read().split("factor 0.8")[0]))
for t,w in hi.items(): print(f"  tau {t}: w hi {w} -> $0.39 {rho(float(w),int(t),.39):.2f} $0.28 {rho(float(w),int(t),.28):.2f}")
for w in(.0426,.0497,.0581): print("  tau 15/30 at w",w,[round(rho(w,t,c),2) for t in(15,30) for c in(.39,.28)])
print("J5 overlap strength when the non-overlap earns the opposite side, from t1/f123.out F3")
T=open("Research/need_accuracy/ma1_test.out",encoding="utf8").read(); G={}; Y={}
for l in T.splitlines():
    m=re.match(r"(ค .+? \d+% หน้าต่าง \d+ ถือ \d+) · (\d+) ไม้ · แกว่ง ([\d.]+) bp.*?g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]",l)
    if m: G[m[1]]=(int(m[2]),float(m[3])*.4132477,float(m[4]),(float(m[6])-float(m[5]))/6.9)
    m=re.match(r"(ค .+? \d+% หน้าต่าง \d+ ถือ \d+) · รายปี g (.*?) · เข้าช้า",l)
    if m: Y[m[1]]={int(a):(float(b),int(c)) for a,b,c in re.findall(r"(\d{4}):([+-][\d.]+)\((\d+)\)",m[2])}
for l in open("Research/need_accuracy/r28/t1/f123.out",encoding="utf8"):
    m=re.match(r" (A tick|B ผันผวน) & F w(\d+) h(\d+): n/yr (\d+) swing \$([\d.]+).*full ([\d.]+)/([\d.]+)",l)
    if not m: continue
    q,w,h,n,s,f39,f28=m[1],m[2],m[3],int(m[4]),float(m[5]),float(m[6]),float(m[7]); u=[]
    for par,opp in((f"ค {q} น้อย 20%",f"ค {q} มาก 20%"),("ค F ลำดับ มาก 20%","ค F ลำดับ น้อย 20%")):
        a=G[f"{par} หน้าต่าง {w} ถือ {h}"]; b=G[f"{opp} หน้าต่าง {w} ถือ {h}"]; sh=n*9/a[0]
        u.append(tuple(((-a[2]+k*a[3])*a[1]+(1-sh)*b[2]*a[1])/sh/s for k in(0,1.645)))
    print(f"  {q} w{w} h{h}: centre {min(x[0] for x in u):.3f} upper {min(x[1] for x in u):.3f} | full {f39}/{f28}")
print("J7 yearly, trade weighted, windows 15,60 holds 15,60; sign in file: + = fades when the rule is a fade")
def yr(names):
    o={}
    for y in range(2012,2021):
        v=[Y[k][y] for k in names if k in Y]; o[y]=sum(a*b for a,b in v)/sum(b for a,b in v)
    return o
P=lambda f,s:[f"ค {f} {s} 20% หน้าต่าง {w} ถือ {h}" for w in(15,60) for h in(15,60)]
sgn=lambda k:1 if (Y[k] and sum(a*b for a,b in Y[k].values())*G[k][2]>=0) else -1
for k in Y: Y[k]={y:(a*sgn(k),b) for y,(a,b) in Y[k].items()} if k in G else Y[k]
for nm,A,B in(("quiet-busy",P("A tick","น้อย")+P("B ผันผวน","น้อย"),P("A tick","มาก")+P("B ผันผวน","มาก")),("late few-many",P("F ลำดับ","น้อย"),P("F ลำดับ","มาก"))):
    a,b=yr(A),yr(B); d=[a[y]-b[y] for y in a]
    for lab,z in(("all",d),("no 2020",d[:-1])): m=sum(z)/len(z); s=sqrt(sum((x-m)**2 for x in z)/(len(z)-1)/len(z)); print(" ",nm,lab,"mean %.4f se %.4f t %.1f"%(m,s,m/s))
    print("   by year",[f"{y}:{x:+.3f}" for y,x in zip(a,d)])
print("J8 t at the top of the range of the error multiplier:",round(4.40/1.65,2),round(5.25/1.60,2),"luck line 3.46")
