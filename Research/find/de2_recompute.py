# -*- coding: utf-8 -*-
"""de2_recompute — คำนวณซ้ำอิสระของ card DE-2 (posrange 12:00–16:00) จาก M1 csv 11 ช่อง · ไม่ import code ของโครงการ
usage: de2_recompute.py <ผลที่เปิดแล้ว|none> <m1.csv…> [--span A B] [--year0 Y] [--first D] [--ticks DIR] [--bid-only] [--dump out.npz] [--flips N] [--seed S]
  ผลที่เปิดแล้ว = ไฟล์ผลของตัวรันที่มีบรรทัด "VERDICT DE2 " · ข้อมูลที่มีวันก่อน 2011 จะไม่คำนวณผลใดถ้าไม่ให้ไฟล์นี้
  --span ค่าตั้งต้น 2003-05-05 2010-12-31 · --year0 ระบุปีแรกเอง (ไม่ใช้กติกาเลือกปี) · --first ตัดแถววันก่อนวันนี้ออกหลังคิด R แต่ก่อนให้คะแนน (ทำซ้ำ DE-1)
  --ticks สร้าง M1 ใหม่จาก tick ดิบแล้วเทียบทุกช่องทุกแท่ง · --bid-only รับไฟล์ 9 ช่อง ใช้ exit เดิมอย่างเดียว (พิสูจน์บน 2012–2020)
หน่วยผล = R · exit = 0 เมื่อคำนวณครบ (ไม่ใช่ผ่านเกณฑ์) · ข้อมูลไม่ครบ = SystemExit"""
import calendar, lzma, os, sys, time
from datetime import date, datetime, timedelta
import numpy as np
from scipy.stats import norm

SLIP_ENTRY, SLIP_STOP, POINT, TRAIL_AT, TRAIL_GAP = .02, .03, .01, 1.0, .75
HOURS = (12, 13, 14, 15, 16)
NOHOLD = []           # เหตุการณ์ที่ไม่มีแท่งให้ถือ
BLOCK = 500          # จำนวนไฟล์ชั่วโมงต่อรอบ (หน่วยความจำ)
EPOCH = date(1970, 1, 1).toordinal()


def stop(msg): raise SystemExit("[recompute] STOP: " + msg)
def dnum(s): return date.fromisoformat(s).toordinal() - EPOCH
def dstr(n): return date.fromordinal(int(n) + EPOCH).isoformat()
def year_of(d): return np.asarray(d, "M8[D]").astype("M8[Y]").astype(int) + 1970


# ---------- M1 ----------
def read_m1(files, bid_only=False):
    """แท่งทั้งหมดเรียงเวลา · m = นาทีนับจาก 1970 ตามเวลา server"""
    m, cols, days = [], [], {}
    for f in files:
        with open(f, encoding="utf-8") as fh:
            for no, line in enumerate(fh, 1):
                p = line.rstrip("\r\n").split("\t")
                if len(p) != (9 if bid_only else 11): stop(f"{f} บรรทัด {no}: มี {len(p)} ช่อง")
                if p[0] not in days: days[p[0]] = (date(int(p[0][:4]), int(p[0][5:7]), int(p[0][8:10])).toordinal() - EPOCH) * 1440
                m.append(days[p[0]] + int(p[1][:2]) * 60 + int(p[1][3:5]))
                cols.append((p[2], p[3], p[4], p[5], p[6], p[8]) + tuple(p[9:]))
    if not m: stop("ไม่มีแท่ง")
    m = np.array(m, np.int64); v = np.array(cols, float)
    if (np.diff(m) <= 0).any(): stop("เวลาซ้ำหรือไม่เรียง")
    if year_of(m[-1:] // 1440)[0] > 2020: stop("มีข้อมูลหลังปี 2020 (guard/lockbox)")
    B = dict(m=m, o=v[:, 0], h=v[:, 1], l=v[:, 2], c=v[:, 3], n=v[:, 4], s=v[:, 5])
    if not bid_only: B.update(ao=v[:, 6], ah=v[:, 7])
    if not np.isfinite(v).all(): stop("มีค่าที่ไม่ใช่ตัวเลข")
    if (v[:, :4] <= 0).any() or (B["h"] < np.maximum(B["o"], B["c"])).any() or (B["l"] > np.minimum(B["o"], B["c"])).any() or (B["s"] < 0).any(): stop("แท่งไม่สอดคล้อง (ราคา ≤ 0, high/low ไม่ครอบ open/close หรือ spread ติดลบ)")
    if not bid_only and ((B["ao"] < B["o"] - 1e-9) | (B["ah"] < B["h"] - 1e-9) | (B["ah"] < B["ao"] - 1e-9)).any(): stop("ask ต่ำกว่า bid หรือ ask high ต่ำกว่า ask open")
    return B


def day_table(B):
    """ทุกวันปฏิทินที่มีแท่ง: ช่วงแถว กรอบทั้งวัน R = เฉลี่ยกรอบ 14 วันก่อนหน้า (high−low ของทุกแท่งในวัน) และแท่งปิดสิ้นวัน"""
    d = B["m"] // 1440; cut = np.flatnonzero(np.diff(d)) + 1; lo = np.r_[0, cut]; hi = np.r_[cut, len(d)]
    rng = np.array([B["h"][a:b].max() - B["l"][a:b].min() for a, b in zip(lo, hi)]); out = []
    for i in range(14, len(lo)):
        a, b = int(lo[i]), int(hi[i]); R = float(np.mean(rng[i - 14:i])); tod = B["m"][a:b] % 1440
        ses = np.flatnonzero((tod >= 60) & (tod < 1320))
        if not R > 0 or len(ses) < 30: continue
        friday = (int(d[a]) + 3) % 7 == 4; end = np.flatnonzero(tod >= (1200 if friday else 1380))
        out.append(dict(d=int(d[a]), R=R, a=a + int(ses[0]), z=a + int(ses[-1]) + 1, friday=friday, last=b - 1, eod=a + int(end[0]) if len(end) else None))
    return out


# ---------- exit ----------
def ride(L, x, first, entry, R, side, ask, hold=None):
    """ถือจากแท่ง first · คืน (กำไรสิ้นวัน, กำไรเมื่อครบเวลา hold หรือ None) · side +1/-1 · ask = ใช้ ask ตรวจ stop ฝั่ง SHORT
    ลำดับในแท่ง: ครบเวลา → สิ้นวัน → stop → แท่งสุดท้ายของวันที่จบเร็ว → เลื่อน stop ด้วย close"""
    o, h, l, c, s, ao, ah, m = L; level = entry - side * R; peak = entry; timed = None; q = first
    while True:
        if hold is not None and timed is None and m[q] >= hold: timed = (o[q] - entry) if side > 0 else entry - (o[q] + s[q] * POINT)
        if timed is not None: return None, timed
        flat = (c[q] - entry) if side > 0 else entry - (c[q] + s[q] * POINT)
        if x["eod"] is not None and q >= x["eod"]: return flat, flat
        if side > 0:
            if l[q] <= level: r = min(level, o[q]) - SLIP_STOP - entry; return r, r
        elif ask:
            if ah[q] >= level: r = entry - max(level, ao[q]) - SLIP_STOP; return r, r
        elif h[q] >= level: r = entry - (max(level, o[q]) + SLIP_STOP + s[q] * POINT); return r, r
        if q >= x["last"]: return flat, flat
        if side > 0:
            peak = max(peak, c[q])
            if peak - entry >= TRAIL_AT * R: level = max(level, peak - TRAIL_GAP * R)
        else:
            peak = min(peak, c[q])
            if entry - peak >= TRAIL_AT * R: level = min(level, peak + TRAIL_GAP * R)
        q += 1


def lists(B): return tuple(B[k].tolist() if k in B else None for k in ("o", "h", "l", "c", "s", "ao", "ah", "m"))


# ---------- เหตุการณ์และคะแนน ----------
def hourly(B, days, rules):
    """→ pos (วัน, 5) · pay[rule] (วัน, 5, long/short) หน่วยดอลลาร์ · ไม่มีเหตุการณ์ = nan"""
    L = lists(B); tod = B["m"] % 1440; pos = np.full((len(days), 5), np.nan); pay = {r: np.full((len(days), 5, 2), np.nan) for r in rules}
    for i, x in enumerate(days):
        t = tod[x["a"]:x["z"]]
        for k, hr in enumerate(HOURS):
            j = int((t < hr * 60).sum()) - 1                                  # แท่งสุดท้ายที่เริ่มก่อนชั่วโมง
            if j < 240 or t[j] < hr * 60 - 5: continue
            q = x["a"] + j; top, bot = B["h"][x["a"]:q + 1].max(), B["l"][x["a"]:q + 1].min(); c = B["c"][q]
            pos[i, k] = (c - bot) / (top - bot) if top > bot else .5
            buy, sell = c + B["s"][q] * POINT + SLIP_ENTRY, c - SLIP_ENTRY
            if q == x["last"]:                                                # แท่งสัญญาณคือแท่งสุดท้ายของวัน: ปิดที่แท่งเดียวกัน เหลือเฉพาะต้นทุน (y = 0)
                NOHOLD.append(f"{dstr(x['d'])} {hr}")
                for r in rules: pay[r][i, k] = c - buy, sell - (c + B["s"][q] * POINT)
                continue
            long_ = ride(L, x, q + 1, buy, x["R"], 1, False)[0]
            for r in rules: pay[r][i, k] = long_, ride(L, x, q + 1, sell, x["R"], -1, r == "ask")[0]
    return pos, pay


def score(pos):
    """normal score เทียบ 250 แถววันก่อนหน้าที่ชั่วโมงเดียวกัน · มีค่าใช้ได้น้อยกว่า 60 = ไม่มีคะแนน (nan)"""
    Z = np.full(pos.shape, np.nan)
    for k in range(pos.shape[1]):
        for i in range(60, len(pos)):
            past = pos[max(0, i - 250):i, k]; past = past[~np.isnan(past)]; v = pos[i, k]
            if np.isnan(v) or len(past) < 60: continue
            below = np.count_nonzero(past < v); same = np.count_nonzero(past == v); Z[i, k] = norm.ppf((below + .5 * same + .5) / (len(past) + 1))
    return Z


# ---------- ปีที่ใช้ ----------
def parts_of(span):
    a, b = dnum(span[0]), dnum(span[1]); return [(y, max(a, dnum(f"{y}-01-01")), min(b, dnum(f"{y}-12-31"))) for y in range(int(span[0][:4]), int(span[1][:4]) + 1)]


def weekdays(a, b): return [d for d in range(a, b + 1) if (d + 3) % 7 < 5]


def tail_year(share, need):
    y0 = None
    for y in sorted(share, reverse=True):
        if any(v < n for v, n in zip(share[y], need)): break
        y0 = y
    return y0


def first_year(B, days, has, span, say=print):
    """กติกา §2.4 ของ card ฉบับรัน: (ก) เหตุการณ์ ≥ 80% ของวันทำการ × 5 (ข) ชั่วโมง 01–21 ที่มีแท่ง ≥ 90% · วันทำการไม่มีแท่งติดกันเกิน 5 = หยุด"""
    dd = np.array([x["d"] for x in days])
    if dd.min() < dnum(span[0]) or dd.max() > dnum(span[1]): stop(f"มีวันนอกช่วง {span}")
    ev = {}; [ev.__setitem__(int(d), int(n)) for d, n in zip(dd, has.sum(1))]
    hrs = np.unique(B["m"] // 60); hrs = hrs[(hrs % 24 >= 1) & (hrs % 24 <= 21) & ((hrs // 24 + 3) % 7 < 5)]; hd = hrs // 24; share = {}
    for y, a, b in parts_of(span):
        w = len(weekdays(a, b)); share[y] = (sum(ev.get(d, 0) for d in range(a, b + 1)) / (5 * w), int(((hd >= a) & (hd <= b)).sum()) / (21 * w))
    y0 = tail_year(share, (.8, .9)); say("ปี (เหตุการณ์ / ชั่วโมงที่มีแท่ง): " + " · ".join(f"{y} {a:.4f}/{b:.4f}" for y, (a, b) in share.items()))
    if y0 is None: stop("ไม่มีปีที่ข้อมูลครบพอ")
    have = set(np.unique(B["m"] // 1440).tolist()); run = worst = 0
    for d in weekdays([a for y, a, _ in parts_of(span) if y == y0][0], dnum(span[1])): run = 0 if d in have else run + 1; worst = max(worst, run)
    say(f"ปีแรกที่ใช้ {y0} · วันทำการไม่มีแท่งติดกันมากสุด {worst}")
    if worst > 5: stop(f"วันทำการไม่มีแท่งติดกัน {worst} วัน")
    return y0, share


# ---------- สถิติ ----------
def tstat(T): return float(T.sum() / np.sqrt((T * T).sum()))


def flip_p(T, upper, n, seed):
    """สลับเครื่องหมายทั้งวัน · ด้านเดียว · นับรวมค่าจริง → p และ se จากการสุ่ม"""
    g = np.random.Generator(np.random.PCG64DXSM(seed)); t = tstat(T); u = T / np.sqrt((T * T).sum()); hit = done = 0
    while done < n:
        k = min(2000, n - done); f = (2. * (g.random((k, len(u))) < .5) - 1) @ u; hit += int((f >= t).sum() if upper else (f <= t).sum()); done += k
    p = (hit + 1) / (n + 1); return p, float(np.sqrt(p * (1 - p) / n))


def mean_t(v): return float(v.mean() / (v.std(ddof=1) / np.sqrt(len(v))))


def summary(Z, pay, R, yr):
    ok = ~np.isnan(Z) & np.isfinite(pay).all(2); z = np.where(ok, Z, 0.); P = np.where(ok[..., None], pay, 0.) / R[:, None, None]; y = P[..., 0] - P[..., 1]; T = (z * y).sum(1); big = ok & (np.abs(z) >= 1.645)
    net = np.where(big, np.where(z > 0, P[..., 0], P[..., 1]), 0.).sum(1); hold = np.where(big, P[..., 0], 0.).sum(1); years = np.unique(yr)
    return dict(T=T, t=tstat(T), corr=float(T.sum() / np.sqrt((z * z).sum() * (y * y).sum())), days=len(T), scored=int(ok.any(1).sum()), events=int(ok.sum()), by={int(v): float(T[yr == v].sum()) for v in years}, trades=int(big.sum()), net=net, hold=hold, net_by={int(v): float(net[yr == v].sum()) for v in years})


# ---------- tick ดิบ ----------
TICK = np.dtype([("ms", ">u4"), ("ask", ">u4"), ("bid", ">u4"), ("x", ">f4"), ("y", ">f4")])


def eu_shift(utc_ms):
    """ชั่วโมงที่บวกจาก UTC เป็นเวลา server: 3 ระหว่างอาทิตย์สุดท้ายของมีนาคมกับตุลาคม 01:00 UTC มิฉะนั้น 2"""
    y = datetime(1970, 1, 1) + timedelta(milliseconds=int(utc_ms)); last = lambda mo: datetime(y.year, mo, max(w[6] for w in calendar.monthcalendar(y.year, mo)), 1); return 3 if last(3) <= y < last(10) else 2


def hour_files(folder):
    out = []
    for y in sorted(os.listdir(folder)):
        if y.isdigit():
            for f in sorted(os.listdir(os.path.join(folder, y))):
                if f.endswith(".bi5"): out.append((datetime(int(y), int(f[:2]), int(f[2:4]), int(f[5:7])), os.path.join(folder, y, f)))
    return sorted(out)


def bad_ticks(bid, ask):
    """bid ≤ 0 · bid > ask · กลุ่ม 1–3 tick ที่ bid หรือ ask ห่างจากทั้งสองข้าง > 0.5% ทางเดียวกัน ขณะที่สองข้างต่างกัน ≤ 0.25%"""
    out = (bid <= 0) | (bid > ask); keep = np.flatnonzero(~out); flag = np.zeros(len(keep), bool)
    for v in (bid[keep].astype(float), ask[keep].astype(float)):
        for n in (1, 2, 3):
            if len(v) < n + 2: continue
            before, after = v[:-(n + 1)], v[n + 1:]; group = np.stack([v[1 + j:len(v) - n + j] for j in range(n)]); near = np.abs(before / after - 1) <= .0025
            hi = (group > 1.005 * np.maximum(before, after)).all(0); lo = (group < .995 * np.minimum(before, after)).all(0); at = np.flatnonzero(near & (hi | lo)) + 1
            for j in range(n): flag[at + j] = True
    out[keep[flag]] = True; return out


def price(v): u, i = np.unique(v, return_inverse=True); return np.array([float("%.2f" % (x * .001)) for x in u.tolist()])[i]


def bars_from_ticks(folder, a, b, say=print):
    """สร้าง M1 จากไฟล์ชั่วโมงทั้งหมดที่มีเวลา UTC ในวัน a ถึง b · ตัด tick เสียบนสายที่ต่อกันทุกชั่วโมง"""
    F = [(h, p) for h, p in hour_files(folder) if a <= h.date().toordinal() - EPOCH <= b]
    if not F: stop("ไม่มีไฟล์ tick ในช่วงนี้")
    rows, cut, carry = [], 0, None; K = 200; block = BLOCK
    raw = lambda h, p: (lambda k: (k["ms"].astype(np.int64) + int((h - datetime(1970, 1, 1)).total_seconds()) * 1000, k["bid"].astype(np.int64), k["ask"].astype(np.int64)))(np.frombuffer(lzma.decompress(open(p, "rb").read()), TICK))
    for i in range(0, len(F), block):
        P = [raw(*q) for q in F[i:i + block]]; own = sum(len(p[0]) for p in P); j = i + block; tail = []
        while j < len(F) and sum(len(p[0]) for p in tail) < K: tail.append(raw(*F[j])); j += 1
        nx = [np.concatenate([p[k] for p in tail])[:K] if tail else np.empty(0, np.int64) for k in range(3)]; pr = carry or [np.empty(0, np.int64)] * 3
        S = [np.concatenate([pr[k]] + [p[k] for p in P] + [nx[k]]) for k in range(3)]; x = bad_ticks(S[1], S[2]); n0 = len(pr[0]); mine = slice(n0, n0 + own); carry = [s[mine][-K:] for s in S]
        good = ~x[mine]; cut += int((~good).sum()); ms, bid, ask = (s[mine][good] for s in S)
        if (np.diff(ms) < 0).any(): stop("เวลาใน tick ไม่เรียง")
        if not len(ms): continue
        bid, ask = price(bid), price(ask); u = ms // 60000; g = np.r_[0, np.flatnonzero(np.diff(u)) + 1]; e = np.r_[g[1:], len(u)]; pts = np.rint((ask - bid) / .01); hu = u[g] // 60; off = {int(q): eu_shift(q * 3600000) for q in np.unique(hu)}; sm = u[g] + 60 * np.array([off[int(q)] for q in hu])
        mean = np.add.reduceat(pts, g) / (e - g); rows.append(np.c_[sm, bid[g], np.maximum.reduceat(bid, g), np.minimum.reduceat(bid, g), bid[e - 1], e - g, [round(q) for q in mean.tolist()], ask[g], np.maximum.reduceat(ask, g)])
    say(f"[tick] {len(F)} ไฟล์ชั่วโมง · ตัด tick เสีย {cut}"); return np.concatenate(rows)


def against_ticks(B, folder, say=print):
    """M1 ที่ให้มาต้องเท่าที่สร้างจาก tick ทุกแท่งทุกช่อง · ช่วงวัน UTC = วันแรกถึงวันสุดท้ายของ M1 (แท่งนอกช่วงของ M1 ไม่เทียบ)"""
    T = bars_from_ticks(folder, int(B["m"][0] // 1440) - 1, int(B["m"][-1] // 1440), say); T = T[(T[:, 0] >= B["m"][0]) & (T[:, 0] <= B["m"][-1])]; M = np.c_[B["m"], B["o"], B["h"], B["l"], B["c"], B["n"], B["s"], B["ao"], B["ah"]]
    if len(T) != len(M) or not np.array_equal(T[:, 0], M[:, 0]): stop(f"นาทีที่มีแท่งไม่ตรงกับ tick: M1 {len(M)} · tick {len(T)} · ต่าง {len(np.setxor1d(T[:, 0], M[:, 0]))}")
    d = np.abs(T - M).max(0)
    if d.max() > 1e-6: stop(f"ค่าไม่ตรงกับ tick · ค่าต่างสูงสุดต่อช่อง {d.round(4).tolist()}")
    say(f"[tick] M1 ตรงกับ tick ดิบทุกช่อง {len(M)} แท่ง")


# ---------- main ----------
def options(a):
    o = dict(span=["2003-05-05", "2010-12-31"], year0=None, first=None, ticks=None, bid=False, dump=None, flips=200000, seed=77001, tickcsv=None, files=[]); i = 0
    while i < len(a):
        k = a[i]
        if k == "--span": o["span"] = a[i + 1:i + 3]; i += 3
        elif k == "--bid-only": o["bid"] = True; i += 1
        elif k in ("--year0", "--flips", "--seed"): o[k[2:]] = int(a[i + 1]); i += 2
        elif k in ("--first", "--ticks", "--dump", "--tickcsv"): o[k[2:]] = a[i + 1]; i += 2
        elif k.startswith("--"): stop(f"ไม่รู้จัก {k}")
        else: o["files"].append(k); i += 1
    if len(o["files"]) < 2: stop("ต้องให้ไฟล์ผล (หรือ none) และ M1 อย่างน้อยหนึ่งไฟล์")
    return o


def opened(B, path, name):
    """ข้อมูลก่อนปี 2011 คำนวณได้เฉพาะหลังตัวรันเปิดผลแล้ว"""
    if year_of(B["m"][:1] // 1440)[0] >= 2011: return
    if path == "none" or not os.path.isfile(path) or f"\nVERDICT {name} " not in open(path, encoding="utf-8").read(): stop(f"มีข้อมูลก่อนปี 2011 แต่ยังไม่มีไฟล์ผลที่เปิดแล้วของ {name}")


def setup(a, name):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    o = options(a); B = read_m1(o["files"][1:], o["bid"]); opened(B, o["files"][0], name)
    if o["ticks"]: against_ticks(B, o["ticks"])
    days = day_table(B)
    if o["first"]: days = [x for x in days if x["d"] >= dnum(o["first"])]
    if not days: stop("ไม่มีวันที่ใช้ได้")
    return o, B, days, ["bid"] if o["bid"] else ["ask", "bid"]


def main(a):
    t0 = time.time(); o, B, days, rules = setup(a, "DE2"); pos, pay = hourly(B, days, rules); R = np.array([x["R"] for x in days]); d = np.array([x["d"] for x in days]); yr = year_of(d); Z = score(pos); y0 = o["year0"] or first_year(B, days, ~np.isnan(pos), o["span"])[0]; m = yr >= y0
    if o["dump"]: np.savez(o["dump"], d=d, R=R, pos=pos, Z=Z, y0=y0, **{"pay_" + r: v for r, v in pay.items()})
    n = {int(y): np.median(np.unique(B["m"][year_of(B["m"] // 1440) == y] // 1440, return_counts=True)[1]) for y in np.unique(yr[m])}
    S = summary(Z[m], pay[rules[0]][m], R[m], yr[m]); p, se = flip_p(S["T"], True, o["flips"], o["seed"])
    print(f"[DE-2 คำนวณซ้ำ · exit {rules[0]}] ปี {y0} ขึ้นไป · วัน {S['days']} · วันที่มีคะแนน {S['scored']} · เหตุการณ์ {S['events']} · t {S['t']:+.4f} · p ด้านเดียว {p:.5f} (se {se:.5f}) · corr {S['corr']:+.5f} · {'ผ่าน' if p <= .05 else 'ไม่ผ่าน'}")
    print("รายปี: " + " · ".join(f"{y} {v:+.3f}" for y, v in S["by"].items()) + "\nแท่งต่อวัน (มัธยฐาน): " + " · ".join(f"{y} {v:.0f}" for y, v in n.items()))
    print(f"เหตุการณ์ที่แท่งสัญญาณเป็นแท่งสุดท้ายของวัน (ทุกปีในไฟล์): {len(NOHOLD)} {NOHOLD[:20]}")
    if len(rules) > 1: print(f"ด้วย exit เดิม (รายงานอย่างเดียว): t {summary(Z[m], pay['bid'][m], R[m], yr[m])['t']:+.4f}")
    if abs(p - .05) < 4 * se: print("คำเตือน: p อยู่ใกล้ 0.05 ในระยะความคลาดเคลื่อนของการสุ่ม")
    if p <= .05: k = S["trades"]; a1, b1 = mean_t(S["net"]), mean_t(S["net"] - S["hold"]); print(f"เกณฑ์รอง: ไม้ {k} · สุทธิ {S['net'].sum() / k:+.5f} R/ไม้ t {a1:+.4f} · ลบถือ long {(S['net'] - S['hold']).sum() / k:+.5f} R/ไม้ t {b1:+.4f} · {'ผ่าน' if min(a1, b1) > 1.645 else 'ไม่ผ่าน'}\nสุทธิรายปี: " + " · ".join(f"{y} {v:+.3f}" for y, v in S["net_by"].items()))
    else: print("เกณฑ์รองไม่คำนวณ เพราะเกณฑ์หลักไม่ผ่าน")
    print(f"เวลา {time.time() - t0:.0f} วินาที"); return 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]) if len(sys.argv) > 2 else print(__doc__) or 2)
