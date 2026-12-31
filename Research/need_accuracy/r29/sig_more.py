"""r29 สัญญาณของแถวที่เคยปิดด้วยค่า p โดยไม่ได้วัดกำไร (28 ธ.ค. 2026) · รูปแบบผลเดียวกับ sig_bars.signals · usage: sig_more.py --selftest
signals(t, P, V, ตลาดอื่น, เท่าของ spread) → {(แถว, แบบ, เข้า, ชื่อ, ออก): (นาทีตัดสินใจ, ทิศตามสมมติฐาน ±1, นาทีที่ต้องออก)} · ใช้เฉพาะแท่งที่ปิดก่อนนาทีตัดสินใจ
เหตุการณ์ (ทะลุหลอก กลับทิศ) ใช้ฟังก์ชันของใบ EV-1 (Scripts/ev1_events.py) บนราคากลาง"""
import datetime as D, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..", "Scripts")]
import clock as C, defs as F, sig_bars as B, sig_clock as S
DAY, NY = 1440, F.NY
ROWS = (35, 36, 45, 48, 50, 58, 60, 61, 62, 63, 70, 72, 74, 75, 78, 81, 82, 83, 331, 332)
MARKET = {"เงิน": "silver", "EURUSD": "eurusd", "USDJPY": "usdjpy", "หุ้น": "spx", "น้ำมัน": "wti"}


def rounds(c, step=10.):
    """ราคาปิดถึงหรือเลยเลขกลมจากอีกฝั่ง ครั้งแรกของวันต่อระดับต่อทิศ → [(แท่ง, ทิศ)] · ถึงพอดี = นับทั้งสองทิศเหมือนกัน (ev1_events.crossings นับถึงพอดีเฉพาะขาขึ้น)"""
    up, dn = np.floor(c / step + 1e-9).astype(int), np.ceil(c / step - 1e-9).astype(int); seen, out = set(), []
    for i in np.flatnonzero((np.diff(up) > 0) | (np.diff(dn) < 0)) + 1:
        s = 1 if up[i] > up[i - 1] else -1; k = {(x, s) for x in (range(up[i - 1] + 1, up[i] + 1) if s > 0 else range(dn[i], dn[i - 1]))}
        if k - seen: out.append((int(i), s))
        seen |= k
    return out


def events(t, P, V=None, mult=None):
    """เหตุการณ์รายวันของ server → {ชื่อ: [(นาทีตัดสินใจ, ทิศ[, tick เทียบปกติ, spread เทียบปกติ])]}"""
    from ev1_events import dc_events, sweep
    u, f = np.unique(t // DAY, return_index=True); f = np.r_[f, len(t)]; out = {k: [] for k in ("หลอกวันก่อน", "หลอกเอเชีย", "เลขกลม", "กลับทิศ", "กระชาก", "ทะลุ")}; old, R5, V1 = None, [], []
    for a, b in zip(f[:-1], f[1:]):
        tm = t[a:b] % DAY; h, l, c = P[1, a:b], P[2, a:b], P[3, a:b]; g = np.flatnonzero(np.r_[True, np.diff(tm // 5) > 0]); last = np.r_[g[1:], b - a] - 1; H5, L5, C5 = np.maximum.reduceat(h, g), np.minimum.reduceat(l, g), c[last]; good = tm[last] % 5 == 4; am = tm < 480; add = lambda n, i, s, *x: out[n].append((int(t[a + i]) + 1, int(s), *x)); lev = []
        for i, s in rounds(c): add("เลขกลม", i, s)
        if old: lev += [("หลอกวันก่อน", old[0], 1, 0), ("หลอกวันก่อน", old[1], -1, 0)]
        hr = tm // 60; vs, vn = (np.bincount(hr, V[a:b], 24), np.bincount(hr, minlength=24)) if V is not None else (np.zeros(24), np.zeros(24))
        if am.any() and not am.all():
            ah, al, n8 = h[am].max(), l[am].min(), int(am.sum()); f8 = int((tm[g] // 5 < 96).sum()); lev += [("หลอกเอเชีย", ah, 1, f8), ("หลอกเอเชีย", al, -1, f8)]
            if ah > al: [add("กลับทิศ", i, s) for i, s in dc_events(c.tolist(), .5 * (ah - al) - 1e-9) if tm[i] >= 480]
            past = np.sum(V1[-20:], 0) if len(V1) >= 20 else None
            for s, z in ((1, c[n8:] > ah), (-1, c[n8:] < al)):
                k = np.flatnonzero(z)
                if len(k): i = n8 + int(k[0]); j = slice(max(a + i - 14, 0), a + i + 1); base = past[0][hr[i]] / past[1][hr[i]] if past is not None and past[1][hr[i]] >= 120 else np.nan; add("ทะลุ", i, s, float(V[j].mean() / base) if V is not None else np.nan, float(mult[j].mean()) if mult is not None else np.nan)
        for n, L, side, f0 in lev:
            i = sweep(H5, L5, C5, L, side, f0)
            if i is not None and good[i]: add(n, int(last[i]), -side)
        r = np.diff(C5); q = tm[g[1:]] // 60; past = np.sum(R5[-20:], 0) if len(R5) >= 20 else None; seen = set()
        for i in np.flatnonzero((r != 0) & good[1:]) if past is not None else ():
            x = int(q[i])
            if x not in seen and past[1][x] >= 120 and abs(r[i]) >= 4 * past[0][x] / past[1][x]: seen.add(x); add("กระชาก", int(last[i + 1]), np.sign(r[i]))
        R5.append((np.bincount(q, np.abs(r), 24), np.bincount(q, minlength=24))); V1.append((vs, vn)); old = (h.max(), l.min()) if b - a > 300 else old
    return {k: sorted(v) for k, v in out.items()}


def voters(t, P, V, m):
    """→ นาทีที่แท่ง m นาทีปิด, {อินดิเคเตอร์ตามแนวโน้ม: ฝั่งของแต่ละแท่ง} · ตัวละหนึ่งเสียง: คอลัมน์ "พลิก" เป็นสำเนาของสถานะในแท่งที่พลิก จึงไม่นับ"""
    import in1_path as Q, in1_ind as I
    end, *x = Q.bars(t, np.vstack([P, V]), m); return end, {n: np.sign(np.nan_to_num(np.asarray(y, float))) for n, y in I.signals(*x, end).items() if n[0] == "T" and not n.endswith(" พลิก")}


def trend(t, P, V, m):
    """เสียงรวมของอินดิเคเตอร์ตามแนวโน้มทุกตัวบนแท่ง m นาที → [(นาทีที่แท่งปิด, ฝั่งใหม่)] เมื่อเสียงข้างมากกลับฝั่ง"""
    end, v = voters(t, P, V, m); s = np.sign(sum(v.values())); k = np.flatnonzero(s != 0); return [(int(end[b]), int(s[b])) for a, b in zip(k[:-1], k[1:]) if s[a] != s[b]]


def dense(t, P, V):
    """แตะ high (หรือ low) 60 แท่งก่อน + 0.1 × ช่วงแท่งเฉลี่ย → นาทีที่แท่งแตะปิด, ฝั่ง × ความหนาแน่นของ stop · สูตรของ r26_stopmap.side หน่วยที่ 1 ใช้แท่งก่อนแท่งที่แตะเท่านั้น"""
    from r26_stopmap import HALF, MED, SD, W, past, pmax
    out = []
    for sg in (1, -1):
        H, L, C = (P[1], P[2], P[3]) if sg > 0 else (-P[2], -P[1], -P[3]); r = np.abs(np.diff(C, prepend=C[0])); A = np.maximum(past(H - L, 60) / 60, 1e-6); x = pmax(H, 60) + .1 * A; p60, n60 = past(r, 60), past(V, 60); last = -99
        for i in np.flatnonzero(H >= x):
            if i < W + 60 or i - last < 15 or t[i] - t[i - 60] > 75 or p60[i] <= 0 or n60[i] <= 0: continue
            h = np.flatnonzero(H[i - W:i] >= x[i]); u = np.arange(i - W + (h[-1] + 1 if len(h) else 0), i)
            if len(u) < 5: continue
            last = i; z = np.maximum((x[i] - C[u]) / A[u], 1e-9); f = np.exp(-.5 * (np.log(z / MED) / SD) ** 2) / (z * SD * np.sqrt(2 * np.pi)) / A[u]; out.append((int(t[i]) + 1, sg * float((V[u] * 2. ** (-(t[i] - t[u]) / HALF) * f).sum() * p60[i] / n60[i])))
    out.sort(); q, s = np.array([a for a, _ in out], np.int64), np.array([b for _, b in out]); k = np.r_[True, q[1:] != q[:-1]] & np.r_[q[1:] != q[:-1], True]; return q[k], s[k]


def merge(ev):
    """เหตุการณ์นาทีเดียวกันทิศเดียวกันนับครั้งเดียว · สองทิศพร้อมกัน = ไม่เข้า"""
    by = {}
    for q, s, *_ in ev: by.setdefault(q, set()).add(s)
    k = sorted(q for q in by if len(by[q]) == 1); return np.array(k, np.int64), np.array([next(iter(by[q])) for q in k], int)


def split(x, back=100):
    """มากกว่าหรือไม่เกินค่ากลางของ back เหตุการณ์ก่อนหน้า → 1, −1, 0 (ยังไม่ครบ)"""
    o = np.zeros(len(x), int)
    for i in range(back, len(x)):
        h = x[i - back:i]; h = h[np.isfinite(h)]
        if len(h) >= back // 2 and np.isfinite(x[i]): o[i] = 1 if x[i] > np.median(h) else -1
    return o


def signals(t, P, V, other=None, mult=None, rows=ROWS):
    other = other or {}; O = {n: B.Other(*other[n]) for n in MARKET.values() if n in other}; cap = B.Cap(t); g = S.Gold(t, P); w = S.Days(g); p = np.log(P[3]); out = {}; day = lambda q: (q - 1) // DAY; s2 = np.cumsum(np.r_[0., np.diff(p, prepend=p[0]) ** 2])

    def put(row, var, dec, side):
        d = next(x for x in F.A if x["rows"][0] == row and var in x["var"]); side = np.nan_to_num(side) * (-1 if d["side"] == "fade" else 1); hours = cap.open(dec)
        for x in d["leave"]: z = dec + x[1] if x[0] == "hold" else cap.next(dec); ok = (side != 0) & hours & (z <= cap.next(dec)); out[(row, var, d["enter"][0][1], d["sig"][:12], x)] = (dec[ok], side[ok].astype(int), z[ok])

    if {35, 36, 58, 60, 61, 62} & set(rows):
        E = events(t, P, V, mult)
        for row, var, n in ((61, "กรอบวันก่อน", "หลอกวันก่อน"), (61, "กรอบเอเชีย", "หลอกเอเชีย"), (58, "", "เลขกลม"), (60, "", "กลับทิศ"), (62, "", "กระชาก")): put(row, var, *merge(E[n]))
        x = np.array(E["ทะลุ"], float).reshape(-1, 4); q, s = x[:, 0].astype(np.int64), x[:, 1]
        for row, j, a, b in ((35, 2, "tick มาก", "tick น้อย"), (36, 3, "spread กว้าง", "spread แคบ")): k = split(x[:, j]); put(row, a, q, np.where(k > 0, s, 0)); put(row, b, q, np.where(k < 0, s, 0))
    if 331 in rows: [put(331, n, *merge(trend(t, P, V, x))) for n, x in (("H1", 60), ("H4", 240))]
    if 332 in rows: q, s = dense(t, P, V); [put(332, f"หนาแน่น {x}%", q, B.hard(s, day(q), x / 100)) for x in (5, 1)]
    q60 = B.grid(t, 60); hh = q60 // 60 % 24; q = q60[(hh >= 6) & (hh <= 21)]; d, k = day(q), np.searchsorted(t, q) - 1
    if 48 in rows: [put(48, f"{n} นาที", q, B.hard(g.ret(q - n, q), d, .1)) for n in (5, 15, 60, 240)]
    a0 = np.searchsorted(t, d * DAY); order, pos = np.full(len(q), np.nan), np.full(len(q), np.nan)
    if {45, 63} & set(rows):
        for j, (a, b) in enumerate(zip(a0, k)):
            if b - a >= 60: u, v = P[1][a:b + 1], P[2][a:b + 1]; order[j] = (t[a + u.argmax()] - t[a + v.argmin()]) / (t[b] - t[a]); pos[j] = (P[3][b] - v.min()) / (u.max() - v.min()) - .5 if u.max() > v.min() else 0.
    if 63 in rows: put(63, "", q, B.hard(order, d, .1))
    if 45 in rows:                                                                                     # เครื่องหมายของความสัมพันธ์เรียนจากวันซื้อขายที่จบแล้ว W วันล่าสุด
        i = np.unique(np.searchsorted(cap.end, q, "right"), return_inverse=True)[1]; n = i[-1] + 1; vol = np.sqrt(np.maximum(s2[k + 1] - s2[np.maximum(k + 1 - DAY, 0)], 0) / DAY); live = k > DAY
        for name, x in (("การวิ่ง 60 นาที", np.where(live, g.ret(q - 60, q) / (vol * 60 ** .5), np.nan)), ("ตำแหน่งในกรอบ", pos)):
            x = np.clip(x, -4, 4); y = np.where(live, (g.at(np.minimum(cap.next(q), t[-1] + 1), 300) - g.at(q)) / vol, np.nan); m = np.isfinite(x * y); A = np.r_[0., np.cumsum(np.bincount(i, np.where(m, x * y, 0), n))]
            for W in (5, 20, 60, 250): s = np.where(np.arange(n) >= W, A[:-1] - A[np.maximum(np.arange(n) - W, 0)], 0); put(45, f"{name} {W} วัน", q, np.sign(s[i]) * B.hard(x, d, .1))
    if 50 in rows:
        z = q60[hh == 2]; u, f = np.unique(t // DAY, return_index=True); e = np.r_[f[1:], len(t)]; full = e - f > 300; H, L, cl = np.maximum.reduceat(P[1], f)[full], np.minimum.reduceat(P[2], f)[full], p[e[full] - 1]; m = np.searchsorted(u[full], z // DAY) - 1; at = lambda x, n: np.where(m - n >= 0, x[np.maximum(m - n, 0)], np.nan)
        for n in (1, 5, 20): put(50, f"ผลตอบแทน {n} วันก่อน", z, np.sign(at(cl, 0) - at(cl, n)))
        x = (np.exp(at(cl, 0)) - at(L, 0)) / np.maximum(at(H, 0) - at(L, 0), 1e-9); put(50, "จุดปิดในกรอบวันก่อน", z, np.where(x >= .8, 1, np.where(x <= .2, -1, 0)))
    def linked(v, q, d, x, n):
        """ทิศที่ตลาดอื่นชี้ = การขยับ × เครื่องหมายความสัมพันธ์กับทองใน 60 วันก่อน (การขยับ 60 นาที)"""
        a = O[v].ret(q, 60); c = B.rolling(d, 60, 500, B.corr, g.ret(q - 60, q), a); return np.where(np.isfinite(c), B.hard(x, d, n) * np.sign(np.nan_to_num(c)), 0)
    for row, names in ((78, ("EURUSD", "USDJPY")), (81, ("เงิน",))):
        for v in names if row in rows else ():
            if MARKET[v] not in O: continue
            o = O[MARKET[v]]; put(row, f"{v} 60 นาที", q, linked(MARKET[v], q, d, o.ret(q, 60), .1)); put(row, f"{v} ตั้งแต่เปิดวัน", q, linked(MARKET[v], q, d, o.at(q, 6) - o.at(d * DAY + 65, 60), .1))
    q15 = B.grid(t, 15); d15 = day(q15)
    if 82 in rows and "silver" in O:
        for n in (5, 15): a, b = g.ret(q15 - n, q15), O["silver"].ret(q15, n); e = B.rolling(d15, 20, 500, lambda x, y: (x * y).sum() / (y * y).sum(), a, b) * b - a; put(82, f"{n} นาที", q15, B.hard(e, d15, .05))
    if 83 in rows:
        m = q15 % DAY; z = q15[(m >= 135) & (m <= 345)]; dz = day(z)
        for v in ("EURUSD", "USDJPY", "เงิน"):
            for n in (15, 60):
                if MARKET[v] in O: put(83, f"{v} {n} นาที", z, linked(MARKET[v], z, dz, O[MARKET[v]].ret(z, n), .1))
    dec = np.array([x[0] for x in C.schedule(F.OV, [])]); dec = dec[(dec > t[0]) & (dec <= t[-1] + 1)]; m = w.k(dec); close = {"ทอง": w.c, **{v: O[n].at(w.q, 300) for v, n in MARKET.items() if n in O}}
    back = lambda x, n: np.where(m - n >= 0, x[np.maximum(m, 0)] - x[np.maximum(m - n, 0)], np.nan)
    for v, x in close.items():
        if 72 in rows: [put(72, f"{v} {n} วัน", dec, np.sign(back(x, n))) for n in (1, 5)]
        if 70 in rows and v != "เงิน": [put(70, f"{v} {n} วัน", dec, np.sign(back(x, n))) for n in (20, 60, 250)]
        if 74 in rows:
            r = np.r_[np.nan, np.diff(x)]; big = np.zeros(len(r))
            for j in range(251, len(r)): h = np.abs(r[j - 250:j]); big[j] = np.sign(r[j]) if np.isfinite(r[j]) and np.isfinite(h).sum() > 200 and abs(r[j]) >= np.nanquantile(h, .9) else 0
            put(74, v, dec, np.where(m >= 0, big[np.maximum(m, 0)], 0))
    if 75 in rows: put(75, "", dec, turn(dec))
    return {z: v for z, v in out.items() if z[0] in rows}


def turn(dec):
    """คืนที่วันซื้อขายถัดไปเป็นวันทำการสุดท้ายของเดือน หรือวันทำการที่ 1–3 (วันหยุดสหรัฐไม่นับ)"""
    H = S.holidays(); W = [x for x in S.weekdays() + [D.date(2021, 1, 1) + D.timedelta(k) for k in range(8)] if x.weekday() < 5 and x not in H]; good = set(); by = {}
    for x in W: by.setdefault((x.year, x.month), []).append(x)
    for x in by.values(): good |= set(x[:3]) | ({x[-1]} if x[0].year < 2021 else set())
    return np.array([float((C.local(NY, int(q)).date() + D.timedelta(1)) in good) for q in dec])


def selftest():
    t, P, V, X = B.fake(); g = np.random.default_rng(7); mult = np.maximum(1, g.normal(1.1, .2, len(t))); full = signals(t, P, V, X, mult); bad = []; pool = [np.unique(np.concatenate([v[0] for n, v in full.items() if n[0] == r])) for r in (36, 45, 58, 60, 61, 62, 83, 331, 332)]
    for cut in [int(g.choice(x[x > t[0] + 560 * DAY])) for x in pool]:                                              # ตัดพอดีนาทีตัดสินใจ: สัญญาณของนาทีนั้นต้องเหมือนเดิม
        k = t < cut; part = signals(t[k], P[:, k], V[k], {n: tuple(x[a[0] <= cut] for x in a) for n, a in X.items()}, mult[k])
        for n in full:
            a, b = ({int(x): (int(s), int(z)) for x, s, z in zip(*y) if x <= cut} for y in (full[n], part[n]))
            if a != b: bad.append((cut, n[:2], n[4], len(a), len(set(a.items()) ^ set(b.items()))))
    assert not bad, bad[:8]; want = {(d["rows"][0], v, x) for d in F.A if d["rows"][0] in ROWS for v in d["var"] for x in d["leave"]}; got = {(n[0], n[1], n[4]) for n in full}; assert got == want, got ^ want
    K = np.ceil((P[1].max() + P[2].min()) / 10) * 10; M = [signals(t, x, V, X, mult) for x in (1500 ** 2 / P[[0, 2, 1, 3]], K - P[[0, 2, 1, 3]])]     # กลับราคาสองแบบ: ส่วนกลับ (สูตรที่คิดเป็นสัดส่วน) และบวกลบ (สูตรที่คิดเป็นดอลลาร์ · K หารสิบลงตัว เลขกลมจึงยังกลม)
    low = []
    for n in full:
        a = full[n]; assert (np.diff(a[0]) > 0).all() and (a[2] > a[0]).all(), n
        if n[0] in (75, 331) or n[0] in (70, 72, 74) and not n[1].startswith("ทอง"): continue                       # 75 ซื้ออย่างเดียว · 70 72 74 ทิศมาจากตลาดอื่นซึ่งไม่ได้กลับ · 331 ตรวจทีละเสียงข้างล่าง
        x = set(zip(a[0].tolist(), a[1].tolist())); same = [len(x & y) / max(len(x), len(y), 1) for y in (set(zip(m[n][0].tolist(), (-m[n][1]).tolist())) for m in M)]
        if max(same) < .97: low.append((n[:2], n[4], len(x), [round(z, 3) for z in same]))
    for m in (60, 240):                                                                                    # 331 รวมเสียงจากสูตรทั้งสองแบบ จึงไม่มีการกลับราคาแบบเดียวที่ตรงทุกเสียง: ตรวจทีละเสียง ผลรวมของเครื่องหมายกลับทิศตามเสียงเอง
        v, *R = [voters(t, x, V, m)[1] for x in (P, 1500 ** 2 / P[[0, 2, 1, 3]], K - P[[0, 2, 1, 3]])]; assert len(v) > 50 and len({n.rsplit(" ", 1)[0] for n in v}) == len(v), ("อินดิเคเตอร์ได้มากกว่าหนึ่งเสียง", len(v)); curved = []
        for n in v:
            on = v[n] != 0; same = [float(((v[n] == -r[n]) & on).sum() / max(on.sum(), (r[n] != 0).sum(), 1)) for r in R]
            if max(same) < .97: curved.append((n, int(on.sum()), [round(z, 3) for z in same]))
        if curved:                                                                                         # สูตรโค้ง (ยกกำลัง, % สะสมยาว) กลับราคาไม่ตรงโดยนิยาม: ย่อการวิ่งเหลือหนึ่งในร้อย ส่วนโค้งหาย ถ้าโค้ดถูกทิศต้องกลับตรง
            Q = 1500 * (P / 1500) ** .01; a, b = (voters(t, x, V, m)[1] for x in (Q, 1500 ** 2 / Q[[0, 2, 1, 3]]))
            for n, c, old in curved:
                x = float((a[n] == -b[n])[(a[n] != 0) | (b[n] != 0)].mean()); print("331 สูตรโค้ง", m, n, c, old, "→ ย่อส่วน", int((a[n] != 0).sum()), round(x, 3))
                if not x >= .97: low.append((331, m, n, c, old, round(x, 3)))
    assert not low, low                                                                                    # กลับราคา = กลับทิศ ทุกสูตรต้องผ่านอย่างน้อยหนึ่งแบบ
    print("SELFTEST PASS ช่อง", len(full), "แถว", len({n[0] for n in full})); print("สัญญาณต่อปีบนราคาจำลอง:", " · ".join(f"{n[0]} {n[1]}={len(v[0]) / (t[-1] - t[0]) * 525600:.0f}" for n, v in full.items() if n[4] == F.END or n[4][1] == 60))


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]: selftest()
