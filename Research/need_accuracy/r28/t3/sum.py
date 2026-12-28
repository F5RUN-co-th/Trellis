import sys, math
from collections import defaultdict
D=defaultdict(dict)
for f in sys.argv[1:]:
    for l in open(f,encoding='utf-8'):
        if l.startswith("R|"): q=l.strip().split("|"); D[(q[2],q[3])][q[1]]=[float(x) for x in q[4:]]
UP=(.073,.049,.060); N=("IN2tree","IN2lin","MA1tree","+T1","+J1","+V1")
def ms(v): m=sum(v)/len(v); s=(sum((x-m)**2 for x in v)/max(len(v)-1,1))**.5; return m,1.96*s/len(v)**.5
for (n,g),d in sorted(D.items(), key=lambda x:(-float(x[0][1]),x[0][0])):
    S=sorted(d); o=ms([d[s][0] for s in S]); t=f"{n} | planted {g} | seeds {len(S)} | oracle {o[0]:.3f} | linear share {ms([d[s][1] for s in S])[0]:.2f}"; best=-9
    k=min(len(d[s]) for s in S)-2; cov=[]; m3=[]
    for j in range(max(len(d[s]) for s in S)-2):
        v=[d[s][2+j] for s in S if len(d[s])>2+j]; m,e=ms(v); t+=f" | {N[j]} {m:+.3f}+-{e:.3f}"+(f"(n{len(v)})" if len(v)<len(S) else "")
        if j<3: m3.append(m); cov.append(m-e>UP[j])
    t+=" | COVERED" if any(cov) else " | HOLE" if float(g)>0 and max(m3)<.25*float(g) else " | partly"
    print(t if float(g) else t.rsplit(" | ",1)[0])
