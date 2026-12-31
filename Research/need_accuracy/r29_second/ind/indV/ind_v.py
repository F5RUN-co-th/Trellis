"""ตัวหาเหตุ: ind_t.py ที่สลับทีละเงื่อนไข · FRAMA แบบ TA-Lib (ราคากลาง ครึ่งละ 7 แท่ง) · ATR trail ที่เส้นไม่ล็อกทางเดียว · Chandelier เทียบเส้นของแท่งก่อน · Ribbon ปัดเศษแบบโปรแกรมหลัก"""
import importlib.util, os
import numpy as np
s = importlib.util.spec_from_file_location("ind_t", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "indT", "ind_t.py")); M = importlib.util.module_from_spec(s); s.loader.exec_module(M)


def signals(O, H, L, C, V, end):
    out = {}; st = lambda n, x: out.update({n + " สถานะ": x, n + " พลิก": M.flip(x)})
    with np.errstate(all="ignore"):
        n = 7; r1 = (M.hh(H, n) - M.ll(L, n)) / n; r3 = (M.hh(H, 2 * n) - M.ll(L, 2 * n)) / (2 * n); r = r1 + M.lag(r1, n); D = np.where((r > 0) & (r3 > 0), np.log2(r / r3), 1.); m = M.adaptive((H + L) / 2, np.minimum(np.exp(-4.6 * (D - 1)), 1), 2 * n - 1)
        o, c, u = np.sign(O - m), np.sign(C - m), np.sign(m - M.lag(m, 1)); out["T13 FRAMA14 เหตุการณ์"] = M.both((o < 0) & (c > 0) & (u > 0), (o > 0) & (c < 0) & (u < 0))
        rb = np.array([M.sma(C, k) for k in range(20, 66, 5)]); st("T19 Ribbon", M.both((rb[0] > rb[1:]).all(0), (rb[0] < rb[1:]).all(0)))
        w = 3 * M.true_range_avg(H, L, C, 21); s, best, y = 0, 0., []
        for x, k in zip(C.tolist(), w.tolist()):
            if k == k:
                best = x if s == 0 else (max if s > 0 else min)(best, x); s = s or 1
                if (x < best - k) if s > 0 else (x > best + k): s, best = -s, x
            y.append(float(s))
        st("T26 ATR trail", np.array(y)); w = 3 * M.true_range_avg(H, L, C, 22); a, b = M.lag(M.hh(H, 22) - w, 1), M.lag(M.ll(L, 22) + w, 1); st("T28 Chandelier", M.hold(M.both((C > b) & ~(C < a), (C < a) & ~(C > b))))
    return out
