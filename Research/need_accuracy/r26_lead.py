"""r26_lead.py - ใครนำ bid หรือ ask นับหนึ่งเหตุครั้งเดียว (แก้ตาม ฑ6.221 J1-J3) · ไม่คำนวณกับราคาหลังเหตุจบ
usage: r26_lead.py <Data> <ปี...> | --selftest · หน่วยเซนต์
หนึ่งเหตุ: ฝั่งเดียวขยับ >= 3 อีกฝั่งไม่ขยับ จบเมื่ออีกฝั่งตาม >= 2 หรือฝั่งเดิมถอย >= 2 หรือครบ 5 วินาที · ระหว่างนั้นไม่เปิดเหตุใหม่ · tick ที่จบเหตุไม่เริ่มเหตุถัดไป
เปิดเหตุได้เมื่อ spread ก่อนขยับห่างไม่เกิน 2 เซนต์จากค่ากลางรายวินาทีของ 60 วินาทีก่อน (ฑ6.222 K2 · ใช้เกณฑ์เดิม รันครั้งเดียว ผลนี้เป็นที่สุด)
เกณฑ์ก่อนรัน (28 ธ.ค. 2026): ที่ราคาล่าสุดทุก 1 วินาที ตาม/(ตาม+ถอย) อยู่ข้างเดียวกันของ 0.50 โดยช่วง 95% ไม่คร่อม อย่างน้อย 8 จาก 9 ปี · ไม่ผ่าน = พักแนวผู้นำ (P-W) · ไม่ใช้ปิด x1 x2 psi
ช่วง 95% คิดจากช่วงข้อมูล 24 จุดต่อปีเป็นหน่วยสุ่ม"""
import os, sys
import numpy as np
KEY = {(1, 1): 0, (1, -1): 1, (0, 1): 2, (0, -1): 3}   # (ask นำ?, ทิศ): ask ขึ้น, ask ลง, bid ขึ้น, bid ลง
def normal(r):
    """ค่ากลางของ spread รายวินาที 60 วินาทีก่อนวินาทีของ tick นั้น · ประวัติไม่ครบ 60 วินาที = ว่าง"""
    t = np.array([x[0]//1000 for x in r]); sp = np.array([x[2]-x[1] for x in r], float); g = np.arange(t[0], t[-1]+1)
    v = sp[np.searchsorted(t, g, "right")-1]; m = np.full(len(g), np.nan)
    if len(g) > 60: m[60:] = np.median(np.lib.stride_tricks.sliding_window_view(v, 60)[:-1], axis=1)
    return m[t-t[0]].tolist()
def events(r, hold=5000):
    """คืน ตาม[4], ถอย[4], หมดเวลา"""
    F, R, late, i, n = [0]*4, [0]*4, 0, 1, len(r); N = normal(r)
    while i < n:
        db, da = r[i][1]-r[i-1][1], r[i][2]-r[i-1][2]
        if not ((abs(db) >= 3 and da == 0) or (abs(da) >= 3 and db == 0)) or not abs(r[i-1][2]-r[i-1][1]-N[i-1]) <= 2: i += 1; continue
        ask = int(da != 0); g = 1 if da+db > 0 else -1; L, O = (2, 1) if ask else (1, 2); j = i+1; k = KEY[ask, g]
        while True:
            if j >= n: return F, R, late
            if r[j][0]-r[i][0] > hold: late += 1; i = j+1; break
            if (r[j][O]-r[i][O])*g >= 2: F[k] += 1; i = j+1; break
            if (r[j][L]-r[i][L])*g <= -2: R[k] += 1; i = j+1; break
            j += 1
    return F, R, late
def second(r):
    o = []
    for x in r:
        s = x[0]//1000
        if o and o[-1][0]//1000 == s: o[-1] = (s*1000, x[1], x[2])
        else: o.append((s*1000, x[1], x[2]))
    return o
def year(p, k=24, size=2 << 20):
    z = os.path.getsize(p); G = {"ทุก tick": [], "ทุก 1 วินาที": []}
    with open(p, "rb") as f:
        for j in range(k):
            f.seek(int(z*(j+.5)/k)); f.readline(); L = f.read(size).split(b"\n")[:-1]
            r = [(int(x[0]), round(float(x[1])*100), round(float(x[2])*100)) for x in (l.split() for l in L)]
            G["ทุก tick"].append(events(r)); G["ทุก 1 วินาที"].append(events(second(r)))
    return G
def ratio(E):
    f = [sum(e[0]) for e in E]; n = [sum(e[0])+sum(e[1]) for e in E]; N = sum(n); p = sum(f)/N; k = len(E)
    return p, 1.96*(k/(k-1)*sum((a-p*b)**2 for a, b in zip(f, n)))**.5/N, N
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]:
        def mk(st, n=10):
            q = [(k*1000, 1000, 1030) for k in range(70)]
            for _ in range(n):
                for db, da in st: t, b, a = q[-1]; q.append((t+100, b+db, a+da))
                t, b, a = q[-1]; q += [(t+1000*k, b, a) for k in range(1, 6)]
            return q
        z = [0]*4; up = mk([(0, 5), (5, 0)]); neg = [(t, -a, -b) for t, b, a in up]
        h = mk([], 0); t = h[-1][0]
        c = [events(up) == ([10, 0, 0, 0], z, 0), events(mk([(0, 5), (0, -5)])) == (z, [10, 0, 0, 0], 0), events(neg) == ([0, 0, 0, 10], z, 0),
             events(mk([(0, 5), (2, 0), (3, 0)])) == ([10, 0, 0, 0], z, 0), events(mk([(0, 10), (0, -3), (0, -7)])) == (z, [10, 0, 0, 0], 0),
             events(h+[(t+1, 1000, 1035), (t+9000, 1000, 1035), (t+9500, 1005, 1035), (t+9600, 1005, 1035)]) == (z, z, 1),
             second([(0, 1, 2), (900, 3, 4), (1100, 5, 6)]) == [(0, 3, 4), (1000, 5, 6)]]
        print("SELFTEST", "PASS" if all(c) else "FAIL", c); sys.exit(not all(c))
    for y in sys.argv[2:]:
        for n, E in year(os.path.join(sys.argv[1], f"XAUUSD_ticks_eet_{y}.csv")).items():
            p, h, N = ratio(E); s = [sum(e[0][c] for e in E) for c in range(4)]; u = [sum(e[1][c] for e in E) for c in range(4)]
            print(y, n, "| จบแล้ว", N, "| ตาม/(ตาม+ถอย) %.3f ± %.3f" % (p, h), "| ask นำ %.3f" % ((s[0]+s[1])/sum(s)), "| แยกฝั่ง ask %.3f bid %.3f" % ((s[0]+s[1])/(s[0]+s[1]+u[0]+u[1]), (s[2]+s[3])/(s[2]+s[3]+u[2]+u[3])),
                  "| หมดเวลา %.3f" % (sum(e[2] for e in E)/(N+sum(e[2] for e in E))), flush=True)
