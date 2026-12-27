"""สรุปผลโลกจำลองผสมและโอกาสผ่านของกติกา r21 ร่าง 2 จากผลดิบของ Engineer · usage: sum22.py <ไฟล์ผลดิบ ...>"""
import sys
from collections import Counter
M,C,R,G={}, {}, {}, {}
for f in sys.argv[1:]:
    for x in open(f,encoding="utf-8"):
        c=x.strip().split("|")
        if c[0]=="MATCH": M.setdefault((c[1],c[3]),{})[c[2]]=[float(z) for z in c[4:]]
        if c[0]=="CELL": C.setdefault(c[1],{}).setdefault(tuple(c[3:7]),{})[int(c[2])]=[float(z) for z in c[7:]]
        if c[0]=="RULE":
            k=(c[1],c[3])
            for lab,v in zip(("$0.39","$0.95"),c[7:]): R.setdefault(k+(lab,),{})[c[2]]=v
            G.setdefault(k,{})[c[2]]=(float(c[4]),float(c[5].split()[1]),float(c[6].split()[1]))
avg=lambda v:sum(v)/len(v)
def st(c,S):
    n,a,b,y=[sum(c[s][i] for s in S) for i in range(4)]; m=a/n; sd=(b/n-m*m)**.5; return (m-.39)/sd**2/.01956,m/sd,(m-.39)*n/y,n/y
print("== เทียบทองด้วยวิธีเดิม (ทอง 5% .045 · 1% .077 · เหลือ .82/.62/.29)")
for w in sorted({k[0] for k in M}):
    a=[avg(z) for z in zip(*M[w,"0.05"].values())]; b=[avg(z) for z in zip(*M[w,"0.01"].values())]; print(f"{w} · 5% {a[0]:.3f} · 1% {b[0]:.3f} · เหลือ {a[1]/a[0]:.2f}/{a[2]/a[0]:.2f}/{a[3]/a[0]:.2f} · ชุดสุ่ม {len(M[w,'0.05'])}")
print("== ผลของวิธีใหม่ (รอด 1 = ถึงเส้น · เลือกช่องจากครึ่งแรก ยืนยันครึ่งหลัง)")
for w,d in C.items():
    seeds=sorted(set.intersection(*[set(v) for v in d.values()])); h=len(seeds)//2; new={k:v for k,v in d.items() if k[0].startswith("เฉลย")}
    both=sum(st(v,seeds)[0]>=1 and st(v,seeds)[2]>=132.5 for v in new.values()); live=sum(st(v,seeds)[0]>=1 for v in new.values()); rich=sum(st(v,seeds)[2]>=132.5 for v in new.values())
    print(f"{w} · ชุดสุ่ม {len(seeds)} · ช่องวิธีใหม่ {len(new)}: ถึงเส้นรอด {live} · กำไรถึง $132.5 ต่อปี {rich} · ทั้งสอง {both}")
    for nm in ("เฉลย 5 ทุก 5","เฉลย 3 ทุก 1"):
        c={k:v for k,v in new.items() if k[0]==nm}; k=max(c,key=lambda k:st(c[k],seeds[:h])[0]); r=st(c[k],seeds[h:]); q=st(c[nm,"ถือ 5","แรง","0.01"],seeds); print(f"   {nm} เลือก {' '.join(k[1:])} · รอด {r[0]:.2f} · g {r[1]:.3f} · ${r[2]:.0f} ต่อปี · {r[3]:.0f} ไม้ || 1% ถือ 5 รอด {q[0]:.2f} · ${q[2]:.0f} ต่อปี")
print("== โอกาสผ่านของกติกา r21 ร่าง 2")
for k,v in sorted(R.items()): print(" ".join(k),dict(Counter(v.values())),"· g %.3f · เหลือเมื่อช้า 1 นาที %.2f–%.2f"%(avg([z[1] for z in G[k[:2]].values()]),min(z[2] for z in G[k[:2]].values()),max(z[2] for z in G[k[:2]].values())))
