"""r26_shape.py - รูปทรงเป้า/stop ลดแรงที่ทุน $100 ต้องใช้ไหม (สูตร ไม่ใช้ราคาจริง) · แรงคงที่ตลอดไม้ ออกเมื่อชนเป้าหรือ stop เท่านั้น
แรง = sqrt(m x กำไรก่อนต้นทุน), m = แรงดึงต่อหนึ่งหน่วยความแปรปรวน · หา m ที่ทำให้ E[exp(-theta x (กำไร - ต้นทุน))] = 1"""
from math import exp, sqrt
import sys
TH = .0391
def need(a, b, c):
    def st(m):
        p = (1-exp(-2*m*b))/(1-exp(-2*m*(a+b))); g = p*a-(1-p)*b
        return p*exp(-TH*(a-c))+(1-p)*exp(TH*(b+c)), p, g
    lo, hi = 1e-9, 5.
    for _ in range(200):
        m = (lo+hi)/2; lo, hi = (m, hi) if st(m)[0] > 1 else (lo, m)
    _, p, g = st(m); return sqrt(m*g), p, g
sys.stdout.reconfigure(encoding="utf-8")
for c in (.39, .28):
    print(f"ต้นทุน ${c} · เส้นจากสูตรปกติ {sqrt(2*c*TH):.3f}")
    for a, b in ((4.5, 4.5), (3, 9), (9, 3), (2, 8), (20, 2), (20, 5), (10, 10), (25, 5), (50, 10), (.5, 40)):
        s, p, g = need(a, b, c); print(f"  เป้า ${a} stop ${b}: แรง {s:.3f} · โอกาสชนะที่ต้องได้ {p:.3f} (ยุติธรรม {b/(a+b):.3f}) · ก่อนต้นทุน ${g:.2f}")
