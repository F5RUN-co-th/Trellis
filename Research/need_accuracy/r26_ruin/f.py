import re,math,numpy as np
src=open('e.py').read().split("sig=1.05\nimport sys")[0]
exec(src)
sig=1.05;half=3;dt=1;phi=.5**(dt/half);T=Tm(phi)
ph=[sum(phi**i for i in range(j)) for j in range(1,60)]
conv15=ph[14]/(sig*15**.5);pk=max(p/(sig*(j+1)**.5) for j,p in enumerate(ph))
print("r15/s",conv15,"peak/s",pk)
for lab,s in(("r15=.019",.019/conv15),("peak r=.040",.0404/pk),("peak .045",.045/pk),("peak .05",.05/pk)):
    print(lab,"s",round(s,4),"info nats/yr",round((s/sig)**2/2*MIN,1))
    for c in(.39,.33,.28,.16):
        a=shot(s,T,sig,c,dt);b=ctrl(s,T,sig,c,dt);print("  c",c,"fixed $/yr %.0f"%a[0],"N %.1f net %.2f"%(a[4],a[3]) if len(a)>1 else "","| control $/yr %.0f"%b[0],"b %.1f a %.1f N %.1f net %.2f"%(b[1],b[2],b[4],b[3]) if len(b)>1 else "",flush=True)
def nd(f,c,T):
    lo,hi=0,.6
    for _ in range(9):
        m=(lo+hi)/2
        if f(m,T,sig,c,dt)[0]>=Y:hi=m
        else:lo=m
    return hi*conv15,hi*pk
print("c=.33 fixed",nd(shot,.33,T),"ctrl",nd(ctrl,.33,T))
# refinement check: finer z grid
exec(src.replace("np.linspace(-5,5,101)","np.linspace(-6,6,241)"));T=Tm(phi)
print("refined c .28: fixed",nd(shot,.28,T),"ctrl",nd(ctrl,.28,T))
print("curved line h=((x+d)/d)^-q, h(100)=.02")
L=math.log(50)
for d in(1e9,100,50,25,10,5):
    q=L/math.log1p(100/d);th=lambda x:(q+1)/(x+d);h=lambda x:(1+x/d)**-q
    print("d",d,[(x,round(th(x),4),round(math.sqrt(2*.39*th(x)),3)) for x in(25,50,100,200)],"line100 chg %.0f%%"%(100*(math.sqrt(th(100)/(L/100))-1)),"P(hit 50)<=%.3f"%(h(100)/h(50)),"P(hit 25)<=%.3f"%(h(100)/h(25)))
print("info/yr needed for $132.5 at net m: ",[(m,round(132.5/m*TH*(m+.39)**2/(4*m),2)) for m in(.1,.2,.39,1,3)])
