import sys; sys.stdout.reconfigure(encoding='utf-8'); sys.path.insert(0,sys.argv[1])
from parse import load; import numpy as np, collections
R=load('Research/need_accuracy')
def st(q,nm):
    t=np.array([x['t'] for x in q]); g=np.array([x['g'] for x in q]); s=np.array([x['se'] for x in q]); N=np.array([x['N'] for x in q])
    print(f"{nm:28s} n {len(q):5d} mean t {t.mean():+.3f} rms t {np.sqrt((t*t).mean()):.3f} sd {t.std():.3f} |t|>2 {(abs(t)>2).mean():.3f} max {abs(t).max():.2f} g̅ {g.mean():+.4f} tau2 {((g*g-s*s).mean()):+.6f} se√N {np.median(s*np.sqrt(N)):.3f}")
for f in ('in1','in2','ma1'): st([x for x in R if x['f']==f],f)
I=[x for x in R if x['f']=='in1']
for part in 'กขค':
    q=[x for x in I if x['name'][0]==part]; st(q,part)
K=[x for x in I if x['name'][0]=='ค']
for h in (60,120,300):
    for m in (5,15,60,240): st([x for x in K if x['hold']==h and x['tf']==m],f'K M{m} h{h}')
for typ in ('พลิก','สถานะ','เหตุการณ์'):
    for h in (60,120,300): st([x for x in K if typ in x['name'] and x['hold']==h],f'{typ} {h}')
st([x for x in K if x['name'].startswith('ค C ')],'candles')
print(collections.Counter(x['name'].split(' ')[1][0] for x in K))
for x in [x for x in R if x['f']!='in1']: print(f"{x['f']} {x['name']} N{x['N']} sw{x['sw']} g{x['g']:+.3f} se{x['se']:.4f} t{x['t']:+.2f} late{x['late']:+.3f}")
