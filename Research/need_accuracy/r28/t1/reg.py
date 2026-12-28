import sys
sys.stdout.reconfigure(encoding='utf-8')
L=[l for l in open('Research/RESEARCH_REGISTER.md',encoding='utf-8').read().splitlines() if l.startswith('|')][2:]
a,b,n=map(int,sys.argv[1:4])
for i,l in enumerate(L,1):
    if a<=i<=b: print(i,l[:n],'\n')
