"""whya.py <main.pkl> <in.pkl> <pkl...>: every trade that still differs, sorted by reason: before 2012 / no gold price in the 6 minutes before / unexplained"""
import pickle, sys, collections, numpy as np
O, x = pickle.load(open(sys.argv[1], "rb")), pickle.load(open(sys.argv[2], "rb")); t = x["t"]; N = {}; Y12 = 15340 * 1440
for f in sys.argv[3:]: N.update(pickle.load(open(f, "rb")))
end = int(t[-1]) + 1; S = lambda a: {(int(q), int(s), int(z)) for q, s, z in zip(*a) if q <= end}; T = collections.Counter(); left = collections.defaultdict(list); equal = 0
for k in sorted(N, key=str):
    A = O[k]; a = S(A[0] if isinstance(A, list) else A); b = S(N[k][0] if isinstance(N[k], list) else N[k]); equal += a == b
    for side, d in (("main only", a - b), ("indep only", b - a)):
        for q, s, z in d:
            i = np.searchsorted(t, q) - 1; why = "before 2012" if q < Y12 else "no price just before" if q - t[i] > 6 else "UNEXPLAINED"; T[k[0], side, why] += 1
            if why == "UNEXPLAINED": left[k].append((side, q, s))
print("channels", len(N), "equal on every trade", equal); [print(*k, v) for k, v in sorted(T.items())]; print("unexplained", sum(map(len, left.values()))); [print(k[0], k[1][:20], k[2][-1], len(v), sorted(v, key=lambda e: e[1])[:3]) for k, v in left.items()]
