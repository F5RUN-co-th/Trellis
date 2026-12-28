# saved gold results -> cells.json (reads result files in the repo only)
import re, json, io, sys
R="D:/workspace/Doc/T.me/R&D/Trellis/Research/need_accuracy/"; C=[]
for l in io.open(R+"in1_test.out",encoding="utf8"):
    m=re.match(r"ค (T01 SMA|T02 EMA|O12 Momentum ศูนย์)(\d*) สถานะ M(\d+) ถือ (\d+) · (\d+) ไม้.*?· g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]",l)
    if m:
        k,n,tf,h,N,g,a,b=m.groups(); C.append(dict(k={"T01 SMA":"S","T02 EMA":"E"}.get(k,"M"),n=int(n or 14),tf=int(tf),h=int(h),N=int(N),f=-float(g),se=(float(b)-float(a))/2/4.17))
A={}
for l in io.open(R+"ma1_test.out",encoding="utf8"):
    m=re.match(r"ค A tick (มาก|น้อย) 20% หน้าต่าง (\d+) ถือ (\d+) · (\d+) ไม้.*?· g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]",l)
    if m:
        q,w,h,N,g,a,b=m.groups(); A.setdefault((int(w),int(h)),[]).append((-float(g),(float(b)-float(a))/2/3.45,int(N)))
for (w,h),v in A.items():
    assert len(v)==2; C.append(dict(k="A",n=1,tf=w,h=h,N=v[0][2]+v[1][2],f=(v[0][0]+v[1][0])/2,se=(v[0][1]**2+v[1][1]**2)**.5/2))
json.dump(C,open(sys.argv[1],"w")); print(len(C),"cells"); [print(c) for c in C if c["k"]=="A"]
