"""the single trade the two programs differ on: how far was the price from the target at the bar in question"""
import pickle, sys, os
import numpy as np
sys.path[:0] = [os.getcwd()]
import trades as T, market as K
Z = pickle.load(open(sys.argv[1], "rb")); c = Z["C"][181]; r, i, x1, x2 = 29915, 478780, 478788, 478789
print({k: (c[k] if k not in ("dec", "s", "out") else None) for k in c}, "signal", c["s"][r], "dec", c["dec"][r], "out", c["out"][r])
D = T.Desk(Z["t"], Z["P"], Z["sp"], Z["hours"]); P = D.P; e = P[0][i]; way = -int(c["s"][r]); plan = np.array([c["out"][r] - D.t[i]]); d = float(T.distance(D.v[[i]], plan)[0]); goal = e * (1 + way * d)
print("way", way, "entry", e, "distance", d, "target", goal, "price type", P.dtype, D.hf.dtype)
for j in (x1, x2): bid = P[1][j] * 1. - D.hf[j] * P[0][j] / K.PRICE; ask = P[2][j] * 1. + D.hf[j] * P[0][j] / K.PRICE; got = bid if way > 0 else ask; print(j, "high", P[1][j], "low", P[2][j], "side price", got, "beyond the target by", way * (got - goal), "relative", way * (got - goal) / e)
