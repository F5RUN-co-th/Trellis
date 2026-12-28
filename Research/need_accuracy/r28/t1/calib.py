# do contrasts really vary between null worlds as much as the sign-flip error says? synthetic only
import numpy as np, glob, sys, time
sys.stdout.reconfigure(encoding='utf-8'); from parse import load
import sim2 as M
R={x['name']:x for x in load('.') if x['f']=='ma1' and x['name'].startswith('ค')}
def pool(cs,side): return [n for n in R if n[2] in cs and f' {side} 20% ' in n and 'หน้าต่าง 240' not in n]
def val(T,cs):
    o=0
    for sg,side in ((1,'น้อย'),(-1,'มาก')):
        k=pool(cs,side); w=np.array([1/R[n]['se']**2 for n in k]); o+=sg*sum(a*T[n]*R[n]['se'] for a,n in zip(w/w.sum(),k))
    return o
rows=[]
for f in sorted(glob.glob('w_null_*.npz')+glob.glob('v2_*.npz')):
    w=np.load(f); T=dict(zip(w['names'].tolist(),w['U'].sum(1))); rows.append((val(T,'AB'),val(T,'F')))
print('stored null worlds',len(rows))
for s in range(101,113):   # fresh null worlds, MA-1 cells only
    t,P,x,sg=M.path(s,30,.4,2317); r=M.run(t,P,None,False); rows.append(tuple(val(dict(zip(r['names'].tolist(),r['U'].sum(1))),c) for c in ('AB','F')))
r=np.array(rows); n=len(r)
for i,(nm,se) in enumerate((('Q',.0067),('L',.0066))): print(nm,'worlds',n,'mean',r[:,i].mean().round(4),'sd across worlds',r[:,i].std(ddof=1).round(4),'sign-flip se',se,'ratio 95% range',(r[:,i].std(ddof=1)/se*np.sqrt((n-1)/np.array([38.9,12.4 ]))).round(2) if n==26 else '')
print('values Q',r[:,0].round(4)); print('values L',r[:,1].round(4))
