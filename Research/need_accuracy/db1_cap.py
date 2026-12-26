"""db1_cap.py — ถ้าไม่เข้าเมื่อ stop เกินเพดานเป็นดอลลาร์ จะข้ามกี่ส่วน และความไวเก้าช่องเหลือเท่าไร ที่ราคาทองหลายระดับ · ไม่เห็นทิศ (ใช้ผลที่สลับเครื่องหมายทั้งวันของ db1_shape)
usage: db1_cap.py <โฟลเดอร์ tick> <fx.npz> [ราคา …] | --selftest · k = 3, ช่อง (ข) = ทองวิ่งคนเดียว (n1_alone.py), 0.01 lot = 1 ออนซ์"""
import hashlib, math, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import db1_shape as s, n1_alone as N
K, CAPS, PRICES = 3.0, (10, 15, 20), (1400, 2500, 3500, 4500)

def cells(R): e = R[:, 1] >= 9; return (("09–23 ทุกครั้ง", e), ("09–23 ทองวิ่งคนเดียว", e & (R[:, 5] < N.ZC)), ("01–08 ทุกครั้ง", (R[:, 1] >= 1) & (R[:, 1] < 9)))
def usd(R, h, price): return K * R[:, 4] * math.sqrt(h) * price

def table(R, price, cap, B=4000):
    """ต่อช่อง: ครั้งทั้งหมด, สัดส่วนข้าม, ไม้ที่เข้า, แกว่งต่อไม้ $, ครึ่งช่วงพร้อมกัน 9 ช่อง"""
    R = R[np.argsort(R[:, 2])]; u = np.unique(R[:, 0]); X, out = [], []
    for name, w in cells(R):
        for c, h in enumerate(s.m.HOLD):
            a = R[w & np.isfinite(R[:, 9 + c])]; E = a[usd(a, h, price) <= cap]; V = E[s.accepted(E[:, 2], h)]; v = V[:, 9 + c]
            if len(V) < 30: out.append([name, h * 5 // 60, len(a), 1 - len(E) / len(a), len(V), math.nan]); X.append(np.zeros(len(u))); continue
            q = math.sqrt((v * v).mean()); z = np.zeros(len(u)); np.add.at(z, np.searchsorted(u, V[:, 0]), v / q); X.append(z / len(V)); out.append([name, h * 5 // 60, len(a), 1 - len(E) / len(a), len(V), q * price])
    X = np.array(X); se = np.sqrt((X * X).sum(1)); se[se == 0] = np.nan; t = np.abs(X @ np.random.default_rng(s.SEED).choice([-1.0, 1.0], size=(X.shape[1], B))) / se[:, None]; crit = np.quantile(np.nanmax(t, 0), .95)
    return [o + [crit * e] for o, e in zip(out, se)]

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]:
        g = np.random.default_rng(1); n = 9000; F = np.zeros((n, 12)); F[:, 0] = np.repeat(np.arange(n // 3), 3); F[:, 1] = np.where(np.arange(n) % 3 == 0, 3, 15); F[:, 2] = np.arange(n) * 1000; F[:, 3] = 4 + g.random(n); F[:, 5] = np.where(np.arange(n) % 6 < 3, 1., 2.); F[7, 5] = math.nan; F[:, 4] = np.where(np.arange(n) % 2, 1e-4, 2e-4); F[:, 9:] = g.normal(size=(n, 3)) * F[:, 4:5] * np.sqrt(s.m.HOLD)
        d1, d2 = (3 * a * math.sqrt(60) * 2000 for a in (1e-4, 2e-4)); t = table(F, 2000, (d1 + d2) / 2); full = table(F, 2000, 1e9); c = [abs(t[0][3] - .5) < .01, t[1][3] == 1 - t[1][4] / t[1][2], all(o[3] == 0 for o in full), full[3][2] == n // 3 - 1 and full[0][2] == n * 2 // 3, abs(full[0][6] / (1.96 / math.sqrt(6000)) - 1.4) < .1]
        print("SELFTEST", "PASS" if all(c) else f"FAIL {c}"); sys.exit(not all(c))
    if len(sys.argv) < 3: sys.exit(__doc__)
    if not hashlib.sha256(open(sys.argv[2], "rb").read()).hexdigest().startswith(N.SHA): sys.exit("STOP fx.npz ไม่ใช่ไฟล์ที่ผ่านด่านนาฬิกา")
    with ProcessPoolExecutor(3) as ex: R = np.concatenate(list(ex.map(N.year, [(os.path.join(sys.argv[1], f"XAUUSD_ticks_eet_{y}.csv"), sys.argv[2]) for y in s.d.YEARS])))
    for p in map(float, sys.argv[3:]) if sys.argv[3:] else PRICES:
        for cap in CAPS:
            print(f"ราคา ${p} เพดาน ${cap}")
            for name, h, n0, sk, n1, q, e in table(R, p, cap): print(f"   {name} ถือ {h}: ข้าม {sk:.0%} · เข้าปีละ {n1 / 9:.0f} · แกว่ง ${q:.2f} · ครึ่งช่วง ±{e:.3f}")
