"""db1_tickq.py — คุณภาพ bid/ask ของ tick ดิบทองปี 2003–2010 (bi5) · ดูเฉพาะ spread ลำดับเวลา และค่าเสีย ไม่คำนวณผลตอบแทน ทิศ หรือสัญญาณ
usage: db1_tickq.py <โฟลเดอร์ raw> <pattern.npz> | --selftest"""
import datetime as D, lzma, os, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
T = np.dtype([("ms", ">u4"), ("ask", ">u4"), ("bid", ">u4"), ("va", ">f4"), ("vb", ">f4")])

def year(d):
    y = int(os.path.basename(d)); c = dict(tick=0, ask_lt_bid=0, equal=0, zero=0, back=0, over_hour=0, same_ms=0, files=0, empty=0, slots=0); S = []; lo, hi = 1e9, 0
    for f in sorted(os.listdir(d)):
        if not f.endswith(".bi5") or D.datetime(y, int(f[:2]), int(f[2:4])) < D.datetime(2003, 8, 1): continue
        b = open(os.path.join(d, f), "rb").read(); c["files"] += 1
        if not b: c["empty"] += 1; continue
        r = np.frombuffer(lzma.decompress(b), T); ms, a, q = (r[n].astype(np.int64) for n in ("ms", "ask", "bid")); g = np.diff(ms)
        c["tick"] += len(r); c["ask_lt_bid"] += int((a < q).sum()); c["equal"] += int((a == q).sum()); c["zero"] += int(((a <= 0) | (q <= 0)).sum()); c["back"] += int((g < 0).sum()); c["same_ms"] += int((g == 0).sum()); c["over_hour"] += int((ms >= 3_600_000).sum()); c["slots"] += len(np.unique(ms // 5000)); S.append(((a - q) / 1000).astype(np.float32)); lo, hi = min(lo, q.min() / 1000), max(hi, a.max() / 1000)
    s = np.concatenate(S); return y, c, np.quantile(s, [.01, .5, .95, .99, .9999]).round(2).tolist() + [round(float(s.max()), 2)], int((s > 5).sum()), (lo, hi)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]:
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "2004"); os.mkdir(p); r = np.array([(10, 400300, 400000, 1, 1), (10, 400000, 400300, 1, 1), (5, 400000, 400000, 1, 1), (3_600_001, 406000, 400000, 1, 1)], T); open(os.path.join(p, "0105_10.bi5"), "wb").write(lzma.compress(r.tobytes(), lzma.FORMAT_ALONE)); open(os.path.join(p, "0105_11.bi5"), "wb").close()
            _, c, q, w, z = year(p); ok = c == dict(tick=4, ask_lt_bid=1, equal=1, zero=0, back=1, over_hour=1, same_ms=1, files=2, empty=1, slots=2) and w == 1 and q[-1] == 6.0 and z == (400.0, 406.0)
        print("SELFTEST", "PASS" if ok else ("FAIL", c, q, w, z)); sys.exit(not ok)
    if len(sys.argv) != 3: sys.exit(__doc__)
    Z = np.load(sys.argv[2])
    with ProcessPoolExecutor(3) as ex:
        for y, c, q, w, z in ex.map(year, [os.path.join(sys.argv[1], str(y)) for y in range(2003, 2011)]): print(y, c, "· spread $ 1/50/95/99/99.99%/สูงสุด", q, "· เกิน $5", w, "· ช่วงราคา", tuple(round(float(x), 1) for x in z), "· ช่องตรงกับ pattern", int(np.unpackbits(Z[f"b{y}"], axis=1, count=17280).sum()) == c["slots"], flush=True)
