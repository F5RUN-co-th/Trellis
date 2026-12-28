"""r29 ตัวรัน: ช่องทั้งหมด → ตารางผลทุกสูตร → ระบบรวม A และ B · กติกาอยู่ใน ../r29_plan.md และ defs.py
usage: run29.py --selftest | --judge | --nofuture | world <seed> <ไม่มีผล|ฝัง> [quick]     (ราคาจำลอง · quick = ไม่รวมวิธีเรียน)
คำสั่งเปิดทองจริงยังไม่มีในไฟล์นี้ จนกว่า Engineer ผ่านและตรึง sha"""
import os, re, sys, tempfile, time
from types import SimpleNamespace
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..", "Scripts")]
import defs as F, core, learn as L, sig_bars, sig_clock, sig_in1, trades as T, market as K
import goal_measure as GOAL
from scipy import stats
DAY, PRICE, END, WAIT = 1440, K.PRICE, F.END, 15                                                    # WAIT: คำสั่งรอหมดอายุเมื่อถึงการตัดสินใจรอบถัดไป (ได้ไม้ในแท่งที่ 0–13)
SEEN = {"DE-1": 79, "NL-1": 219, "EV-1": 14, "EV-2": 2, "AL-1": 420, "NL-2": 459, "MS-1": 204, "XA-1": 12, "SV-1": 6, "LG-1": 18, "FL-1": 36, "TK-1": 12, "DB-1": 9, "IN-2": 12, "MA-1": 108}      # ช่องบอกทิศที่เคยเปิดบนทอง 2012–2020 (LEDGER)
PRIOR = {"I": 2867, "O": sum(SEEN.values())}                                                         # I = IN-1
APART = {272: 2019, 275: 2019, 276: 2018.5}                                                          # แถวที่ทิศเลือกจากช่วงที่ทับกัน: ปีที่ไม่ทับเริ่มเมื่อไร
SHARE = {"I": .02, "O": .02, "S": .01}


class World:
    def __init__(self, t, P, V, sp, hours, other, cal, slip=None): self.t, self.P, self.V, self.other, self.cal = t, P, V, other, cal; self.desk = T.Desk(t, P, sp, hours, slip); self.hours = np.asarray(hours); self.mult = K.times(t, sp)[0]; self.cap = sig_bars.Cap(t); self.lp = np.log(P[0]); self.news = [np.array(sorted(x)) for x in cal["news"]]; b = np.r_[0, np.flatnonzero(np.diff(t) >= DAY) + 1]; self.fresh = t - t[b[np.searchsorted(b, np.arange(len(t)), "right") - 1]] < 60; self.op = None      # fresh = ชั่วโมงแรกของสัปดาห์ (หรือหลังตลาดหยุดเกินหนึ่งวัน)
    def seen(self, a, z, first):
        """สัดส่วนโอกาส (นิยาม IN-1) ที่ถือหรือเข้าไม้ในช่วงโอกาสนั้น"""
        if self.op is None: import in1_system as I1; k = self.t < year0(2021); self.op = np.array([y[:2] for y in I1.chances(self.t[k], np.vstack([self.P, self.V])[:, k], [], start=year0(2012))], np.int64).reshape(-1, 2)
        p = self.op[self.op[:, 0] >= year0(first)]
        if not len(p) or not len(a): return 0.
        b = np.searchsorted(a, p[:, 1]) - 1; return float(((b >= 0) & (z[np.maximum(b, 0)] > p[:, 0])).mean())


def cells(w, learners=(), names=None):
    """→ [dict(id, row, name, pool, learn, dec, s, out, kind)] ลำดับตาม defs.py · s = ทิศตามสมมติฐาน"""
    C = []; last = int(w.t[-1]) + 1
    def add(row, name, dec, s, out, kind="plain", pool="O", first=2012, **k):
        dec, s, out = np.asarray(dec, np.int32), np.asarray(s, np.int8), np.asarray(out, np.int32); u = dec <= last                          # หลังแท่งสุดท้ายไม่มีราคา (คืน 31 ธ.ค. นิวยอร์กเป็นปีใหม่ของ server)
        C.append(dict(id=len(C), row=row, name=name, pool=pool, dec=dec[u], s=s[u], out=out[u], kind=kind, first=first, **k))
    for (row, var, e, sig, x), (q, s, z) in {**sig_clock.signals(w.t, w.P, w.cal), **sig_bars.signals(w.t, w.P, w.V, w.other)}.items():
        name = f"{row} · {sig} {var} · {e} · {x[0]} {x[-1]}"; tag = next(d["tag"] for d in F.A if d["rows"][0] == row and d["sig"][:12] == sig and x in d["leave"]); kind = "target" if row == 276 and str(var).startswith("stop 1%") or row == 259 and str(var).startswith("ตลาด") else "limit" if row == 259 and str(var).startswith("คำสั่งรอ") else "flip" if row == 299 else "plain"; add(row, name, q, s, z, kind, learn=row in (328, 289, 259), same=tag == "same", hold=x[1] if x[0] == "hold" else None)
    if learners:
        d = L.Data(w.t, w.P, w.V, w.other, w.cal["jobs_min"])
        for n in learners:
            row = int(n[:3]) if n != "54" else 54
            for (v, h), (q, s) in L.RUN[n](d).items():
                if h == "rule":                                                                      # นโยบาย: ไม้เริ่มเมื่อสถานะเปลี่ยน จบเมื่อเปลี่ยนอีกครั้งหรือ 16:45
                    p = s.astype(int); new = np.r_[True, (p[1:] != p[:-1]) | (np.diff(q) != 15)]; i = np.flatnonzero(new); e = np.r_[q[i[1:]], q[-1] + 15]; e = np.minimum(e, d.cap.next(q[i]) - 5); k = p[i] != 0; add(row, "255 · RL", q[i][k], p[i][k], e[k], first=2015); continue
                for top in ((.1,) if n == "54" else (.05,) if n == "251" else (.01, .001) if n == "268" else (.05, .01)):
                    p = L.pick(q, s, top); z = d.cap.next(q) if h == "END" else q + h; k = (p != 0) & d.cap.open(q) & (z <= d.cap.next(q)); add(row, f"{row} · {n} {v} · hold {h} · แรงสุด {top:.1%}", q[k], p[k], z[k], first=2013 if n == "54" else 2015, report=n == "251", same=n == "265" or v.startswith("สวน 5 นาที"))
    grid = None
    for n, q, s, f in sig_in1.signals(w.t, w.P, w.V):
        if names is not None and n not in names: continue
        k = w.cap.open(q); q, s, f = q[k], s[k], f[k]; end = w.cap.next(q)
        for row, tag, z, kind in ((235, "สัญญาณกลับ", np.minimum(f, end), "flip"), (235, "stop เลื่อน", end, "trail"), (235, "16:50", end, "plain"), (236, "hold 5", q + 5, "plain"), (236, "hold 15", q + 15, "plain"), (236, "hold 30", q + 30, "plain")): u = z <= end; add(row, f"{row} · {n} · {tag}", q[u], s[u], z[u], kind, "I", key=tag)
    return C


class Fill:
    """ผลของทุกสัญญาณของช่องหนึ่ง ฝั่งตามและฝั่งสวน · ช่องของแถว 235 236 ที่ออกแบบเดียวกันใช้ตารางร่วม"""
    def __init__(self, w): self.w, self.memo = w, {}
    def raw(self, q, z, kind, stop=True, delay=0):
        D = self.w.desk; i, j, why = D.open(q, z, delay); ok = why == 0; i, j = i[ok], j[ok]; d = T.distance(D.v[i], (self.w.cap.next(q[ok]) if kind == "flip" else D.t[j]) - D.t[i]); t = None
        if kind == "target": t = np.where(self.fixed, .005, d); d = np.where(self.fixed, .01, d)
        return ok, i, D.both(i, j, "trail" if kind == "trail" else "plain", stop, t, d), why, d
    def __call__(self, c, stop=True, delay=0):
        """→ {1: ตาม, −1: สวน} ค่าละ (แถวสัญญาณ, แท่งเข้า, ก่อนต้นทุน, $0.39, $0.28, แท่งออก, stop) , เหตุที่ไม่ได้เข้า"""
        q, s, z = c["dec"].astype(np.int64), c["s"], c["out"].astype(np.int64); self.fixed = c["row"] == 276                       # แถว 276: stop 1% เป้า 0.5%
        if c["kind"] == "limit": return self.wait(c, q, z, delay)
        if c["pool"] == "I" and c["kind"] != "flip":
            k = (c["key"], stop, delay)
            if k not in self.memo: g = np.unique(np.concatenate([np.unique((self.w.t // m + 1) * m) for m in sig_in1.Q.TFS])); g = g[self.w.cap.open(g)]; e = self.w.cap.next(g); y = g + int(c["key"][5:]) if c["key"].startswith("hold") else e; g, y = g[y <= e], y[y <= e]; self.memo[k] = (g, *self.raw(g, y, c["kind"], stop, delay))
            g, ok, i, R, why, d = self.memo[k]; a = np.searchsorted(g, q); hit = (a < len(g)) & (g[np.minimum(a, len(g) - 1)] == q); assert hit.all(), c["name"]; good = ok[a]; b = (np.cumsum(ok) - 1)[a[good]]; row = np.flatnonzero(good); i, d = i[b], d[b]; R = {v: tuple(x[b] for x in R[v]) for v in R}; why = why[a]
        else: ok, i, R, why, d = self.raw(q, z, c["kind"], stop, delay); row = np.flatnonzero(ok)
        self.dist = {1: d, -1: d}                                                                    # ระยะ stop ของผลที่เพิ่งคืน เรียงตรงกับแถว
        up = s[row] > 0; mix = lambda a, b: tuple(np.where(up, x, y) for x, y in zip(R[a], R[b])); return {1: (row, i, *mix(1, -1)), -1: (row, i, *mix(-1, 1))}, why
    def wait(self, c, q, z, delay):
        w, D = self.w, self.w.desk; b = np.searchsorted(w.t, q); out = {}
        if "edge" not in self.memo: self.memo["edge"] = tuple(fn(np.lib.stride_tricks.sliding_window_view(np.r_[np.full(59, e), y], 60), 1) for fn, e, y in ((np.min, np.inf, w.P[2]), (np.max, -np.inf, w.P[1])))
        lo, hi = self.memo["edge"]; self.dist = {}
        for v in (1, -1): p = (lo if v > 0 else hi)[b - 1]; at, px, e, mid = D.limit(q + delay, p, c["hold"], q + WAIT - 2, w.cap.next(q), v); k = np.flatnonzero((at >= 0) & (e < len(w.t)) & (e > at)); k = k[D.v[at[k]] > 0]; R = D.limited(at[k], px[k], e[k], mid[k], c["hold"], v); o = np.argsort(at[k], kind="stable"); self.dist[v] = T.distance(D.v[at[k]], c["hold"])[o]; out[v] = (k[o], at[k][o], *(x[o] for x in R))
        return out, np.zeros(len(q), int)


def clockwork(w, c, row, i, x, st):
    """→ (นาทีที่ตัดสินใจ, นาทีที่รับสัญญาณใหม่ได้, ออกช้ากว่าแผนกี่นาทีเพราะไม่มีราคา) ของแต่ละไม้ · เทียบเป็นนาที ไม่ใช่ลำดับแท่ง: แท่งหายก่อนครบเวลา = ยังถือไม้อยู่"""
    q = c["dec"][row].astype(np.int64); end = np.minimum(w.t[i] + c["hold"], w.cap.next(q)) if c["kind"] == "limit" else c["out"][row]; st = np.asarray(st) > 0; return q, np.where(st, w.t[x] + 1, np.minimum(w.t[x], end)), np.where(st, 0, np.maximum(w.t[x] - end, 0))


def single(q, free): return T.one(q, free, np.zeros(len(q), int))


def stop_here():
    """หยุดงานของตัวเองด้วยไฟล์ stop ในโฟลเดอร์ที่รัน (ห้ามใช้ signal บน .19)"""
    if os.path.exists("stop"): raise SystemExit("หยุดตามไฟล์ stop")


def year0(y): return int(np.datetime64(f"{y}-01-01", "D").astype(int)) * DAY


def crit(pool, n, df): return float(stats.t.ppf(1 - SHARE[pool] / (n + PRIOR.get(pool, 0)) / 2, df))


def table(w, C, extra=True):
    """→ ตารางผลทุกช่องสองฝั่ง, ผลรวมรายวัน (วัน × ช่อง × ฝั่ง) สำหรับน้ำหนักของระบบรวม"""
    f = Fill(w); D = w.desk; nd = len(D.days); G, N, HOLD = (np.zeros((nd, len(C), 2), np.float32) for _ in range(3)); rows = []; di = np.searchsorted(D.days, D.day); count = {p: sum(1 + c.get("learn", False) for c in C if c["pool"] == p and not c.get("report")) for p in "IO"}      # ช่องที่เรียนทิศทดสอบสามทาง จึงนับสอง
    for c in C:
        stop_here(); R, why = f(c); one = {}
        for v, side in ((1, 0), (-1, 1)):
            row, i, g, net, low, x, st = R[v]; q, free, lag = clockwork(w, c, row, i, x, st); k = single(q, free); b = di[x[k]]; G[:, c["id"], side] = np.bincount(b, g[k], nd); N[:, c["id"], side] = np.bincount(b, minlength=nd); HOLD[:, c["id"], side] = np.bincount(b, D.t[x[k]] - D.t[i[k]], nd); one[v] = i, g, net, low, x, st, q, free, lag
        ways = {"ตาม": 1, "สวน": -1}
        if c["learn"] if "learn" in c else False: ways["ทิศเรียนปีก่อนหน้า"] = 0
        for label, v in ways.items():
            way = {}
            if v: i, g, net, low, x, st, q, free, lag = one[v]; first = c["first"]
            else:                                                                                    # ทิศของปี Y = ฝั่งที่ผลเฉลี่ยก่อนต้นทุนดีกว่าในปีก่อนหน้า จากไม้ที่จบก่อนสิ้นปี
                first = 2013; use = []
                for Y in range(2013, 2021):
                    m = [one[a][1][(D.t[one[a][0]] >= year0(2012)) & (D.t[one[a][4]] < year0(Y))] for a in (1, -1)]; a = None if not len(m[0]) or not len(m[1]) else 1 if m[0].mean() >= m[1].mean() else -1
                    if a is None: continue                                                           # ยังไม่มีผลให้เรียน = ปีนั้นไม่เข้า
                    way[Y] = a; e = one[a]; k = (D.t[e[0]] >= year0(Y)) & (D.t[e[0]] < year0(Y + 1)); use.append([y[k] for y in e])
                i, g, net, low, x, st, q, free, lag = (np.concatenate(y) for y in zip(*use)) if use else (y[:0] for y in one[1])
            k = D.t[i] >= year0(first); i, g, net, low, x, st, q, free, lag = (y[k] for y in (i, g, net, low, x, st, q, free, lag)); k = single(q, free); r = dict(id=c["id"], row=c["row"], pool=c["pool"], name=c["name"], way=label, report=c.get("report", False), same=c.get("same", False), by=way, signals=len(c["dec"]), none=int((why == 1).sum()), years=2021 - first, **T.tally(D, i, g, net, low, k)); q = crit(c["pool"], count[c["pool"]], max(r["days"] - 1, 1)) if r["days"] >= 30 else np.nan
            late = lag[k] > 5; two = k[~w.fresh[i[k]]]; z = T.tally(D, i, g, net, low, two) if len(two) < len(k) else r
            r.update(week=len(k) / max((int(D.t[-1]) - year0(first)) / 10080, 1), chance=w.seen(D.t[i[k]], D.t[x[k]], first), waited=int(late.sum()), waited_max=int(lag[k].max(initial=0)), waited_net=float(net[k][late].sum()), apart=float(net[k][D.t[i[k]] >= year0(int(APART[c["row"]])) + int(APART[c["row"]] % 1 * 365) * DAY].mean()) if c["row"] in APART and len(k) else np.nan)
            r["nostop"] = bare(w, c, v, f, way)
            r.update(crit=q, lo39=min(r["net"] - q * r["se"], z["net"] - q * z["se"]) if np.isfinite(z["se"]) else -np.inf, find=(q + .84) * r["se"], hi28=r["low"] + q * r["se"], half=stats.norm.ppf(.975) * r["se"], line=core.SURVIVE * r["sd"] ** 2, stops=float((st[k] == 1).mean()) if len(k) else np.nan); rows.append(r)
        if extra: c["one"] = None
    return rows, G, N, HOLD


def bare(w, c, way, f, by):
    """กำไรสุทธิเฉลี่ยที่ $0.39 แบบไม่มี stop · stop เป็นส่วนหนึ่งของกติกา = ไม่มีค่า"""
    return np.nan if c["kind"] in ("limit", "trail") or c["row"] == 276 and c["kind"] == "target" else late(w, c, way, f, by, ((False, 0),))[0]


def late(w, c, way, f=None, by=None, ways=((True, 1), (True, 2), (False, 0))):
    """เข้าช้า 1 และ 2 นาที และแบบไม่มี stop → กำไรสุทธิเฉลี่ยที่ $0.39 · by = {ปี: ทิศที่เรียนไว้} ใช้ทิศเดิมที่เรียนตอนไม่ช้า"""
    f = f or Fill(w); out = []
    for stop, delay in ways:
        if c["kind"] in ("limit", "trail") and not stop: out.append(np.nan); continue
        R, use = f(c, stop, delay)[0], []
        if by is not None and not by and way == 0: out.append(np.nan); continue
        for a in (1, -1) if by else (way,):
            row, i, _, net, _, x, st = R[a]; q, free, _ = clockwork(w, c, row, i, x, st); t = w.desk.t[i]; k = np.isin(t.astype("M8[m]").astype("M8[Y]").astype(int) + 1970, [y for y in by if by[y] == a]) if by else t >= year0(c["first"]); use.append((q[k], free[k], net[k]))
        q, free, net = (np.concatenate(y) for y in zip(*use)); o = np.argsort(q, kind="stable"); q, free, net = q[o], free[o], net[o]; k = single(q, free); out.append(float(net[k].mean()) if len(k) else np.nan)
    return out


SAME = "มีกำไร แต่ใช้ยืนยันไม่ได้ (คำถามมาจากช่วงปีเดียวกัน)"


def verdict(r, delayed):
    """สองคำถามแรกของแผน ต่อหนึ่งทิศ · ข้อโอกาสใช้ goal_measure.py"""
    if not r["days"] >= 30: return "บอกไม่ได้ (ไม้น้อยกว่า 30 วัน)", "บอกไม่ได้"
    if r["report"]: return "รายงานแรงอย่างเดียว", "ไม่ตัดสิน"
    real = "มีกำไรจริง" if r["lo39"] > 0 and delayed > 0 else "ไม่มีกำไรทิศนี้" if r["hi28"] <= 0 else "บอกไม่ได้"
    alone = "รอดลำพัง" if real == "มีกำไรจริง" and r["lo39"] >= r["line"] else "อาจรอด (ค่าประมาณ ยังไม่หักว่าเลือกจากหลายสูตร)" if real == "มีกำไรจริง" and r["net"] - r["half"] >= r["line"] else "ไม่พอลำพัง" if r["hi28"] < r["line"] else "บอกไม่ได้"
    return SAME if real == "มีกำไรจริง" and r["same"] else real, alone


def weights(G, N, HOLD, days, C):
    """กำไรคาดต่อไม้ของแต่ละปี → {ปี: (ตาม+สวน (ช่อง × 2), เวลาถือเฉลี่ย (ช่อง × 2))}"""
    out = {}; pool = np.array([c["pool"] for c in C]); live = np.array([not c.get("report", False) for c in C])
    for Y in range(2015, 2021):
        k = (days >= year0(2012) // DAY) & (days < year0(Y) // DAY); g, n, h = G[k].astype(float), N[k].astype(float), HOLD[k].astype(float); tot = n.sum(0); dn = (n > 0).sum(0); m = g.sum(0) / np.maximum(tot, 1); se = np.sqrt(((g - n * m) ** 2).sum(0) * dn / np.maximum(dn - 1, 1)) / np.maximum(tot, 1); hold = h.sum(0) / np.maximum(tot, 1); mu = np.zeros_like(m)
        for p in "IO":
            for b in range(7):
                for v in (0, 1): q = np.flatnonzero((pool == p) & live & (np.searchsorted(core.GROUPS, hold[:, v]) == b) & (tot[:, v] > 0)); mu[q, v] = core.shrink(m[q, v] / np.maximum(se[q, v], 1e-12), dn[q, v], se[q, v]) if len(q) else 0
        out[Y] = np.maximum(mu, 0), hold
    return out


class Swing:
    """ความแกว่งคาดของไม้เป็นดอลลาร์: มากกว่าระหว่างผันผวน 24 ชม. กับการขยับนาฬิกาเดียวกัน 20 วันก่อน · ข่าวใหญ่ใช้ 12 ครั้งก่อนของข่าวชนิดนั้น"""
    def __init__(self, w): self.w, self.memo = w, {}
    def move(self, q, h, now): w = self.w; i, j = np.searchsorted(w.t, q), np.searchsorted(w.t, q + h); ok = (j < len(w.t)); i, j = np.minimum(i, len(w.t) - 1), np.minimum(j, len(w.t) - 1); return np.where(ok & (w.t[i] - q <= 5) & (w.t[j] - q - h <= 5) & (w.t[j] <= now), w.lp[j] - w.lp[i], np.nan)
    def __call__(self, now, hold):
        k = (now, int(hold))
        if k in self.memo: return self.memo[k]
        w = self.w; h = int(hold); i = min(int(np.searchsorted(w.t, now)), len(w.t) - 1); q = now - DAY * np.arange(1, 30); x = self.move(q[q + h <= now], h, now); x = x[np.isfinite(x)][:20]; sd = max(w.desk.v[i] * h ** .5, np.sqrt((x * x).mean()) if len(x) >= 10 else 0.)
        for z in w.news:
            a = np.searchsorted(z, now - 60, "left"); a = a if a < len(z) and z[a] < now + h else None
            if a is None: continue
            past = z[:a] + now - z[a]; past = past[past + h <= now][-12:]                                # เฉพาะข่าวครั้งก่อน ไม่รวมข่าวครั้งนี้ซึ่งช่วงถัดไปยังไม่เกิด
            if len(past) < 12: sd = np.inf; break
            y = self.move(past, h, now); y = y[np.isfinite(y)]; sd = max(sd, np.sqrt((y * y).mean())) if len(y) >= 10 else np.inf
        self.memo[k] = sd * PRICE; return self.memo[k]


class Overlap:
    """ความซ้ำของสองช่องในปีก่อนหน้า จากสถานะรายนาทีที่ถือจริง"""
    def __init__(self, w, C, fill): self.w, self.C, self.f, self.hold, self.memo = w, C, fill, {}, {}
    def pos(self, c, v, Y):
        k = (c, v, Y)
        if k not in self.hold:
            row, i, _, _, _, x, st = self.f(self.C[c])[0][v]; q = single(*clockwork(self.w, self.C[c], row, i, x, st)[:2]); q = q[self.w.t[x[q]] < year0(Y)]; s = self.C[c]["s"][row[q]].astype(int) * v; p = np.zeros(len(self.w.t) + 1, np.int32); np.add.at(p, i[q], s); np.add.at(p, x[q] + (st[q] > 0), -s); p = np.cumsum(p)[:-1]; assert np.abs(p).max(initial=0) <= 1; m = -len(p) % 64; bits = lambda y: np.packbits(np.r_[y, np.zeros(m, bool)]).view(np.uint64)      # หนึ่งบิตต่อนาที
            if len(self.hold) > 1500: self.hold.pop(next(iter(self.hold)))
            self.hold[k] = bits(p > 0), bits(p < 0), int(np.abs(p).sum())
        return self.hold[k]
    def __call__(self, a, va, b, vb, Y):
        k = (min((a, va), (b, vb)), max((a, va), (b, vb)), Y)
        if k not in self.memo: (p, r, n), (q, s, m) = self.pos(a, va, Y), self.pos(b, vb, Y); f = lambda x, y: int(np.bitwise_count(x & y).sum()); self.memo[k] = max(0., (f(p, q) + f(r, s) - f(p, s) - f(r, q)) / (n * m) ** .5) if n * m > 0 else 0.
        return self.memo[k]


def enter_one(w, C, fill, delay, c, t0, x, sd, side, m):
    """เข้าไม้ของช่อง c ตามที่ decide เลือก → (เข้า, ออก, ฝั่ง, ก่อนต้นทุน, $0.39, $0.28, นาทีที่ว่าง, ผลสามค่าเดิมถ้าเข้าฝั่งตรงข้าม, ระยะ stop เป็นดอลลาร์) หรือ None"""
    one = dict(C[c], dec=np.array([t0]), s=np.array([sd]), out=np.array([x])); R, _ = fill(one, True, m - t0 + delay); way = 1 if side == sd else -1; row = R[way]
    if not len(row[0]): return None
    _, en, g, net, low, ex, st = (y[0] for y in row)
    other = tuple(float(R[-way][k][0]) for k in (2, 3, 4)) if len(R[-way][0]) else tuple(map(float, (-g, -g - (g - net), -g - (g - low))))
    end = min(int(w.t[en]) + one["hold"], int(w.cap.next(np.array([t0]))[0])) if one["kind"] == "limit" else x; return int(en), int(ex), side, float(g), float(net), float(low), int(w.t[ex]) + 1 if st > 0 else min(int(w.t[ex]), int(end)), *other, float(fill.dist[way][0]) * PRICE


def blocked(c, t0, d):
    """รับสัญญาณใหม่ได้ตั้งแต่นาทีไหน และเหตุระหว่างรอ (กติกาเดียวกับ core.Book)"""
    if d: return d[6], "ถือไม้อยู่"
    return (t0 + WAIT, "มีคำสั่งรออยู่") if c["kind"] == "limit" else (-1, "")


def system(w, C, W, which, fill, swing, over, delay=0):
    """ระบบรวมปี 2015–2020 → ไม้ [(แท่งเข้า, แท่งออก, ทิศ, ก่อนต้นทุน, $0.39, $0.28, ช่อง, ผลสามค่าของฝั่งตรงข้าม, stop)], เหตุที่ไม่เข้าต่อนาที
    ตัดก่อนเรียก decide เฉพาะนาทีที่ผลรวมสูงสุดเท่าที่เป็นไปได้ยังไม่ถึงเส้น และส่งเฉพาะช่องที่แรงสุดของครอบครัว (decide เลือกตัวเดียวกันอยู่แล้ว)
    นาทีที่ตัดก่อนได้เหตุ "กำไรคาดไม่ถึงเส้น" แม้สองฝั่งเท่ากัน หรือทุกสัญญาณถูกตัดเพราะข่าวที่ประวัติไม่พอ (ไม่เปลี่ยนไม้)"""
    done, miss, free, why, busy = [], {}, -1, "", []; fam = np.array([c["row"] for c in C]); rule = np.array([c["kind"] in ("flip", "trail", "target", "limit") for c in C])
    for Y, (mu, hold) in W.items():
        stop_here(); best = mu.max(1); v = np.where(mu[:, 1] > mu[:, 0], -1, 1); hb = np.where(v > 0, hold[:, 0], hold[:, 1]); k = np.flatnonzero(best > 0)
        ev = [(C[c]["dec"], np.full(len(C[c]["dec"]), c, np.int32), C[c]["s"], C[c]["out"]) for c in k for a in [0]]
        if not ev: continue
        q, ch, s, out = (np.concatenate(x) for x in zip(*ev)); z = (q >= year0(Y)) & (q < year0(Y + 1)); q, ch, s, out = q[z].astype(int), ch[z], s[z].astype(int), out[z].astype(int); h = np.maximum(np.where(rule[ch], hb[ch], out - q), 1.); g = np.searchsorted(core.GROUPS, h)
        o = np.lexsort((q, ch)); after = np.full(len(q), 10 ** 12); same = ch[o][1:] == ch[o][:-1]; after[o[:-1][same]] = q[o[1:]][same]; end = np.minimum(np.minimum(q + np.minimum(core.AGE, (core.SHARE * h + 1e-9).astype(int)), after - 1), 10 ** 12)      # ใช้ได้ถึงนาทีไหน: หมดอายุ หรือช่องเดิมออกสัญญาณใหม่
        now = np.unique(q); a, b = np.searchsorted(now, q), np.searchsorted(now, end, "right"); n = b - a; e = np.repeat(np.arange(len(q)), n); at = np.repeat(a, n) + np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n); val = best[ch[e]] * (1 - (now[at] - q[e]) / h[e]); side = s[e] * v[ch[e]]
        key = (at * 7 + g[e]) * 2 + (side > 0); o = np.lexsort((ch[e], -val, fam[ch[e]], key)); e, at, val, key = e[o], at[o], val[o], key[o]; f = fam[ch[e]]; top = np.r_[True, (key[1:] != key[:-1]) | (f[1:] != f[:-1])]; e, at, val, key = e[top], at[top], val[top], key[top]
        u, first = np.unique(key, return_index=True); tot = np.add.reduceat(val, first); m = at[first]; bar = np.minimum(np.searchsorted(w.t, now) - 1, len(w.t) - 1); cost = np.maximum(.39, w.hours[now // 60 % 24]) * w.mult[bar]; lead = np.maximum.reduceat(val, first); need = cost[m]
        if which == "A":                                                                             # ความแกว่งต่ำสุดที่เจ้าของไม้มีได้ = ผันผวน 24 ชม.
            bars = np.minimum(np.searchsorted(w.t, q[e]), len(w.t) - 1); sd = np.nan_to_num(w.desk.v[bars]) * np.sqrt(h[e].astype(int)) * PRICE; need = need + core.SURVIVE * np.minimum.reduceat(sd, first) ** 2
        may = np.zeros(len(now), bool); may[m[tot >= need - 1e-9]] = True; miss.update((x, "กำไรคาดไม่ถึงเส้น") for x in now[~may].tolist()); lo, hi = np.searchsorted(at, np.arange(len(now))), np.searchsorted(at, np.arange(len(now)), "right"); mode = v.tolist(); rho = lambda x, sx, y, sy: over(x, mode[x], y, mode[y], Y)
        for p in np.flatnonzero(may).tolist():
            t = int(now[p])
            if t < free: miss[t] = why; continue
            E = e[lo[p]:hi[p]].tolist(); sig = [(int(ch[y]), int(fam[ch[y]]), int(s[y]), mu[ch[y], 0], mu[ch[y], 1], int(q[y]), h[y], swing(int(q[y]), h[y])) for y in E]
            if any(np.isinf(y[7]) for y in sig):                                                     # ข่าวใหญ่ที่ยังไม่มีประวัติพอ: ตัดช่องนั้นออก แล้วให้ช่องรองของครอบครัวเข้าแทน
                full = np.flatnonzero((q <= t) & (end >= t)); sig = [y for y in ((int(ch[y]), int(fam[ch[y]]), int(s[y]), mu[ch[y], 0], mu[ch[y], 1], int(q[y]), h[y], swing(int(q[y]), h[y])) for y in full.tolist()) if np.isfinite(y[7])]
            x = core.decide(sig, t, rho, float(cost[p]), which)
            if isinstance(x, str): miss[t] = x; continue
            y = next(y for y in np.flatnonzero((ch == x[1]) & (q <= t) & (end >= t)).tolist()) if len(sig) > len(E) else next(y for y in E if ch[y] == x[1]); d = enter_one(w, C, fill, delay, x[1], int(q[y]), int(out[y]), int(s[y]), x[0], t)
            free, why = blocked(C[x[1]], int(q[y]), d); busy.append((t, free, why))
            if d is None: miss[t] = "ไม่มีราคาหรือไม่ได้ไม้"; continue
            done.append((*d[:6], x[1], *d[7:]))
    A = np.array([y[0] for y in busy] + [2 ** 62])                                                   # นาทีที่ตัดไว้ก่อนแต่อยู่ระหว่างถือไม้ = เหตุคือถือไม้อยู่
    for t in miss:
        k = int(np.searchsorted(A, t)) - 1
        if k >= 0 and t < busy[k][1]: miss[t] = busy[k][2]
    return done, miss


def system_slow(w, C, W, which, fill, swing, over, delay=0):
    """คำตอบอ้างอิงของ system: เดินทีละนาที ส่งทุกสัญญาณเข้า decide ไม่ตัดอะไรออก"""
    done, miss, free, why = [], {}, -1, ""
    for Y, (mu, hold) in W.items():
        by = {}; v = np.where(mu[:, 1] > mu[:, 0], -1, 1)
        for c in range(len(C)):
            if mu[c].max() <= 0: continue
            H = hold[c, 0] if v[c] > 0 else hold[c, 1]
            for q, s, x in zip(C[c]["dec"].tolist(), C[c]["s"].tolist(), C[c]["out"].tolist()):
                if year0(Y) <= q < year0(Y + 1): by.setdefault(q, []).append((c, C[c]["row"], s, mu[c, 0], mu[c, 1], q, max(H if C[c]["kind"] in ("flip", "trail", "target", "limit") else x - q, 1.), x))
        for t in sorted(by):
            if t < free: miss[t] = why; continue
            sig = [y[:7] + (swing(y[5], y[6]), y[7]) for k in range(core.AGE, -1, -1) for y in by.get(t - k, [])]; sig = [y for y in sig if np.isfinite(y[7])]; cost = max(.39, w.hours[t // 60 % 24]) * w.mult[int(np.searchsorted(w.t, t)) - 1]; x = core.decide([y[:8] for y in sig], t, lambda a, _, b, __: over(a, int(v[a]), b, int(v[b]), Y), cost, which)
            if isinstance(x, str): miss[t] = x; continue
            y = [y for y in sig if y[0] == x[1]][-1]; d = enter_one(w, C, fill, delay, x[1], y[5], y[8], y[2], x[0], t)
            free, why = blocked(C[x[1]], y[5], d)
            if d is None: miss[t] = "ไม่มีราคาหรือไม่ได้ไม้"; continue
            done.append((*d[:6], x[1], *d[7:]))
    return done, miss


def score(w, tr):
    """ผลของระบบรวม → (จำนวนไม้, เฉลี่ยก่อนต้นทุน, $0.39, $0.28, ความคลาด, SD)"""
    if len(tr) < 2: return dict(n=len(tr), days=0, gross=np.nan, net=np.nan, low=np.nan, se=np.nan, sd=np.nan)
    a = np.array(tr, float); return T.tally(w.desk, a[:, 1].astype(int), a[:, 3], a[:, 4], a[:, 5], np.arange(len(a)))


def chance(w, tr, n=10000, seed=2912):
    """ระบบรวมได้กำไรเพราะบังเอิญหรือไม่: แต่ละวันสุ่มว่าใช้ฝั่งที่ระบบเลือกหรือฝั่งตรงข้าม (วันเดียวกันสุ่มพร้อมกัน ไม้ข้ามวันนับวันที่ออก) → สัดส่วนรอบที่กำไรสุทธิเฉลี่ยไม่น้อยกว่าของจริง"""
    if len(tr) < 2: return np.nan
    a = np.array(tr, float); d = np.unique(w.desk.day[a[:, 1].astype(int)], return_inverse=True)[1]; x, y = np.bincount(d, a[:, 4]), np.bincount(d, a[:, 8]); g = np.random.default_rng(seed); hit = 0
    for _ in range(0, n, 500): hit += int((np.where(g.random((500, len(x))) < .5, x, y).sum(1) >= x.sum() - 1e-9).sum())
    return (hit + 1) / (n + 1)


def goal(w, tr, miss, folder=None, first=2015):
    """ตัดสินสามคำถามของวินด้วย Scripts/goal_measure.py · tr = ไม้ของ system · miss = {นาที: เหตุ} · โอกาส = นิยามของ IN-1 ไม่ขึ้นกับสัญญาณของระบบ
    โอกาสที่ไม่ได้เข้า: เหตุคือเหตุแรกที่ code เขียนไว้ในช่วงโอกาสนั้น · ไม่มีการตัดสินใจเลยในช่วงนั้น = ไม่มีสัญญาณ"""
    import contextlib, io, in1_system as I1
    t = w.t; k = t < year0(2021); rows = [(int(t[a]), max(int(t[b]), int(t[a]) + 1), v, net, max(d + g - net, -net), g - net, d, PRICE) for a, b, v, g, net, _, _, _, _, _, d in tr]
    q = np.array(sorted(miss)); op = []
    for a, z, v, why in I1.chances(t[k], np.vstack([w.P, w.V])[:, k], rows, start=year0(first)):
        j = int(np.searchsorted(q, a)); op.append((a, z, v, why and (miss[int(q[j])] if j < len(q) and q[j] < z else "ไม่มีสัญญาณ")))
    folder = folder or os.path.join(tempfile.mkdtemp(), "g"); I1.write(folder, rows, op); out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", newline="\n")
    with contextlib.redirect_stdout(out): GOAL.main([os.path.join(folder, "trades.csv"), f"{first}-01-01", "2021-01-01", str(PRICE), os.path.join(folder, "opps.csv")])
    out.flush(); return out.buffer.getvalue().decode("utf-8"), op


def judge(w, tr, miss, s, first=2015):
    """คำตัดสินของระบบรวม ตรึงก่อนเปิดทอง · มีกำไรจริง = ขอบล่างหลังหักสองระบบ (ส่วนแบ่ง 1%) สูงกว่าศูนย์ที่ $0.39 ทั้งรวมและไม่รวมชั่วโมงแรกของสัปดาห์ และเข้าช้า 1 นาทียังมีกำไร
    อยู่รอดและจับโอกาส = goal_measure · chance และผลแยกฝั่งซื้อขายเป็นข้อมูลประกอบ ไม่ใช้ตัดสิน"""
    if not tr: return dict(real="ไม่มีระบบรวม (ไม่มีไม้)", use="ใช้ไม่ได้")
    a = np.array(tr, float); i, x = a[:, 0].astype(int), a[:, 1].astype(int); text, op = goal(w, tr, miss, first=first); three = dict(re.findall(r"\((\d)\) [^:]+: ([^·]+?) ·", text.strip().split("\n")[-1])); side = {n: (int(k.sum()), float(a[k, 4].mean()) if k.any() else np.nan) for n, k in (("ซื้อ", a[:, 2] > 0), ("ขาย", a[:, 2] < 0))}
    if s["days"] < 30: return dict(real="บอกไม่ได้ (ไม้น้อยกว่า 30 วัน)", use="บอกไม่ได้", side=side, goal=three, text=text)
    q = crit("S", 2, s["days"] - 1); k = np.flatnonzero(~w.fresh[i]); z = T.tally(w.desk, x, a[:, 3], a[:, 4], a[:, 5], k); lo = min(s["net"] - q * s["se"], z["net"] - q * z["se"]) if np.isfinite(z["se"]) else -np.inf; hi = s["low"] + q * s["se"]
    real = "มีกำไรจริง" if lo > 0 and s["late"][0] > 0 else "ไม่มีกำไร" if hi <= 0 else "บอกไม่ได้"; use = "ใช้ได้ลำพัง" if real == "มีกำไรจริง" and three["1"] == three["3"] == GOAL.YES else "ยังไม่ผ่านครบสามข้อ"
    return dict(real=real, use=use, lo39=lo, hi28=hi, find=(q + .84) * s["se"], week=len(tr) / ((year0(2021) - year0(first)) / 10080), side=side, goal=three, entered=float(np.mean([y[3] == "" for y in op])) if op else np.nan, text=text)


def fake_world(seed, years=9, effect=0., span=None):
    """ราคาจำลองเต็มช่วง: แกว่งเปลี่ยนตามเวลา หางหนา นาทีหาย พักกลางวัน spread กว้างเป็นช่วง · effect = แรงต่อนาทีที่วิ่ง 15 นาทีแล้วไปต่อ"""
    first = year0(2012) // DAY; n = span or int(365.25 * years); t, P, V, X = sig_bars.fake(seed, first, n) if not effect else L.follow_world(effect, seed) if span == 1000 and first == 15300 else planted(seed, first, n, effect); g = np.random.default_rng([seed, 9]); sp = .3 * (1 + (g.random(len(t)) < .02) * g.exponential(2, len(t))); cal = sig_clock.fake_calendar(); m = lambda d, h: sig_clock.C.server(F.NY, d, h); cal["news"] = [[m(d, "08:30") for d in cal["jobs"]], [m(d, "08:30") for d in cal["cpi"]], [m(d, h) for d, h in cal["fomc"]]]; cal["jobs_min"] = cal["news"][0]
    hours = np.array([float(r.split(",")[1]) for r in open(os.path.join(HERE, "..", "db1_cost.csv")).read().split()[1:]]); return World(t, P, V, sp, hours, X, cal)


def planted(seed, first, n, b):
    t, P, V, X = sig_bars.fake(seed, first, n); return t, path(len(t), seed, b), V, X


def path(m, seed, b=0.):
    """ราคาจำลอง m นาที ไม่มีแนวโน้ม · b = แรงต่อนาทีที่วิ่ง 15 นาทีแล้วไปต่อ (0 = ไม่มีผล)"""
    g = np.random.default_rng([seed, 5]); z = np.repeat(np.exp(g.normal(0, .4, m // 97 + 1)), 97)[:m]; e = (g.normal(0, 1, m) * z).tolist(); z = z.tolist(); c = [0.] * m; f = 1 / 2e-4 / 15 ** .5; from_math = __import__("math").tanh
    for i in range(1, m): c[i] = c[i - 1] + 2e-4 * (e[i] + b * z[i] * from_math((c[i - 1] - c[i - 16 if i > 16 else 0]) / z[i] * f))
    c = np.log(1500) + np.array(c); o = np.r_[c[0], c[:-1]]; u = 5e-5 * g.exponential(1, (2, m)); return np.exp(np.stack([o, np.maximum(o, c) + u[0], np.minimum(o, c) - u[1], c]))


def whole(w, learners, say=print):
    s = time.time(); C = cells(w, learners); say(f"ช่อง {len(C)} · แถว 235/236 {sum(c['pool'] == 'I' for c in C)} · {time.time() - s:.0f} วินาที"); rows, G, N, H = table(w, C); say(f"ตารางผล {len(rows)} บรรทัด · {time.time() - s:.0f} วินาที"); f = Fill(w); good = []
    for r in rows:
        r["real"], r["alone"] = verdict(r, 1.); r["late"] = None
        if r["real"] in ("มีกำไรจริง", SAME): r["late"] = late(w, C[r["id"]], 1 if r["way"] == "ตาม" else -1, f, r["by"]); r["real"], r["alone"] = verdict(r, r["late"][0])
        if r["real"] in ("มีกำไรจริง", SAME): good.append(r)
    W = weights(G, N, H, w.desk.days, C); sw, ov = Swing(w), Overlap(w, C, f); S = {}
    for k in "AB": tr, miss = system(w, C, W, k, f, sw, ov); S[k] = score(w, tr), tr, miss; more = [score(w, system(w, C, W, k, f, sw, ov, x)[0])["net"] for x in (1, 2)]; S[k][0].update(chance=chance(w, tr), late=more); S[k][0].update(judge(w, tr, miss, S[k][0])); say(f"ระบบ {k}: {S[k][0]} · {time.time() - s:.0f} วินาที")
    return C, rows, S, (G, N, H, W), good


def chain(w, C, n=60000):
    """การต่อไม้ของทุกวิธีออก เทียบกับ core.Book ที่เดินทีละแท่ง: เวลาเข้า เวลาออก และทิศต้องตรงทุกไม้"""
    f, D, t = Fill(w), w.desk, w.t; seen = {}; a = len(t) // 2; H = {int(m): k for k, m in enumerate(t[a:a + n] + 1)}
    for c in C:
        tag = (c["row"], c["kind"], c["name"].split(" · ")[-1] if c["pool"] == "I" else c["name"])
        if c["row"] not in (235, 236, 259, 276, 289, 216) or tag in seen: continue
        k = np.array([int(q) in H for q in c["dec"]]) & (np.diff(np.r_[-1, c["dec"]]) > 0); c = dict(c, dec=c["dec"][k], s=c["s"][k], out=c["out"][k])
        if len(c["dec"]) < 5: continue
        seen[tag] = 0
        for v in (1, -1):
            row, i, _, _, _, x, st = f(c)[0][v]; k = single(*clockwork(w, c, row, i, x, st)[:2]); mine = [(int(t[i[y]]), int(t[x[y]]), int(c["s"][row[y]]) * v) for y in k]; at = dict(zip(row.tolist(), range(len(row)))); book, by = core.Book(), {int(q): y for y, q in enumerate(c["dec"])}; cap = w.cap.next(c["dec"].astype(np.int64))
            for b in range(a, a + n + 2000):
                y = by.get(int(t[b]) + 1); offer = None
                if y is not None:
                    s = int(c["s"][y]) * v; z = int(c["out"][y])
                    if c["kind"] == "limit":
                        u = at.get(y); p = (w.P[2] if s > 0 else w.P[1])[b - 59:b + 1]; p = float(p.min() if s > 0 else p.max()); e = i[u] if u is not None else b; o, hf = float(w.P[0][e]), float(D.path.hf[e]); px = o if s * (p - o) - hf >= -T.TOUCH else p - s * hf; offer = (s, float(T.distance(D.v[e:e + 1], np.array([c["hold"]]))[0]) * px if u is not None else 1e9, int(cap[y]), {"limit": p, "until": int(t[b]) + WAIT - 1, "hold": c["hold"]})
                    elif y in at:
                        e = i[at[y]]; j = min(int(np.searchsorted(t, z)), len(t) - 1); q = (cap[y] if c["kind"] == "flip" else t[j]) - t[e]; d = float(T.distance(D.v[e:e + 1], np.array([q]))[0]); g = {"trail": True} if c["kind"] == "trail" else {}
                        if c["kind"] == "target": g = {"target": (.005 if c["row"] == 276 else d) * w.P[0][e]}; d = .01 if c["row"] == 276 else d
                        offer = (s, d * w.P[0][e], z, g)
                    else: offer = "ไม่มีราคา"
                book.step((int(t[b]), *w.P[:3, b], D.path.hf[b]), offer)
            z = [d[:3] for d in book.done]; seen[tag] += len(z); assert mine == z, (tag, v, len(mine), len(z), next((p for p in zip(mine + [0], z + [0]) if p[0] != p[1]), None))
    assert {k[1] for k in seen} == {"plain", "flip", "trail", "target", "limit"}, seen; print("การต่อไม้ตรงกับ Book", sum(seen.values()), "ไม้", len(seen), "แบบ", seen, flush=True)


def judged():
    """คำตัดสินของระบบรวมทั้งสายบนราคาจำลอง: ตอบครบสามคำถาม ทุกโอกาสที่ไม่ได้เข้ามีเหตุ และเกณฑ์กำไรคิดซ้ำได้"""
    w = fake_world(2, span=1500); C = cells(w, names=set(sorted(sig_in1.NAMES)[::60])); rows, G, N, H = table(w, C); W = {2015: weights(G, N, H, w.desk.days, C)[2015]}; f = Fill(w); g = np.random.default_rng(0); m = np.where(g.random(W[2015][0].shape) < .3, g.exponential(.35, W[2015][0].shape), 0) * (np.arange(2) == g.integers(0, 2, (len(C), 1))); W[2015] = m, W[2015][1]; sw, ov = Swing(w), Overlap(w, C, f)
    tr, miss = system(w, C, W, "B", f, sw, ov); s = score(w, tr); s["late"] = [score(w, system(w, C, W, "B", f, sw, ov, 1)[0])["net"]]; j = judge(w, tr, miss, s); text, op = goal(w, tr, miss)
    allow = {""} | set(miss.values()) | {"ไม่มีสัญญาณ"}; a = np.array([w.t[y[0]] for y in tr]); z = np.array([w.t[y[1]] for y in tr]); assert set(j["goal"]) == {"1", "2", "3"} and set(j["goal"].values()) <= {GOAL.YES, GOAL.NO, GOAL.UNK}, j; assert op and all(y[3] in allow for y in op)
    for y in op: assert (y[3] == "") == bool(((a < y[1]) & (z > y[0]) | (a >= y[0]) & (a < y[1])).any()), y
    for y in tr:
        c = C[y[6]]; h = c["hold"] if c["kind"] == "limit" else None; top = w.desk.v[y[0]] * 2 * PRICE
        assert abs(y[10] - .01 * PRICE) < 1e-6 if c["row"] == 276 and c["kind"] == "target" else abs(y[10] - min(top * h ** .5, 15)) < 1e-6 if h else 0 < y[10] <= min(15, top * 1440 ** .5) + 1e-6, (c["name"], y)
    lo = np.mean([y[4] for y in tr]) - float(stats.t.ppf(1 - .01 / 4, s["days"] - 1)) * s["se"]; assert j["lo39"] <= lo + 1e-9; j.pop("text"); print(text, "\nเหตุที่ไม่ได้เข้า", {k: sum(y[3] == k for y in op) for k in {y[3] for y in op}}, "\n", j, "\nJUDGE PASS โอกาส", len(op), "ไม้", len(tr), flush=True)


def nofuture():
    """ลบข้อมูลตั้งแต่กลางปี 2015 ทิ้ง แล้วระบบรวมต้องได้ไม้และเหตุก่อนจุดตัดเหมือนเดิมทุกตัว · ความแกว่งรอบข่าวใหญ่ต้องไม่เปลี่ยนเมื่อตัดข้อมูลที่นาทีตัดสินใจ"""
    w = fake_world(2, span=1500); names = set(sorted(sig_in1.NAMES)[::60]); cut = year0(2015) + 170 * DAY + 700; k = w.t < cut; hours = w.hours; sp = w.desk.path.hf * 0 + .3
    a = World(w.t, w.P, w.V, sp, hours, w.other, w.cal); b = World(w.t[k], w.P[:, k], w.V[k], sp[k], hours, {n: tuple(np.asarray(y)[np.asarray(x[0]) <= cut] for y in x) for n, x in w.other.items()}, w.cal); A, B = cells(a, names=names), cells(b, names=names); assert [c["name"] for c in A] == [c["name"] for c in B]
    g = np.random.default_rng(0); m = np.where(g.random((len(A), 2)) < .3, g.exponential(.35, (len(A), 2)), 0) * (np.arange(2) == g.integers(0, 2, (len(A), 1))); H = g.uniform(3, 400, (len(A), 2)); n = 0
    for which in "AB":
        x, y = ([system(u, U, {2015: (m, H)}, which, F_, Swing(u), Overlap(u, U, F_)) for F_ in [Fill(u)]][0] for u, U in ((a, A), (b, B))); end = cut - 3 * DAY; p, q = [z[:7] for z in x[0] if a.t[z[1]] < end], [z[:7] for z in y[0] if b.t[z[1]] < end]; assert p == q and len(p) > 300, (which, len(p), len(q), next((z for z in zip(p, q) if z[0] != z[1]), None)); assert all(y[1].get(t) == r for t, r in x[1].items() if t < end); n += len(p)
    s = Swing(a); m = 0
    for z in a.news:
        for e in z[(z > year0(2014)) & (z < year0(2015) + 100 * DAY)][:8]:
            for d in (-30, -5, 1, 5, 20, 40, 59):
                now = int(e) + d; i = int(np.searchsorted(a.t, now)) + 1; c = SimpleNamespace(t=a.t[:i], lp=a.lp[:i], news=a.news, desk=SimpleNamespace(v=a.desk.v[:i])); m += 1        # เหลือถึงราคาเปิดของแท่งแรกหลังตัดสินใจเท่านั้น
                for h in (3, 10, 15, 30, 55): one, two = s(now, h), Swing(c)(now, h); assert one == two, (now, int(e), h, one, two)
    print("NOFUTURE PASS ไม้", n, "จุดข่าว", m, flush=True)


def selftest():
    """ระบบรวมแบบเร็วต้องได้ไม้เดียวกับแบบเดินทีละนาที · น้ำหนักไม่ขึ้นกับอนาคต"""
    names = set(sorted(sig_in1.NAMES)[::60]); total = 0
    for seed, b in ((1, .15), (2, 0.)):
        w = fake_world(seed, effect=b, span=1500); C = cells(w, names=names); chain(w, C, 200000); rows, G, N, H = table(w, C); days = w.desk.days; W = weights(G, N, H, days, C); G2 = G.copy(); k = days >= year0(2015) // DAY; G2[k] = -3 * G2[k]; assert np.array_equal(weights(G2, N, H, days, C)[2015][0], W[2015][0]); W = {2015: W[2015]}; f = Fill(w); sw, ov = Swing(w), Overlap(w, C, f)
        if not b: g = np.random.default_rng(0); W[2015] = np.where(g.random(W[2015][0].shape) < .3, g.exponential(.35, W[2015][0].shape), 0) * (np.arange(2) == g.integers(0, 2, (len(C), 1))), W[2015][1]                     # น้ำหนักสุ่ม ให้มีไม้และเหตุครบแบบ
        for which in "AB":
            for delay in (0, 1): s = time.time(); a = system(w, C, W, which, f, sw, ov, delay); s1 = time.time() - s; z = system_slow(w, C, W, which, f, sw, ov, delay); same = {k: (a[1].get(k), v) for k, v in z[1].items() if a[1].get(k) != v}; print(f"seed {seed} {which} ไม้ {len(a[0])} / {len(z[0])} เหตุ {len(a[1])} / {len(z[1])} ต่างเหตุ {len(same)} · เร็ว {s1:.0f} ช้า {time.time() - s - s1:.0f} วินาที", list(same.items())[:3], flush=True); assert a[0] == z[0], next((x, y) for x, y in zip(a[0] + [0], z[0] + [0]) if x != y); assert set(a[1]) == set(z[1]) and all(y[0] == "กำไรคาดไม่ถึงเส้น" and y[1] in ("สองฝั่งเท่ากัน", "ไม่มีสัญญาณ") for y in same.values()), list(same.items())[:5]; total += len(a[0])
    judged(); nofuture()
    assert total > 200, total; print("SELFTEST PASS ไม้", total)


if __name__ == "__main__":
    if sys.argv[1:2] == ["world"]:
        seed, kind = int(sys.argv[2]), sys.argv[3]; w = fake_world(seed, effect=.05 if kind == "ฝัง" else 0.); C, rows, S, _, good = whole(w, () if "quick" in sys.argv else tuple(L.RUN)); print("มีกำไรจริง", len(good), "ช่อง"); [print(" ", g["name"], g["way"], g["n"], round(g["net"], 3), round(g["lo39"], 3), g["late"]) for g in good[:15]]
    elif sys.argv[1:] == ["--selftest"]: selftest()
    elif sys.argv[1:] == ["--judge"]: judged()
    elif sys.argv[1:] == ["--nofuture"]: nofuture()
    else: print(__doc__)
