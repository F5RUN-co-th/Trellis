"""db1_spike.py — tick ทองที่กระโดดแล้วกลับทันที (1–3 tick) มีกี่ครั้งต่อปี เพราะทำให้ stop ของ DB-1 ถูกชนปลอมได้ · นับอย่างเดียว ไม่บอกว่าขึ้นหรือลง ไม่คำนวณผลตอบแทนหรือสัญญาณ
usage: db1_spike.py raw <โฟลเดอร์ bi5> | csv <โฟลเดอร์ tick> <ปี> [ปี…] | --selftest
กระโดด X = ราคากลางของทั้งกลุ่มห่างจาก tick ก่อนและหลังกลุ่มเกิน X ทางเดียวกัน ก่อนกับหลังต่างกันไม่เกิน X/4 และทั้งหมดอยู่ใน 60 วินาที"""
import datetime as D, lzma, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
T = np.dtype([("ms", ">u4"), ("ask", ">u4"), ("bid", ">u4"), ("va", ">f4"), ("vb", ">f4")]); X = (.0005, .001, .0017, .003, .005); SPAN = 60_000

def count(t, p):
    """จำนวนกลุ่มต่อ X"""
    o = np.zeros(len(X), int)
    for n in (1, 2, 3):
        if len(p) < n + 2: break
        a, b = p[:-n - 1], p[n + 1:]; W = np.stack([p[1 + j:len(p) - n + j] for j in range(n)]); up, dn = W.min(0) / np.maximum(a, b) - 1, 1 - W.max(0) / np.minimum(a, b); m, g, ok = np.maximum(up, dn), np.abs(a / b - 1), t[n + 1:] - t[:-n - 1] <= SPAN
        o += [int((ok & (m > x) & (g <= x / 4)).sum()) for x in X]
    return o

def mid(k, p):
    """ค่ากลางของ tick ในแต่ละช่อง (จำนวนคู่ = ค่าเฉลี่ยสองตัวกลาง)"""
    j = np.lexsort((p, k)); q = p[j]; a = np.flatnonzero(np.append(True, k[1:] != k[:-1])); n = np.diff(np.append(a, len(k))); return (q[a + (n - 1) // 2] + q[a + n // 2]) / 2

def slots(t, p, med=False):
    """ช่อง 5 วินาทีที่ราคาสุดท้ายห่างจากค่ากลางของ tick ในช่อง 60 วินาทีรอบมันเกิน X (ก่อน 30 วินาทีและหลัง 30 วินาทีต่างกันไม่เกิน X/4 = ราคาไม่ได้เปลี่ยนระดับจริง) · คืน (จำนวนต่อ X + [ช่องที่เกิน 0.05% และช่องถัดไปวัดได้, ในนั้นช่องถัดไปเกินทางเดียวกัน], ช่องที่วัดได้)"""
    k = t // 5000; e = np.flatnonzero(np.append(k[1:] != k[:-1], True)); K, L = k[e], mid(k, p) if med else p[e]; n = len(K); o = np.zeros(len(X) + 2, int)
    if n < 13: return o, 0
    W = np.lib.stride_tricks.sliding_window_view(L, 13); ok = K[12:] - K[:-12] <= 24; A, B, e6 = np.median(W[:, :6], 1), np.median(W[:, 7:], 1), W[:, 6] / np.median(W, 1) - 1; m = np.abs(e6); g = np.abs(A / B - 1); a = ok & (m > X[0]) & (g <= X[0] / 4); nx = a[:-1] & ok[1:] & (K[7:-6] - K[6:-7] == 1); return np.array([int((ok & (m > x) & (g <= x / 4)).sum()) for x in X] + [int(nx.sum()), int((nx & (e6[1:] * np.sign(e6[:-1]) > X[0])).sum())]), int(ok.sum())

def raw(d):
    s, w5, s2 = np.zeros(len(X) + 2, int), 0, np.zeros(len(X) + 2, int); y = int(os.path.basename(d)); o, n, days, t0, p0 = np.zeros(len(X), int), 0, set(), np.zeros(0, np.int64), np.zeros(0)
    for f in sorted(os.listdir(d)):
        w = D.datetime(y, int(f[:2]), int(f[2:4]), int(f[5:7])) if f.endswith(".bi5") else None
        if w is None or w < D.datetime(2003, 8, 1): continue
        b = open(os.path.join(d, f), "rb").read()
        if not b: continue
        r = np.frombuffer(lzma.decompress(b), T); t = r["ms"].astype(np.int64) + int((w - D.datetime(1970, 1, 1)).total_seconds()) * 1000; p = (r["ask"].astype(float) + r["bid"]) / 2; n += len(r); days.add(f[:4])
        o += count(np.r_[t0, t], np.r_[p0, p]) - count(t0, p0); t0, p0 = t[-4:], p[-4:]          # ต่อขอบชั่วโมงด้วย 4 tick ท้าย
        a, c = slots(t, p); s += a; w5 += c; s2 += slots(t, p, True)[0]
    return y, n, len(days), o, s, w5, s2

def csv(a):
    import pandas as pd
    s, w5, s2 = np.zeros(len(X) + 2, int), 0, np.zeros(len(X) + 2, int); o, n, t0, p0 = np.zeros(len(X), int), 0, np.zeros(0, np.int64), np.zeros(0); days = set()
    for c in pd.read_csv(os.path.join(a[0], f"XAUUSD_ticks_eet_{a[1]}.csv"), sep="\t", header=None, names=["t", "b", "a"], dtype={"t": np.int64, "b": float, "a": float}, chunksize=4_000_000):
        t, p = c.t.to_numpy(), (c.a.to_numpy() + c.b.to_numpy()) / 2; n += len(t); days |= set(np.unique(t // 86_400_000).tolist()); o += count(np.r_[t0, t], np.r_[p0, p]) - count(t0, p0); t0, p0 = t[-4:], p[-4:]; q, c = slots(t, p); s += q; w5 += c; s2 += slots(t, p, True)[0]
    return int(a[1]), n, len(days), o, s, w5, s2

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); A = sys.argv[1:]
    if A == ["--selftest"]:
        p = np.full(60, 400.); t = np.arange(60) * 1000; p[10] *= 1.002; p[20:22] *= .996; p[30:34] *= 1.01; p[40:] *= 1.01; a = count(t, p).tolist(); t2 = t.copy(); t2[21:] += 100_000; b = count(t2, p).tolist(); c = (count(t[:21], p[:21]) + count(t[17:], p[17:]) - count(t[17:21], p[17:21])).tolist()
        q = np.full(200, 400.); q[50] *= 1.002; q[100:] *= 1.01; sl = slots(np.arange(200) * 5000, q); ok = mid(np.array([1, 1, 1, 2, 2, 5]), np.array([3., 1., 2., 4., 2., 9.])).tolist() == [2, 3, 9] and sl[0].tolist() == [1, 1, 1, 0, 0, 1, 0] and sl[1] == 188 and a == [2, 2, 2, 1, 0] and b == [1, 1, 1, 0, 0] and c == a; print("SELFTEST", "PASS" if ok else ("FAIL", a, b, c, sl)); sys.exit(not ok)
    if len(A) < 2: sys.exit(__doc__)
    J = [os.path.join(A[1], str(y)) for y in range(2003, 2011)] if A[0] == "raw" else [(A[1], y) for y in A[2:]]
    print("ปี · tick · วัน · จำนวนครั้งที่กระโดดเกิน " + " / ".join(f"{x:.2%}" for x in X))
    with ProcessPoolExecutor(3) as ex:
        for y, n, d, o, s, w, s2 in ex.map(raw if A[0] == "raw" else csv, J): print(y, n, d, "·", " / ".join(map(str, o)), "· ราคาที่กติกาใช้ (ช่อง 5 วินาที)", w, "ช่อง ห่างเกิน", " / ".join(f"{x / max(w, 1):.3%}" for x in s[:-2]), f"· เพี้ยนแล้วช่องถัดไปเพี้ยนทางเดิม {s[-1] / max(s[-2], 1):.0%} · ถ้าใช้ค่ากลางของช่อง", " / ".join(f"{x / max(w, 1):.3%}" for x in s2[:-2]), f"ค้างทางเดิม {s2[-1] / max(s2[-2], 1):.0%}", flush=True)
