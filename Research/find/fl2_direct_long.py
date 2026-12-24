"""FL-2 (synthetic เท่านั้น · เขียนโดย Engineer รอบ 6): นาฬิกาที่ถูกผ่านด่าน direct บ่อยแค่ไหนที่ 100–400 สัปดาห์ หนึ่งคู่เงิน · เกณฑ์ 0.2 ของด่าน และเกณฑ์สัดส่วนที่ไม่ใช้ · usage: python fl2_direct_long.py <โฟลเดอร์ Scripts> <จำนวนโลก> <seed> <ราคาที่ 0–4> · ตัวสร้างราคาเดียวกับ fl2_direct_oc.py · ผลใน .out มาจาก seed 171, 172 (60 โลก) และ 173, 174 (30 โลก) ของราคาที่ 0–3"""
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, fl2_confirm as C
W, g, N = int(sys.argv[2]), np.random.default_rng(int(sys.argv[3])), 400; price = ((1.5, .6, "normal"), (1.5, .6, "t3"), (.8, .6, "normal"), (.8, .6, "t3"), (1., 1., "t3"))[int(sys.argv[4])]
def hour(vol, jit, tail, lag, jump):
    e = (g.normal(0, 1, 420) if tail == "normal" else g.standard_t(3, 420) / 3 ** .5) * vol; i = 60 + 120 + int(g.integers(0, 60)); e[i] += jump * vol * g.choice((-1, 1)); late = g.random(420) < 2 / 60          # ส่วนที่เกิดใน 2 วินาทีสุดท้ายของนาทีไปโผล่นาทีถัดไป
    x = e.copy(); m = np.flatnonzero(late); x[m] -= e[m]; x[np.minimum(m + 1, 419)] += e[m]; q = lambda v: np.rint(np.cumsum(v) + g.normal(0, jit, 420)); a = q(x)[60 + 120 + lag:60 + 180 + lag]; return np.diff(a), np.diff(q(e)[60:360])

# round 6: the whole length of the gate (400 weeks) with a true clock; pass for the first 100, 200, 300, 400 weeks of the same world, rule 0.2 and ratio rule
OK,BAD="ok","\u0e1c\u0e34\u0e14"; UN="\u0e44\u0e21\u0e48\u0e0a\u0e31\u0e14"
def even(v): return v/(np.nanmean(np.abs(v)) or 1.)
def ratio(o):
    X=np.concatenate([even(x) for x,_ in o]); Y=np.stack([even(y) for _,y in o]); m,a,b=C.top(C.shifts(X,Y))
    if a<2*b: return UN
    if m==0: return OK
    c=lambda v:np.clip(v,-3*np.mean(np.abs(v)),3*np.mean(np.abs(v))); m2,a2,b2=C.top(C.shifts(c(X),c(Y))); return BAD if m2==m and a2>=2*b2 else UN
R=[]
for _ in range(W):
    O=[]
    for w in range(N): z=price[0]*np.exp(g.normal(0,.4)); O.append([hour(z,*price[1:],0,20 if g.random()<.0065/3 else 0) for h in range(3)])
    S=[C.best(o)[0] for o in O]; r=[]
    for n in (100,200,300,400):
        P=[[o[h] for o in O[a:b]] for h in range(3) for a,b in C.spans(n)]; r+=[C.judge_days(S[:n],[C.best(p)[0] for p in P]),C.judge_days([OK if x==UN else x for x in S[:n]],[ratio(p) for p in P])]
    R.append(r)
R=np.array(R); print(price,W,"worlds, true clock, one pair")
for j,n in enumerate((100,200,300,400)): print(f"  {n} weeks: rule 0.2 pass {(R[:,2*j]==0).mean():.3f} wrong {(R[:,2*j]==1).mean():.3f} | ratio rule pass {(R[:,2*j+1]==0).mean():.3f} wrong {(R[:,2*j+1]==1).mean():.3f}",flush=True)
