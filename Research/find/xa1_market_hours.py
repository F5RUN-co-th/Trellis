# FXCM clock from the market's own schedule (New York 17:00 week open/close and daily rollover). Currency data only; no gold, no outcome. Written by the reviewer (Engineer) for card XA-1.
# usage: python xa1_market_hours.py <fx.npz>
import numpy as np, collections, sys
from datetime import datetime,timezone,timedelta,date
from zoneinfo import ZoneInfo
sys.stdout.reconfigure(encoding='utf-8'); Z=np.load(sys.argv[1]); E,N=ZoneInfo('EET'),ZoneInfo('America/New_York')
def off(h): d=datetime(1970,1,1)+timedelta(hours=int(h)); a=d.replace(tzinfo=E); return int((a.astimezone(N).replace(tzinfo=None)-d).total_seconds())//60
for s in('EURUSD','USDJPY'):
    t,p=Z[s+'_t'],Z[s+'_p']; h,i=np.unique(t//60,return_inverse=True); ny=t+np.array([off(x) for x in h])[i]; g=np.diff(ny); k=np.flatnonzero(g>24*60)
    m=lambda x:datetime(1970,1,1)+timedelta(minutes=int(x)); cl=[m(x) for x in ny[k]]; op=[m(x) for x in ny[k+1]]
    f=lambda L:collections.Counter(x.strftime('%a %H') for x in L); print(s,'gaps>24h',len(k)); print(' close (NY hour)',dict(f(cl))); print(' open (NY hour)',dict(f(op)))
    print(' odd close',[x.strftime('%Y-%m-%d %a %H:%M') for x in cl if not(x.weekday()==4 and x.hour==16)][:40]); print(' odd open',[x.strftime('%Y-%m-%d %a %H:%M') for x in op if not(x.weekday()==6 and x.hour in(17,18))][:40])
    # daily: which NY hour has the fewest bars / smallest total move (post-17:00 lull), per trading day Mon-Thu
    d=ny//1440; mod=ny%1440; wd=(d+3)%7; r=np.zeros(len(p)); ok=np.diff(ny)==1; r[1:][ok]=np.abs(np.diff(p))[ok]
    n=0; low=collections.Counter(); D=np.unique(d); days=[x for x in D if (x+3)%7<4]; idx={x:j for j,x in enumerate(days)}; M=np.zeros((len(days),1440),bool); sel=np.isin(d,days); M[[idx[x] for x in d[sel]],mod[sel]]=True
    miss=(~M).mean(0); top=np.argsort(-miss)[:8]; print(' minutes most often missing (NY)',[(f'{q//60:02d}:{q%60:02d}',round(float(miss[q]),2)) for q in top])
    A=~M; c17=A[:,1020:1035].sum(1); c16=A[:,960:975].sum(1); c18=A[:,1080:1095].sum(1); print(' days',len(days),'missing in 17:00-14 exceeds both 16:00-14 and 18:00-14:',int(((c17>c16)&(c17>c18)).sum()),'16 window larger',int((c16>c17).sum()),'18 window larger',int((c18>c17).sum()))
    bad=[m(days[j]*1440).strftime('%Y-%m-%d') for j in np.flatnonzero((c16>c17)|(c18>c17))]; print(' those days',bad[:60])
