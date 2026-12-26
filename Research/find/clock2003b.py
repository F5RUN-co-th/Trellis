# May-Jul 2003: is there one hour shift that fits, compared with the same months of 2004-2010; price level only
import sys
import numpy as np
sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import de2_clock as C
days, E = C.table([sys.argv[3]], C.fixes(sys.argv[2])); d = days.astype("M8[D]"); yr = d.astype("M8[Y]").astype(int) + 1970; mo = d.astype("M8[M]").astype(int) % 12 + 1
def prof(k, n):
    H = np.arange(-6, 7); Q = np.array([np.nanmedian(E[k][:, 1022 + 60 * h - 7:1022 + 60 * h + 8], 1) for h in H]).T
    print(n, k.sum(), "|", " ".join(f"{h:+d}h:{np.nanmedian(Q[:, j]):.1f}({np.isfinite(Q[:, j]).sum()})" for j, h in enumerate(H)))
print("daily median within +-7 min of 17:02 + h hours, then median over days, bp")
for m in (5, 6, 7, 8, 9): prof((yr == 2003) & (mo == m), f"2003-{m:02d}")
prof((yr == 2003) & np.isin(mo, (5, 6, 7)), "2003 May-Jul")
for y in range(2004, 2011): prof((yr == y) & np.isin(mo, (5, 6, 7)), f"{y} May-Jul")
F = C.fixes(sys.argv[2])
rows = [x.rstrip("\n").split("\t") for x in open(sys.argv[3], encoding="utf-8")]
HI, LO = {}, {}
for x in rows:
    if x[0] >= "2011": break
    q = int(np.datetime64(x[0].replace(".", "-"), "D").astype(int)); HI[q] = max(HI.get(q, 0), float(x[10])); LO[q] = min(LO.get(q, 1e9), float(x[4]))
print("days where the fixing lies outside the whole-day range (bid low .. ask high)")
for y in range(2003, 2011):
    for n, ms in (("May-Jul", (5, 6, 7)), ("Aug-Dec", (8, 9, 10, 11, 12))):
        k = [int(q) for q, a, b in zip(days, yr, mo) if a == y and b in ms]; o = [q for q in k if not LO[q] <= F[q] <= HI[q]]; print(y, n, f"{len(o)}/{len(k)}", [str(np.datetime64(q, "D")) for q in o][:12])
