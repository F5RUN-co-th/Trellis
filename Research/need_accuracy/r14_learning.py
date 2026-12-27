"""เส้นการเรียนรู้: สัญญาณที่ IN-2 ได้ (CLAIM-0048) จะโตถึงเส้นรอดไหมถ้ามีข้อมูลเรียนมากขึ้น
สูตรบนกระดาษ ใช้เฉพาะเลขที่บันทึกแล้วใน in2_test.out ไม่เปิดราคา ไม่คิดงบ
แบบจำลอง: สัญญาณแจกแจงปกติ · r = ความสัมพันธ์จริง · k = จำนวนพารามิเตอร์เทียบเท่า · n = แถวที่ใช้เรียน
  r ที่ได้นอกตัวอย่าง = r^2 / sqrt(r^2 + k/n) · g ของกลุ่มแรงสุด q = r ที่ได้ x E(|z| | แรงสุด q)"""
import re, math
from statistics import NormalDist
N = NormalDist(); C, COST = 100, .39
line = 2 * math.sqrt(math.log(50) / 2 * COST / C)
top = lambda q: N.pdf(N.inv_cdf(1 - q / 2)) * 2 / q
out = lambda r, k, n: r * r / math.sqrt(r * r + k / n)
print(f"เส้นรอดต่ำสุด {line:.3f} · |z| เฉลี่ย 5% {top(.05):.2f} · 1% {top(.01):.2f} · 0.1% {top(.001):.2f}")
for q in (.05, .01, .001): print(f"r ที่ต้องได้ เมื่อเข้าเฉพาะ {q:.1%} แรงสุด: {line/top(q):.4f}")
print("\nเส้นรอดตามความแกว่งต่อไม้ (ต้นทุน + ความเสี่ยงล้าง):")
for sd in (1, 2, 4.47, 8, 20, 41): print(f"  แกว่ง ${sd:<5} ต้นทุน {COST/sd:.3f} + ล้าง {math.log(50)/2*sd/C:.3f} = {COST/sd + math.log(50)/2*sd/C:.3f}")
print("หมายเหตุ: r จริงลองถึง 0.100 เท่านั้น ขอบบนจึงถูกจำกัดด้วยช่วงที่ลอง ไม่ใช่ด้วยข้อมูล\n")
rows = open("Research/need_accuracy/in2_test.out", encoding="utf-8").read().splitlines()
res = {}
for q, tag in ((.05, "5%"), (.01, "1%")):
    s = next(x for x in rows if x.startswith(f"ต้นไม้ ถือ 15 แรงสุด {tag}") and "รายปี" in x)
    y = [(int(a), float(b), int(c)) for a, b, c in re.findall(r"(20\d\d):([+-][\d.]+)\((\d+)\)", s)]
    assert len(y) == 8; res[q] = y
    print(f"r ที่ได้จริง จากกลุ่ม {tag}: รวม {sum(b*c for _,b,c in y)/sum(c for *_,c in y)/top(q):.4f}")
YR = 24000   # แถว M15 ต่อปีโดยประมาณ (23 ชม. x 4 x 260)
def fit(y, q):
    best = []
    for i in range(1, 101):
        r = i / 1000
        for j in range(0, 61):
            k = 10 ** (j / 10) if j else 0
            c2 = sum(((g - top(q) * out(r, k, YR * (yr - 2012))) ** 2) * m for yr, g, m in y)
            best.append((c2, r, k))
    m = min(best); ok = [b for b in best if b[0] - m[0] < 5.99]; return m, ok
for name, keep in (("ทุกปี", lambda yr: True), ("ไม่รวม 2020", lambda yr: yr < 2020)):
    y = [t for t in res[.05] if keep(t[0])]; m, ok = fit(y, .05)
    flat = min(sum((g - a / 1000) ** 2 * w for _, g, w in y) for a in range(-50, 200))
    print(f"\n{name}: ดีที่สุด r จริง {m[1]:.3f} k {m[2]:.0f} · ดีกว่าแบบไม่โตเลย {flat-m[0]:.2f} (ต้องเกิน 3.84 จึงนับว่าโตจริง) · r จริงที่ยังเป็นไปได้ {min(b[1] for b in ok):.3f}–{max(b[1] for b in ok):.3f}")
    n0 = YR * 8
    for mult in (1, 3, 10, 30, 100):
        v = [out(b[1], b[2], n0 * mult) for b in ok]
        print(f"  ข้อมูล x{mult:<3} g 1%: ดีที่สุด {top(.01)*out(m[1],m[2],n0*mult):.3f} ช่วง {top(.01)*min(v):.3f}–{top(.01)*max(v):.3f} · g 0.1%: {top(.001)*out(m[1],m[2],n0*mult):.3f} ช่วง {top(.001)*min(v):.3f}–{top(.001)*max(v):.3f}")
