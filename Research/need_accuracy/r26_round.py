"""r26_round.py - การขยับแยกของ bid/ask ที่การปัดเศษ 2 ตำแหน่งสร้างไม่ได้ และอัตราตามเทียบการสลับลำดับ · ไม่ดูทิศหลังจากนั้น
usage: r26_round.py <Data> <ปี...> | --selftest · หน่วยเซนต์ · |เปลี่ยน spread| >= 3 เซนต์ = ปัดเศษสร้างไม่ได้ (คลาดได้น้อยกว่า 2)"""
import os, sys, random
def events(r):
    # เหตุ = ฝั่งเดียวขยับ >=3 เซนต์ อีกฝั่งนิ่ง · ตาม = ภายใน 5 วินาที อีกฝั่งไปทางเดียวกัน >=2 เซนต์ก่อนฝั่งเดิมถอย
    n = len(r)-1; big = one = fol = ret = 0
    for i in range(1, len(r)):
        db, da = r[i][1]-r[i-1][1], r[i][2]-r[i-1][2]; big += abs(da-db) >= 3
        if (abs(db) >= 3 and da == 0) or (abs(da) >= 3 and db == 0):
            one += 1; s = 1 if db+da > 0 else -1; L, O = (1, 2) if db else (2, 1); j = i+1
            while j < len(r) and r[j][0]-r[i][0] <= 5000:
                if (r[j][O]-r[i][O])*s >= 2: fol += 1; break
                if (r[j][L]-r[i][L])*s <= -2: ret += 1; break
                j += 1
    return n, big, one, fol, ret
def shuffle(r, g):
    d = [(y[1]-x[1], y[2]-x[2]) for x, y in zip(r, r[1:])]; g.shuffle(d); o = [r[0]]
    for t, (b, a) in zip((x[0] for x in r[1:]), d): o.append((t, o[-1][1]+b, o[-1][2]+a))
    return o
def year(p, k=12, size=2 << 20):
    z = os.path.getsize(p); A = [0]*5; B = [0]*5; g = random.Random(7); sp = []
    with open(p, "rb") as f:
        for j in range(k):
            f.seek(int(z*(j+.5)/k)); f.readline(); L = f.read(size).split(b"\n")[:-1]
            r = [(int(x[0]), round(float(x[1])*100), round(float(x[2])*100)) for x in (l.split() for l in L)]
            A = [u+v for u, v in zip(A, events(r))]; B = [u+v for u, v in zip(B, events(shuffle(r, g)))]
    return A, B
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]:
        r = [(0, 100, 130), (1, 105, 130), (2, 105, 135), (3, 105, 140), (4, 105, 135), (5, 106, 136)]; e = events(r)
        ok = e == (5, 4, 4, 1, 1); print("SELFTEST", "PASS" if ok else "FAIL", e); sys.exit(not ok)
    for y in sys.argv[2:]:
        A, B = year(os.path.join(sys.argv[1], f"XAUUSD_ticks_eet_{y}.csv")); f = lambda c: "ตาม %.3f ถอย %.3f" % (c[3]/c[2], c[4]/c[2])
        print(y, "| tick", A[0], "| spread เปลี่ยน >=3 เซนต์ %.3f" % (A[1]/A[0]), "| ฝั่งเดียว >=3 เซนต์ %.3f" % (A[2]/A[0]), "| จริง", f(A), "| สลับลำดับ", f(B), flush=True)
