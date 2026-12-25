"""de2_cell_calib — t ของช่อง posrange 12–16 ในโลกจำลองของ DE-1 ที่ไม่มีอะไรให้ทำนาย (npz ddd3308 · stop แบบเดิม · สังเคราะห์ล้วน)
วิธีรัน: วางไฟล์นี้กับ Scripts/*.py ที่ ddd3308 และ .19 probe_de1/cal_ddd3308/{a1,a2,a3,b1}.npz ในโฟลเดอร์เดียวกัน แล้ว python -B de2_cell_calib.py"""
import sys, os, numpy as np
sys.path[:0]=[os.path.dirname(os.path.abspath(__file__))]; import de1_hourly_direction as D
i=[k for k,(b,f) in enumerate(D.CELLS) if b=="12–16" and f=="posrange"]; assert len(i)==1; i=i[0]
Z=[np.load(f"{os.path.dirname(os.path.abspath(__file__))}/{n}.npz") for n in ("a1","a2","a3","b1")]; print({str(z["code"])[:12] for z in Z}, "code นี้", D.code_sha()[:12], "seed", [int(z["seed"]) for z in Z], "ช่อง", len(D.CELLS))
assert {str(z["code"]) for z in Z} == {D.code_sha()}, "code คนละรุ่นกับ npz"
G={}
for z in Z: G.setdefault(str(z["key"]),[]).append(z["t"])
G["รวม"]=[z["t"] for z in Z]
for k,v in G.items():
    T=np.concatenate(v); t=T[:,i]; n=len(t); sd=t.std(ddof=1); r=T.mean(0); s=T.std(0,ddof=1)
    print(f"{k}: {n} โลก · t เฉลี่ย {t.mean():+.3f} (se {sd/n**.5:.3f}) · sd {sd:.3f} (se {sd/(2*n)**.5:.3f}) · t>1.645 {(t>1.645).mean():.3f} · t<-1.645 {(t<-1.645).mean():.3f} (se {(.05*.95/n)**.5:.3f}) · อันดับ |เฉลี่ย| {(abs(r)>abs(r[i])).sum()+1} และ sd {(s>s[i]).sum()+1} จาก {len(r)} ช่อง")
