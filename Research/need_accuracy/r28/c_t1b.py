# Claude: per-cell bound for hidden strong cells, the unreported late speed-up result in dollars, and the 1e-19 share
import sys,math; sys.path.insert(0,sys.argv[1])
from parse import load; import numpy as np
L=load('Research/need_accuracy'); print('keys',list(L[0]))
I=[x for x in L if x['f']=='in1']; se=[k for k in L[0] if k in('se','s')]
g=np.array([x['g'] for x in I]); 
s=np.array([x[se[0]] for x in I]) if se else None
if s is not None:
    for G in (.05,.10,.148,.175,.28): print(f'IN-1 {len(I)} cells: one-cell 95% upper bound on |g| reaches {G}:',int((abs(g)+1.645*s>=G).sum()),'| expected such cells if all truth were 0: about',round(sum(0.5*math.erfc((G/a-1.645)/2**.5)*2 if G/a>1.645 else 1 for a in s),1))
for x in L:
    if x['f']=='ma1' and x['name'][2]=='F' and '20%' in x['name'] and '240' not in x['name']: print(x['name'],'g',x['g'],'swing bp',x['sw'],f"$ {x['g']*x['sw']*.4132477:+.3f} per trade before cost")
z=9.0; print('two-sided share beyond z=9.0',math.erfc(z/2**.5))
