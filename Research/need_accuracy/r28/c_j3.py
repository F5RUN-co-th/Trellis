# Claude: J5 upper bounds from both routes, with the error of the parent and of the stand-in cell added as if independent. Reads saved results only, no price.
import re; from math import sqrt
G={}
for l in open("Research/need_accuracy/ma1_test.out",encoding="utf8"):
    m=re.match(r"(ค .+? \d+% หน้าต่าง \d+ ถือ \d+) · (\d+) ไม้ · แกว่ง ([\d.]+) bp.*?g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]",l)
    if m: G[m[1]]=(int(m[2]),float(m[3])*.4132477,float(m[4]),(float(m[6])-float(m[5]))/6.9)
print("route 1: parent = quiet cell, trades outside the overlap earn like the slow-finish cell | route 2: parent = late speed-up cell, outside earns like the busy cell")
print("each route: centre, upper with parent error only, upper with both errors | full line at 0.28 / 0.39"); seen=0
for l in open("Research/need_accuracy/r28/t1/f123.out",encoding="utf8"):
    m=re.match(r" (A tick|B ผันผวน) & F w(\d+) h(\d+): n/yr (\d+) swing \$([\d.]+).*?full ([\d.]+)/([\d.]+)",l)
    if not m: continue
    seen+=1; q,w,h,n,s=m[1],m[2],m[3],int(m[4]),float(m[5]); o=[]
    for par,opp in((f"ค {q} น้อย 20%","ค F ลำดับ น้อย 20%"),("ค F ลำดับ มาก 20%",f"ค {q} มาก 20%")):
        a=G[f"{par} หน้าต่าง {w} ถือ {h}"]; b=G[f"{opp} หน้าต่าง {w} ถือ {h}"]; f=n*9/a[0]; k=a[1]/f/s; c=(-a[2]+(1-f)*b[2])*k; o.append("%.3f %.3f %.3f"%(c,c+1.645*k*a[3],c+1.645*k*sqrt(a[3]**2+((1-f)*b[3])**2)))
    print(f"  {q} run {w} hold {h}: route 1 {o[0]} | route 2 {o[1]} | {m[7]} / {m[6]}")
assert seen==8, seen
