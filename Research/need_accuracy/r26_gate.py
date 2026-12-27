"""r26_gate.py - ด่านไม่ดูทิศของแนวจาก SE [M12] · usage: r26_gate.py <Data> <ปี...> | --selftest
ไม่คำนวณความสัมพันธ์กับราคาหลังหน้าต่าง · สุ่ม 12 จุดต่อปี จุดละ 4 MB
เกณฑ์เขียนก่อนเห็นผล (28 ธ.ค. 2026):
 G1 ตัวแปร bid/ask ห้านาที (x1 x2 psi D ถอย ไล่) หักราคา 1/5/15 นาทีออก: ปิดตัวที่แท่งอธิบาย > 90% หรือหน้าต่างติดกันสัมพันธ์ < 0.05 เกินครึ่งของปี
 G2 จังหวะต้นนาที: ปิดเมื่อขอบบน 95% ของส่วนแบ่งความผันผวนวินาที 0-2 <= 6% ทุกปี (สุ่ม = 5%)
 G3 รอ spread แคบ: ปิดเมื่อประหยัดต่อขา (bp) <= แรงที่เสีย 0.0155/0.0306/0.0598 ที่รอ 5/10/20 วินาที ทุกค่า"""
import os, sys, numpy as np
N = ("x1", "x2", "psi", "D", "ถอย", "ไล่")
def feats(t, b, a):
    m, s = (a+b)/2, a-b; dm, ds, da, db = np.diff(m), np.diff(s), np.diff(a), np.diff(b)
    ev = np.flatnonzero(((np.abs(db) >= 2.5) & (np.abs(da) < .5)) | ((np.abs(da) >= 2.5) & (np.abs(db) < .5)))+1
    out = np.zeros(len(ev), int); kind = np.zeros(len(ev), int); end = np.zeros(len(ev), t.dtype)
    A, B, T = a.tolist(), b.tolist(), t.tolist(); n = len(T)
    for q, i in enumerate(ev.tolist()):
        isa = abs(A[i]-A[i-1]) > .5; L, O = (A, B) if isa else (B, A); g = 1 if L[i] > L[i-1] else -1
        kind[q] = (0 if g > 0 else 3) if isa else (2 if g > 0 else 1)   # 0 ask ขึ้น 1 bid ลง 2 bid ขึ้น 3 ask ลง
        j = i+1
        while j < n and T[j]-T[i] <= 10000:
            if (O[j]-O[i])*g >= 1.5: out[q] = 1; end[q] = T[j]; break
            if (L[j]-L[i])*g <= -1.5: out[q] = -1; end[q] = T[j]; break
            j += 1
    W = 300000; R = []; ks = np.arange(t[0]//W+13, t[-1]//W)
    for k in ks:
        i, j = np.searchsorted(t, (k*W, (k+1)*W))
        if j-i < 50: continue
        h = np.searchsorted(t, k*W-3600000); 
        if i-h < 200 or t[i]-t[i-1] > 60000: continue
        sb = np.median(s[h:i]); u, v = dm[i:j-1], ds[i:j-1]; w = s[i:j-1]-sb
        e = lambda z: z if z > 0 else np.nan
        x1 = (w*u).sum()/e(((w*u)**2).sum()**.5); x2 = (u*v).sum()/e(((u*u).sum()*(v*v).sum())**.5)
        ua, dbn = da[i:j-1], db[i:j-1]; up, dn = ua[ua > .5], -dbn[dbn < -.5]
        psi = np.log(up.mean()/dn.mean()) if len(up) > 5 and len(dn) > 5 else np.nan
        va, vb = np.abs(ua).sum(), np.abs(dbn).sum(); D = (va-vb)/e(va+vb)
        p, q = np.searchsorted(t[ev], (k*W, (k+1)*W)); kk, oo = kind[p:q], np.where(end[p:q] < (k+1)*W, out[p:q], 0)
        l = [np.log(((oo[kk == c] == 1).sum()+1)/((oo[kk == c] == -1).sum()+1)) for c in range(4)]
        past = [m[j-1]-m[max(np.searchsorted(t, (k+1)*W-x*60000)-1, 0)] for x in (1, 5, 15)]
        R.append([k, *past, x1, x2, psi, D, l[0]-l[1], l[2]-l[3]])
    return np.array(R) if R else np.zeros((0, 10))
def clock(t, m):
    k = t//1000; i = np.flatnonzero(np.diff(k))+0; ks, ms = k[i], m[i]; ok = np.diff(ks) <= 5
    d = np.diff(ms)[ok]; sec = ks[1:][ok] % 60; f = sec < 3; s = k % 60 < 3
    return (d[f]**2).sum(), (d**2).sum(), np.abs(d[f]).sum(), np.abs(d).sum(), s.sum(), len(s)
def wait(t, b, a):
    s = a-b; m = (a+b)/2; o = []
    for t0 in range(int(t[0])+3600000, int(t[-1])-30000, 60000):
        i = np.searchsorted(t, t0, "right")-1
        if t0-t[i] > 10000: continue
        h = np.searchsorted(t, t0-3600000); q = np.quantile(s[h:i+1], .25); r = [s[i]/m[i]*1e4]
        for w in (5000, 10000, 20000):
            j = np.searchsorted(t, t0+w, "right"); z = np.flatnonzero(s[i:j] <= q)
            r.append((s[i]-(s[i+z[0]] if len(z) else s[j-1]))/2/m[i]*1e4)
        o.append(r)
    return np.array(o) if o else np.zeros((0, 4))
def year(p, k=12, size=4 << 20):
    z = os.path.getsize(p); F, C, V = [], [], []
    with open(p, "rb") as f:
        for q in range(k):
            f.seek(int(z*(q+.5)/k)); f.readline(); L = f.read(size); L = L[:L.rfind(b"\n")]
            x = np.array(L.split(), float).reshape(-1, 3); t = x[:, 0].astype(np.int64); b, a = np.round(x[:, 1]*100), np.round(x[:, 2]*100)
            F.append(feats(t, b, a)); C.append(clock(t, (a+b)/2)); V.append(wait(t, b, a))
    return F, np.array(C, float), np.vstack(V)
def report(F, C, V):
    X, Y1, Y2 = [], [], []
    for f in F:
        if len(f) < 20: continue
        g = f.copy(); g[:, 1:] -= np.nanmean(g[:, 1:], 0); X.append(g)
    A = np.vstack(X); r = []
    for c, n in enumerate(N, 4):
        ok = np.isfinite(A[:, c]); P = A[ok, 1:4]; y = A[ok, c]; be = np.linalg.lstsq(P, y, rcond=None)[0]; e = y-P@be
        k = np.concatenate([i*10**9+x[:, 0]-x[0, 0] for i, x in enumerate(X)])[ok]; pos = {v: i for i, v in enumerate(k)}
        cc = []
        for lag in (1, 3):
            I = [(i, pos[v+lag]) for v, i in pos.items() if v+lag in pos]; I = np.array(I); cc.append(np.corrcoef(e[I[:, 0]], e[I[:, 1]])[0, 1])
        r.append(f"{n} แท่งอธิบาย {1-e.var()/y.var():.2f} ต่อเนื่อง 5น. {cc[0]:+.3f} 15น. {cc[1]:+.3f}")
    def sh(u, v):
        p = C[:, u].sum()/C[:, v].sum(); d = C[:, u]-p*C[:, v]; return p, p+1.96*(len(d)/(len(d)-1)*(d**2).sum())**.5/C[:, v].sum()
    print("  G1 จำนวนหน้าต่าง", len(A), "|", " | ".join(r)); a, b, c = sh(0, 1), sh(2, 3), sh(4, 5)
    print("  G2 วินาที 0-2: ความผันผวน %.4f (ขอบบน %.4f) · ระยะเดิน %.4f (%.4f) · จำนวน tick %.4f (%.4f)" % (*a, *b, *c))
    print("  G3 จุด %d · spread เฉลี่ย %.2f bp · ประหยัดต่อขา 5/10/20 วิ = %s bp" % (len(V), V[:, 0].mean(), "/".join("%.4f" % x for x in V[:, 1:].mean(0))), flush=True)
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]:
        g = np.random.default_rng(1); F, C, V = [], [], []
        for _ in range(3):
            n = 90000; t = np.cumsum(g.integers(100, 900, n)).astype(np.int64)+10**12; b = 120000+np.cumsum(g.choice([-3, 0, 3], n)); a = b+30+3*g.integers(0, 3, n)
            F.append(feats(t, b.astype(float), a.astype(float))); C.append(clock(t, (a+b)/2)); V.append(wait(t, b.astype(float), a.astype(float)))
        report(F, np.array(C, float), np.vstack(V)); A = np.vstack(F); C = np.array(C, float)
        ok = len(A) > 300 and abs(C[:, 0].sum()/C[:, 1].sum()-.05) < .005 and np.vstack(V)[:, 1:].mean() > 0 and np.nanmax(np.abs(A[:, 5])) <= 1
        i = [np.corrcoef(f[:-1, 5], f[1:, 5])[0, 1] for f in F]; ok = ok and abs(np.mean(i)) < .15; print("SELFTEST", "PASS" if ok else "FAIL"); sys.exit(not ok)
    for y in sys.argv[2:]: print(y); report(*year(os.path.join(sys.argv[1], f"XAUUSD_ticks_eet_{y}.csv")))
