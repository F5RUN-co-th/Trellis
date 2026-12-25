# HYPOTHETICAL: repeat the false-"survive" check with real sampling luck in the win rate
import sys; sys.path.insert(0,sys.argv[1]); import goal_measure as g
sys.stdout.reconfigure(encoding="utf-8")
for p,b,r,pw,nw in ((.50,1,5,1,100),(1/3,2,5,1,100),(.375,2,5,1,100),(.375,2,5,4,100),(.375,2,5,4,470)):
    o=[sum(g.verdict(g.measure(*g.weeks(*g.fake(p,b,r,pw,nw,1000+s,balanced=B)),n=600,outer=60,inner=200))=="รอด" for s in range(60)) for B in (True,False)]
    print(f"p={p:.3f} {b}:1 {pw}/wk {nw}wk  fixed win rate {o[0]}/60 · random win rate {o[1]}/60",flush=True)
