#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""in1_ind — ใบ IN-1 ส่วน ค: อินดิเคเตอร์มาตรฐานและรูปแท่งเทียน ค่าเริ่มต้นของแหล่ง กติกาตำราข้อแรก (รหัสตาม Research/need_accuracy/in1_list.md)
signals(O, H, L, C, V, end) → {ชื่อ: ทิศต่อแท่ง −1/0/+1} ใช้แท่งที่ปิดแล้วเท่านั้น
"สถานะ" = ถือทิศนั้นทุกแท่งที่เงื่อนไขยังจริง · "พลิก" = เฉพาะแท่งที่ทิศเปลี่ยน · "เหตุการณ์" = กติกาที่เป็นจังหวะอยู่แล้ว
ไม่ได้ใส่จากรายการ: T53 (คะแนนรวมจากตัวอื่น เป็นคำถามการผสม) · O35 (เครื่องหมายซ้ำ T01) · V06 (แถบ ±5% ใช้กับแท่งรายวัน)
usage: in1_ind.py --selftest"""
import sys
import numpy as np
import talib as ta
sg = np.sign
TIE = 1e-9   # K กับ D เท่ากันพอดีบ่อย (0 หรือ 100) เศษทศนิยมต้องไม่ตัดสินทิศ


def prev(x, k=1):
    y = np.full(len(x), np.nan); y[k:] = x[:-k]; return y


def ff(e):
    """ค้างทิศล่าสุดไว้จนมีทิศใหม่"""
    i = np.where(e != 0, np.arange(len(e)), 0); return e[np.maximum.accumulate(i)]


def updn(up, dn): return np.asarray(up, float) - np.asarray(dn, float)


def demarker(H, L, n=14):
    a = ta.SMA(np.r_[0., np.maximum(np.diff(H), 0)], n); b = ta.SMA(np.r_[0., np.maximum(-np.diff(L), 0)], n)
    with np.errstate(all="ignore"): return a / (a + b)


def vigor(O, H, L, C, n=10):
    w = lambda x: (x + 2 * prev(x) + 2 * prev(x, 2) + prev(x, 3)) / 6
    with np.errstate(all="ignore"): r = ta.SMA(w(C - O), n) / ta.SMA(w(H - L), n)
    return r, w(r)


def laguerre(C, g=.5):
    a = b = c = d = C[0]; out = []
    for p in C.tolist():
        a1, b1, c1 = a, b, c; a = (1 - g) * p + g * a; b = -g * a + a1 + g * b; c = -g * b + b1 + g * c; d = -g * c + c1 + g * d
        u = max(a - b, 0) + max(b - c, 0) + max(c - d, 0); v = max(b - a, 0) + max(c - b, 0) + max(d - c, 0); out.append(u / (u + v) if u + v > 0 else .5)
    return np.array(out)


def atr_trail(H, L, C, n=21, k=3.):
    A = ta.ATR(H, L, C, n).tolist(); s, hi, lo, out = 0, 0., 0., []
    for c, a in zip(C.tolist(), A):
        if a != a: out.append(0); continue
        if s == 0: s, hi = 1, c
        if s > 0:
            hi = max(hi, c)
            if c < hi - k * a: s, lo = -1, c
        else:
            lo = min(lo, c)
            if c > lo + k * a: s, hi = 1, c
        out.append(s)
    return np.array(out, float)


def premier(x, near=.2, far=.9):
    """เลย ±far แล้วข้าม ±near กลับหากลาง = ทิศสวน"""
    arm, p, out = 0, 0., []
    for v in np.nan_to_num(x).tolist():
        e = 0
        if v > far: arm = 1
        elif v < -far: arm = -1
        if arm > 0 and p >= near > v: e, arm = -1, 0
        elif arm < 0 and p <= -near < v: e, arm = 1, 0
        out.append(e); p = v
    return np.array(out, float)


def special_k(C):
    P = ((10, 10, 1), (15, 10, 2), (20, 10, 3), (30, 15, 4), (40, 50, 1), (65, 65, 2), (75, 75, 3), (100, 100, 4), (195, 130, 1), (265, 130, 2), (390, 130, 3), (530, 195, 4))
    return sum(w * ta.SMA(ta.ROC(C, r), n) for r, n, w in P)


def day_levels(H, L, C, day):
    """(H, L, C) ของช่วงก่อนหน้า (วัน server หรือสัปดาห์เริ่มวันจันทร์) ต่อแท่ง · Pivot: แท่ง ≤ 15 นาทีใช้วันก่อน เกินนั้นใช้สัปดาห์ก่อน ตามแหล่ง"""
    f = np.flatnonzero(np.r_[True, day[1:] != day[:-1]]); k = np.cumsum(np.r_[True, day[1:] != day[:-1]]) - 1
    e = np.r_[f[1:], len(day)] - 1; return [np.r_[np.nan, x[:-1]][k] for x in (np.maximum.reduceat(H, f), np.minimum.reduceat(L, f), C[e])]


def day_vwap(H, L, C, V, day):
    f = np.flatnonzero(np.r_[True, day[1:] != day[:-1]]); k = np.cumsum(np.r_[True, day[1:] != day[:-1]]) - 1
    a, b = np.cumsum((H + L + C) / 3 * V), np.cumsum(V); return (a - np.r_[0., a][f][k]) / np.maximum(b - np.r_[0., b][f][k], 1e-9)


def signals(O, H, L, C, V, end):
    out = {}; day = (end - 1) // 1440; pday = (day + 3) // 7 if np.median(np.diff(end)) > 15 else day; HL = (H + L) / 2; S = lambda x, n: ta.SMA(x, n)

    def put(n, x):
        x = np.nan_to_num(np.asarray(x, float)); assert len(x) == len(C) and n not in out, n; out[n] = x.astype(np.int8)

    def st(n, x):
        x = sg(np.round(np.nan_to_num(np.asarray(x, float)), 10)); f = ff(x); put(n + " สถานะ", x); put(n + " พลิก", np.where((x != 0) & (np.r_[0., f[:-1]] != x), x, 0))

    def ev(n, up, dn): put(n + " เหตุการณ์", updn(up, dn))
    with np.errstate(all="ignore"):
        for n in (10, 20, 30, 50, 100, 200): st(f"T01 SMA{n}", C - S(C, n)); st(f"T02 EMA{n}", C - ta.EMA(C, n))
        st("T03 SMA50/200", S(C, 50) - S(C, 200)); st("T04 WMA30", C - ta.WMA(C, 30)); st("T05 RMA30", C - ta.RMA(C, 30)); st("T06 TRIMA30", C - ta.TRIMA(C, 30))
        for n, x in (("T07 DEMA14", ta.DEMA(C, 14)), ("T08 TEMA14", ta.TEMA(C, 14)), ("T13 FRAMA14", ta.FRAMA(H, L, 14))): ev(n, (O < x) & (C > x) & (x > prev(x)), (O > x) & (C < x) & (x < prev(x)))
        for n, x in (("T09 T3", ta.T3(C, 5, .7)), ("T10 HMA20", ta.HMA(C, 20)), ("T11 ZLEMA30", ta.ZLEMA(C, 30)), ("T12 KAMA10", ta.KAMA(C, 10)), ("T14 VIDYA", ta.VIDYA(C, 12, 9)), ("T16 McGinley14", ta.MCGD(C, 14)), ("T17 ALMA9", ta.ALMA(C, 9, 6., .85)), ("T18 LSMA14", ta.LINEARREG(C, 14)), ("T44 Hilbert", ta.HT_TRENDLINE(C)), ("T45 SSF10", ta.SSF(C, 10))): st(n, C - x)
        a, b = ta.MAMA(C, .5, .05); st("T15 MAMA/FAMA", a - b)
        R = np.stack([S(C, n) for n in range(20, 66, 5)]); st("T19 Ribbon", updn((R[0] > R[1:]).all(0), (R[0] < R[1:]).all(0)))
        a, b, _ = ta.MACD(C, 12, 26, 9); st("T20 MACD/สัญญาณ", a - b); st("T20 MACD/ศูนย์", a)
        p, m, x = ta.PLUS_DI(H, L, C, 14), ta.MINUS_DI(H, L, C, 14), ta.ADX(H, L, C, 14); st("T21 DI", p - m); ok = (x > 20) & (x > prev(x)); st("T21 DI+ADX>20", updn(ok & (p > m), ok & (p < m)))
        st("T22 Aroon14", ta.AROONOSC(H, L, 14)); a, b = ta.VORTEX(H, L, C, 14); st("T23 Vortex14", a - b); st("T24 SAR", C - ta.SAR(H, L, .02, .2)); st("T25 SuperTrend", ta.SUPERTREND(H, L, C, 10, 3.)[1]); st("T26 ATR trail", atr_trail(H, L, C))
        a, b = ta.CE(H, L, C, 22, 3.); st("T28 Chandelier", ff(np.nan_to_num(updn(C > prev(b), C < prev(a))))); a, b = ta.CKSP(H, L, C, 10, 1., 9); st("T29 Kroll", updn((C > a) & (C > b), (C < a) & (C < b)))
        mid = lambda n: (ta.MAX(H, n) + ta.MIN(L, n)) / 2
        t, k = mid(9), mid(26); A, B = prev((t + k) / 2, 26), prev(mid(52), 26); st("T30 Ichimoku ครบชุด", updn((A > B) & (k > A) & (t > k) & (C > t), (A < B) & (k < A) & (t < k) & (C < t)))
        st("T30 Ichimoku เมฆ", updn((C > A) & (C > B), (C < A) & (C < B))); st("T30 Ichimoku T/K", t - k); st("T30 Ichimoku C/K", C - k)
        jaw, teeth, lips = prev(ta.RMA(HL, 13), 8), prev(ta.RMA(HL, 8), 5), prev(ta.RMA(HL, 5), 3); st("T31 Alligator", updn((lips > teeth) & (teeth > jaw), (lips < teeth) & (teeth < jaw)))
        a, _, _, b = ta.HA(O, H, L, C); st("T32 Heikin-Ashi", b - a); st("T33 TRIX14", ta.TRIX(C, 14)); a, b = ta.KST(C); st("T34 KST", a - b); x = special_k(C); st("T35 Special K", x - S(x, 100)); st("T36 Coppock", ta.COPPOCK(C))
        x = ta.EMA(10 * ta.EMA(ta.ROC(C, 1), 34), 19); st("T37 PMO", x - ta.EMA(x, 10)); st("T38 TSI", ta.TSI(C, 25, 13)); st("T39 Slope14", ta.LINEARREG_SLOPE(C, 14)); st("T40 CTI20", ta.CTI(C, 20)); a, b, _ = ta.MACDV(H, L, C, 12, 26, 9); st("T49 MACD-V", a - b)
        turn = lambda x, lo, hi: ((x < lo) & (x > prev(x)), (x > hi) & (x < prev(x)))
        x = ta.RSI(C, 14); ev("O01 RSI 30/70", *turn(x, 30, 70)); st("O01 RSI 50", x - 50); x = ta.CMOU(C, 14); st("O03 CMO/SMA10", x - S(x, 10)); ev("O03 CMO ±50", x < -50, x > 50)
        a, b = ta.STOCH(H, L, C, 5, 3, 0, 3, 0); st("O04 Stoch K/D", a - b); ev("O04 Stoch 20/80", (a < 20) & (b < 20) & (a - b > TIE), (a > 80) & (b > 80) & (b - a > TIE)); ev("O05 Williams", *turn(ta.WILLR(H, L, C, 14), -80, -20))
        a, b, _ = ta.KDJ(H, L, C); st("O06 KDJ", a - b); a, b = ta.STOCHRSI(C, 14, 5, 3, 0); st("O07 StochRSI 50", a - 50); ev("O07 StochRSI 20/80", (a < 20) & (b < 20) & (a - b > TIE), (a > 80) & (b > 80) & (b - a > TIE))
        x = ta.CCI(H, L, C, 14); ev("O08 CCI เกิน 100", x > 100, x < -100); ev("O08 CCI กลับ 100", *turn(x, -100, 100)); q = ta.SUM(sg(np.nan_to_num(x)), 6); st("O09 Woodies", updn(q == 6, q == -6))
        st("O10 AO", ta.AO(H, L)); x = ta.AC(H, L); d = lambda y: (y > prev(y)) & (prev(y) > prev(y, 2)) & ((prev(y) > 0) | (prev(y, 2) > prev(y, 3))); ev("O11 AC", d(x), d(-x)); x = ta.MOM(C, 14); st("O12 Momentum เพิ่ม", x - prev(x)); st("O12 Momentum ศูนย์", x)
        ev("O13 DeMarker", *turn(demarker(H, L), .3, .7)); a, b = vigor(O, H, L, C); st("O14 Vigor", a - b); a, b = ta.ERI(H, L, C, 13); ev("O15 Bulls/Bears", (b < 0) & (b > prev(b)), (a > 0) & (a < prev(a))); st("O15 Bulls+Bears", a + b)
        x = ta.ULTOSC(H, L, C, 7, 14, 28); ev("O16 Ultimate", x > 70, x < 30); x = ta.CRSI(C, 3, 2, 100); ev("O17 Connors", x < 10, x > 90); a, b = ta.SMI(H, L, C, 13, 2, 25, 9); st("O18 SMI", a - b); a, b = ta.FISHER(H, L, 10); st("O19 Fisher", a - b)
        x = ta.STC(C, 23, 50, 10); ev("O20 STC", (x > 25) & (prev(x) <= 25), (x < 75) & (prev(x) >= 75)); a, b = ta.WAVETREND(H, L, C, 10, 21, 4); st("O21 WaveTrend", a - b); x = laguerre(C); ev("O22 Laguerre", (x > .2) & (prev(x) <= .2), (x < .8) & (prev(x) >= .8)); put("O23 Premier เหตุการณ์", premier(ta.PSO(H, L, C, 8, 5)))
        st("O25 BOP", S(ta.BOP(O, H, L, C), 14)); st("O26 Qstick", ta.QSTICK(O, C, 10)); st("O28 Psych", ta.PSY(C, 12) - 50); st("O29 Derivative", ta.DOSC(C, 14, 5, 3, 9)); x = ta.MOM(ta.RSI(C, 14), 9) + S(ta.RSI(C, 3), 3); st("O30 Composite", updn((x > S(x, 13)) & (x > S(x, 33)), (x < S(x, 13)) & (x < S(x, 33))))
        x = ta.CG(C, 10); st("O31 CG", x - prev(x)); st("O32 Universal", ta.SSF(C - prev(C, 2), 20)); st("O33 Forecast", ta.FOSC(C, 5)); st("O34 DPO", ta.DPO(C, 20))
        u, _, w = ta.BBANDS(C, 20, 2., 2., 0); ev("V01 Bollinger", C < w, C > u); u, _, w = ta.KC(H, L, C, 20, 10, 2.); ev("V02 Keltner", C > u, C < w); x = S(C, 14); ev("V03 Envelopes", C > x * 1.001, C < x * .999)
        u, _, w = ta.BBANDS(C, 20, 2., 2., 0); ku, _, kw = ta.KC(H, L, C, 20, 20, 1.5); q = (u < ku) & (w > kw); rel = np.r_[False, q[:-1]] & ~q; x = ta.SQZMOM(H, L, C)[0]; ev("V07 Squeeze", rel & (x > 0) & (x > prev(x)), rel & (x < 0) & (x < prev(x))); st("V13 Rel Volatility", ta.RVI(C, 14, 10) - 50)
        x = ta.OBV(C, V); st("Q01 OBV", x - S(x, 20)); x = ta.AD(H, L, C, V); st("Q02 A/D", x - S(x, 20)); st("Q03 Chaikin Osc", ta.ADOSC(H, L, C, V, 3, 10)); st("Q04 CMF", ta.CMF(H, L, C, V, 20)); x = ta.MFI(H, L, C, V, 14); ev("Q05 MFI", x < 20, x > 80)
        st("Q06 Force", ta.EFI(C, V, 13)); st("Q07 EMV", ta.EMV(H, L, V, 14)); a, b = ta.KVO(H, L, C, V, 34, 55, 13); st("Q08 Klinger", a - b); x = ta.NVI(C, V); st("Q10 NVI", x - ta.EMA(x, 255)); st("Q11 VWMA30", C - ta.VWMA(C, V, 30)); st("Q12 VWAP วัน", C - day_vwap(H, L, C, V, day))
        ev("S01 Donchian20", C > prev(ta.MAX(H, 20)), C < prev(ta.MIN(L, 20))); h, l, c = day_levels(H, L, C, pday); P = (h + l + c) / 3; st("S02 Pivot", C - P); st("S02 Pivot R1/S1", updn(C > 2 * P - l, C < 2 * P - h))
        top = lambda x: (prev(x, 2) > prev(x, 3)) & (prev(x, 2) > prev(x, 4)) & (prev(x, 2) > prev(x)) & (prev(x, 2) > x)   # ยอดอยู่สองแท่งก่อน จึงรู้ตอนนี้

        def last(e, x): i = np.maximum.accumulate(np.where(e, np.arange(len(e)), -1)); return np.where(i >= 0, x[i], np.nan)
        fu, fd = last(top(H), prev(H, 2)), last(top(-L), prev(L, 2)); fu, fd = prev(fu), prev(fd); ev("S04 Fractals", (C > fu) & (prev(C) <= fu) & (C > teeth), (C < fd) & (prev(C) >= fd) & (C < teeth))
    skip = {"CDLDOJI", "CDLDRAGONFLYDOJI", "CDLGRAVESTONEDOJI", "CDLHIGHWAVE", "CDLLONGLEGGEDDOJI", "CDLRICKSHAWMAN", "CDLSHORTLINE", "CDLSPINNINGTOP", "CDLTAKURI"}   # ไม่บอกทิศ หรือทิศขึ้นกับแนวโน้มก่อน
    F = [f for f in ta.get_function_groups()["Pattern Recognition"] if f not in skip]; assert len(F) == 52, len(F)
    for f in F: put("C " + f[3:], sg(getattr(ta, f)(O, H, L, C)))
    return out


def fake(rng, n=6000):
    """แท่งสังเคราะห์ 60 นาที 23 แท่งต่อวัน ราคาปัดสองตำแหน่ง"""
    r = rng.normal(0, .0015, n) * np.exp(rng.normal(0, .5, n)); C = 1500 * np.exp(np.cumsum(r)); O = np.r_[1500., C[:-1]] * (1 + rng.normal(0, 1e-4, n)); w = np.abs(rng.normal(0, .0008, (2, n)))
    H, L = np.maximum(O, C) * (1 + w[0]), np.minimum(O, C) * (1 - w[1]); O, H, L, C = (np.round(x, 2) for x in (O, H, L, C))
    d, k = np.divmod(np.arange(n), 23); return O, H, L, C, rng.integers(50, 5000, n).astype(float), (15340 + d) * 1440 + (k + 2) * 60


def own_formulas(O, H, L, C, V):
    """สูตรเขียนเองทีละแท่ง → {ชื่อ: (ค่าของ TA-Lib, ค่าเขียนเอง)}"""
    n = len(C); R = range(n); roll = lambda f, x, k: np.array([f(x[i - k + 1:i + 1]) if i >= k - 1 else np.nan for i in R])

    def smooth(x, a, first, k):
        y = np.full(n, np.nan); y[k] = first
        for i in range(k + 1, n): y[i] = y[i - 1] + a * (x[i] - y[i - 1])
        return y
    ema = lambda x, k: smooth(x, 2 / (k + 1), x[:k].mean(), k - 1); d = np.r_[0., np.diff(C)]; w14 = lambda x: smooth(x, 1 / 14, x[1:15].mean(), 14); u, v = w14(np.maximum(d, 0)), w14(np.maximum(-d, 0))
    hh, ll = roll(np.max, H, 14), roll(np.min, L, 14); tp = (H + L + C) / 3; m = roll(np.mean, tp, 14); md = roll(lambda x: np.abs(x - x.mean()).mean(), tp, 14)
    up, dn = np.r_[0., np.diff(H)], np.r_[0., -np.diff(L)]; pdm, mdm = np.where((up > dn) & (up > 0), up, 0), np.where((dn > up) & (dn > 0), dn, 0); tr = np.r_[H[0] - L[0], np.maximum(H[1:], C[:-1]) - np.minimum(L[1:], C[:-1])]
    wma = lambda x, k: roll(lambda y: (y * np.arange(1, k + 1)).sum() / (k * (k + 1) / 2), x, k); sd = roll(np.std, C, 20)
    fk = 100 * (C - roll(np.min, L, 5)) / (roll(np.max, H, 5) - roll(np.min, L, 5)); mf = ((C - L) - (H - C)) / np.where(H > L, H - L, np.inf) * V; s20 = lambda x: roll(np.sum, x, 20)
    bp = C - np.r_[L[0], np.minimum(L[1:], C[:-1])]; av = lambda k: roll(np.sum, bp, k) / roll(np.sum, tr, k); a1 = roll(lambda x: np.argmax(x[::-1]), H, 15); a2 = roll(lambda x: np.argmin(x[::-1]), L, 15); q = sg(np.r_[0., np.round(np.diff(tp), 6)]) * tp * V   # ราคาเฉลี่ยเท่าเดิม = 0 ไม่ใช่เศษทศนิยม
    pos, neg = roll(np.sum, np.maximum(q, 0), 14), roll(np.sum, np.maximum(-q, 0), 14)
    out = {"RSI": (ta.RSI(C, 14), 100 * u / (u + v)), "WILLR": (ta.WILLR(H, L, C, 14), -100 * (hh - C) / (hh - ll)), "CCI": (ta.CCI(H, L, C, 14), (tp - m) / (.015 * md)), "MACD": (ta.MACD(C, 12, 26, 9)[0], ema(C, 12) - ema(C, 26)),
           "DI+": (ta.PLUS_DI(H, L, C, 14), 100 * w14(pdm) / w14(tr)), "DI-": (ta.MINUS_DI(H, L, C, 14), 100 * w14(mdm) / w14(tr)), "HMA": (ta.HMA(C, 20), wma(2 * wma(C, 10) - wma(C, 20), 4)), "BB": (ta.BBANDS(C, 20, 2., 2., 0)[0], roll(np.mean, C, 20) + 2 * sd),
           "STOCH": (ta.STOCH(H, L, C, 5, 3, 0, 3, 0)[0], roll(np.mean, fk, 3)), "CMF": (ta.CMF(H, L, C, V, 20), s20(mf) / s20(V)), "ULTOSC": (ta.ULTOSC(H, L, C, 7, 14, 28), 100 * (4 * av(7) + 2 * av(14) + av(28)) / 7), "AROON": (ta.AROONOSC(H, L, 14), (a2 - a1) * 100 / 14), "MFI": (ta.MFI(H, L, C, V, 14), 100 * pos / (pos + neg)),
           "RMA": (ta.RMA(C, 13), smooth(C, 1 / 13, C[:13].mean(), 12)), "SLOPE": (ta.LINEARREG_SLOPE(C, 14), roll(lambda x: np.polyfit(np.arange(14), x, 1)[0], C, 14)), "AO": (ta.AO(H, L), roll(np.mean, (H + L) / 2, 5) - roll(np.mean, (H + L) / 2, 34))}
    A = ta.ATR(H, L, C, 10); hl = (H + L) / 2; s = 1; fu = fl = np.nan; tr_ = np.zeros(n)
    for i in R:
        if A[i] != A[i]: continue
        bu, bl = hl[i] + 3 * A[i], hl[i] - 3 * A[i]; fu = bu if fu != fu or bu < fu or C[i - 1] > fu else fu; fl = bl if fl != fl or bl > fl or C[i - 1] < fl else fl
        s = -1 if s > 0 and C[i] < fl else 1 if s < 0 and C[i] > fu else s; tr_[i] = s
    out["SUPERTREND"] = (sg(np.nan_to_num(ta.SUPERTREND(H, L, C, 10, 3.)[1])), tr_); return out


def selftest():
    X = fake(np.random.default_rng(5)); full = signals(*X); print("กติกา", len(full))
    for cut in (1500, 3777, 5990):
        part = signals(*(x[:cut] for x in X)); bad = {k: int((part[k] != full[k][:cut]).sum()) for k in full if (part[k] != full[k][:cut]).any()}; print("ตัดท้ายที่", cut, "สัญญาณเปลี่ยน:", bad or "ไม่มี"); assert not bad
    for k, (a, b) in own_formulas(*X[:5]).items():
        z = slice(800, None); e = np.nanmax(np.abs(a[z] - b[z])) / np.nanstd(b[z]); print(f"{k} ต่างมากสุด {e:.1e} ของ SD"); assert np.isfinite(a[z]).all() and (np.mean(a[z] != b[z]) < .002 if k == "SUPERTREND" else e < 1e-6), k
    Y = [x.copy() for x in X]; O, H, L, C = X[:4]; Y[0], Y[1], Y[2], Y[3] = 3000 - O, 3000 - L, 3000 - H, 3000 - C; m = signals(*Y); low = []
    for k in full:   # กลับหัวราคา: ทิศต้องกลับ ยกเว้นสูตรที่ใช้อัตราส่วนราคาหรือรูปแท่งฝั่งเดียว
        i = (full[k] != 0) | (m[k] != 0); r = np.mean(full[k][i] == -m[k][i]) if i.any() else np.nan
        if not k.startswith("C ") and not r > .9: low.append((k, round(float(r), 3)))
    print("กลับหัวแล้วทิศไม่กลับเกิน 90%:", low or "ไม่มี"); print("ไม่มีสัญญาณเลย:", [k for k in full if not full[k].any()] or "ไม่มี"); print("SELFTEST PASS")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]: selftest()
    else: raise SystemExit(__doc__)
