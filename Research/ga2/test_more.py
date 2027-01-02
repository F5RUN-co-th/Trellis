"""test_more.py : D5 and D6 against a walk bar by bar written from cells.py, on random prices. `wrong` = one fault at a time in more.py, each has to be seen. The other cells of more.py are checked by hand-made cases"""
import os, sys, types
import numpy as np
import more as M0
from test_trades import PR, far, first, same, slip, world


def walk(D, a, s, end, minutes, rule):
    """rule: None, 30 (D5) or "even" (D6)"""
    O, H, L, C = D.P; hf = D.path.hf; t = D.t; px = O[a]; R = far(D, a, minutes); stop = px * (1 - s * R); sl = slip(D, a, minutes) * px; k = a; x = None; hit = False; moved = False; best = -1e9
    while x is None:
        near = O[k] - s * hf[k]; worst = L[k] - hf[k] if s > 0 else H[k] + hf[k]
        if rule == 30 and k > a and t[k] >= t[a] + 30 and not moved:
            moved = True
            if s * (C[k - 1] - px) < 0: x = O[k]; break
        if t[k] >= end and k > a: x = O[k]; break
        if k > a and s * (near - stop) <= 1e-9: x, hit = O[k], True; break
        if s * (worst - stop) <= 1e-9: x, hit = (stop + s * hf[k] if s * (px - stop) > hf[k] or moved and rule == "even" else px) - s * sl, True; break
        best = max(best, s * ((H[k] if s > 0 else L[k]) - px))
        if rule == "even" and not moved and best >= R * px - 1e-9: moved = True; stop = px * (1 + s * .39 / PR)
        k += 1
    g = s * (x - px) / px * PR; return (g, g - (hf[a] / px + hf[k] / O[k]) * PR, g - D.low[a] - D.low[k]), k, hit, moved


def check(M, seeds, N=None):
    N = {} if N is None else N; bad = []; add = lambda n, k: N.__setitem__(n, N.get(n, 0) + int(k))
    for seed in seeds:
        for calm in (0, 1):
            D, g = world(seed, calm); D.P[3] = np.clip(D.P[3], D.P[2], D.P[1]); q = np.sort(g.choice(np.arange(D.t[1500], D.t[-200]), 1500, replace=False)); hold = g.choice([20, 60], len(q)); i, j, why = D.open(q, q + hold); ok = why == 0; q, i, j, hold = q[ok], i[ok], j[ok], hold[ok]; side = g.choice([-1, 1], len(q)); plan = q + hold - D.t[i]; E, B = M.early(D, i, j, side, plan), M.breakeven(D, i, j, side, plan)
            for n in range(len(q)):
                z = [walk(D, i[n], side[n], q[n] + hold[n], plan[n], r) for r in (None, 30, "even")]
                for name, R, w in (("D5", E, z[1]), ("D6", B, z[2])):
                    if not same(R[0][:, n], z[0][0]): bad.append(name + " base")
                    if not (same(R[1][:, n], w[0]) and R[2][n] == w[1] and R[3][n] == w[2]): bad.append(name)
                    add(name + " differs", w[1] != z[0][1] or w[0] != z[0][0])
                add("D6 moved", z[2][3]); add("trades", 1)
    return bad


WRONG = [("wait=30", "wait=29"), ("desk.P[3][k - 1]", "desk.P[3][k]"), ("- desk.P[0][i]) < 0", "- desk.P[0][i]) > 0"), ("np.where(bad, k, j), plan=plan", "np.where(bad, k, j)"), ("& (k < j); a", "; a"), ("b = m[q] + 1", "b = m[q]"), ("(1 + s * cost / PRICE)", "(1 - s * cost / PRICE)"), ("(1 + s * cost / PRICE)", "1."), (">= d * e - EPS", ">= 2 * d * e - EPS"), (">= d * e - EPS", ">= d * e / 2"), ("H[k], L[k]) - e", "L[k], H[k]) - e"), ("+ hf[k] - slip[q]", "+ hf[k]"), ("+ hf[k] - slip[q]", "- slip[q]"), ("hit & ~jump", "hit"), ("(i + w < last)", "(i + w <= last)"), ("last = np.where(st, x, j)", "last = j"), ("x[q], st[q] = k, hit", "x[q] = k")]


def main():
    N = {}; bad = check(M0, range(3), N); print("MORE", "PASS" if not bad else "FAIL", N, {b: bad.count(b) for b in set(bad)}, flush=True); ok = not bad and min(N["D5 differs"], N["D6 differs"], N["D6 moved"]) >= 50
    if not ok or sys.argv[1:2] != ["wrong"]: return not ok
    src = open(M0.__file__, encoding="utf-8").read(); miss = 0; a, b = (int(x) for x in sys.argv[2:4]) if len(sys.argv) > 2 else (0, 1); todo = WRONG[a::b]
    for x, y in todo:
        if src.count(x) != 1: print("  NOT ONCE IN THE CODE", x, src.count(x)); miss += 1; continue
        M = types.ModuleType("m"); exec(compile(src.replace(x, y), "m", "exec"), M.__dict__)
        try: hit = check(M, range(2))
        except Exception as e: hit = [type(e).__name__]
        miss += not hit; print("  ok  " if hit else "  MISSED", x, "->", y, "|", *sorted({*hit})[:3], flush=True)
    print("WRONG", "PASS" if not miss else "FAIL", len(todo) - miss, "of", len(todo)); return bool(miss)


if __name__ == "__main__": sys.exit(int(main()))
