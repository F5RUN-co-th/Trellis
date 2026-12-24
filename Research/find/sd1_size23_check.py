# -*- coding: utf-8 -*-
"""sd1_size23_check — Engineer: ตรวจว่า p ของ SD-1 เอียงไหมในโลกแบบ 2 และ 3 · โลกจำลองเท่านั้น · usage: sd1_size23_check.py <Scripts> <out.npz> <seed> <worlds> | sum <npz…>"""
import sys, numpy as np
if sys.argv[1]=="sum":
    Z=[np.load(f) for f in sys.argv[2:]]
    for k in ("p1","p2"): p=np.concatenate([z[k] for z in Z]); n=len(p); print(k,n,"mean",p.mean().round(4),"z",((p.mean()-26/51)/(p.std()/n**.5)).round(2),"<=.05",(p<=.05).mean().round(4),"exp",round(2/51,4),"se",round((2/51*49/51/n)**.5,4),"<=.10",(p<=.1).mean().round(4),"exp",round(5/51,4))
    sys.exit()
sys.path.insert(0,sys.argv[1]); import sd1_short_daily as S
M,T=S.M,S.T; o={"p1":[],"p2":[]}
for w in range(int(sys.argv[4])):
    g=np.random.default_rng([int(sys.argv[3]),w]); R,s=M.fake(g,9500,True); Q,_=M.fake(g,9500,False)
    for k,A in (("p1",M.own(R,0,.5)),("p2",M.own(M.own(Q,2,1.),3,1.))): o[k].append(T.pval(M.null(A,s,g,50),np.abs(M.observed(A,s)).max()))
np.savez(sys.argv[2],**o)
