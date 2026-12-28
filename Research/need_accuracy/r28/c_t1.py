# Claude: independent recount of quiet vs busy fading from the saved MA-1 result file; every A/B/... family with 15/60 windows printed, no picking
import re,io
R="D:/workspace/Doc/T.me/R&D/Trellis/Research/need_accuracy/ma1_test.out"; Z=3.45; D={}
for l in io.open(R,encoding="utf8"):
    m=re.match(r"ค (.+?) (มาก|น้อย|ปกติ|กลาง)? ?(\d+)% หน้าต่าง (\d+) ถือ (\d+) · (\d+) ไม้ · แกว่ง ([\d.]+) bp.*?· g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\] p ([\d.]+) · เข้าช้า 1 นาที ([+-][\d.]+)",l)
    if m:
        f,s,q,w,h,N,sw,g,a,b,p,late=m.groups(); D[f,s+q,int(w),int(h)]=(float(g),(float(b)-float(a))/2/Z,int(N),float(sw),float(late))
print(len(D),"cells; families",sorted({k[0] for k in D}))
for f in sorted({k[0] for k in D}):
    for s in ("น้อย20","มาก20"):
        print(f,s," ".join(f"{w}/{h}:{D[f,s,w,h][0]:+.3f}({D[f,s,w,h][1]:.3f})" for w in (15,60,240) for h in (15,60) if (f,s,w,h) in D))
def pool(fs,s):
    v=[D[f,s,w,h] for f in fs for w in (15,60) for h in (15,60)]; W=[1/x[1]**2 for x in v]; return sum(x[0]*a for x,a in zip(v,W))/sum(W),(1/sum(W))**.5,sum(x[1] for x in v)/len(v)
fs=[f for f in {k[0] for k in D} if "tick" in f or "ผันผวน" in f]; print("pool over",fs)
for s in ("น้อย20","มาก20"): m,ind,full=pool(fs,s); print(s,f"mean {m:+.4f} se if independent {ind:.4f}, if fully overlapping {full:.4f}")
fs=["F ลำดับ"]
for s in ("น้อย20","มาก20"): m,ind,full=pool(fs,s); print("late speed-up",s,f"mean {m:+.4f} se if independent {ind:.4f}, if fully overlapping {full:.4f}")
