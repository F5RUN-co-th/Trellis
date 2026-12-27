"""r26_fast.py - spread ทองเมื่อราคาวิ่งแรงเทียบปกติ (ไม่ดูทิศ ไม่ดูผลหลังจากนั้น) · usage: r26_fast.py <Data> <ปี...> | --selftest
สุ่ม 24 จุดต่อปี จุดละ 4 MB · ช่อง 5 นาที · แรง = ช่วงสูงสุดถึงต่ำสุดของ bid ในช่อง หารราคา · spread = tick แรกของช่องถัดไป"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
def bars(rows):
    out, cur = [], None
    for t, b, a in rows:
        k = t//300000
        if k != cur:
            if cur is not None: out.append((cur, (hi-lo)/b0*1e4, sp0, n))
            cur, hi, lo, b0, sp0, n = k, b, b, b, (a-b)/b*1e4, 0
        hi, lo, n = max(hi, b), min(lo, b), n+1
    return [(x[1], y[2]) for x, y in zip(out[1:], out[2:]) if y[0] == x[0]+1]
def year(p, k=24, size=4 << 20):
    z = os.path.getsize(p); R = []
    with open(p, "rb") as f:
        for j in range(k):
            f.seek(int(z*(j+.5)/k)); f.readline(); L = f.read(size).split(b"\n")[:-1]
            R += bars([(int(x[0]), float(x[1]), float(x[2])) for x in (l.split() for l in L)])
    R.sort(); q = lambda v, u: sorted(v)[int(len(v)*u)]; n = len(R); s = [x[1] for x in R]
    return n, [round(q(s[int(n*a):int(n*b)], .5), 2) for a, b in ((0, .5), (.5, .95), (.95, .99), (.99, 1))], round(q(s[int(n*.95):], .9), 2)
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]:
        r = [(i*300000+d, 100+d/1e5*i, 100.1+d/1e5*i) for i in range(5) for d in (0, 1000)]; o = bars(r)
        ok = len(o) == 2 and abs(o[0][0]-1) < 1e-6 and abs(o[0][1]-10) < 1e-6; print("SELFTEST", "PASS" if ok else ("FAIL", o)); sys.exit(not ok)
    for y in sys.argv[2:]:
        n, m, t = year(os.path.join(sys.argv[1], f"XAUUSD_ticks_eet_{y}.csv")); print(y, "| ช่อง", n, "| spread กลาง bp ช้าครึ่งล่าง/50-95%/95-99%/แรงสุด 1%", m, "| 90% ของแรงสุด 5%", t, "| เท่าของปกติ %.2f" % (m[3]/m[0]), flush=True)
