#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""de2_data — card DE-2: ดาวน์โหลด tick XAUUSD ของ Dukascopy (ฟรี · UTC) แล้วแปลงเป็น M1 ด้วยเลขแบบเดียวกับ Gloo/Scripts/ticks_to_m1.py
ต่างจากตัวเดิม: ชั่วโมงที่ไม่มีไฟล์ (404 หรือไฟล์ว่าง) กับชั่วโมงที่ดึงไม่สำเร็จ แยกกันเสมอ · มีชั่วโมงที่ล้มเหลวแม้หนึ่ง = exit 1 และ m1 ไม่ยอมทำงาน
usage: de2_data.py --selftest | fetch <dir> <วันแรก> <วันสุดท้าย> [วินาทีระหว่างคำขอ] | again <เหมือน fetch> | spikes <dir> <YYYY-MM-DD_HH…> | m1 <dir> <out.csv> <วันแรก> <วันสุดท้าย> | same <m1.csv> <m1 เดิม.csv> | wild <m1.csv…>
fetch เก็บไฟล์ดิบรายชั่วโมง รันซ้ำ = ทำต่อเฉพาะที่ยังไม่มี · วันที่เป็น UTC รวมวันสุดท้าย · ชั่วโมงที่ขอ = ชุดเดียวกับข้อมูล 2011–2026 (จันทร์–ศุกร์ และอาทิตย์ตั้งแต่ 22:00)
again = ถามชั่วโมงที่ไม่มีไฟล์ซ้ำในวันอื่น (UTC) · m1 ต้องการคำตอบ "ไม่มี" สองวัน · spikes = ดึงชั่วโมงที่ระบุแล้วนับ tick ที่ broken() จะตัด
wild = นับแท่งที่ยื่นออกเกิน 0.5 ของกรอบวันแล้วกลับ ต่อปี (รายงาน ไม่ตัด) · exit 1 เมื่อปีใดเกิน 5 เท่าของค่าเฉลี่ย 2012–2020 = ต้องตรวจ tick ดิบก่อนไปต่อ"""
import http.client, json, lzma, os, sys, time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import numpy as np
URL = "/datafeed/XAUUSD/{:%Y}/{:02d}/{:%d}/{:%H}h_ticks.bi5"; HOST = "datafeed.dukascopy.com"; EET = ZoneInfo("EET"); REC = np.dtype([("ms", ">u4"), ("ask", ">u4"), ("bid", ">u4"), ("av", ">f4"), ("bv", ">f4")]); TRIES = 6; RUN, FAR, NEAR = 3, .005, .0025; WILD = {1: 9, 2: 23, 3: 40}          # 5 × (16, 41, 72 แท่ง ÷ 9 ปี)


def hours(a, b):
    t, end = datetime.strptime(a, "%Y-%m-%d"), datetime.strptime(b, "%Y-%m-%d") + timedelta(days=1); out = []
    while t < end: out += [t] if t.weekday() < 5 or (t.weekday() == 6 and t.hour >= 22) else []; t += timedelta(hours=1)
    return out


ASKGAP = {"แท่ง>10%": 354, "แท่ง>25%": 1, "แท่ง>50%": 0, "วัน": 0}          # เพดานต่อปีของ asks() = ห้าเท่าของค่าเฉลี่ยต่อปีใน SEARCH 2012–2020 (กติกาเดียวกับ WILD · Research/find/ask_gate_search.py)


def path(d, t): return os.path.join(d, f"{t:%Y}", f"{t:%m%d_%H}")


class Slow(Exception):
    """server ขอให้ช้าลง (429 หรือ 503) · args[0] = วินาทีที่ขอให้รอ"""


class Site:
    """การเชื่อมต่อเดียวใช้ซ้ำ ทีละคำขอ เว้นอย่างน้อย gap วินาที → (status, bytes) · 404 คืนสถานะ อย่างอื่นที่ไม่ใช่ 200 โยนออก"""
    def __init__(self, gap): self.gap, self.last, self.c = gap, 0., None

    def __call__(self, url):
        time.sleep(max(0., self.last + self.gap - time.time())); self.last = time.time()
        try:
            self.c = self.c or http.client.HTTPSConnection(HOST, timeout=30); self.c.request("GET", url, headers={"User-Agent": "python-http.client"}); r = self.c.getresponse(); body = r.read()          # ขาดท้าย = IncompleteRead
        except Exception:
            if self.c: self.c.close()
            self.c = None; raise
        if r.status in (429, 503): w = r.headers.get("Retry-After") or ""; raise Slow(int(w) if w.isdigit() else 0)
        if r.status not in (200, 404): raise OSError(f"HTTP {r.status}")
        return r.status, body if r.status == 200 else b""


def decode(b):
    if not b: return np.empty(0, REC)
    raw = lzma.decompress(b)
    if len(raw) % 20: raise ValueError(f"ความยาว {len(raw)} ไม่ลงตัว 20")
    k = np.frombuffer(raw, REC)
    if len(k) and (k["ms"].max() >= 3600000 or (np.diff(k["ms"].astype(np.int64)) < 0).any()): raise ValueError("เวลาใน tick เกินชั่วโมงหรือไม่เรียง")
    return k


def broken(k):
    """tick ที่ถือว่าเสีย: bid ≤ 0 หรือ bid > ask · หรือกลุ่ม ≤ RUN tick ที่ bid หรือ ask ห่างจากทั้ง tick ก่อนและหลังกลุ่ม > FAR ทางเดียวกัน ขณะที่ก่อนและหลังต่างกัน ≤ NEAR
    การเคลื่อนจริงที่กลับเร็วมี tick มากกว่านี้ จึงไม่ถูกตัด · m1 ส่ง tick ท้ายชั่วโมงก่อนและต้นชั่วโมงถัดไปมาด้วย ขอบชั่วโมงจึงถูกตรวจ"""
    b, a = k["bid"].astype(float), k["ask"].astype(float); x = (b <= 0) | (b > a); g = np.flatnonzero(~x)
    for v in (b[g], a[g]):
        hit = np.zeros(len(v), bool)
        for n in range(1, RUN + 1):
            if len(v) < n + 2: break
            p, q = v[:-n - 1], v[n + 1:]; W = np.lib.stride_tricks.sliding_window_view(v, n)[1:-1]; f = (np.abs(p / q - 1) <= NEAR) & ((W.min(1) > np.maximum(p, q) * (1 + FAR)) | (W.max(1) < np.minimum(p, q) * (1 - FAR)))
            for i in np.flatnonzero(f): hit[i + 1:i + 1 + n] = True
        x[g[hit]] = True
    return x


def one(d, t, get, wait, again=False):
    """ดึงหนึ่งชั่วโมง → "มี" "ว่าง" "404" หรือ "ล้มเหลว …" · ไฟล์ที่ถอดไม่ได้นับเป็นล้มเหลว ไม่เก็บ"""
    p = path(d, t); os.makedirs(os.path.dirname(p), exist_ok=True)
    if os.path.exists(p + ".bi5"): return "มี"
    old = open(p + ".none", encoding="utf-8").read().split() if os.path.exists(p + ".none") else []; today = f"{datetime.now(timezone.utc):%Y-%m-%d}"
    if old and (not again or old[-1] == today or len(old) > 2): return " ".join(old)
    for i in range(TRIES):
        try: code, b = get(URL.format(t, t.month - 1, t, t)); n = len(decode(b)); break
        except Exception as e:
            err = f"{type(e).__name__}: {e}"
            if i < TRIES - 1: time.sleep(max(wait * 2 ** i * (4 if isinstance(e, Slow) else 1), e.args[0] if isinstance(e, Slow) else 0))
    else: return "ล้มเหลว " + err[:120]
    s = "มี" if n else " ".join((old or ["404" if code == 404 else "ว่าง"]) + [today]); q = p + (".bi5" if n else ".none")
    with open(q + ".part", "wb") as f: f.write(b if n else s.encode())
    os.replace(q + ".part", q)
    if n and old: os.remove(p + ".none"); print(f"{t:%Y-%m-%d %H} ครั้งแรกไม่มี ครั้งนี้มี", flush=True)
    return s


def fetch(d, a, b, gap=1., get=None, wait=5., again=False):
    T = hours(a, b); t0 = time.time(); tally = {}; get = get or Site(float(gap)); row = 0
    for i, t in enumerate(T, 1):
        s = one(d, t, get, wait, again); k = s.split()[0]; tally[k] = tally.get(k, 0) + 1; row = row + 1 if k == "ล้มเหลว" else 0
        if row: print(f"{t:%Y-%m-%d %H} {s}", flush=True)
        if row == 5: print(f"[fetch] FAIL: ล้มเหลวติดกัน 5 ชั่วโมง หยุดที่ {i}/{len(T)} · {json.dumps(tally, ensure_ascii=False)}"); return 1
        if i % 500 == 0: print(f"{i}/{len(T)} ชั่วโมง · {time.time() - t0:.0f} วิ · {json.dumps(tally, ensure_ascii=False)}", flush=True)
    bad = tally.get("ล้มเหลว", 0); print(f"[fetch] {a} ถึง {b}: {len(T)} ชั่วโมง · {json.dumps(tally, ensure_ascii=False)} · {time.time() - t0:.0f} วิ · {'FAIL' if bad else 'PASS'}"); return 1 if bad else 0


def bars(t, k):
    """tick หนึ่งชั่วโมง → แถว M1 เวลา EET (ปัดราคาเป็น 2 ตำแหน่งต่อ tick ก่อนรวม เหมือนไฟล์เดิม) · สองช่องท้าย = ask open และ ask high ของแท่ง (ใช้ตรวจ stop ฝั่ง SHORT ใน ask_exit)"""
    def cents(v): u, i = np.unique(v, return_inverse=True); return np.array([float(f"{x * .001:.2f}") for x in u.tolist()])[i]
    bid, ask = cents(k["bid"]), cents(k["ask"]); m = (k["ms"] // 60000).astype(int); g = np.flatnonzero(np.r_[True, np.diff(m) > 0]); e = np.r_[g[1:], len(m)]; sp = np.add.reduceat(np.rint((ask - bid) / .01), g) / (e - g); hi, lo = np.maximum.reduceat(bid, g), np.minimum.reduceat(bid, g); ah = np.maximum.reduceat(ask, g); w = t.replace(tzinfo=timezone.utc)
    return [f"{(w + timedelta(minutes=int(m[i]))).astimezone(EET):%Y.%m.%d\t%H:%M}:00\t{bid[i]:.2f}\t{hi[n]:.2f}\t{lo[n]:.2f}\t{bid[j - 1]:.2f}\t{j - i}\t0\t{round(float(sp[n]))}\t{ask[i]:.2f}\t{ah[n]:.2f}" for n, (i, j) in enumerate(zip(g, e))]


def m1(d, out, a, b):
    """แถว M1 ทั้งช่วง (ตัด tick เสียก่อน) + รายงานชั่วโมงที่ขาดทุกชั่วโมง · ยังไม่มีสถานะ หรือ "ไม่มี" ที่ยังไม่ได้ถามซ้ำอีกวัน = หยุด"""
    T = hours(a, b); miss = [t for t in T if not os.path.exists(path(d, t) + ".bi5") and not os.path.exists(path(d, t) + ".none")]
    if miss: print(f"[m1] FAIL: ขาด {len(miss)} ชั่วโมง เริ่มที่ {miss[0]:%Y-%m-%d %H}"); return 1
    once = [t for t in T if os.path.exists(path(d, t) + ".none") and len(open(path(d, t) + ".none", encoding="utf-8").read().split()) < 3]
    if once: print(f"[m1] FAIL: {len(once)} ชั่วโมงตอบว่าไม่มีเพียงวันเดียว ต้อง again ในวันอื่น"); return 1
    n = 0; none = {}; cut = {}; long = []; got = [t for t in T if os.path.exists(path(d, t) + ".bi5")]; raw = lambda i: decode(open(path(d, got[i]) + ".bi5", "rb").read()) if 0 <= i < len(got) else np.empty(0, REC); a, b = np.empty(0, REC), raw(0); i = -1; H = RUN + 1
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for t in T:
            if i + 1 < len(got) and got[i + 1] == t:
                i += 1; k, b = b, raw(i + 1); q = min(len(a), H); x = broken(np.concatenate([a[-H:], k, b[:H]]))[q:q + len(k)]; a = np.concatenate([a[-H:], k])[-H:]; L = bars(t, k[~x]) if (~x).any() else []; n += len(L); f.write("".join(r + "\n" for r in L)); cut.update({f"{t:%Y-%m-%d_%H}": int(x.sum())} if x.any() else {}); long += [f"{t:%Y-%m-%d_%H}"] if x.any() and lasting(k["ms"].astype(int), x) > 60000 else []
            else: none.setdefault(f"{t:%Y-%m-%d}", []).append(t.hour)
    full = [x for x, h in none.items() if len(h) == 24]; part = {x: h for x, h in none.items() if x not in full}
    yr = {}; [yr.update({h[:4]: yr.get(h[:4], 0) + v}) for h, v in cut.items()]; print(f"[m1] {n} แท่ง · ตัด tick เสีย {sum(cut.values())} ใน {len(cut)} ชั่วโมง · รายปี {yr} · ชั่วโมงที่กลุ่มเสียกินเวลาเกิน 1 นาที {long}: {cut}\nวันที่ไม่มี tick ทั้งวัน {len(full)}: {full}\nวันที่ขาดบางชั่วโมง (UTC) {len(part)}: {part}"); return 0


def lasting(ms, x):
    """เวลาที่ยาวที่สุด (มิลลิวินาที) จาก tick ดีก่อนกลุ่มที่ตัดถึง tick ดีหลังกลุ่ม ในชั่วโมงนั้น"""
    g = np.flatnonzero(~x); return int(max(((ms[j] - ms[i]) for i, j in zip(g[:-1], g[1:]) if j - i > 1), default=0))


def jump(t, o, h, l, c, k):
    """ขนาดที่ช่วง k แท่งยื่นออกจากทั้ง close ก่อนหน้าและ open ถัดไป ÷ มัธยฐานกรอบ 14 วันก่อน (สูตรเดียวกับ Research/find/de2_gate_search.py)"""
    _u, f, inv = np.unique(t // 1440, return_index=True, return_inverse=True); r = np.maximum.reduceat(h, f) - np.minimum.reduceat(l, f); M = np.array([np.median(r[max(0, i - 14):i]) if i else np.nan for i in range(len(f))])[inv]; sh = lambda v, j: np.r_[v[j:], np.full(j, np.nan)]; H, Q = np.max([sh(h, j) for j in range(k)], 0), np.min([sh(l, j) for j in range(k)], 0); a, b = np.r_[np.nan, c[:-1]], sh(o, k); ok = np.r_[False, np.diff(t) <= 5] & np.r_[t[k:] - t[:-k] <= 5 + k, np.zeros(k, bool)]; return np.where(ok, np.fmax(H - np.fmax(a, b), np.fmin(a, b) - Q) / M, 0)


def asks(t, h, l, ah):
    """ask ที่ทำให้ SHORT โดน stop ผิดปกติ (g = ask high − bid high · M = มัธยฐานกรอบ 14 วันก่อน) → แท่งที่ g เกินมัธยฐานของวันมากกว่า 10%, 25% และ 50% ของ M · วันที่มัธยฐานของ g เกิน 10% ของ M (ทำเครื่องหมายที่แท่งแรกของวัน)"""
    _u, f, inv = np.unique(t // 1440, return_index=True, return_inverse=True); r = np.maximum.reduceat(h, f) - np.minimum.reduceat(l, f); M = np.array([np.median(r[max(0, i - 14):i]) if i else np.nan for i in range(len(f))]); g = ah - h; m = np.array([np.median(v) for v in np.split(g, f[1:])]); x = np.nan_to_num((g - m[inv]) / M[inv]); d = np.zeros(len(t), bool); d[f] = np.nan_to_num(m / M) > .1; return dict(zip(ASKGAP, (x > .1, x > .25, x > .5, d)))


def wild(files):
    L = [r.split("\t") for f in files for r in open(f, encoding="utf-8").read().splitlines()]; t = np.array([p[0].replace(".", "-") + "T" + p[1][:5] for p in L], "M8[m]").astype(np.int64); o, h, l, c = np.array([[float(v) for v in p[2:6]] for p in L]).T; yr = t.astype("M8[m]").astype("M8[Y]").astype(int) + 1970; N = {k: np.nan_to_num(jump(t, o, h, l, c, k)) > .5 for k in WILD}; over = 0; w = {len(p) for p in L}
    if w == {11}: G = asks(t, h, l, np.array([float(p[10]) for p in L]))
    elif w == {9}: G = {}; print("[wild] ไฟล์ไม่มี ask: ไม่ได้ตรวจ ask")
    else: raise SystemExit(f"[wild] STOP: จำนวนช่องต่อแถวไม่เท่ากัน {sorted(w)}")
    show = lambda v, y: " ".join(str(q.astype("M8[m]")) for q in t[v & (yr == y)][:20])
    for y in np.unique(yr): n = {k: int(v[yr == y].sum()) for k, v in N.items()}; q = {k: int(v[yr == y].sum()) for k, v in G.items()}; z, w = [k for k in WILD if n[k] > WILD[k]], [k for k in q if q[k] > ASKGAP[k]]; over += bool(z or w); print(f"{y}: " + " · ".join(f"{k} แท่ง {v}" for k, v in n.items()) + "".join(f" · ask {k} {v}" for k, v in q.items()) + (" ✗ เกินเพดาน " + show(N[1], y) if z else "") + "".join(f" ✗ ask {k} เกินเพดาน {show(G[k], y)}" for k in w))
    print(f"[wild] {'FAIL' if over else 'PASS'} · รวม {[int(v.sum()) for v in N.values()]}"); return 1 if over else 0


def spikes(d, names, get=None):
    get = get or Site(1.); tot = 0
    for s in names:
        t = datetime.strptime(s, "%Y-%m-%d_%H"); r = one(d, t, get, 5.); k = decode(open(path(d, t) + ".bi5", "rb").read()) if r == "มี" else np.empty(0, REC); x = broken(k); tot += int(x.sum()); lo, hi = (k["bid"].min() * .001, k["bid"].max() * .001) if len(k) else (0, 0); print(f"{s} {r} tick {len(k)} ต่ำสุด {lo:.2f} สูงสุด {hi:.2f} ตัด {int(x.sum())}" + "".join(f" [{v['ms'] / 60000:.2f} นาที bid {v['bid'] * .001:.2f} ask {v['ask'] * .001:.2f}]" for v in k[x][:4]), flush=True)
    print(f"[spikes] {len(names)} ชั่วโมง · ตัดรวม {tot} tick"); return 0


def same(new, old):
    """ทุกแท่งในช่วงของไฟล์ใหม่ต้องตรงกับไฟล์เดิมทุกตัวอักษร (เก้าช่องแรก · ไฟล์เดิมไม่มี ask)"""
    rd = lambda p: {r[:16]: "\t".join(r.split("\t")[:9]) for r in open(p, encoding="utf-8").read().splitlines()}; A, B = rd(new), rd(old); lo, hi = min(A), max(A); B = {k: v for k, v in B.items() if lo <= k <= hi}; diff = [k for k in A.keys() & B.keys() if A[k] != B[k]]
    print(f"[same] ใหม่ {len(A)} · เดิมในช่วงเดียวกัน {len(B)} · มีฝั่งเดียว {len(A.keys() ^ B.keys())} · ค่าไม่ตรง {len(diff)}"); [print(A[k], "|", B[k]) for k in sorted(diff)[:5]]; return 1 if diff or A.keys() ^ B.keys() or not A else 0


def selftest():
    import tempfile
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    pack = lambda R: lzma.compress(np.array(R, REC).tobytes(), format=lzma.FORMAT_ALONE); tick = pack([(500, 1570065, 1569085, 1, 1), (59999, 1570000, 1569500, 1, 1), (60000, 1569900, 1569000, 1, 1), (3599999, 1569000, 1568000, 1, 1)]); calls = {}
    def fake(url):
        n = calls[url] = calls.get(url, 0) + 1
        if "/03h" in url: return 404, b""
        if "/04h" in url: return 200, b""
        if "/05h" in url and n < 3: raise OSError("503")
        if "/06h" in url and fake.down: raise Slow(0)
        if "/07h" in url and n == 1: return 200, tick[:-9]
        return 200, tick
    fake.down = True; H = hours("2012-03-23", "2012-03-26"); ok("ชั่วโมงที่ขอ: ศุกร์ 24 · เสาร์ 0 · อาทิตย์ 2 · จันทร์ 24", [sum(t.weekday() == w for t in H) for w in (4, 5, 6, 0)] == [24, 0, 2, 24]); ok("เดือนใน URL เริ่มที่ 0", URL.format(H[0], H[0].month - 1, H[0], H[0]).endswith("XAUUSD/2012/02/23/00h_ticks.bi5"))
    with tempfile.TemporaryDirectory() as d:
        r1 = fetch(d, "2012-03-23", "2012-03-23", 0., fake, 0.); ok("ชั่วโมงที่ล้มเหลวถาวร → exit 1 และ m1 ไม่ทำงาน", r1 == 1 and m1(d, os.path.join(d, "x.csv"), "2012-03-23", "2012-03-23") == 1); t = H[0]; ex = lambda h, s: os.path.exists(path(d, t.replace(hour=h)) + s); ok("404 และไฟล์ว่าง = ไม่มีข้อมูล · ลองซ้ำแล้วได้ = มี · ไฟล์ขาดท้ายถูกดึงใหม่", ex(3, ".none") and ex(4, ".none") and ex(5, ".bi5") and ex(7, ".bi5") and not ex(6, ".bi5") and not ex(6, ".none"))
        fake.down = False; before = dict(calls); r2 = fetch(d, "2012-03-23", "2012-03-23", 0., fake, 0.); ok("รันซ้ำดึงเฉพาะชั่วโมงที่ล้มเหลว", r2 == 0 and [u for u in calls if calls[u] != before[u]] == [u for u in calls if "/06h" in u]); r0 = m1(d, os.path.join(d, "x.csv"), "2012-03-23", "2012-03-23"); ok("ตอบว่าไม่มีเพียงวันเดียว → m1 ไม่ทำงาน", r0 == 1)
        for h in (3, 4): q = path(d, t.replace(hour=h)) + ".none"; w = open(q, encoding="utf-8").read().split(); open(q, "w", encoding="utf-8").write(w[0] + " 2000-01-01")
        fetch(d, "2012-03-23", "2012-03-23", 0., fake, 0., True); r3 = m1(d, os.path.join(d, "x.csv"), "2012-03-23", "2012-03-23"); L = open(os.path.join(d, "x.csv"), encoding="utf-8").read().splitlines(); b1, a1, b2 = (float(f"{v * .001:.2f}") for v in (1569085, 1570065, 1569500)); ok("แท่ง: เวลา EET ฤดูหนาว +2 · ปัดต่อ tick · spread เฉลี่ย · 22 ชม. × 3 แท่ง", r3 == 0 and len(L) == 66 and L[0] == f"2012.03.23\t02:00:00\t{b1:.2f}\t1569.50\t{b1:.2f}\t{b2:.2f}\t2\t0\t{round((round((a1 - b1) / .01) + 50) / 2)}\t{a1:.2f}\t{a1:.2f}")
        ok("same จับค่าที่ต่างได้", same(os.path.join(d, "x.csv"), os.path.join(d, "x.csv")) == 0); open(os.path.join(d, "y.csv"), "w", encoding="utf-8").write("\n".join([L[0].replace("\t0\t", "\t0\t9", 1)] + L[1:-1]) + "\n"); ok("same ไม่ผ่านเมื่อค่าหรือจำนวนแท่งต่าง", same(os.path.join(d, "x.csv"), os.path.join(d, "y.csv")) == 1)
        q = path(d, t.replace(hour=3)) + ".none"; open(q, "w", encoding="utf-8").write("404 2000-01-01"); r = one(d, t.replace(hour=3), lambda u: (200, tick), 0., True); ok("ถามซ้ำแล้วมีข้อมูล = ใช้ค่าใหม่", r == "มี" and ex(3, ".bi5") and not os.path.exists(q))
    v = np.full(40, 400000); w = v.copy(); w[10] = 350000; w[20:23] = 404000; w[30:34] = 404000; K = np.zeros(40, REC); K["ms"] = np.arange(40) * 1000; K["bid"] = w; K["ask"] = v + 500; K["ask"][30:34] += 4000; K["ask"][20:23] += 4000; K["bid"][5] = 401000; ok("broken: ตัดกลุ่ม 1 และ 3 tick กับ bid > ask · ไม่ตัดกลุ่ม 4 tick", np.flatnonzero(broken(K)).tolist() == [5, 10, 20, 21, 22])
    with tempfile.TemporaryDirectory() as d:
        def put(h, B): q = path(d, datetime(2012, 3, 23, h)); os.makedirs(os.path.dirname(q), exist_ok=True); open(q + ".bi5", "wb").write(pack([(j * 1000, v + 500, v, 1, 1) for j, v in enumerate(B)]))
        for h in range(24): put(h, [400000] * 6)
        put(5, [400000] * 4 + [360000] * 2); put(6, [360000] + [400000] * 5); put(9, [360000, 400000]); m1(d, os.path.join(d, "e.csv"), "2012-03-23", "2012-03-23"); E = [r.split("\t") for r in open(os.path.join(d, "e.csv"), encoding="utf-8").read().splitlines()]; ok("tick เสียที่ขอบชั่วโมงและคร่อมสองชั่วโมงถูกตัด", len(E) == 24 and all(r[4] == "400.00" for r in E) and [int(E[h][6]) for h in (5, 6, 9)] == [4, 5, 1])
    N = 40 * 1200; T_ = np.concatenate([np.arange(1200) + 60 + 1440 * (15000 + q) for q in range(40)]); C = 400 + np.tile(2 * np.sin(np.arange(1200) / 190), 40); hi, lo = C + .1, C - .1; lo[30 * 1200 + 500] -= 3; J = [np.nan_to_num(jump(T_, C, hi, lo, C, q)) > .5 for q in (1, 2, 3)]; ok("jump: เจอเฉพาะแท่งที่ใส่", [int(q.sum()) for q in J] == [1, 2, 3] and J[0][30 * 1200 + 500])
    s = bars(datetime(2012, 3, 25, 0), decode(tick))[0][:16], bars(datetime(2012, 3, 25, 1), decode(tick))[0][:16]; ok("เปลี่ยนเวลายุโรป 01:00 UTC วันอาทิตย์สุดท้ายของมีนาคม", s == ("2012.03.25\t02:00", "2012.03.25\t04:00")); 
    with tempfile.TemporaryDirectory() as d:
        def dead(url): dead.n += 1; raise OSError("ตัด")
        dead.n = 0; ok("ล้มเหลวติดกัน 5 ชั่วโมง = หยุด ไม่ยิงต่อ", fetch(d, "2012-03-23", "2012-03-23", 0., dead, 0.) == 1 and dead.n == 5 * TRIES)
    k = np.zeros(4, REC); k["ms"] = [0, 1000, 2000, 60000]; k["bid"] = [1500000, 1500100, 1499900, 1500000]; k["ask"] = [1500300, 1500900, 1500200, 1500400]; ok("bars: ask open = tick แรก · ask high = สูงสุดของนาที แม้ไม่ใช่ tick แรก", [v.split("\t")[9:] for v in bars(datetime(2012, 1, 3, 10), k)] == [["1500.30", "1500.90"], ["1500.40", "1500.40"]])
    n = 1440 * 3; T = np.arange(n) + 1440 * 13000; O = 400 + np.sin(np.arange(n) / 50); W = np.c_[O, O + .1, O - .1, O]
    def asky(add, cols=11):
        A = O + .2 + add
        with tempfile.TemporaryDirectory() as q:
            p = os.path.join(q, "a.csv"); s = np.datetime_as_string(T.astype("M8[m]")); open(p, "w", encoding="utf-8").write("".join("\t".join([u[:10].replace("-", "."), u[11:16] + ":00"] + [f"{v:.4f}" for v in w] + ["5", "0", "30", f"{a - .1:.4f}", f"{a:.4f}"][:cols - 6]) + "\n" for u, w, a in zip(s, W, A))); return wild([p])
    def put(k, v, day=2): x = np.zeros(n); x[1440 * day + np.arange(k)] = v; return x
    keep = dict(ASKGAP); ASKGAP.update({"แท่ง>10%": 100, "แท่ง>25%": 10, "แท่ง>50%": 3, "วัน": 0}); v = [asky(put(100, .5)), asky(put(101, .5)), asky(put(3, 2.)), asky(put(4, 2.)), asky(put(1440, .5)), asky(put(101, .5), 9), asky(put(10, .8)), asky(put(11, .8))]; ASKGAP.update(keep); ok("wild: ask เกินเพดานหนึ่งแท่ง (10%, 25% และ 50%) หรือกว้างทั้งวันหนึ่งวัน = ไม่ผ่าน · เท่าเพดาน = ผ่าน · ไฟล์ไม่มี ask = ไม่ตรวจ และบอก", v == [0, 1, 0, 1, 1, 0, 0, 1])
    print(f"[de2_data] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "fetch" and len(f) in (3, 4): return fetch(*f)
    if m == "again" and len(f) in (3, 4): return fetch(*f, again=True)
    if m == "spikes" and len(f) >= 2: return spikes(f[0], f[1:])
    if m == "m1" and len(f) == 4: return m1(*f)
    if m == "wild" and f: return wild(f)
    if m == "same" and len(f) == 2: return same(*f)
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
