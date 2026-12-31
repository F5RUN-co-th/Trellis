"""whyb.py <r29 folder> <first day> <days> <sig_b.py>: clock and calendar rows of both programs on one made-up market; every differing trade gets a named reason or is listed as unexplained."""
import sys, collections, importlib.util, datetime as D, pickle, os
from zoneinfo import ZoneInfo
import numpy as np
folder, first, days, other = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; sys.path[:0] = [folder]
import sig_clock as S, sig_bars as B, subprocess
t, P, V, X = B.fake(7, first, days); cal = S.fake_calendar(); del X; tmp = f"b_{first}"; pickle.dump(dict(t=t, P=P, V=V, mult=np.ones(len(t)), other={}, cal=cal), open(tmp + ".in", "wb"))
main = collections.defaultdict(list)
for (row, v, e, sig, x), y in S.signals(t, P, cal).items(): main[row, v, x].append(y)
bars = B.signals(t, P, V, {}, rows=(273,))
for (row, v, e, sig, x), y in bars.items(): main[row, v, x].append(y)
subprocess.run([sys.executable, "-B", other, tmp + ".in", tmp + ".out"], check=True, stdout=subprocess.DEVNULL); ind = pickle.load(open(tmp + ".out", "rb"))
SV, NY, LN = (ZoneInfo(z) for z in ("Europe/Helsinki", "America/New_York", "Europe/London")); loc = lambda m, z: (D.datetime(1970, 1, 1) + D.timedelta(minutes=int(m))).replace(tzinfo=SV).astimezone(z)
def easter(y): a, b, c = y % 19, y // 100, y % 100; h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30; k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7; m = (a + 11 * h + 22 * k) // 451; return D.date(y, (h + k - 7 * m + 114) // 31, (h + k - 7 * m + 114) % 31 + 1)
def bank(d):
    e = easter(d.year); mon = d.weekday() == 0
    return d in (e - D.timedelta(2), e + D.timedelta(1), D.date(2012, 6, 4), D.date(2012, 6, 5)) or mon and (d.month == 5 and (d.day <= 7 or d.day >= 25) or d.month == 8 and d.day >= 25) and d != D.date(2012, 5, 28) or (d.month, d.day) in ((1, 1), (12, 25), (12, 26)) or d.month == 1 and d.day <= 3 and mon or d.month == 12 and d.day in (27, 28) and d.weekday() <= 1
def why(row, q, side):
    i = np.searchsorted(t, q); before = i > 0 and q - t[i - 1] - 1 <= 5; after = i < len(t) and t[i] - q <= 5; l = loc(q, NY)
    if not before: return "no gold bar in the 5 minutes before" + ("" if after else ", none after either")
    if side == "ind" and not after: return "no gold bar to enter on"
    if q < 15340 * 1440 + 0: return "before 2012, never counted"
    if row in (73, 180) and l.weekday() == 0: return "Monday: main uses Friday as the day before"
    if row == 225 and bank(loc(q, LN).date()): return "UK bank holiday: main still enters"
    return "UNEXPLAINED"
end = int(t[-1]) + 1; tot = collections.Counter(); same = 0; n = 0; lost = []
f = lambda x: {int(q): (int(s), int(z)) for q, s, z in zip(*x) if q <= end}
rows = {k[0] for k in ind}; miss = [k for k in main if k[0] in rows and k not in ind]; print("keys main", sum(k[0] in rows for k in main), "ind", len(ind), "missing", miss, [k for k in ind if k not in main])
for k in ind:
    if k not in main: continue
    A, Z = [f(x) for x in main[k]], [f(x) for x in ind[k]]; assert len(A) == len(Z), k
    while A:
        _, i, j = max((sum(b.get(q) == v for q, v in a.items()), -i, -j) for i, a in enumerate(A) for j, b in enumerate(Z)); a, b = A.pop(-i), Z.pop(-j); n += 1; same += a == b
        for q in set(a) ^ set(b): r = why(k[0], q, "main" if q in a else "ind"); tot[k[0], "main only" if q in a else "ind only", r] += 1; lost += [(k[0], str(loc(q, NY))[:16], "main" if q in a else "ind")] if r == "UNEXPLAINED" else []
        for q in set(a) & set(b):
            if a[q] != b[q]: tot[k[0], "both, side or exit differ", "UNEXPLAINED"] += 1; lost.append((k[0], str(loc(q, NY))[:16], a[q], b[q]))
print("market", loc(t[0], NY), loc(t[-1], NY), "entries", n, "equal", same)
for x, c in sorted(tot.items(), key=str): print(c, x)
print("unexplained", len(lost), lost[:12]); os.remove(tmp + ".in"); os.remove(tmp + ".out")
