"""r26_g4.py - ด่าน ก4 ของ x2 และ psi [M12 ฑ6.222 R4-R6] · ไม่คำนวณกับราคาหลังหน้าต่าง
usage: r26_g4.py real <Data> <ปี...> | worlds <โลก> <seed> <จำนวนปีจำลอง> | --selftest
1) ลบการกระพริบ: ฝั่งเดียวขยับ >= 1 เซนต์แล้วกลับมาอย่างน้อยครึ่งของที่ขยับและห่างเดิม <= 1 เซนต์ใน 2 วินาที โดยอีกฝั่งขยับ <= 1 เซนต์
2) x2 = sum(dm ds)/sqrt(sum dm^2 sum ds^2) · psi = ln(ก้าว ask ขึ้นเฉลี่ย / ก้าว bid ลงเฉลี่ย) เฉพาะก้าวที่อีกฝั่งนิ่ง >= 1 เซนต์ อย่างน้อยฝั่งละ 5 ก้าว
   คิดในห้านาที จากทุก tick และจากราคาล่าสุดทุก 1 วินาที (ใช้แบบ 1 วินาทีเป็นหลัก)
3) เกณฑ์ตั้งก่อนรัน (28 ธ.ค. 2026) ต่อปี: A ตัวคุมอธิบาย <= 50% · B ทุก tick กับ 1 วินาทีสัมพันธ์ >= 0.7 · C ต่อเนื่องหน้าต่างถัดไป ขอบล่าง 95% >= 0.05 หลังหักตัวคุมและค่าเฉลี่ย 12 หน้าต่างก่อน (มีอย่างน้อย 6)
   ผ่าน = A ทุกปี และ B, C อย่างน้อย 8 จาก 9 ปี · ปิด = ขอบบนของ C < 0.05 อย่างน้อย 5 ปี · นอกนั้น = พัก · รันครั้งเดียว ไม่ปรับนิยามหลังเห็นผล
โลกจำลองต้องได้ก่อน: กระพริบล้วนผ่าน <= 5% · แรงฝั่งเดียวที่อยู่นานผ่าน >= 80%"""
import os, sys, numpy as np
def deflicker(t, b, a):
    T, B, A = t.tolist(), b.tolist(), a.tolist(); n = len(T); i = 1
    while i < n:
        db, da = abs(B[i]-B[i-1]), abs(A[i]-A[i-1])
        if (db >= 1) == (da >= 1) or min(db, da) > 0: i += 1; continue
        X, O = (B, A) if db else (A, B); x0, o0 = X[i-1], O[i-1]; j = i+1; hit = False
        while j < n and T[j]-T[i] <= 2000 and abs(O[j]-o0) <= 1:
            if abs(X[j]-x0) <= min(1, abs(X[i]-x0)/2): hit = True; break
            j += 1
        if hit: X[i:j] = [x0]*(j-i); i = j
        else: i += 1
    return t, np.array(B), np.array(A)
def second(t, b, a):
    k = t//1000; e = np.r_[np.flatnonzero(np.diff(k)), len(k)-1]; return k[e]*1000, b[e], a[e]
def pair(b, a):
    da, db = np.diff(a), np.diff(b); dm, ds = (da+db)/2, da-db; q = (dm@dm)*(ds@ds); x2 = dm@ds/q**.5 if q > 0 else np.nan
    u, d = da[(da >= 1) & (db == 0)], -db[(db <= -1) & (da == 0)]; return x2, (np.log(u.mean()/d.mean()) if min(len(u), len(d)) >= 5 else np.nan)
def windows(t, b, a):
    """แถวละหน้าต่าง: k, x2s, psis, x2t, psit, ตัวคุม..."""
    n0 = t; t, b, a = deflicker(t, b, a); ts, bs, as_ = second(t, b, a); m, s = (bs+as_)/2, as_-bs; W = 300000; R = []
    if len(ts) < 100: return np.zeros((0, 40))
    for k in range(int(ts[0]//W)+13, int(ts[-1]//W)):
        e = (k+1)*W; i, j = np.searchsorted(ts, (k*W, e)); p, q = np.searchsorted(t, (k*W, e))
        h = np.searchsorted(ts, k*W-3600000)
        if j-i < 60 or i-h < 600: continue
        g = lambda x: np.log(m[j-1]/m[max(np.searchsorted(ts, e-x*60000)-1, 0)])*1e4
        sb = np.median(s[h:i]); r = [g(x) for x in (1, 5, 15, 60)]; rv = np.sqrt((np.diff(np.log(m[i:j]))**2).sum())*1e4; mi = 0.
        for z in range(5):
            u, v = np.searchsorted(ts, (k*W+z*60000, k*W+(z+1)*60000))
            if v-u > 1: mi += (s[u:v].mean()-sb)*(m[v-1]-m[max(u-1, 0)])
        lv = s[i:j].mean()-sb; hr = np.zeros(24); hr[k*W//3600000 % 24] = 1
        R.append([k, *pair(bs[i-1:j], as_[i-1:j]), *pair(b[max(p-1, 0):q], a[max(p-1, 0):q]), *r, abs(r[1]), rv, lv, lv*r[1], np.log(q-p), mi, (s[j-1]-s[i])*(m[j-1]-m[i]), *hr])
    return np.array(R) if R else np.zeros((0, 40))
def judge(F, rng):
    """F = ก้อนข้อมูล (หนึ่งก้อนหนึ่งหน่วยสุ่ม) · คืน {ชื่อ: (A, B, C ต่ำ กลาง สูง, จำนวน)}"""
    out = {}
    for c, nm in ((1, "x2"), (2, "psi")):
        X, y, y2, g, k = [], [], [], [], []
        for q, f in enumerate(F):
            f = f[np.isfinite(f[:, c]) & np.isfinite(f[:, c+2])] if len(f) else f
            if len(f): X.append(f[:, 5:]); y.append(f[:, c]); y2.append(f[:, c+2]); g.append(np.full(len(f), q)); k.append(f[:, 0])
        if not X: out[nm] = None; continue
        X, y, y2, g, k = np.vstack(X), *map(np.concatenate, (y, y2, g, k)); sd = X.std(0); sd[sd == 0] = 1; X = X/sd
        e = y-X@np.linalg.lstsq(X, y, rcond=None)[0]; A = 1-e.var()/y.var(); B = np.corrcoef(y, y2)[0, 1]
        pos = {(q, w): i for i, (q, w) in enumerate(zip(g, k))}; d = {}
        for (q, w), i in pos.items():
            v = [e[pos[q, w-z]] for z in range(1, 13) if (q, w-z) in pos]
            if len(v) >= 6: d[q, w] = e[i]-np.mean(v)
        S = np.zeros((len(F), 3)); N = 0
        for (q, w), v in d.items():
            if (q, w+1) in d: u = d[q, w+1]; S[q] += v*u, v*v, u*u; N += 1
        if N < 100: out[nm] = None; continue
        co = lambda T: T[..., 0]/np.sqrt(T[..., 1]*T[..., 2]); I = rng.integers(0, len(F), (1000, len(F))); z = co(S[I].sum(1))
        out[nm] = (A, B, *np.nanquantile(z, .025, keepdims=True), co(S.sum(0)), *np.nanquantile(z, .975, keepdims=True), N)
    return out
def world(kind, g, sec=43200):
    """หน่วยเซนต์ · ราคากลางเดินสุ่ม bid/ask ตามกันใน 0.3-3 วินาที · สถานะ u อยู่นาน ครึ่งชีวิต 20 นาที เลือกฝั่งที่ถอยชั่วคราว
    flicker = ถอยเฉลี่ย 0.5 วินาที · flicker1 = 1 วินาที · random = ไม่มีสถานะ ถอยเฉลี่ย 6 วินาที · force = มีสถานะ ถอยเฉลี่ย 6 วินาที"""
    E = []; t = 0.; m = 0
    n = g.poisson(sec/4); T = np.sort(g.uniform(0, sec, n)); st = g.choice([-4, -3, 3, 4], n); first = g.random(n) < .5; lag = g.uniform(.3, 3, n)
    for x, y, f, l in zip(T, st, first, lag): E += [(x, y if f else 0, 0 if f else y), (x+l, 0 if f else y, y if f else 0)]
    ph = .5**(1/20); u = np.zeros(sec//60+1); z = g.standard_normal(len(u)); u[0] = z[0]
    for i in range(1, len(u)): u[i] = ph*u[i-1]+(1-ph*ph)**.5*z[i]
    n = g.poisson(sec/6); T = np.sort(g.uniform(0, sec, n)); dur = g.exponential({"flicker": .5, "flicker1": 1., "random": 6., "force": 6.}[kind], n)
    p = np.full(n, .5) if kind == "random" else 1/(1+np.exp(-1.5*u[(T//60).astype(int)])); ask = g.random(n) < p; J = g.integers(3, 9, n)
    for x, l, k, y in zip(T, dur, ask, J): E += [(x, 0, y), (x+l, 0, -y)] if k else [(x, -y, 0), (x+l, y, 0)]
    E.sort(); E = np.array(E); t = (E[:, 0]*1000).astype(np.int64)+3600000*400000; return t, 130000.+np.cumsum(E[:, 1]), 130030.+np.cumsum(E[:, 2])
def show(o):
    return " | ".join(f"{n} ตัวคุม {v[0]:.2f} ทุกtick~1วิ {v[1]:.2f} ต่อเนื่อง {v[3]:+.3f} [{v[2]:+.3f}, {v[4]:+.3f}] n {v[5]}" if v else f"{n} ข้อมูลไม่พอ" for n, v in o.items())
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); m = sys.argv[1]
    if m == "--selftest":
        t = np.arange(4000)*500+3600000*400000; fl = np.arange(4000) % 2*5.; o = np.full(4000, 130000.); F = lambda b, a: deflicker(t, b, a)[1:]
        b, a = F(o, o+30+fl); c = [np.ptp(a[:-1]) == 0]   # tick สุดท้ายยังไม่กลับ จึงไม่นับเป็นการกระพริบ
        b, a = F(o-fl, o+30); c.append(np.ptp(b[:-1]) == 0)
        st = np.cumsum(np.tile([6., -3, -3], 1334)[:4000]); c.append(np.isnan(pair(o+st, o+st+30)[1])); g = np.random.default_rng(3)
        b, a = o+g.integers(-9, 9, 4000), o+40+g.integers(-9, 9, 4000)*(np.arange(4000) % 3 == 0); x, y = pair(b, a), pair(-a, -b); c.append(np.allclose(x, -np.array(y)))
        slow = (np.arange(4000)//10 % 2)*5.; c.append(np.array_equal(F(o, o+30+slow)[1], o+30+slow)); one = o+30+(np.arange(4000) >= 7); c.append(np.array_equal(F(o, one)[1], one)); print("SELFTEST", "PASS" if all(c) else "FAIL", c); sys.exit(not all(c))
    if m == "worlds":
        g = np.random.default_rng(int(sys.argv[3])); N = int(sys.argv[4]); P = {"x2": [], "psi": []}
        for q in range(N):
            for n, v in judge([windows(*world(sys.argv[2], g)) for _ in range(24)], g).items(): P[n].append((v[0] <= .5, v[1] >= .7, v[2] >= .05, v[3], v[4] < .05) if v else (0, 0, 0, np.nan, 0))
            if q == 0: print(show(judge([windows(*world(sys.argv[2], g)) for _ in range(24)], g)), flush=True)
        for n, v in P.items(): v = np.array(v, float); print("WORLD", sys.argv[2], n, "ปีจำลอง", N, "A %.3f B %.3f C %.3f ปิด %.3f" % (*v[:, :3].mean(0), v[:, 4].mean()), "ต่อเนื่องเฉลี่ย %.3f" % np.nanmean(v[:, 3]), flush=True)
    if m == "real":
        for y in sys.argv[3:]:
            p = os.path.join(sys.argv[2], f"XAUUSD_ticks_eet_{y}.csv"); z = os.path.getsize(p); F = []
            with open(p, "rb") as f:
                for q in range(24):
                    f.seek(int(z*(q+.5)/24)); f.readline(); L = f.read(4 << 20); x = np.array(L[:L.rfind(b"\n")].split(), float).reshape(-1, 3)
                    F.append(windows(x[:, 0].astype(np.int64), np.round(x[:, 1]*100), np.round(x[:, 2]*100)))
            print(y, show(judge(F, np.random.default_rng(int(y)))), flush=True)
