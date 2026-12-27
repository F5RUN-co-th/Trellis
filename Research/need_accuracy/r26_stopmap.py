"""stopmap_gate.py - ด่านไม่ดูทิศของแผนที่ stop [M12] · usage: stopmap_gate.py <Data> 2012 .. 2020 | --selftest
ไม่พิมพ์และไม่คำนวณเครื่องหมายของราคาหลังแตะ · ใช้แท่ง M1 (date time O H L C tick vol spread คั่นด้วย tab)
เหตุ = แท่ง i แตะ x = high 60 แท่งก่อน + 0.1 x ช่วงแท่งเฉลี่ย (ฝั่งล่างกลับกระจก) · ทุกตัวแปรใช้แท่งถึง i-1
D0 ซ้ำของเดิม: R2 ของ ln(S/L) จากตัวคุม > 0.90 = ปิด (เป็นการทะลุ high/low เดิม)
D1 กลไก: E = ทางเดินรวม 15 นาทีหลังแตะ (bp) ของ 1% แรงสุด ลบค่าที่ตัวคุมทาย (เรียนจาก 80% ล่าง)
   ปิดเมื่อขอบบน 95% ของ E < 1.35 bp หรือขอบล่าง <= 0 หรือเป็นบวกไม่ถึง 7 ใน 9 ปี
D2 เฉพาะที่: E ของนาที 1-15 ลบ E ของนาที 46-60 ขอบล่าง 95% ต้อง > 0 · ไม่ถึง = เป็นความผันผวนที่ตัวคุมจับไม่หมด ปิด
D3 tick เพิ่มอะไร: ทำ D1 ซ้ำด้วย S ที่แทน n ด้วย 1 · ผลไม่ต่าง = น้ำหนัก tick ไม่มีค่า"""
import os, sys, numpy as np
MED, SD, HALF, W = 2., .5, 240., 1440
def load(p):
    t, X = [], []
    for l in open(p):
        f = l.rstrip("\n").split("\t")
        if len(f) < 9 or not f[0][:4].isdigit(): continue
        d = np.datetime64(f[0].replace(".", "-"), "D").astype(int); t.append(d*1440+int(f[1][:2])*60+int(f[1][3:5])); X.append([float(v) for v in f[2:7]])
    return np.array(t), np.array(X).T
def past(x, w):                                   # ผลรวม w แท่งก่อน i ไม่รวม i
    s = np.r_[0., np.cumsum(x)]; o = np.full(len(x), np.nan); o[w:] = s[w:-1]-s[:-w-1]; return o
def pmax(x, w):
    o = np.full(len(x), np.nan); o[w:] = np.lib.stride_tricks.sliding_window_view(x, w).max(1)[:-1]; return o
def side(t, X, sg, unit):
    O, H, L, C, n = X
    if sg < 0: O, H, L, C = -O, -L, -H, -C
    P = np.abs(C); r = np.abs(np.diff(C, prepend=C[0])); a1 = past(H-L, 60)/60; top = pmax(H, 60); bot = -pmax(-L, 240)
    A = np.maximum(a1 if unit == 1 else top+pmax(-L, 60), 1e-6); x = top+.1*a1; out = []; last = -99
    p15, p60, pd = past(r, 15), past(r, 60), past(r, W); n15, n60, nd = past(n, 15), past(n, 60), past(n, W); cs = np.r_[0., np.cumsum(r)]
    for i in np.flatnonzero(H >= x):
        if i < W+60 or i+60 >= len(t) or i-last < 15 or t[i]-t[i-60] > 75 or t[i+60]-t[i] > 75 or p60[i] <= 0 or p15[i] <= 0: continue
        h = np.flatnonzero(H[i-W:i] >= x[i]); u = np.arange(i-W+(h[-1]+1 if len(h) else 0), i)
        if len(u) < 5: continue
        last = i; z = np.maximum((x[i]-C[u])/A[u], 1e-9); g = 2.**(-(t[i]-t[u])/HALF)
        f = np.exp(-.5*(np.log(z/MED)/SD)**2)/(z*SD*np.sqrt(2*np.pi))/A[u]; lam = n60[i]/p60[i]
        S, S1 = (n[u]*g*f).sum()/lam, (g*f).sum()*p60[i]/60
        if S <= 0 or S1 <= 0: continue
        bp = 1e4/P[i]; v = p60[i]/60
        out.append([t[i], np.log(S), np.log(S1), np.log(len(u)), np.log((x[i]-bot[i])/v), (x[i]-C[i-15])/v, (x[i]-C[i-60])/v, np.log((n[u]*g).sum()/nd[i]),
                    np.log(p15[i]*bp), np.log(v*bp), np.log(pd[i]/W*bp), np.log(n15[i]/15), np.log(n60[i]/60), np.log(nd[i]/W),
                    (cs[i+16]-cs[i+1])*bp, (cs[i+16]-cs[i+1]-cs[i+61]+cs[i+46])*bp])
    return np.array(out).reshape(-1, 16)
def design(E):
    Z = E[:, 3:14]; Z = np.clip((Z-Z.mean(0))/np.maximum(Z.std(0), 1e-9), -4, 4); hr = (E[:, 0]//60 % 24).astype(int)
    D = np.eye(24)[hr]; return np.c_[D[:, D.any(0)], Z, Z**2]
def fit(D, y, m): return D@np.linalg.lstsq(D[m], y[m], rcond=None)[0]
def ci(e, day):
    k = np.unique(day, return_inverse=True)[1]; m = e.mean(); s = np.bincount(k, e-m); return m, 1.96*np.sqrt((s**2).sum())/len(e)
def report(Es, unit):
    R = []
    for y, E in Es:
        D = design(E); s = E[:, 1]; r2 = 1-(s-fit(D, s, np.ones(len(s), bool))).var()/s.var(); row = []
        for c in (1, 2):
            m = E[:, c] < np.quantile(E[:, c], .8); h = E[:, c] >= np.quantile(E[:, c], .99)
            row.append([(E[h, 0]//1440, E[h, q]-fit(D, E[:, q], m)[h]) for q in (14, 15)])
        R.append((y, r2, row)); print(f"A{unit} {y} เหตุ {len(E)} แรงสุด {len(row[0][0][1])} | D0 R2 {r2:.3f} | D1 {row[0][0][1].mean():+.2f} D2 {row[0][1][1].mean():+.2f} D3 {row[1][0][1].mean():+.2f} bp", flush=True)
    J = lambda c, q: ci(np.concatenate([r[2][c][q][1] for r in R]), np.concatenate([r[2][c][q][0] for r in R]))
    (a, da), (b, db), (c, dc) = J(0, 0), J(0, 1), J(1, 0); pos = sum(r[2][0][0][1].mean() > 0 for r in R); r2 = np.median([r[1] for r in R])
    v = "ปิด (D0)" if r2 > .9 else "ปิด (D2)" if b-db <= 0 else "ปิด (D1)" if a+da < 1.35 or a-da <= 0 or pos < np.ceil(7/9*len(R)) else "ผ่านด่าน (ยังไม่รู้ทิศ)"
    print(f"รวม A{unit} | R2 กลาง {r2:.3f} | D1 {a:+.2f} ±{da:.2f} บวก {pos}/{len(R)} ปี | D2 {b:+.2f} ±{db:.2f} | D3 {c:+.2f} ±{dc:.2f} | {v}"); return v, a, b
def fake(seed, push):                              # ราคาสุ่ม ความผันผวนเปลี่ยนช้า · push = คูณความผันผวน 15 นาทีหลังแตะ S สูง
    g = np.random.default_rng(seed); N = 60000; lv = np.zeros(N)
    for i in range(1, N): lv[i] = .995*lv[i-1]+.03*g.standard_normal()
    q = .35*np.exp(lv)[:, None]*g.standard_normal((N, 8))/8**.5; n = np.round(40*np.exp(lv+.3*g.standard_normal(N)))+1
    def bars(q):
        p = 1500+np.cumsum(q.ravel()).reshape(N, 8); o = np.r_[1500., p[:-1, -1]]; f = np.c_[o, p]; return np.stack([o, f.max(1), f.min(1), p[:, -1], n])
    t = np.arange(N)+15000*1440; X = bars(q)
    if push:
        for sg in (1, -1):
            E = side(t, X, sg, 1); k = (E[E[:, 1] >= np.quantile(E[:, 1], .99), 0]-t[0]).astype(int)
            for i in k: q[i+1:i+16] *= push
        X = bars(q)
    return t, X
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]:             # หมายเหตุ: push ขยับทางราคาหลังจากนั้น เหตุบางส่วนจึงเลื่อน ผลที่ได้จะเจือจาง
        o = []
        for push in (0, 3.):
            Es = []
            for s in range(9): t, X = fake(s, push); Es.append((s, np.vstack([side(t, X, 1, 1), side(t, X, -1, 1)])))
            o.append(report(Es, 1))
        t, X = fake(99, 0); a = side(t, X, 1, 1); k = 50000; Y = X.copy(); Y[:4, k+20:] += 50; b = side(t, Y, 1, 1); m = lambda e: e[e[:, 0] < t[k]]
        ok = np.allclose(m(a), m(b)) and not o[0][0].startswith("ผ่าน") and o[1][1] > o[0][1]; print("SELFTEST", "PASS" if ok else "FAIL"); sys.exit(not ok)
    B = [(y, *load(os.path.join(sys.argv[1], f"XAUUSD_M1_{y}.csv"))) for y in sys.argv[2:]]
    for unit in (1, 60): report([(y, np.vstack([side(t, X, 1, unit), side(t, X, -1, unit)])) for y, t, X in B], unit)
