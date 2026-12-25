# ด่านกระดาษของ B, C, P จากเลขที่บันทึกแล้วเท่านั้น ไม่อ่านราคา · รัน: python -X utf8 Research/need_accuracy/paper_bcp.py
import math
from statistics import NormalDist
N = NormalDist(); q = N.inv_cdf
def need(s, cap=100, cost=.25): return 1.956 * s / cap + cost / s                  # เส้นรอดต่อไม้ goal_system §4
def pick(f): return N.pdf(q(1 - f / 2)) / (f / 2) if f < 1 else math.sqrt(2 / math.pi)  # ค่าเฉลี่ย |z| เมื่อเลือกแรงสุดสัดส่วน f
print("C และ P · ถือถึงสิ้นวัน · ที่มา de1_step0_e6af5d1.out และ de1_test_result_2b6667c.txt")
for name, corr, r, usd, sd in (("C สวน 02-05 open_ret", .0601, .0180, .318, 1.192), ("P ret240 06-11", .0456, .0172, .296, 1.116), ("P ret240 ทั้งวัน", .0336, .0185, .318, .942)):
    s = usd / r * sd / 2                                                            # ดอลลาร์ต่อ R คูณครึ่งหนึ่งของ sd ผลต่างสองฝั่ง = ขั้นต่ำของความแกว่งต่อไม้
    have = " · ".join(f"{int(f*100)}% {corr*pick(f):.3f}" for f in (1, .1, .05, .01))
    print(f"{name}: corr {corr} · ความแกว่งต่อไม้อย่างน้อย ${s:.1f} · ต้องมี {need(s):.2f} · มีเมื่อเลือกแรงสุด {have} · ถึงไหม {corr*pick(.01) >= need(s)}")
print("P แบบ hedge ก่อนปิด (web:13): " + " · ".join(f"R2 {r2:.2%} -> 10% แรงสุด {math.sqrt(r2)*pick(.1):.3f}" for r2 in (.0025, .0008)))
days, price, m, z = 1040, 1400, .00000581, 2.27                                     # Urquhart 31 ส.ค. 2010-10 ก.ย. 2014 · ผลต่างซื้อขายต่อแท่ง 5 นาที
bars = days * 276; day = m / 2 * math.sqrt(bars) / z * math.sqrt(276)
print(f"P เส้นเฉลี่ย Urquhart: ทองแกว่งวันละราว {day:.2%} = ${day*price:.1f} ที่ ${price} (คิดย้อนจาก z) · ต้องมี z {1.956*day*price*math.sqrt(days)/100:.1f} · มี 2.04-2.38")
for n in (108, 288): print(f"B {n} ครั้งใน 9 ปี: สุทธิ/ความแกว่งต้องมี {(q(.95)+q(.8))/math.sqrt(n):.3f} จึงผ่านขอบล่าง 95% ด้านเดียวได้ 80%")
def ruin(m, s, n, C=100):                                                           # โอกาสล้างใน n ไม้ กำไรสุทธิ m ต่อไม้
    a = s * math.sqrt(n); e = -2 * m * C / s ** 2
    return N.cdf((-C - m * n) / a) + (math.exp(e) * N.cdf((-C + m * n) / a) if e < 700 else 1)
def need_n(s, n, cost=.25):                                                         # เส้นรอดเมื่อมีเพียง n ไม้ใน 5 ปี กำไรสุทธิไม่ติดลบ
    lo, hi = 0.0, 2.0
    for _ in range(60):
        k = (lo + hi) / 2; lo, hi = (lo, k) if ruin(k * s, s, n) < .02 else (k, hi)
    return hi + cost / s
print("คิดตามจำนวนไม้จริงของแต่ละสัดส่วน (เส้นรอด 5 ปี · เส้นพิสูจน์ = 9 ปี ด้านเดียว 80%) · ไม้ไม่ขึ้นต่อกัน = เข้าข้างแนวทาง")
for name, corr, s0, ev in (("C 02-05", .0601, 10.5, 9152), ("P 06-11", .0456, 9.6, 13769), ("P ทั้งวัน", .0336, 8.1, 35342)):
    for f in (.1, .05, .01):
        n9 = ev * f; h = corr * pick(f); print(f"{name} {f:.0%} แรงสุด: ปีละ {n9/9:.0f} ไม้ · มี {h:.3f} · รอดต้องมี {need_n(s0, n9*5/9):.3f} · ถ้าราคาทอง 2.5 เท่า {need_n(s0*2.5, n9*5/9):.3f} · พิสูจน์ต้องมี {(q(.95)+q(.8))/math.sqrt(n9)+.25/s0:.3f}")
print("C แบบถือสั้น · 10% แรงสุด · ต้นทุน $0.39 (TK-1: 0.0223R) · ต้องย้อนในช่วงถือกี่ส่วนของที่ DE-1 เห็นถึงสิ้นวัน จึงถึงเส้นที่สูงกว่าระหว่างรอดกับพิสูจน์")
R = .318 / .0180; gross = .0601 * pick(.1) * R * 1.192 / 2                            # ดอลลาร์ต่อไม้ก่อนต้นทุนตาม DE-1 (แบบเส้นตรง)
for hold, be in ((60, .0847), (240, .0465)):                                          # จุดคุ้มทุนจาก tk1_check.out บรรทัด 1-2 · ตัวคูณ 2.024
    for px in (1, 2.5):
        s = .0223 / (be * 2.024) * R * px; a = need_n(s, 508, .39); b = (q(.95) + q(.8)) / math.sqrt(915) + .39 / s; line = max(a, b)
        print(f"ถือ {hold} นาที ราคาทอง x{px}: ความแกว่ง ${s:.1f} · รอด {a:.2f} · พิสูจน์ {b:.2f} · corr กับช่วงถือที่ต้องมี {line/pick(.1):.3f} · ส่วนที่ต้องย้อน: ถ้า 0.060 จริง {line*s/(gross*px):.0%} · ถ้าจริงครึ่งเดียว {line*s/(gross*px)*2:.0%}")
