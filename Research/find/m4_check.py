"""ตรวจซ้ำแยกจาก m4_news_spread: นาฬิกาจาก zoneinfo · ตารางแบบ dict · ไม่พิมพ์ทิศ"""
import sys, math, datetime as dt, statistics as st
from zoneinfo import ZoneInfo
sys.path.insert(0, "Research/need_accuracy")
from m4_news_spread import payroll, line, ny0
NY, SV = ZoneInfo("America/New_York"), ZoneInfo("Europe/Athens"); B = {}
for y in range(2012, 2021):
    for l in open(f"{sys.argv[1]}/XAUUSD_M1_{y}.csv"):
        f = l.rstrip().split("\t"); B[f[0] + f[1][:5]] = (float(f[2]), float(f[5]), int(f[8]) / 100)
P = payroll(); bad = 0; G = {"จ้างงาน": [], "วันอื่น": []}; miss = []
def get(t): return B.get(t.strftime("%Y.%m.%d%H:%M"))
d = dt.date(2012, 1, 1)
while d.year < 2021:
    if d.weekday() < 5:
        t = dt.datetime(d.year, d.month, d.day, 8, 30, tzinfo=NY).astimezone(SV); bad += t.hour * 60 + t.minute != ny0(d) + 510
        T = lambda k: get((t.replace(tzinfo=None) + dt.timedelta(minutes=k)))
        b = [x[2] for x in map(T, range(-30, -10)) if x]
        if len(b) >= 15 and T(0): G["จ้างงาน" if d in P else "วันอื่น"].append((T, st.median(b), t, d))
        elif d in P: miss.append(str(d))
    d += dt.timedelta(1)
print("วันที่นาฬิกาไม่ตรงสูตรเดิม", bad, "· วันจ้างงานที่ไม่มีราคา", miss)
for n, L in G.items():
    R = []
    for T, b, t, d in L:
        t0 = t.replace(tzinfo=None); R.append(([get(t0 + dt.timedelta(minutes=k)) for k in range(0, 66)], b))
    print(f"{n} {len(R)} วัน · เท่าของปกติ ค่ากลาง " + " ".join(f"{k}:{st.median(r[k][2] / b for r, b in R if r[k]):.2f}" for k in (0, 1, 2, 5, 15)))
    for e, h in ((5, 5), (5, 15), (5, 35), (15, 15), (5, 60)):
        v = [(abs(r[e + h - 1][1] - r[e][0]) / r[0][0], (r[e][2] + r[e + h - 1][2]) / 2 / b) for r, b in R if r[e] and r[e + h - 1]]
        s = math.sqrt(sum(x * x for x, _ in v) / len(v)) * 4132.477; c = .39 * sum(x for _, x in v) / len(v)
        print(f"   เข้า {e} ถือ {h}: แกว่ง ${s:.2f} ต้นทุน ${c:.2f} · คุ้มต้นทุน {c / s:.3f} · เส้นรอด 12/ปี {line(s, c, 12):.3f} 87/ปี {line(s, c, 87):.3f}")
