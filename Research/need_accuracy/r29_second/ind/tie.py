import importlib.util, os, sys
import numpy as np
r = os.path.abspath("../git124/Research/need_accuracy/r29"); sys.path[:0] = [r, os.path.join(r, "..", "..", "..", "Scripts")]
import sig_bars, in1_path as Q
from in1_ind import signals as main
def load(p):
    s = importlib.util.spec_from_file_location("m", p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
W, X, T = load("indW/ind_w.py"), load("indX/ind_x.py"), load("indV/ind_v.py"); t, P, V = sig_bars.fake(17)[:3]; sg = lambda x: np.sign(np.nan_to_num(np.asarray(x, float))).astype(int)
for m in Q.TFS[:3]:
    end, o, h, l, c, v = Q.bars(t, np.vstack([P, V]), m); a = main(o, h, l, c, v, end); b = W.signals(o, h, l, c, v, end); d = T.signals(o, h, l, c, v, end); idx = lambda n, y: np.flatnonzero((sg(a[n]) != sg(y[n])) & (np.arange(len(c)) >= 1000))
    x = W.rsi(c, 14); g = np.minimum.reduce([abs(x - W.lag(x)), abs(x - 30), abs(x - 70)]); i = idx("O01 RSI 30/70 เหตุการณ์", b); print(m, "RSI", len(i), "ห่างสุด", g[i].max() if len(i) else 0)
    u, w = W.updown(c); u, w = W.rsum(u, 14), W.rsum(w, 14); x = W.ratio(100 * (u - w), u + w, 0.); i = idx("O03 CMO ±50 เหตุการณ์", b); print(m, "CMO", len(i), "ห่าง 50 สุด", abs(abs(x) - 50)[i].max() if len(i) else 0)
    s = np.array([T.M.sma(c, k) for k in range(20, 66, 5)]); g = abs(s[0] - s[1:]).min(0); g = np.fmin(g, np.r_[np.nan, g[:-1]]); i = idx("T19 Ribbon สถานะ", d); print(m, "Ribbon", len(i), "ห่างสุด", g[i].max() if len(i) else 0)
    up = np.r_[0., np.maximum(np.diff(h), 0)]; dn = np.r_[0., np.maximum(-np.diff(l), 0)]; p, q = W.sma(up, 14), W.sma(dn, 14); x = W.ratio(p, p + q, .5); g = np.minimum.reduce([abs(x - W.lag(x)), abs(x - .3), abs(x - .7)]); i = idx("O13 DeMarker เหตุการณ์", b); print(m, "DeMarker", len(i), "ห่างสุด", g[i].max() if len(i) else 0)
    e = X.signals(o, h, l, c, v, end); print(m, "Klinger ตัดสินด้วยเศษทศนิยมเหมือนกัน เหลือต่าง", len(idx("Q08 Klinger สถานะ", e)), "· แท่งที่ผลรวมสามราคาเท่าแท่งก่อน", int((abs(np.diff(h + l + c)) < 1e-9).sum()))
