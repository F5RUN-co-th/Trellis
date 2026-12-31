"""r29 ตัวรัน: ช่องทั้งหมด → ตารางผลทุกสูตร → ระบบรวม A และ B · กติกาอยู่ใน ../r29_plan.md และ defs.py
usage: run29.py --selftest | --judge | --nofuture | world <seed> <ไม่มีผล|ฝัง> [quick]     (ราคาจำลอง · quick = ไม่รวมวิธีเรียน)
คำสั่งเปิดทองจริงยังไม่มีในไฟล์นี้ จนกว่า Engineer ผ่านและตรึง sha"""
import os, re, sys, tempfile, time
from types import SimpleNamespace
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..", "Scripts")]
import defs as F, core, hold as HO, learn as L, sig_bars, sig_clock, sig_in1, sig_more, trades as T, market as K, worth as V_
import goal_measure as GOAL
from scipy import stats
DAY, PRICE, END, WAIT = 1440, K.PRICE, F.END, 15                                                    # WAIT: คำสั่งรอหมดอายุเมื่อถึงการตัดสินใจรอบถัดไป (ได้ไม้ในแท่งที่ 0–13)
SEEN = {"DE-1": 79, "NL-1": 219, "EV-1": 14, "EV-2": 2, "AL-1": 420, "NL-2": 459, "MS-1": 204, "XA-1": 12, "SV-1": 6, "LG-1": 18, "FL-1": 36, "TK-1": 12, "DB-1": 9, "IN-2": 12, "MA-1": 108}      # ช่องบอกทิศที่เคยเปิดบนทอง 2012–2020 (LEDGER)
PRIOR = {"I": 2867, "O": sum(SEEN.values())}                                                         # I = IN-1
APART = {272: 2019, 275: 2019, 276: 2018.5}                                                          # แถวที่ทิศเลือกจากช่วงที่ทับกัน: ปีที่ไม่ทับเริ่มเมื่อไร
SHARE = {"I": .02, "O": .016, "S": .01}                                                              # อีก .004 = ชุดเทียบของแถวคณิตศาสตร์ (habit.SHARE) · รวม .05
SYSTEMS = ("S", "B", "A", "S0", "B0", "A0")                                                                       # ลำดับที่ส่งให้วิน (r29_worth_plan.md §4.3 · S = B ที่ถือต่อหรือสลับไม้ได้ r30_stronger_plan.md) · 0 = ไม่ใช้ช่องที่คำถามมาจากช่วงปีเดียวกัน (same)
TOP = {"54": (.1,), "051": (.1,), "033": (1.,), "251": (.05,), "268": (.01, .001), ("316", "เรียนน้ำหนัก"): (.2, .05, .01, .001), "290": (.2, .05, .01, .001)}


class World:
    def __init__(self, t, P, V, sp, hours, other, cal, slip=None): self.t, self.P, self.V, self.other, self.cal = t, P, V, other, cal; self.sp = sp; self.desk = T.Desk(t, P, sp, hours, slip); self.hours = np.asarray(hours); self.mult = K.times(t, sp)[0]; self.cap = sig_bars.Cap(t); self.lp = np.log(P[0]); self.news = [np.array(sorted(x)) for x in cal["news"]]; b = np.r_[0, np.flatnonzero(np.diff(t) >= DAY) + 1]; self.fresh = t - t[b[np.searchsorted(b, np.arange(len(t)), "right") - 1]] < 60; self.op, self.scores = None, {}      # scores = คะแนนของแถว 316 290 ให้ maths.py ใช้ต่อ · fresh = ชั่วโมงแรกของสัปดาห์ (หรือหลังตลาดหยุดเกินหนึ่งวัน)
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
    for (row, var, e, sig, x), (q, s, z) in {**sig_clock.signals(w.t, w.P, w.cal), **sig_bars.signals(w.t, w.P, w.V, w.other), **sig_more.signals(w.t, w.P, w.V, w.other, w.mult)}.items():
        name = f"{row} · {sig} {var} · {e} · {x[0]} {x[-1]}"; d = next(d for d in F.A if d["rows"][0] == row and d["sig"][:12] == sig and x in d["leave"] and var in d["var"]); tag = d["tag"]; kind = "target" if row == 276 and str(var).startswith("stop 1%") or row == 259 and str(var).startswith("ตลาด") else "limit" if row == 259 and str(var).startswith("คำสั่งรอ") else "flip" if row == 299 else "tick" if row == 285 else "plain"; add(row, name, q, s, z, kind, learn=d["side"] == "learn", same=tag == "same", hold=x[1] if x[0] == "hold" else None, **(dict(system=False) if row == 285 else {}))
        if row == 285 and x[1] > 1: add(row, name + " · เข้านาทีถัดไป (ใช้ในระบบรวมเท่านั้น)", np.asarray(q) + 1, s, z, report=True, system=True)      # ระบบรวมตัดสินใจเป็นนาที จึงเห็นสัญญาณนี้ตั้งแต่นาทีถัดไป
    if learners:
        d = L.Data(w.t, w.P, w.V, w.other, w.cal["jobs_min"])
        for n in learners:
            row = int(n[:3]) if n != "54" else 54
            got = L.RUN[n](d); w.scores.update({(n, v, h): x for (v, h), x in got.items()} if n in ("316", "290") else {})
            for (v, h), (q, s) in got.items():
                if h == "rule":                                                                      # นโยบาย: ไม้เริ่มเมื่อสถานะเปลี่ยน จบเมื่อเปลี่ยนอีกครั้งหรือ 16:45
                    p = s.astype(int); new = np.r_[True, (p[1:] != p[:-1]) | (np.diff(q) != 15)]; i = np.flatnonzero(new); e = np.r_[q[i[1:]], q[-1] + 15]; e = np.minimum(e, d.cap.next(q[i]) - 5); k = p[i] != 0; add(row, "255 · RL", q[i][k], p[i][k], e[k], "flip", first=2015); continue      # flip = เวลาออกยังไม่รู้ตอนเข้า stop จึงคิดจากเวลาถึง 16:50
                for top in TOP.get((n, v), TOP.get(n, (.05, .01))):
                    p = L.pick(q, s, top); z = d.cap.next(q) if h == "END" else q + h; k = (p != 0) & d.cap.open(q) & (z <= d.cap.next(q)); add(row, f"{row} · {n} {v} · hold {h} · แรงสุด {top:.1%}", q[k], p[k], z[k], first=2013 if n in ("54", "051", "033") else 2015, report=n == "251", same=n in ("265", "241") or v.startswith("สวน 5 นาที"))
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
        D = self.w.desk; i, j, why = D.open(q, z, delay); ok = why == 0; i, j = i[ok], j[ok]; plan = (self.w.cap.next(q[ok]) if kind == "flip" else z[ok]) - D.t[i]; d = T.distance(D.v[i], plan); t = None
        if kind == "target": t = np.where(self.fixed, .005, d); d = np.where(self.fixed, .01, d)
        return ok, i, D.both(i, j, "trail" if kind == "trail" else "plain", stop, t, d if kind == "target" and self.fixed else None, plan), why, d
    def __call__(self, c, stop=True, delay=0):
        """→ {1: ตาม, −1: สวน} ค่าละ (แถวสัญญาณ, แท่งเข้า, ก่อนต้นทุน, $0.39, $0.28, แท่งออก, stop) , เหตุที่ไม่ได้เข้า"""
        q, s, z = c["dec"].astype(np.int64), c["s"], c["out"].astype(np.int64); self.entry = {}; self.fixed = c["row"] == 276                       # แถว 276: stop 1% เป้า 0.5%
        if c["kind"] == "limit": return self.wait(c, q, z, delay)
        if c["kind"] == "tick" and delay != 2: ok, i, R, why, d = self.early(q, z, stop, {0: 0, 3: 1, 1: 2}[delay]); row = np.flatnonzero(ok); self.dist = {1: d, -1: d}; up = s[row] > 0; mix = lambda a, b: tuple(np.where(up, x, y) for x, y in zip(R[a], R[b])); return {1: (row, i, *mix(1, -1)), -1: (row, i, *mix(-1, 1))}, why
        delay = 1 if c["kind"] == "tick" else delay                                                  # แถว 285: ช้า 1 = วินาทีที่ 8 · 2 = เปิดนาทีถัดไป · 3 = วินาทีที่ 5
        if c["pool"] == "I" and c["kind"] != "flip" and len(q) != 1:                                  # ไม้เดียวคิดตรง ไม่สร้างตารางทั้งช่วงต่อทุกนาทีที่เข้าช้า
            k = (c["key"], stop, delay)
            if k not in self.memo: g = np.unique(np.concatenate([np.unique((self.w.t // m + 1) * m) for m in sig_in1.Q.TFS])); g = g[self.w.cap.open(g)]; e = self.w.cap.next(g); y = g + int(c["key"][5:]) if c["key"].startswith("hold") else e; g, y = g[y <= e], y[y <= e]; self.memo[k] = (g, *self.raw(g, y, c["kind"], stop, delay))
            g, ok, i, R, why, d = self.memo[k]; a = np.searchsorted(g, q); hit = (a < len(g)) & (g[np.minimum(a, len(g) - 1)] == q); assert hit.all(), c["name"]; good = ok[a]; b = (np.cumsum(ok) - 1)[a[good]]; row = np.flatnonzero(good); i, d = i[b], d[b]; R = {v: tuple(x[b] for x in R[v]) for v in R}; why = why[a]
        else: ok, i, R, why, d = self.raw(q, z, c["kind"], stop, delay); row = np.flatnonzero(ok)
        self.dist = {1: d, -1: d}                                                                    # ระยะ stop ของผลที่เพิ่งคืน เรียงตรงกับแถว
        up = s[row] > 0; mix = lambda a, b: tuple(np.where(up, x, y) for x, y in zip(R[a], R[b])); return {1: (row, i, *mix(1, -1)), -1: (row, i, *mix(-1, 1))}, why
    def early(self, q, z, stop, k):
        """แถว 285: เติมที่ tick แรกตั้งแต่วินาทีที่ 3 5 8 (k = 0 1 2)"""
        D = self.w.desk; E = self.w.other["early"]; a = np.searchsorted(E[0], q); assert (E[0][a] == q).all(); G = E[2][a][:, 3 * k:3 * k + 3]; i, j, why = D.open(q, z); why = np.where((D.t[i] != q) | ~np.isfinite(G[:, 0]), 1, why); ok = why == 0; i, j, G = i[ok], j[ok], G[ok]; e = D.P[0][i] * (1 + G[:, 0]); self.entry = {1: e, -1: e}; R, d = D.early(i, j, z[ok] - q[ok], *G.T, stop); return ok, i, R, why, d
    def wait(self, c, q, z, delay):
        w, D = self.w, self.w.desk; b = np.searchsorted(w.t, q); out = {}
        if "edge" not in self.memo: self.memo["edge"] = tuple(fn(np.lib.stride_tricks.sliding_window_view(np.r_[np.full(59, e), y], 60), 1) for fn, e, y in ((np.min, np.inf, w.P[2]), (np.max, -np.inf, w.P[1])))
        lo, hi = self.memo["edge"]; self.dist = {}
        for v in (1, -1): p = (lo if v > 0 else hi)[b - 1]; at, px, e, mid = D.limit(q + delay, p, c["hold"], q + WAIT - 2, w.cap.next(q), v); k = np.flatnonzero((at >= 0) & (e < len(w.t)) & (e > at)); k = k[D.v[at[k]] > 0]; R = D.limited(at[k], px[k], e[k], mid[k], c["hold"], v); o = np.argsort(at[k], kind="stable"); self.dist[v] = T.distance(D.v[at[k]], c["hold"])[o]; self.entry[v] = px[k][o]; out[v] = (k[o], at[k][o], *(x[o] for x in R))
        return out, np.zeros(len(q), int)


def clockwork(w, c, row, i, x, st):
    """→ (นาทีที่ตัดสินใจ, นาทีที่รับสัญญาณใหม่ได้, ออกช้ากว่าแผนกี่นาทีเพราะไม่มีราคา) ของแต่ละไม้ · เทียบเป็นนาที ไม่ใช่ลำดับแท่ง: แท่งหายก่อนครบเวลา = ยังถือไม้อยู่"""
    q = c["dec"][row].astype(np.int64); end = np.minimum(w.t[i] + c["hold"], w.cap.next(q)) if c["kind"] == "limit" else c["out"][row]; st = np.asarray(st) > 0; return q, np.where(st, w.t[x] + 1, np.minimum(w.t[x], end)), np.where(st, 0, np.maximum(w.t[x] - end, 0))


def single(q, free): return T.one(q, free, np.zeros(len(q), int))


def limit_memory(gb=14):
    """เครื่อง .19 ใช้ร่วมกับงานอื่น: เกินเพดาน = โปรแกรมนี้ล้มเองพร้อมข้อความ ไม่กินหน่วยความจำของเครื่องจนหมด"""
    if os.name == "posix": import resource; resource.setrlimit(resource.RLIMIT_AS, (gb << 30, gb << 30))


def stop_here():
    """หยุดงานของตัวเองด้วยไฟล์ stop ในโฟลเดอร์ที่รัน (ห้ามใช้ signal บน .19)"""
    if os.path.exists("stop"): raise SystemExit("หยุดตามไฟล์ stop")


def year0(y): return int(np.datetime64(f"{y}-01-01", "D").astype(int)) * DAY


def crit(pool, n, df): return float(stats.t.ppf(1 - SHARE[pool] / (n + PRIOR.get(pool, 0)) / 2, df))


def counts(C):
    """จำนวนการทดสอบต่อชุด · ช่องที่เรียนทิศทดสอบสามทาง จึงนับสอง"""
    return {p: sum(1 + c.get("learn", False) for c in C if c["pool"] == p and not c.get("report")) for p in "IO"}


def power(w, C):
    """ก่อนเปิดผล: กำไรเล็กสุดที่จับได้ 80% ของทุกช่อง · เก็บเฉพาะจำนวนไม้ ความคลาด และความแกว่ง เฉลี่ยสองฝั่ง ไม่เก็บค่าเฉลี่ยกำไรหรือทิศ"""
    f = Fill(w); D = w.desk; n = counts(C); out = []
    for c in C:
        stop_here(); R, _ = f(c); two = []
        for v in (1, -1):
            row, i, g, net, low, x, st = R[v]; k = single(*clockwork(w, c, row, i, x, st)[:2]); k = k[D.t[i[k]] >= year0(c["first"])]; r = T.tally(D, i, g, net, low, k); two.append((r["n"], r["days"], r["se"], r["sd"]))
        c["one"] = None; m, d, se, sd = np.mean(two, 0); q = crit(c["pool"], n[c["pool"]], d - 1) if d >= 30 else np.nan; out.append(dict(row=c["row"], name=c["name"], n=m, days=d, find=(q + .84) * se, years=2021 - c["first"]))
    return out


def table(w, C, extra=True):
    """→ ตารางผลทุกช่องสองฝั่ง, ผลรวมรายวัน (วัน × ช่อง × ฝั่ง) สำหรับน้ำหนักของระบบรวม"""
    f = Fill(w); D = w.desk; nd = len(D.days); G, N, HOLD = (np.zeros((nd, len(C), 2), np.float32) for _ in range(3)); rows = []; di = np.searchsorted(D.days, D.day); count = counts(C)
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
            r.update(crit=q, lo39=min(r["net"] - q * r["se"], z["net"] - q * z["se"]) if np.isfinite(z["se"]) else -np.inf, find=(q + .84) * r["se"], hi28=r["low"] + q * r["se"], vol=(r["gross"] - r["low"]) / (r["gross"] + q * r["se"]) if r["gross"] + q * r["se"] > 0 else np.inf, half=stats.norm.ppf(.975) * r["se"], ruin=float(np.exp(-2 * max(r["net"], 0) * 100 / r["sd"] ** 2)) if r["sd"] > 0 else np.nan, stops=float((st[k] == 1).mean()) if len(k) else np.nan); rows.append(r)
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
    """ข้อกำไรของแผน ต่อหนึ่งทิศ · ข้ออื่นอยู่ใน worth.py"""
    if not r["days"] >= 30: return "บอกไม่ได้ (ไม้น้อยกว่า 30 วัน)"
    if r["report"]: return "รายงานแรงอย่างเดียว"
    real = "มีกำไรจริง" if r["lo39"] > 0 and delayed > 0 else "ไม่มีกำไรทิศนี้" if r["hi28"] <= 0 else "บอกไม่ได้"
    return SAME if real == "มีกำไรจริง" and r["same"] else real


def weights(G, N, HOLD, days, C, clean=False, shut=(), years=range(2015, 2021)):
    """clean = ปิดช่อง same · shut = เลขแถวสมุดที่ปิดเพิ่ม · กำไรคาดต่อไม้ของแต่ละปี → {ปี: (ตาม+สวน (ช่อง × 2), เวลาถือเฉลี่ย (ช่อง × 2))}"""
    out = {}; pool = np.array([c["pool"] for c in C]); live = np.array([c.get("system", not c.get("report", False)) and not (clean and c.get("same", False)) and c["row"] not in shut for c in C])
    for Y in years:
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


class Risk:
    """ความแกว่งคาดของผลไม้หลังมี stop เป็นดอลลาร์ (core.after_stop) · ระยะ stop เท่าที่วางจริงตอนเข้า · ข่าวใหญ่ที่ประวัติไม่พอ = inf"""
    def __init__(self, w, C, swing): self.w, self.C, self.s = w, C, swing
    def stop(self, c, q, h):
        w, c = self.w, self.C[c]; v = w.desk.v[min(int(np.searchsorted(w.t, q)), len(w.t) - 1)]; h = int(w.cap.next(np.array([q]))[0]) - q if c["kind"] in ("flip", "trail") else c["hold"] if c["kind"] == "limit" else h; return .01 * PRICE if c["row"] == 276 and c["kind"] == "target" else float(T.distance(v, max(h, 1))) * PRICE
    def __call__(self, c, q, h): return core.after_stop(self.s(q, h), self.stop(c, q, h))


class Overlap:
    """ความซ้ำของสองช่องในปีก่อนหน้า จากสถานะรายนาทีที่ถือจริง · เก็บไม้ทุกปีครั้งเดียวต่อช่อง: ไม้เรียงเวลาและไม่ซ้อนกัน ไม้ที่จบก่อนปี Y จึงเป็นส่วนต้นเสมอ ตัดที่แท่งเข้าของไม้ถัดไป"""
    def __init__(self, w, C, fill): self.w, self.C, self.f, self.hold, self.memo = w, C, fill, {}, {}
    def pos(self, c, v):
        k = (c, v)
        if k not in self.hold:
            row, i, _, _, _, x, st = self.f(self.C[c])[0][v]; q = single(*clockwork(self.w, self.C[c], row, i, x, st)[:2]); s = self.C[c]["s"][row[q]].astype(int) * v; i, x, z = i[q], x[q], x[q] + (st[q] > 0); assert (i[1:] >= z[:-1]).all() and (z > i).all(); p = np.zeros(len(self.w.t) + 1, np.int32); np.add.at(p, i, s); np.add.at(p, z, -s); p = np.cumsum(p)[:-1]; m = -len(p) % 64; bits = lambda y: np.packbits(np.r_[y, np.zeros(m, bool)])      # หนึ่งบิตต่อนาที
            if len(self.hold) > 1500: self.hold.pop(next(iter(self.hold)))
            self.hold[k] = bits(p > 0), bits(p < 0), self.w.t[x], np.r_[i, len(self.w.t)], np.r_[0, np.cumsum(np.minimum(z, len(self.w.t)) - i)]
        return self.hold[k]
    def __call__(self, a, va, b, vb, Y):
        k = (min((a, va), (b, vb)), max((a, va), (b, vb)), Y)
        if k not in self.memo:
            (p, r, e, i, n), (q, s, g, j, m) = self.pos(a, va), self.pos(b, vb); y, z = (int(np.searchsorted(u, year0(Y))) for u in (e, g)); n, m, cut = n[y], m[z], int(min(i[y], j[z])); h, u = cut // 64 * 8, (cut + 7) // 8
            def f(x, y): t = x[h:u] & y[h:u]; t[-1:] &= np.uint8(255 << (-cut % 8) & 255); return int(np.bitwise_count(x[:h].view(np.uint64) & y[:h].view(np.uint64)).sum()) + int(np.bitwise_count(t).sum())
            self.memo[k] = max(0., (f(p, q) + f(r, s) - f(p, s) - f(r, q)) / (int(n) * int(m)) ** .5) if n * m > 0 else 0.
        return self.memo[k]


def same_fast(w, C, f, ov, seed=6):
    """ทางลัดต้องได้ค่าเดิม: ไม้เดียวเทียบกับตารางร่วม · ความซ้ำเทียบกับการนับรายนาที"""
    g = np.random.default_rng(seed); I = [c for c in C if c["pool"] == "I" and c["kind"] != "flip" and len(c["dec"]) > 5]; n = 0
    for c in [I[k] for k in g.integers(0, len(I), 60)]:
        k = np.sort(g.choice(len(c["dec"]), 5, replace=False)); d = int(g.integers(0, 4)); cut = lambda k: dict(c, dec=c["dec"][k], s=c["s"][k], out=c["out"][k]); R, _ = f(cut(k), True, d); dist = f.dist
        for m in range(5):
            r, _ = f(cut(k[m:m + 1]), True, d); r = {v: r[v] for v in r}; one = f.dist
            for v in (1, -1):
                at = np.flatnonzero(R[v][0] == m); assert len(at) == len(r[v][0]), c["name"]
                if len(at): assert all(x[at[0]] == y[0] for x, y in zip(R[v][1:], r[v][1:])) and dist[v][at[0]] == one[v][0], (c["name"], d, v); n += 1
    def slow(c, v, Y): row, i, _, _, _, x, st = f(C[c])[0][v]; q = single(*clockwork(w, C[c], row, i, x, st)[:2]); q = q[w.t[x[q]] < year0(Y)]; s = C[c]["s"][row[q]].astype(int) * v; p = np.zeros(len(w.t) + 1, np.int64); np.add.at(p, i[q], s); np.add.at(p, x[q] + (st[q] > 0), -s); return np.cumsum(p)[:-1]
    hit = 0; big = [k for k, c in enumerate(C) if len(c["dec"]) > 200]
    for _ in range(80):
        (a, b), (va, vb), Y = g.choice(big, 2, replace=False).tolist(), g.choice([1, -1], 2).tolist(), int(g.integers(2013, 2017)); p, q = slow(a, va, Y), slow(b, vb, Y); u = float(np.abs(p).sum()) * float(np.abs(q).sum()); want = max(0., float((p * q).sum()) / u ** .5) if u else 0.; got = ov(a, va, b, vb, Y); assert abs(got - want) < 1e-12, (C[a]["name"], C[b]["name"], Y, got, want); hit += got > 0
    assert n > 200 and hit > 15, (n, hit); print("ทางลัดตรงกับวิธีเดิม ไม้เดียว", n, "ความซ้ำ 80 คู่ มากกว่าศูนย์", hit, flush=True)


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


SPAN = 20 * DAY          # นาทีต่อช่วงใน system
BLOCK = 4_000_000      # จำนวนแถวสัญญาณ × นาทีที่กางต่อครั้งใน system


def system(w, C, W, which, fill, swing, over, delay=0, log=None, moves=(True, True)):
    """which: S = B ที่ถือต่อหรือสลับไม้ระหว่างถือได้ (hold.py) · log = รายการที่จะเติมช่องและการเปลี่ยนของไม้ S ทีละไม้ · moves = (ถือต่อได้, สลับได้) · A = ต้นทุน + ส่วนที่ทุนต้องมี · B = ต้นทุน · C = เข้าทุกครั้งที่กำไรคาดสุทธิสองฝั่งมากกว่าศูนย์ (ใช้วัดไม้ที่ A B ข้ามเท่านั้น)
    ระบบรวมปี 2015–2020 → ไม้ [(แท่งเข้า, แท่งออก, ทิศ, ก่อนต้นทุน, $0.39, $0.28, ช่อง, ผลสามค่าของฝั่งตรงข้าม, stop, นาทีถือตามแผนตอนเข้า)], เหตุที่ไม่เข้าต่อนาที
    ตัดก่อนเรียก decide เฉพาะนาทีที่ผลรวมสูงสุดเท่าที่เป็นไปได้ยังไม่ถึงเส้น และส่งเฉพาะช่องที่แรงสุดของครอบครัว (decide เลือกตัวเดียวกันอยู่แล้ว)
    นาทีที่ตัดก่อนได้เหตุ "กำไรคาดไม่ถึงเส้น" แม้สองฝั่งเท่ากัน หรือทุกสัญญาณถูกตัดเพราะข่าวที่ประวัติไม่พอ (ไม่เปลี่ยนไม้)"""
    which = which[0]; risk = Risk(w, C, swing); done, miss, free, why, busy = [], {}, -1, "", []; own, told, more = None, set(), which == "S" and any(moves); log = [] if log is None else log; fam = np.array([c["row"] for c in C]); rule = np.array([c["kind"] in ("flip", "trail", "target", "limit") for c in C])
    for Y, (mu, hold) in W.items():
        stop_here(); best = mu.max(1); v = np.where(mu[:, 1] > mu[:, 0], -1, 1); hb = np.where(v > 0, hold[:, 0], hold[:, 1]); use = np.flatnonzero(best > 0).tolist()
        for c in use: d = C[c]["dec"]; assert (d[1:] >= d[:-1]).all(), C[c]["name"]
        for left0 in range(year0(Y), year0(Y + 1), SPAN):                                            # ทีละช่วงสั้น: สัญญาณมีอายุไม่เกิน core.AGE จึงดึงย้อนเท่านั้นพอ · รวมทั้งปีบนช่วงเต็มมี 43 ล้านแถว
            right0 = min(left0 + SPAN, year0(Y + 1))
            ev = []
            for c in use:
                d = C[c]["dec"]; x, z = np.searchsorted(d, (max(year0(Y), left0 - core.AGE), right0))
                if z > x: ev.append((d[x:z], np.full(z - x, c, np.int32), C[c]["s"][x:z], C[c]["out"][x:z]))
            if not ev or max(int(x[0][-1]) for x in ev) < left0: continue
            q, ch, s, out = (np.concatenate(x) for x in zip(*ev)); q, s, out = q.astype(int), s.astype(int), out.astype(int); del ev; h = np.maximum(np.where(rule[ch], hb[ch], out - q), 1.); g = np.searchsorted(core.GROUPS, h)
            after = np.full(len(q), 10 ** 12); same = ch[1:] == ch[:-1]; after[:-1][same] = q[1:][same]; end = np.minimum(np.minimum(q + np.minimum(core.AGE, (core.SHARE * h + 1e-9).astype(int)), after - 1), 10 ** 12)      # ใช้ได้ถึงนาทีไหน: หมดอายุ หรือช่องเดิมออกสัญญาณใหม่
            now = np.unique(q[q >= left0]); a, b = np.searchsorted(now, q), np.searchsorted(now, end, "right"); bar = np.minimum(np.searchsorted(w.t, now) - 1, len(w.t) - 1); cost = np.maximum(.39, w.hours[now // 60 % 24]) * w.mult[bar] * (which != "C"); may = np.zeros(len(now), bool); kept = []
            load = np.cumsum(np.cumsum(np.bincount(a, minlength=len(now) + 1) - np.bincount(b, minlength=len(now) + 1))[:-1]); edges = np.unique(np.r_[0, np.searchsorted(load, np.arange(BLOCK, load[-1], BLOCK)) + 1, len(now)])      # ทำทีละช่วงนาที: กางทั้งปีพร้อมกันใช้หน่วยความจำหลายสิบ GB
            for left, right in zip(edges[:-1].tolist(), edges[1:].tolist()):
                e = np.flatnonzero((a < right) & (b > left)); x, n = np.maximum(a[e], left), np.minimum(b[e], right); n = n - x; at = np.repeat(x, n) + np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n); e = np.repeat(e, n); val = best[ch[e]] * (1 - (now[at] - q[e]) / h[e]); side = s[e] * v[ch[e]]
                key = (at * 7 + g[e]) * 2 + (side > 0); o = np.lexsort((ch[e], -val, fam[ch[e]], key)); e, at, val, key = e[o], at[o], val[o], key[o]; f = fam[ch[e]]; top = np.r_[True, (key[1:] != key[:-1]) | (f[1:] != f[:-1])]; e, at, val, key = e[top], at[top], val[top], key[top]
                first = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); tot = np.add.reduceat(val, first); m = at[first]; ok = tot >= cost[m] - 1e-9
                if which == "A" and ok.any():                                                            # ความแกว่งต่ำสุดที่เจ้าของไม้มีได้ = ผันผวน 24 ชม. · กลุ่มที่ไม่ถึงต้นทุนตกอยู่แล้ว ไม่ต้องคิดระยะ stop
                    k = np.repeat(ok, np.diff(np.r_[first, len(e)])); y, back = np.unique(e[k], return_inverse=True); bars = np.minimum(np.searchsorted(w.t, q[y]), len(w.t) - 1); sd = np.nan_to_num(w.desk.v[bars]) * np.sqrt(h[y].astype(int)) * PRICE; sd = np.array([core.after_stop(x, risk.stop(int(ch[z]), int(q[z]), h[z])) for x, z in zip(sd.tolist(), y.tolist())]); start = np.flatnonzero(np.r_[True, np.diff(key[k]) != 0]); ok[ok] = tot[ok] >= cost[m[ok]] + core.SURVIVE * np.minimum.reduceat(sd[back], start) ** 2 - 1e-9
                may[m[ok]] = True; k = may[at]; kept.append((e[k].astype(np.int32), at[k].astype(np.int32)))
            e, at = (np.concatenate(x) for x in zip(*kept)); del kept; miss.update((x, "กำไรคาดไม่ถึงเส้น") for x in now[~may].tolist()); lo, hi = np.searchsorted(at, np.arange(len(now))), np.searchsorted(at, np.arange(len(now)), "right"); mode = v.tolist(); rho = lambda x, sx, y, sy: over(x, mode[x], y, mode[y], Y)
            for p in np.flatnonzero(may).tolist():
                t = int(now[p])
                held = t < free
                if held and not (more and own and t > own.lock): miss[t] = why; continue
                E = e[lo[p]:hi[p]].tolist(); sig = [(int(ch[y]), int(fam[ch[y]]), int(s[y]), mu[ch[y], 0], mu[ch[y], 1], int(q[y]), h[y], risk(int(ch[y]), int(q[y]), h[y])) for y in E]
                if any(np.isinf(y[7]) for y in sig):                                                     # ข่าวใหญ่ที่ยังไม่มีประวัติพอ: ตัดช่องนั้นออก แล้วให้ช่องรองของครอบครัวเข้าแทน
                    full = np.flatnonzero((q <= t) & (end >= t)); sig = [y for y in ((int(ch[y]), int(fam[ch[y]]), int(s[y]), mu[ch[y], 0], mu[ch[y], 1], int(q[y]), h[y], risk(int(ch[y]), int(q[y]), h[y])) for y in full.tolist()) if np.isfinite(y[7])]
                x = core.decide(sig, t, rho, float(cost[p]), which)
                if isinstance(x, str): miss[t] = why if held else x; continue
                y, = np.flatnonzero((ch == x[1]) & (q <= t) & (end >= t)).tolist(); c, kind, gain = x[1], C[x[1]]["kind"], x[3] + float(cost[p]); no = None
                if held:                                                                                 # ถือไม้อยู่: ฝั่งเดียวกัน = ถือต่อ · ฝั่งตรงข้าม = สลับ (แผน §4.2)
                    if kind == "limit": no = HO.LIMIT
                    elif x[0] == own.side:
                        no = HO.SIDE if not (moves[0] and own.kind in HO.TIMED and kind in HO.TIMED and out[y] > own.out) else own.extend(t, delay, c, int(q[y]), float(h[y]), int(out[y]), gain)
                        if no is None: done[-1], free = own.trade, own.free; busy[-1] = busy[-1][0], free, why; continue
                    else:
                        own.note(t)
                        if not (moves[1] and x[3] > own.left(t)): no = HO.LESS
                    if no: miss[t] = no; told.add(t); continue
                d = enter_one(w, C, fill, delay, c, int(q[y]), int(out[y]), int(s[y]), x[0], t)
                if held:
                    if d is None or own.gone(d[0]): miss[t] = HO.NONE if d is None else HO.GONE; told.add(t); continue
                    done[-1] = own.close(d[0], c, t)
                free, why = blocked(C[c], int(q[y]), d); busy.append((t, free, why)); own = None
                if d is None: miss[t] = "ไม่มีราคาหรือไม่ได้ไม้"; continue
                done.append((*d[:6], c, *d[7:], float(h[y])))
                if which == "S": own = HO.Held(w, kind, d, c, h[y], fill.entry[1 if x[0] == s[y] else -1][0] if fill.entry else w.P[0][d[0]], t, int(q[y]), float(h[y]), int(out[y]), gain); log.append(own.log)
    A = np.array([y[0] for y in busy] + [2 ** 62])                                                   # นาทีที่ตัดไว้ก่อนแต่อยู่ระหว่างถือไม้ = เหตุคือถือไม้อยู่
    for t in miss:
        k = int(np.searchsorted(A, t)) - 1
        if k >= 0 and t < busy[k][1] and t not in told: miss[t] = busy[k][2]
    return done, miss


def system_slow(w, C, W, which, fill, swing, over, delay=0):
    """คำตอบอ้างอิงของ system: เดินทีละนาที ส่งทุกสัญญาณเข้า decide ไม่ตัดอะไรออก"""
    which = which[0]; risk = Risk(w, C, swing); done, miss, free, why = [], {}, -1, ""
    for Y, (mu, hold) in W.items():
        by = {}; v = np.where(mu[:, 1] > mu[:, 0], -1, 1)
        for c in range(len(C)):
            if mu[c].max() <= 0: continue
            H = hold[c, 0] if v[c] > 0 else hold[c, 1]
            for q, s, x in zip(C[c]["dec"].tolist(), C[c]["s"].tolist(), C[c]["out"].tolist()):
                if year0(Y) <= q < year0(Y + 1): by.setdefault(q, []).append((c, C[c]["row"], s, mu[c, 0], mu[c, 1], q, max(H if C[c]["kind"] in ("flip", "trail", "target", "limit") else x - q, 1.), x))
        for t in sorted(by):
            if t < free: miss[t] = why; continue
            new = {y[0]: y for k in range(core.AGE, -1, -1) for y in by.get(t - k, [])}                     # สัญญาณใหม่ของช่องแทนของเก่าก่อนเสมอ แม้ตัวใหม่จะถูกตัดเพราะข่าว (r29_rules.md)
            sig = [y[:7] + (risk(y[0], y[5], y[6]), y[7]) for y in new.values()]; sig = [y for y in sig if np.isfinite(y[7])]; cost = max(.39, w.hours[t // 60 % 24]) * w.mult[int(np.searchsorted(w.t, t)) - 1] * (which != "C"); x = core.decide([y[:8] for y in sig], t, lambda a, _, b, __: over(a, int(v[a]), b, int(v[b]), Y), cost, which)
            if isinstance(x, str): miss[t] = x; continue
            y = [y for y in sig if y[0] == x[1]][-1]; d = enter_one(w, C, fill, delay, x[1], y[5], y[8], y[2], x[0], t)
            free, why = blocked(C[x[1]], y[5], d)
            if d is None: miss[t] = "ไม่มีราคาหรือไม่ได้ไม้"; continue
            done.append((*d[:6], x[1], *d[7:], float(y[6])))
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


def goal(w, tr, miss, folder=None, first=2015, asked=None):
    """ตัดสินสามคำถามของวินด้วย Scripts/goal_measure.py · tr = ไม้ของ system · miss = {นาที: เหตุ} · asked = นาทีที่มีสัญญาณดิบใดๆ · โอกาส = นิยามของ IN-1 ไม่ขึ้นกับสัญญาณของระบบ
    ไม่ผ่าน = ไม่ผ่านทั้งที่ต้นทุน $0.39 และ $0.28 · ผ่าน = ผ่านที่ $0.39 · ข้อ (1) เป็นโอกาสทุนหมด แสดงอย่างเดียว ไม่ใช้ตัดสิน (r29_worth_plan.md) · คืนไม้และตัววัดที่ $0.39 ให้ worth.py ใช้ต่อ
    โอกาสที่ไม่ได้เข้า: เหตุคือเหตุแรกที่ code เขียนไว้ในช่วงโอกาสนั้น · ไม่มีการตัดสินใจเลย = ไม่มีสัญญาณ หรือมีสัญญาณดิบแต่ปีก่อนหน้าไม่มีหลักฐานกำไร"""
    import contextlib, io, in1_system as I1
    t = w.t; k = t < year0(2021); q = np.array(sorted(miss)); folder = folder or os.path.join(tempfile.mkdtemp(), "g"); seen, texts, got = [], [], None; A, Z = (GOAL.datetime.fromisoformat(x) for x in (f"{first}-01-01", "2021-01-01"))
    for name, col in (("39", 4), ("28", 5)):
        rows = [(int(t[y[0]]), max(int(t[y[1]]), int(t[y[0]]) + 1), y[2], y[col], max(y[10] + y[3] - y[col], -y[col]), y[3] - y[col], y[10], PRICE) for y in tr]
        if name == "39":
            op = []
            for a, z, v, why in I1.chances(t[k], np.vstack([w.P, w.V])[:, k], rows, start=year0(first)):
                j = int(np.searchsorted(q, a)); u = int(np.searchsorted(asked, a)) if asked is not None else 0; none = "มีสัญญาณแต่ไม่มีหลักฐานกำไรจากปีก่อน" if asked is not None and u < len(asked) and asked[u] < z else "ไม่มีสัญญาณ"; op.append((a, z, v, why and (miss[int(q[j])] if j < len(q) and q[j] < z else none)))
        d = f"{folder}{name}"; I1.write(d, rows, op); out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", newline="\n")
        with contextlib.redirect_stdout(out): GOAL.main([os.path.join(d, "trades.csv"), f"{first}-01-01", "2021-01-01", str(PRICE), os.path.join(d, "opps.csv")])
        out.flush(); text = out.buffer.getvalue().decode("utf-8"); three = dict(re.findall(r"\((\d)\) [^:]+: ([^·]+?) ·", text.strip().split("\n")[-1])); mine = GOAL.trades(GOAL.read(os.path.join(d, "trades.csv"), GOAL.COLS), A, Z); m = GOAL.measure(*GOAL.weeks(mine, A, Z), inner=3000); got = got or (mine, m); three["1"] = GOAL.v1(m); seen.append(three); texts.append(f"[ต้นทุน $0.{name}] ตัววัดเดิม ใช้ดูประกอบ ไม่ใช่คำตัดสิน\n" + "\n".join(text.strip().split("\n")[:-1]).replace(" (ใช้ตัดสิน)", "") + f"\nจำลองละเอียด: โอกาสทุนหมด 5 ปี {m[260]['ruin']:.2%} ขอบบน {m[260]['upper']:.2%} · ไม้ในโอกาส: {three['3']}")
    a, b = seen; return "\n".join(texts), op, {k: GOAL.YES if a[k] == GOAL.YES else GOAL.NO if a[k] == b[k] == GOAL.NO else GOAL.UNK for k in "123"}, got


def record(w, tags, tr, first, real, lo, hi, chance, got, late, skip, miss):
    """ไม้ของ system หรือ solo → คำตอบทุกข้อตามเป้าของวิน (worth.assess) · got = (ไม้, ตัววัด) จาก goal ซึ่งอ่านจากไฟล์ทศนิยม 6 ตำแหน่ง จึงยอมคลาด $0.000001"""
    y = np.array([z[:11] for z in tr], float).reshape(-1, 11); a, b = GOAL.datetime(first, 1, 1), GOAL.datetime(2021, 1, 1); mine, m = got or ([], None); assert len(mine) == len(y) and np.allclose([t["pnl"] for t in mine], y[:, 4], rtol=0, atol=1e-6), "ลำดับไม้ไม่ตรงกับที่ goal_measure อ่าน"
    return V_.assess(mine, y[:, 3], y[:, 5], w.desk.day[y[:, 1].astype(int)], tags.at(y[:, 0].astype(int)), tags.weeks(a, b), real, lo, hi, chance, m, a, b, late=late, skip=skip, miss=miss)


def edge(w, x, g, net, low, k, n):
    """→ (จำนวนไม้, ขอบล่างที่ $0.39, ขอบบนที่ $0.28, กำไรเล็กสุดที่จับได้ 80%) · n = จำนวนระบบที่นับ"""
    s = T.tally(w.desk, x, g, net, low, k); q = crit("S", n, max(s["days"] - 1, 1)) if s["days"] >= 30 else np.nan; return s["n"], s["net"] - q * s["se"], s["low"] + q * s["se"], (q + .84) * s["se"]


def passed(w, fill, tr, shadow, op):
    """ไม้ที่ระบบข้ามมีกำไรไหม · (ค) ไม้ที่ระบบ C เข้าแต่ระบบนี้ไม่ได้เข้าในแท่งเดียวกันและไม่ได้ถือไม้อยู่ (ข) โอกาสที่ไม่มีหลักฐานหรือไม่มีสัญญาณ ลองกติกาที่รู้ก่อนเข้าสองแบบ: ตามและสวนแท่ง 5 นาทีที่สร้างโอกาส ถือ 60 นาที
    → (คำตัดสิน, ข้อความ, dict(n, lo, hi, find) ของไม้ใน (ค)) ไม่ผ่าน = มีแบบใดขอบล่างสูงกว่าศูนย์ · ผ่าน = ไม้ของ (ค) ขอบบนไม่เกินศูนย์หรือไม่มีเลย · นอกนั้นบอกไม่ได้ · ฝั่งที่เกิดจริงของโอกาสไม่ใช้ เพราะรู้ทีหลัง"""
    a, b = (np.array([y[k] for y in tr], int) for k in (0, 1)); S = [y for y in shadow if (lambda k: k < 0 or a[k] < y[0] and b[k] <= y[0])(int(np.searchsorted(a, y[0], "right")) - 1)]; say, bad, good, out = [], False, not S, dict(n=0); show = lambda name, n, lo, hi: f"{name} {n} ไม้ " + (f"ขอบล่าง {lo:+.2f} ขอบบน {hi:+.2f}" if np.isfinite(lo) and np.isfinite(hi) else "คิดขอบไม่ได้ เพราะไม่ถึง 30 วัน")
    if S: s = np.array([y[:6] for y in S], float); n, lo, hi, find = edge(w, s[:, 1].astype(int), s[:, 3], s[:, 4], s[:, 5], np.arange(len(s)), len(SYSTEMS)); bad |= lo > 0; good = hi <= 0; out = dict(n=n, lo=float(lo), hi=float(hi), find=float(find)); say.append(show("ไม้ที่ข้ามเพราะกำไรคาดไม่ถึงเส้น", n, lo, hi))
    q = np.array([y[0] for y in op if y[3] in ("ไม่มีสัญญาณ", "มีสัญญาณแต่ไม่มีหลักฐานกำไรจากปีก่อน")], np.int64); q = q[q + 60 <= w.cap.next(q)] if len(q) else q
    if len(q) >= 30:
        i = np.searchsorted(w.t, q) - 1; j = np.maximum(np.searchsorted(w.t, w.t[i] - 4), 0); way = np.where(w.P[3][i] >= w.P[0][j], 1, -1); fill.fixed = False; ok, e, R, _, _ = fill.raw(q, q + 60, "plain"); up = way[ok] > 0
        for name, v in (("ตาม", 1), ("สวน", -1)): g, net, low, x, _ = (np.where(up, m, n) for m, n in zip(R[v], R[-v])); n, lo, hi, _ = edge(w, x, g, net, low, np.arange(len(x)), len(SYSTEMS)); bad |= lo > 0; say.append(show(f"โอกาสที่ระบบไม่เห็น {name}แท่ง 5 นาที", n, lo, hi))
    say.append(f"โอกาสที่ระบบไม่เห็น {len(q)} ครั้ง: คำว่าผ่านครอบเฉพาะโอกาสที่ระบบเห็น"); return GOAL.NO if bad else GOAL.YES if good else GOAL.UNK, " · ".join(say), out


def solo(w, c, r, fill):
    """ไม้ของสูตรเดี่ยวหนึ่งบรรทัดในตารางผล รูปแบบเดียวกับ system"""
    R = fill(c)[0]; dist = fill.dist; first = r["by"]; out = []
    for v in (1, -1) if r["way"].startswith("ทิศ") else (1 if r["way"] == "ตาม" else -1,):
        row, i, g, net, low, x, st = R[v]; q, free, _ = clockwork(w, c, row, i, x, st); y = w.t[i].astype("M8[m]").astype("M8[Y]").astype(int) + 1970; k = np.isin(y, [n for n in first if first[n] == v]) if r["way"].startswith("ทิศ") else y >= c["first"]; out += [(int(q[m]), int(free[m]), (int(i[m]), int(x[m]), int(c["s"][row[m]]) * v, float(g[m]), float(net[m]), float(low[m]), c["id"], 0., 0., 0., float(dist[v][m]) * PRICE)) for m in np.flatnonzero(k)]
    out.sort(key=lambda y: y[0]); k = single(np.array([y[0] for y in out]), np.array([y[1] for y in out])); return [out[m][2] for m in k]


def lost(all39, gross, real, hi, pays):
    """กำไรหายที่ไหน (r30_stronger_plan.md §3) · ตรวจจากบนลงล่าง ใช้แถวแรกที่ตรง · all39 gross = ขอบล่างของไม้ทั้งหมดที่ $0.39 และก่อนต้นทุน · hi = ขอบบนที่ $0.28 · ใช้อ่านผลเลือกงานถัดไป ไม่ใช้ตัดสิน"""
    if real == "มีกำไรจริง": return "มีกำไรและคุ้ม" if pays == V_.PAYS else "มีกำไร แต่ไม่คุ้มหรือยังบอกไม่ได้ว่าคุ้ม"
    if real == SAME: return "มีกำไร แต่ใช้ยืนยันไม่ได้"
    if all39 > 0: return "กำไรหายเมื่อเข้าช้า หรืออยู่แค่ชั่วโมงแรกของสัปดาห์"
    if hi <= 0: return "มีแรง แต่ไม่พอจ่ายต้นทุน" if gross > 0 else "ไม่เห็นแรงที่พอจ่ายต้นทุน"
    return "มีแรง ยังบอกไม่ได้ว่าพอจ่ายต้นทุนไหม" if gross > 0 else "บอกไม่ได้"


def low39(w, tr, s):
    """ขอบล่างที่ $0.39 ของระบบรวม (r29_rules.md §4) = ค่าต่ำกว่าระหว่างรวมและไม่รวมไม้ในชั่วโมงแรกของสัปดาห์ · ไม่รวมแล้วเหลือน้อยกว่า 30 วัน = ลบอนันต์ · s = ผลของ score ที่มีไม้อย่างน้อย 30 วัน"""
    a = np.array(tr, float); q = crit("S", len(SYSTEMS), s["days"] - 1); z = T.tally(w.desk, a[:, 1].astype(int), a[:, 3], a[:, 4], a[:, 5], np.flatnonzero(~w.fresh[a[:, 0].astype(int)])); return min(s["net"] - q * s["se"], z["net"] - q * z["se"]) if np.isfinite(z["se"]) else -np.inf


def judge(w, tr, miss, s, first=2015, shadow=(), fill=None, C=(), asked=None, folder=None, tags=None, log=None):
    """คำตัดสินของระบบรวม ตรึงก่อนเปิดทอง · log = ช่องทุกช่องที่เปิด ยืด หรือสลับไม้ของ S · มีกำไรจริง = ขอบล่างหลังหักจำนวนระบบทั้งหมด (ส่วนแบ่ง 1%) สูงกว่าศูนย์ที่ $0.39 ทั้งรวมและไม่รวมชั่วโมงแรกของสัปดาห์ และเข้าช้า 1 นาทียังมีกำไร
    ไม้ในโอกาส (goal_measure) กับไม้ที่ข้าม (passed) เป็นคนละคำตอบ รวมกันใน worth.final ที่เดียว (r29_worth_plan.md §11.2) · ทุน $100 สภาวะ สม่ำเสมอ และคุ้มค่าเครื่อง = worth.py · มีไม้จากช่อง same = ใช้ยืนยันไม่ได้ · chance และผลแยกฝั่งซื้อขายเป็นข้อมูลประกอบ ไม่ใช้ตัดสิน"""
    tags = tags or V_.Tags(w); none = "ไม่มีระบบรวม (ไม่มีไม้)"; done = lambda r, real, lo, hi, chance, got, skip="ไม่มีไม้", gone=None: dict(r, real=real, worth=record(w, tags, tr, first, real, lo, hi, chance, got, (s.get("late") or [None])[0], skip, gone))
    if not tr: return done(dict(goal=None, text=""), none, 0., 0., "ไม่มีไม้", None)
    a = np.array(tr, float); i, x = a[:, 0].astype(int), a[:, 1].astype(int); text, op, three, got = goal(w, tr, miss, folder, first=first, asked=asked); skip, said, gone = passed(w, fill, tr, shadow, op); same = sum(any(C[c].get("same") for c in z) for z in ([l["ch"] for l in log] if log else [[y[6]] for y in tr])); side = {n: (int(k.sum()), float(a[k, 4].mean()) if k.any() else np.nan) for n, k in (("ซื้อ", a[:, 2] > 0), ("ขาย", a[:, 2] < 0))}
    if s["days"] < 30: return done(dict(side=side, skip=said, goal=three, text=text), "บอกไม่ได้ (ไม้น้อยกว่า 30 วัน)", -np.inf, np.inf, three["3"], got, skip, gone)
    q = crit("S", len(SYSTEMS), s["days"] - 1); lo = low39(w, tr, s); hi = s["low"] + q * s["se"]
    real = "มีกำไรจริง" if lo > 0 and s["late"][0] > 0 else "ไม่มีกำไร" if hi <= 0 else "บอกไม่ได้"; real = SAME if real == "มีกำไรจริง" and same else real
    where = lost(s["net"] - q * s["se"], s["gross"] - q * s["se"], real, hi, V_.pays(len(tr), V_.income(len(tr), lo, GOAL.datetime(first, 1, 1), GOAL.datetime(2021, 1, 1)), V_.income(len(tr), hi, GOAL.datetime(first, 1, 1), GOAL.datetime(2021, 1, 1)), V_.COST))
    return done(dict(where=where, same=same, skip=said, lo39=lo, hi28=hi, find=(q + .84) * s["se"], vol=(s["gross"] - s["low"]) / (s["gross"] + q * s["se"]) if s["gross"] + q * s["se"] > 0 else np.inf, week=len(tr) / ((year0(2021) - year0(first)) / 10080), side=side, goal=three, entered=float(np.mean([y[3] == "" for y in op])) if op else np.nan, text=text), real, lo, hi, three["3"], got, skip, gone)


def fake_world(seed, years=9, effect=0., span=None):
    """ราคาจำลองเต็มช่วง: แกว่งเปลี่ยนตามเวลา หางหนา นาทีหาย พักกลางวัน spread กว้างเป็นช่วง · effect = แรงต่อนาทีที่วิ่ง 15 นาทีแล้วไปต่อ"""
    first = year0(2012) // DAY; n = span or int(365.25 * years); t, P, V, X = sig_bars.fake(seed, first, n) if not effect else L.follow_world(effect, seed) if span == 1000 and first == 15300 else planted(seed, first, n, effect); g = np.random.default_rng([seed, 9]); sp = .3 * (1 + (g.random(len(t)) < .02) * g.exponential(2, len(t))); cal = sig_clock.fake_calendar(); m = lambda d, h: sig_clock.C.server(F.NY, d, h); cal["news"] = [[m(d, "08:30") for d in cal["jobs"]], [m(d, "08:30") for d in cal["cpi"]], [m(d, h) for d, h in cal["fomc"]]]; cal["jobs_min"] = cal["news"][0]
    if len(X.get("early", ())) == 2: m, s = X["early"]; i = np.minimum(np.searchsorted(t, m), len(t) - 1); X["early"] = m, s, np.tile(np.stack([0 * m, P[1][i] / P[0][i] - 1, P[2][i] / P[0][i] - 1], 1), 3)      # เหมือน real.early แบบ flat
    hours = np.array([float(r.split(",")[1]) for r in open(os.path.join(HERE, "..", "db1_cost.csv")).read().split()[1:]]); return World(t, P, V, sp, hours, X, cal)


def planted(seed, first, n, b):
    t, P, V, X = sig_bars.fake(seed, first, n); return t, path(len(t), seed, b), V, X


def path(m, seed, b=0.):
    """ราคาจำลอง m นาที ไม่มีแนวโน้ม · b = แรงต่อนาทีที่วิ่ง 15 นาทีแล้วไปต่อ (0 = ไม่มีผล)"""
    g = np.random.default_rng([seed, 5]); z = np.repeat(np.exp(g.normal(0, .4, m // 97 + 1)), 97)[:m]; e = (g.normal(0, 1, m) * z).tolist(); z = z.tolist(); c = [0.] * m; f = 1 / 2e-4 / 15 ** .5; from_math = __import__("math").tanh
    for i in range(1, m): c[i] = c[i - 1] + 2e-4 * (e[i] + b * z[i] * from_math((c[i - 1] - c[i - 16 if i > 16 else 0]) / z[i] * f))
    c = np.log(1500) + np.array(c); o = np.r_[c[0], c[:-1]]; return sig_bars.cents(np.exp(np.stack([o, *sig_bars.bridge(o, c, 2e-4 * np.array(z), seed), c])))


def minutes(C):
    """ทุกนาทีที่มีสัญญาณอย่างน้อยหนึ่งช่อง เรียงเวลา ไม่ซ้ำ"""
    D = [c["dec"] for c in C if len(c["dec"])]; a = min(int(d.min()) for d in D); z = np.zeros(max(int(d.max()) for d in D) - a + 1, bool)
    for d in D: z[d.astype(np.int64) - a] = True
    return np.flatnonzero(z) + a


def whole(w, learners, say=print, keep=None, also=(), thin=False):
    """keep = โฟลเดอร์เก็บไม้และโอกาสของทุกตัวที่ถูกตัดสินสามข้อ (ใช้คิดโอกาสผ่านขั้น 5) · also = สูตรเดี่ยว (ชื่อ, ทิศ) ที่ต้องเก็บและคิดเข้าช้าแม้ชุดนี้ไม่ผ่าน (ชุดแท่งบาง และตัวที่มีกำไรจริงที่ราคาฐานเมื่อคิดที่ราคาทองอื่น) โดยไม่เปลี่ยนคำตอบกำไร · thin = ชุดแท่งบาง: ข้ามผลต่าง S − B ซึ่งตารางโอกาสไม่อ่าน · แบบปิดช่องยังเดิน เพราะข้อสอบหลักใช้แท่งบางได้ถ้าปี 2021+ มีแท่งต่อวันน้อย (r31_exam_order.md §4)"""
    put = lambda n: None if keep is None else os.path.join(keep, n)
    s = time.time(); C = cells(w, learners); say(f"ช่อง {len(C)} · แถว 235/236 {sum(c['pool'] == 'I' for c in C)} · {time.time() - s:.0f} วินาที"); rows, G, N, H = table(w, C); say(f"ตารางผล {len(rows)} บรรทัด · {time.time() - s:.0f} วินาที"); f = Fill(w); good = []
    for r in rows:
        r["real"], r["late"] = verdict(r, 1.), None
        if r["real"] in ("มีกำไรจริง", SAME): r["late"] = late(w, C[r["id"]], 1 if r["way"] == "ตาม" else -1, f, r["by"]); r["real"] = verdict(r, r["late"][0])
        elif (r["name"], r["way"]) in also and r["n"]: r["late"] = late(w, C[r["id"]], 1 if r["way"] == "ตาม" else -1, f, r["by"])
        if r["real"] in ("มีกำไรจริง", SAME) or (r["name"], r["way"]) in also and r["n"]: good.append(r)
        if r["late"] and C[r["id"]]["kind"] == "tick": r["sec5"] = late(w, C[r["id"]], 1 if r["way"] == "ตาม" else -1, f, r["by"], ((True, 3),))[0]                  # แถว 285: late = วินาทีที่ 8 และนาทีถัดไป · พิมพ์วินาทีที่ 5 คู่กัน (r29_math.md หัวข้อ 3)
    W = weights(G, N, H, w.desk.days, C); sw, ov, tags = Swing(w), Overlap(w, C, f), V_.Tags(w); S, logs = {}, {}
    W0 = weights(G, N, H, w.desk.days, C, True); asked = minutes(C); shadow = {k: system(w, C, x, "C", f, sw, ov)[0] for k, x in (("", W), ("0", W0))}
    if learners and len(learners) == len(L.RUN): n = sum(map(F.cells, F.A + F.B)); assert sum(not c.get("system", False) for c in C) == n and {c["row"] for c in C} == {d["rows"][0] for d in F.A + F.B}, ("จำนวนช่องไม่ตรง defs.py", len(C), n, {d["rows"][0] for d in F.A + F.B} ^ {c["row"] for c in C})
    for r in good:
        c = C[r["id"]]; tr = solo(w, c, r, f); assert len(tr) == r["n"], (r["name"], len(tr), r["n"]); text, op, r["goal"], got = goal(w, tr, {}, put(f"{r['id']}_{r['way']}_"), first=2021 - r["years"], asked=c["dec"]); r["worth"] = record(w, tags, tr, 2021 - r["years"], r["real"], r["lo39"], r["hi28"], r["goal"]["3"], got, r["late"][0], V_.UNSEEN, None); r["goal_text"] = "\n".join(V_.story(r["worth"])) + "\n" + text; say(f"สูตรเดี่ยว {r['name']} {r['way']}: {V_.first_line(r['worth'])}")
    for k in SYSTEMS: x = W0 if k.endswith("0") else W; log = []; tr, miss = system(w, C, x, k, f, sw, ov, 0, log); S[k] = score(w, tr), tr, miss; more = [score(w, system(w, C, x, k, f, sw, ov, z)[0])["net"] for z in (1, 2)]; S[k][0].update(chance=chance(w, tr), late=more); S[k][0].update(judge(w, tr, miss, S[k][0], shadow=shadow[k[1:]], fill=f, C=C, asked=asked, folder=put(k + "_"), tags=tags, log=log)); logs[k] = log; say(f"ระบบ {k}: { {a: b for a, b in S[k][0].items() if a not in ('text', 'worth')} } · {time.time() - s:.0f} วินาที")
    for k in () if thin else ("S", "S0"): S[k][0].update(versus=versus(w, C, W0 if k == "S0" else W, k, S, logs[k], f, sw, ov)); say(f"ผลต่าง {k} − {k.replace('S', 'B')}: {S[k][0]['versus']}")
    shut = {z: weights(G, N, H, w.desk.days, C, z, F.SEEN21) for z in (False, True)}                 # เดินซ้ำโดยปิดช่องของสูตรที่เคยเห็นปี 2021+ เพิ่ม (r31_exam_order.md §4) ใช้แสดงโอกาสผ่านข้อสอบหลักคู่กัน
    for k in SYSTEMS:
        tr, miss = system(w, C, shut[k.endswith("0")], k, f, sw, ov); z = score(w, tr); z.update(lo39=low39(w, tr, z) if z["days"] >= 30 else None, own=sum(any(C[c]["row"] in F.SEEN21 for c in z) for z in ([l["ch"] for l in logs[k]] or [[y[6]] for y in S[k][1]]))); S[k][0]["closed"] = z; say(f"ระบบ {k} ปิดช่องแถว {F.SEEN21}: {z} · {time.time() - s:.0f} วินาที")
        if tr: goal(w, tr, miss, put(k + "x_"), asked=asked)
    return C, rows, S, (G, N, H, W), good


def versus(w, C, W, k, S, log, fill, swing, over):
    """S ได้เงินมากกว่า B ไหม (r30_stronger_plan.md §4.4) · each = เงินต่อครั้งเมื่อเปิดความสามารถทีละอย่าง (รายงาน) · left = กำไรที่เหลือที่คาดเทียบกับที่ได้จริง (รายงาน)"""
    years = (year0(2021) - year0(2015)) / DAY / 365.25; B = S[k.replace("S", "B")][1]; r = HO.versus(w.desk.day, S[k][1], B, years); n = {m: sum(z[1] == m for y in log for z in y["moves"]) for m in ("ถือต่อ", "สลับ")}; each = {}
    for m, on in (("ถือต่อ", (True, False)), ("สลับ", (False, True))): one = []; tr = system(w, C, W, k, fill, swing, over, 0, one, on)[0]; c = sum(z[1] == m for y in one for z in y["moves"]); each[m] = [c, (sum(y[4] for y in tr) - sum(y[4] for y in B)) / c if c else None]
    q = np.array([z for y in log for z in y["left"]], float).reshape(-1, 2); return dict(r, moves=n, each=each, limit=sum(z == HO.LIMIT for z in S[k][2].values()), left=[len(q), *(q.mean(0).tolist() if len(q) else (None, None))])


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
                        e = i[at[y]]; j = min(int(np.searchsorted(t, z)), len(t) - 1); q = (cap[y] if c["kind"] == "flip" else z) - t[e]; d = float(T.distance(D.v[e:e + 1], np.array([q]))[0]); g = {"trail": True} if c["kind"] == "trail" else {}
                        if c["kind"] == "target": g = {"target": (.005 if c["row"] == 276 else d) * w.P[0][e]}; d = .01 if c["row"] == 276 else d
                        offer = (s, d * w.P[0][e], z, g)
                    else: offer = "ไม่มีราคา"
                book.step((int(t[b]), *w.P[:3, b], D.path.hf[b]), offer)
            z = [d[:3] for d in book.done]; seen[tag] += len(z); assert mine == z, (tag, v, len(mine), len(z), next((p for p in zip(mine + [0], z + [0]) if p[0] != p[1]), None))
    assert {k[1] for k in seen} == {"plain", "flip", "trail", "target", "limit"}, seen; print("การต่อไม้ตรงกับ Book", sum(seen.values()), "ไม้", len(seen), "แบบ", seen, flush=True)


BUSY = {"ถือไม้อยู่", "มีคำสั่งรออยู่"}


def easier(tr, miss, sh, gone):
    """ระบบ C (sh, gone) ต้องรับทุกไม้ที่ระบบ B (tr, miss) รับ เว้นตอนที่ C ถือไม้หรือมีคำสั่งรออยู่ · นาทีที่ไม่อยู่ใน miss = นาทีที่เข้าได้ → (เหตุที่ C ไม่เข้าในนาทีที่ B เข้า, ไม้ที่เหมือนกัน, ไม้ของ C ที่ B ไม่มี)
    จำนวนไม้ของ C ไม่จำเป็นต้องมากกว่า เพราะ C ติดถือไม้ที่ B ข้าม"""
    from collections import Counter
    a, b = ({(y[0], y[1], y[2], y[6]) for y in z} for z in (tr, sh)); return dict(Counter(v for t, v in gone.items() if t not in miss)), len(a & b), len(b - a)


def judged():
    """คำตัดสินของระบบรวมทั้งสายบนราคาจำลอง: ตอบครบสามคำถาม ทุกโอกาสที่ไม่ได้เข้ามีเหตุ และเกณฑ์กำไรคิดซ้ำได้"""
    w = fake_world(2, span=1500); C = cells(w, names=set(sorted(sig_in1.NAMES)[::60])); rows, G, N, H = table(w, C); W = {2015: weights(G, N, H, w.desk.days, C)[2015]}; f = Fill(w); g = np.random.default_rng(0); m = np.where(g.random(W[2015][0].shape) < .3, g.exponential(.35, W[2015][0].shape), 0) * (np.arange(2) == g.integers(0, 2, (len(C), 1))); W[2015] = m, W[2015][1]; sw, ov = Swing(w), Overlap(w, C, f)
    tr, miss = system(w, C, W, "B", f, sw, ov); s = score(w, tr); s["late"] = [score(w, system(w, C, W, "B", f, sw, ov, 1)[0])["net"]]; sh, gone = system(w, C, W, "C", f, sw, ov); asked = minutes(C); j = judge(w, tr, miss, s, shadow=sh, fill=f, C=C, asked=asked); text, op, _, got = goal(w, tr, miss, asked=asked); why, both, more = easier(tr, miss, sh, gone); back = easier(sh, gone, tr, miss); print(f"B {len(tr)} ไม้ C {len(sh)} ไม้ · นาทีที่ B เข้าแต่ C ไม่เข้า {why} · เข้าเหมือนกัน {both} · C เข้าแต่ B ไม่เข้า {more} · สลับบทบาท (ต้องถูกจับ) {back[0]}", flush=True); assert set(why) <= BUSY and both == len(tr) - sum(why.values()) and more > 0 and not set(back[0]) <= BUSY
    try: record(w, V_.Tags(w), tr[::-1], 2015, "", 0., 0., "", got, None, V_.UNSEEN, None); raise SystemExit("JUDGE FAIL ลำดับไม้ที่สลับไม่ถูกจับ")
    except AssertionError as z: assert "ลำดับไม้ไม่ตรง" in str(z), z
    allow = {""} | set(miss.values()) | {"ไม่มีสัญญาณ", "มีสัญญาณแต่ไม่มีหลักฐานกำไรจากปีก่อน"}; a = np.array([w.t[y[0]] for y in tr]); z = np.array([w.t[y[1]] for y in tr]); assert set(j["goal"]) == {"1", "2", "3"} and set(j["goal"].values()) <= {GOAL.YES, GOAL.NO, GOAL.UNK}, j; assert op and all(y[3] in allow for y in op)
    for y in op: assert (y[3] == "") == bool(((a < y[1]) & (z > y[0]) | (a >= y[0]) & (a < y[1])).any()), y
    for y in tr:
        c = C[y[6]]; h = c["hold"] if c["kind"] == "limit" else None; top = w.desk.v[y[0]] * 2 * PRICE
        assert abs(y[10] - .01 * PRICE) < 1e-6 if c["row"] == 276 and c["kind"] == "target" else abs(y[10] - min(top * h ** .5, 15)) < 1e-6 if h else 0 < y[10] <= min(15, top * 1440 ** .5) + 1e-6, (c["name"], y)
    lo = np.mean([y[4] for y in tr]) - float(stats.t.ppf(1 - SHARE["S"] / len(SYSTEMS) / 2, s["days"] - 1)) * s["se"]; assert j["lo39"] <= lo + 1e-9; j.pop("text"); assert j["worth"]["n"] == len(tr) and j["worth"]["starts"] == 72 and len(j["worth"]["group"]) == 6; print("\n".join(V_.story(j.pop("worth")))); print(text, "\nเหตุที่ไม่ได้เข้า", {k: sum(y[3] == k for y in op) for k in {y[3] for y in op}}, "\n", j, "\nJUDGE PASS โอกาส", len(op), "ไม้", len(tr), flush=True)


def swap(w, z, cut):
    """โลกที่เหมือน w ทุกอย่างก่อนนาที cut แล้วเปลี่ยนเป็นโลก z ทั้งราคา นาทีที่หาย spread และตลาดอื่น"""
    a, b = w.t < cut, z.t >= cut; k = w.P[3][a][-1] / z.P[0][b][0]; other = {n: tuple(np.concatenate([np.asarray(x)[np.asarray(w.other[n][0]) <= cut], np.asarray(y)[np.asarray(z.other[n][0]) > cut]]) for x, y in zip(w.other[n], z.other[n])) for n in w.other}
    return World(np.r_[w.t[a], z.t[b]], np.c_[w.P[:, a], z.P[:, b] * k], np.r_[w.V[a], z.V[b]], np.r_[w.sp[a], z.sp[b]], w.hours, other, w.cal)


def nofuture(cuts=6, learners=("255RL", "316", "54", "051", "033"), fault=None):
    """เปลี่ยนอนาคตตั้งแต่นาทีตัดสินใจ: สัญญาณ ทิศ เวลาออกตามแผน ระยะ stop และไม้ของระบบรวมที่เข้าก่อนจุดนั้นต้องเหมือนเดิมทุกตัว
    fault = ใส่ข้อผิดที่รู้ (RL บอกเวลาออกล่วงหน้า · stop จากแท่งที่ออกจริง) ต้องถูกจับได้ · RL ใช้แบบไม่คิดต้นทุน เพราะบนราคาสุ่มแบบคิดต้นทุนแทบไม่เปิดไม้ให้ตรวจ"""
    if L.RUN["255RL"] is L.rl:
        L.RUN["255RL"] = lambda d: L.rl(d, 0, 0)
        try: return nofuture(cuts, learners, fault)
        finally: L.RUN["255RL"] = L.rl
    names = set(sorted(sig_in1.NAMES)[::60]); a, z = (fake_world(s, span=1500) for s in (2, 3)); g = np.random.default_rng(11); bad = []; total = 0
    def build(w):
        C = cells(w, learners, names=names); f = Fill(w)
        if fault == "RL": [c.update(kind="plain") for c in C if c["name"] == "255 · RL"]
        return C, f
    A, fa = build(a); n = len(A); m = np.where(g.random((n, 2)) < .3, g.exponential(.35, (n, 2)), 0) * (np.arange(2) == g.integers(0, 2, (n, 1))); H = g.uniform(3, 400, (n, 2)); rare = np.unique(np.concatenate([c["dec"] for c in A if 30 < len(c["dec"]) < 3000])); rl = next(c["dec"] for c in A if c["name"] == "255 · RL"); mid = lambda x: x[(x > year0(2015) + 60 * DAY) & (x < year0(2015) + 300 * DAY)]; at = np.concatenate([g.choice(mid(rare), cuts // 2, replace=False), g.choice(mid(rl), cuts - cuts // 2, replace=False)]); assert len(rl) > 1000, ("RL ไม่มีไม้ให้ตรวจ", len(rl))
    one = {k: system(a, A, {2015: (m, H)}, k, fa, Swing(a), Overlap(a, A, fa)) for k in "ABC"} if not fault else {}
    for cut in map(int, at):
        b = swap(a, z, cut); B, fb = build(b); assert [c["name"] for c in A] == [c["name"] for c in B]
        for x, y in zip(A, B):
            i, j = x["dec"] <= cut, y["dec"] <= cut; same = np.array_equal(x["dec"][i], y["dec"][j]) and np.array_equal(x["s"][i], y["s"][j]) and (x["kind"] == "flip" or np.array_equal(x["out"][i], y["out"][j]))
            if same and x["pool"] == "O":
                p, q = ([(int(u.t[e]), round(float(d), 12)) for e, d in zip(R[1][1], f_.dist[1]) if u.t[e] < cut] for u, f_, R in ((a, fa, fa(x)[0]), (b, fb, fb(y)[0]))); same = p == q
            if not same: bad.append((cut, x["name"]))
        for k in one: u = system(b, B, {2015: (m, H)}, k, fb, Swing(b), Overlap(b, B, fb)); p, q = ([(int(w.t[y[0]]), y[2], y[6], round(y[10], 9)) for y in s[0] if w.t[y[0]] < cut] for w, s in ((a, one[k]), (b, u))); total += len(p); bad += [] if p == q else [(cut, "ระบบ " + k, next((v for v in zip(p + [0], q + [0]) if v[0] != v[1]), None))]; bad += [] if all(u[1].get(t) == r for t, r in one[k][1].items() if t < cut) else [(cut, "เหตุ " + k)]
        print("จุดตัด", cut, "ต่าง", len(bad), bad[-3:], flush=True)
        if fault and bad: break
    if fault: assert bad and all("RL" in x[1] for x in bad), bad[:3]; print("จับข้อผิดที่ใส่ได้", bad[:2]); return
    s = Swing(a); m = 0
    for z in a.news:
        for e in z[(z > year0(2014)) & (z < year0(2015) + 100 * DAY)][:8]:
            for d in (-30, -5, 1, 5, 20, 40, 59):
                now = int(e) + d; i = int(np.searchsorted(a.t, now)) + 1; c = SimpleNamespace(t=a.t[:i], lp=a.lp[:i], news=a.news, desk=SimpleNamespace(v=a.desk.v[:i])); m += 1        # เหลือถึงราคาเปิดของแท่งแรกหลังตัดสินใจเท่านั้น
                for h in (3, 10, 15, 30, 55): one, two = s(now, h), Swing(c)(now, h); assert one == two, (now, int(e), h, one, two)
    assert not bad and total > 300, (total, bad[:10]); print("NOFUTURE PASS จุดตัด", cuts, "ช่อง", n, "ไม้ของระบบที่เทียบ", total, "จุดข่าว", m, flush=True)


def selftest(part=""):
    """ระบบรวมแบบเร็วต้องได้ไม้เดียวกับแบบเดินทีละนาที · น้ำหนักไม่ขึ้นกับอนาคต"""
    global BLOCK, SPAN
    BLOCK, SPAN = 50_000, 3 * DAY + 611; names = set(sorted(sig_in1.NAMES)[::60]); total = 0                               # ช่วงเล็กกว่าใช้จริง เพื่อให้รอยต่อระหว่างช่วงถูกตรวจ
    for seed, b in ((1, .15), (2, 0.)):
        if part not in ("", str(seed)): continue                                                           # แบ่งรันขนานได้: 1 · 2 · rest
        w = fake_world(seed, effect=b, span=1500); C = cells(w, names=names); chain(w, C, 200000); rows, G, N, H = table(w, C); days = w.desk.days; W = weights(G, N, H, days, C); G2 = G.copy(); k = days >= year0(2015) // DAY; G2[k] = -3 * G2[k]; assert np.array_equal(weights(G2, N, H, days, C)[2015][0], W[2015][0]); W = {2015: W[2015]}; f = Fill(w); sw, ov = Swing(w), Overlap(w, C, f); same_fast(w, C, f, ov); assert np.array_equal(minutes(C), np.unique(np.concatenate([c["dec"] for c in C])))
        if not b: g = np.random.default_rng(0); W[2015] = np.where(g.random(W[2015][0].shape) < .3, g.exponential(.35, W[2015][0].shape), 0) * (np.arange(2) == g.integers(0, 2, (len(C), 1))), W[2015][1]                     # น้ำหนักสุ่ม ให้มีไม้และเหตุครบแบบ
        for which in "ABC":
            for delay in (0, 1): s = time.time(); a = system(w, C, W, which, f, sw, ov, delay); s1 = time.time() - s; z = system_slow(w, C, W, which, f, sw, ov, delay); same = {k: (a[1].get(k), v) for k, v in z[1].items() if a[1].get(k) != v}; print(f"seed {seed} {which} ไม้ {len(a[0])} / {len(z[0])} เหตุ {len(a[1])} / {len(z[1])} ต่างเหตุ {len(same)} · เร็ว {s1:.0f} ช้า {time.time() - s - s1:.0f} วินาที", list(same.items())[:3], flush=True); assert a[0] == z[0], next((x, y) for x, y in zip(a[0] + [0], z[0] + [0]) if x != y); assert set(a[1]) == set(z[1]) and all(y[0] == "กำไรคาดไม่ถึงเส้น" and y[1] in ("สองฝั่งเท่ากัน", "ไม่มีสัญญาณ") for y in same.values()), list(same.items())[:5]; total += len(a[0])
    if part in ("", "rest"): judged(); nofuture(); nofuture(3, ("255RL",), "RL")
    assert total > 200 or part == "rest", total; print("SELFTEST PASS", part or "ครบ", "ไม้", total)


if __name__ == "__main__":
    limit_memory()
    if sys.argv[1:2] == ["world"]:
        seed, kind = int(sys.argv[2]), sys.argv[3]; w = fake_world(seed, effect=.05 if kind == "ฝัง" else 0.); C, rows, S, _, good = whole(w, () if "quick" in sys.argv else tuple(L.RUN)); print("มีกำไรจริง", len(good), "ช่อง"); [print(" ", g["name"], g["way"], g["n"], round(g["net"], 3), round(g["lo39"], 3), g["late"]) for g in good[:15]]
    elif sys.argv[1:2] == ["--selftest"] and sys.argv[2:] in ([], ["1"], ["2"], ["rest"]): selftest(*sys.argv[2:])
    elif sys.argv[1:] == ["--judge"]: judged()
    elif sys.argv[1:] == ["--nofuture"]: nofuture(); nofuture(3, ("255RL",), "RL")
    else: print(__doc__)
