"""r27_exit.py - ออกเมื่อความแกว่งสะสมครบ ทำให้ความแกว่งต่อไม้ของทองสม่ำเสมอขึ้นเท่าไร [M13 X5] · ใช้ขนาดเท่านั้น ไม่พิมพ์ทิศหรือค่าเฉลี่ยของการเคลื่อน
usage: r27_exit.py <โฟลเดอร์ XAUUSD_M1_<ปี>.csv> | r27_exit.py --selftest
แบบ ก ถือ 36 นาทีตามนาฬิกา · แบบ ข ออกที่ปิดแท่งแรกที่ผลรวมกำลังสองของการขยับถึง B แต่ไม่เกิน 240 นาที · B ของแต่ละปี = ค่ากลางของแบบ ก ในปีก่อนหน้า จึงไม่ใช้อนาคต
จุดเริ่มทุก 15 นาที · ไม้ที่คร่อมช่วงข้อมูลขาดไม่นับ (นับจำนวนที่ตัด) · A = ค่าเฉลี่ย ÷ รากของค่าเฉลี่ยกำลังสอง ของความแกว่งต่อไม้
เกณฑ์ก่อนรัน (28 ธ.ค. 2026): A ของ ข ÷ A ของ ก ≥ 1.05 และความโด่งของขนาดการเคลื่อนลดลง ทั้งสองข้ออย่างน้อย 7 จาก 8 ปี (2013-2020) = ใช้เป็นวิธีออกเสริมได้เมื่อแรงโตตามความแกว่ง · ไม่ถึง = ไม่ใช้"""
import csv, os, sys, datetime as D, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
H, MAX, STEP = 36, 240, 15
def load(y):
    t, c = [], []
    with open(os.path.join(sys.argv[1], f"XAUUSD_M1_{y}.csv"), newline="") as h:
        for r in csv.reader(h, delimiter="\t"):
            if not r or not r[0][:4].isdigit(): continue
            d = D.date(int(r[0][:4]), int(r[0][5:7]), int(r[0][8:10])); t.append(d.toordinal()*1440+int(r[1][:2])*60+int(r[1][3:5])); c.append(float(r[5]))
    t = np.array(t); assert (np.diff(t) > 0).all() and len(t) > 200000; return t, np.log(np.array(c))
def trades(t, c, B=None):
    S = np.cumsum(np.r_[0., np.diff(c)**2]); i = np.arange(0, len(t)-MAX, STEP)
    e = i+H if B is None else np.minimum(np.searchsorted(S, S[i]+B), i+MAX)
    ok = t[e]-t[i] == e-i; return S[e[ok]]-S[i[ok]], c[e[ok]]-c[i[ok]], (e-i)[ok], 1-ok.mean(), (S[e[ok]]-S[e[ok]-1])
def show(name, x):
    q, m, h, cut, last = x; s = np.sqrt(q); A = s.mean()/np.sqrt(q.mean()); K = (m**4).mean()/(m**2).mean()**2
    print(f"{name} | ไม้ {len(q)} ตัด {cut:.1%} | var ของ ln กำลังสอง {np.log(q+1e-12).var():.2f} | A {A:.3f} | โด่ง {K:.1f} | แกว่ง {np.sqrt(q.mean())*4132.477:.2f} ดอลลาร์ | ถือ 5/50/95% {np.quantile(h,.05):.0f}/{np.median(h):.0f}/{np.quantile(h,.95):.0f} นาที | ชนเพดานเวลา {(h==MAX).mean():.1%} | แท่งสุดท้ายเกินครึ่งของทั้งไม้ {(last>q/2).mean():.1%}", flush=True); return A, K
def fake(n, sd, seed):
    g = np.random.default_rng(seed); a = np.zeros(n); z = g.standard_normal(n)*sd*np.sqrt(1-.998**2)
    for k in range(1, n): a[k] = .998*a[k-1]+z[k]
    return np.arange(n), np.cumsum(np.exp(a)*g.standard_normal(n)*2e-4)
if sys.argv[1] == "--selftest":
    for sd, lo, hi in ((0., .97, 1.03), (.6, 1.05, 9.)):
        t, c = fake(150000, sd, 7); a = trades(t, c); A, _ = show(f"ลำดับแต่ง sd {sd} ก", a); b, _ = show(f"ลำดับแต่ง sd {sd} ข", trades(t, c, np.median(a[0]))); assert lo < b/A < hi, b/A
    t, c = fake(20000, .3, 1); u = trades(t, c, 1e-6); c2 = c.copy(); c2[10000:] += np.cumsum(np.ones(10000)*1e-3); w = trades(t, c2, 1e-6); n = 9000//STEP; assert np.array_equal(u[2][:n], w[2][:n])
    t2 = t.copy(); t2[5000:] += 60; assert trades(t2, c)[3] > trades(t, c)[3]; print("SELFTEST PASS"); sys.exit()
p, good = None, 0
for y in range(2012, 2021):
    t, c = load(y); a = trades(t, c)
    if p is not None:
        A, K = show(f"{y} ก นาฬิกา", a); b, k = show(f"{y} ข ความแกว่ง", trades(t, c, p)); good += b/A >= 1.05 and k < K; print(f"{y} A เพิ่ม {b/A:.3f} เท่า · โด่ง {K:.1f} เป็น {k:.1f}")
    p = np.median(a[0])
print("ผ่านทั้งสองข้อ", good, "จาก 8 ปี · เกณฑ์ 7")
