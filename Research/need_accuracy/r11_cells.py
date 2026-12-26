#!/usr/bin/env python3
"""r11_cells — แผน r11 ร่าง 4: ราคาวิ่งมาแล้วในสภาพสุดขั้ว ผลหลังจากนั้นไปต่อหรือกลับ · ไม่มีการเรียน
usage: r11_cells.py --selftest | blind <M1>     ไม่มีคำสั่งเปิดทิศจริงในไฟล์นี้ (เขียนตอนเปิดใบ)
ตัดสินใจทุก M15 ปิด · หน้าต่าง w = 15 60 240 แท่ง M1 ที่ปิดแล้วและครอบเวลาไม่เกิน 1.2w นาที · เกินนั้น = ข้อมูลไม่ต่อเนื่อง ไม่ตัดสินใจ
v = ความผันผวนต่อนาทีของ 1,440 แท่งก่อนหน้าต่าง · ระยะ = close ท้าย ÷ close ก่อนหน้าต่าง
สภาพ (ขนาด · ทิศ): A tick = log(tick ÷ ปกติของนาทีเดียวกัน) · ทิศของระยะ | B ผันผวน = log(ความผันผวนในหน้าต่าง ÷ v) · ทิศของระยะ | C เรียบ = |ระยะ| ÷ ผลรวม |ก้าว| · ทิศของระยะ
                 D ก้าวใหญ่ = ก้าวใหญ่สุด ÷ ผลรวม |ก้าว| · ทิศของก้าวนั้น | E ไส้ = |ไส้ล่าง − ไส้บน| ÷ (v√w) · ทิศบวกเมื่อไส้ล่างยาวกว่า
A และ B นับเฉพาะเมื่อ |ระยะ| ÷ (v√w) เกินค่ากลางของ 60 วันก่อน (ต้องวิ่งมาแล้วจริง)
กลุ่ม: มาก 20% · มาก 2% · น้อย 20% (เฉพาะ A B C) เทียบ 60 วันก่อนหน้า ไม่รวมวันนี้ → 13 กลุ่ม × 3 หน้าต่าง × ถือ 15 และ 60 นาที = 78 ช่อง · ดูทั้งไปต่อ (g บวก) และกลับ (g ลบ)"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Scripts"))
import in1_path as Q, in2_combo as C
WS, HOLDS, DAY, BACK, SPAN, SEED = (15, 60, 240), (15, 60), 1440, 60, 1.2, 20261228
PRED = "ค A tick มาก 20% หน้าต่าง 15 ถือ 15"                                                          # คำทำนายที่ตรึง: กลับ (g ลบ) และขอบบน 95% ทางเดียวต่ำกว่าศูนย์


def usual(t, v, back=20, age=40):
    """tick ปกติ = ค่าเฉลี่ยของนาทีเดียวกัน back ครั้งก่อนหน้า ที่เก่าไม่เกิน age วัน"""
    o = np.full(len(t), np.nan); m = t % DAY; k = np.lexsort((t, m)); x, g, u = v[k], m[k], t[k]; s = np.cumsum(np.r_[0., x]); i = np.arange(len(x)); ok = i - back >= np.searchsorted(g, g); j = i[ok]; q = u[j] - u[j - back] <= age * DAY; j = j[q]
    o[k[j]] = (s[j] - s[j - back]) / back; return o


def states(t, P, dec, w, part=20000):
    """→ {ชื่อ: (ขนาด, ทิศ)}, |ระยะ|/(v√w) · แถวที่ใช้ไม่ได้ = nan · คิดทีละก้อนเพื่อไม่กินหน่วยความจำ"""
    p = np.log(P[:4]); r = np.r_[0., np.diff(p[3])]; s2 = np.cumsum(np.r_[0., r * r]); u = usual(t, P[4]); k = np.searchsorted(t, dec) - 1; out = np.full((len(dec), 9), np.nan); a = k - w + 1
    ok = np.flatnonzero((a >= DAY + 1) & (dec - t[np.maximum(k, 0)] <= Q.SLACK) & (t[np.maximum(k, 0)] - t[np.maximum(a - 1, 0)] <= SPAN * w))
    for i in range(0, len(ok), part):
        q = ok[i:i + part]; J = a[q][:, None] + np.arange(w); R = r[J]; v = np.sqrt((s2[a[q]] - s2[a[q] - DAY]) / DAY); v = np.where(v > 0, v, np.nan); net = R.sum(1); tot = np.abs(R).sum(1); tot = np.where(tot > 0, tot, np.nan); b = R[np.arange(len(q)), np.abs(R).argmax(1)]
        U, T = u[J], P[4][J]; f = np.isfinite(U); tick = np.where(f.mean(1) >= .9, np.log((T * f).sum(1) / np.where(f, U, 0).sum(1).clip(1e-9)), np.nan)
        lo, hi, o, c = p[2][J].min(1), p[1][J].max(1), p[0][J[:, 0]], p[3][J[:, -1]]; wick = (np.minimum(o, c) - lo) - (hi - np.maximum(o, c)); rv = np.sqrt((R * R).mean(1))
        out[q] = np.stack([tick, np.log(np.where(rv > 0, rv, np.nan) / v), np.abs(net) / tot, np.abs(b) / tot, np.abs(wick) / (v * w ** .5), np.abs(net) / (v * w ** .5), np.sign(np.round(net, 12)), np.sign(b), np.sign(np.round(wick, 12))], 1)
    return {n: (out[:, i], out[:, j]) for n, i, j in (("A tick", 0, 6), ("B ผันผวน", 1, 6), ("C เรียบ", 2, 6), ("D ก้าวใหญ่", 3, 7), ("E ไส้", 4, 8))}, out[:, 5]


def edge(x, d, qs):
    """เส้นแบ่งของวันนั้นจากค่าใน BACK วันก่อนหน้า (ไม่รวมวันนี้) → (แถว × qs) · วันก่อนหน้าไม่ครบ BACK = nan"""
    o = np.full((len(x), len(qs)), np.nan); u, f = np.unique(d, return_index=True); f = np.r_[f, len(d)]
    for k in range(BACK, len(u)):
        h = x[f[k - BACK]:f[k]]; h = h[np.isfinite(h)]
        if len(h) >= 500: o[f[k]:f[k + 1]] = np.quantile(h, qs)
    return o


def signals(t, P):
    """→ นาทีตัดสินใจ, {ชื่อ: ทิศต่อแถว (0 = ไม่มีเหตุ)} ไม่ขึ้นกับผลหลังเข้า"""
    dec = Q.bars(t, P, 15)[0]; d = (dec - 1) // DAY; out = {}
    for w in WS:
        S, far = states(t, P, dec, w); far = far >= edge(far, d, [.5])[:, 0]
        for n, (x, s) in S.items():
            x = np.where(far, x, np.nan) if n[0] in "AB" else x; lo, hi, top = edge(x, d, [.2, .8, .98]).T; s = np.nan_to_num(s)
            for g, m in (("มาก 20%", x >= hi), ("มาก 2%", x >= top), ("น้อย 20%", x <= lo)):
                if g[0] == "ม" or n[0] in "ABC": out[f"ค {n} {g} หน้าต่าง {w}"] = np.where(m, s, 0)
    return dec, out


def cells(t, P, G, flip=None, plant=None, got=None):
    """→ ชื่อช่อง, (วัน × ช่อง), จำนวนไม้, ความแกว่ง · flip = เครื่องหมายต่อวันของผลหลังเข้าเท่านั้น · plant = (ชื่อช่อง, g)"""
    dec, sig = G; days = np.unique(t // DAY); names, D, N, S = [], [], [], []
    for hold in HOLDS:
        a, z, r = Q.fills(t, P[0], dec, hold); ok = np.isfinite(r); dd = np.searchsorted(days, a // DAY).clip(0, len(days) - 1); y = r if flip is None else r * flip[dd]; yr = days[dd].astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
        for n, s in sig.items():
            m = f"{n} ถือ {hold}"; want = ok & (s != 0); k = Q.take(a, z, want); sd = np.sqrt((y[k] ** 2).mean()) if k.any() else np.nan; g = s[k] * y[k] + (plant[1] * sd if plant and plant[0] == m else 0)
            if got is not None: got[m] = dict(sig=(a[want], z[want], s[want].astype(int), hold), a=a[k], z=z[k], s=s[k], g=g, yr=yr[k])
            names.append(m); D.append(np.bincount(dd[k], g, len(days))); N.append(int(k.sum())); S.append(sd)
    return names, np.array(D).T, np.array(N), np.array(S)


def judge(t, names, D, N, S, rng):
    g, se, crit, p = Q.judge(D, N, S, rng); need, year = C.live(N, S, (t[-1] - t[0]) / DAY / 365.25 - BACK / 252); i = names.index(PRED)
    return g, se, crit, p, need, year, [Q.verdict(*x) for x in zip(names, g, crit * se, need, p)], g[i] + 1.645 * se[i] < 0


def blind(folder):
    t, P = Q.load(folder); P = C.mid(folder, t, P); G = signals(t, P); rng = np.random.default_rng(SEED); nd = len(np.unique(t // DAY)); names, D, N, S = cells(t, P, G, flip=rng.integers(0, 2, nd) * 2 - 1); assert len(names) == 78 and (N > 0).all(), N
    g, se, crit, p, need, year, V, _ = judge(t, names, D, N, S, rng); mde = (crit + Q.Z80) * se; print(f"[SIM-SEARCH 2012–2020] blind · วัน {nd} · ช่อง {len(names)} · ค่าวิกฤต {crit:.2f} · จับได้ไม่เกินเส้นรอด {(mde <= need).sum()} ช่อง")
    for i, n in enumerate(names): print(f"{n} · {N[i]} ไม้ · แกว่ง {S[i] * 1e4:.1f} bp · เส้นรอด {need[i]:.3f} เส้นกำไรต่อปี {year[i]:.3f} · จับได้ {mde[i]:.3f}")


def world(rng, days=260):
    """ราคาสุ่มไม่มีทิศ: ผันผวนเกาะกลุ่ม หางหนา tick ตามความผันผวน · หยุดเสาร์อาทิตย์ · นาทีหาย 3% และหนึ่งช่วงหายสองชั่วโมงทุก 7 วัน"""
    m = np.arange(60, 1380); day = 15340 + np.arange(days) + 2 * (np.arange(days) // 5); t = (day[:, None] * DAY + m).ravel(); h = np.zeros(days)
    for d in range(1, days): h[d] = .9 * h[d - 1] + .2 * rng.standard_normal()
    s = 2.5e-4 * np.exp(np.repeat(h, len(m)) + .5 * np.sin(np.tile(m, days) / DAY * 2 * np.pi)); q = s[:, None] / 2 * rng.standard_t(4, (len(t), 4)) / 2 ** .5; path = np.cumsum(q.ravel()).reshape(len(t), 4); o = np.r_[0., path[:-1, 3]]; f = np.c_[o, path]
    P = np.vstack([np.round(1500 * np.exp(np.stack([o, f.max(1), f.min(1), path[:, 3]])), 2), rng.poisson(40 * s / 2.5e-4) + 1.]); i = np.arange(len(t)); keep = (rng.random(len(t)) > .03) & ~((i // len(m) % 7 == 3) & (i % len(m) > 600) & (i % len(m) < 720)); return t[keep], P[:, keep]


def selftest():
    rng = np.random.default_rng(7); t, P = world(rng); dec, sig = G = signals(t, P); assert len(sig) == 39
    x = P[4]; u = usual(t, x); pick = rng.choice(np.flatnonzero(np.isfinite(u)), 100)                  # คิดตรงๆ ทีละแถว
    for i in pick: j = np.flatnonzero((t[:i] % DAY == t[i] % DAY))[-20:]; assert t[i] - t[j[0]] <= 40 * DAY and np.isclose(u[i], x[j].mean())
    for w in WS:                                                                                       # หน้าต่างไม่ครอบสุดสัปดาห์หรือช่วงที่หาย และสูตรตรงกับคิดทีละแถว
        S, far = states(t, P, dec, w); ok = np.flatnonzero(np.isfinite(far)); assert len(ok) > 1000
        for i in rng.choice(ok, 60):
            k = np.flatnonzero(t < dec[i])[-w - 1:]; assert t[k[-1]] - t[k[0]] <= SPAN * w; c = np.log(P[3][k]); r = np.diff(c); b = r[np.abs(r).argmax()]; A = {n: (v[i], s[i]) for n, (v, s) in S.items()}
            assert np.isclose(A["C เรียบ"][0], abs(c[-1] - c[0]) / np.abs(r).sum()) and np.isclose(A["D ก้าวใหญ่"][0], abs(b) / np.abs(r).sum()) and A["D ก้าวใหญ่"][1] == np.sign(b) and A["A tick"][1] == np.sign(np.round(c[-1] - c[0], 12))
    big = P.copy(); big[:4] = 1500 ** 2 / P[[0, 2, 1, 3]]; H = signals(t, big)[1]; diff = max((sig[n] != -H[n]).mean() for n in sig); assert diff < .001, diff   # กลับราคาแล้วทุกสัญญาณกลับฝั่ง (ต่างได้เฉพาะค่าที่ชิดเส้น)
    cut = len(t) * 3 // 4; d2, s2 = signals(t[:cut], P[:, :cut]); m = d2 <= t[cut - 1]; assert all((s2[n][m] == sig[n][:len(d2)][m]).all() for n in sig)   # ไม่ใช้อนาคต
    flat = P.copy(); flat[:4, 60000:60400] = flat[3, 60000]; signals(t, flat)
    nd = len(np.unique(t // DAY)); a = cells(t, P, G); b = cells(t, P, G, flip=-np.ones(nd)); assert np.allclose(a[1], -b[1]) and (a[2] == b[2]).all() and np.allclose(a[3], b[3])   # กลับเครื่องหมายเฉพาะผล ไม้และความแกว่งเท่าเดิม
    f = rng.integers(0, 2, nd) * 2 - 1; pl = np.mean([cells(t, P, G, flip=rng.integers(0, 2, nd) * 2 - 1)[1].sum(0) for _ in range(200)], 0) / a[2] / a[3]; assert np.abs(pl).max() < .05, np.abs(pl).max()   # กลับเครื่องหมายแล้วไม่เหลือทิศ
    for s in (.5, -.5):                                                                                # ฝังผลใหญ่ในช่องคำทำนาย ต้องเห็นถูกฝั่ง
        n, D, N, S = cells(t, P, G, flip=f, plant=(PRED, s)); g, se, crit, p, need, year, V, hit = judge(t, n, D, N, S, np.random.default_rng(1)); i = n.index(PRED); assert p[i] <= .05 and V[i][1] == np.sign(s) and V[i][0].startswith("ผ่าน") and hit == (s < 0), (g[i], p[i], V[i], hit)
    n, D, N, S = cells(t, P, G); M = [bool((judge(t, n, D * (rng.integers(0, 2, nd) * 2 - 1)[:, None], N, S, np.random.default_rng(k))[3] <= .05).any()) for k in range(60)]; print("สัญญาณปลอมบนราคาสุ่ม", sum(M), "จาก 60"); assert sum(M) <= 8
    print("SELFTEST PASS · ช่อง", len(n), "· ไม้ต่ำสุด", N.min())


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]: selftest()
    elif len(a) == 2 and a[0] == "blind": blind(a[1])
    else: raise SystemExit(__doc__)
