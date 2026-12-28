import re,sys,os
import numpy as np
def load(d):
    R=[]
    for f in ('in1','in2','ma1'):
        n=0
        for l in open(os.path.join(d,f'{f}_test.out'),encoding='utf-8'):
            m=re.match(r'(.+?) · (\d+) ไม้ · แกว่ง ([\d.]+) bp · (?:เส้น|เส้นรอด) ([\d.]+).*?จับได้ ([\d.]+) · g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\] p ([\d.]+)',l)
            if not m: continue
            n+=1; name=m[1]; h=re.search(r'ถือ (\d+)',name); tf=re.search(r' M(\d+) ถือ',name); late=re.search(r'เข้าช้า 1 นาที ([+-][\d.]+)',l)
            R.append(dict(f=f,name=name,N=int(m[2]),sw=float(m[3]),line=float(m[4]),mde=float(m[5]),g=float(m[6]),lo=float(m[7]),hi=float(m[8]),p=float(m[9]),hold=int(h[1]) if h else None,tf=int(tf[1]) if tf else None,late=float(late[1]) if late else np.nan,raw=l.strip()))
        print(f,n,file=sys.stderr)
    for x in R:
        half=(x['hi']-x['lo'])/2; x['half']=half
        x['crit']={'in1':4.17,'ma1':3.45,'in2':None}[x['f']]
    r=[(x['mde']/x['half']-1) for x in R if x['f']=='in2']; w=[x['half'] for x in R if x['f']=='in2']
    c2=.841621/(sum(x['mde']-x['half'] for x in R if x['f']=='in2')/sum(w)); print('in2 crit',c2,file=sys.stderr)
    for x in R:
        if x['crit'] is None: x['crit']=c2
        x['se']=x['half']/x['crit']; x['t']=x['g']/x['se']
    return R
