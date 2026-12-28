# Claude: J5 with the engineer's pairing (rest of the quiet cell = quiet but not late, stand-in = late speed-up few; and the reverse), short holds, and the busy side row
import re; from math import sqrt
def line(s,n,c): return (max(c+.01956*s*s,132.5/n+c)+1.645*s/sqrt(8*n))/s
G={}
for l in open("Research/need_accuracy/ma1_test.out",encoding="utf8"):
    m=re.match(r"(ค .+? \d+% หน้าต่าง \d+ ถือ \d+) · (\d+) ไม้ · แกว่ง ([\d.]+) bp.*?g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]",l)
    if m: G[m[1]]=(int(m[2]),float(m[3])*.4132477,float(m[4]),(float(m[6])-float(m[5]))/6.9)
F=[]
for l in open("Research/need_accuracy/r28/t1/f123.out",encoding="utf8"):
    m=re.match(r" (A tick|B ผันผวน) & F w(\d+) h(\d+): n/yr (\d+) swing \$([\d.]+).*?central g ([\d.]+) .*?upper A ([\d.]+) .*full ([\d.]+)/([\d.]+)",l)
    if m: F.append((m[1],m[2],m[3],int(m[4]),*map(float,m.groups()[4:])))
print("J5 upper bound, engineer's pairing | with g rounded against/for by .0005")
for q,w,h,n,s,_,_,a39,a28 in F:
    def up(e):
        u=[]
        for par,opp in((f"ค {q} น้อย 20%","ค F ลำดับ น้อย 20%"),("ค F ลำดับ มาก 20%",f"ค {q} มาก 20%")):
            a=G[f"{par} หน้าต่าง {w} ถือ {h}"]; b=G[f"{opp} หน้าต่าง {w} ถือ {h}"]; sh=n*9/a[0]; u.append(((-a[2]+e+1.645*a[3])*a[1]+(1-sh)*(b[2]+e)*a[1])/sh/s)
        return min(u)
    print(f"  {q} w{w} h{h}: {up(0):.4f} [{up(-.0005):.3f},{up(.0005):.3f}] | full {a39}/{a28}")
print("Short hold: all 15 min profit earned in the first 3 or 5 min; swing by root time")
for q,w,h,n,s,g,u,_,_ in F:
    if h!="15": continue
    print(f"  {q} w{w}: $ per trade centre {g*s:.3f} upper {u*s:.3f} |"," | ".join(f"hold {k}: g {g*sqrt(15/k):.3f}/{u*sqrt(15/k):.3f} floor "+"/".join(f"{(c+.01956*(s*sqrt(k/15))**2)/(s*sqrt(k/15)):.3f}" for c in(.39,.28)) for k in(3,5)))
print("Busy and slow finish, additive minus base (same base as f123: mean of quiet,busy,late,early)")
for w in(15,60):
    for h in(15,60):
        for q in("A tick","B ผันผวน"):
            k=lambda f,x:G[f"ค {f} {x} 20% หน้าต่าง {w} ถือ {h}"]; cs=[k(f,x) for f in("A tick","B ผันผวน","F ลำดับ") for x in("น้อย","มาก")]; W=[1/c[3]**2 for c in cs]; base=sum(c[2]*v for c,v in zip(cs,W))/sum(W)
            v=k(q,"มาก")[2]+k("F ลำดับ","น้อย")[2]-base; s=k(q,"มาก")[1]; print(f"  {q} w{w} h{h}: g {v:+.4f} swing ${s:.2f} | line at an assumed 500 trades/yr {line(s,500,.39):.3f}/{line(s,500,.28):.3f}")
