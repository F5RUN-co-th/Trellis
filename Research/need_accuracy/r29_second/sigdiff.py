"""sigdiff.py <main.pkl> <in.pkl> <indep.pkl> ... : every channel of the independent programs against the main one, entry by entry.
Pairs entries of a key one to one by most equal trades. For each difference: counts and first examples in New York time."""
import pickle, sys, datetime as D
from zoneinfo import ZoneInfo
import numpy as np
SV, NY = ZoneInfo("Europe/Helsinki"), ZoneInfo("America/New_York")
ny = lambda m: (D.datetime(1970, 1, 1) + D.timedelta(minutes=int(m))).replace(tzinfo=SV).astimezone(NY).strftime("%a %y-%m-%d %H:%M")
O, t = pickle.load(open(sys.argv[1], "rb")), pickle.load(open(sys.argv[2], "rb"))["t"]; N = {}
for f in sys.argv[3:]: N.update(pickle.load(open(f, "rb")))
end = int(t[-1]) + 1; S = lambda x: {int(q): (int(s), int(z)) for q, s, z in zip(*x) if q <= end}; full = part = 0; print("last bar", ny(t[-1]))
for k in sorted(N, key=str):
    if k not in O: print("not in main", k); part += 1; continue
    A = [S(x) for x in O[k]]; B = [S(x) for x in (N[k] if isinstance(N[k], list) else [N[k]])]
    if len(A) != len(B): print("entries differ", k, len(A), len(B))
    while A and B:
        n, i, j = max((sum(b.get(q) == v for q, v in a.items()), -i, -j) for i, a in enumerate(A) for j, b in enumerate(B)); a, b = A.pop(-i), B.pop(-j)
        if a == b: full += 1; continue
        part += 1; m, x = sorted(set(a) - set(b)), sorted(set(b) - set(a)); both = set(a) & set(b); opp = sorted(q for q in both if a[q][0] != b[q][0]); out = sorted(q for q in both if a[q][1] != b[q][1])
        print(k[0], k[1][:22], k[2][-1], f"| main {len(a)} ind {len(b)} same {n} | main only {len(m)} ind only {len(x)} side {len(opp)} exit {len(out)} |", "M", [ny(q) for q in m[:2] + m[-1:]], "I", [ny(q) for q in x[:2] + x[-1:]], "S", [ny(q) for q in opp[:2]], "Z", [(ny(q), ny(a[q][1]), ny(b[q][1])) for q in out[:1]])
print("entries equal on every trade", full, "different", part)
