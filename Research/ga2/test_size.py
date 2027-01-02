"""test_size.py [runs] : H1-H3 on made-up targets, 2012-2020, one value a day or 16 hours a day. Nothing to know: the cell must not pass. A size that really changes from week to week: it must be seen. Memory .97 is only printed: there the 20-day mean is nearly as good as any model. The old rule (20-day mean only) is printed beside it"""
import sys
import numpy as np
import more as M
DAYS = np.arange(15340, 18628); DAYS = DAYS[(DAYS + 3) % 7 < 5]; LINE = 4.6


def world(g, hours, rho, sd=.4, apart=0.):
    """log size of the day = AR(1) with memory rho, SD sd; rho = 0 = nothing to know; apart = how much the hours differ in size"""
    n = len(DAYS); s = np.zeros(n)
    if rho:
        e = g.normal(0, sd * (1 - rho ** 2) ** .5, n)
        for k in range(1, n): s[k] = rho * s[k - 1] + e[k]
    y = np.abs(g.normal(0, 1, (n, hours))) * np.exp(s)[:, None] * (1 + apart * np.sin(np.arange(hours) / hours * 2 * np.pi)) if hours > 1 else np.exp(s + g.normal(0, .35, n))[:, None]; c = np.vstack([np.zeros(hours), np.cumsum(y, 0)]); m = lambda w: np.vstack([np.full((w, hours), np.nan), (c[w:-1] - c[:-w - 1]) / w]); F = [m(w) for w in (1, 5, 20, 60)]
    if hours > 1: a = F[1].mean(1, keepdims=True); F = [F[0], np.broadcast_to(a, y.shape), F[2], np.broadcast_to(F[0].mean(1, keepdims=True), y.shape)]
    day = np.repeat(DAYS, hours); hour = np.tile(np.arange(hours), n); y1 = y.ravel(); X = np.column_stack([f.ravel() for f in F]); return [a / b for a, b in M.better(day, y1, M.yearly(day, X, y1, key=hour, tied=(0, 2)) if hours > 1 else M.yearly(day, X, y1), m(20).ravel(), M.past(day, y1, hour), M.past(day, y1))]


def main(runs=60):
    bad = 0
    for hours, sd, apart in ((1, .4, 0.), (16, .4, 0.), (16, .2, .3), (16, .2, .6)):
        for rho, want in ((0, False), (.9, True), (.97, None)):
            g = np.random.default_rng(17); r = np.array([world(g, hours, rho, sd, apart) for _ in range(runs)]); old, new = (r[:, 0] < -LINE).sum(), (r < -LINE).all(1).sum(); know = (r[:, 1:] < -LINE).all(1).sum(); ok = know >= .8 * runs if want else want is None or know == 0; bad += not ok; print("ok  " if ok else "FAIL", f"{hours} a day, hours +-{apart:.0%}, SD {sd}, memory {rho}: known ahead {know} of {runs}, and better than the 20-day mean {new} · the old rule passes {old} · middle t {np.median(r, 0).round(1).tolist()}", flush=True)
    print("SIZE", "FAIL" if bad else "PASS"); return bool(bad)


if __name__ == "__main__": sys.exit(int(main(*map(int, sys.argv[1:]))))
