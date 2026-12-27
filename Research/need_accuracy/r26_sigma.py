"""r26_sigma.py - ความแกว่ง 5 นาทีของทองที่ทายล่วงหน้าได้กระจายแค่ไหน [M12 ค10] · ใช้ขนาดเท่านั้น ไม่พิมพ์ทิศ
usage: r26_sigma.py <โฟลเดอร์ XAUUSD_M1_<ปี>.csv> · ทาย ln(ความแกว่ง 5 นาทีหน้า) จาก ln(ความแกว่ง 5/15/60 นาทีที่ผ่านมา) และชั่วโมง เรียนจากปีก่อนหน้าเท่านั้น
เกณฑ์ก่อนรัน (SE): ค่าเบี่ยงเบนของ ln ความแกว่งที่ทายได้ < 0.2 = ปิดแนวจัดอันดับด้วยความแกว่ง"""
import csv, os, sys, datetime as D, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
def load(y):
    t, c = [], []
    with open(os.path.join(sys.argv[1], f"XAUUSD_M1_{y}.csv"), newline="") as h:
        for r in csv.reader(h, delimiter="\t"):
            if not r or not r[0][:4].isdigit(): continue
            d = D.date(int(r[0][:4]), int(r[0][5:7]), int(r[0][8:10])); t.append(d.toordinal()*1440+int(r[1][:2])*60+int(r[1][3:5])); c.append(float(r[5]))
    t = np.array(t); assert (np.diff(t) > 0).all() and len(t) > 200000; return t, np.log(np.array(c))
Y = {}
for y in range(2012, 2021):
    t, c = load(y); r2 = np.r_[0, np.where(np.diff(t) == 1, np.diff(c), 0)**2]; S = np.cumsum(r2); i = np.arange(60, len(t)-5, 5)
    ok = (t[i+5]-t[i] == 5) & (t[i]-t[i-60] == 60); i = i[ok]; v = lambda a, b: np.log(np.sqrt((S[b]-S[a])/(b-a)+1e-12))
    X = np.c_[v(i-5, i), v(i-15, i), v(i-60, i), np.eye(24)[t[i]//60 % 24]]; Y[y] = (X, v(i, i+5), np.sqrt(S[i+5]-S[i])*1e4)
for y in range(2013, 2021):
    A = np.vstack([Y[k][0] for k in range(2012, y)]); b = np.r_[tuple(Y[k][1] for k in range(2012, y))]; w = np.linalg.lstsq(A, b, rcond=None)[0]
    X, z, s = Y[y]; p = X@w; q = np.exp(np.quantile(p, (.05, .5, .95)))*5**.5*1e4*.4132
    print(y, "จุด", len(z), "| sd ของ ln ความแกว่งที่ทายได้ %.3f" % p.std(), "| ทายอธิบาย %.2f" % np.corrcoef(p, z)[0, 1]**2, "| แกว่ง 5 นาทีที่ทาย 5/50/95%% = $%.2f/%.2f/%.2f (ที่ราคา $4,132)" % tuple(q), flush=True)
