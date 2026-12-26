"""ด่านกระดาษสายหารอบ 4: หลังลอนดอน 16:00 ทองขยับกี่เท่าของดอลลาร์ (ขยับพร้อมกัน) ปี 2012–2020
หักค่าเฉลี่ยของทั้งสองก่อนถดถอย จึงไม่บอกว่าทองหรือดอลลาร์ไปทางไหนโดยเฉลี่ย · พิมพ์เฉพาะตัวคูณและ corr
ดอลลาร์ = เฉลี่ยเท่ากันของ EURUSD กลับด้าน กับ USDJPY · ตัวคูณติดลบ = ดอลลาร์อ่อนแล้วทองขึ้น
usage: python gate_r4_beta.py <โฟลเดอร์ XAUUSD_M1> <fx.npz ของ FXCM>"""
import csv, datetime as D, os, sys
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
E0 = D.date(1970, 1, 1); G = {}
for y in range(2012, 2021):
    with open(os.path.join(sys.argv[1], f"XAUUSD_M1_{y}.csv"), newline="") as h:
        for r in csv.reader(h, delimiter="\t"):
            if r and r[0][:4].isdigit() and 1075 <= (m := int(r[1][:2]) * 60 + int(r[1][3:5])) <= 1210: G[(D.date(*map(int, r[0].replace("-", ".").split("."))) - E0).days * 1440 + m] = np.log(float(r[2]))
z = np.load(sys.argv[2]); days = sorted({t // 1440 for t in G})

def fx(c, q):
    t, p = z[c + "_t"], z[c + "_p"]; i = np.searchsorted(t, q, "right") - 1; return np.where((i >= 0) & (q - t[i] <= 5), p[i], np.nan)

def gold(q):
    return np.array([next((G[k] for k in range(x, x + 5) if k in G), np.nan) for x in q])

a = np.array(days) * 1440 + 1080
for hold in (30, 60, 120):
    g = gold(a + hold) - gold(a); u = (-(fx("EURUSD", a + hold) - fx("EURUSD", a)) + fx("USDJPY", a + hold) - fx("USDJPY", a)) / 2
    k = np.isfinite(g) & np.isfinite(u); g, u = g[k] - g[k].mean(), u[k] - u[k].mean(); b = (g * u).sum() / (u * u).sum(); se = np.sqrt(((g - b * u) ** 2).mean() / (u * u).sum())
    e = -(fx("EURUSD", a + hold) - fx("EURUSD", a))[k]; e -= e.mean()
    print(f"ถือ {hold} นาที · {k.sum()} วัน · ตัวคูณต่อดอลลาร์เฉลี่ย {b:.2f} (±{1.96 * se:.2f}) corr {np.corrcoef(g, u)[0, 1]:.2f} · ต่อ EURUSD กลับด้าน {(g * e).sum() / (e * e).sum():.2f}")
