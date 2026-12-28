"""รวมเสียงหลายครอบครัวในฝั่งเดียว (r29) · ค่า = ผลรวมตามชั้นความแรง × จำนวนเสียงอิสระของชั้นนั้น
จำนวนเสียงอิสระของกลุ่ม = 1 ÷ min(p'Rp) เมื่อ p >= 0 และรวมได้ 1 (R = ความซ้ำ, 1 บนแนวทแยง)
เสียงแรงเท่ากัน k ตัวซ้ำกัน r = k/(1+(k-1)r) · ตัวซ้ำสนิทไม่เพิ่มค่า · เสียงศูนย์ไม่เปลี่ยนค่า · เพิ่มเสียงแล้วค่าไม่ลด · ไม่ขึ้นกับลำดับ"""
import numpy as np
SLOW = [0]


def psd(R):
    """ความซ้ำที่ตัดค่าลบเป็นศูนย์อาจไม่ใช่เมทริกซ์ความสัมพันธ์จริง → ปรับให้ใช้ได้"""
    R = np.clip((np.asarray(R, float) + np.asarray(R, float).T) / 2, 0, 1); np.fill_diagonal(R, 1.); w, V = np.linalg.eigh(R)
    if w[0] >= -1e-10: return R
    A = (V * np.clip(w, 0, None)) @ V.T; d = np.sqrt(np.diag(A)); A = np.clip(A / d[:, None] / d, 0, 1); np.fill_diagonal(A, 1.); return A


def independent(R):
    """จำนวนเสียงอิสระ = max 2·1'x − x'Rx เมื่อ x >= 0 · ปรับทีละตัวจนเงื่อนไขดีที่สุดครบ (เขียนใน MQL5 ได้ตรงตัว)"""
    R = np.asarray(R); n = len(R); x = [0.] * n; g = [1.] * n; rows = R.tolist()                # g = 1 − Rx
    for _ in range(2000):
        for i in range(n):
            d = max(-x[i], g[i])
            if d: x[i] += d; q = rows[i]; g = [a - d * b for a, b in zip(g, q)]
        if max(g) <= 1e-8 and max(abs(a * b) for a, b in zip(x, g)) <= 1e-8: return sum(x)
    SLOW[0] += 1; return 2 * sum(x) - sum(a * (1 - b) for a, b in zip(x, g))                      # เสียงเกือบซ้ำสนิทลู่เข้าช้า: ใช้ขอบล่าง 2·1'x − x'Rx ซึ่งไม่เกินค่าจริง · ตัวรันพิมพ์จำนวน


def combine(v, R):
    v = np.asarray(v, float); assert (v >= 0).all() and np.isfinite(v).all(); lv = np.unique(np.r_[0., v]); R = psd(R); s = 0.
    for lo, hi in zip(lv, lv[1:]): k = np.flatnonzero(v > lo); s += (hi - lo) * independent(R[np.ix_(k, k)])
    return s
