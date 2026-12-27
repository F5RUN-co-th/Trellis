#!/usr/bin/env python3
"""r17_yen — ทองขยับพร้อมเยนแค่ไหนในสองช่วงของกติกาวันโกโทบิ (arXiv 2301.13204) · ไม่ดูทิศหรือกำไรของตลาดใด พิมพ์เฉพาะความสัมพันธ์และความแกว่ง
usage: r17_yen.py --selftest | <M1> <fx.npz>
กติกาในงาน (USDJPY 2018–2020 ในตัวอย่าง หักส่วนต่างราคา): ช่วงหนึ่ง 03:00–09:55 โตเกียว · ช่วงสอง 09:55–12:00 · g สูงสุดที่เลขในงานยอมให้ = (p·b − q) ÷ ((b+1)√(pq))
ตัดสิน (เขียนก่อนรัน): แรงของทองอย่างมาก = |ρ| ขอบบน 95% × g สูงสุดของกติกานั้น โดยสมมติว่าผลมาทางเยนอย่างเดียว · ต่ำกว่าเส้นรอดหรือเส้นกำไรที่ความแกว่งจริง = ปิดบนกระดาษ ไม่เปิดทิศ · ถึงทั้งสองเส้น = เขียนกติกาวัด USDJPY ปี 2012–2017 ก่อน"""
import calendar, datetime as dt, sys
import numpy as np
from r10_capital_fn import COST, PRICE, YEAR, ruin

RULES = {"รวมสองช่วง": (.63, 1.48, 167), "ช่วงหนึ่ง มีเส้นตัดกัน": (.68, 1.11, 65), "ช่วงหนึ่ง ทุกครั้ง": (.60, .94, 185), "ช่วงสอง": (.57, 1.51, 113)}
SPAN = {"ช่วงหนึ่ง": ((-1, 18, 0), (0, 0, 55)), "ช่วงสอง": ((0, 0, 55), (0, 3, 0))}      # UTC เทียบกับวันโตเกียว (โตเกียว = UTC+9 ไม่มีเวลาออมแสง)
top = lambda p, b: (p * b - (1 - p)) / ((b + 1) * (p * (1 - p)) ** .5)


def server(d, off, h, m):
    """UTC → นาทีของเวลาเซิร์ฟเวอร์ (EET: +2 หนาว +3 ร้อน ตามยุโรป)"""
    u = dt.datetime(d.year, d.month, d.day) + dt.timedelta(days=off, hours=h, minutes=m)
    last = lambda mo: dt.datetime(u.year, mo, 31 - (calendar.weekday(u.year, mo, 31) + 1) % 7, 1)
    return int((u - dt.datetime(1970, 1, 1)).total_seconds() // 60) + (180 if last(3) <= u < last(10) else 120)


def gotobi(y0, y1, off=frozenset()):
    """วันที่ 5 10 … 30 ตรงเสาร์อาทิตย์หรือวันหยุด = วันทำการก่อนหน้า · ใช้เฉพาะอังคารถึงศุกร์ตามงาน"""
    out = set()
    for y in range(y0, y1 + 1):
        for m in range(1, 13):
            for q in range(5, 31, 5):
                if q > calendar.monthrange(y, m)[1]: continue
                d = dt.date(y, m, q)
                while d.weekday() > 4 or d in off: d -= dt.timedelta(days=1)
                out.add(d)
    return {d for d in out if 1 <= d.weekday() <= 4}


def price(t, p, at, stale=5):
    """ราคาปิดของแท่งสุดท้ายที่เริ่มก่อนเวลา at · เก่าเกิน stale นาที = ไม่มี"""
    i = np.searchsorted(t, at) - 1; return np.where((i >= 0) & (np.asarray(at) - t[np.maximum(i, 0)] <= stale), p[np.maximum(i, 0)], np.nan)


def table(G, Y, days):
    """→ {ช่วง: (ผลตอบแทนทอง, ผลตอบแทนเยน)}"""
    f = lambda M, a: np.log(price(*M, [server(d, *a) for d in days])); return {k: (f(G, b) - f(G, a), f(Y, b) - f(Y, a)) for k, (a, b) in SPAN.items()}


def link(g, y, reps=2000, seed=5):
    ok = np.isfinite(g) & np.isfinite(y); g, y = g[ok], y[ok]; r = np.corrcoef(g, y)[0, 1]; q = np.random.default_rng(seed); I = q.integers(0, len(g), (reps, len(g)))
    a, b = g[I] - g[I].mean(1, keepdims=True), y[I] - y[I].mean(1, keepdims=True); R = (a * b).sum(1) / ((a * a).sum(1) * (b * b).sum(1)) ** .5
    return r, *np.quantile(R, (.025, .975)), g.std() * PRICE, len(g)


def lines(s, per):
    lo, hi = 0., 3.
    for _ in range(50): m = (lo + hi) / 2; lo, hi = (lo, m) if ruin(m * s - COST, s, 5 * per, 100) <= .02 else (m, hi)
    return hi, (YEAR / per + COST) / s


def main(folder, fx):
    import in1_path as Q, in2_combo as C
    t, B = Q.load(folder); P = C.mid(folder, t, B); F = np.load(fx); G, Y = (t, P[:, 3] if np.ndim(P) == 2 else P[3]), (F["USDJPY_t"], F["USDJPY_p"])
    day = [dt.date(2012, 1, 3) + dt.timedelta(days=i) for i in range(3285)]; day = [d for d in day if 1 <= d.weekday() <= 4 and d.year <= 2020]; go = gotobi(2012, 2020); pick = np.array([d in go for d in day]); T = table(G, Y, day); L = {}
    print(f"[SIM M1 2012–2020 ราคากลาง · ไม่พิมพ์ทิศหรือค่าเฉลี่ย] วันอังคารถึงศุกร์ {len(day)} · โกโทบิ {pick.sum()} (ไม่รวมการเลื่อนเพราะวันหยุดญี่ปุ่น)")
    for k, (g, y) in T.items():
        for name, w in (("ทุกวัน", np.ones(len(day), bool)), ("โกโทบิ", pick)):
            r, lo, hi, s, n = L[k, name] = link(g[w], y[w]); print(f"{k} {name}: ρ {r:+.3f} [{lo:+.3f}, {hi:+.3f}] · ทองแกว่ง ${s:.2f} ที่ราคา ${PRICE:.0f} · {n} วัน")
        yr = np.array([d.year for d in day]); print(f"  รายปี ρ: " + " ".join(f"{a}:{link(g[yr == a], y[yr == a], 10)[0]:+.2f}" for a in range(2012, 2021)))
    for name, (p, b, N) in RULES.items():
        g0, per = top(p, b), N / 3
        for k in (("ช่วงหนึ่ง", "ช่วงสอง") if name.startswith("รวม") else (name.split()[0],)):
            r, lo, hi, s, _ = L[k, "โกโทบิ"]; m = max(abs(lo), abs(hi)); a, c = lines(s, per); print(f"{name} ({per:.0f} ไม้/ปี g สูงสุดในงาน {g0:.3f}) ใช้ค่าของ{k}: ทองอย่างมาก {m * g0:.3f} (ค่ากลาง {abs(r) * g0:.3f}) · เส้นรอด {a:.3f} เส้นกำไร {c:.3f} → {'ถึงทั้งสองเส้น' if m * g0 >= max(a, c) else 'ไม่ถึง'}")


def selftest():
    bad = []; T = lambda n, c: (print(("PASS " if c else "FAIL ") + n), c or bad.append(n)); D = dt.date; base = lambda y, m, d, h, mi: int((dt.datetime(y, m, d, h, mi) - dt.datetime(1970, 1, 1)).total_seconds() // 60)
    T("9:55 โตเกียว หนาว = 02:55 ร้อน = 03:55", server(D(2015, 1, 15), 0, 0, 55) == base(2015, 1, 15, 2, 55) and server(D(2015, 7, 15), 0, 0, 55) == base(2015, 7, 15, 3, 55))
    T("วันเปลี่ยนเวลา มี.ค. และ ต.ค. 2015", server(D(2015, 3, 29), 0, 0, 59) == base(2015, 3, 29, 2, 59) and server(D(2015, 3, 29), 0, 1, 0) == base(2015, 3, 29, 4, 0) and server(D(2015, 10, 25), 0, 1, 0) == base(2015, 10, 25, 3, 0))
    g = gotobi(2015, 2015); T("อาทิตย์ 5 เม.ย. 2015 เลื่อนเป็นศุกร์ 3 · จันทร์ 5 ม.ค. ถูกตัด", D(2015, 4, 3) in g and D(2015, 1, 5) not in g and D(2015, 6, 5) in g); T("วันหยุดเลื่อนย้อน", D(2015, 6, 4) in gotobi(2015, 2015, {D(2015, 6, 5)}))
    t = np.array([10, 11, 12]); p = np.array([1., 2., 3.]); T("ไม่ใช้แท่งที่ยังไม่ปิด และไม่ใช้ราคาเก่า", price(t, p, [12])[0] == 2 and np.isnan(price(t, p, [40])[0]) and np.isnan(price(t, p, [10])[0]))
    q = np.random.default_rng(1); y = q.normal(size=4000); x = -.4 * y + .84 ** .5 * q.normal(size=4000); r = link(x, y); T(f"ฝัง ρ −0.4 ได้ {r[0]:.3f}", abs(r[0] + .4) < .04 and r[1] < -.4 < r[2])
    d = [D(2015, 1, 13) + dt.timedelta(days=i) for i in range(3)]; m = np.arange(server(d[0], -1, 17, 0), server(d[-1], 0, 4, 0)); w = q.normal(size=len(m)).cumsum() * 1e-4; k = table((m, np.exp(-w)), (m, np.exp(w)), d); T("สองตลาดตรงข้ามกันได้ผลตรงข้าม", all(np.allclose(a, -b) for a, b in k.values()))
    s = q.choice([1.48, -1.], 200000, p=[.63, .37]); T(f"g สูงสุด {top(.63, 1.48):.3f}", abs(s.mean() / s.std() - top(.63, 1.48)) < .01); print("SELFTEST", "FAIL " + str(bad) if bad else "PASS"); return bool(bad)


if __name__ == "__main__":
    a = sys.argv[1:]; sys.exit(selftest() if a == ["--selftest"] else main(*a) if len(a) == 2 else __doc__)
