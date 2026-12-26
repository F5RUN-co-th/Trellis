import sys,math
sys.path.insert(0,sys.argv[1]);sys.stdout.reconfigure(encoding="utf-8")
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()) as b:
    sys.stdout.reconfigure=lambda **k:None
    import se_old as o
R=[58.4,5.8,50.7,18.8,5.1,-4.3];S=[2.94,.46,3.50,1.16,.40,-.60];rf=[0,.1,.3,.9,1.9,2.5] # ตาราง 7.1, A.14 ; rf เรียงจากข้อความ PDF
v=[(r-f)/s for r,f,s in zip(R,rf,S)];print("แกว่งปีละคิดย้อนรายปี",[round(x,1) for x in v]);V=math.sqrt(sum(x*x for x in v)/6);print("rms",round(V,1),"เทียบ 22.4/1.31 =",round(22.4/1.31,1))
def t(n,r,vol):
    g=r*100/250*o.bp;s=vol*100/math.sqrt(250)*o.bp;m=g-.78;c=o.cap(m,s,250);print(f"{n}: กำไร {r:.1f}%/ปี แกว่ง {vol:.1f}% · สุทธิ ${m*250:.0f}/ปี · ทุน {'-' if c is None else round(c)} · ล้างที่ $100 {o.ruin(m,s,1250,100):.0%} · g {g/s:.3f} ต้องได้สุทธิ ${1.956*s*s/100:.2f} ก่อนต้นทุน g {(1.956*s*s/100+.78)/s:.2f}")
t("Claude 17.1",22.4,22.4/1.31);t("rms",sum(R)/6,V)
V3=math.sqrt(sum(x*x for x in v[3:])/3);t("2016-18",sum(R[3:])/3,V3)
m=sum(R)/6;sd=math.sqrt(sum((x-m)**2 for x in R)/5);print("se จากรายวัน",round(V/6**.5,1),"จากรายปี",round(sd/6**.5,1),"2016-18 se",round(V3/3**.5,1),"ไม่มี 2013,2015:",round((sum(R)-R[0]-R[2])/4,1),"ต้นทุน",round(.78/o.bp*2.5,1),"%/ปี")
se=.0037/3.54
for z in(2.7,2.9,3.1):print("DC ขอบบน z",z,round(.0037+z*se,4),"สองเท่า",round(2*(.0037+z*se),4),"ต้นทุน",round(.39/o.A,4))
s15=21.6/2*o.bp;print("ถือ 15 นาที แกว่ง",round(s15,2),"ต้องได้ก่อนต้นทุน",round(1.956*s15**2/100+.39,2),"LG-1 ขอบบน",round(.0164*o.A,2))
