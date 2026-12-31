import sys; sys.argv = ["x"]; src = open("tie.py").read().split("for m in Q.TFS[:3]:")[0]; exec(src)
for seed in (18, 19):
    t, P, V = sig_bars.fake(seed)[:3]
    for m in Q.TFS:
        end, o, h, l, c, v = Q.bars(t, np.vstack([P, V]), m); a = main(o, h, l, c, v, end); b = W.signals(o, h, l, c, v, end); idx = lambda n: np.flatnonzero((sg(a[n]) != sg(b[n])) & (np.arange(len(c)) >= 1000))
        hi, lo = W.hh(h, 14), W.ll(l, 14); x = W.ratio(-100 * (hi - c), hi - lo, -50.); g = np.minimum.reduce([abs(x - W.lag(x)), abs(x + 20), abs(x + 80)]); i = idx("O05 Williams เหตุการณ์"); p = (end - 1) // 1440; f = np.r_[True, p[1:] != p[:-1]]; k = np.cumsum(f) - 1; s = np.flatnonzero(f); y = (h + l + c) / 3; A, B = np.cumsum(y * v), np.cumsum(v); vw = (A - np.r_[0, A][s][k]) / (B - np.r_[0, B][s][k]); j = idx("Q12 VWAP วัน สถานะ")
        print(seed, m, "Williams", len(i), g[i].max() if len(i) else 0, "VWAP", len(j), abs(c - vw)[j].max() if len(j) else 0)
