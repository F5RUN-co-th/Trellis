"""test_hand.py : signals.py against hand_cases.py, written by another author from the text of cells.md without seeing the code.
python test_hand.py          every case, then the same with every later price changed
python test_hand.py wrong    signals.py with one rule broken at a time: every one has to fail a case"""
import os, sys, types
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import hand_cases as H
import signals as S0
from trades import Desk


def near(a, b): return len(a) == len(b) and all(x[:2] == y[:2] and np.allclose(x[2:], y[2:], rtol=1e-9, atol=1e-9) for x, y in zip(a, b))


def signal(S, c, t, P, upto=None):
    """-> what the case asks for"""
    n = c["cell"]; B = S.breaks(t, P)
    if n in ("A1", "A2"): r = [(int(t[b[0]]) + 1, b[1], float(b[2])) for b in B]
    elif n == "C1": r = S.structure(t, P)
    elif n == "C2": q, X = S.waves(t, P); r = [(int(a), x.tolist()) for a, x in zip(q, X)]
    elif n == "B6": r = S.back(t, P, B)
    elif n in ("B1", "B2", "B3", "B4", "B5"): r = S.split(t, P, B)[n]
    elif n == "G2": i, ok, up, lo = S.levels(t, P, S.opens(t)); r = [(int(t[i[k]]), float(up[k]), float(lo[k])) for k in np.flatnonzero(ok)]
    else: r = S.votes(t, P)
    return r if upto is None else [x for x in r if x[0] <= upto]


def good(S, c):
    r = signal(S, c, *c["make"]()); w = c["expect"]
    if c["cell"] == "C2": d = dict(r); return all(k in d and np.allclose(d[k], v, rtol=1e-9, atol=1e-9) for k, v in w.items()) if w else not r
    if c["cell"] == "G2": d = {x[0]: x[1:] for x in r}; return all(x[0] in d and np.allclose(d[x[0]], x[1:], rtol=1e-9, atol=0) for x in w) and not any(a <= q < b for q in d for a, b in c.get("absent", []))
    return near(r, w)


def blind(S, c):
    """the last signal minute of the case: change every price from that minute on"""
    t, P = c["make"](); r = signal(S, c, t, P)
    if not r: return True
    m = r[-1][0]; m += c["cell"] == "G2"; return signal(S, c, *H.FUTURE(t, P, m), m) == r


def fill(S, f):
    t, P, hf = f["make"](); kind, q, price, side, life = f["order"]; D = types.SimpleNamespace(t=t, P=P, path=types.SimpleNamespace(hf=hf)); dec = np.array([q]); w = f["expect"]
    if kind == "limit":
        at, px, _, _ = Desk.limit(D, dec, np.array([price]), 10, q + life - 1, q + 10 ** 6, side); got = (None, None) if at[0] < 0 else (int(t[at[0]]), float(px[0])); ok = got == w if w[0] is None else got[0] == w[0] and abs(got[1] - w[1]) < 1e-9
        if "fallback" in f: i, e = S.enter(t, dec + life); ok &= bool(e[0]) and int(t[i[0]]) == f["fallback"][0] and abs(P[0, i[0]] - f["fallback"][1]) < 1e-9
        return ok
    up, lo = (price if kind == "stop_pair" else (price, -np.inf) if side > 0 else (np.inf, price)); i, e = S.enter(t, dec); at, buy, sell = S.touch(D, i, e, dec, np.array([up]), np.array([lo]), life); p = {s: float(x[0]) for s, x in ((1, buy), (-1, sell)) if np.isfinite(x[0])}
    if w[0] is None: return at[0] < 0 and not p
    want = w[1] if isinstance(w[1], dict) else {(w[2] if len(w) > 2 else side): w[1]}; return int(t[at[0]]) == w[0] and p.keys() == want.keys() and all(abs(p[k] - want[k]) < 1e-9 for k in p)


def go(S, show=True):
    bad = []
    for c in H.CASES:
        for n, f in (("", good), (" · later prices changed", blind)):
            try: v = f(S, c)
            except Exception as e: v = False; n += f" · {type(e).__name__} {e}"
            if not v:
                bad.append(c["name"] + n)
                if show: print("  FAIL", c["name"] + n, "|", c["why"], "|", c.get("reading", ""), "\n       got ", str(signal(S, c, *c["make"]()))[:300] if "Error" not in n else "", "\n       want", str(c["expect"])[:300])
    for f in H.FILLS:
        try: v = fill(S, f)
        except Exception as e: v = False; print(type(e).__name__, e)
        if not v:
            bad.append(f["name"])
            if show: print("  FAIL", f["name"], f["why"], f["expect"])
    return bad


WRONG = [("P[1, a:n].max()", "P[1, a:b].max()"), ("P[3, n:b] > hi", "P[1, n:b] > hi"), ("P[3, n:b] > hi", "P[3, n:b] >= hi"), ("self.hi = self.lo = c", "pass"), ("hours=range(8, 22), back=DAY", "hours=range(6, 22), back=DAY"), ("if k < back: continue\n            z = run(C[k - back:k]", "z = run(C[max(k - back, 0):k]"), ("top[1] > top[0] and low[1] > low[0]", "top[1] > top[0] or low[1] > low[0]"), ("top[1] > top[0] and", "top[1] >= top[0] and"),
    ("(c - w.at)", "w.mode * (c - w.at)"), ("(last - w.since)", "(last - w.since + 1)"), ("m0 + 60)", "m0)"), ("(W[0].up - W[0].dn) / W[0].n", "(W[2].up - W[2].dn) / W[0].n"), ("P[3, k - 1]; S", "P[3, min(k, len(t) - 1)]; S"), ("sliding_window_view(x, n)[:-1]", "sliding_window_view(x, n)[1:]"), ("k = e - f > FULL; u", "k = e - f >= FULL; u"), ("k = e - f > FULL; u", "k = e - f > 0; u"), ("z.max() >= 30", "z.max() >= 5"), ("(v[k] * 60 ** .5)", "1"), ("(v[k] * 60 ** .5)", "(v[k + 5] * 60 ** .5)"), ("int(z.argmax()) + 1", "int((z >= 30).argmax()) + 1"), ("(d * DAY - 120, d * DAY + 120)", "(d * DAY - 4400, d * DAY + 120)"),
    ("rv[k] > m1[k]", "rv[k] >= m1[k]"), ("rg[k] < m2[k]", "rg[k] <= m2[k]"), ("g[d] > m3[d]", "g[d] >= m3[d]"), ("% DAY >= 540", "% DAY >= 480"), ("% DAY >= 540", "% DAY + 1 >= 540"), ("t[i] - 60)), i)", "t[i] - 61)), i)"), ("t[i] - 60)), i)", "t[i] - 59)), i)"), ("[x] - lv) > 0).any()", "[x] - lv) >= 0).any()"), ("% DAY, 60)):i + 1]", "% DAY, 480)):i + 1]"), ("% DAY, 60)):i + 1]", "% DAY, 0)):i + 1]"), (">= half - EPS)", "> half + EPS)"), ("w.mode == s and s * (P[3, i] - w.at) >= half - EPS", "w.mode == s"),
    ("far[:-1] >= s", "far[1:] >= s"), ("far[:-1] - half", "far[1:] - half"), ("s * lv + half - EPS", "s * lv + half + EPS"), ("s * lv + half - EPS", "s * lv"), ("+ 1 < 1380", "< 1440"), ("+ 1, -s))", "+ 1, s))"), ('"08:20"', '"09:30"'), ('("Europe/London", "08:00")', '("UTC", "08:00")'), ("width=.5", "width=1."), ("s * (O[k] - lv) + hf[k] >= -EPS", "s * (O[k] - lv) >= -EPS"), ("lv - s * hf[k]", "lv"), ("s * (far - lv) + hf[k] >= -EPS", "s * (far - lv) >= -EPS"), ("< dec + life)", "<= dec + life)"), ("q = ok & (at < 0)", "q = ok & True"),
    ("len(c) > max(spans)", "len(c) >= 2"), ("len(c) > max(spans)", "len(c) > max(spans) + 1"), ('"17:00"), C.server(NY, d, "18:05")', '"18:05"), C.server(NY, d, "18:05")'), ("sum(np.sign(c[-1] - c[-1 - n]) for n in spans)", "np.sign(c[-1] - c[-1 - spans[0]])"), ("if s and enter", "if enter")]


def main():
    bad = go(S0); print("HAND", "PASS" if not bad else "FAIL", len(H.CASES) + len(H.FILLS) - len({b.split(" · ")[0] for b in bad}), "of", len(H.CASES) + len(H.FILLS))
    if bad or sys.argv[1:] != ["wrong"]: return bool(bad)
    src = open(S0.__file__, encoding="utf-8").read(); miss = 0
    for a, b in WRONG:
        if a not in src: print("  NOT IN THE CODE", a); miss += 1; continue
        M = types.ModuleType("m"); M.__file__ = S0.__file__; exec(compile(src.replace(a, b, 1), "m", "exec"), M.__dict__); hit = go(M, False); miss += not hit; print("  ok  " if hit else "  MISSED", a, "->", b, "|", len(hit), (hit or [""])[0], flush=True)
    print("WRONG", "PASS" if not miss else "FAIL", len(WRONG) - miss, "of", len(WRONG)); return bool(miss)


if __name__ == "__main__": sys.exit(int(main()))
