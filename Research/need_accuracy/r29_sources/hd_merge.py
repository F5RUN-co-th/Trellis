# HistData zips -> one CSV per symbol; asserts year<=2020, sorted, unique
import zipfile,sys,io,re,hashlib,collections,datetime as dt
R=sys.argv[1]
for s in ("SPXUSD","WTIUSD","BCOUSD","UDXUSD"):
    out=f"{R}/{s}_M1_2011_2020.csv";n=0;prev='';bad=collections.Counter();first=None
    with open(out,'w',newline='\n') as w:
        w.write("time_raw,open,high,low,close\n")
        for y in range(2011,2021):
            z=zipfile.ZipFile(f"{R}/raw/histdata/{s}/{y}.zip"); assert z.testzip() is None
            names=z.namelist(); c=[x for x in names if x.lower().endswith('.csv')];assert len(c)==1,names
            k=0;f0=None;gap=[x for x in names if x.lower().endswith('.txt')]
            for l in io.TextIOWrapper(z.open(c[0]),encoding='ascii'):
                p=l.strip().split(';')
                if not re.fullmatch(r'\d{8} \d{6}',p[0]): bad['fmt']+=1;continue
                if p[0][:4]!=str(y): bad['year'+p[0][:4]]+=1
                if p[0]>='2021': bad['drop2021']+=1;continue
                if p[0]==prev: bad['dup']+=1;continue
                if p[0]<prev: bad['unsorted']+=1
                o,h,lo,cl=map(float,p[1:5])
                if not(lo<=min(o,cl) and h>=max(o,cl) and lo>0): bad['ohlc']+=1
                w.write(p[0]+','+','.join(p[1:5])+'\n');prev=p[0];k+=1;f0=f0 or p[0];first=first or p[0]
            n+=k;print(s,y,c[0],k,f0,prev,flush=True)
    print('==',s,n,first,prev,dict(bad),hashlib.sha256(open(out,'rb').read()).hexdigest())
