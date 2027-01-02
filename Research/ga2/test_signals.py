"""test_signals.py : the signals against other code of the project on random prices, then the future must not matter. Hand-made prices: hand_cases.py"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import signals as S
from trades import Desk
DAY = 1440; ok = []


def t_(n, v): ok.append(bool(v)); print("  ok  " if v else "  FAIL", n, flush=True)


def prices(seed, n=40):
    """n weekdays 01:00-24:00 with missing minutes"""
    g = np.random.default_rng(seed); d = [x for x in range(15340, 15340 + 2 * n) if (x + 3) % 7 < 5][:n]; t = np.concatenate([x * DAY + np.arange(60, DAY) for x in d]); t = t[g.random(len(t)) > .02]; r = g.standard_t(4, len(t)) * 1.5e-4; c = 1600 * np.exp(np.cumsum(r)); o = np.r_[1600., c[:-1]] * np.exp(g.normal(0, 3e-5, len(t))); w = np.abs(g.normal(0, 1e-4, (2, len(t)))); return t, np.stack([o, np.maximum(o, c) * (1 + w[0]), np.minimum(o, c) * (1 - w[1]), c]), np.full(len(t), .3)


def every(t, P):
    """all signals as (minute, ...) lists"""
    B = S.breaks(t, P); q, X = S.waves(t, P); return {"A": [(int(t[b[0]]) + 1, b[1], float(b[2])) for b in B], "C1": S.structure(t, P), "C2": [(int(a), *np.round(x, 9)) for a, x in zip(q, X)], "B6": S.back(t, P, B), **S.split(t, P, B), "G3": S.votes(t, P, (2, 3, 5))}


def slow(D, at, px, j, stop, slip, s):
    """one trade bar by bar, written from r29_rules.md section 2: buy is stopped when the low bid <= stop, sell when the high ask >= stop"""
    O, H, L = D.P[:3]; hf = D.path.hf; out, x = None, j
    for k in range(at, j):
        if k > at and (O[k] - hf[k] <= stop if s > 0 else O[k] + hf[k] >= stop): out, x = s * (O[k] - px), k; break
        if L[k] - hf[k] <= stop if s > 0 else H[k] + hf[k] >= stop: out, x = -max(abs(px - stop) - hf[k], 0) - slip, k; break
    return (s * (O[j] - px) if out is None else out) / px * S.PRICE - (hf[at] / O[at] + hf[x] / O[x]) * S.PRICE, x


def main():
    import c10_ms_features as M; from sig_more import events
    for seed in range(3):
        t, P, sp = prices(seed); B = S.breaks(t, P); t_(f"breaks = sig_more.events, {len(B)}", sorted((int(t[b[0]]) + 1, b[1]) for b in B) == sorted((int(a[0]), int(a[1])) for a in events(t, P)["ทะลุ"]))
        for d in (.5, 2., 5.): x = P[3, :4000].tolist(); a, b = S.run(x, d).turns, M.swings_from_dc(x, d); t_(f"turns = swings_from_dc at {d}, {len(a)}", a == [(1 if k == "H" else -1, p) for k, p in b] and len(a) > 3)
        full = every(t, P); g = np.random.default_rng(seed); cuts = g.choice(np.arange(len(t) // 2, len(t)), 12, replace=False); bad = []
        for k in cuts.tolist():
            Q = P.copy(); Q[:, k:] *= np.exp(g.normal(0, .02, len(t) - k)); Q[1, k:], Q[2, k:] = Q[:, k:].max(0), Q[:, k:].min(0); new = every(t, Q); m = int(t[k]); bad += [(n, m) for n in full if [x for x in full[n] if x[0] <= m] != [x for x in new[n] if x[0] <= m]]
        t_(f"changed future, same signals up to the minute: 12 cuts {bad[:4]}", not bad)
        D = Desk(t, P, sp, np.full(24, .39)); dec = np.array([t[b[0]] + 1 for b in B]); side = np.array([b[1] for b in B]); lv = np.array([b[2] for b in B]); end = (dec // DAY + 1) * DAY - 10
        for s in (1, -1):
            q = side == s; k, now, late, at, d0, d1, _, _ = S.retest(D, dec[q], s, lv[q], end[q]); got = at >= 0; t_(f"limit at the level: {got.sum()} of {len(got)} filled, no fill = 0, stop never further than at once", got.any() and not late[:, ~got].any() and (d1[got] <= d0[got] + 1e-9).all())
            k, a, b = S.target(D, dec[q], s, end[q])[:3]; t_("target changes some trades and not all", 0 < (np.abs(a[0] - b[0]) > 1e-9).sum() < a.shape[1])
            k, x, got = S.waiting(D, np.arange(t[1500] // 15 * 15 + 15, t[-50], 15), s); full_ = D.path.hf[1500] * 2 / P[0][1500] * 4132.477; t_(f"limit that is filled pays one spread less (mean {x[got].mean():.3f}), all {x.mean():+.3f}", got.any() and (~got).any() and abs(x[got].max() + full_) < .02)
        (e, r, i, j, st), (e2, r2, *_ ) = S.straddle(D, np.array([d * DAY + h * 60 for d in np.unique(t // DAY)[3:-1] for h in (2, 10, 15)])); t_(f"orders on both sides: {len(e)} trades, against {len(e2)}", len(e) > 20 and len(e2) <= len(e) and (j > i - 1).all() and np.isfinite(r).all())
        z = g.choice(np.arange(1500, len(t) - 400), 400, replace=False); jj = z + g.integers(1, 300, 400); px = P[0][z] * (1 + g.normal(0, 2e-4, 400)); far = g.uniform(3e-4, 4e-3, 400) * px; sl = g.uniform(0, .5, 400)
        for s in (1, -1): R = S.held(D, z, px, jj, px - s * far, sl, s); w = [slow(D, *x, s) for x in zip(z.tolist(), px.tolist(), jj.tolist(), (px - s * far).tolist(), sl.tolist())]; t_(f"result of a trade = bar by bar, {int(R[4].sum())} stopped of 400", np.allclose(R[1], [x[0] for x in w], atol=1e-9) and R[3].tolist() == [x[1] for x in w])
        w = S.opens(np.arange(5600 * 1440, 5621 * 1440)); t_("market opens: three a day on 15 working days of three weeks, none on a weekend", len(w) == 45 and len({int(x) // 1440 % 7 for x in w}) == 5)
        V = S.votes(t, P, (2, 3, 5)); F = S.follow(D, V, lambda q: (q // DAY + 1) * DAY - 10); t_(f"trend: {len(V)} votes, {len(F)} trades, never two at once, never twice in one turn", len(F) > 2 and len(F) <= sum(a[1] != b[1] for a, b in zip(V, V[1:])) + 1 and all(a[2] != b[2] for a, b in zip(F, F[1:])) and all(a[1] <= b[0] for a, b in zip(F, F[1:])))
    print("TEST", "PASS" if all(ok) else "FAIL", sum(ok), "of", len(ok)); return not all(ok)


if __name__ == "__main__": sys.exit(int(main()))
