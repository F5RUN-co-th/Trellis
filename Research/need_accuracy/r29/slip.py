"""r29 ระยะที่ราคาทะลุ stop แยกตามระยะถือ จาก tick 2012–2020 · รวมสองฝั่ง ไม่แยกทิศ · วิธีเดียวกับ ../in1_slip.py แต่ครบทุกระยะถือและข้ามวันได้
ส่วนเกิน = tick แรกที่ถึง stop เทียบกับราคาที่ sim ใช้ (แย่กว่าระหว่าง stop กับราคาแรกของนาที) เป็น bp · usage: slip.py <ไฟล์ tick หนึ่งปี> <ไฟล์ผล .npy>"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from market import K, CAP, PRICE, DAY
HOLDS, MIN = (3, 5, 15, 30, 60, 120, 240, 300, 1000), 60000
if __name__ == "__main__":
    assert not any(str(y) in os.path.basename(sys.argv[1]) for y in range(2021, 2100)); hours = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "db1_cost.csv")).spread.to_numpy(); T, X = [], []
    for c in pd.read_csv(sys.argv[1], sep="\t", header=None, names=["t", "b", "a"], dtype={"t": np.int64, "b": np.float64, "a": np.float64}, chunksize=2_000_000): T.append(c.t.to_numpy()); X.append(((c.b + c.a) / 2).to_numpy(np.float32))
    T, X = np.concatenate(T), np.concatenate(X); assert (np.diff(T) >= 0).all(); m = T // MIN; f = np.flatnonzero(np.r_[True, m[1:] != m[:-1]]); t = m[f]; c = X[np.r_[f[1:], len(X)] - 1].astype(float); del m
    s = np.cumsum(np.r_[0., 0., np.diff(np.log(c)) ** 2]); out = []; n = 0
    for i in np.flatnonzero(np.r_[False, t[1:] // 60 != t[:-1] // 60]).tolist():
        if i <= DAY or t[i] % 60 > 5: continue
        v = np.sqrt((s[i] - s[i - DAY]) / DAY); a = f[i]; e = float(X[a]); hf = max(.39, hours[t[i] // 60 % 24]) / 2 * e / PRICE; b = np.searchsorted(T, (t[i] + HOLDS[-1]) * MIN); q = X[a:b].astype(float) - e
        for h in HOLDS:
            d = min(K * v * h ** .5, CAP / PRICE) * e - hf; w = q[:np.searchsorted(T[a:b], (t[i] + h) * MIN)]
            for side in (1, -1):
                n += 1; bad = -side * w; k = int(np.argmax(bad >= d))
                if d <= 0 or bad[k] < d: continue
                j = f[np.searchsorted(f, a + k, "right") - 1] - a; out.append((h, (bad[k] - max(d, bad[j])) / e * 1e4))
    np.save(sys.argv[2], np.array(out, np.float32).reshape(-1, 2)); print(os.path.basename(sys.argv[1]), "ลอง", n, "ชน", len(out))
