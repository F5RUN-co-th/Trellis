# sizes only: never prints a signed or mean move. usage: x2_exit.py <M1 folder>
# L = mean|move|/rms(move): multiplier measured from the moves themselves, not from the quantity the exit fixes
import sys, numpy as np
D=sys.argv[1]; sys.argv=['x',D]
src=open('/home/dev-ai/trellis-test/probe_r27/r27_exit.py',encoding='utf-8').read().split('if sys.argv[1] == "--selftest"')[0]; exec(src)
PX=4132.477
def raw(t,c,B=None,keep=False,hold=None):
    S=np.cumsum(np.r_[0.,np.diff(c)**2]); i=np.arange(1500,len(t)-MAX,STEP)
    e=i+(H if hold is None else hold[i]) if B is None else np.minimum(np.searchsorted(S,S[i]+B),i+MAX)
    ok=(t[e]-t[i]==e-i)|keep; return S[e[ok]]-S[i[ok]],c[e[ok]]-c[i[ok]],(e-i)[ok]
def st(x): q,m,h=x; s=np.sqrt(q); return s.mean()/np.sqrt(q.mean()),np.abs(m).mean()/np.sqrt((m*m).mean()),(m**4).mean()/(m**2).mean()**2,np.sqrt((m*m).mean())*PX,h.mean()
g=np.random.default_rng(5); n=350000; line=lambda s:.39/s+.01956*s
print('controls with NO volatility clustering: ratio A, ratio L, kurtosis')
for nm,x in (('normal',g.standard_normal(n)),('t5',g.standard_t(5,n)),('t3',g.standard_t(3,n))):
    c=np.cumsum(x*2e-4); t=np.arange(n); a=raw(t,c); b=raw(t,c,np.median(a[0])); A,B=st(a),st(b); print(' %-7s A x%.3f L x%.3f kurt %.1f->%.1f'%(nm,B[0]/A[0],B[1]/A[1],A[2],B[2]))
p=None; DB=(4.3/PX)**2; tot=[]
for y in range(2012,2021):
    t,c=load(y); a=raw(t,c); r=np.diff(c); v=np.cumsum(np.r_[0.,r*r]); k=np.arange(len(t)); f=np.zeros(len(t)); f[1440:]=(v[1440:]-v[:-1440])/1440; f60=np.zeros(len(t)); f60[60:]=(v[60:]-v[:-60])/60; pred=np.sqrt(np.maximum(f,1e-12)*np.maximum(f60,1e-12))
    if p is not None:
        b=raw(t,c,p); sh=np.r_[0.,np.cumsum(g.permutation(r))]; tt=np.arange(len(t)); sa=raw(tt,sh); sb=raw(tt,sh,np.median(sa[0]))
        fh=np.clip(np.round(p/np.maximum(pred,1e-12)),2,MAX).astype(int); w=raw(t,c,hold=fh); ka,kb=raw(t,c,keep=True),raw(t,c,p,keep=True); d=raw(t,c,DB); dh=raw(t,c,hold=np.clip(np.round(DB/np.maximum(pred,1e-12)),2,MAX).astype(int))
        z={n:st(x) for n,x in dict(a=a,b=b,sa=sa,sb=sb,w=w,ka=ka,kb=kb,d=d,dh=dh).items()}; R=lambda i,j,u:z[i][u]/z[j][u]
        row=(R('b','a',0),R('b','a',1),R('sb','sa',0),R('sb','sa',1),R('w','a',1),R('kb','ka',1)); tot.append(row)
        print('%d real A x%.3f L x%.3f | shuffled gold A x%.3f L x%.3f kurt %.0f->%.0f | hold set at entry from past vol L x%.3f kurt %.1f mean hold %.0f | gaps kept L x%.3f kurt %.1f->%.1f rms $%.2f->$%.2f'%((y,)+row[:4]+(z['sa'][2],z['sb'][2],row[4],z['w'][2],z['w'][4],row[5],z['ka'][2],z['kb'][2],z['ka'][3],z['kb'][3])))
        print('     rms and survival line: clock $%.2f line %.3f | $4.30 budget $%.2f line %.3f hold %.0f | past-vol hold $%.2f line %.3f hold %.0f'%(z['a'][3],line(z['a'][3]),z['d'][3],line(z['d'][3]),z['d'][4],z['dh'][3],line(z['dh'][3]),z['dh'][4]))
    p=np.median(a[0])
print('mean of years: real A %.3f L %.3f | shuffled A %.3f L %.3f | hold from past vol L %.3f | gaps kept L %.3f'%tuple(np.mean(tot,0)))
