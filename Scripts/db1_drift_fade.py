"""db1_drift_fade.py — ใบ DB-1: เข้าสวนหลังทองวิ่งแรงทางเดียว (กติกา: Plan/TRELLIS-010_card_DB1_drift_fade.md)
usage: extract <โฟลเดอร์ tick> <cost.csv> <PRICE> <out.npz> <fx.npz>   ตารางเหตุการณ์ ไม่พิมพ์ทิศหรือผล · ปฏิเสธถ้าใบยังไม่ FREEZE
       judge <out.npz> <cost.csv> <PRICE> <โฟลเดอร์ผล>          คำตัดสิน พิมพ์ครั้งเดียวตอนจบ · โฟลเดอร์ผลต้องยังไม่มี
       thin <โฟลเดอร์ tick> <cost.csv> <PRICE> <out.npz> <fx.npz> <pattern.npz> <รอบ 1–5>   ตารางเดียวกันบนข้อมูลที่ขาดและราคาแกว่งแบบปี 2003–2010
       replay <thin.npz> <cost.csv> <PRICE> <โฟลเดอร์ผล> <pick.json>   ไม้และโอกาสของช่องที่ judge เลือกแล้ว สำหรับ step5_sim.py --thin
       --selftest                                            ราคาและไม้สมมติเท่านั้น
cost.csv = hour,spread : spread เต็มของ Exness เป็นดอลลาร์ที่ PRICE รายชั่วโมง server ครบ 0–23"""
import bisect, contextlib, csv, datetime as D, functools, hashlib, io, json, math, os, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "Research", "need_accuracy"), os.path.join(ROOT, "Scripts")]
import db1_noise as Q, db1_shape as S, goal_measure as G, n1_alone as N
from db1_pattern import offset as eet, keep as slots
with contextlib.redirect_stdout(io.StringIO()): from paper_bcp import need_n
d, m = S.d, S.m; CARD = os.path.join(ROOT, "Plan", "TRELLIS-010_card_DB1_drift_fade.md")
YEARS, HOLD, K, CAP, SEED, DELAY = range(2012, 2021), m.HOLD, 3.0, 15.0, 20261226, (5, 15, 30, 60)
A0, B0, EPOCH = D.datetime(2012, 1, 1), D.datetime(2021, 1, 1), D.datetime(1970, 1, 1)
BASE = 9                                                              # E, ชั่วโมง, ฝั่ง, ราคาเข้า, ยอด|T|, ความผันผวน, เวลาปิดตลาด, มีราคาให้เข้า, z ค่าเงิน (ไม่มีค่า = วัดไม่ได้)
PER = 6                                                               # ต่อเวลาถือ: ผลไม่มี stop, เวลาออก, ระยะ stop, ผลมี stop, เวลาออกมี stop, ขาดทุนลอยมากสุด
when = lambda ms: EPOCH + D.timedelta(milliseconds=int(ms))

# ---------- เวลาปิดตลาดที่รู้ล่วงหน้า (17:00 นิวยอร์กทุกวัน · วันหยุดสหรัฐปิด 13:00 · คริสต์มาส ปีใหม่ Good Friday ปิดทั้งวัน) ----------
def nth(y, mo, wd, n): a = D.date(y, mo, 1); return a + D.timedelta(days=(wd - a.weekday()) % 7 + 7 * (n - 1))
def ny_off(u):
    """เวลานิวยอร์กเทียบ UTC · ก่อนปี 2007 เวลาร้อน = อาทิตย์แรกของ เม.ย. ถึงอาทิตย์สุดท้ายของ ต.ค."""
    a, b = (nth(u.year, 3, 6, 2), nth(u.year, 11, 6, 1)) if u.year > 2006 else (nth(u.year, 4, 6, 1), nth(u.year, 11, 6, 1) - D.timedelta(days=7)); return -4 if D.datetime(a.year, a.month, a.day, 7) <= u < D.datetime(b.year, b.month, b.day, 6) else -5
def easter(y):
    a, b, c = y % 19, y // 100, y % 100; e = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30; f = (32 + 2 * (b % 4) + 2 * (c // 4) - e - c % 4) % 7; g = e + f - 7 * ((a + 11 * e + 22 * f) // 451) + 114
    return D.date(y, g // 31, g % 31 + 1)
def early(x):
    y = x.year; j = D.date(y, 7, 4); j += D.timedelta(days={5: -1, 6: 1}.get(j.weekday(), 0)); may = D.date(y, 5, 31); tg = nth(y, 11, 3, 4)
    return x in (nth(y, 1, 0, 3), nth(y, 2, 0, 3), may - D.timedelta(days=may.weekday()), j, nth(y, 9, 0, 1), tg, tg + D.timedelta(days=1), D.date(y, 12, 24))
def shut(x): return x.weekday() > 4 or (x.month, x.day) in ((12, 25), (1, 1)) or x == easter(x.year) - D.timedelta(days=2)
def close_after(ms):
    """เวลา server (ms) ที่ตลาดปิดครั้งถัดไป · ถ้าปิดอยู่ คืนเวลาเดิม"""
    s = when(ms); u = s - D.timedelta(hours=2); u = s - D.timedelta(hours=eet(u)); off = ny_off(u); ny = u + D.timedelta(hours=off); x = (ny + D.timedelta(hours=6)).date()
    c = D.datetime(x.year, x.month, x.day, 13 if early(x) else 17)
    return ms if shut(x) or ny >= c else ms + int((c - ny).total_seconds() * 1000)

def costs(path):
    r = list(csv.DictReader(open(path, encoding="utf-8"))); c = {int(x["hour"]): float(x["spread"]) for x in r}
    if sorted(c) != list(range(24)) or not all(0 < v < 20 for v in c.values()): raise SystemExit("STOP cost.csv ต้องมี 24 ชั่วโมงและค่ามากกว่า 0")
    return np.array([c[h] for h in range(24)])

# ---------- ตารางเหตุการณ์ ----------
def ticks_in(path, W):
    """tick (เวลา, ราคากลาง) เฉพาะในช่วงเวลา W"""
    import pandas as pd
    W = sorted(W); M = []
    for a, b in W:
        if M and a <= M[-1][1]: M[-1][1] = max(M[-1][1], b)
        else: M.append([a, b])
    if not M: return np.empty(0, np.int64), np.empty(0)
    s, e = np.array(M, np.int64).T; T, P = [], []
    for c in pd.read_csv(path, sep="\t", header=None, names=["t", "b", "a"], dtype={"t": np.int64, "b": float, "a": float}, chunksize=4_000_000):
        t = c.t.to_numpy(); i = np.searchsorted(s, t, side="right") - 1; w = (i >= 0) & (t <= e[np.maximum(i, 0)]); T.append(t[w]); P.append((c.b.to_numpy()[w] + c.a.to_numpy()[w]) / 2)
    return np.concatenate(T), np.concatenate(P)

@functools.lru_cache(1)
def donors(npz, rnd):
    """สัปดาห์ (จันทร์) ของปี 2012–2020 → ปีต้นแบบ ตามสัดส่วนวันจันทร์–ศุกร์ของปีนั้น สุ่มแบบเดียวกับ thin_bars.py"""
    Z = np.load(npz); Y = sorted(int(n[1:]) for n in Z.files if n[0] == "d"); M = {y: (Z[f"d{y}"], np.unpackbits(Z[f"b{y}"], axis=1, count=17280).astype(bool)) for y in Y}
    n = np.array([((M[y][0] - 1) % 7 < 5).sum() for y in Y]); w0 = (A0.toordinal() - 1) // 7; W = (B0.toordinal() - 1) // 7 - w0 + 1; e = np.floor(np.cumsum(n / n.sum()) * W + .5).astype(int)
    return M, w0, np.random.default_rng(SEED + rnd).permutation(np.repeat(Y, np.diff(np.r_[0, e])))

def masked(k, thin):
    """ช่อง 5 วินาทีที่ปีต้นแบบมี tick (None = ใช้ครบ)"""
    if thin is None: return np.ones(len(k), bool)
    M, w0, pick = donors(*thin); y = pick[(k // 17280 + EPOCH.toordinal() - 1) // 7 - w0]; o = np.zeros(len(k), bool)
    for a in np.unique(y): w = y == a; o[w] = slots(k[w], *M[a])
    return o

def warp(k, thin):
    """ตัวคูณราคาแกว่งปลอมต่อช่องที่เหลือ ตามปีต้นแบบของสัปดาห์นั้น (None = ไม่ใส่)"""
    e = np.ones(len(k))
    if thin is None or not len(k): return e
    _, w0, pick = donors(*thin); y = pick[(k // 17280 + EPOCH.toordinal() - 1) // 7 - w0]
    for a in np.unique(y): w = y == a; e[w] = Q.donor(np.random.default_rng((SEED, thin[1], int(k[0]), int(a))), int(w.sum()), int(a))
    return e

@functools.lru_cache(1)
def money(fx):
    b = open(fx, "rb").read()
    if not hashlib.sha256(b).hexdigest().startswith(N.SHA): raise SystemExit("STOP fx.npz ไม่ใช่ไฟล์ที่ผ่านด่านนาฬิกา")
    return dict(np.load(io.BytesIO(b)))

def after(path):
    """tick แรกของไฟล์ปีถัดไป (ms, ราคากลาง) สำหรับไม้ที่ค้างตอนสิ้นไฟล์ · ไม่อ่านปี 2021"""
    y = int(path[-8:-4]) + 1; q = f"{path[:-8]}{y}.csv"
    if y == B0.year or not os.path.exists(q) or not os.path.getsize(q): return None
    with open(q) as h: t, b, a = h.readline().split("\t"); return int(t), (float(b) + float(a)) / 2

def year(a):
    path, cost, price, F, thin = (*a, None, None)[:5]; F = money(F) if isinstance(F, str) else F; k, p, _ = d.grid(path); w = masked(k, thin); k = k[w]; bend, slot = warp(k, thin), k; p = p[w] * bend; cut = np.flatnonzero(np.diff(k) > d.GAP) + 1; seg = list(zip(np.split(k, cut), np.split(p, cut))); ev = []; nx = after(path)
    b = k // 60; days = np.unique(b // 288); row = lambda q: np.searchsorted(days, q // 288); P = np.full((len(days), 288), np.nan); TM = np.zeros((len(days), 288)); WARM = np.zeros((len(days), 288), bool); last = np.append(b[1:] != b[:-1], True); P[row(b[last]), b[last] % 288] = p[last]
    for n, (k0, p0) in enumerate(seg):
        if len(k0) < 2 or k0[-1] - k0[0] <= m.V: continue
        g = np.arange(k0[0], k0[-1] + 1); q = np.searchsorted(k0, g, side="right") - 1; x = p0[q]; live = k0[q] == g; r = np.diff(x)
        T = np.concatenate([[0], d.tstat(r)]); vol = np.concatenate([[0], np.sqrt(m.ew(r * r, m.V) / m.ew(np.ones(len(r)), m.V))])
        gb = g // 60; w = np.arange(len(g)) > m.V; ri, ci = row(gb), gb % 288; np.maximum.at(TM, (ri[live], ci[live]), np.abs(T[live])); WARM[ri[w], ci[w]] = True
        back = int(seg[n + 1][0][0]) if n + 1 < len(seg) else nx[0] // 5000 if nx else None
        for j, top in S.enter(T, live):
            i = j + 1; E = int(g[j] + 2) * 5000; sd = -int(np.sign(T[j]))
            if i >= len(x): ev.append((E, sd, math.nan, top, vol[j], None, None, None)); continue
            ev.append((E, sd, x[i], top, vol[j], x[i:i + HOLD[-1] + 1], back, [x[i + z // 5 - 1:i + z // 5 + HOLD[-1]] for z in DELAY]))
    W = [(e[0], e[0] + HOLD[-1] * 5000) for e in ev if e[5] is not None] + [(e[6] * 5000, e[6] * 5000 + 4999) for e in ev if e[5] is not None and e[6] is not None and len(e[5]) <= HOLD[-1]]
    t, v = ticks_in(path, W); w = masked(t // 5000, thin); t, v = t[w], v[w]; v = v * bend[np.searchsorted(slot, t // 5000)]; t, v = (np.append(t, nx[0]), np.append(v, nx[1])) if nx else (t, v); out, lag = [], []; z = np.full(len(ev), math.nan)
    if F is not None and ev: q = np.array([e[0] // 5000 - 1 for e in ev]) // 12; lo, hi = q[0] - 60 * 1440, q[-1] + 60; z = N.zmax({n: F[n][slice(*np.searchsorted(F[n[:-1] + "t"], [lo, hi]))] for c in N.FXS for n in (c + "_t", c + "_p")}, q)          # นาทีที่จบแล้ว ณ เวลาสัญญาณ
    for (E, sd, m0, top, vo, x, back, late), zz in zip(ev, z):
        h0 = when(E - 1).hour; o = [E, h0, sd, m0, top, vo, close_after(E), float(x is not None), float(zz)]; dl = []
        for h in HOLD:
            if x is None: o += [math.nan] * PER; dl += [math.nan] * len(DELAY); continue
            X = E + h * 5000; gap = len(x) <= h; dist = K * vo * math.sqrt(h); half = cost[h0] / 2 * m0 / price
            if gap:
                i = np.searchsorted(t, back * 5000) if back is not None else len(t)
                if i >= len(t): o += [math.nan] * PER; dl += [math.nan] * len(DELAY); continue
                X, end = int(t[i]), v[i]
            else: end = x[h]
            a0, a1 = np.searchsorted(t, E, side="left"), np.searchsorted(t, X, side="right" if gap else "left"); y = sd * (v[a0:a1] - m0); hit = np.flatnonzero(y - half <= -dist)
            if gap: a1 = i + 1
            fin = sd * (end - m0); sx, st = (y[hit[0]], int(t[a0 + hit[0]])) if len(hit) else (fin, X); seen = y[:hit[0] + 1] if len(hit) else y
            o += [fin, X, dist, sx, st, max(0.0, -min(float(seen.min()) if len(seen) else 0.0, sx))]
            dl += [sd * (z[h] - z[0]) / m0 if len(z) > h else math.nan for z in late]
        out.append(o); lag.append(dl)
    return np.array(out, float).reshape(-1, BASE + PER * 3), np.array(lag, float).reshape(-1, 12), days, P, TM, WARM

def extract(folder, cost, price, out, years=YEARS, card=CARD, thin=None, fx=None):
    if not any(l.startswith("**สถานะ:** FREEZE") for l in open(card, encoding="utf-8")): raise SystemExit("STOP ใบยังไม่ FREEZE ห้ามดึงตารางที่มีฝั่ง")
    with ProcessPoolExecutor(3) as ex: Z = list(ex.map(year, [(os.path.join(folder, f"XAUUSD_ticks_eet_{y}.csv"), cost, price, fx, thin) for y in years]))
    o = {n: np.concatenate([z[i] for z in Z]) for i, n in enumerate(("ev", "lag", "days", "P", "TM", "WARM"))}
    if (np.diff(o["ev"][:, 0]) <= 0).any() or (np.diff(o["days"]) <= 0).any(): raise SystemExit("STOP เวลาซ้ำหรือไม่เรียงข้ามไฟล์")
    np.savez_compressed(out, price=price, cost=cost, **o); print(f"เหตุการณ์ {len(o['ev'])} · วัน {len(o['days'])}"); return o

# ---------- ตัดสิน ----------
col = lambda c, k: BASE + PER * c + k
def usable(ev, c, price):
    """เหตุที่เข้าไม่ได้ (ว่าง = เข้าได้) จากข้อมูล ณ เวลาสัญญาณเท่านั้น"""
    usd = K * ev[:, 5] * math.sqrt(HOLD[c]) / np.where(np.isfinite(ev[:, 3]), ev[:, 3], 1) * price
    return ["ไม่มีราคาให้เข้า" if not e[7] else "ใกล้ปิดตลาด" if e[0] + HOLD[c] * 5000 > e[6] else "ทุนไม่พอรับ stop" if u > CAP else "" for e, u in zip(ev, usd)], usd

def one_at_a_time(ev, w, out_col):
    keep = np.zeros(len(ev), bool); free = -1.0
    for i in np.flatnonzero(w):
        if ev[i, 0] >= free: keep[i] = True; free = ev[i, out_col]
    return keep

ALONE = "09–23 ทองวิ่งคนเดียว"
def band(ev): e = ev[:, 1] >= 9; return (("09–23 ทุกครั้ง", e), (ALONE, e & (ev[:, 8] < N.ZC)), ("01–08 ทุกครั้ง", (ev[:, 1] >= 1) & (ev[:, 1] < 9)))

def cells(ev, price, cost):
    out = []
    for name, w in band(ev):
        for c, h in enumerate(HOLD):
            why, _ = usable(ev, c, price); a = w & np.array([x == "" for x in why], bool)
            if not np.isfinite(ev[a, col(c, 0)]).all(): raise SystemExit("STOP มีไม้ที่ไม่มีราคาออก ห้ามตัดทิ้ง")
            k = one_at_a_time(ev, a, col(c, 1)); hx = np.array([when(t).hour for t in ev[k, col(c, 1)]], int)
            out.append(dict(name=name, c=c, w=w, k=k, v=ev[k, col(c, 0)] / ev[k, 3], day=(ev[k, 0] // 86_400_000).astype(int), cost=float((cost[ev[k, 1].astype(int)] / 2 + cost[hx] / 2).mean()) if k.any() else math.nan))
    return out

def simultaneous(C, B=4000, seed=SEED):
    """กำไร/ความแกว่ง และขอบ 95% พร้อมกันทุกช่อง สุ่มทั้งวันชุดเดียวกันทุกช่อง · ช่องที่น้อยกว่า 30 ไม้ = ไม่มีค่า"""
    u = np.unique(np.concatenate([z["day"] for z in C])); M = np.zeros((3, len(C), len(u)))
    for i, z in enumerate(C):
        for q in range(3): np.add.at(M[q, i], np.searchsorted(u, z["day"]), z["v"] ** q)
    ok = np.array([len(z["v"]) >= 30 for z in C]); W = np.random.default_rng(seed).multinomial(len(u), np.full(len(u), 1 / len(u)), size=B).T.astype(float)
    def f(n, s, q):
        with np.errstate(all="ignore"): a = s / n; return a / np.sqrt(q / n - a * a)
    g = f(*M.sum(2)); R = f(*(x @ W for x in M)); se = np.nanstd(R, 1); g[~ok] = se[~ok] = np.nan; crit = float(np.quantile(np.nanmax(np.abs(R - g[:, None])[ok] / se[ok, None], 0), .95)) if ok.any() else math.nan
    return g, g - crit * se, g + crit * se, crit

def layer1(C, price, years, B=4000):
    g, lo, hi, crit = simultaneous(C, B)
    for z, a, b, e in zip(C, g, lo, hi):
        n = len(z["v"]); z.update(g=a, lo=b, hi=e, n=n, sig=float(z["v"].std()) * price if n else math.nan); z["line"] = need_n(z["sig"], max(1, round(n / years * 5)), z["cost"]) if n >= 30 else math.nan
        z["say"] = "ยังบอกไม่ได้" if n < 30 else "ผ่าน" if b > z["line"] else "ปิด" if e < z["line"] and (e - b) / 2 <= z["line"] else "ยังบอกไม่ได้"
    return crit

def choose(C):
    """ช่องที่ผ่านและขอบล่างเหนือเส้นมากที่สุดให้เวลาถือ · รวมทุกช่วงเวลาที่ผ่านที่เวลาถือนั้น · 'ทุกครั้ง' มาก่อน 'ทองวิ่งคนเดียว'"""
    P = [z for z in C if z["say"] == "ผ่าน"]
    if not P: return None
    c = max(P, key=lambda z: z["lo"] - z["line"])["c"]; n = {z["name"] for z in P if z["c"] == c}
    if "09–23 ทุกครั้ง" in n: n.discard(ALONE)
    return c, sorted(n)

def system(ev, c, names, price, cost):
    b = dict(band(ev)); w = np.zeros(len(ev), bool)
    for n in names: w |= b[n]
    why, usd = usable(ev, c, price); hr = ev[:, 1]; day = any(n.startswith("09") for n in names); night = any(n.startswith("01") for n in names); inband = ((hr >= 9) & day) | ((hr >= 1) & (hr < 9) & night)
    why = ["นอกช่วงเวลาของระบบ" if not i else ("ค่าเงินขยับด้วย" if q >= N.ZC else "วัดค่าเงินไม่ได้") if not x else y + (f" (${s:.0f})" if y.startswith("ทุน") else "") for i, x, y, s, q in zip(inband, w, why, usd, ev[:, 8])]
    k = one_at_a_time(ev, np.array([x == "" for x in why], bool), col(c, 4)); tr = []
    for i in np.flatnonzero(k):
        e = ev[i]; q, x = e[col(c, 3)], when(e[col(c, 4)]); co = float(cost[int(e[1])] / 2 + cost[x.hour] / 2)
        tr.append(dict(entry=when(e[0]), exit=x, side=int(e[2]), pnl=q - co, worst=max(e[col(c, 5)] + co, co - q, co), cost=co, stop=e[col(c, 2)], price=e[3], lot=.01))
    return [x or ("" if t else "ถือไม้อยู่") for x, t in zip(why, k)], tr, (day, night)

def chances(o, ev, why, tr, on, hold=0):
    """โอกาสที่ไม่ใช้ T: ช่อง 5 นาทีขยับ ≥ 3 เท่าของค่ากลางชั่วโมงเดียวกัน 20 วันก่อน · เริ่มเมื่อช่องปิด ยาว 30 นาที ไม่ซ้อน · เหตุ = สัญญาณที่ถูกข้ามในช่วง ถ้าไม่มี ใช้สัญญาณล่าสุดก่อนเริ่มที่ถ้าเข้าจะยังถืออยู่ (hold ช่อง) · คืนหมายเหตุ |T| สูงสุดและเหตุฉบับเต็มแยก"""
    days, P, TM, WARM = (o[n] for n in ("days", "P", "TM", "WARM")); n = len(days); f = P.ravel(); mv = np.full(n * 288, np.nan); mv[1:] = np.abs(np.diff(f)); mv[::288] = np.nan; med = np.full((n, 24), np.nan); H = mv.reshape(n, 24, 12)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for i in range(20, n): med[i] = np.nanmedian(H[i - 20:i].transpose(1, 0, 2).reshape(24, -1), 1)
    with np.errstate(invalid="ignore"): hot = np.flatnonzero(mv >= 3 * np.repeat(med.ravel(), 12))
    fill = f.copy(); idx = np.where(np.isfinite(fill), np.arange(len(fill)), 0); np.maximum.accumulate(idx, out=idx); fill = fill[idx]; ent = [t["entry"] for t in tr]; et = ev[:, 0]; out, note, free, tie = [], [], -1, 0
    for q in hot:
        a = int(days[q // 288]) * 86_400_000 + (int(q % 288) + 1) * 300_000; b = a + 1_800_000
        if a < free or b > (B0 - EPOCH).total_seconds() * 1000: continue
        free = b; z = min(q + 6, len(fill) - 1); s = float(np.sign(fill[z] - fill[q])); tie += s == 0; h = when(a).hour; s = int(s) or 1; i, j = bisect.bisect_right(et, a), bisect.bisect_left(et, b); t = float(TM.ravel()[q + 1:z + 1].max(initial=0)); aa, bb = when(a), when(b)
        r = [x for x in why[i:j] if x] or [x for x in why[bisect.bisect_right(et, a - hold * 5000):i] if x][-1:]; near = close_after(a) < b
        y = ("นอกช่วงเวลาของระบบ" if not ((h >= 9 and on[0]) or (1 <= h < 9 and on[1])) else r[0].split(" ($")[0] if r else "ใกล้ปิดตลาด" if near else "รอข้อมูลครบ 25 นาที" if not WARM.ravel()[q + 1:z + 1].any() else "|T| ไม่ถึง 4.0" if t <= m.CUT else "|T| ถึงแล้วแต่ยังไม่มีสัญญาณใหม่")
        out.append((aa, bb, s, y)); note.append(f"|T| สูงสุด {t:.2f}" + (" · " + r[0] if r else ""))
    return out, tie, note

def save(folder, tr=None, op=(), note=(), pick=None, cut=None, report=None):
    """เขียนรายงานก่อน แล้วไฟล์ไม้และโอกาสเมื่อมีช่องที่เลือก (tr ว่าง = ไม่มีช่องที่เลือก)"""
    os.makedirs(folder)
    if report is not None:
        with open(os.path.join(folder, "report.txt"), "w", encoding="utf-8") as h: h.write(report)
    if tr is None: return
    rows = [{**t, "entry": t["entry"].isoformat(), "exit": t["exit"].isoformat()} for t in tr]
    for fn, cols, R in (("trades.csv", G.COLS, rows), ("opps.csv", ("start", "end", "side", "why", "note"), [dict(start=p.isoformat(), end=q.isoformat(), side=s, why=y, note=z) for (p, q, s, y), z in zip(op, note)])):
        with open(os.path.join(folder, fn), "w", encoding="utf-8", newline="") as h: w = csv.DictWriter(h, cols); w.writeheader(); w.writerows(R)
    with open(os.path.join(folder, "pick.json"), "w", encoding="utf-8") as h: json.dump(dict(hold=pick[0], names=pick[1], cut=cut), h, ensure_ascii=False)

def nine_cut(C, pick):
    """ดอลลาร์ต่อไม้ที่ PRICE ที่ต้องหักให้กำไรของช่องที่เลือกลงถึงขอบล่างพร้อมกันเก้าช่อง (เฉลี่ยตามจำนวนไม้)"""
    Z = [z for z in C if z["c"] == pick[0] and z["name"] in pick[1]]; return float(sum((z["g"] - z["lo"]) * z["sig"] * z["n"] for z in Z) / sum(z["n"] for z in Z))

def replay(o, price, cost, folder, pick):
    why, tr, on = system(o["ev"], *pick, price, cost); op, _, note = chances(o, o["ev"], why, tr, on, HOLD[pick[0]]); save(folder, tr, op, note, pick, None); print(f"ไม้ {len(tr)} · โอกาส {len(op)}")

def verdict(tr, op, price, a, b):
    """คำตัดสินสามข้อที่ขั้น 4 และขั้น 5 ใช้ร่วมกัน → (รวม, รายข้อ, ไม้)"""
    tr = G.trades([{**t, "entry": t["entry"].isoformat(), "exit": t["exit"].isoformat()} for t in tr], a, b); rs = G.rescale(tr, price); v = (G.v1(q := G.measure(*G.weeks(rs, a, b), full=False)), G.v2(q), G.v3(G.capture(rs, op, a, b))); return G.overall(v), v, tr

def judge(o, price, cost, folder=None, years=9, B=4000, a=A0, b=B0, full=True):
    if folder and os.path.exists(folder): raise SystemExit("STOP มีโฟลเดอร์ผลแล้ว ใบนี้รันได้ครั้งเดียว")
    ev = o["ev"]; keepit = None; buf = io.StringIO(); C = cells(ev, price, cost)
    with contextlib.redirect_stdout(buf):
        crit = layer1(C, price, years, B); print(f"ชั้น 1 ทิศ · PRICE ${price:.0f} · ค่าวิกฤตพร้อมกัน {crit:.2f}")
        for z in C: print(f"{z['name']} ถือ {HOLD[z['c']] * 5 // 60}: เข้า {z['n']} จาก {int(z['w'].sum())} · กำไร/ความแกว่ง {z['g']:+.3f} (พร้อมกัน 95% {z['lo']:+.3f} ถึง {z['hi']:+.3f}) · เส้น {z['line']:.3f} (แกว่ง ${z['sig']:.2f} ต้นทุน ${z['cost']:.2f}) → {z['say']}")
        pick = choose(C); final = G.NO if all(z["say"] == "ปิด" for z in C) else G.UNK
        if pick:
            c, names = pick; why, tr, on = system(ev, c, names, price, cost); op, tie, note = chances(o, ev, why, tr, on, HOLD[c]); cut = nine_cut(C, pick); print(f"ชั้น 2 ระบบ: ถือ {HOLD[c] * 5 // 60} นาที ช่วง {' + '.join(names)} · โอกาสที่ราคาจบเท่าเดิม {tie} (นับเป็นฝั่งซื้อ · ใช้ในรายงานเท่านั้น) · หักก่อนขั้น 5 อย่างน้อยไม้ละ ${cut:.3f}")
            keepit = (tr, op, note, pick, cut); final, v, tr = verdict(tr, op, price, a, b)
            if full: G.report(tr, a, b, price, op)
            else: print(v)
            cnt = {}
            for x in why: x = x.split(" ($")[0] or "เข้า"; cnt[x] = cnt.get(x, 0) + 1
            print("สัญญาณทั้งหมดแยกเหตุ", cnt)
        if full: extra(o, C, price)
        print(f"ผลของใบ DB-1: {final}")
    if folder: save(folder, *(keepit or ()), report=buf.getvalue())          # ทุกคำตัดสินมีไฟล์ก่อนแสดงผล เขียนไม่ได้ = ไม่เห็นผล
    print(buf.getvalue(), end="", flush=True)
    return final, C, pick

def extra(o, C, price):
    ev = o["ev"]; g = lambda v: v.mean() / v.std() if len(v) > 29 and v.std() > 0 else math.nan; print("รายงาน ห้ามใช้เลือก")
    for z in C:
        if z["n"] < 30: continue
        c, k = z["c"], z["k"]; y = np.array([when(t).year for t in ev[k, 0]]); al = z["w"] & np.isfinite(ev[:, col(c, 0)]); u, i = np.unique(z["day"], return_inverse=True); ds = np.bincount(i, z["v"]); lag = o["lag"][k][:, c * 4:c * 4 + 4]; n5 = max(1, round(z["n"] / 9 * 5))
        print(f"{z['name']} ถือ {HOLD[c] * 5 // 60}: 2018–2020 {g(z['v'][y >= 2018]):+.3f} · รายปี " + " ".join(f"{q % 100}:{g(z['v'][y == q]):+.2f}" for q in YEARS) + f" · รวมที่ข้าม {g(ev[al, col(c, 0)] / ev[al, 3]):+.3f} · เข้าช้า 5/15/30/60 วินาที " + "/".join(f"{g(x[np.isfinite(x)]):+.3f}" for x in lag.T) + f" · วันใหญ่สุดครอง {ds.max() / ds.sum():.0%} ของผลรวม · เส้นที่ต้นทุน $0.25 {need_n(z['sig'], n5, .25):.3f} $0.39 {need_n(z['sig'], n5, .39):.3f} · เส้นที่ราคาเดิม {need_n(z['sig'] / price * float(ev[k, 3].mean()), n5, z['cost']):.3f}")

# ---------- test ----------
def fake(g, eff, n=5500, days=2300):
    """ตารางเหตุการณ์สมมติ · eff[ช่วง 0=กลางวัน 1=เอเชีย] = กำไร/ความแกว่ง ทุกเวลาถือ"""
    dd = np.sort(g.integers(0, days, n)); hr = np.where(g.random(n) < 1 / 3, g.integers(1, 9, n), g.integers(9, 22, n)); E = (D.datetime(2012, 1, 2) - EPOCH).days * 86_400_000 + dd * 7 // 5 * 86_400_000 + hr * 3_600_000 + g.integers(0, 60, n) * 60_000.0; o = np.argsort(E); E, hr = E[o] + np.arange(n) * 5, hr[o]
    ev = np.zeros((n, BASE + PER * 3)); ev[:, 0], ev[:, 1], ev[:, 2], ev[:, 3], ev[:, 4], ev[:, 5], ev[:, 6], ev[:, 7], ev[:, 8] = E, hr, g.choice([-1, 1], n), 1400, 4 + g.exponential(.5, n), .10, E + 1e8, 1, g.exponential(1.8, n); z = np.cumsum(g.normal(size=(n, 3)) * np.sqrt([1, 2, 3]), 1) / np.sqrt([1, 3, 6]); e = np.where(hr >= 9, eff[0], eff[1])
    for c, h in enumerate(HOLD): r = (z[:, c] + e) * .10 * math.sqrt(h); X = E + h * 5000; s = 3 * .10 * math.sqrt(h); ev[:, BASE + PER * c:BASE + PER * c + PER] = np.column_stack([r, X, np.full(n, s), np.maximum(r, -s), X, np.maximum(0, -np.maximum(r, -s))])
    return ev

def selftest():
    bad = []
    def ok(name, c, x=""): print("ok  " if c else "FAIL", name, x); bad.append(name) if not c else None
    ms = lambda *a: int((D.datetime(*a) - EPOCH).total_seconds() * 1000); cl = lambda *a: when(close_after(ms(*a)))
    ok("ปิดวันธรรมดา หนาว/ร้อน/สัปดาห์ที่นาฬิกาไม่ตรงกัน", [cl(2013, 1, 15, 12), cl(2013, 7, 16, 12), cl(2013, 3, 19, 12)] == [D.datetime(2013, 1, 16), D.datetime(2013, 7, 17), D.datetime(2013, 3, 19, 23)])
    ok("วันหยุด ศุกร์ และตลาดปิด", [cl(2013, 11, 28, 12), cl(2013, 12, 25, 12), cl(2013, 3, 29, 12), cl(2013, 7, 6, 12)] == [D.datetime(2013, 11, 28, 20), D.datetime(2013, 12, 25, 12), D.datetime(2013, 3, 29, 12), D.datetime(2013, 7, 6, 12)])
    ok("เวลานิวยอร์กก่อนปี 2007", [cl(2004, 3, 16, 12), cl(2004, 3, 30, 12), cl(2005, 10, 31, 12), cl(2006, 11, 1, 12), cl(2007, 3, 13, 12)] == [D.datetime(2004, 3, 17), D.datetime(2004, 3, 31, 1), D.datetime(2005, 11, 1), D.datetime(2006, 11, 2), D.datetime(2007, 3, 13, 23)])
    g = np.random.default_rng(3); cost = np.full(24, .3); t0 = ms(2013, 7, 15, 1, 5); n = 14 * 720; r = g.normal(size=n) * .02; at = np.arange(900, n - 900, 1400)
    for q, a in enumerate(at): r[a:a + 60] += .06 * (-1) ** q
    x = 1400 + np.cumsum(r); t = t0 + np.arange(n) * 5000 + 1000
    def file(td, t, x, name="XAUUSD_ticks_eet_2013.csv"):
        f = os.path.join(td, name); open(f, "w").write("".join(f"{a}\t{b - .15:.5f}\t{b + .15:.5f}\n" for a, b in zip(t, x))); return f
    with tempfile.TemporaryDirectory() as td:
        Z = year((file(td, t, x), cost, 1400.)); E = Z[0]; ok("พบเหตุการณ์และฝั่งตรงข้ามกับแรง", len(E) >= 6 and all(e[2] == -np.sign(x[int((e[0] - t0) // 5000) - 1] - x[int((e[0] - t0) // 5000) - 62]) for e in E), len(E))
        i = int((E[2, 0] - t0) // 5000) - 1; ok("ราคาเข้าช้า 5 วินาที และผลตามเวลาถือ", abs(E[2, 3] - x[i]) < 1e-4 and all(abs(E[2, col(c, 0)] - E[2, 2] * (x[i + h] - x[i])) < 1e-3 for c, h in enumerate(HOLD)))
        y = x.copy(); s = E[2, 2]; dist = E[2, col(1, 2)]; y[i + 50:] -= s * dist * 1.5; F = year((file(td, t, y), cost, 1400.))[0]
        ok("ชน stop ปิดที่ tick แรกที่เลย รวมระยะทะลุ", F[2, col(1, 4)] == t[i + 50] and abs(F[2, col(1, 3)] - s * (y[i + 50] - x[i])) < 1e-3 and F[2, col(1, 5)] >= dist and np.allclose(F[2, :6], E[2, :6]))
        y = x.copy(); y[i + 361:] += 30; F = year((file(td, t, y), cost, 1400.))[0]; ok("ไม่ใช้ราคาหลังเวลาถือ", np.allclose(F[2], E[2], equal_nan=True))
        w = np.ones(n, bool); w[i + 100:i + 300] = False; F = year((file(td, t[w], x[w]), cost, 1400.))[0]
        ok("ข้อมูลขาด: ไม้ยังอยู่ ออกที่ tick แรกหลังกลับมา", F[2, col(2, 1)] == t[i + 300] and abs(F[2, col(2, 0)] - s * (x[i + 300] - x[i])) < 1e-3 and abs(F[2, col(0, 0)] - E[2, col(0, 0)]) < 1e-9)
        file(td, t[:i + 100], x[:i + 100]); c1 = os.path.join(td, "XAUUSD_ticks_eet_2013.csv"); F = year((c1, cost, 1400.))[0]; nf = file(td, t[i + 300:i + 400], x[i + 300:i + 400], "XAUUSD_ticks_eet_2014.csv"); F2 = year((c1, cost, 1400.))[0]; os.remove(nf); ok("ไม้ค้างตอนสิ้นไฟล์ออกที่ tick แรกของปีถัดไป", np.isnan(F[2, col(2, 0)]) and F2[2, col(2, 1)] == t[i + 300] and abs(F2[2, col(2, 0)] - s * (x[i + 300] - x[i])) < 1e-3 and after(os.path.join(td, "XAUUSD_ticks_eet_2020.csv")) is None)
        q = np.arange(D.date(2008, 1, 1).toordinal(), D.date(2008, 12, 31).toordinal()); b = np.zeros((len(q), 17280), bool); b[:, ::2] = True; np.savez(os.path.join(td, "p.npz"), d2008=q, b2008=np.packbits(b, axis=1)); zt = (os.path.join(td, "p.npz"), 1); kk = t // 5000; keep8 = Q.DONOR[2008]; Q.DONOR[2008] = (0, 0, .5, 1)
        h = kk % 2 == 0; a1, a2 = year((file(td, t, x), cost, 1400., None, zt)), year((file(td, t[h], x[h]), cost, 1400.)); ok("ชุดบางตามรูปแบบ = ตัด tick ออกจริง", all(np.allclose(u, v, equal_nan=True) for u, v in zip(a1, a2)), len(a1[0]))
        Q.DONOR[2008] = (.006, .33, .139, 1); e8 = warp(kk[h], zt); a1, a2 = year((file(td, t, x), cost, 1400., None, zt)), year((file(td, t[h], x[h] * e8), cost, 1400.)); ok("ความเพี้ยน = คูณ tick ทุกตัวในช่องจริง และต่างรอบได้ชุดใหม่", (e8 != 1).sum() > 10 and len(a1[0]) > 2 and all(u.shape == v.shape and np.allclose(u, v, atol=2e-3, equal_nan=True) for u, v in zip(a1, a2)) and not np.array_equal(e8, warp(kk[h], (zt[0], 2))), (int((e8 != 1).sum()), len(a1[0]))); Q.DONOR[2008] = keep8
        q0 = t0 // 60000; ft = np.arange(q0 - 45 * 1440, q0 + 20 * 1440); fp = {c: np.cumsum(g.normal(size=len(ft)) * 1e-4) for c in N.FXS}; F = {c + s: v for c in N.FXS for s, v in (("_t", ft), ("_p", fp[c]))}; Z1 = year((file(td, t, x), cost, 1400., F))[0]; u = (E[:, 0].astype(np.int64) // 5000 - 1) // 12
        fut = {n: v.copy() for n, v in F.items()}; fut["EURUSD_p"][ft >= u[2]] += .05; past = {n: v.copy() for n, v in F.items()}; past["EURUSD_p"][ft >= u[2] - 1] += .05; z1, z2, z3 = (year((file(td, t, x), cost, 1400., f))[0][2, 8] for f in (F, fut, past)); ok("z ค่าเงินตรงกับ n1_alone ไม่ใช้แท่งที่ยังไม่จบ และไม่มีค่าเงิน = วัดไม่ได้", np.allclose(Z1[:, 8], N.zmax(F, u)) and z1 == z2 and z3 > 20 and np.isnan(E[:, 8]).all() and np.allclose(np.delete(Z1, 8, 1), np.delete(E, 8, 1), equal_nan=True), (round(z1, 2), round(z3, 1)))
        try: money(os.path.join(td, "p.npz")); wrong = False
        except SystemExit: wrong = True
        ok("ไฟล์ค่าเงินผิดชุด = หยุด", wrong)
        f = os.path.join(td, "card.md"); open(f, "w", encoding="utf-8").write("ยังไม่ FREEZE\n")
        try: extract(td, cost, 1400., os.path.join(td, "o.npz"), (2013,), f); stop = False
        except SystemExit: stop = True
        open(f, "w", encoding="utf-8").write("**สถานะ:** FREEZE x\n"); o = extract(td, cost, 1400., os.path.join(td, "o.npz"), (2013,), f); L = dict(np.load(os.path.join(td, "o.npz"))); ok("ไม่ดึงก่อน FREEZE · ไฟล์อ่านกลับตรง", stop and np.allclose(L["ev"], o["ev"], equal_nan=True))
    P = fake(g, (.4, 0)); r1 = cells(P, 3500., cost); layer1(r1, 3500., 9, 1000); s1 = [z["say"] for z in r1]; ok("เอเชียไม่มีผล ไม่ลากช่วงที่มีผลไปปิด", s1[:6] == ["ผ่าน"] * 6 and s1[6:] == ["ปิด"] * 3 and choose(r1)[1] == ["09–23 ทุกครั้ง"], s1)
    r2 = cells(fake(g, (.4, .5)), 3500., cost); layer1(r2, 3500., 9, 1000); ok("ผ่านสองช่วงใช้ทั้งสอง", choose(r2)[1] == ["01–08 ทุกครั้ง", "09–23 ทุกครั้ง"]); r3 = cells(fake(g, (0, 0)), 3500., cost); layer1(r3, 3500., 9, 1000); ok("ไม่มีผลเลย = ปิดครบ", all(z["say"] == "ปิด" for z in r3), [round(z["hi"], 3) for z in r3])
    hit = 0
    for q in range(200): _, lo, hi, _ = simultaneous(cells(fake(np.random.default_rng([9, q]), (0, 0)), 3500., cost), 400, q); hit += (lo > 0).any() or (hi < 0).any()
    ok("ไม่มีผล: ขอบพร้อมกันพลาดไม่เกิน 5% (ยอมถึง 9% ใน 200 ชุด)", hit <= 18, hit)
    e = fake(g, (.4, 0)); e[0, 6] = e[0, 0] + 1000; e[1, 5] = 1.0; why, _ = usable(e, 1, 3500.); ok("เหตุที่เข้าไม่ได้", why[0] == "ใกล้ปิดตลาด" and why[1] == "ทุนไม่พอรับ stop" and not any(why[2:]))
    e = fake(g, (.4, 0)); e[1, 0] = e[0, 0] + 60_000; k = one_at_a_time(e, np.ones(len(e), bool), col(1, 1)); ok("ถือทีละไม้", k[0] and not k[1])
    e1 = fake(np.random.default_rng(8), (.4, 0)); e1[:, 1] = 12; e1[:3, 8] = 1.49, 1.5, math.nan; why = system(e1, 0, [ALONE], 3500., cost)[0]; ok("ทองวิ่งคนเดียว: เหตุที่ข้ามแยกขยับด้วยกับวัดไม่ได้", why[0] in ("", "ถือไม้อยู่") and why[1:3] == ["ค่าเงินขยับด้วย", "วัดค่าเงินไม่ได้"], why[:3])
    nd = 3290; o = dict(ev=e, days=(D.datetime(2012, 1, 1) - EPOCH).days + np.arange(nd - 3), P=1400 + np.cumsum(g.standard_t(3, (nd - 3) * 288) * .2).reshape(-1, 288), TM=np.full((nd - 3, 288), 3.), WARM=np.ones((nd - 3, 288), bool)); e = e[e[:, 0] < ms(2020, 12, 30)]; o["ev"] = e; o["lag"] = np.zeros((len(e), 12))
    fin, C, pick = judge(o, 3500., cost, B=1000, full=False); why, tr, on = system(e, *pick, 3500., cost); op, _, _ = chances(o, e, why, tr, on, HOLD[pick[0]]); ok("ชั้น 2 วิ่งจบ และทุกโอกาสที่ไม่ได้เข้ามีเหตุ", fin == G.YES and not G.capture(G.rescale(tr, 3500.), op, A0, B0)["unsaid"] and len(op) > 1000, (fin, len(op)))
    e2 = fake(np.random.default_rng(12), (0, 0)); al = (e2[:, 1] >= 9) & (e2[:, 8] < N.ZC); e2[np.flatnonzero(e2[:, 1] >= 9)[:9], 8] = math.nan; e2 = e2[e2[:, 0] < ms(2020, 12, 30)]; al = al[:len(e2)]
    for c, h in enumerate(HOLD): s = .10 * math.sqrt(h); q = e2[:, col(c, 0)] + np.where(al, .45, -.45 * (e2[:, 1] >= 9)) * s; e2[:, col(c, 0)], e2[:, col(c, 3)], e2[:, col(c, 5)] = q, np.maximum(q, -3 * s), np.maximum(0, -np.maximum(q, -3 * s))
    oa = dict(o, ev=e2, lag=np.zeros((len(e2), 12)))
    with tempfile.TemporaryDirectory() as td:
        with contextlib.redirect_stdout(io.StringIO()): _, _, pa = judge(oa, 3500., cost, os.path.join(td, "r"), B=1000, full=False); replay(oa, 3500., cost, os.path.join(td, "t"), pa)
        ok("มีผลเฉพาะทองวิ่งคนเดียว: เลือกช่องนั้นช่องเดียว และ replay ตรงกับ judge", pa[1] == [ALONE] and all(open(os.path.join(td, "r", f), encoding="utf-8").read() == open(os.path.join(td, "t", f), encoding="utf-8").read() for f in ("trades.csv", "opps.csv")), pa)
    e3 = fake(np.random.default_rng(21), (0, 0)); e3 = e3[e3[:, 0] < ms(2020, 12, 30)]; o3 = dict(o, ev=e3, lag=np.zeros((len(e3), 12)))
    with tempfile.TemporaryDirectory() as td:
        r, out, blk = os.path.join(td, "r"), io.StringIO(), io.StringIO(); again = shut = False; open(os.path.join(td, "f"), "w").close()
        with contextlib.redirect_stdout(out): _, _, p3 = judge(o3, 3500., cost, r, B=400, full=False)
        try: judge(o3, 3500., cost, r, B=400, full=False)
        except SystemExit: again = True
        try:
            with contextlib.redirect_stdout(blk): judge(o3, 3500., cost, os.path.join(td, "f", "r"), B=400, full=False)
        except OSError: shut = True
        ok("ไม่มีช่องผ่าน: มี report.txt ตรงกับจอ ห้ามรันซ้ำ · เขียนไม่ได้ = ไม่แสดงผล", p3 is None and os.listdir(r) == ["report.txt"] and open(os.path.join(r, "report.txt"), encoding="utf-8").read() == out.getvalue() != "" and again and shut and not blk.getvalue())
    P2 = np.full((60, 288), 1400.) + np.where(np.arange(288) % 2, .1, 0); P2[40, 150:] += 5; day0 = (D.datetime(2013, 5, 1) - EPOCH).days; A = (day0 + 40) * 86_400_000 + 151 * 300_000; e2 = np.zeros((1, BASE + PER * 3)); e2[0, 0] = A - 60_000
    o2 = dict(days=day0 + np.arange(60), P=P2, TM=np.full((60, 288), 3.), WARM=np.ones((60, 288), bool)); w2 = ["ทุนไม่พอรับ stop ($18)"]; at = [[(y, z) for (a, _, _, y), z in zip(*[chances(o2, e2, w2, [], (True, True), h)[i] for i in (0, 2)]) if a == when(A)] for h in (0, 60)]
    ok("สัญญาณที่ถูกข้ามก่อนโอกาสเริ่ม ได้เหตุตรง และเขียนค่า stop กับ |T|", at[0][0][0] == "|T| ไม่ถึง 4.0" and at[1][0] == ("ทุนไม่พอรับ stop", "|T| สูงสุด 3.00 · ทุนไม่พอรับ stop ($18)"), at)
    with tempfile.TemporaryDirectory() as td:
        r = os.path.join(td, "r"); b = io.StringIO()
        with contextlib.redirect_stdout(b): full = judge(o, 3500., cost, r, B=1000); replay(o, 3500., cost, os.path.join(td, "t"), pick)
        try: judge(o, 3500., cost, r, B=1000); again = False
        except SystemExit: again = True
        import step5_sim as Z; same = open(os.path.join(r, "trades.csv")).read() == open(os.path.join(td, "t", "trades.csv")).read(); T5, O5 = Z.load(os.path.join(r, "trades.csv"), os.path.join(r, "opps.csv"), A0, B0, 3500.); cj = json.load(open(os.path.join(r, "pick.json"), encoding="utf-8"))
    ok("รายงานเต็มวิ่งจบ ผลตรงแบบสั้น ห้ามรันซ้ำ และ step5_sim อ่านไฟล์ได้", full[0] == fin and again and same and len(T5) == len(tr) and len(O5) == len(op) and cj["names"] == pick[1] and cj["cut"] > 0 and "รายงาน ห้ามใช้เลือก" in b.getvalue(), cj)
    print("SELFTEST", "FAIL" if bad else "PASS"); return 1 if bad else 0

def main(v):
    sys.stdout.reconfigure(encoding="utf-8")
    if v == ["--selftest"]: return selftest()
    if not v or len(v) != dict(extract=6, judge=5, thin=8, replay=6).get(v[0], -1): raise SystemExit(__doc__)
    if v[0] == "extract": extract(v[1], costs(v[2]), float(v[3]), v[4], fx=v[5]); return 0
    if v[0] == "thin":
        if v[7] not in list("12345"): raise SystemExit("STOP รอบต้องเป็น 1–5")
        extract(v[1], costs(v[2]), float(v[3]), v[4], thin=(v[6], int(v[7])), fx=v[5]); return 0
    o = dict(np.load(v[1])); c = costs(v[2])
    if float(o["price"]) != float(v[3]) or not np.array_equal(o["cost"], c): raise SystemExit("STOP PRICE หรือต้นทุนไม่ตรงกับตอนดึงตาราง")
    if v[0] == "replay": j = json.load(open(v[5], encoding="utf-8")); replay(o, float(v[3]), c, v[4], (j["hold"], j["names"])); return 0
    judge(o, float(v[3]), c, v[4]); return 0
if __name__ == "__main__": raise SystemExit(main(sys.argv[1:]))
