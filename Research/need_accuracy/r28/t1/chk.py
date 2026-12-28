import numpy as np, sys
sys.stdout.reconfigure(encoding='utf-8')
from parse import load
R=load('.'); W=np.load('w_null_1.npz'); nm=list(W['names']); ix={n:i for i,n in enumerate(nm)}
q=[x for x in R if x['name'].startswith('ค') and x['f']!='in2']; m=[x for x in q if x['name'] in ix]; print('real',len(q),'match',len(m)); print('missing',[x['name'] for x in q if x['name'] not in ix][:12]); 
rn={x['name'] for x in q}; print('extra',len([n for n in nm if n not in rn]),[n for n in nm if n not in rn][:8])
for f in ('in1','ma1'):
    for h in (15,60,120,300):
        y=[x for x in m if x['f']==f and x['hold']==h]
        if y:
            r=np.array([W['N'][ix[x['name']]]/x['N'] for x in y]); s=np.array([W['S'][ix[x['name']]]*1e4/x['sw'] for x in y]); print(f,h,'N syn/real q10,50,90',np.quantile(r,[.1,.5,.9]).round(2),'swing',np.quantile(s,[.1,.5,.9]).round(2))
