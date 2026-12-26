# Engineer เขียน (26 ธ.ค. 2026) · ราคาและไม้สังเคราะห์ทั้งหมด
"""ชุดบางบนราคาสังเคราะห์: ตัดสุ่ม เทียบตัดเป็นช่วงติดกัน ที่ 25/48/55/80% · ใช้ entries/near ของ db1_thin.py"""
import sys,numpy as np
sys.dont_write_bytecode=True;sys.stdout.reconfigure(encoding='utf-8');sys.path.insert(0,"D:/workspace/Doc/T.me/R&D/Trellis/Research/need_accuracy")
import db1_thin as t
from multiprocessing import Pool
def one(s):
    g=np.random.default_rng(s);n=400000;lv=np.repeat(np.cumsum(g.normal(size=n//360+1))*.0,360)[:n];h=g.normal(size=n//360+1)
    for i in range(1,len(h)):h[i]=.9*h[i-1]+.44*h[i]
    r=g.standard_t(4,n)*np.exp(.5*np.repeat(h,360)[:n])*.05
    for a in g.integers(400,n-400,60):r[a:a+60]+=.09*g.choice([-1,1])*np.exp(.5*h[a//360])
    x=1500+np.cumsum(r);k=np.arange(n);A=t.entries(k,x,1);o=[]
    for K in(.25,.48,.55,.8):
        for L in(1,12):
            if L==1:w=g.random(n)<K
            else:
                on=np.empty(0,bool);m=max(1,int(n/(L/(1-K))*1.3));a=g.geometric((1-K)/(K*L) if (1-K)/(K*L)<1 else .999,m);b=g.geometric(1/L,m);seq=np.repeat(np.tile([True,False],m),np.column_stack([a,b]).ravel());w=np.resize(seq,n)
            B=t.entries(k[w],x[w],1);o.append((w.mean(),len(A),len(B),t.near(B,A)*len(B),t.near(A,B)*len(A)))
    return o
if __name__=='__main__':
    with Pool(9) as p:Z=np.array(p.map(one,range(18)))
    S=Z.sum(0)
    for i,(K,L) in enumerate((K,L) for K in(.25,.48,.55,.8) for L in('สุ่ม','ช่วงติดกันราว 1 นาที')):print(K,L,f'เหลือจริง {S[i,0]/18:.0%} · ครั้ง เต็ม {S[i,1]:.0f} บาง {S[i,2]:.0f} · บางที่ตรงเต็ม {S[i,3]/max(S[i,2],1):.0%} · เต็มที่ยังเจอ {S[i,4]/S[i,1]:.0%}')
