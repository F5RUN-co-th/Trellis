"""r26_quote.py - นับว่า bid กับ ask ของ tick ทองขยับแยกกันบ่อยแค่ไหน · ไม่คำนวณผลตอบแทนหลังจากนั้น ไม่พิมพ์ทิศ
usage: r26_quote.py <โฟลเดอร์ Data> | --selftest · อ่านทีละก้อน 4 MB สุ่ม 12 จุดต่อปี"""
import os, sys, tempfile
def count(b, a):
    c = dict(n=0, both=0, bid=0, ask=0, spread=0, lead=0, close=0)
    prev = None
    for i in range(1, len(b)):
        db, da = round(b[i]-b[i-1], 3), round(a[i]-a[i-1], 3); c["n"] += 1
        k = "both" if db and da else "bid" if db else "ask" if da else None
        if k: c[k] += 1
        if db != da: c["spread"] += 1
        # ฝั่งหนึ่งขยับเดี่ยว แล้ว tick ถัดไปอีกฝั่งขยับทางเดียวกัน = ปิดช่องแบบตาม
        if prev and k in ("bid", "ask"):
            pk, ps = prev; s = (db or da) > 0
            c["lead"] += 1; c["close"] += int(pk != k and ps == s)
        prev = (k, (db or da) > 0) if k in ("bid", "ask") else None
    return c
def sample(p, k=12, size=4 << 20):
    z = os.path.getsize(p); T = {}; sp = []
    with open(p, "rb") as f:
        for j in range(k):
            f.seek(int(z*(j+.5)/k)); f.readline(); L = f.read(size).split(b"\n")[:-1]
            q = [x.split() for x in L]; b = [float(x[1]) for x in q]; a = [float(x[2]) for x in q]
            for key, v in count(b, a).items(): T[key] = T.get(key, 0)+v
            sp += [round(y-x, 3) for x, y in zip(b, a)]
    sp.sort(); return T, [sp[int(len(sp)*u)] for u in (.05, .5, .95)], len(set(sp))
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]:
        c = count([1, 2, 2, 3, 3], [2, 3, 4, 4, 4]); ok = c == dict(n=4, both=1, bid=1, ask=1, spread=2, lead=1, close=1); print("SELFTEST", "PASS" if ok else ("FAIL", c)); sys.exit(not ok)
    print("ปี | tick | สองฝั่งพร้อมกัน | bid เดี่ยว | ask เดี่ยว | spread เปลี่ยน | เดี่ยวแล้วอีกฝั่งตาม | spread 5/50/95% | จำนวนค่า spread")
    for y in range(2012, 2021):
        c, q, u = sample(os.path.join(sys.argv[1], f"XAUUSD_ticks_eet_{y}.csv")); n = c["n"]
        print(y, n, *("%.3f" % (c[k]/n) for k in ("both", "bid", "ask", "spread")), "%.3f" % (c["close"]/max(1, c["lead"])), q, u, sep=" | ", flush=True)
