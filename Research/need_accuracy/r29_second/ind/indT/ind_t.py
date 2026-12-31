"""Trend indicator signals T01..T49, written independently from in1_list.md / card IN1 and the pages they cite.
signals(O,H,L,C,V,end) -> {name: float array, +1 buy, -1 sell, 0 none}.  Only bars <= t are used at bar t.
Seeds: every EMA / Wilder average starts from the SMA of its first n valid inputs (TA-Lib default); other seeds are noted.
Sources: M = MetaTrader 5, T = TA-Lib, S = StockCharts, V = TradingView.  Defaults in the order M, T, S, V."""
import math, os, sys, time
import numpy as np
from scipy.signal import lfilter
from numpy.lib.stride_tricks import sliding_window_view as win

NAN = np.nan
STATE, FLIP, EVENT = ' สถานะ', ' พลิก', ' เหตุการณ์'

# ---------- building blocks ----------
def fir(x, w):                          # weighted sum, w[0] = newest bar
    y = np.full(len(x), NAN)
    if len(x) >= len(w): y[len(w)-1:] = np.convolve(x, w, 'valid')
    return y
def sma(x, n): return fir(x, np.full(n, 1.0/n))
def wma(x, n): return fir(x, np.arange(n, 0, -1)*2.0/(n*(n+1)))
def rec(x, n, a):                       # y += a*(x-y), first y = SMA of the first n valid x
    y = np.full(len(x), NAN); ok = np.flatnonzero(~np.isnan(x))
    if len(ok) == 0 or ok[0]+n > len(x): return y
    s = ok[0]+n-1; y[s] = x[ok[0]:s+1].mean()
    if s+1 < len(x): y[s+1:] = lfilter([a], [1, a-1], x[s+1:], zi=[(1-a)*y[s]])[0]
    return y
def ema(x, n): return rec(x, n, 2.0/(n+1))
def rma(x, n): return rec(x, n, 1.0/n)
def lag(x, k):
    y = np.full(len(x), NAN); y[k:] = x[:max(len(x)-k, 0)]; return y
def hh(x, n):                           # highest of the last n bars, current one included
    y = np.full(len(x), NAN)
    if len(x) >= n: y[n-1:] = win(x, n).max(axis=1)
    return y
def ll(x, n): return -hh(-x, n)
def roc(x, n): return 100*(x/lag(x, n)-1)
def adaptive(x, k, s):                  # y += k[t]*(x-y) from bar s+1, y[s] = x[s]
    y = np.full(len(x), NAN)
    if s >= len(x): return y
    X, K, v = x.tolist(), k.tolist(), float(x[s]); out = [v]
    for t in range(s+1, len(X)):
        v += K[t]*(X[t]-v); out.append(v)
    y[s:] = out
    return y
def sgn(d, scale):                      # sign; rounding noise (1e-11 of scale) counts as equal, nan -> 0
    with np.errstate(invalid='ignore'):
        return (d > 1e-11*scale)*1.0 - (d < -1e-11*scale)
def both(buy, sell): return buy*1.0 - sell*1.0
def hold(s):                            # last non-zero value up to and including t
    i = np.maximum.accumulate(np.where(s != 0, np.arange(len(s)), 0)); return s[i]
def flip(s):                            # non-zero and unlike the last non-zero value before t
    p = np.r_[0.0, hold(s)[:-1]] if len(s) else s
    return np.where((s != 0) & (p != 0) & (s != p), s, 0.0)

# ---------- path-dependent indicators ----------
def frama(H, L, C, n):                  # M: a=exp(-4.6(D-1)), D=log2((N1+N2)/N3), seed = close of bar 2n-2
    r1 = (hh(H, n)-ll(L, n))/n; r3 = (hh(H, 2*n)-ll(L, 2*n))/(2*n); s = r1+lag(r1, n)
    ok = (s > 0) & (r3 > 0)
    D = np.where(ok, np.log2(np.where(ok, s, 1)/np.where(ok, r3, 1)), 1.0)   # flat ranges: D = 1
    return adaptive(C, np.exp(-4.6*(D-1)), 2*n-2)
def kama(C, n=10):                      # M, S: ER over n changes, SC=(ER(2/3-2/31)+2/31)^2, seed = close of bar n-1
    noise = fir(np.abs(C-lag(C, 1)), np.ones(n)); move = np.abs(C-lag(C, n))
    er = np.where(noise > 0, move/np.where(noise > 0, noise, 1), 0.0)
    return adaptive(C, (er*(2/3-2/31)+2/31)**2, n-1)
def vidya(C, m=9, n=12):                # M, T: a = 2/(n+1)*|CMO(m)|, CMO from plain sums, seed = close of bar m-1
    d = C-lag(C, 1); tot = fir(np.abs(d), np.ones(m)); net = np.abs(fir(d, np.ones(m)))
    return adaptive(C, 2/(n+1)*np.where(tot > 0, net/np.where(tot > 0, tot, 1), 0.0), m-1)
def mcginley(C, n=14):                  # T: MD += (P-MD)/(n(P/MD)^4), MD[0] = P[0]
    v = float(C[0]); out = []
    for p in C.tolist():
        v += (p-v)/(n*(p/v)**4); out.append(v)
    y = np.array(out); y[:n-1] = NAN; return y
def ssf(C, p=10):                       # T: two-pole SuperSmoother, first three bars = price
    a = math.exp(-1.414*3.14159/p); c2 = 2*a*math.cos(math.radians(1.414*180/p)); c3 = -a*a; c1 = 1-c2-c3
    y = C.astype(float).copy()
    if len(C) > 3:
        y[3:] = lfilter([c1], [1, -c2, -c3], (C[3:]+C[2:-1])/2, zi=[c2*y[2]+c3*y[1], c3*y[2]])[0]
    y[:p-1] = NAN; return y
def hilbert(C, start):                  # T/Ehlers: homodyne discriminator, zero state before `start`; yields t,I1,Q1,period
    A, B = 0.0962, 0.5769; n = len(C)
    sm = fir(C, np.array([.4, .3, .2, .1])).tolist(); sm[:start] = [0.0]*min(start, n)
    de, q1, i1, zero = [0.0]*n, [0.0]*n, [0.0]*n, 0.0
    period = i2 = q2 = re = im = zero
    for t in range(start, n):
        g = 0.075*period+0.54
        f = lambda x: (A*(x[t]-x[t-6])+B*(x[t-2]-x[t-4]))*g
        de[t] = f(sm); q1[t] = f(de); i1[t] = de[t-3]
        ji, jq = f(i1), f(q1)
        I, Q = 0.2*(i1[t]-jq)+0.8*i2, 0.2*(q1[t]+ji)+0.8*q2
        re = 0.2*(I*i2+Q*q2)+0.8*re; im = 0.2*(I*q2-Q*i2)+0.8*im; i2, q2 = I, Q
        p = 2*math.pi/math.atan(im/re) if im != 0 and re != 0 else period
        p = min(max(min(p, 1.5*period), 0.67*period, 6), 50)
        period = 0.2*p+0.8*period
        yield t, i1[t], q1[t], period
def mama(C, fast=0.5, slow=0.05):       # T: alpha = fast/dPhase within [slow, fast]; FAMA uses alpha/2; both start at 0, bar 12
    m = np.full(len(C), NAN); f = m.copy(); X = C.tolist(); a = b = ph0 = 0.0
    for t, i, q, _ in hilbert(C, 12):
        ph = math.degrees(math.atan(q/i)) if i != 0 else 0.0
        d = max(ph0-ph, 1.0); ph0 = ph; k = max(fast/d, slow) if d > 1 else fast
        a += k*(X[t]-a); b += k/2*(a-b)
        if t >= 32: m[t], f[t] = a, b
    return m, f
def ht_trendline(C):                    # T: mean price over the smoothed cycle, then 4-3-2-1 weighting; bar 63 on
    y = np.full(len(C), NAN); X = C.tolist(); sp = a1 = a2 = a3 = 0.0
    for t, _, _, p in hilbert(C, 37):
        sp = 0.33*p+0.67*sp; n = min(int(sp+0.5), 50)
        a = sum(X[t-n+1:t+1])/n if n > 0 else 0.0
        if t >= 63: y[t] = (4*a+3*a1+2*a2+a3)/10
        a1, a2, a3 = a, a1, a2
    return y
def sar_side(H, L, step=0.02, top=0.2): # T: Wilder SAR; first side from DM of bar 1; touch = reversal
    H, L = H.tolist(), L.tolist(); n = len(H); out = [0.0]*n
    if n < 2: return np.array(out)
    dn, up = L[0]-L[1], H[1]-H[0]; s = -1 if dn > 0 and dn > up else 1
    ep, sar, af = (H[1], L[0], step) if s > 0 else (L[1], H[0], step)
    for t in range(1, n):
        h, l = H[t], L[t]; ph, pl = (H[t-1], L[t-1]) if t > 1 else (h, l)
        if (l <= sar) if s > 0 else (h >= sar):
            s = -s; sar = max(ep, ph, h) if s < 0 else min(ep, pl, l); ep = l if s < 0 else h; af = step
        elif (h > ep) if s > 0 else (l < ep):
            ep = h if s > 0 else l; af = min(af+step, top)
        sar += af*(ep-sar); sar = min(sar, pl, l) if s > 0 else max(sar, ph, h)
        out[t] = s
    return np.array(out, float)
def supertrend_side(H, L, C, n=10, k=3):# T: HL2 +- k*ATR, one-way bands, seeded up, flips when the close passes the active band
    atr = true_range_avg(H, L, C, n); mid = (H+L)/2; U, D, X = (mid+k*atr).tolist(), (mid-k*atr).tolist(), C.tolist()
    out = np.zeros(len(C)); s = 1
    for t in range(n, len(X)):
        if t == n: u, d = U[t], D[t]
        else:
            if U[t] < u or X[t-1] > u: u = U[t]
            if D[t] > d or X[t-1] < d: d = D[t]
        s = -1 if s > 0 and X[t] < d else 1 if s < 0 and X[t] > u else s
        out[t] = s
    return out
def atr_stop_side(H, L, C, n=21, k=3):  # S: highest close of the trend - k*ATR, one-way; close beyond the stop turns it for the next bar
    atr = true_range_avg(H, L, C, n).tolist(); X = C.tolist(); out = np.zeros(len(C)); s = 1
    for t in range(n, len(X)):
        c, w = X[t], k*atr[t]
        if t == n: best, stop = c, c-w
        best = max(best, c) if s > 0 else min(best, c)
        stop = max(stop, best-w) if s > 0 else min(stop, best+w)
        if (c < stop) if s > 0 else (c > stop): s = -s; best = c; stop = c-s*w
        out[t] = s
    return out
def ha_open(O, H, L, C):                # T: HAopen = mean of the previous HA open and close, first = (O+C)/2
    hc = (O+H+L+C)/4; o = np.empty(len(C)); o[0] = (O[0]+C[0])/2
    if len(C) > 1: o[1:] = lfilter([.5], [1, -.5], hc[:-1], zi=[.5*o[0]])[0]
    return o, hc
def true_range(H, L, C):                # Wilder; needs the previous close, so it starts at bar 1
    p = lag(C, 1); return np.maximum(H, p)-np.minimum(L, p)
def true_range_avg(H, L, C, n): return rma(true_range(H, L, C), n)

# ---------- signals ----------
def signals(O, H, L, C, V, end):
    O, H, L, C = (np.asarray(x, float) for x in (O, H, L, C)); out = {}; mid = (H+L)/2; up1 = lag(C, 1)
    def state(name, s): s = np.asarray(s, float); out[name+STATE] = s; out[name+FLIP] = flip(s)
    def over(name, a, b=0.0, scale=C): state(name, sgn(a-b, scale))
    def ma_event(name, m):              # M signal_ma: open below, close above, line rising = buy; mirrored = sell
        o, c, r = sgn(O-m, C), sgn(C-m, C), sgn(m-lag(m, 1), C)
        out[name+EVENT] = both((o < 0) & (c > 0) & (r > 0), (o > 0) & (c < 0) & (r < 0))
    with np.errstate(invalid='ignore', divide='ignore'):
        for n in (10, 20, 30, 50, 100, 200):
            over(f'T01 SMA{n}', C, sma(C, n))                         # V: price > MA = buy
            over(f'T02 EMA{n}', C, ema(C, n))                         # V
        over('T03 SMA50/200', sma(C, 50), sma(C, 200))                # S: golden / death cross
        over('T04 WMA30', C, wma(C, 30))                              # T 30, V rule
        over('T05 RMA30', C, rma(C, 30))                              # T 30, V rule
        over('T06 TRIMA30', C, sma(sma(C, 15), 16))                   # T: even n = SMA(n/2+1) of SMA(n/2)
        e1 = ema(C, 14); e2 = ema(e1, 14); e3 = ema(e2, 14)
        ma_event('T07 DEMA14', 2*e1-e2)                               # M
        ma_event('T08 TEMA14', 3*e1-3*e2+e3)                          # M
        e = [C]
        for _ in range(6): e.append(ema(e[-1], 5))
        v = 0.7; c1 = -v**3; c2 = 3*(v*v-c1); c3 = -6*v*v-3*(v-c1); c4 = 1+3*v-c1+3*v*v
        over('T09 T3', C, c1*e[6]+c2*e[5]+c3*e[4]+c4*e[3])            # T: 5, 0.7
        over('T10 HMA20', C, wma(2*wma(C, 10)-wma(C, 20), 4))         # T, S: 20, int(sqrt(20)) = 4
        over('T11 ZLEMA30', C, ema(2*C-lag(C, 14), 30))               # T: lag = int(29/2)
        over('T12 KAMA10', C, kama(C))                                # M, S
        ma_event('T13 FRAMA14', frama(H, L, C, 14))                   # M
        over('T14 VIDYA', C, vidya(C))                                # M, T
        over('T15 MAMA/FAMA', *mama(C))                               # T: MAMA > FAMA
        over('T16 McGinley14', C, mcginley(C))                        # T
        g = np.exp(-(np.arange(9)-math.floor(.85*8))**2/(2*(9/6)**2)) # T: peak floor(.85(n-1)), s = n/6, j = 0 oldest
        over('T17 ALMA9', C, fir(C, g[::-1]/g.sum()))
        slope = lambda x, n: fir(x, ((n-1)/2-np.arange(n))*12/(n*(n*n-1)))    # least-squares slope per bar
        over('T18 LSMA14', C, sma(C, 14)+slope(C, 14)*6.5)            # T, S: end point of the line
        rb = np.array([sma(C, n) for n in range(20, 66, 5)])          # S: SMA 20..65 step 5; shortest beyond all longer ones
        state('T19 Ribbon', both(sgn(rb[0]-rb[1:].max(0), C) > 0, sgn(rb[0]-rb[1:].min(0), C) < 0))
        e12, e26 = ema(C, 12), ema(C, 26); macd = e12-e26
        over('T20 MACD/ศูนย์', e12, e26)                              # M, S: zero cross
        over('T20 MACD/สัญญาณ', macd, ema(macd, 9))                   # V: MACD > signal (EMA 9, card)
        tr = true_range(H, L, C)
        u, d = H-lag(H, 1), lag(L, 1)-L                               # Wilder DM; ATR is common to both DI
        pdm = rma(np.where(np.isnan(u), NAN, np.where((u > d) & (u > 0), u, 0)), 14)
        mdm = rma(np.where(np.isnan(u), NAN, np.where((d > u) & (d > 0), d, 0)), 14)
        tot = pdm+mdm; dx = np.where(np.isnan(tot), NAN, np.where(tot > 0, 100*np.abs(pdm-mdm)/np.where(tot > 0, tot, 1), 0))
        adx = rma(dx, 14); di = sgn(pdm-mdm, C)
        state('T21 DI', di)                                           # M, S: +DI against -DI
        state('T21 DI+ADX>20', di*((adx > 20) & (adx > lag(adx, 1)))) # V rule (1): and ADX > 20 and rising, both sides
        n = 14; ar = np.zeros(len(C))                                 # T: window n+1 bars, newest of equal extremes
        if len(C) > n: ar[n:] = win(L, n+1)[:, ::-1].argmin(1)-win(H, n+1)[:, ::-1].argmax(1)
        state('T22 Aroon14', np.sign(ar))                             # Up > Down = high more recent than low
        one = np.ones(14)
        over('T23 Vortex14', fir(np.abs(H-lag(L, 1)), one), fir(np.abs(L-lag(H, 1)), one))   # common divisor sum(TR)
        state('T24 SAR', sar_side(H, L))                              # M, S, T
        state('T25 SuperTrend', supertrend_side(H, L, C))             # T
        state('T26 ATR trail', atr_stop_side(H, L, C))                # S
        w = 3*rma(tr, 22); a, b = hh(H, 22)-w, ll(L, 22)+w            # S/T Chandelier: close above short line = up,
        state('T28 Chandelier', hold(both((C > b) & ~(C < a), (C < a) & ~(C > b))))          # below long line = down, else keep
        w = rma(tr, 10); a, b = hh(hh(H, 10)-w, 9), ll(ll(L, 10)+w, 9)# T: 10, 1, 9; V: beyond both lines
        state('T29 Kroll', both(C > np.maximum(a, b), C < np.minimum(a, b)))
        mp = lambda n: (hh(H, n)+ll(L, n))/2                          # Ichimoku 9, 26, 52
        T, K = mp(9), mp(26); A, B = lag((T+K)/2, 26), lag(mp(52), 26)# cloud over bar t was computed at t-26
        over('T30 Ichimoku C/K', C, K)                                # S rule (4)
        over('T30 Ichimoku T/K', T, K)                                # S rule (3)
        state('T30 Ichimoku เมฆ', both(C > np.maximum(A, B), C < np.minimum(A, B)))          # rule (2)
        state('T30 Ichimoku ครบชุด', both((A > B) & (K > A) & (T > K) & (C > T), (A < B) & (K < A) & (T < K) & (C < T)))  # V (1)
        jaw, teeth, lips = lag(rma(mid, 13), 8), lag(rma(mid, 8), 5), lag(rma(mid, 5), 3)    # drawn forward 8, 5, 3
        state('T31 Alligator', both((lips > teeth) & (teeth > jaw), (lips < teeth) & (teeth < jaw)))                      # T
        ho, hc = ha_open(O, H, L, C); over('T32 Heikin-Ashi', hc, ho) # T: candle colour
        over('T33 TRIX14', e3, lag(e3, 1))                            # M: TRIX above zero = EMA3 rising
        leg = lambda r, s: sma(roc(C, r), s)
        kst = leg(10, 10)+2*leg(15, 10)+3*leg(20, 10)+4*leg(30, 15)
        over('T34 KST', kst, sma(kst, 9), 100)                        # T: signal SMA 9
        spk = kst+leg(40, 50)+2*leg(65, 65)+3*leg(75, 75)+4*leg(100, 100)+leg(195, 130)+2*leg(265, 130)+3*leg(390, 130)+4*leg(530, 195)
        over('T35 Special K', spk, sma(spk, 100), 100)                # S formula; comparison line SMA 100 (card)
        over('T36 Coppock', wma(roc(C, 14)+roc(C, 11), 10), 0.0, 100) # S: zero cross
        pmo = rec(10*rec(roc(C, 1), 35, 2/35), 20, 2/20)              # S: smoothing factor 2/n
        over('T37 PMO', pmo, ema(pmo, 10), 100)                       # S: signal = EMA 10
        over('T38 TSI', ema(ema(C-up1, 25), 13))                      # T: sign of the numerator, divisor > 0
        over('T39 Slope14', slope(C, 14))                             # T
        over('T40 CTI20', slope(C, 20))                               # T: correlation has the sign of the slope
        over('T44 Hilbert', C, ht_trendline(C))                       # T, V rule
        over('T45 SSF10', C, ssf(C))                                  # T, V rule
        mv = 100*macd/rma(tr, 26); over('T49 MACD-V', mv, ema(mv, 9), 100)                   # T: signal cross
    return out

# ---------- selftest ----------
def bars(n, seed):
    r = np.random.default_rng(seed); c = np.round(2000+np.cumsum(r.standard_t(4, n)*.6), 2)
    o = np.round(np.r_[2000, c[:-1]]+r.normal(0, .1, n), 2); e = np.round(np.abs(r.normal(0, .5, (2, n))), 2)
    return o, np.maximum(o, c)+e[0], np.minimum(o, c)-e[1], c, r.integers(1, 99, n)*1.0, np.arange(n)*5+5

def naive(O, H, L, C):                  # plain-loop states written straight from the definitions
    n = len(C); sg = lambda d, tol=1e-8: (d > tol)*1-(d < -tol)*1; R = {}
    def ma(name, f, first): R[name] = [sg(C[t]-f(t)) if t >= first else 0 for t in range(n)]
    def emal(x, p, a, s0=0):
        y = [None]*n; y[s0+p-1] = sum(x[s0:s0+p])/p
        for t in range(s0+p, n): y[t] = a*x[t]+(1-a)*y[t-1]
        return y
    W = lambda p, t: sum((p-i)*C[t-i] for i in range(p))/(p*(p+1)/2)
    ma('T01 SMA50', lambda t: sum(C[t-49:t+1])/50, 49); ma('T04 WMA30', lambda t: W(30, t), 29)
    tw = [min(i+1, 30-i) for i in range(30)]
    ma('T06 TRIMA30', lambda t: sum(a*C[t-i] for i, a in enumerate(tw))/sum(tw), 29)
    ma('T10 HMA20', lambda t: sum((4-i)*(2*W(10, t-i)-W(20, t-i)) for i in range(4))/10, 22)
    ma('T18 LSMA14', lambda t: np.polyval(np.polyfit(np.arange(14), C[t-13:t+1]-C[t], 1), 13)+C[t], 13)
    x = emal(C, 30, 2/31); ma('T02 EMA30', lambda t: x[t], 29); y = emal(C, 30, 1/30); ma('T05 RMA30', lambda t: y[t], 29)
    f, s = emal(C, 12, 2/13), emal(C, 26, 2/27); m = [f[t]-s[t] if t > 24 else 0 for t in range(n)]; q = emal(m, 9, .2, 25)
    R['T20 MACD/สัญญาณ'] = [sg(m[t]-q[t]) if t >= 33 else 0 for t in range(n)]
    k, z = [0]*n, C[9]; v, w = [0]*n, C[8]
    for t in range(9, n):
        dv = [C[i]-C[i-1] for i in range(t-8, t+1)]; w += 2/13*abs(sum(dv))/sum(map(abs, dv))*(C[t]-w); v[t] = sg(C[t]-w)
        if t > 9:
            er = abs(C[t]-C[t-10])/sum(abs(C[i]-C[i-1]) for i in range(t-9, t+1)); z += (er*(2/3-2/31)+2/31)**2*(C[t]-z); k[t] = sg(C[t]-z)
    R['T12 KAMA10'], R['T14 VIDYA'] = k, v
    P, M = [0]*n, [0]*n
    for t in range(1, n):
        a, b = H[t]-H[t-1], L[t-1]-L[t]; P[t] = a if a > b and a > 0 else 0; M[t] = b if b > a and b > 0 else 0
    p, m = emal(P, 14, 1/14, 1), emal(M, 14, 1/14, 1); dx = [abs(p[t]-m[t])/(p[t]+m[t])*100 if t > 13 else 0 for t in range(n)]; ax = emal(dx, 14, 1/14, 14)
    R['T21 DI'] = [sg(p[t]-m[t]) if t > 13 else 0 for t in range(n)]
    R['T21 DI+ADX>20'] = [R['T21 DI'][t] if t > 27 and ax[t] > 20 and ax[t] > ax[t-1] else 0 for t in range(n)]
    ago = lambda z, t: min(i for i in range(15) if z[t-i] == max(z[t-14:t+1]))
    R['T22 Aroon14'] = [sg(ago(-L, t)-ago(H, t)) if t > 13 else 0 for t in range(n)]
    R['T23 Vortex14'] = [sg(sum(abs(H[i]-L[i-1])-abs(L[i]-H[i-1]) for i in range(t-13, t+1))) if t > 13 else 0 for t in range(n)]
    TR = [0]+[max(H[t], C[t-1])-min(L[t], C[t-1]) for t in range(1, n)]; at = emal(TR, 10, .1, 1); kr = [0]*n
    for t in range(18, n):
        a = max(max(H[i-9:i+1])-at[i] for i in range(t-8, t+1)); b = min(min(L[i-9:i+1])+at[i] for i in range(t-8, t+1))
        kr[t] = 1 if C[t] > max(a, b) else -1 if C[t] < min(a, b) else 0
    R['T29 Kroll'] = kr
    mp = lambda p, t: (max(H[t-p+1:t+1])+min(L[t-p+1:t+1]))/2; ic = [0]*n
    for t in range(77, n):
        T, K, u = mp(9, t), mp(26, t), t-26; A, B = (mp(9, u)+mp(26, u))/2, mp(52, u)
        ic[t] = 1 if A > B and K > A and T > K and C[t] > T else -1 if A < B and K < A and T < K and C[t] < T else 0
    R['T30 Ichimoku ครบชุด'] = ic
    ks = [sum(a*sum(100*(C[i]/C[i-r]-1) for i in range(t-j+1, t+1))/j for a, r, j in ((1, 10, 10), (2, 15, 10), (3, 20, 10), (4, 30, 15))) if t > 43 else 0 for t in range(n)]
    R['T34 KST'] = [sg(ks[t]-sum(ks[t-8:t+1])/9) if t > 51 else 0 for t in range(n)]
    R['T40 CTI20'] = [sg(np.corrcoef(np.arange(20), C[t-19:t+1])[0, 1], 1e-10) if t > 18 else 0 for t in range(n)]
    return R

def selftest():
    bad = 0; t0 = time.time()
    def check(ok, msg):
        nonlocal bad; bad += not ok; print('PASS' if ok else 'FAIL', msg)
    names = [x.strip() for x in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'names.txt'), encoding='utf-8') if x.strip()]
    b = bars(6000, 1); s = signals(*b)
    check(set(s) == set(names), f'names {len(s)}/{len(names)} missing {set(names)-set(s)} extra {set(s)-set(names)}')
    check(all(len(x) == 6000 and set(np.unique(x)) <= {-1., 0., 1.} for x in s.values()), 'length and values in -1, 0, +1')
    few = [k for k, x in s.items() if (x > 0).sum() < 3 or (x < 0).sum() < 3]; check(not few, f'both directions occur; rare: {few}')
    worst = []
    for cut in (30, 777, 2001, 3500, 5999):
        p = signals(*(x[:cut] for x in b)); worst += [(k, cut) for k in names if not np.array_equal(p[k], s[k][:cut])]
    check(not worst, f'no later data used, cuts 30/777/2001/3500/5999; differences: {worst[:5]}')
    O, H, L, C, V, e = b; m = signals(4000-O, 4000-L, 4000-H, 4000-C, V, e); ratio = ('T16', 'T34', 'T35', 'T36', 'T37')
    ag = {k: np.mean(m[k][1000:] == -s[k][1000:]) for k in names}
    lin = {k: a for k, a in ag.items() if not k.startswith(ratio)}; rat = {k: a for k, a in ag.items() if k.startswith(ratio)}
    check(min(lin.values()) == 1, f'upside-down prices, additive rules: {sum(a == 1 for a in lin.values())}/{len(lin)} exact; lowest {min(lin.items(), key=lambda z: z[1])}')
    check(min(rat.values()) > .97, f'upside-down prices, ratio rules (only near-symmetric): lowest {min(rat.items(), key=lambda z: z[1])}')
    b2 = bars(1500, 2); s2 = signals(*b2)
    for k, x in naive(*b2[:4]).items():
        df = int(np.sum(s2[k+STATE] != np.array(x))); check(df == 0, f'plain loop {k}: {df} different bars of 1500')
    k = 'T05 RMA30'; last = 0; fl = []
    for x in s2[k+STATE]: fl.append(x if x and last and x != last else 0); last = x or last
    check(np.array_equal(fl, s2[k+FLIP]), 'plain loop flip rule')
    print(f'{"ALL PASS" if not bad else str(bad)+" FAILED"} in {time.time()-t0:.1f} s'); return bad

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if '--selftest' in sys.argv: sys.exit(1 if selftest() else 0)
