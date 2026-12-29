"""r29 สัญญาณของแถวที่ตัดสินใจทุกกี่นาทีหรือใช้ตลาดอื่น · signals(t, P, V, ตลาดอื่น) → {(แถว, แบบ, เข้า, ชื่อ, ออก): (นาทีตัดสินใจ, ทิศตามสมมติฐาน ±1, นาทีที่ต้องออก)}
ทิศของแถว learn = ทิศดิบ ตัวรันกลับด้านตามปีก่อนหน้า · ใช้เฉพาะแท่งที่ปิดก่อนนาทีตัดสินใจ · ไม่เข้าช่วง 16:50–18:00 นิวยอร์ก
ตลาดอื่น = {ชื่อ: (นาทีที่รู้ราคา, log ราคา)} ชื่อ spx wti brent eurusd usdjpy silver · cot = [(วันที่ใช้ได้, สัดส่วนถือสุทธิ)]
lead = (นาที, ผลรวมเครื่องหมาย, ความแปรปรวนร่วม, psi) burst = (นาที, ทิศสวน) จาก tick_table.py
ไม่อยู่ในไฟล์นี้: 54 (ridge) · 235 236 (sig_in1.py) · usage: sig_bars.py --selftest"""
import datetime as D, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..", "Scripts")]
import clock as C, defs as F, sig_clock as S
import r11_cells as M
from n1_alone import zmax
DAY, NY = 1440, F.NY
ROWS = (318, 319, 317, 285, 307, 308, 328, 289, 273, 259, 47, 59, 86, 174, 202, 84, 57, 77, 90, 181, 213, 220, 281, 282, 189, 172, 208, 297, 299, 313, 323, 324, 326)


class Cap:
    """นาที 16:50 นิวยอร์กถัดไป และเวลาท้องถิ่น แบบทั้งชุด (ตรงกับ clock.leave ทีละตัว)"""
    def __init__(self, t):
        days = [C.E0 + D.timedelta(k) for k in range(int(t[0] // DAY) - 2, int(t[-1] // DAY) + 4)]; self.end = np.array([C.server(NY, d, "16:50") for d in days]); self.mid = np.array([C.server(NY, d, "00:00") for d in days])
    def next(self, q): return self.end[np.searchsorted(self.end, q, "right")]
    def ny(self, q): i = np.searchsorted(self.mid, q, "right") - 1; return q - self.end[i] + 1010                 # นาทีของวันในนิวยอร์ก นับจาก 16:50 ของวันนั้น จึงถูกตอนเปิดตลาดวันอาทิตย์ที่เปลี่ยนเวลา
    def open(self, q): h = self.ny(q); return (h < 1010) | (h >= 1080)


class Other:
    """ราคาที่รู้แล้วของตลาดอื่น"""
    def __init__(self, known, p): self.k, self.p = known, p
    def at(self, q, old): i = np.searchsorted(self.k, q, "right") - 1; j = np.maximum(i, 0); return np.where((i >= 0) & (q - self.k[j] <= old), self.p[j], np.nan)
    def ret(self, q, n, old=6): return self.at(q, old) - self.at(q - n, old)


def grid(t, m):
    q = np.unique((t // m + 1) * m); return q[q - t[np.searchsorted(t, q) - 1] - 1 <= 5]


def rolling(d, back, least, fn, *x):
    """ค่าต่อวันจากแถวใน back วันก่อนหน้า ไม่รวมวันนี้ → ต่อแถว"""
    u, f = np.unique(d, return_index=True); f = np.r_[f, len(d)]; o = np.full(len(d), np.nan)
    for k in range(back, len(u)):
        h = [y[f[k - back]:f[k]] for y in x]; ok = np.isfinite(h).all(0)
        if ok.sum() >= least: o[f[k]:f[k + 1]] = fn(*(y[ok] for y in h))
    return o


def corr(a, b): a, b = a - a.mean(), b - b.mean(); s = np.sqrt((a * a).sum() * (b * b).sum()); return (a * b).sum() / s if s > 0 else np.nan


def hard(x, d, top, need=60):
    """ทิศของค่าที่แรงสุด top เทียบกับ need วันก่อนหน้าที่มีค่า · ค่าที่คิดไม่ได้ (nan) ไม่นับและไม่เข้า · ยังไม่ครบ need วัน = ไม่เข้า"""
    o = np.zeros(len(x)); i = np.flatnonzero(np.isfinite(x))
    if not len(i): return o
    y = np.asarray(x, float)[i]; a = np.abs(y); u, f = np.unique(d[i], return_index=True); f = np.r_[f, len(i)]
    for k in range(need, len(u)): z = slice(f[k], f[k + 1]); o[i[z]] = np.where(a[z] >= np.quantile(a[f[k - need]:f[k]], 1 - top), np.sign(y[z]), 0)
    return o


def signals(t, P, V, other=None, rows=ROWS):
    other = other or {}; O = {n: Other(*x) for n, x in other.items() if n not in ("cot", "cot1", "early", "paxg", "lead", "burst", "wide")}; cap = Cap(t); g = S.Gold(t, P); w = S.Days(g); p = np.log(P[3]); r = np.r_[0., np.diff(p)]; s2 = np.cumsum(np.r_[0., r * r]); out = {}
    X5 = np.vstack([P, V]); q5, q15, q60 = (grid(t, m) for m in (5, 15, 60)); idx = lambda q: np.searchsorted(t, q) - 1; day = lambda q: (q - 1) // DAY
    rv = lambda k, n: np.where(k > n, np.sqrt(np.maximum(s2[k + 1] - s2[np.maximum(k + 1 - n, 0)], 0) / n), np.nan)

    def rank(x, h, hours, back=250):
        """อันดับเทียบ back วันก่อนหน้าที่ชั่วโมงเดียวกัน −1 ถึง 1"""
        z = np.full(len(x), np.nan)
        for o in hours: i = np.flatnonzero(h == o); W = np.lib.stride_tricks.sliding_window_view(x[i], back + 1) if len(i) > back else np.empty((0, back + 1)); last = W[:, -1:]; n = np.isfinite(W[:, :-1]).sum(1); z[i[back:]] = np.where((n >= 200) & np.isfinite(last[:, 0]), ((W[:, :-1] < last).sum(1) - (W[:, :-1] > last).sum(1)) / np.maximum(n, 1), np.nan)
        return z

    def put(row, var, dec, side, enter=None, leave=None):
        d = next(x for x in F.A if x["rows"][0] == row and var in x["var"]); side = np.nan_to_num(side) * (-1 if d["side"] == "fade" else 1); hours = cap.open(dec)
        for x in d["leave"]:
            z = (leave[x[1]] if isinstance(leave, dict) else leave) if x[0] == "rule" else dec + x[1] if x[0] == "hold" else cap.next(dec); ok = (side != 0) & hours & (z <= cap.next(dec)); out[(row, var, enter or d["enter"][0][1], d["sig"][:12], x)] = (dec[ok], side[ok].astype(int), z[ok])

    if {318, 319, 317} & set(rows):
        d = day(q5)
        for n in (15, 60):
            Z, dist, _ = M.states(t, X5, q5, n); far = dist >= M.edge(dist, d, [.5])[:, 0]; f = lambda x: np.where(far, x, np.nan); seq = f(Z["F ลำดับ"][0]); a, b = M.edge(seq, d, [.2, .8]).T
            put(317, f"{n} เร่งท้าย", q5, np.where(seq >= b, Z["F ลำดับ"][1], 0))
            for name, key in (("tick", "A tick"), ("ผันผวน", "B ผันผวน")):
                x = f(Z[key][0]); lo, hi = M.edge(x, d, [.2, .8]).T; way = Z[key][1]; put(317, f"{n} {name}", q5, np.where(x <= lo, way, 0)); put(318, f"{n} {name}", q5, np.where((x <= lo) & (seq >= b), way, 0)); put(319, f"{n} {name}", q5, np.where((x >= hi) & (seq <= a), way, 0))
    k, d = idx(q15), day(q15); vol = rv(k, DAY); n60 = g.ret(q15 - 60, q15) / (vol * 60 ** .5)
    if 328 in rows:
        name = next(x for x in F.A if x["rows"][0] == 328)["var"]; lr = np.log(rv(k, 15) / rv(k, 60)); put(328, name[0], q15, hard(lr - rolling(d, 60, 500, np.mean, lr), d, .05)); put(328, name[1], q15, hard(np.sin(2 * np.pi * P[3][k] / 10), d, .05))
        slot = (q15 // DAY + 3) % 7 * 24 + q15 // 60 % 24; yr = (q15 // DAY).astype("datetime64[D]").astype("datetime64[Y]").astype(int); base = next(x for x in F.A if x["rows"][0] == 328)
        for x in base["leave"]:                                                                                     # ตารางวัน × ชั่วโมงเรียนจากผลที่จบก่อนสิ้นปีก่อนหน้า แยกตามเวลาถือ
            y = g.ret(q15, q15 + x[1]); s = np.zeros(len(q15))
            for Y in np.unique(yr)[1:]:
                tr = (yr >= 42) & (yr < Y) & np.isfinite(y) & (q15 + x[1] <= q15[yr == Y][0]); n = np.bincount(slot[tr], minlength=168); m = np.bincount(slot[tr], y[tr], 168) / np.maximum(n, 1); two = np.flatnonzero((yr == Y) | (yr == Y - 1)); s[yr == Y] = hard(np.where(n >= 100, m, np.nan)[slot[two]], d[two], .05)[yr[two] == Y]      # ตารางเดียวกันตั้งเส้นจาก 60 วันก่อนหน้า
            keep = dict(out); put(328, name[2], q15, s); new = [z for z in out if z not in keep or out[z] is not keep[z]]
            for z in new:
                if z[4] != x: out.pop(z) if z not in keep else out.__setitem__(z, keep[z])
        lag = q15 - np.where((d + 3) % 7 == 0, 3, 1) * DAY; put(328, name[3], q15, hard(g.ret(lag, lag + 15) / vol, d, .05)); a = k - 27600; tr = np.where(a >= 0, p[k] - p[np.maximum(a, 0)], np.nan) / (vol * 27600 ** .5); put(328, name[4], q15, hard(tr * np.log(rv(k, 240) / rv(k, 6900)), d, .05))
    if 289 in rows:
        for v, zone, a, b in (("โตเกียว 09–15", F.TK, 9, 15), ("ลอนดอน 08–12", F.LN, 8, 12), ("นิวยอร์ก 08–16", NY, 8, 16)):
            u = np.unique(q15 // DAY); lo = np.array([C.server(zone, C.E0 + D.timedelta(int(x)), f"{a:02d}:00") for x in u]); i = np.searchsorted(lo, q15, "right") - 1; inn = (i >= 0) & (q15 - lo[np.maximum(i, 0)] < (b - a) * 60) & cap.open(q15); q = q15[inn]; day0 = i[inn]; z = np.clip(n60[inn], -4, 4)
            for x in next(x for x in F.A if x["rows"][0] == 289)["leave"]:
                y = np.clip(g.ret(q, q + x[1]) / (vol[inn] * x[1] ** .5), -5, 5); e = np.nan_to_num(z * y); n = np.isfinite(z * y); A = np.bincount(day0, e, len(u)); B = np.bincount(day0, n, len(u)); slope = np.zeros(len(u)); c = m = 0.; f = .5 ** .2   # ครึ่งชีวิต 5 วัน · ผลของวันก่อนจบแล้วเสมอ (หน้าต่างจบก่อน 17:00 นิวยอร์ก)
                for j in range(len(u)):
                    slope[j] = c / m if m > 0 else np.nan
                    if B[j]: c, m = c * f + A[j], m * f + B[j]
                keep = dict(out); put(289, v, q, hard(slope[day0] * z, day0, .05))
                for l in [l for l in out if l[0] == 289 and l[1] == v and l[4] != x]: out.pop(l) if l not in keep else out.__setitem__(l, keep[l])
    if 273 in rows: put(273, "", q15, np.ones(len(q15)))
    if 259 in rows:
        name = next(x for x in F.A if x["rows"][0] == 259)["var"]; put(259, name[0], q15, np.where(np.isfinite(n60), 1, 0)); put(259, name[1], q15, np.sign(np.round(n60, 12))); J = k[:, None] - np.arange(60); ok = (k > 60) & np.isfinite(n60); R = np.where(ok[:, None], r[np.maximum(J, 0)], np.nan); R = R - R.mean(1, keepdims=True); sd = np.sqrt((R * R).mean(1)); put(259, name[2], q15, hard((R ** 3).mean(1) / np.where(sd > 0, sd, np.nan) ** 3, d, .05))
    k6, d6, hh = idx(q60), day(q60), q60 // 60 % 24; first = np.searchsorted(t, d6 * DAY); H = np.maximum.accumulate(P[1]); u = np.unique(d6)
    if 47 in rows:
        hi, lo = np.empty(len(q60)), np.empty(len(q60))
        for j, (a, b) in enumerate(zip(first, k6)): hi[j], lo[j] = P[1][a:b + 1].max(), P[2][a:b + 1].min()
        x = np.where(hi > lo, (P[3][k6] - lo) / np.where(hi > lo, hi - lo, 1), .5); q = (hh >= 12) & (hh <= 16); put(47, "ปลายกรอบ", q60, np.where(q, (x >= .9 - 1e-12) * 1 - (x <= .1 + 1e-12) * 1, 0)); put(47, "อันดับ แรงสุด 10%", q60[q], hard(rank(x[q], hh[q], range(12, 17)), d6[q], .1))
    if 59 in rows:
        c0 = np.r_[P[3][0], P[3][:-1]]; seen, ev = set(), []
        up, dn = np.floor(c0 / 10) * 10 + 10, np.ceil(c0 / 10) * 10 - 10; L = np.where(P[1] >= up, up, np.where(P[2] <= dn, dn, 0)); day0 = t // DAY
        for j in np.flatnonzero(L):                                                                                 # แตะเลขกลมถัดไปครั้งแรกของวัน · ปิดกลับฝั่งเดิม = สัญญาณ · ทะลุไปหลายระดับในแท่งเดียวนับเฉพาะระดับแรก
            key = (int(day0[j]), float(L[j])); s = 1 if L[j] > c0[j] else -1
            if key not in seen: seen.add(key); ev += [(t[j] + 1, s)] if (P[3][j] < L[j] if s > 0 else P[3][j] > L[j]) else []
        q, s = np.array(ev, int).reshape(-1, 2).T; put(59, "", q, s)
    if 86 in rows:
        b = np.flatnonzero(np.diff(t) > 1.5 * DAY) + 1; gap = np.log(P[0][b]) - p[b - 1]; med = np.array([np.median(np.abs(gap[j - 52:j])) if j >= 52 else np.nan for j in range(len(b))]); put(86, "", t[b] + 5, np.where(np.abs(gap) > med, np.sign(gap), 0))
    if 174 in rows: q = (hh >= 2) & (hh <= 5); x = p[k6] - np.log(P[0][first]); put(174, "", q60[q], hard(x[q], d6[q], .1))
    if 57 in rows:
        q = (hh >= 6) & (hh <= 21); qq, dd, kk, h = q60[q], d6[q], k6[q], hh[q]; J = np.maximum(kk[:, None] - np.arange(59, -1, -1), 0); c = np.arange(60) - 29.5; Xs = [g.ret(qq - n, qq) for n in (5, 15, 60, 240)] + [np.where(np.isfinite(g.ret(qq - 60, qq)), (p[J] * c).sum(1), np.nan)]; score = np.zeros(len(qq))
        for x in Xs: score += rank(x, h, range(6, 22))
        s = hard(score, dd, .1); v20 = rv(kk, 27600); med = rolling(dd, 250, 1000, np.median, v20); name = next(x for x in F.A if x["rows"][0] == 57)["var"]; put(57, name[0], qq, np.where(v20 < med, s, 0)); put(57, name[1], qq, np.where(v20 > med, s, 0)); far = np.where(kk > 27600, np.abs(p[kk] - p[np.maximum(kk - 27600, 0)]) / (v20 * 27600 ** .5), np.nan); med = rolling(dd, 250, 1000, np.median, far); put(57, name[2], qq, np.where(far < med, s, 0)); put(57, name[3], qq, np.where(far > med, s, 0))
    if 202 in rows:
        for v, n in (("เงิน", "silver"), ("EURUSD", "eurusd")):
            if n not in O: continue
            a, b = g.ret(q15 - 15, q15), O[n].ret(q15, 15); beta = rolling(d, 20, 500, lambda x, y: (x * y).sum() / (y * y).sum(), a, b); e = g.ret(q15 - 240, q15) - beta * O[n].ret(q15, 240); sd = rolling(d, 20, 300, np.std, e); put(202, v, q15, np.where(np.abs(e) > 2 * sd, np.sign(e), 0))
    dec = np.array([x[0] for x in C.schedule(F.OV, [])]); dec = dec[(dec > t[0]) & (dec <= t[-1] + 1)]
    if 84 in rows and "silver" in O: a = O["silver"]; m = w.k(dec); ok = m >= 20; now = a.at(w.q[np.maximum(m, 0)], 300); put(84, "", dec, np.where(ok, np.sign(now - a.at(w.q[np.maximum(m - 20, 0)], 300)), 0))
    if 90 in rows:
        for v in ("EURUSD", "USDJPY"):
            if v.lower() not in O: continue
            f = O[v.lower()].at(w.q, 300); rg, rf = np.r_[np.nan, np.diff(w.c)], np.r_[np.nan, np.diff(f)]; m = w.k(dec); s = np.zeros(len(dec))
            for j, i in enumerate(m):
                if i >= 251: a, b = rg[i - 249:i + 1], rf[i - 249:i + 1]; ok = np.isfinite(a) & np.isfinite(b); s[j] = np.sign(f[i] - f[i - 20]) * np.sign(corr(a[ok], b[ok])) if ok.sum() > 200 else 0
            put(90, v, dec, s)
    if 77 in rows and "cot" in other:
        use, x = other["cot"]; j = np.searchsorted(use, dec, "right") - 1; lev, ch = np.zeros(len(dec)), np.zeros(len(dec))
        for i, a in enumerate(j):
            if a >= 51: h = x[a - 51:a + 1]; lev[i], ch[i] = np.sign((h < x[a]).sum() - (h > x[a]).sum()), np.sign(x[a] - x[a - 4])
        put(77, "ระดับ", dec, lev); put(77, "การเปลี่ยน", dec, ch)
    if 308 in rows and "cot1" in other:                                                                          # นาที 15:31 วันศุกร์ของรายงาน, เปลี่ยนจากฉบับก่อน, ใช้ได้ (ไม่มีวันหยุดราชการ ไม่ล่าช้า ไม่มีฉบับแก้) · เทียบขนาดกับ 52 ฉบับก่อน
        q, x, use = other["cot1"]; top = np.array([k >= 52 and abs(x[k]) >= np.quantile(np.abs(x[k - 52:k]), .8) for k in range(len(x))], bool); put(308, "ทุกสัปดาห์", q, np.sign(x) * use); put(308, "แรงสุด 20%", q, np.sign(x) * use * top)
    if 285 in rows and "early" in other: put(285, "", other["early"][0], other["early"][1])
    if 307 in rows and "paxg" in other:                                                                          # แรงซื้อลบขาย 60 นาที ÷ ปริมาณเฉลี่ยต่อ 60 นาทีของ 60 วันก่อน · เวลาตลาดทองเปิดเท่านั้น
        m, a, b = other["paxg"]; sa, sb = np.r_[0., np.cumsum(a)], np.r_[0., np.cumsum(b)]; q = q15[(q15 >= m[0] + 61 * DAY) & (q15 <= m[-1] + DAY)]; at = lambda s, x: s[np.searchsorted(m, x, "right")]; mean = (at(sb, q - 60) - at(sb, q - 60 - 60 * DAY)) / (60 * 24); x = np.where(mean > 0, (at(sa, q) - at(sa, q - 60)) / np.maximum(mean, 1e-12), 0.); x[at(sb, q) == at(sb, q - 60)] = np.nan; put(307, "", q, hard(x, day(q), .2))
    if 181 in rows:
        for v, n in (("SPX", "spx"), ("WTI", "wti"), ("Brent", "brent")):
            if n not in O: continue
            for m in (15, 60): a = O[n].ret(q15, m); c = rolling(d, 60, 500, corr, g.ret(q15 - m, q15), a); put(181, f"{v} {m}", q15, np.where(np.isfinite(c), hard(a, d, .05) * np.sign(np.nan_to_num(c)), 0))
    if {213, 220} & set(rows) and "spx" in O:
        h = cap.ny(q5); i = (h >= 585) & (h <= 945); q = q5[i]; s = hard(O["spx"].ret(q, 15), day(q), .01); put(213, "หุ้นลง ซื้อทอง", q, np.where(s < 0, s, 0)); put(213, "หุ้นขึ้น ขายทอง", q, np.where(s > 0, s, 0)); put(220, "", q, np.where(s != 0, np.sign(np.nan_to_num(g.ret(q - 15, q))), 0))
    if "lead" in other:
        q, s, c, psi = other["lead"]; put(281, "", q, hard(s.astype(float), day(q), .05)); put(282, "", q, hard(c, day(q), .05)); put(282, "psi", q, hard(psi, day(q), .05))
    if 189 in rows and "burst" in other and "eurusd" in O:                                                          # ขนาดที่ดอลลาร์ขยับ 5 นาทีที่จบแล้ว เทียบปกติ ค่าที่มากกว่าของสองคู่ (n1_alone.zmax)
        q, s = other["burst"]; z = zmax({f"{n}_{x}": y for n in ("EURUSD", "USDJPY") for x, y in (("t", O[n.lower()].k - 1), ("p", O[n.lower()].p))}, q); name = next(x for x in F.A if x["rows"][0] == 189)["var"]; put(189, name[0], q, np.where(z < .5, -s, 0)); put(189, name[1], q, np.where(z >= .5, -s, 0))       # put กลับด้านให้แถว fade จึงส่งทิศที่ทองวิ่งเข้าไป
    if 172 in rows: put(172, "", q60, hard(g.ret(q60 - 240, q60), d6, .1))
    if 208 in rows and "wide" in other: put(208, "", *other["wide"])
    if 297 in rows and "usdjpy" in O:
        for n in (5, 15):
            a, b = g.ret(q15 - n, q15), O["usdjpy"].ret(q15, n); e = rolling(d, 20, 500, lambda x, y: (x * y).sum() / (y * y).sum(), a, b) * b - a
            for top in (5, 1): put(297, f"{n} นาที แรงสุด {top}%", q15, hard(e, d, top / 100))
    if 299 in rows:                                                                                                 # s2[j] = ผลรวมกำลังสองของแท่งก่อน j
        base = rv(k, 27600)
        for n in (15, 60):
            put(299, f"นาฬิกา {n}", q15, hard(g.ret(q15 - n, q15) / base, d, .05), leave=np.minimum(q15 + n, cap.next(q15))); need = np.nan_to_num(n * base ** 2, nan=np.inf); j = np.searchsorted(s2, s2[k + 1] - need, "right") - 1; run = np.where(j >= 1, p[k] - p[np.maximum(j, 1) - 1], np.nan) / base
            m = np.searchsorted(s2, s2[k + 1] + need); end = np.where(m <= len(t), t[np.minimum(m, len(t)) - 1] + 1, 10 ** 12); put(299, f"ความแกว่ง {n}", q15, hard(run, d, .05), leave=np.minimum(end, cap.next(q15)))
    if 313 in rows:
        s = hard(n60, d, .05)
        for m in (15, 30, 60):
            x = g.ret(q15, q15 + m) / (vol * m ** .5); x = np.where(q15 + m <= t[-1] + 1, x, np.nan); go = np.where(np.abs(np.nan_to_num(x)) >= .5, np.sign(np.nan_to_num(x)), 0)
            for name, way in (("ไปต่อ", s), ("ย้อน", -s)): put(313, f"{name} รอ {m}", q15 + m, np.where(go == way, go, 0), leave={"เท่าเวลาที่รอ": q15 + 2 * m, "สี่เท่าเวลาที่รอ": q15 + 5 * m})
    if 323 in rows:
        for n, c in ((15, 15), (60, 12), (240, 12)): h = n // c; J = np.maximum(k, n)[:, None] - np.arange(n - h, -1, -h); B = p[J] - p[J - h]; b2 = B * B; m = b2.mean(1, keepdims=True); e = b2 - m; before = np.cumsum(e, 1); put(323, str(n), q15, hard(np.where((k > n) & (t[k] - t[np.maximum(k - n, 0)] <= 1.2 * n) & (m[:, 0] > 0), (B * (before[:, -1:] - 2 * before + e)).sum(1) / (np.maximum(m[:, 0], 1e-30) ** 1.5 * c), np.nan), d, .05))
    if 324 in rows: put(324, "", q15, hard(g.ret(q15 - 15, q15) * g.ret(q15 - 30, q15 - 15) * g.ret(q15 - 45, q15 - 30) / vol ** 3, d, .05))
    if 326 in rows:
        i = np.searchsorted(cap.end, q15, "right"); i -= i[0]; z = np.clip(n60, -4, 4)                               # วันซื้อขาย = 16:50 ถึง 16:50 นิวยอร์ก
        for x in (15, 60):
            y = np.where(cap.open(q15) & (q15 + x <= cap.next(q15)), np.clip(g.ret(q15, q15 + x) / (vol * x ** .5), -5, 5), np.nan); n = np.isfinite(z * y); A = np.bincount(i, np.where(n, z * y, 0)); N = np.bincount(i, n)
            for life in (2, 10, 60):
                f, c, m, slope = .5 ** (1 / life), 0., 0., np.full(len(A), np.nan)
                for j in range(len(A)):
                    if m > 0: slope[j] = c / m
                    if N[j]: c, m = c * f + A[j], m * f + N[j]
                keep = dict(out); v = f"ครึ่งชีวิต {life} วัน"; put(326, v, q15, hard(slope[i] * z, d, .05))
                for l in [l for l in out if l[:2] == (326, v) and l[4] != ("hold", x)]: out.pop(l) if l not in keep else out.__setitem__(l, keep[l])
    return {z: v for z, v in out.items() if z[0] in rows}


from market import bridge


def cents(P):
    """ราคาจำลองต้องเป็นเซนต์เหมือนทองจริง: นาทีที่ราคาเท่ากันติดกันมีจริง สูตรที่ไม่รองรับต้องล้มตั้งแต่ราคาจำลอง"""
    return np.round(P, 2)


def fake(seed=4, first=15300, n=900):
    g = np.random.default_rng(seed); t = np.arange(first * DAY, (first + n) * DAY); wd = (t // DAY + 3) % 7; t = t[(wd < 5) & (t % DAY >= 60) & (g.random(len(t)) > .01)]; e = g.normal(0, 1, len(t)); z = np.repeat(np.exp(g.normal(0, .5, len(t) // 97 + 1)), 97)[:len(t)]; c = np.log(1500) + np.cumsum(2e-4 * z * e); o = np.r_[c[0], c[:-1]] + g.normal(0, 2e-5, len(t)); o[np.r_[False, np.diff(t) > DAY]] += g.normal(0, .003, int((np.diff(t) > DAY).sum())); u = 5e-5 * g.exponential(1, (2, len(t)))
    P = cents(np.exp(np.stack([o, *bridge(o, c, 2e-4 * z, seed), c]))); V = np.round(40 * z * np.exp(g.normal(0, .4, len(t)))) + 1.; mk = lambda b: (t + 1, np.cumsum(2e-4 * z * (b * e + g.normal(0, 1, len(t))))); m5 = lambda x: (x[0][x[0] % 5 == 0], x[1][x[0] % 5 == 0])
    q5 = grid(t, 5); q = np.sort(g.choice(t[2 * DAY:], 900, replace=False)) + 1
    fri = (np.arange(first + 5, first + n) + 3) % 7 == 4; fri = np.arange(first + 5, first + n)[fri]; fri = np.array([C.server(NY, C.E0 + D.timedelta(int(x)), "15:31") for x in fri]); m = np.unique(g.choice(t[len(t) // 3:], 60000)); em = np.sort(g.choice(t[2 * DAY:], 9000, replace=False)); vol = g.exponential(1, len(m))
    return t, P, V, dict(cot1=(fri, g.normal(0, .02, len(fri)), g.random(len(fri)) < .8), paxg=(m + 1, vol * g.choice([-1, 1], len(m)), vol), early=(em, g.choice([-1, 1], len(em))), lead=(q5, g.integers(-9, 10, len(q5)), g.normal(0, 1, len(q5)), g.normal(0, 1, len(q5))), burst=(q, g.choice([-1, 1], len(q))), wide=(q[::3] + 1, g.choice([-1, 1], len(q[::3]))), silver=mk(.8), eurusd=mk(.4), usdjpy=mk(-.4), spx=m5(mk(-.3)), wti=m5(mk(.2)), brent=m5(mk(.2)), cot=(np.arange(first - 700, first + n, 7) * DAY + 600, np.cumsum(g.normal(0, .02, len(np.arange(first - 700, first + n, 7))))))


SAME = {(285, ""), (307, ""), (308, "ทุกสัปดาห์"), (308, "แรงสุด 20%"), (208, ""), (328, "log(ผันผวน 15/60)"), (77, "ระดับ"), (77, "การเปลี่ยน"), (84, ""), (213, "หุ้นลง ซื้อทอง"), (213, "หุ้นขึ้น ขายทอง"), (273, ""), (281, ""), (282, ""), (282, "psi"), (189, "ดอลลาร์ขยับน้อยกว่า 0.5 ความแกว่ง"), (189, "ดอลลาร์ขยับ 0.5 ความแกว่งขึ้นไป")}      # ทิศไม่ขึ้นกับทิศทอง


def selftest():
    t, P, V, X = fake(); full = signals(t, P, V, X); bad = []; q = np.random.default_rng(1).integers(t[0], t[-1], 4000); c = Cap(t); assert (c.next(q) == [C.leave(F.END, int(x)) for x in q]).all(); hm = [C.local(NY, x) for x in q]; assert all(a == x.hour * 60 + x.minute or x.weekday() == 5 or x.weekday() == 6 and x.hour < 17 for a, x in zip(c.ny(q), hm))
    pool = np.unique(np.concatenate([v[0] for v in full.values() if len(v[0]) < 60000])); pool = pool[pool > t[0] + 560 * DAY]
    for cut in [int(t[0]) + 610 * DAY + 777] + np.random.default_rng(3).choice(pool, 6, replace=False).tolist():            # หกจุดตัดพอดีนาทีตัดสินใจ: สัญญาณของนาทีนั้นต้องเหมือนเดิม
        k = t < cut; part = signals(t[k], P[:, k], V[k], {n: tuple(x[a[0] <= cut] for x in a) for n, a in X.items()})
        for n in full:
            a, b = ({int(x): (int(s), int(z) if n[0] != 299 else 0) for x, s, z in zip(*y) if x <= cut} for y in (full[n], part[n]))      # 299 ออกเมื่อความแกว่งครบ จึงรู้เวลาออกทีหลัง
            if a != b: bad.append((cut, n[:2], n[4], len(a), len(set(a.items()) ^ set(b.items()))))
    assert not bad, bad[:8]; Q = P.copy(); Q[[0, 1, 2, 3]] = 1500 ** 2 / P[[0, 2, 1, 3]]; m = signals(t, Q, V, X)
    for n in full:
        a, b = full[n], m[n]; assert (a[2] > a[0]).all() and (np.diff(a[0]) > 0).all() and c.open(a[0]).all() and (a[2] <= c.next(a[0])).all(), n
        if n[0] == 59 or n[1].startswith(("sin", "คำสั่งรอ")): continue
        k = 1 if n[:2] in SAME else -1; x, y = set(zip(a[0].tolist(), a[1].tolist())), set(zip(b[0].tolist(), (k * b[1]).tolist())); assert len(x & y) >= .98 * max(len(x), len(y)) > 0, (n[:2], n[4], len(x), len(y), len(x & y))   # กลับราคาเป็น 1/ราคา: ส่วนที่ใช้ราคาตรง (47) ขยับได้เล็กน้อย
    want = {(d["rows"][0], v, x) for d in F.A if d["rows"][0] in ROWS for v in d["var"] for x in d["leave"]}; got = {(n[0], n[1], n[4]) for n in full}; assert got == want, got ^ want
    print("SELFTEST PASS ช่อง", len(full), "แถว", len({n[0] for n in full})); print("สัญญาณต่อปีบนราคาจำลอง:", " · ".join(f"{n[0]} {n[1][:18]} {n[4][1]}={len(v[0]) / (t[-1] - t[0]) * 525600:.0f}" for n, v in full.items() if n[4][1] in (15, 60, 240, NY)))


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]: selftest()
