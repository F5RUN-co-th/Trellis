"""r29 สัญญาณของแถวที่เข้าตามนาฬิกาหรือปฏิทินข่าว · signals(ทอง, ปฏิทิน) → {(แถว, แบบ, เข้า, ออก): (นาทีตัดสินใจ, ทิศตามสมมติฐาน ±1, นาทีที่ต้องออก)}
ใช้เฉพาะแท่งที่ปิดก่อนนาทีตัดสินใจ · ทิศ 0 = วันนั้นไม่มีสัญญาณ ตัดออก · usage: sig_clock.py --selftest"""
import datetime as D, sys
from zoneinfo import ZoneInfo
import numpy as np
import clock as C, defs as F
NY, LN, FR, SV = F.NY, F.LN, "Europe/Berlin", F.SV


class Gold:
    """ราคาปิดที่รู้แล้ว ณ นาทีหนึ่ง"""
    def __init__(self, t, P): self.t, self.o, self.c = t, P[0], np.log(P[3])
    def at(self, q, old=5):
        """log ราคาปิดล่าสุดที่รู้ ณ นาที q (แท่งเริ่ม q−1 หรือก่อนหน้า) · เก่ากว่า old นาที = nan"""
        q = np.asarray(q); i = np.searchsorted(self.t, q) - 1; ok = i >= 0; i = np.maximum(i, 0); return np.where(ok & (q - self.t[i] - 1 <= old), self.c[i], np.nan)
    def ret(self, a, b, old=5): return self.at(b, old) - self.at(a, old)


day = lambda m: C.E0 + D.timedelta(int(m) // 1440)
nysrv = lambda d, h: C.server(NY, d, h)


def holidays():
    """วันหยุดสหรัฐที่ตลาดหุ้นปิด 2011–2020 จากกฎวันหยุด"""
    S = set(); nth = lambda y, m, w, n: D.date(y, m, 1) + D.timedelta((w - D.date(y, m, 1).weekday()) % 7 + 7 * (n - 1)); fix = lambda d: d - D.timedelta(1) if d.weekday() == 5 else d + D.timedelta(1) if d.weekday() == 6 else d
    for y in range(2011, 2021):
        a, b, c = y % 19, y // 100, y % 100; h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30; k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7; m = (a + 11 * h + 22 * k) // 451; e = D.date(y, (h + k - 7 * m + 114) // 31, (h + k - 7 * m + 114) % 31 + 1)
        last = D.date(y, 5, 31); S |= {nth(y, 1, 0, 3), nth(y, 2, 0, 3), e - D.timedelta(2), last - D.timedelta(last.weekday()), fix(D.date(y, 7, 4)), nth(y, 9, 0, 1), nth(y, 11, 3, 4), fix(D.date(y, 12, 25))} | ({D.date(y, 1, 1)} if D.date(y, 1, 1).weekday() < 5 else {D.date(y, 1, 2)} if D.date(y, 1, 1).weekday() == 6 else set())
    return S


class Days:
    """วันทำการนิวยอร์กที่มีราคา: ราคาปิด 17:00 (ใช้ราคาล่าสุดก่อน 17:00)"""
    def __init__(self, g):
        d = [C.E0 + D.timedelta(k) for k in range(int(g.t[0] // 1440), int(g.t[-1] // 1440) + 2)]; d = [x for x in d if x.weekday() < 5]; q = np.array([nysrv(x, "17:00") for x in d]); c = g.at(q, 300); ok = np.isfinite(c); self.q, self.c = q[ok], c[ok]; s = np.r_[0., np.cumsum(np.r_[0., np.diff(g.c)] ** 2)]; self.v = np.r_[np.nan, np.sqrt(np.diff(s[np.searchsorted(g.t, self.q)]))]                  # v = ความผันผวนของวัน จากการขยับทุกนาทีตั้งแต่ปิดวันก่อน
    def k(self, dec): return np.searchsorted(self.q, dec, "right") - 1                                           # วันล่าสุดที่ปิดแล้ว
    def back(self, dec, n): k = self.k(dec) - n; return np.where(k >= 0, self.c[np.maximum(k, 0)], np.nan)


def sign(row, var, g, w, dec):
    """ทิศดิบของเงื่อนไข (ก่อนตามหรือสวน)"""
    s = np.sign
    if row in (30, 64, 65): return s(g.ret(dec - 60, dec))
    if row == 73: k = w.k(dec); q = w.q[np.maximum(k, 0)]; return s(g.at(q - 10, 300) - w.back(dec, 1))
    if row == 180: return s(g.at(dec) - g.at([nysrv(prev(day(x)), "13:30") for x in dec], 60))
    if row == 216: return s(g.ret(dec - 30, dec))
    if row == 227: return s(g.at(dec) - w.back(dec, 0))
    if row == 276: return -(np.exp(g.at(dec)) < np.mean([np.exp(w.back(dec, n)) for n in range(5)], 0)).astype(float)
    if row == 329:
        r = w.v; k = w.k(dec); out = np.zeros(len(dec))
        for i, j in enumerate(k):
            if j >= 251 and r[j] >= np.nanquantile(r[j - 250:j], .9): out[i] = s(w.c[j] - w.c[j - 20])
        return out
    if row in (85, 204): return s(g.ret(dec - 6, dec - 1, 2))                                              # เข้า 6 นาทีหลังประกาศ ทิศจาก 5 นาทีแรก
    if row == 225: return s(g.ret(dec - 1, dec, 2))
    raise KeyError(row)


def winter(d): return not D.datetime(d.year, d.month, d.day, 19, tzinfo=ZoneInfo(NY)).dst()


def prev(d):
    d -= D.timedelta(1)
    while d.weekday() > 4: d -= D.timedelta(1)
    return d


def event_days(row, var, sig, cal):
    """→ นาทีตัดสินใจของแถวที่เข้าตามปฏิทิน"""
    at = lambda z, d, h, plus=0: C.server(z, d, h) + plus
    if row == 85: S = {"จ้างงาน": [(d, "08:30") for d in cal["jobs"]], "CPI": [(d, "08:30") for d in cal["cpi"]], "FOMC": cal["fomc"]}; S["รวมสามข่าว"] = sorted(sum(S.values(), [])); return [at(NY, d, h, 6) for d, h in S[var]]
    if row == 199: H = holidays(); return [at(NY, h - D.timedelta(1), "18:05") for h in sorted(H) if (h - D.timedelta(1)).weekday() != 5 and h.year > 2011]
    if row == 204: return [at(FR, d, "13:45", 6) for d in cal["ecb"]]
    if row == 221: return [at(NY, d, "12:00" if "ก่อน" in sig else "13:05") for d in cal["auction"]]
    if row == 223: H = holidays(); return [at(NY, last_day(y, m, H), "09:00") for y in range(2012, 2021) for m in (3, 6, 9, 12)]
    if row == 225: return [at(LN, d, "15:00", 1) if var == "15:00" else at(LN, d, "10:30", 1) for shut in (no_auction(),) for d in weekdays() if d not in shut and not (var == "15:00" and (d.month, d.day) in ((12, 24), (12, 31)))]
    if row == 261: return [at(NY, d, "09:30") for d in cal["ip"]]
    if row == 305:
        if sig.startswith("วันหยุด"): return [at(LN, d, "10:30") for d in sorted(uk())]
        H = holidays(); return [at(NY, d, "09:00") for y in range(2012, 2021) for d in [x for x in weekdays() if x.year == y and x.month == 1 and x not in H][5:10]]
    return None


def uk():
    """วันหยุดธนาคารอังกฤษ 2012–2020 ที่ทองยังซื้อขาย (ไม่รวมคริสต์มาส ปีใหม่ และศุกร์ประเสริฐ ซึ่งทองปิดหรือเกือบปิด)"""
    S = set(); mon = lambda y, m, n: D.date(y, m, 1) + D.timedelta(-D.date(y, m, 1).weekday() % 7 + 7 * (n - 1)); easter = [x + D.timedelta(3) for x in holidays() if x.month in (3, 4) and x.year > 2011]
    for y in range(2012, 2021): e = D.date(y, 5, 31); a = D.date(y, 8, 31); S |= {mon(y, 5, 1), e - D.timedelta(e.weekday()), a - D.timedelta(a.weekday())}
    return (S | set(easter) | {D.date(2012, 6, 4), D.date(2012, 6, 5), D.date(2020, 5, 8)}) - {D.date(2012, 5, 28), D.date(2020, 5, 4)}


def no_auction():
    """วันหยุดธนาคารอังกฤษครบทุกวัน 2012–2020 = ไม่มีประมูลทองลอนดอน (LBMA: ไม่ประกาศราคาในวันหยุดธนาคาร) · ใช้กับแถว 225 เท่านั้น"""
    S = uk() | {x for x in holidays() if x.month in (3, 4) and x.year > 2011}
    for y in range(2012, 2021): n = D.date(y, 1, 1); S |= {n + D.timedelta((7 - n.weekday()) % 7 if n.weekday() > 4 else 0)} | {d + D.timedelta(2 * (d.weekday() > 4)) for d in (D.date(y, 12, 25), D.date(y, 12, 26))}
    return S


def last_day(y, m, H):
    d = D.date(y + m // 12, m % 12 + 1, 1) - D.timedelta(1)
    while d.weekday() > 4 or d in H: d -= D.timedelta(1)
    return d


def weekdays(): return [x for x in (D.date(2012, 1, 1) + D.timedelta(k) for k in range(3288)) if x.weekday() < 5]


def hours(sig):
    """เวลาเข้าที่เปลี่ยนตามปี"""
    if sig.startswith("MCX"): return lambda d: "10:00" if d <= D.date(2018, 12, 30) else "09:00"
    if sig.startswith("ดูไบ"): return lambda d: "08:30" if d < D.date(2012, 6, 4) else "07:00"
    if sig.startswith("อิสตันบูล"): return lambda d: "09:15" if d < D.date(2013, 10, 7) else "09:10" if d < D.date(2016, 11, 14) else "09:30"


def signals(t, P, cal, rows=None):
    g = Gold(t, P); w = Days(g); out = {}
    for d in F.A:
        row = d["rows"][0]
        if rows and row not in rows or set(d["data"]) & {"silver", "tick", "spx", "gvz", "cot", "eurusd", "wti"} or row in (189, 59, 86, 70, 72, 74, 75): continue
        for v in d["var"]:
            for ei, e in enumerate(d["enter"]):
                if e[0] == "at": dec = np.array([x[0] for x in C.schedule(e, [], when=(lambda q: q in cal["gotobi"]) if row == 246 else winter if row == 201 else None, hhmm=hours(d["sig"]))])
                elif e[0] == "event": dec = event_days(row, v, d["sig"], cal); dec = None if dec is None else np.array(sorted(dec))
                else: dec = None
                if dec is None or not len(dec): continue
                s = np.full(len(dec), {"buy": 1., "sell": -1.}.get(d["side"], 0.))
                if row in (276, 261): s = sign(row, v, g, w, dec) if row == 276 else -np.array([cal["ip_up"][day(x)] for x in dec], float)
                elif d["side"] in ("follow", "fade"): s = np.nan_to_num(sign(row, v, g, w, dec)) * (1 if d["side"] == "follow" else -1)
                for x in d["leave"]:
                    z = np.array([C.leave(x, int(q)) for q in dec]); ok = np.nan_to_num(s) != 0
                    if e[0] == "event" and x[0] == "hold": ok &= np.array([C.capped(int(q), x[1]) for q in dec])
                    if row == 76: ok &= np.array([(day(q).weekday() == d["var"].index(v)) if d["var"].index(v) < 5 else day(q).month == d["var"].index(v) - 4 for q in z])
                    if e[0] == "event": ok &= np.array([(C.local(NY, q).weekday() < 5 or C.local(NY, q).hour >= 18) for q in dec])
                    out[(row, v, e[2] if e[0] == "at" else e[1], d["sig"][:12], x)] = (dec[ok], np.nan_to_num(s[ok]).astype(int), z[ok])
    return out


def fake_calendar():
    W = weekdays(); return dict(jobs=W[4::21], cpi=W[9::21], fomc=[(d, "14:00") for d in W[14::32]], ecb=W[11::30], auction=W[7::5], ip=W[10::21], ip_up={d: 1 if k % 3 else -1 for k, d in enumerate(W[10::21])}, gotobi=C.gotobi(set()))


def selftest():
    g = np.random.default_rng(4); t = np.arange(15300 * 1440, 16300 * 1440); ny = (t // 60) % 24; wd = (t // 1440 + 3) % 7; t = t[(wd < 5) & (ny != 0) & (g.random(len(t)) > .01)]; c = 1500 * np.exp(np.cumsum(g.normal(0, 2e-4, len(t)))); o = np.r_[c[0], c[:-1]]; P = np.stack([o, np.maximum(o, c), np.minimum(o, c), c]); cal = fake_calendar(); full = signals(t, P, cal); bad = []
    for cut in (15700 * 1440 + 777, 16100 * 1440 + 61, 16203 * 1440 + 1000):
        k = t < cut; part = signals(t[k], P[:, k], cal)
        for n in full:
            a, b = ({int(x): int(s) for x, s in zip(q[0], q[1]) if x <= cut} for q in (full[n], part[n]))
            if a != b: bad.append((cut, n, len(set(a.items()) ^ set(b.items()))))
    assert not bad, bad[:5]; Q = P.copy(); Q[[0, 1, 2, 3]] = 1500 ** 2 / P[[0, 2, 1, 3]]; m = signals(t, Q, cal)
    for n in full:
        d = next(x for x in F.A if x["rows"][0] == n[0])
        if d["side"] in ("follow", "fade") and n[0] != 276: assert np.array_equal(full[n][0], m[n][0]) and np.array_equal(full[n][1], -m[n][1]), n
        assert (full[n][2] > full[n][0]).all() and (np.diff(full[n][0]) >= 0).all(), n
    assert {D.date(2015, 5, 4), D.date(2015, 5, 25), D.date(2015, 8, 31), D.date(2015, 4, 6), D.date(2016, 3, 28)} <= uk() and len(uk()) == 37, len(uk()); assert len(holidays() & {D.date(2012, 4, 6), D.date(2015, 7, 3), D.date(2019, 11, 28), D.date(2017, 1, 2), D.date(2020, 5, 25), D.date(2016, 12, 26)}) == 6 and D.date(2011, 1, 1) not in holidays()
    shut = no_auction(); assert len(shut) == 73 and {D.date(2020, 1, 1), D.date(2020, 4, 10), D.date(2020, 4, 13), D.date(2020, 5, 8), D.date(2020, 5, 25), D.date(2020, 8, 31), D.date(2020, 12, 25), D.date(2020, 12, 28)} == {x for x in shut if x.year == 2020}, len(shut)      # ปี 2020 ตรงปฏิทินประมูลของ ICE
    assert not [n for n in full if n[0] == 225 and {day(x) for x in full[n][0]} & shut] and any(n[0] == 225 for n in full), "แถว 225 เข้าในวันที่ไม่มีประมูล"
    print("SELFTEST PASS ช่อง", len(full), "แถว", len({n[0] for n in full}), sorted({n[0] for n in full}), "ไม้น้อยสุด", min(len(v[0]) for v in full.values()))


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]: selftest()
