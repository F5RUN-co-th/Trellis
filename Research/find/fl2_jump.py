# gold only, 2012-2020 (era already used by FL-1): minute of the largest mean |1-min move| within +-60 min of 08:30 New York on first Fridays, per year. no direction, no FX
import sys; sys.path.insert(0,sys.argv[1])
import numpy as np, fl2_confirm as C, ev1_events as E
D="../probe_de2/m1/XAUUSD_M1_%d.csv"
for y in range(2012,2021):
    f=lambda s:int(np.datetime64(s,"D").astype(int)); g=C.gold([D%y],f(f"{y}-01-01"),f(f"{y}-12-31")); d=g["day"]; dd=d.astype("M8[D]"); dom=(dd-dd.astype("M8[M]")).astype(int)+1; wk=(d+3)%7
    out=[]
    for name,k in (("first Fri",(wk==4)&(dom<=7)),("Thu",wk==3)):
        r=[]
        for G,day in zip(g["G"][k],d[k]):
            m=E.ny(day)+510; x=np.abs(G[m-60:m+61]-G[m-61:m+60]); r.append(x/np.nanmean(x))
        a=np.nanmean(r,0); o=np.argsort(-a)[:3]; out.append(f"{name} n {len(r)} top {[(int(i)-60,round(float(a[i]),1)) for i in o]}")
    print(y," · ".join(out),flush=True)
