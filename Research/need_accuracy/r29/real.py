"""r29 อ่านข้อมูลจริง 2011–2020 เป็น World ของ run29 · ไม่พิมพ์ราคา ทิศ หรือกำไร
usage: real.py blind <M1> <data> <fx.npz> <ag.npz> <cot_gold.csv>     นับสัญญาณและความครบของข้อมูลเท่านั้น
       real.py fake <M1> <data> <fx.npz> <ag.npz> <cot_gold.csv> <seed> <แรงที่ฝัง> [quick]     รันทั้งสายบนวันเวลา spread ปฏิทิน และตลาดอื่นของจริง แต่แทนราคาทองทั้งเส้นด้วยราคาจำลอง (ไม่เห็นผลทอง)
หลักกันอนาคต: เวลาทุกแถวของตลาดอื่น = นาทีที่รู้ราคาแล้ว (แท่ง M1 รู้เมื่อจบ = เริ่ม + 1) · COT ใช้วันถัดจากวันประกาศจริงหรือช้ากว่า · ทุกอนุกรมตัดก่อนปี 2021
ค่าเงินใช้ตั้งแต่ปี 2012 (คู่ค่าเงินกับทองก่อน 2012 ยังไม่เคยเปิด เก็บไว้) แถว 90 จึงเริ่มมีสัญญาณปี 2013"""
import csv, datetime as D, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..", "Scripts")]
import clock as C, defs as F, market as K, sig_clock as S
DAY, LAST = 1440, int(np.datetime64("2021-01-01", "D").astype(int)) * 1440
day = D.date.fromisoformat


def rows(path): return list(csv.DictReader(open(path, encoding="utf-8", newline="")))


def cut(t, *x, first=2011):
    """ตัดปี 2021 ขึ้นไปและก่อนปีแรก · เวลาต้องเรียงและไม่ซ้ำ"""
    t = np.asarray(t, np.int64); a, b = np.searchsorted(t, [int(np.datetime64(f"{first}-01-01", "D").astype(int)) * DAY, LAST]); assert (np.diff(t) > 0).all() and b > a; return (t[a:b], *(np.asarray(y)[a:b] for y in x))


def m5(path):
    x = np.loadtxt(path, delimiter=",", skiprows=1, ndmin=2); x = x[(x[:, 2] <= 5) & (x[:, 1] > 0)]; return cut(x[:, 0], np.log(x[:, 1]))            # แท่งสุดท้ายเก่ากว่า 5 นาที = ไม่มีราคา


LEVEL = dict(EURUSD=(.5, 2.5), USDJPY=(30, 400), XAGUSD=(3, 500))                                              # ราคาที่เป็นไปได้ ใช้ตรวจหน่วยเท่านั้น


def pair(z, name, first):
    """ไฟล์ของ xa1_fx.py และ sv1_fetch.py เก็บ log ราคาอยู่แล้ว ห้ามใส่ log ซ้ำ (X2-01)"""
    t, p = cut(z[name + "_t"] + 1, z[name + "_p"], first=first); a, b = LEVEL[name]; x = np.exp(p); assert ((x > a) & (x < b)).all(), f"{name} ไม่ใช่ log ราคา"; return t, p


def cot(old, cal):
    """→ (นาทีที่เริ่มใช้ได้, สัดส่วนถือสุทธิ) · รายงานปกติใช้กฎของใบ CT-1 · ช่วงหน่วยงานปิดใช้วันประกาศจริง + 1 วัน"""
    from ct1_positions import known
    R = {day(r["asof"]): (float(r["nc_long"]) - float(r["nc_short"])) / float(r["oi"]) for r in rows(old) if "2009" < r["asof"] < "2017"}; new = {day(r["report_date"]): (float(r["noncomm_long"]) - float(r["noncomm_short"])) / float(r["open_interest"]) for r in rows(os.path.join(cal, "cot_gold_futonly_2017_2020.csv"))}
    late = {day(r["report_date"]): day(r["release_date"]) + D.timedelta(1) for r in rows(os.path.join(cal, "cot_delayed_release_2018_2019.csv"))}; assert not set(R) & set(new); R.update(new); a = sorted(R); assert max((y - x).days for x, y in zip(a, a[1:])) <= 14 and set(late) <= set(a)
    n = lambda d: (d - C.E0).days * DAY; use = np.maximum.accumulate([n(max(known(D.datetime(d.year, d.month, d.day)).date(), late.get(d, d))) for d in a]); keep = np.r_[use[1:] > use[:-1], True]; keep &= use < LAST; return use[keep], np.array([R[d] for d in a])[keep]


def cot1(old, cal):
    """แถว 308 → (นาที 15:31 นิวยอร์กของวันศุกร์ในสัปดาห์รายงาน, เปลี่ยนจากฉบับก่อน, ใช้ได้ไหม) · ใช้ไม่ได้: สัปดาห์มีวันหยุดราชการหรือวันปิดหน่วยงาน · ประกาศล่าช้า 2018–2019 · ช่วงปิดหน่วยงานปี 2013 จนถึงรายงานที่ประกาศก่อน 25 พ.ย. (กฎเดียวกับ CT-1) · มีฉบับแก้"""
    from us_closed import read
    R = {day(r["asof"]): (float(r["nc_long"]) - float(r["nc_short"])) / float(r["oi"]) for r in rows(old) if "2009" < r["asof"] < "2017"}; R.update({day(r["report_date"]): (float(r["noncomm_long"]) - float(r["noncomm_short"])) / float(r["open_interest"]) for r in rows(os.path.join(cal, "cot_gold_futonly_2017_2020.csv"))}); late = {day(r["report_date"]) for r in rows(os.path.join(cal, "cot_delayed_release_2018_2019.csv"))}; shut, fixed = read(), {day("2012-11-27"), day("2015-06-16")}; a = sorted(R); out = []
    for x, y in zip(a, a[1:]):
        mon = y - D.timedelta(y.weekday()); week = {mon + D.timedelta(k) for k in range(5)}; out.append((C.server(F.NY, mon + D.timedelta(4), "15:31"), R[y] - R[x], y.weekday() == 1 and y.year >= 2012 and not week & shut and y not in late | fixed and not day("2013-10-01") <= y <= day("2013-11-19")))
    q, x, u = (np.array(z) for z in zip(*out)); assert (np.diff(q) > 0).all(); k = q < LAST; return q[k], x[k], u[k]


def early(path, t, P, flat):
    """แถว 285 → (นาที, ทิศ, [ราคาเข้า สูง ต่ำ] × วินาที 3 5 8) · flat = ราคาจำลอง: ส่วนต่างราคาเข้า 0 สูงต่ำของแท่งจำลอง (ส่วนต่างจริงบนเส้นจำลองทำให้ฝั่งสวนได้กำไรปลอม)"""
    Z = [r.rstrip("\n").split(",") for r in open(path)]; m, s = (np.array([int(r[k]) for r in Z]) for k in (0, 1)); G = np.array([[float(r[k]) / 1e6 if r[k] else np.nan for k in (3, 4, 5, 7, 8, 9, 11, 12, 13)] for r in Z]); assert (np.diff(m) > 0).all() and m[-1] < LAST
    if flat: i = np.minimum(np.searchsorted(t, m), len(t) - 1); f = np.stack([0 * m, P[1][i] / P[0][i] - 1, P[2][i] / P[0][i] - 1], 1); G = np.where(np.isfinite(G[:, [0, 0, 0, 3, 3, 3, 6, 6, 6]]), np.tile(f, 3), np.nan)
    return m, s, G


def calendar(cal):
    from m4_news_spread import payroll
    f = lambda n: rows(os.path.join(cal, n)); ip = [(day(r["release_date"]), float(r["first_mom_pct"])) for r in f("ip_first_print_2011_2020.csv")]; assert ip == sorted(ip); up = {}
    for k, (d, x) in enumerate(ip):
        if d.year >= 2012: assert k >= 12; up[d] = int(np.sign(round(x - np.mean([y for _, y in ip[k - 12:k]]), 9)))
    jobs = sorted(payroll()); cpi = [day(r["date"]) for r in f("cpi_release_dates_2012_2020.csv") if r["time_ny"] == "08:30"]; fomc = [(day(r["date"]), r["time_ny"]) for r in f("fomc_statements_2012_2020.csv")]; ecb = [day(r["date"]) for r in f("ecb_decisions_2012_2020.csv") if r["decision_time_frankfurt"] == "13:45"]
    auction = sorted({day(r["date"]) for r in f("treasury_auctions_1300_2012_2020.csv") if r["close_time_ny"] == "13:00"}); g17 = {day(r["date"]) for r in f("g17_release_dates_2012_2020.csv")}; assert set(up) <= g17, sorted(set(up) - g17)[:3]; m = lambda d, h: C.server(F.NY, d, h)
    out = dict(jobs=jobs, cpi=cpi, fomc=fomc, ecb=ecb, auction=auction, ip=sorted(up), ip_up=up, gotobi=C.gotobi({day(r["date"]) for r in f("jp_holidays_2012_2020.csv")})); out["news"] = [[m(d, "08:30") for d in jobs], [m(d, "08:30") for d in cpi], [m(d, h) for d, h in fomc]]; out["jobs_min"] = out["news"][0]; return out


def world(m1, data, fx, ag, old, fake=None):
    from run29 import World, path
    t, P, V, sp = K.load(m1); P = P if fake is None else path(len(t), *fake); assert t[-1] < LAST; z, a = np.load(fx), np.load(ag); cal = os.path.join(data, "cal"); q = [r.rstrip("\n").split(",") for r in open(os.path.join(data, "lead.csv"))]; lead = cut([int(r[0]) for r in q], [int(r[1]) for r in q], *([float(r[k]) if r[k] else np.nan for r in q] for k in (2, 3))); b = np.loadtxt(os.path.join(data, "burst.csv"), delimiter=",", dtype=np.int64)
    X = dict(silver=pair(a, "XAGUSD", 2011), eurusd=pair(z, "EURUSD", 2012), usdjpy=pair(z, "USDJPY", 2012), spx=m5(os.path.join(data, "SPXUSD_M5.csv")), wti=m5(os.path.join(data, "WTIUSD_M5.csv")), brent=m5(os.path.join(data, "BCOUSD_M5.csv")), cot=cot(old, cal), cot1=cot1(old, cal), early=early(os.path.join(data, "early.csv"), t, P, fake is not None), paxg=cut(*np.loadtxt(os.path.join(data, "paxg.csv"), delimiter=",", ndmin=2).T), lead=lead, burst=cut(b[:, 0], b[:, 1]), wide=cut(*np.loadtxt(os.path.join(data, "wide.csv"), delimiter=",", dtype=np.int64, ndmin=2).T))
    hours = np.array([float(r.split(",")[1]) for r in open(os.path.join(HERE, "..", "db1_cost.csv")).read().split()[1:]]); return World(t, P, V, sp, hours, X, calendar(cal))


def blind(w, data=None):
    """จำนวนสัญญาณต่อช่องและต่อปี และเหตุที่ไม่มีไม้ · ไม่มีทิศ ไม่มีกำไร"""
    from run29 import cells
    yr = lambda q: np.asarray(q, "M8[m]").astype("M8[Y]").astype(int) + 1970; print("ทอง", len(w.t), "แท่ง", dict(zip(*(x.tolist() for x in np.unique(yr(w.t), return_counts=True)))))
    for n, x in w.other.items(): print(n, len(x[0]), "จุด ปี", int(yr(x[0][0])), "–", int(yr(x[0][-1])))
    for n in ("jobs", "cpi", "fomc", "ecb", "auction", "ip", "gotobi"): print(n, len(w.cal[n]))
    C_ = cells(w); by = {}
    for c in C_: by.setdefault(c["row"], []).append(c)
    want = {}
    for d in F.A: want[d["rows"][0]] = want.get(d["rows"][0], 0) + len(d["var"]) * len(d["enter"]) * len(d["leave"])
    for r in sorted(by):
        q = by[r]; n = [len(c["dec"]) for c in q]; ys = np.unique(np.concatenate([yr(c["dec"]) for c in q])) if sum(n) else [0]; px = [int((w.desk.open(c["dec"].astype(np.int64), c["out"].astype(np.int64))[2] > 0).sum()) for c in q] if r not in (235, 236) else [0]; print(f"แถว {r} ช่อง {len(q)} / นิยาม {want.get(r)} · สัญญาณ {min(n)}–{max(n)} · ปี {ys[0]}–{ys[-1]} · ไม่ได้เข้าเพราะราคา {max(px)}")
    q, _, u = w.other["cot1"]; y = yr(q) >= 2012; print("แถว 308 รายงานตั้งแต่ปี 2012:", int(y.sum()), "ฉบับ · ตัดออก", int((y & ~u).sum()), "· ใช้", int((y & u).sum()))
    if data:
        z = [r.rstrip("\n").split(",") for r in open(os.path.join(data, "early.csv"))]; y = yr([int(r[0]) for r in z])
        for k, s in ((6, 3), (10, 5), (14, 8)): v = np.array([float(r[k]) if r[k] else np.nan for r in z]); print(f"แถว 285 spread จริงค่ากลางที่วินาทีที่ {s} (เซนต์ต่อออนซ์ ใช้เทียบเท่านั้น)", {int(Y): float(np.nanmedian(v[y == Y])) for Y in np.unique(y)})
    print("แถวในนิยามที่ไม่มีช่อง", sorted(set(want) - set(by))); assert all(yr(c["dec"][-1]) < 2021 for c in C_ if len(c["dec"]))


if __name__ == "__main__":
    if sys.argv[1:2] == ["blind"]: blind(world(*sys.argv[2:7]), sys.argv[3])
    elif sys.argv[1:2] == ["fake"]:
        from collections import Counter
        from run29 import L, whole
        w = world(*sys.argv[2:7], fake=(int(sys.argv[7]), float(sys.argv[8]))); _, rows, S, _, good = whole(w, () if "quick" in sys.argv else tuple(L.RUN), lambda x: print("[ราคาจำลอง]", x, flush=True)); print("[ราคาจำลอง] คำตัดสิน", Counter(r["real"] for r in rows), "ออกช้าเกิน 5 นาที", sum(r["waited"] for r in rows), "ไม้ นานสุด", max(r["waited_max"] for r in rows), "นาที")
        for g in good[:20]: print("  ", g["name"][:90], g["way"], g["n"], round(g["net"], 3), round(g["lo39"], 3), g["late"], g["worth"]["steady"])
    else: print(__doc__)
