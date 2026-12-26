"""สูตรโอกาสล้างและทุนที่ต้องใช้ ถอดจาก r10_capital.py ตรงตัว"""
import math
from statistics import NormalDist
Z = NormalDist(); PRICE, YEAR, COST = 4132.477, 132.5, .39


def ruin(m, s, n, C): a = s * math.sqrt(n); return Z.cdf((-C - m * n) / a) + math.exp(max(-700., -2 * C * m / s ** 2)) * Z.cdf((-C + m * n) / a)


def capital(m, s, per):
    """ทุนที่ต้องใช้ · กำไรสุทธิไม่เป็นบวก = ไม่มีทุนใดพอ (ทุนมากแค่ยืดเวลา)"""
    if m <= 0: return math.inf
    a, b = 0., 1e6
    for _ in range(60): c = (a + b) / 2; a, b = (c, b) if ruin(m, s, 5 * per, c) > .02 else (a, c)
    return b
