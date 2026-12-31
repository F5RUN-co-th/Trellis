"""Independent second program for the O/Q/S/V indicator signals.  signals(O,H,L,C,V,end) -> {name: array of +1/-1/0}.

Sources: [L] in1_list.md  [M] MetaTrader 5 help and MQL5 CSignal pages  [T] ta-lib.org/functions/<name>  [S] StockCharts  [V] TradingView
Conventions
  state  : direction on every closed bar; exactly on the line, or value not ready = 0
  flip   : bar whose direction differs from the last non-zero direction before it (the very first direction is not a flip)
  event  : first bar on which the condition becomes true (ONSET=True); ONSET=False marks every bar on which it holds.
           For "below 30 and rising" the first bar is the turn itself, which is the MT5 wording ("turned upwards")
  start  : EMA (2/(n+1)) and Wilder RMA (1/n) start from the SMA of their first n values [T]; exceptions are stated at the formula
  ties   : values closer than 1e-9 are equal, so rounding noise gives no direction
"""
import sys
import numpy as np

ONSET = False
TOL = 1e-9
nan = np.nan


# ---------- building blocks (all causal; nan until enough bars) ----------
def lag(x, k=1):
    y = np.full(len(x), nan)
    if k < len(x):
        y[k:] = x[:len(x) - k]
    return y


def fir(x, w):
    """w[0]*x[t] + w[1]*x[t-1] + ... (no running total, so no accumulated rounding)"""
    y = w[0] * x
    for k in range(1, len(w)):
        y = y + w[k] * lag(x, k)
    return y


def rsum(x, n): return fir(x, [1.0] * n)
def sma(x, n): return rsum(x, n) / n


def roll(f, x, n):
    y = x.copy()
    for k in range(1, n):
        y = f(y, lag(x, k))
    return y


def hh(x, n): return roll(np.maximum, x, n)
def ll(x, n): return roll(np.minimum, x, n)


def linreg(x, n, ahead=0):
    """least-squares line over the last n bars, value at the last bar + ahead"""
    age = np.arange(n)
    mid = (n - 1) / 2
    return fir(x, 1 / n + (mid + ahead) * (mid - age) / ((age - mid) ** 2).sum())


def std(x, n):
    """population standard deviation (divide by n) [M, T]"""
    m, s = sma(x, n), 0.0
    for k in range(n):
        s = s + (lag(x, k) - m) ** 2
    return np.sqrt(s / n)


def smooth(x, n, a, first=False):
    """y += a*(x-y), started from the SMA of the first n ready values (first=True: from the first value)"""
    y = np.full(len(x), nan)
    ok = np.flatnonzero(~np.isnan(x))
    if not len(ok):
        return y
    i = ok[0] + (0 if first else n - 1)
    if i >= len(x):
        return y
    v = float(x[ok[0]:i + 1].mean())
    out = [v]
    for p in x[i + 1:].tolist():
        v += a * (p - v)
        out.append(v)
    y[i:] = out
    return y


def ema(x, n, first=False): return smooth(x, n, 2 / (n + 1), first)
def rma(x, n): return smooth(x, n, 1 / n)


def ratio(a, b, empty):
    """a/b, or the neutral value when b is zero; nan stays nan"""
    zero = np.abs(b) <= 1e-12
    return np.where(zero, np.where(np.isnan(a), nan, empty), a / np.where(zero, 1.0, b))


def updown(c):
    d = c - lag(c)
    return np.where(np.isnan(d), nan, np.maximum(d, 0)), np.where(np.isnan(d), nan, np.maximum(-d, 0))


def share(u, d): return ratio(100 * u, u + d, 50.0)


def rsi(c, n):
    """RSI = 100*U/(U+D), Wilder averages of rises and falls [L O01, T rsi]"""
    u, d = updown(c)
    return share(rma(u, n), rma(d, n))


def fastk(h, l, c, n):
    """100*(C-LL)/(HH-LL); 50 when the range is zero [L O04, T stoch]"""
    lo = ll(l, n)
    return ratio(100 * (c - lo), hh(h, n) - lo, 50.0)


def cci(tp, n):
    """(TP-SMA)/(0.015*mean|TP-SMA|) [L O08, M, T]"""
    m, s = sma(tp, n), 0.0
    for k in range(n):
        s = s + np.abs(lag(tp, k) - m)
    return ratio(tp - m, 0.015 * s / n, 0.0)


def true_range(h, l, c):
    p = lag(c)
    return np.maximum(h, p) - np.minimum(l, p)


# ---------- turning values into directions ----------
def gt(a, b, tol=TOL): return (a - b) > tol          # False when either is nan
def side(a, b=0.0, tol=TOL): return gt(a, b, tol).astype(float) - gt(-a, -b, tol)
def net(buy, sell): return buy.astype(float) - sell   # both at once = no direction
def before(x):
    y = np.roll(x, 1)
    y[:1] = 0
    return y


def onset(s): return np.where(s != before(s), s, 0.0) if ONSET else s


def flip(s):
    i = np.maximum.accumulate(np.where(s != 0, np.arange(len(s)), -1))
    last = before(np.where(i >= 0, s[i], 0.0))
    return np.where((s != 0) & (last != 0) & (s != last), s, 0.0)


def turn(x, lo, hi):
    """counter rule: below lo and rising = buy, above hi and falling = sell [V, M]"""
    p = lag(x)
    return onset(net(gt(lo, x) & gt(x, p), gt(x, hi) & gt(p, x)))


def beyond(x, up, dn): return onset(net(gt(x, up), gt(dn, x)))   # follow: outside the upper / lower line


# ---------- signals ----------
def signals(O, H, L, C, V, end):
    O, H, L, C, V = (np.asarray(x, float) for x in (O, H, L, C, V))
    with np.errstate(all='ignore'):
        return _signals(O, H, L, C, V, np.asarray(end).astype(np.int64))


def _signals(O, H, L, C, V, end):
    out, n = {}, len(C)
    mid, tp, pc = (H + L) / 2, (H + L + C) / 3, lag(C)

    def state(name, s):
        out[name + ' สถานะ'], out[name + ' พลิก'] = s, flip(s)

    def event(name, s): out[name + ' เหตุการณ์'] = s

    # ----- oscillators -----
    r14 = rsi(C, 14)
    state('O01 RSI 50', side(r14, 50))                                  # above 50 = buy [L]
    event('O01 RSI 30/70', turn(r14, 30, 70))                           # [V, M]
    u, d = updown(C)
    sum_up, sum_dn = rsum(u, 14), rsum(d, 14)
    cmo = ratio(100 * (sum_up - sum_dn), sum_up + sum_dn, 0.0)                          # plain sums, n=14 [T cmou]
    state('O03 CMO/SMA10', side(cmo, sma(cmo, 10)))                     # above own SMA10 = buy [V]
    event('O03 CMO ±50', -beyond(cmo, 50, -50))                         # below -50 = buy (counter) [V]
    k = sma(fastk(H, L, C, 5), 3); dl = sma(k, 3)                       # 5,3,3 all SMA [M, T]
    state('O04 Stoch K/D', side(k, dl))                                 # %K above %D = buy [M, T]
    event('O04 Stoch 20/80', onset(net(gt(20, k) & gt(20, dl) & gt(k, dl), gt(k, 80) & gt(dl, 80) & gt(dl, k))))  # [V]
    event('O05 Williams', turn(fastk(H, L, C, 14) - 100, -80, -20))     # %R = fast %K(14) - 100 [L; V, M]
    k = rma(fastk(H, L, C, 9), 3)                                       # 9,3,3 Wilder smoothing [T kdj]
    state('O06 KDJ', side(k, rma(k, 3)))
    k = fastk(r14, r14, r14, 5); dl = sma(k, 3)                         # 14,5,3: raw %K of RSI, %D = SMA3 [T stochrsi]
    state('O07 StochRSI 50', side(k, 50))                               # %K against the middle [S]
    event('O07 StochRSI 20/80', onset(net(gt(20, k) & gt(20, dl) & gt(k, dl), gt(k, 80) & gt(dl, 80) & gt(dl, k))))  # [V], no trend filter (card IN-1)
    cc = cci(tp, 14)
    event('O08 CCI เกิน 100', beyond(cc, 100, -100))                    # follow [S]
    event('O08 CCI กลับ 100', turn(cc, -100, 100))                      # counter [V, M]
    s = side(cc)
    state('O09 Woodies', net(rsum((s > 0) * 1.0, 6) == 6, rsum((s < 0) * 1.0, 6) == 6))  # CCI14 one side of zero for more than 5 bars [V]
    ao = sma(mid, 5) - sma(mid, 34)
    state('O10 AO', side(ao))                                           # SMA5-SMA34 of (H+L)/2 against zero [V, M]
    ac = ao - sma(ao, 5); a1 = lag(ac)
    up, dn = side(ac, a1) > 0, side(ac, a1) < 0
    up1, dn1, up2, dn2 = (np.nan_to_num(lag(x * 1.0, j)) > 0 for j in (1, 2) for x in (up, dn))
    event('O11 AC', onset(net(up & up1 & (gt(a1, 0) | up2), dn & dn1 & (gt(0, a1) | dn2))))  # 2 rises, 3 if the bar before is still below zero [L, M SignalAC]
    mom = C - lag(C, 14)                                                # n=14 [M]
    state('O12 Momentum เพิ่ม', side(mom, lag(mom)))                    # higher than the bar before = buy [V]
    state('O12 Momentum ศูนย์', side(mom))
    ph, pl = lag(H), lag(L)
    a, b = sma(np.maximum(H - ph, 0), 14), sma(np.maximum(pl - L, 0), 14)
    event('O13 DeMarker', turn(ratio(a, a + b, 0.5), .3, .7))           # SMA(DeMax)/(SMA(DeMax)+SMA(DeMin)) [M]
    w = [1, 2, 2, 1]
    rv = ratio(rsum(fir(C - O, w), 10), rsum(fir(H - L, w), 10), 0.0)   # n=10 [M]
    state('O14 Vigor', side(rv, fir(rv, w) / 6))                        # signal = 1-2-2-1 average of 4 [M]
    e = ema(C, 13); bull, bear = H - e, L - e
    state('O15 Bulls+Bears', side(bull + bear))                         # sum above zero = buyers stronger [V]
    event('O15 Bulls/Bears', onset(net(gt(0, bear) & gt(bear, lag(bear)), gt(bull, 0) & gt(lag(bull), bull))))  # [M], no trend filter (card IN-1)
    tr = true_range(H, L, C); bp = C - np.minimum(L, pc)
    uo = sum(q * ratio(rsum(bp, m), rsum(tr, m), .5) for q, m in ((4, 7), (2, 14), (1, 28))) * 100 / 7
    event('O16 Ultimate', beyond(uo, 70, 30))                           # above 70 = buy, below 30 = sell [V]
    event('O17 Connors', -beyond(connors(C), 90, 10))                   # below 10 = buy, above 90 = sell [S]
    h, l = hh(H, 13), ll(L, 13)
    x = ratio(100 * ema(ema(C - (h + l) / 2, 25), 2), ema(ema(h - l, 25), 2) / 2, 0.0)  # 13,2,25: EMA25 then EMA2 [T smi]
    state('O18 SMI', side(x, ema(x, 9)))                                # against its EMA9 signal [T]
    x = fisher(mid)
    state('O19 Fisher', side(x, lag(x)))                                # above its value one bar ago [T]
    x = stc(C)
    event('O20 STC', net(cross(x, 25), cross(-x, -75)))                 # up through 25 = buy, down through 75 = sell [T]
    e = ema(tp, 10)
    x = ema(ratio(tp - e, .015 * ema(np.abs(tp - e), 10), 0.0), 21)     # 10,21,4 [T wavetrend]
    state('O21 WaveTrend', side(x, sma(x, 4)))
    x = laguerre(C)
    event('O22 Laguerre', net(cross(x, .2), cross(-x, -.8)))            # up through 0.2 = buy, down through 0.8 = sell [T]
    x = np.tanh(ema(ema(.1 * (fastk(H, L, C, 8) - 50), 5), 5) / 2)      # 8,5 [T pso]
    event('O23 Premier', premier(x))
    state('O25 BOP', side(sma(ratio(C - O, H - L, 0.0), 14)))                                       # (C-O)/(H-L), unsmoothed [T bop]: only the sign of C-O matters
    state('O26 Qstick', side(sma(C - O, 10)))                           # [T]
    state('O28 Psych', side(rsum(np.where(np.isnan(pc), nan, gt(C, pc)), 12), 6))  # share of up closes in 12 above 50% [T psy, V]
    x = ema(ema(r14, 5), 3)
    state('O29 Derivative', side(x, sma(x, 9)))                         # 14,5,3,9 [T dosc]
    p = lag(r14, 9)
    x = r14 - p + sma(rsi(C, 3), 3)              # percent ROC9(RSI14) + SMA3(RSI3) [S]
    a, b = sma(x, 13), sma(x, 33)
    state('O30 Composite', net(gt(x, a) & gt(x, b), gt(a, x) & gt(b, x)))  # above both averages = buy, below both = sell [S]
    x = -fir(C, np.arange(1, 11)) / rsum(C, 10)                         # n=10 on the close [T cg]
    state('O31 CG', side(x, lag(x)))                                    # against its value one bar ago [T]
    state('O32 Universal', side(universal(C)))
    state('O33 Forecast', side(C, lag(linreg(C, 5, 1))))                # close against the forecast made one bar ago [T fosc]
    state('O34 DPO', side(lag(C, 11), sma(C, 20)))                      # P[t-(20/2+1)] - SMA20[t], not shifted on the chart [T]

    # ----- volume (V = tick volume) -----
    big = 1e-6                                                          # tie tolerance for volume totals
    obv = np.cumsum(np.nan_to_num(side(C, pc)) * V)                     # +V on a higher close, -V on a lower one
    state('Q01 OBV', side(obv, sma(obv, 20), big))                      # above its SMA20 [S]
    mfv = ratio((C - L) - (H - C), H - L, 0.0) * V                      # money flow multiplier * volume
    ad = np.cumsum(mfv)
    state('Q02 A/D', side(ad, sma(ad, 20), big))
    state('Q03 Chaikin Osc', side(ema(ad, 3), ema(ad, 10), big))        # EMA3 - EMA10 of A/D against zero [M, T, S]
    state('Q04 CMF', side(ratio(rsum(mfv, 20), rsum(V, 20), 0.0)))      # n=20, against zero [T, S]
    q = side(tp, lag(tp)); nr = np.where(np.isnan(pc), nan, 0.0)
    m = share(rsum(tp * V * (q > 0) + nr, 14), rsum(tp * V * (q < 0) + nr, 14))
    event('Q05 MFI', -beyond(m, 80, 20))                                # below 20 = bottom = buy, above 80 = top = sell [M]
    state('Q06 Force', side(ema((C - pc) * V, 13)))                     # SMA13 of dC*V [M default]
    state('Q07 EMV', side(sma(ratio((mid - lag(mid)) * (H - L) * 1e4, V, 0.0), 14)))  # n=14 [T emv]
    vf = klinger_force(H, L, C, V)
    x = ema(vf, 34, True) - ema(vf, 55, True)                           # 34,55,13; every EMA starts on the first value [T kvo]
    state('Q08 Klinger', side(x, ema(x, 13, True), big))
    g = np.where(np.nan_to_num(lag(V)) > V, C / np.where(np.isnan(pc), C, pc), 1.0)
    nvi = 1000 * np.cumprod(g)                                          # compounds the return of bars with falling volume [T nvi]
    state('Q10 NVI', side(nvi, ema(nvi, 255)))                          # [S]
    state('Q11 VWMA30', side(C, ratio(rsum(C * V, 30), rsum(V, 30), nan)))  # n=30 [T]
    day = (end - 1) // 1440
    first = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])            # first bar of each server day
    di = np.cumsum(np.r_[True, day[1:] != day[:-1]]) - 1
    pv, vv = np.cumsum(tp * V), np.cumsum(V)
    p0, v0 = np.r_[0, pv][first][di], np.r_[0, vv][first][di]
    state('Q12 VWAP วัน', side(C, ratio(pv - p0, vv - v0, nan), big))   # sum(TP*V)/sum(V) from the start of the day [S]

    # ----- support / resistance -----
    event('S01 Donchian20', beyond2(C, C, lag(hh(H, 20)), lag(ll(L, 20))))  # high above HH20 of the bars before / low below LL20 [T, S]
    if np.median(np.diff(end)) > 15:                                   # สัปดาห์ก่อน เมื่อแท่งใหญ่กว่า 15 นาที
        wk = (day + 3) // 7; ch = np.r_[True, wk[1:] != wk[:-1]]; first = np.flatnonzero(ch); di = np.cumsum(ch) - 1
    dh, dl_ = np.maximum.reduceat(H, first), np.minimum.reduceat(L, first)
    dc = C[np.r_[first[1:], n] - 1]
    P = (dh + dl_ + dc) / 3
    piv, r1, s1 = (lag(x)[di] for x in (P, 2 * P - dl_, 2 * P - dh))    # levels of the previous day that has bars [S]
    state('S02 Pivot', side(C, piv))
    state('S02 Pivot R1/S1', net(gt(C, r1), gt(s1, C)))                 # above R1 = buy, below S1 = sell
    event('S04 Fractals', fractals2(H, L, C, lag(rma(mid, 8), 5)))          # Teeth = SMMA8 of (H+L)/2 drawn 5 bars later [M]

    # ----- volatility bands -----
    m, sd20 = sma(C, 20), std(C, 20)
    event('V01 Bollinger', -beyond(C, m + 2 * sd20, m - 2 * sd20))       # SMA20 +- 2 SD; close outside = strong trend [S]
    e, a = ema(tp, 20), 2 * rma(tr, 10)
    event('V02 Keltner', beyond(C, e + a, e - a))                       # EMA20 of TP +- 2*ATR10 (Wilder) [T kc]
    e = sma(C, 14)
    event('V03 Envelopes', beyond(C, e * 1.001, e * .999))              # SMA14 +- 0.1%, close outside [M]
    band = 1.5 * rma(tr, 20); km = ema(tp, 20)
    on = gt(m - 2 * sd20, km - band) & gt(km + band, m + 2 * sd20)        # Bollinger inside Keltner [T sqzmom]
    x = linreg(C - ((hh(H, 20) + ll(L, 20)) / 2 + m) / 2, 20)
    rel = (before(on) > 0) & ~on
    p = lag(x)
    event('V07 Squeeze', rel * net(gt(x, 0) & gt(x, p), gt(0, x) & gt(p, x)))  # first bar out of the squeeze, histogram >0 and rising = buy [S]
    s10, q = std(C, 10), side(C, pc)
    state('V13 Rel Volatility', side(share(rma(s10 * (q > 0), 14), rma(s10 * (q < 0), 14)), 50))  # RSI built on SD10 [T rvi]
    return out


def cross(x, level):
    p = lag(x)
    return gt(x, level) & (p <= level + TOL)


def beyond2(h, l, up, dn): return onset(net(gt(h, up), gt(dn, l)))


def connors(c):
    """(RSI3 + RSI2(streak) + percent rank of the 1-bar return in the 100 before it)/3 [T crsi]"""
    q, st, v = side(c, lag(c)), [], 0.0
    for s in q.tolist():
        v = 0.0 if s == 0 else (v + s if v * s > 0 else s)
        st.append(v)
    st = np.array(st)
    st[:1] = nan                                                        # streak is defined from the second bar
    r = c / lag(c) - 1
    below = np.zeros(len(c))
    for k in range(1, 101):
        below += gt(r, lag(r, k), 1e-12)
    below[np.isnan(lag(r, 100))] = nan
    return (rsi(c, 3) + rsi(st, 2) + below) / 3


def fisher(p, n=10):
    """v = .66*(r-.5)+.67*v, clipped; F = .5*ln((1+v)/(1-v)) + .5*F; v and F start at 0 [T fisher]"""
    lo = ll(p, n)
    r = ratio(p - lo, hh(p, n) - lo, .5)
    out, v, f = np.full(len(p), nan), 0.0, 0.0
    for i, x in enumerate(r.tolist()):
        if x == x:
            v = .66 * (x - .5) + .67 * v
            v = .999 if v > .99 else -.999 if v < -.99 else v
            f = .5 * float(np.log((1 + v) / (1 - v))) + .5 * f
            out[i] = f
    return out


def stc(c, cycle=10):
    """MACD(23,50) through two stochastics, each smoothed by half from its first value [T stc]"""
    x = ema(c, 23) - ema(c, 50)
    for _ in range(2):
        lo = ll(x, cycle)
        rng = hh(x, cycle) - lo
        fr = np.where(rng > 1e-12, 100 * (x - lo) / rng, nan)           # zero range: keep the previous fraction, 0 before any
        ready = ~np.isnan(rng)
        i = np.maximum.accumulate(np.where(np.isnan(fr), -1, np.arange(len(c))))
        fr = np.where(ready, np.where(i >= 0, fr[i], 0.0), nan)
        x = smooth(fr, 1, .5, True)
    return x


def laguerre(c, g=.5):
    """four Laguerre taps started at the first price; CU/(CU+CD) [T lrsi]"""
    a = b = d = e = float(c[0]) if len(c) else 0.0
    out = []
    for x in c.tolist():
        a0, b0, d0 = a, b, d
        a = (1 - g) * x + g * a
        b = -g * a + a0 + g * b
        d = -g * b + b0 + g * d
        e = -g * d + d0 + g * e
        q = (a - b, b - d, d - e)
        u, t = sum(z for z in q if z > 0), sum(abs(z) for z in q)
        out.append(u / t if t > 1e-12 else .5)
    out = np.array(out)
    out[:3] = nan
    return out


def premier(x):
    """after a reading below -0.9, up through -0.2 = buy; after one above 0.9, down through 0.2 = sell [L, T pso]"""
    out, arm = np.zeros(len(x)), 0
    for i, v in enumerate(x.tolist()):
        if v < -.9: arm = 1
        elif v > .9: arm = -1
        elif arm and v * arm > -.2:                                     # nan compares False
            out[i], arm = arm, 0
    return out


def universal(c, n=20):
    """SuperSmoother of (P-P[2])/2 divided by its decaying peak; filter and peak start at 0 [T uniosc]"""
    a = np.exp(-1.414 * 3.14159 / n)
    c2, c3 = float(2 * a * np.cos(1.414 * np.pi / n)), float(-a * a)
    w = (c - lag(c, 2)) / 2
    w = (w + lag(w)) / 2 * (1 - c2 - c3)
    out, f1, f2, pk = np.full(len(c), nan), 0.0, 0.0, 0.0
    for i, x in enumerate(w.tolist()):
        if x == x:
            f1, f2 = x + c2 * f1 + c3 * f2, f1
            pk = max(.991 * pk, abs(f1))
            if i >= n + 1:
                out[i] = f1 / pk if pk > 0 else 0.0
    return out


def klinger_force(h, l, c, v):
    """V*|2*dm/cm-1|*100*trend; cm adds up H-L within the trend, restarts at dm[t-1]+dm[t] when it turns [T kvo]"""
    s, dm = side(h + l + c, lag(h + l + c)).tolist(), (h - l).tolist()
    out, tr, cm = [nan], 0.0, dm[0]
    for i in range(1, len(dm)):
        new = s[i] or tr
        cm = (cm if new == tr else dm[i - 1]) + dm[i]
        tr = new
        out.append(float(v[i]) * abs(2 * dm[i] / cm - 1) * 100 * tr if cm > 0 else 0.0)
    return np.array(out)


def fractals2(h, l, c, teeth):
    """ราคาปิดข้าม fractal ล่าสุดที่รู้ก่อนแท่งนี้ และราคาปิดอยู่ฝั่งเดียวกันของ Teeth · ใช้ซ้ำได้"""
    def level(x):
        m = lag(x, 2); e = gt(m, x) & gt(m, lag(x)) & gt(m, lag(x, 3)) & gt(m, lag(x, 4)); i = np.maximum.accumulate(np.where(e, np.arange(len(e)), -1)); return lag(np.where(i >= 0, m[i], nan))
    u, d = level(h), level(-l); return net((c > u) & (lag(c) <= u) & (c > teeth), (-c > d) & (-lag(c) <= d) & (c < teeth))


def fractals(h, l, teeth):
    """newest 5-bar fractal known at the close of bar t has its centre at t-2 or earlier. Its first break (high above an up
    fractal, low below a down fractal) is the signal when the fractal lies on the right side of the Teeth; one use only [M, L]"""
    def top(x):
        m = lag(x, 2)
        return (gt(m, x) & gt(m, lag(x)) & gt(m, lag(x, 3)) & gt(m, lag(x, 4))).tolist()

    def breaks(x, t):
        new, out, lev = top(x), np.zeros(len(x), bool), np.inf
        xs, ts = x.tolist(), t.tolist()
        for i in range(len(xs)):
            if xs[i] > lev + TOL:
                out[i], lev = lev > ts[i] + TOL, np.inf
            if new[i]:
                lev = xs[i - 2]
        return out
    return net(breaks(h, teeth), breaks(-l, -teeth))


# ---------- selftest ----------
def _bars(n, seed, step=5, tick=.01):
    g = np.random.default_rng(seed)
    c = 1500 + np.cumsum(np.round(g.standard_t(4, n) * .6, 2))
    o = np.r_[1500, c[:-1]] + np.round(g.normal(0, .05, n), 2)
    h = np.maximum(o, c) + np.round(g.exponential(.4, n), 2)
    l = np.minimum(o, c) - np.round(g.exponential(.4, n), 2)
    r = lambda x: np.round(x / tick) * tick
    return r(o), r(h), r(l), r(c), g.integers(20, 900, n).astype(float), 22_000_000 + step * np.arange(1, n + 1)


def _plain(O, H, L, C, V, end, t):
    """final states and conditions at bar t written again from the texts, one bar at a time, without the functions above"""
    N, sg = range, lambda x: 0 if abs(x) < 1e-9 else (1 if x > 0 else -1)
    mean = lambda q: sum(q) / len(q)
    TP = lambda i: (H[i] + L[i] + C[i]) / 3
    r = {}

    def wil(up, dn, n):                                                 # Wilder average from the first value
        a, b = mean(up[:n]), mean(dn[:n])
        for x, y in zip(up[n:], dn[n:]):
            a, b = (a * (n - 1) + x) / n, (b * (n - 1) + y) / n
        return 100 * a / (a + b)
    dif = [C[i] - C[i - 1] for i in N(1, t + 1)]
    r['O01 RSI 50 สถานะ'] = sg(wil([max(x, 0) for x in dif], [max(-x, 0) for x in dif], 14) - 50)

    def cmo(i):
        q = [C[j] - C[j - 1] for j in N(i - 13, i + 1)]
        return 100 * sum(q) / sum(abs(x) for x in q)
    r['O03 CMO/SMA10 สถานะ'] = sg(cmo(t) - mean([cmo(i) for i in N(t - 9, t + 1)]))
    fk = lambda i, n: 100 * (C[i] - min(L[i - n + 1:i + 1])) / (max(H[i - n + 1:i + 1]) - min(L[i - n + 1:i + 1]))
    K = lambda i: mean([fk(j, 5) for j in N(i - 2, i + 1)])
    r['O04 Stoch K/D สถานะ'] = sg(K(t) - mean([K(i) for i in N(t - 2, t + 1)]))

    def cc(i):
        q = [TP(j) for j in N(i - 13, i + 1)]
        return (q[-1] - mean(q)) / (.015 * mean([abs(x - mean(q)) for x in q]))
    cond = lambda i: 1 if cc(i) > 100 else -1 if cc(i) < -100 else 0
    r['O08 CCI เกิน 100 เหตุการณ์'] = cond(t) if cond(t) != cond(t - 1) else 0
    back = lambda i: 1 if cc(i - 1) < cc(i) < -100 else -1 if cc(i - 1) > cc(i) > 100 else 0
    r['O08 CCI กลับ 100 เหตุการณ์'] = back(t) if back(t) != back(t - 1) else 0
    M = lambda i: (H[i] + L[i]) / 2
    r['O10 AO สถานะ'] = sg(mean([M(i) for i in N(t - 4, t + 1)]) - mean([M(i) for i in N(t - 33, t + 1)]))

    def dem(i):
        a = sum(max(H[j] - H[j - 1], 0) for j in N(i - 13, i + 1))
        return a / (a + sum(max(L[j - 1] - L[j], 0) for j in N(i - 13, i + 1)))
    dm = lambda i: 1 if dem(i - 1) < dem(i) < .3 else -1 if dem(i - 1) > dem(i) > .7 else 0
    r['O13 DeMarker เหตุการณ์'] = dm(t) if dm(t) != dm(t - 1) else 0

    def vig(i):
        a = b = 0
        for j in N(i - 9, i + 1):
            for q, k in ((1, 0), (2, 1), (2, 2), (1, 3)):
                a += q * (C[j - k] - O[j - k]); b += q * (H[j - k] - L[j - k])
        return a / b
    r['O14 Vigor สถานะ'] = sg(vig(t) - (vig(t) + 2 * vig(t - 1) + 2 * vig(t - 2) + vig(t - 3)) / 6)

    def uo(i):
        s = 0
        for q, n in ((4, 7), (2, 14), (1, 28)):
            b = sum(C[j] - min(L[j], C[j - 1]) for j in N(i - n + 1, i + 1))
            s += q * b / sum(max(H[j] - L[j], abs(H[j] - C[j - 1]), abs(L[j] - C[j - 1])) for j in N(i - n + 1, i + 1))
        return 100 * s / 7
    uc = lambda i: 1 if uo(i) > 70 else -1 if uo(i) < 30 else 0
    r['O16 Ultimate เหตุการณ์'] = uc(t) if uc(t) != uc(t - 1) else 0
    b, a = np.polyfit(range(5), C[t - 5:t], 1)
    r['O33 Forecast สถานะ'] = sg(C[t] - (a + 5 * b))
    r['O34 DPO สถานะ'] = sg(C[t - 11] - mean(C[t - 19:t + 1]))
    r['Q04 CMF สถานะ'] = sg(sum(((C[i] - L[i]) - (H[i] - C[i])) / (H[i] - L[i]) * V[i] for i in N(t - 19, t + 1) if H[i] > L[i]))

    def mfi(i):
        a = sum(TP(j) * V[j] for j in N(i - 13, i + 1) if TP(j) > TP(j - 1) + 1e-9)
        return 100 * a / (a + sum(TP(j) * V[j] for j in N(i - 13, i + 1) if TP(j) < TP(j - 1) - 1e-9))
    mc = lambda i: 1 if mfi(i) < 20 else -1 if mfi(i) > 80 else 0
    r['Q05 MFI เหตุการณ์'] = mc(t) if mc(t) != mc(t - 1) else 0
    r['Q11 VWMA30 สถานะ'] = sg(C[t] - sum(C[i] * V[i] for i in N(t - 29, t + 1)) / sum(V[t - 29:t + 1]))
    D = lambda i: (end[i] - 1) // 1440
    q = [i for i in N(t + 1) if D(i) == D(t)]
    r['Q12 VWAP วัน สถานะ'] = sg(C[t] - sum(TP(i) * V[i] for i in q) / sum(V[i] for i in q))
    q = [i for i in N(t + 1) if D(i) == D(t) - 1]
    h, l, c = max(H[i] for i in q), min(L[i] for i in q), C[q[-1]]
    r['S02 Pivot สถานะ'] = sg(C[t] - (h + l + c) / 3)
    p = (h + l + c) / 3
    r['S02 Pivot R1/S1 สถานะ'] = 1 if C[t] > 2 * p - l + 1e-9 else -1 if C[t] < 2 * p - h - 1e-9 else 0
    dn = lambda i: (H[i] > max(H[i - 20:i]) + 1e-9) * 1 - (L[i] < min(L[i - 20:i]) - 1e-9) * 1
    r['S01 Donchian20 เหตุการณ์'] = dn(t) if dn(t) != dn(t - 1) else 0

    def bb(i):
        q = C[i - 19:i + 1]
        z = (C[i] - mean(q)) / (sum((x - mean(q)) ** 2 for x in q) / 20) ** .5
        return 1 if z > 2 else -1 if z < -2 else 0
    r['V01 Bollinger เหตุการณ์'] = bb(t) if bb(t) != bb(t - 1) else 0

    def sq(i):
        q = C[i - 19:i + 1]; m = mean(q)
        s = (sum((x - m) ** 2 for x in q) / 20) ** .5
        return 2 * s < 1.5 * mean([max(H[j], C[j - 1]) - min(L[j], C[j - 1]) for j in N(i - 19, i + 1)])

    def hist(i):
        y = [C[j] - ((max(H[j - 19:j + 1]) + min(L[j - 19:j + 1])) / 2 + mean(C[j - 19:j + 1])) / 2 for j in N(i - 19, i + 1)]
        b, a = np.polyfit(range(20), y, 1)
        return a + 19 * b
    x = 0
    if sq(t - 1) and not sq(t):
        a, b = hist(t), hist(t - 1)
        x = 1 if a > 0 and a > b else -1 if a < 0 and a < b else 0
    r['V07 Squeeze เหตุการณ์'] = x
    return r


# rules that divide by the price, rank returns or multiply by the price: mirrored prices need not mirror them exactly
NOT_MIRROR = ('O17', 'O30', 'O31', 'Q05', 'Q10', 'V03')


def selftest():
    import os, time
    here = os.path.dirname(os.path.abspath(__file__))
    names = [x.strip() for x in open(os.path.join(here, 'names.txt'), encoding='utf-8') if x.strip()]
    bad = 0

    def say(ok, text):
        nonlocal bad
        bad += not ok
        print('PASS' if ok else 'FAIL', text)
    B = _bars(6000, 1)
    t0 = time.time(); S = signals(*B); dt = time.time() - t0
    say(set(names) == set(S) and len(names) == len(set(names)), f'names: {len(names)} wanted, {len(S)} produced, difference {sorted(set(names) ^ set(S))}')
    say(all(len(v) == 6000 and set(np.unique(v)) <= {-1., 0., 1.} for v in S.values()), 'every array has full length and holds only -1, 0, +1')
    few = {k: int((v != 0).sum()) for k, v in S.items() if (v > 0).sum() == 0 or (v < 0).sum() == 0}
    say(not few, f'every signal has both buys and sells on 6000 bars; missing: {few}')
    diff = [(cut, k) for cut in (37, 300, 1441, 2999, 5123) for k, v in signals(*(x[:cut] for x in B)).items() if not np.array_equal(v, S[k][:cut])]
    say(not diff, f'no later data: cut at 5 places, differences {diff[:5]}')
    tot, wrong = 0, []
    for seed, step in ((2, 5), (3, 60), (4, 15)):
        O, H, L, C, V, e = _bars(4000, seed, step)
        a, m = signals(O, H, L, C, V, e), signals(4000 - O, 4000 - L, 4000 - H, 4000 - C, V, e)
        wrong += [(seed, k, int((a[k] != -m[k]).sum())) for k in a]
    # Psych counts a tie as "not up", so an unchanged close is not mirrored
    exact = [w for w in wrong if w[2] and not w[1].startswith(NOT_MIRROR + ('O28',))]
    say(not exact, f'upside-down prices turn the direction: differences {exact[:6]}')
    print('     not exactly mirrored by formula, bars that differ of 4000:', {k: c for s, k, c in wrong if s == 2 and k.startswith(NOT_MIRROR + ("O28",)) and 'พลิก' not in k})
    miss, count, hit = [], {}, {}
    for seed, step in ((5, 5), (6, 60)):
        B2 = _bars(1500, seed, step)
        S2 = signals(*B2)
        P = [x.tolist() for x in B2]
        for t in range(600, 1500, 3):
            for k, v in _plain(*P, t).items():
                count[k] = count.get(k, 0) + 1; hit[k] = hit.get(k, 0) + (v != 0)
                if v != S2[k][t]: miss.append((seed, t, k, v, S2[k][t]))
    say(not miss, f'plain loops: {len(count)} formulas, {sum(count.values())} values, differences {len(miss)} {miss[:4]}')
    print('     non-zero values compared:', hit)
    print(f'time {dt:.2f} s for 6000 bars')
    print('SELFTEST', 'PASS' if not bad else f'FAIL ({bad})')
    return bad


if __name__ == '__main__' and '--selftest' in sys.argv:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(1 if selftest() else 0)
