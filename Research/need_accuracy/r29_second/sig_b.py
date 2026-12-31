"""Independent signal program B: written only from r29/defs.py (table A, EXACT[0]) and r29_plan/rules/math.md.
sig_b.py <in.pkl> <out.pkl> [row ...]   |   sig_b.py --selftest [path of defs.py]
Output {(row, var, leave): [(decision minute, side, out minute), ...]}  one triple per table entry and per enter item, in table order.
q = decision minute (server clock). Price at q = log close of the last bar that started before q, at most 5 minutes old."""
import os
import pickle
import sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

NY, LN, TK, IN, DU, IS, SV, FR = ("America/New_York", "Europe/London", "Asia/Tokyo", "Asia/Kolkata", "Asia/Dubai", "Europe/Istanbul",
                                  "Europe/Helsinki", "Europe/Berlin")
ZONE = {z: ZoneInfo(z) for z in (NY, LN, TK, IN, DU, IS, SV, FR)}
EPOCH, DAY = datetime(1970, 1, 1), timedelta(days=1)
WK, NIGHT = (0, 1, 2, 3, 4), (6, 0, 1, 2, 3)
END = ("clock", NY, "16:50")
VAR276 = ("stop 1% เป้า 0.5% ของราคาเข้า นับจากฝั่งที่เข้า (สวนทิศ = stop และเป้ากลับข้างด้วยระยะเท่าเดิม)", "stop ร่วมของแผน")
WEEKDAY = ("จันทร์", "อังคาร", "พุธ", "พฤหัส", "ศุกร์")
ROWS = (30, 66, 67, 73, 76, 85, 175, 180, 196, 197, 199, 201, 204, 216, 221, 223, 225, 227, 246, 261, 270, 271, 272, 273, 275, 276, 279)


# ---------- clocks ----------
def moment(zone, day, hhmm):
    """The instant (UTC) at which the wall clock of `zone` shows hh:mm on `day`."""
    h, m = map(int, hhmm.split(":"))
    return datetime(day.year, day.month, day.day, h, m, tzinfo=ZONE[zone]).astimezone(timezone.utc)


def server(inst):
    d = inst.astimezone(ZONE[SV]).replace(tzinfo=None) - EPOCH
    return d.days * 1440 + d.seconds // 60


def leave_at(inst, leave):
    """Out minute: hold = q + minutes; clock = first time after q that this clock shows hh:mm."""
    if leave[0] == "hold":
        return server(inst) + leave[1]
    day = inst.astimezone(ZONE[leave[1]]).date()
    out = moment(leave[1], day, leave[2])
    if out <= inst:
        out = moment(leave[1], day + DAY, leave[2])
    return server(out)


START = (date(2012, 1, 1) - date(1970, 1, 1)).days * 1440


# ---------- holidays ----------
def easter(y):
    """Gregorian Easter Sunday (Meeus/Jones/Butcher)."""
    a, b, c = y % 19, y // 100, y % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    n = h + l - 7 * m + 114
    return date(y, n // 31, n % 31 + 1)


def nth(y, m, wd, n):
    """n-th weekday wd of the month; n = -1 is the last one."""
    if n > 0:
        first = date(y, m, 1)
        return first + timedelta((wd - first.weekday()) % 7 + 7 * (n - 1))
    last = date(y + m // 12, m % 12 + 1, 1) - DAY
    return last - timedelta((last.weekday() - wd) % 7)


def us_holidays(y):
    """US market holidays by rule. Saturday moves to Friday (not New Year), Sunday moves to Monday."""
    def seen(d):
        return d - DAY if d.weekday() == 5 else d + DAY if d.weekday() == 6 else d
    out = {nth(y, 1, 0, 3), nth(y, 2, 0, 3), easter(y) - 2 * DAY, nth(y, 5, 0, -1), seen(date(y, 7, 4)), nth(y, 9, 0, 1), nth(y, 11, 3, 4),
           seen(date(y, 12, 25))}
    if date(y, 1, 1).weekday() != 5:
        out.add(seen(date(y, 1, 1)))
    if y >= 2022:
        out.add(seen(date(y, 6, 19)))
    return out


def uk_holidays(y):
    """England bank holidays, with substitute days and the one-off changes."""
    e = easter(y)
    ny = date(y, 1, 1)
    while ny.weekday() > 4:
        ny += DAY
    out = {ny, e - 2 * DAY, e + DAY, nth(y, 5, 0, 1), nth(y, 5, 0, -1), nth(y, 8, 0, -1)}
    for d in (date(y, 12, 25), date(y, 12, 26)):
        if d.weekday() > 4:
            d += 2 * DAY                                        # Sat 25 -> Mon 27, Sun 26 -> Tue 28; Sun 25 -> Tue 27, Sat 26 -> Mon 28
        out.add(d)
    gone = {2012: [nth(2012, 5, 0, -1)], 2020: [nth(2020, 5, 0, 1)], 2022: [nth(2022, 5, 0, -1)]}
    new = {2011: [date(2011, 4, 29)], 2012: [date(2012, 6, 4), date(2012, 6, 5)], 2020: [date(2020, 5, 8)],
           2022: [date(2022, 6, 2), date(2022, 6, 3), date(2022, 9, 19)], 2023: [date(2023, 5, 8)]}
    return (out - set(gone.get(y, ()))) | set(new.get(y, ()))


def is_us_holiday(d):
    return d in us_holidays(d.year)


def quarter_last_business_day(y, q):
    d = date(y + q // 4, q * 3 % 12 + 1, 1) - DAY
    while d.weekday() > 4 or is_us_holiday(d):
        d -= DAY
    return d


# ---------- opening times of row 271 ----------
def open_india(d):
    return "10:00" if d <= date(2018, 12, 30) else "09:00"


def open_dubai(d):
    return "08:30" if d < date(2012, 6, 4) else "07:00"


def open_istanbul(d):
    return "09:15" if d < date(2013, 10, 7) else "09:10" if d < date(2016, 11, 14) else "09:30"


# ---------- market ----------
class Market:
    def __init__(self, data):
        self.t = np.asarray(data["t"], dtype=np.int64)
        assert self.t.size and np.all(np.diff(self.t) > 0), "bar times must increase"
        close = np.asarray(data["P"], dtype=float)[3]
        assert close.size == self.t.size and np.all(np.isfinite(close)) and np.all(close > 0), "bad close"
        self.logc = np.log(close)
        self.cal = data["cal"]
        self.box = {k: data[k] for k in ("ip_up", "gotobi") if k in data}
        d0 = (EPOCH + timedelta(minutes=int(self.t[0]))).date()
        d1 = (EPOCH + timedelta(minutes=int(self.t[-1]))).date()
        self.days = [d0 + DAY * k for k in range(-1, (d1 - d0).days + 3)]
        self.closes = None

    def calendar(self, name):
        got = self.cal[name] if name in self.cal else self.box[name]
        return got

    def price(self, q, old=5):
        i = int(np.searchsorted(self.t, q, "left")) - 1
        return float(self.logc[i]) if i >= 0 and q - int(self.t[i]) - 1 <= old else None

    def move(self, a, b):
        """Sign of the change from minute a to minute b; None when a price is missing or nothing moved."""
        x, y = self.price(a), self.price(b)
        return None if x is None or y is None or x == y else (1 if y > x else -1)

    def day_closes(self):
        """Daily closes: price known at 17:00 New York, Monday-Friday, at most 300 minutes old; days with none are left out."""
        if self.closes is None:
            self.closes = [(q, p) for d in self.days if d.weekday() < 5 for q in [server(moment(NY, d, "17:00"))] for p in [self.price(q, 300)]
                           if p is not None]
        return self.closes


def table(M, points, leaves, cap=False):
    """points = [(instant, side)] -> {leave: triple}. cap = rows entered on an event: no entry when the out time is after the next 16:50 New York."""
    points = sorted((p for p in points if p[1] is not None and server(p[0]) >= START and M.price(server(p[0])) is not None), key=lambda p: p[0])
    res = {}
    for lv in leaves:
        got = []
        for inst, side in points:
            q, out = server(inst), leave_at(inst, lv)
            if not cap or out <= leave_at(inst, END):
                got.append((q, side, out))
        a = np.array(got, dtype=np.int64).reshape(-1, 3)
        res[lv] = (a[:, 0], a[:, 1], a[:, 2])
    return res


def compute(data, rows=ROWS):
    M, res = Market(data), {}

    def put(row, var, leaves, points, cap=False):
        for lv, tri in table(M, points, leaves, cap).items():
            res.setdefault((row, var, lv), []).append(tri)

    def clock(zone, hhmm, days, side=1, only=None):
        """Every local date whose weekday is in `days`; hhmm and side may be functions of the date (side also of the instant)."""
        out = []
        for d in M.days:
            if d.weekday() in days and (only is None or only(d)):
                inst = moment(zone, d, hhmm(d) if callable(hhmm) else hhmm)
                out.append((inst, side(d, inst) if callable(side) else side))
        return out

    def since(zone, hhmm, back=0):
        """Side = direction from hh:mm (same local date, or `back` calendar days before) to q."""
        return lambda d, inst: M.move(server(moment(zone, d - DAY * back, hhmm)), server(inst))

    def after(zone, news, wait, measured):
        """News at (date, hh:mm): enter `wait` minutes after it, side = direction of the first `measured` minutes."""
        out = []
        for d, hhmm in sorted(set(news)):
            a = moment(zone, d, hhmm)
            out.append((a + timedelta(minutes=wait), M.move(server(a), server(a + timedelta(minutes=measured)))))
        return out

    H = lambda *m: [("hold", x) for x in m]
    hours = lambda h: NIGHT if h > 17 else WK

    def r30(): put(30, "", H(240) + [END], clock(SV, "09:00", WK, since(SV, "08:00")))

    def r66():
        put(66, "", [("clock", NY, "13:30")], clock(NY, "08:20", WK, -1))
        put(66, "", [("clock", SV, "07:10")], clock(SV, "02:00", WK, 1))

    def r67():
        put(67, "", [("clock", NY, "19:00")], clock(NY, "18:05", NIGHT))
        for h in [19, 20, 21, 22, 23, *range(16)]:
            put(67, "", H(60), clock(NY, f"{h:02d}:00", hours(h)))
        put(67, "", [END], clock(NY, "16:00", WK))

    def r73():
        def side(d, inst):
            e = d                                               # the New York day that has just ended (16:50 already passed at 18:05)
            while e.weekday() > 4:
                e -= DAY
            return M.move(server(moment(NY, e - DAY, "17:00")), server(moment(NY, e, "16:50")))
        put(73, "", [END], clock(NY, "18:05", NIGHT, side))

    def r76():
        pts = clock(NY, "18:05", NIGHT)                         # leaves at 16:50 New York on the next date
        out_day = lambda p: p[0].astimezone(ZONE[NY]).date() + DAY
        for k, name in enumerate(WEEKDAY):
            put(76, name, [END], [p for p in pts if out_day(p).weekday() == k])
        for m in range(1, 13):
            put(76, f"เดือน {m}", [END], [p for p in pts if out_day(p).month == m])

    def r85():
        jobs, cpi = ([(d, "08:30") for d in M.calendar(k)] for k in ("jobs", "cpi"))
        fomc = [(d, h) for d, h in M.calendar("fomc")]
        for name, news in (("จ้างงาน", jobs), ("CPI", cpi), ("FOMC", fomc), ("รวมสามข่าว", jobs + cpi + fomc)):
            put(85, name, H(15, 60), after(NY, news, 6, 5), cap=True)

    def r175(): put(175, "", H(60), clock(TK, "09:55", WK))
    def r180(): put(180, "", [("clock", NY, "13:29")], clock(NY, "13:00", WK, since(NY, "13:30", 1)))
    def r196(): put(196, "", H(60) + [END], clock(LN, "16:05", WK))
    def r197(): put(197, "", [("clock", NY, "02:00")], clock(NY, "18:05", NIGHT))

    def r199():
        put(199, "", [("clock", NY, "12:00")], clock(NY, "18:05", range(7), only=lambda d: is_us_holiday(d + DAY)), cap=True)

    def r201():
        winter = lambda d: not moment(NY, d, "19:00").astimezone(ZONE[NY]).dst()
        put(201, "", H(60), clock(NY, "19:00", NIGHT, only=winter))

    def r204(): put(204, "", H(60, 240), after(FR, [(d, "13:45") for d in M.calendar("ecb")], 6, 5), cap=True)

    def r216():
        put(216, "08:20–08:50", H(30, 60, 240), clock(NY, "08:50", WK, since(NY, "08:20")))
        put(216, "09:30–10:00", H(30, 60, 240), clock(NY, "10:00", WK, since(NY, "09:30")))

    def r221():
        days = sorted(set(M.calendar("auction")))
        put(221, "", [("clock", NY, "12:59")], [(moment(NY, d, "12:00"), -1) for d in days], cap=True)
        put(221, "", H(60) + [END], [(moment(NY, d, "13:05"), 1) for d in days], cap=True)

    def r223():
        last = {quarter_last_business_day(y, q) for y in range(M.days[0].year, M.days[-1].year + 1) for q in (1, 2, 3, 4)}
        put(223, "", [END], clock(NY, "09:00", WK, only=last.__contains__), cap=True)

    def r225():
        for hhmm in ("10:30", "15:00"):
            held = [(d, hhmm) for d in M.days if d.weekday() < 5 and d not in uk_holidays(d.year)
                    and not (hhmm == "15:00" and d.month == 12 and d.day in (24, 31))]
            put(225, hhmm, H(3, 15), after(LN, held, 1, 1), cap=True)

    def r227():
        def side(d, inst):
            e = d - DAY                                         # last New York close: 17:00 on the previous Monday-Friday date
            while e.weekday() > 4:
                e -= DAY
            return M.move(server(moment(NY, e, "17:00")), server(inst))
        for hhmm in ("10:00", "13:30", "15:00"):
            put(227, "", H(60), clock(NY, hhmm, WK, side))

    def r246():
        gotobi = set(M.calendar("gotobi"))
        fix = [("clock", TK, "09:55")]
        put(246, "", fix, clock(TK, "03:00", (1, 2, 3, 4), -1, gotobi.__contains__))
        put(246, "", fix, clock(TK, "08:05", WK, -1, gotobi.__contains__))
        put(246, "", H(60), clock(TK, "09:55", WK, 1, gotobi.__contains__))

    def r261():
        up = M.calendar("ip_up")
        put(261, "", H(15), [(moment(NY, d, "09:30"), -int(np.sign(up[d])) or None) for d in sorted(set(M.calendar("ip"))) if d in up], cap=True)

    def r270():
        put(270, "ทุกวัน", H(60), clock(NY, "15:45", WK, -1))
        put(270, "พุธ", H(60), clock(NY, "15:45", (2,), -1))
        put(270, "ทุกวัน", H(60), clock(NY, "18:05", NIGHT, 1))
        put(270, "พุธ", H(60), clock(NY, "18:05", (2,), 1))

    def r271():
        for zone, opens in ((IN, open_india), (DU, open_dubai), (IS, open_istanbul)):
            put(271, "", H(60), clock(zone, opens, WK))

    def r272(): put(272, "", [END], clock(NY, "14:00", (4,)))

    def r273():
        q = np.arange(-(-max(int(M.t[0]), START) // 15) * 15, int(M.t[-1]) + 7, 15, dtype=np.int64)
        i = np.searchsorted(M.t, q, "left") - 1
        q = q[(i >= 0) & (q - M.t[np.maximum(i, 0)] - 1 <= 5)]
        stop = np.array([server(moment(NY, d, "16:50")) for d in M.days + [M.days[-1] + DAY]], dtype=np.int64)
        nxt = stop[np.searchsorted(stop, q, "right")] if q.size else q
        for m in (3, 5, 15):
            k = q[q + m <= nxt]
            res.setdefault((273, "", ("hold", m)), []).append((k, np.ones(k.size, dtype=np.int64), k + m))

    def r275(): put(275, "", H(120), clock(NY, "18:05", (6,)))

    def r276():
        def side(d, inst):
            q = server(inst)
            past = [p for s, p in M.day_closes() if s <= q][-5:]
            now = M.price(q)
            return -1 if len(past) == 5 and now is not None and now < sum(past) / 5 else None
        pts = clock(NY, "02:00", WK, side)
        for v in VAR276:
            put(276, v, [("clock", NY, "09:45")], pts)

    def r279(): put(279, "", [("clock", LN, "10:29")], clock(LN, "10:00", WK, -1))

    todo = {int(n[1:]): f for n, f in locals().items() if n[0] == "r" and n[1:].isdigit()}
    assert set(todo) == set(ROWS)
    for r in rows:
        todo[r]()
    return res


# ---------- selftest ----------
def made_up(seed=3, first=date(2011, 12, 1), weekdays=400, future_from=None):
    """Random market: Sunday 18:00 to Friday 17:00 New York, one hour closed each day, some minutes missing, closed on three holidays."""
    rng, spans, d, n = np.random.default_rng(seed), [], first, 0
    while n < weekdays:
        if d.weekday() < 5:
            n += 1
            if d not in (date(d.year, 1, 1), date(d.year, 12, 25), easter(d.year) - 2 * DAY):
                spans.append(np.arange(server(moment(NY, d - DAY, "18:00")), server(moment(NY, d, "17:00"))))
        d += DAY
    t = np.concatenate(spans)
    keep = rng.random(t.size) > .02
    for s in rng.choice(t.size - 20, 300, replace=False):
        keep[s:s + rng.integers(3, 20)] = False                 # longer holes, so that prices get too old
    t = t[keep]
    c = np.exp(np.log(1500) + np.cumsum(rng.normal(0, 3e-4, t.size)))
    c = np.round(c, 2)
    o = np.concatenate([c[:1], c[:-1]])
    P = np.array([o, np.maximum(o, c) + .05, np.minimum(o, c) - .05, c])
    days = [first + DAY * k for k in range((d - first).days)]
    gotobi = set()
    for x in days:
        if x.day in (5, 10, 15, 20, 25, 30):
            while x.weekday() > 4:
                x -= DAY
            gotobi.add(x)
    ip = [x for x in days if x.day == 16 and x.weekday() < 5]
    cal = dict(jobs=[x for x in days if x.weekday() == 4 and x.day < 8], cpi=[x for x in days if x.day == 15 and x.weekday() < 5],
               ecb=[x for x in days if x.weekday() == 3 and x.day < 8], auction=[x for x in days if x.weekday() in (1, 2) and 8 <= x.day < 15], ip=ip,
               fomc=[(x, "14:00" if x.month % 2 else "12:30") for x in days if x.weekday() == 2 and x.day > 23],
               ip_up={x: 1 if k % 3 else -1 for k, x in enumerate(ip) if k}, gotobi=gotobi)
    return dict(t=t, P=P, V=np.ones(t.size), mult=np.ones(t.size), other={}, cal=cal)


def at_server(y, m, d, hh, mm):
    return ((date(y, m, d) - date(1970, 1, 1)).days * 24 + hh) * 60 + mm


def same(a, b, upto=None):
    """Are the two results equal (up to and including a decision minute)?"""
    if set(a) != set(b):
        return False
    for k in a:
        if len(a[k]) != len(b[k]):
            return False
        for x, y in zip(a[k], b[k]):
            if upto is not None:
                x, y = [v[x[0] <= upto] for v in x], [v[y[0] <= upto] for v in y]
            if not all(np.array_equal(u, v) for u, v in zip(x, y)):
                return False
    return True


def cut(D, q):
    k = D["t"] < q
    return {**D, "t": D["t"][k], "P": D["P"][:, k], "V": D["V"][k], "mult": D["mult"][k]}


def selftest(defs_path):
    fails = []

    def check(name, ok, note=""):
        print(("ok   " if ok else "FAIL ") + name + (f" · {note}" if note else ""), flush=True)
        if not ok:
            fails.append(name)

    # 1 clocks, worked out by hand: (zone, date, local time) -> server wall time (dd hh:mm)
    hand = [
        (NY, (2012, 1, 16), "08:30", (16, 15, 30), "both winter: 13:30 UTC"), (NY, (2012, 3, 12), "08:30", (12, 14, 30), "US summer only: 12:30 UTC"),
        (NY, (2012, 3, 26), "08:30", (26, 15, 30), "both summer"), (NY, (2012, 10, 29), "08:30", (29, 14, 30), "EU back, US not yet"),
        (NY, (2012, 11, 5), "08:30", (5, 15, 30), "both winter again"), (NY, (2012, 3, 11), "18:05", (12, 0, 5), "Sunday the US clock changed: 22:05 UTC"),
        (NY, (2012, 3, 4), "18:05", (5, 1, 5), "winter Sunday: 23:05 UTC"), (NY, (2018, 11, 4), "18:05", (5, 1, 5), "Sunday the US clock went back"),
        (LN, (2012, 1, 16), "10:30", (16, 12, 30), "always +2"), (LN, (2012, 3, 12), "10:30", (12, 12, 30), "US change does not matter"),
        (LN, (2012, 3, 26), "15:00", (26, 17, 0), "summer"), (LN, (2012, 10, 29), "16:05", (29, 18, 5), "after EU change"),
        (TK, (2012, 1, 16), "09:55", (16, 2, 55), "00:55 UTC winter"), (TK, (2012, 3, 26), "09:55", (26, 3, 55), "summer"),
        (TK, (2012, 10, 29), "03:00", (28, 20, 0), "18:00 UTC the day before, winter"), (TK, (2012, 7, 10), "03:00", (9, 21, 0), "summer"),
        (IN, (2012, 1, 16), "10:00", (16, 6, 30), "04:30 UTC"), (IN, (2012, 3, 26), "10:00", (26, 7, 30), "summer"), (IN, (2018, 12, 31), "09:00", (31, 5, 30), "03:30 UTC"),
        (DU, (2012, 1, 16), "08:30", (16, 6, 30), "04:30 UTC"), (DU, (2012, 6, 4), "07:00", (4, 6, 0), "03:00 UTC summer"), (DU, (2012, 10, 29), "07:00", (29, 5, 0), "winter"),
        (IS, (2012, 1, 16), "09:15", (16, 9, 15), "same clock as the server"), (IS, (2012, 3, 26), "09:15", (26, 9, 15), "both summer"),
        (IS, (2015, 10, 26), "09:10", (26, 8, 10), "Turkey changed two weeks later than Finland"), (IS, (2016, 11, 14), "09:30", (14, 8, 30), "Turkey stays +3"),
        (IS, (2017, 7, 3), "09:30", (3, 9, 30), "both +3"), (FR, (2012, 3, 12), "13:45", (12, 14, 45), "Frankfurt always +1 h"), (SV, (2012, 3, 26), "09:00", (26, 9, 0), "server itself")]
    bad = [h for h in hand if server(moment(h[0], date(*h[1]), h[2])) != at_server(h[1][0], h[1][1], *h[3])]
    check("clock times against 29 dates worked by hand", len(hand) == 29 and not bad, str(bad) if bad else "")
    check("first minute of 2012 = 15,340 days", START == 15340 * 1440)
    outs = [(NY, (2012, 3, 11), "18:05", END, (12, 22, 50)), (NY, (2012, 3, 4), "18:05", END, (5, 23, 50)), (LN, (2012, 3, 12), "16:05", END, (12, 22, 50)),
            (NY, (2012, 3, 12), "18:05", ("clock", NY, "02:00"), (13, 8, 0)), (TK, (2012, 7, 10), "03:00", ("clock", TK, "09:55"), (10, 3, 55)),
            (SV, (2012, 3, 12), "02:00", ("clock", SV, "07:10"), (12, 7, 10)), (NY, (2012, 3, 12), "16:00", ("hold", 60), (12, 23, 0))]
    check("leave times worked by hand", all(leave_at(moment(z, date(*d), h), lv) == at_server(d[0], d[1], *w) for z, d, h, lv, w in outs))
    check("row 271 opening times on both sides of each change", [open_india(date(2018, 12, 28)), open_india(date(2018, 12, 31)), open_dubai(date(2012, 6, 1)), open_dubai(date(2012, 6, 4)),
          open_istanbul(date(2013, 10, 4)), open_istanbul(date(2013, 10, 7)), open_istanbul(date(2016, 11, 11)), open_istanbul(date(2016, 11, 14))]
          == ["10:00", "09:00", "08:30", "07:00", "09:15", "09:10", "09:10", "09:30"])

    # 2 holidays against lists from public knowledge
    D8 = lambda y, s: {date(y, *map(int, x.split("-"))) for x in s.split()}
    check("US holidays 2012 2015 2018 2020", us_holidays(2012) == D8(2012, "1-2 1-16 2-20 4-6 5-28 7-4 9-3 11-22 12-25")
          and us_holidays(2015) == D8(2015, "1-1 1-19 2-16 4-3 5-25 7-3 9-7 11-26 12-25")
          and us_holidays(2018) == D8(2018, "1-1 1-15 2-19 3-30 5-28 7-4 9-3 11-22 12-25")
          and us_holidays(2020) == D8(2020, "1-1 1-20 2-17 4-10 5-25 7-3 9-7 11-26 12-25"))
    check("UK holidays 2011 2012 2016 2020", uk_holidays(2011) == D8(2011, "1-3 4-22 4-25 4-29 5-2 5-30 8-29 12-26 12-27")
          and uk_holidays(2012) == D8(2012, "1-2 4-6 4-9 5-7 6-4 6-5 8-27 12-25 12-26")
          and uk_holidays(2016) == D8(2016, "1-1 3-25 3-28 5-2 5-30 8-29 12-26 12-27")
          and uk_holidays(2020) == D8(2020, "1-1 4-10 4-13 5-8 5-25 8-31 12-25 12-28"))
    check("last business day of a quarter", [quarter_last_business_day(*x) for x in ((2013, 1), (2018, 1), (2012, 2), (2012, 3), (2016, 4), (2017, 4))]
          == [date(2013, 3, 28), date(2018, 3, 29), date(2012, 6, 29), date(2012, 9, 28), date(2016, 12, 30), date(2017, 12, 29)])

    # 3 coverage against defs.py
    D = made_up()
    R = compute(D)
    if os.path.exists(defs_path):
        import runpy
        A = [a for a in runpy.run_path(defs_path)["A"] if a["rows"][0] in ROWS]
        want = {}
        for a in A:
            for v in a["var"]:
                for lv in a["leave"]:
                    want.setdefault((a["rows"][0], v, lv), []).extend((a["side"], e) for e in a["enter"])
        check("every var and leave of defs.py, and one triple per entry", set(want) == set(R) and all(len(want[k]) == len(R[k]) for k in want), f"{len(want)} keys, {sum(map(len, want.values()))} triples")
        wrong = []
        for k, items in want.items():
            for (side, e), (q, s, out) in zip(items, R[k]):
                if side in ("buy", "sell") and k[0] != 261 and not np.all(s == (1 if side == "buy" else -1)):
                    wrong.append(k)
                if e[0] == "at" and k[0] != 271:                # server minute -> local wall clock, the opposite way to the program
                    for m in q:
                        w = (EPOCH + timedelta(minutes=int(m))).replace(tzinfo=ZONE[SV]).astimezone(ZONE[e[1]])
                        if w.strftime("%H:%M") != e[2] or w.weekday() not in e[3]:
                            wrong.append((k, int(m)))
                            break
        check("written side, clock time and weekday of defs.py hold for every signal", not wrong, str(wrong[:3]) if wrong else "")
    else:
        check("defs.py found", False, defs_path)
    tri = [(k, x) for k, v in R.items() for x in v]
    check("out after decision, sorted, side +1 or -1, no doubles", all(np.all(o > q) and np.all(np.diff(q) > 0) and np.all(np.abs(s) == 1) and len(q) == len(s) == len(o) for _, (q, s, o) in tri))
    empty = sorted({k[:2] for k, (q, _, _) in tri if not q.size})
    check("every triple has signals on the made-up market", not empty, str(empty) if empty else f"{sum(x[0].size for _, x in tri):,} signals, {D['t'].size:,} bars")
    check("nothing before 2012", all(q[0] >= START for _, (q, _, _) in tri if q.size) and D["t"][0] < START)
    check("hold leaves are exact", all(np.all(o - q == k[2][1]) for k, (q, _, o) in tri if k[2][0] == "hold"))
    check("asking for one row gives the same as asking for all", all(same(compute(D, [r]), {k: v for k, v in R.items() if k[0] == r}) for r in (30, 85, 276)))

    # 4 price rule by a slow loop; every signal has a price at q
    t, c = D["t"], D["P"][3]
    M, rng = Market(D), np.random.default_rng(1)

    def slow(q):
        for back in range(1, 7):
            i = np.flatnonzero(t == q - back)
            if i.size:
                return float(np.log(c[i[0]]))
    qs = np.concatenate([rng.integers(t[0], t[-1], 1500), t[np.flatnonzero(np.diff(t) > 3)][:300] + rng.integers(1, 9, 300)])
    check("price at a minute equals a slow search", all(M.price(int(q)) == slow(int(q)) for q in qs), f"{sum(M.price(int(q)) is None for q in qs)} of {len(qs)} have no price")
    allq = np.unique(np.concatenate([x[0] for _, x in tri]))
    i = np.searchsorted(t, allq, "left") - 1
    check("every signal has a gold price at most 5 minutes old", np.all(allq - t[i] - 1 <= 5))

    # 5 no future: cut the data at a decision minute, or replace everything from it on
    qdep = np.unique(np.concatenate([x[0] for k, x in tri if k[0] in (30, 73, 85, 180, 204, 216, 225, 227, 276)]))
    cuts = [int(q) for q in np.concatenate([rng.choice(qdep, 25, replace=False), rng.choice(allq, 10, replace=False)])]
    check("cutting the data at a decision minute changes nothing up to it (35 cuts)", all(same(R, compute(cut(D, q)), q) for q in cuts))

    def scramble(q):
        P = D["P"].copy()
        P[:, D["t"] >= q] = 3000 - P[:, D["t"] >= q]
        return {**D, "P": P}
    check("changing prices from a decision minute on changes nothing up to it (10)", all(same(R, compute(scramble(q)), q) for q in cuts[:10]))
    true_price = Market.price
    try:                                                        # a program that reads the bar starting at q must be caught
        Market.price = lambda self, q, old=5: true_price(self, q + 1, old)
        wrong_R = compute(D)
        caught = sum(not same(wrong_R, compute(cut(D, q)), q) for q in cuts)
    finally:
        Market.price = true_price
    check("a program that looks one bar ahead is caught by the cut test", caught > 0, f"{caught} of {len(cuts)} cuts")

    # 6 upside-down prices
    o, h, l, cc = D["P"]
    I = compute({**D, "P": 1 / np.array([o, l, h, cc])})
    follow, bad = {30, 73, 85, 180, 204, 216, 225, 227}, []
    for k in R:
        for (q, s, out), (q2, s2, out2) in zip(R[k], I[k]):
            if k[0] == 276:
                ok = not np.intersect1d(q, q2).size and q.size and q2.size
            else:
                ok = np.array_equal(q, q2) and np.array_equal(out, out2) and np.array_equal(s2, -s if k[0] in follow else s)
            if not ok:
                bad.append(k)
    check("inverting prices flips rows 30 73 85 180 204 216 225 227, gives the other days in 276, leaves the rest alone", not bad, str(bad[:3]) if bad else "")
    both = all(set(np.unique(s)) == {-1, 1} for k, (q, s, _) in tri if k[0] in follow and q.size > 20)
    check("price-directed rows give both sides", both)

    # 7 direct second look at rows with a rule of their own (written from server minutes with loops)
    wall = lambda m, z: (EPOCH + timedelta(minutes=int(m))).replace(tzinfo=ZONE[SV]).astimezone(ZONE[z])
    q, s, _ = R[(225, "15:00", ("hold", 3))][0]
    check("row 225: no 15:00 round on 24 and 31 December or bank holidays, side = first minute", all(wall(m, LN).strftime("%H:%M") == "15:01" and (wall(m, LN).month, wall(m, LN).day) not in ((12, 24), (12, 31))
          and wall(m, LN).date() not in uk_holidays(wall(m, LN).year) and np.sign(slow(m) - slow(m - 1)) == e for m, e in zip(q, s)))
    q10 = [wall(m, LN).date() for m in R[(225, "10:30", ("hold", 3))][0][0]]
    check("row 225: 10:30 round is kept on 24 or 31 December", any((d.month, d.day) in ((12, 24), (12, 31)) for d in q10))
    q, s, _ = R[(85, "จ้างงาน", ("hold", 15))][0]
    check("row 85: enter at 08:36, side = 08:30 to 08:35", all(wall(m, NY).strftime("%H:%M") == "08:36" and np.sign(slow(m - 1) - slow(m - 6)) == e for m, e in zip(q, s)))
    u = R[(85, "รวมสามข่าว", ("hold", 15))][0][0]
    parts = np.unique(np.concatenate([R[(85, v, ("hold", 15))][0][0] for v in ("จ้างงาน", "CPI", "FOMC")]))
    check("row 85: the joint version is the union of the three", np.array_equal(u, parts))
    q, _, out = R[(201, "", ("hold", 60))][0]
    check("row 201: only US standard time, 19:00 New York = 09:00 Tokyo", all(wall(m, TK).strftime("%H:%M") == "09:00" for m in q))
    for m in (3, 5, 15):
        q = R[(273, "", ("hold", m))][0][0]
        loc = [(w.hour * 60 + w.minute) for w in (wall(x, NY) for x in q)]
        check(f"row 273 hold {m}: on the quarter hour, no trade over 16:50 New York", np.all(q % 15 == 0) and all(not (x <= 1010 < x + m) for x in loc) and (1005 in loc) == (m <= 5))
    n = {v: R[(76, v, END)][0][0].size for v in [*WEEKDAY, *[f"เดือน {m}" for m in range(1, 13)]]}
    base = R[(197, "", ("clock", NY, "02:00"))][0][0].size
    check("row 76: weekdays and months each add up to every night", sum(n[v] for v in WEEKDAY) == base == sum(v for k, v in n.items() if k not in WEEKDAY))
    check("row 76: named by the date it leaves", all(wall(o, NY).weekday() == k for k, v in enumerate(WEEKDAY) for o in R[(76, v, END)][0][2])
          and all(wall(o, NY).month == m for m in range(1, 13) for o in R[(76, f"เดือน {m}", END)][0][2]))
    q = R[(199, "", ("clock", NY, "12:00"))][0]
    check("row 199: leaves at 12:00 on a US holiday", all(is_us_holiday(wall(o, NY).date()) and wall(o, NY).hour == 12 for o in q[2]), f"{q[0].size} nights")
    q, s, _ = R[(261, "", ("hold", 15))][0]
    check("row 261: above average = sell, below = buy", all(D["cal"]["ip_up"][wall(m, NY).date()] == -e for m, e in zip(q, s)) and set(s) == {-1, 1})
    q = R[(276, VAR276[1], ("clock", NY, "09:45"))][0][0]
    base = []
    for m in range(int(t[0]), int(t[-1]) + 2):                  # by loop: closes seen so far
        if m % 60:
            continue
        w = wall(m, NY)
        if w.strftime("%H:%M") == "17:00" and w.weekday() < 5:
            j = np.searchsorted(t, m) - 1
            if j >= 0 and m - t[j] - 1 <= 300:
                base.append(np.log(c[j]))
        elif w.strftime("%H:%M") == "02:00" and w.weekday() < 5 and m >= START and len(base) >= 5 and slow(m) is not None:
            hit = slow(m) < np.mean(base[-5:])
            if hit != (m in q) and abs(slow(m) - np.mean(base[-5:])) > 1e-12:
                bad.append(m)
    check("row 276 equals a loop over daily closes", not bad, f"{q.size} days")
    wd = lambda key, i=0: sorted({wall(m, NY).weekday() for m in R[key][i][0]})
    print("weekdays with signals (New York, Monday = 0): row 73", wd((73, "", END)), "· row 180", wd((180, "", ("clock", NY, "13:29"))), "· row 227", wd((227, "", ("hold", 60))))
    print(f"{'FAILED: ' + '; '.join(fails) if fails else 'ALL PASS'}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest(sys.argv[2] if len(sys.argv) > 2 else "D:/workspace/Doc/T.me/R&D/Trellis/Research/need_accuracy/r29/defs.py"))
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    with open(sys.argv[1], "rb") as f:
        data = pickle.load(f)
    rows = [int(x) for x in sys.argv[3:]] or list(ROWS)
    unknown = [r for r in rows if r not in ROWS]
    if unknown:
        sys.exit(f"rows not in this program: {unknown}")
    res = compute(data, dict.fromkeys(rows))
    with open(sys.argv[2], "wb") as f:
        pickle.dump(res, f)
    print(f"{len(res)} keys, {sum(len(v) for v in res.values())} triples, {sum(x[0].size for v in res.values() for x in v)} signals")
