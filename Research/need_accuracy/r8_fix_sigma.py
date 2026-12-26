"""รอบ 8 จ1: ทองขยับกี่ bp ในช่วงประมูลลอนดอน 10:30 และ 15:00 โดยไม่ดูทิศ เทียบกับเลข CAR ของ Aspris และคณะ 2017 ตาราง 2
CAR ของเขาคูณเครื่องหมายของทิศสุดท้ายซึ่งรู้หลังจบ → ราคาที่เดินมั่วก็ได้เลขบวกเท่ากับค่าเฉลี่ยของ |ผลตอบแทน|
อ่านทอง M1 ปี 2012–2020 · พิมพ์เฉพาะจำนวน rms ค่าเฉลี่ยของขนาด และเส้นรอด ไม่พิมพ์ทิศ
เวลา server = ลอนดอน + 2 → 10:30 = 12:30 · 15:00 = 17:00
usage: python r8_fix_sigma.py <โฟลเดอร์ที่มี XAUUSD_M1_<ปี>.csv>"""
import contextlib, csv, io, math, os, sys
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
with contextlib.redirect_stdout(io.StringIO()):
    from paper_bcp import need_n, q
    from r7_lines import COST, PRICE, YEAR
P = {}
for y in range(2012, 2021):
    n = 0
    with open(os.path.join(sys.argv[1], f"XAUUSD_M1_{y}.csv"), newline="") as h:
        for r in csv.reader(h, delimiter="\t"):
            if not r or not r[0][:4].isdigit(): continue
            assert r[0][:4] == str(y) and r[1][2] == ":" and 900 < float(r[2]) < 2200, r
            m = int(r[1][:2]) * 60 + int(r[1][3:5]); n += 1
            if 750 <= m <= 770 or 1020 <= m <= 1040: P[r[0].replace("-", ".").replace("/", "."), m] = float(r[2])
    assert n > 200000, (y, n)
days = sorted({d for d, _ in P})
print("ต้นทุน", COST, "ราคา", PRICE, "· วันแรก", days[0], "วันสุดท้าย", days[-1])
for era, lo, hi, car in (("ระบบเก่า ก.พ. 2012–19 มี.ค. 2015", "2012.02.01", "2015.03.19", 9.08), ("ระบบใหม่ 20 มี.ค.–30 เม.ย. 2015", "2015.03.20", "2015.04.30", 6.70), ("ระบบใหม่ 20 มี.ค. 2015–2020", "2015.03.20", "2020.12.31", None)):
    print(era, "· CAR ในงานวิจัย", car)
    for name, starts in (("10:30", (750,)), ("15:00", (1020,)), ("รวมสองรอบ", (750, 1020))):
        for skip, k in ((0, 4), (1, 3), (0, 10)):
            v = np.array([P[d, a + skip + k] / P[d, a + skip] - 1 for a in starts for d in days if lo <= d <= hi and (d, a + skip) in P and (d, a + skip + k) in P]) * 1e4
            rms = math.sqrt((v ** 2).mean()); s = PRICE * rms / 1e4; nn = 250 * len(starts)
            line = max(need_n(s, nn * 5, COST), (q(.95) + q(.8)) / math.sqrt(nn * 5.8) + COST / s, YEAR / (nn * s))
            print(f"  {name} เริ่มนาทีที่ {skip} ถือ {k:2d} นาที · {len(v)} ครั้ง · rms {rms:.1f} bp · ขนาดเฉลี่ย {abs(v).mean():.2f} bp · เส้น {line:.3f} = {line * rms:.2f} bp ต่อไม้")
