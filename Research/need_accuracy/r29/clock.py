"""r29 แปลงเวลาเข้า ("at", ...) และออก ("hold"/"clock") ใน defs.py เป็นนาที server · server = เวลาเฮลซิงกิ (EET, DST ยุโรป) · usage: clock.py --selftest"""
import datetime as D, functools, sys
from zoneinfo import ZoneInfo
import numpy as np
SV, NY, E0 = ZoneInfo("Europe/Helsinki"), ZoneInfo("America/New_York"), D.date(1970, 1, 1)
Z = functools.lru_cache(None)(ZoneInfo)


@functools.lru_cache(None)
def server(zone, day, hhmm):
    """วันและเวลาท้องถิ่น → นาที server"""
    x = D.datetime(day.year, day.month, day.day, int(hhmm[:2]), int(hhmm[3:]), tzinfo=Z(zone)).astimezone(SV); return (x.date() - E0).days * 1440 + x.hour * 60 + x.minute


def local(zone, minute):
    """นาที server → วันเวลาท้องถิ่น"""
    d, m = divmod(int(minute), 1440); return (D.datetime.combine(E0 + D.timedelta(d), D.time(m // 60, m % 60), SV)).astimezone(Z(zone))


def leave(x, start):
    """นาทีที่ต้องออกของไม้ที่ตัดสินใจนาที start"""
    if x[0] == "hold": return start + x[1]
    assert x[0] == "clock", x; day = local(x[1], start).date(); z = server(x[1], day, x[2]); return z if z > start else server(x[1], day + D.timedelta(1), x[2])


def capped(start, hold):
    """ไม้แบบถือตามนาทีที่จะเกิน 16:50 นิวยอร์กของวันทำการนั้น = ไม่เข้า"""
    return start + hold <= leave(("clock", "America/New_York", "16:50"), start)


def schedule(enter, exits, first=D.date(2012, 1, 1), last=D.date(2020, 12, 31), when=None, hhmm=None):
    """→ [(นาทีตัดสินใจ, [นาทีออกของแต่ละแบบ])] เรียงเวลา · when(วันท้องถิ่น) = เงื่อนไขวันเพิ่ม · hhmm(วัน) = เวลาเข้าที่เปลี่ยนตามปี"""
    _, zone, at, days = enter; out = []; d = first
    while d <= last:
        if d.weekday() in days and (when is None or when(d)): s = server(zone, d, hhmm(d) if hhmm else at); out.append((s, [leave(x, s) for x in exits]))
        d += D.timedelta(1)
    return out


def gotobi(holidays):
    """วันที่ 5 10 15 20 25 30 (ก.พ. ใช้วันสุดท้ายเมื่อไม่มีวันที่ 30) ตรงวันหยุด = วันทำการก่อนหน้า"""
    def back(d):
        while d.weekday() > 4 or d in holidays: d -= D.timedelta(1)
        return d
    S = set()
    for y in range(2012, 2021):
        for m in range(1, 13):
            end = (D.date(y + m // 12, m % 12 + 1, 1) - D.timedelta(1)).day; S |= {back(D.date(y, m, min(k, end))) for k in (5, 10, 15, 20, 25, 30)}
    return S


def selftest():
    f = lambda z, d, h: (lambda q: (q // 1440 - (d - E0).days, f"{q % 1440 // 60:02d}:{q % 60:02d}"))(server(z, d, h)); N, T, L = "America/New_York", "Asia/Tokyo", "Europe/London"
    for z, d, h, want in ((N, D.date(2015, 1, 14), "16:50", (0, "23:50")), (N, D.date(2015, 3, 16), "16:50", (0, "22:50")), (N, D.date(2015, 7, 14), "16:50", (0, "23:50")), (N, D.date(2015, 10, 28), "18:05", (1, "00:05")), (N, D.date(2015, 1, 14), "18:05", (1, "01:05")), (N, D.date(2015, 3, 16), "18:05", (1, "00:05")),
                          (T, D.date(2015, 1, 14), "09:55", (0, "02:55")), (T, D.date(2015, 7, 14), "09:55", (0, "03:55")), (T, D.date(2015, 1, 14), "03:00", (-1, "20:00")), (L, D.date(2015, 7, 14), "10:30", (0, "12:30")), ("Asia/Kolkata", D.date(2015, 1, 14), "10:00", (0, "06:30"))):
        assert f(z, d, h) == want, (z, d, h, f(z, d, h), want)
    g = np.random.default_rng(1)
    for q in g.integers(15400 * 1440, 18600 * 1440, 3000).tolist():
        x = local(N, q); r = server(N, x.date(), f"{x.hour:02d}:{x.minute:02d}"); assert r == q or x.hour == 1 or q % 1440 // 60 == 3, (q, x, r)                 # ชั่วโมงซ้ำตอนเปลี่ยนเวลา = วันอาทิตย์ ตลาดปิด
        z = leave(("clock", N, "16:50"), q); assert 0 < z - q <= 1500 and local(N, z).strftime("%H:%M") == "16:50"
    s = server(N, D.date(2015, 1, 14), "16:00"); assert capped(s, 50) and not capped(s, 51)
    a = schedule(("at", N, "18:05", (6, 0, 1, 2, 3)), [("clock", N, "16:50"), ("hold", 60)]); assert len(a) > 2300 and all(0 < z[0] - s <= 1440 and z[1] == s + 60 for s, z in a) and all(p[0] < q[0] for p, q in zip(a, a[1:])); assert {z[0] - s for s, z in a} <= {1365, 1305, 1425}
    j = gotobi({D.date(2015, 5, 5), D.date(2015, 5, 4)}); assert D.date(2015, 5, 1) in j and D.date(2015, 5, 5) not in j and D.date(2015, 2, 27) in j and all(d.weekday() < 5 for d in j)
    print("SELFTEST PASS ไม้", len(a), "วันโกโทบิ", len(j))


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]: selftest()
