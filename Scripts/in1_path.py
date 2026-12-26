#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""in1_path — ใบ IN-1 ส่วน ก ข ค: รูปของราคาที่ผ่านมาบอกทิศทองช่วงถัดไปถึงเส้นรอดไหม (XAUUSD M1 2012–2020 · sim)
ก = ทุกลำดับขึ้นลงของ k แท่งล่าสุด (k 1–6) · ข = ผลรวมเชิงเส้นของผลตอบแทน L แท่งล่าสุด (ridge) · เรียนจากปีก่อนหน้าทั้งหมดเท่านั้น วัดบนปีถัดไป (ปีแรกใช้เรียนอย่างเดียว)
ค = อินดิเคเตอร์และรูปแท่งตามตำราจาก in1_ind.py ไม่มีการเรียน · ตัดสินรวมกันทุกช่อง · ช่องที่ได้ไม้น้อยกว่า 25 ต่อปีตัดออกก่อนเห็นทิศ
สัญญาณเมื่อแท่งปิด → เข้าราคาเปิดนาทีถัดไป → ออกเมื่อครบเวลา · ทีละไม้ต่อช่อง · เข้าและออกในวัน server เดียวกัน
usage: in1_path.py --selftest | blind <โฟลเดอร์ M1> | test <โฟลเดอร์ M1> <โฟลเดอร์ผลใหม่> | thin <โฟลเดอร์แท่งบาง> <pick.json> <โฟลเดอร์ผลใหม่>
blind = สลับเครื่องหมายผลทั้งวันแบบสุ่มก่อนเรียน จึงเห็นแค่จำนวนไม้ ความแกว่ง เส้น และความไว · test ทำได้เมื่อใบขึ้น FREEZE และมี sha256 ของ code (สามไฟล์รวมกัน)
ชั้น 2: ช่องที่ผ่านและขอบล่างห่างเหนือเส้นมากที่สุดหนึ่งช่อง เขียน trades.csv และ opps.csv ผ่าน in1_system.py แล้วตัดสินด้วย goal_measure.py · จดช่องที่เลือกใน pick.json
thin = กติกาและช่องเดิมบนแท่งที่ thin_bars.py ตัดแล้ว ไม่เลือกใหม่ · ใช้เมื่อชั้น 2 ผ่านครบสามข้อเท่านั้น → step5_sim.py"""
import contextlib, csv, hashlib, io, json, math, os, sys
for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[_k] = "1"
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
CARD = os.path.join(ROOT, "Plan", "TRELLIS-010_card_IN1_indicators.md")
TFS, HOLDS, KS, L, RIDGE = (5, 15, 60, 240), (60, 120, 300), range(1, 7), 64, 1.0   # ridge = 1 เท่าของขนาดเฉลี่ยของแนวทแยง
TOP, SLACK, B, SEED, ALPHA, Z80, MINY = .10, 5, 2000, 20261226, .05, .841621, 25              # 10% แรงสุดตามชุดเรียน · ราคาต้องมีภายใน 5 นาที


def load(folder, least=200000):
    """→ นาที, (open, high, low, close, จำนวน tick) · least = จำนวนแท่งต่ำสุดต่อปี"""
    t, P = [], []
    for y in range(2012, 2021):
        n = 0; base = {}
        with open(os.path.join(folder, f"XAUUSD_M1_{y}.csv"), newline="") as h:
            for r in csv.reader(h, delimiter="\t"):
                if not r or not r[0][:4].isdigit(): continue
                assert r[0][:4] == str(y) and 900 < float(r[2]) < 2200, r
                if r[0] not in base: base[r[0]] = int(np.datetime64(r[0].replace(".", "-").replace("/", "-"), "D").astype(int)) * 1440
                t.append(base[r[0]] + int(r[1][:2]) * 60 + int(r[1][3:5])); P.append((float(r[2]), float(r[3]), float(r[4]), float(r[5]), float(r[6]))); n += 1
        assert n > least, (y, n)
    t, P = np.array(t), np.array(P).T; assert (np.diff(t) > 0).all(), "เวลาไม่เรียงหรือซ้ำ"; assert (P[1] >= P[[0, 3]].max(0)).all() and (P[2] <= P[[0, 3]].min(0)).all() and (P[4] > 0).all(), "high/low/tick ผิด"; return t, P


def bars(t, P, m):
    """แท่ง m นาที → (นาทีที่แท่งปิด, open, high, low, close, tick)"""
    b = t // m; f = np.flatnonzero(np.r_[True, b[1:] != b[:-1]]); e = np.r_[f[1:], len(t)] - 1; return (b[f] + 1) * m, P[0][f], np.maximum.reduceat(P[1], f), np.minimum.reduceat(P[2], f), P[3][e], np.add.reduceat(P[4], f)


def fills(t, o, end, hold):
    """→ (นาทีเข้า, นาทีออก, ผลตอบแทน) · nan เมื่อไม่มีราคาใน SLACK นาที หรือข้ามวัน server"""
    i = np.searchsorted(t, end); ok = i < len(t); i = np.minimum(i, len(t) - 1); a = t[i]; ok &= a - end <= SLACK
    j = np.searchsorted(t, a + hold); ok &= j < len(t); j = np.minimum(j, len(t) - 1); z = t[j]; ok &= (z - a - hold <= SLACK) & (z // 1440 == a // 1440)
    return a, z, np.where(ok, o[j] / o[i] - 1, np.nan)


def take(a, z, want):
    """ทีละไม้: ข้ามสัญญาณที่มาก่อนไม้เดิมปิด"""
    out = np.zeros(len(a), bool); i = np.flatnonzero(want); nxt = np.searchsorted(a[i], z[i]).tolist(); k = 0; hit = []   # a เรียงแล้ว · ข้ามไปสัญญาณแรกหลังไม้ปิด
    while k < len(i): hit.append(k); k = nxt[k]
    out[i[hit]] = True; return out


def forward(yr, fit):
    """เรียนจากปีก่อนหน้าทั้งหมดแล้วให้คะแนนปีนั้น · fit(train) → (คะแนนทุกแถว, เส้น 10% แรงสุดจากชุดเรียน)
    ห้ามเรียนจากปีหลัง: ปี A สอน B และ B สอน A ทำให้ผลสองปีขึ้นต่อกัน พบผิด 24% บนราคาสุ่ม (26 ธ.ค. 2026)"""
    s, h = np.zeros(len(yr)), np.zeros(len(yr))
    for y in np.unique(yr)[1:]: q = yr == y; v, c = fit(yr < y); s[q] = v[q]; h[q] = c
    return s, h


def cells(t, P, flip=None, ind=True, got=None):
    """→ ชื่อช่อง, (วัน × ช่อง) ผลรวมของทิศ × ผลตอบแทน, จำนวนไม้, ความแกว่ง · flip = เครื่องหมายต่อวันสำหรับแบบไม่เห็นทิศ"""
    days = np.unique(t // 1440); names, D, N, S = [], [], [], []; o = P[0]
    if ind: from in1_ind import signals
    for m in TFS:
        end, bo, bh, bl, bc, bv = bars(t, P, m); sig = signals(bo, bh, bl, bc, bv, end) if ind else {}; up = (bc > bo).astype(int); lr = np.diff(np.log(bc), prepend=np.nan)
        lag = np.stack([np.roll(lr, k) for k in range(L)], 1); lag[:L] = np.nan; sd = np.sqrt((lag ** 2).mean(1)); X = lag / np.where(sd > 0, sd, np.nan)[:, None]
        for hold in HOLDS:
            a, z, r = fills(t, o, end, hold); di = np.searchsorted(days, a // 1440).clip(0, len(days) - 1); ok = np.isfinite(r) & np.isfinite(X).all(1)
            if flip is not None: r = r * flip[di]
            I = np.flatnonzero(ok); y = r[I]; yr = days[di[I]].astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970; w = y / np.sqrt((y ** 2).mean()); A, Z, dd = a[I], z[I], di[I]

            def one(name, s, want):
                k = take(A, Z, want); v = np.sign(s[k]) * y[k]; names.append(name)
                if got is not None and name in got: got[name] = (A[want], Z[want], np.sign(s[want]).astype(int))   # ทุกสัญญาณ ให้ชั้น 2 เลือกไม้ตามเวลาออกจริง
                D.append(np.bincount(dd[k], v, len(days))); N.append(int(k.sum())); S.append(float(np.sqrt((y[k] ** 2).mean())) if k.any() else np.nan)

            def add(name, s, h):
                one(f"{name} M{m} ถือ {hold} ทุกครั้ง", s, s != 0); one(f"{name} M{m} ถือ {hold} แรงสุด", s, (np.abs(s) >= h) & (s != 0))
            for n, x in sig.items(): one(f"ค {n} M{m} ถือ {hold}", x[I].astype(float), x[I] != 0)
            for K in KS:
                p = sum(np.roll(up, q) << q for q in range(K))[I]

                def fit(tr, p=p, K=K):
                    n = np.bincount(p[tr], minlength=2 ** K); e = np.bincount(p[tr], w[tr], 2 ** K) / np.sqrt(np.maximum(n, 1)); q = np.argsort(-np.abs(e)); cum = np.cumsum(n[q]) / n.sum()
                    return e[p], np.abs(e[q[min(int((cum < TOP).sum()), len(q) - 1)]])
                add(f"ก k={K}", *forward(yr, fit))
            G = X[I]; full = {u: (G[yr == u].T @ G[yr == u], G[yr == u].T @ w[yr == u]) for u in np.unique(yr)}

            def lin(tr):
                U = np.unique(yr[tr]); M = sum(full[u][0] for u in U); b = np.linalg.solve(M + RIDGE * np.trace(M) / L * np.eye(L), sum(full[u][1] for u in U)); v = G @ b
                return v, np.quantile(np.abs(v[tr]), 1 - TOP)
            add("ข เชิงเส้น", *forward(yr, lin))
    N = np.array(N); need = MINY * (t[-1] - t[0]) / 1440 / 365.25; k = np.flatnonzero(N >= need); return [names[i] for i in k], np.array([D[i] for i in k]).T, N[k], np.array(S)[k]   # จำนวนไม้ของ ค ไม่ขึ้นกับทิศของผล · ก และ ข ขึ้นกับชุดเรียนเท่านั้น


def null(D, rng, n=B):
    """max |t| เมื่อสลับเครื่องหมายทั้งวันพร้อมกันทุกช่อง"""
    U = D / np.sqrt((D ** 2).sum(0)); return np.concatenate([np.abs((rng.integers(0, 2, (min(250, n - i), len(D))) * 2. - 1) @ U).max(1) for i in range(0, n, 250)])


def judge(D, N, S, rng):
    M = null(D, rng); r = np.sqrt((D ** 2).sum(0)); t = D.sum(0) / r
    return D.sum(0) / N / S, r / N / S, np.quantile(M, 1 - ALPHA), (1 + (M[:, None] >= np.abs(t)).sum(0)) / (len(M) + 1)


def lines(N, S, years):
    """เส้นรอดของช่อง = need_n และกำไรต่อปี (เกณฑ์เดียวกับ r8_lines) · หน่วย g"""
    d = os.path.join(ROOT, "Research", "need_accuracy"); sys.path.insert(0, d); cwd = os.getcwd(); os.chdir(d)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            from paper_bcp import need_n
            from r7_lines import COST, PRICE, YEAR
    finally: os.chdir(cwd)
    return np.array([max(need_n(a, b * 5, COST), YEAR / (b * a)) for a, b in zip(S * PRICE, N / years)])


def code_sha(): return hashlib.sha256(b"".join(open(os.path.join(HERE, f), "rb").read().replace(b"\r\n", b"\n") for f in ("in1_path.py", "in1_ind.py", "in1_system.py"))).hexdigest()


def run(mode, folder, out=None):
    if mode == "test":
        if os.path.exists(out): raise SystemExit("มีโฟลเดอร์ผลแล้ว ใบนี้เปิดผลได้ครั้งเดียว")
        card = open(CARD, encoding="utf-8").read(); st = next(q for q in card.splitlines() if q.startswith("**สถานะ:**"))
        if not st.startswith("**สถานะ:** FREEZE") or code_sha() not in card: raise SystemExit("ยังไม่ FREEZE หรือ sha256 ของ code ไม่อยู่ในใบ · ไม่คำนวณทิศ")
    t, P = load(folder); rng = np.random.default_rng(SEED); nd = len(np.unique(t // 1440)); flip = rng.integers(0, 2, nd) * 2 - 1 if mode == "blind" else None
    names, D, N, S = cells(t, P, flip); g, se, crit, p = judge(D, N, S, rng); need = lines(N, S, (t[-1] - t[0]) / 1440 / 365.25 - np.array([n[0] != "ค" for n in names]))   # ก และ ข ไม่มีไม้ในปีแรก
    V = [verdict(n, *x) for n, *x in zip(names, g, crit * se, need, p)]
    print(f"[SIM-SEARCH 2012–2020] {mode} · code {code_sha()} · วัน {nd} · ช่อง {len(names)} · ค่าวิกฤต {crit:.2f}")
    for i in (range(len(names)) if mode == "blind" else np.argsort(p)):
        a = f"{names[i]} · {N[i]} ไม้ · แกว่ง {S[i] * 1e4:.1f} bp · เส้น {need[i]:.3f} · จับได้ {(crit + Z80) * se[i]:.3f}"
        print(a if mode == "blind" else a + f" · g {g[i]:+.3f} [{g[i] - crit * se[i]:+.3f}, {g[i] + crit * se[i]:+.3f}] p {p[i]:.4f} · {V[i][0]}")
    if mode == "test": layer2(t, P, names, V, np.abs(g) - crit * se - need, out, crit * se * S)
    if mode == "blind": print("จับได้ไม่เกินเส้น", int(((crit + Z80) * se <= need).sum()), "จาก", len(names))


def verdict(name, g, half, need, p):
    """→ (คำตัดสิน, ฝั่ง) · ค ไม่มีการเรียน จึงดูทั้งตามตำราและสวนตำรา · ก และ ข เรียนฝั่งมาแล้ว จึงดูฝั่งบวกเท่านั้น"""
    s = -1 if name[0] == "ค" and g < 0 else 1; sig = " · มีสัญญาณ" + ("แบบสวนตำรา" if s < 0 else "") if p <= ALPHA and g * s > 0 else ""
    return ("ผ่านชั้น 1" if sig and g * s >= need else "ปิด" if g * s + half < need else "ยังบอกไม่ได้") + sig, s


def system(t, P, n, side, out):
    """ช่อง n ฝั่ง side → ไม้จริงพร้อม stop และโอกาส เขียนลง out · คืน (ไม้, ปีแรก, ปีหลังสุด+1, จำนวนโอกาส)"""
    import in1_system as Y; from r7_lines import PRICE; got = {n: None}; cells(t, P, got=got); a, z, s = got[n]; hold = int(n.split("ถือ ")[1].split()[0])
    y = (t[[0, -1]] // 1440).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970; y0, y1 = int(y[0]) + (n[0] != "ค"), int(y[1]) + 1; tr = Y.trades(t, P, a, z, s * side, hold, Y.K, PRICE, Y.spread(), Y.slip()); op = Y.chances(t, P, tr, hold, int(np.datetime64(f"{y0}-01-01", "D").astype(int)) * 1440)
    Y.write(out, tr, op); print(f"{n} · ฝั่ง {'ตามกติกา' if side > 0 else 'สวนกติกา'} · {len(tr)} ไม้ · โอกาส {len(op)} · ช่วง {y0}–{y1 - 1}", flush=True); return tr, y0, y1, len(op)


def layer2(t, P, names, V, room, out, half):
    """ช่องที่ผ่านและขอบใกล้ศูนย์ห่างเหนือเส้นมากที่สุดหนึ่งช่อง → ไม้จริงพร้อม stop → goal_measure.py · half = ครึ่งช่วงพร้อมกันของกำไรเฉลี่ย (สัดส่วนราคา) → กำไรที่ step5_sim ต้องหักอย่างน้อยต่อไม้"""
    ok = np.array([v[0].startswith("ผ่าน") for v in V])
    if not ok.any(): os.makedirs(out); print("ชั้น 2: ไม่มีช่องผ่านชั้น 1"); return None
    import subprocess; from r7_lines import PRICE; i = int(np.argmax(np.where(ok, room, -np.inf))); n, side = names[i], V[i][1]; tr, y0, y1, _ = system(t, P, n, side, out)
    f = lambda x: os.path.join(out, x); json.dump(dict(cell=n, side=side, cut=round(float(half[i]) * PRICE, 4), passed=int(ok.sum()), code=code_sha()), open(f("pick.json"), "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "goal_measure.py"), f("trades.csv"), f"{y0}-01-01", f"{y1}-01-01", str(PRICE), f("opps.csv")], capture_output=True, text=True, encoding="utf-8")
    open(f("report.txt"), "w", encoding="utf-8").write(r.stdout + r.stderr); print(r.stdout + r.stderr); assert r.returncode == 0, "goal_measure หยุด"; return n, side, tr


def thin(folder, pick, out, data=None):
    k = json.load(open(pick, encoding="utf-8"))
    if k["code"] != code_sha(): raise SystemExit("STOP pick.json มาจาก code อื่น")
    if "รวม: ผ่าน" not in open(os.path.join(os.path.dirname(os.path.abspath(pick)), "report.txt"), encoding="utf-8").read(): raise SystemExit("STOP ชั้น 2 ยังไม่ผ่านครบสามข้อ")
    return system(*(data or load(folder, 50000)), k["cell"], k["side"], out)


def world(rng, days=1100, rev=0.):
    """ราคาสังเคราะห์ M1 วันละ 1,380 นาที · rev = แรงกลับทิศของชั่วโมงก่อนหน้า หน่วยความแกว่งต่อชั่วโมง"""
    t, r = [], []
    for d in range(days):
        x = rng.normal(0, 3e-4, 1380); t.append((15340 + d) * 1440 + 60 + np.arange(1380))
        if rev:
            for h in range(60, 1380, 60): x[h:h + 60] -= rev * np.sign(x[h - 60:h].sum()) * 3e-4 / math.sqrt(60)
        r.append(x)
    q = 1500 * np.exp(np.cumsum(np.concatenate(r))); o = np.r_[1500., q[:-1]]; return np.concatenate(t), np.stack([o, np.maximum(o, q), np.minimum(o, q), q, rng.integers(5, 200, len(q)).astype(float)])


def selftest():
    t, P = world(np.random.default_rng(1), 60); o, c = P[0], P[3]; end, bo, bh, bl, bc, bv = bars(t, P, 60); a, z, r = fills(t, o, end, 60)
    k = 5; i = np.searchsorted(t, end[k]); assert t[i] == end[k] and abs(r[k] - (o[i + 60] / o[i] - 1)) < 1e-12 and bo[k] == o[i - 60] and bc[k] == c[i - 1] and bh[k] == P[1][i - 60:i].max() and bl[k] == P[2][i - 60:i].min() and bv[k] == P[4][i - 60:i].sum()
    assert np.isnan(r[end % 1440 == 0]).all(), "เข้าหลังวันจบต้องข้าม"; assert take(np.array([0, 30, 60, 61]), np.array([60, 90, 120, 121]), np.ones(4, bool)).tolist() == [True, False, True, False]
    fa, W = 0, 20
    for w in range(W):
        n, D, N, S = cells(*world(np.random.default_rng(100 + w)), ind=False); fa += judge(D, N, S, np.random.default_rng(w))[3].min() <= ALPHA
    print("โลกสุ่ม: พบผิด", fa, "จาก", W); assert fa <= 3   # อัตราจริงวัดแยกด้วยหลายร้อยโลก
    T = world(np.random.default_rng(7), rev=.35); n, D, N, S = cells(*T); print("ช่องรวมส่วน ค", len(n)); g, se, cr, p = judge(D, N, S, np.random.default_rng(7)); q = n.index("ก k=1 M60 ถือ 60 ทุกครั้ง")
    print(f"โลกมีการกลับทิศ: {n[q]} g {g[q]:.3f} p {p[q]:.4f} · ข เชิงเส้น M60 ถือ 60 g {g[n.index('ข เชิงเส้น M60 ถือ 60 ทุกครั้ง')]:.3f}"); assert p[q] <= ALPHA and g[q] > .2
    import tempfile; need = lines(N, S, 3.); room = np.abs(g) - cr * se; own = lambda q: [("ผ่าน" if i == q else "", -1 if n[i][0] == "ค" and g[i] < 0 else 1) for i in range(len(n))]
    bad = [i for i in range(len(n)) if n[i][0] == "ค" and " M60 ถือ 60" in n[i] and p[i] <= ALPHA and g[i] < 0]; k = min(bad, key=lambda i: g[i]); x = verdict(n[k], g[k], cr * se[k], abs(g[k]) - .01, p[k]); print("กติกาที่สวนแล้วได้ผลในโลกนี้:", n[k], round(float(g[k]), 3), x)
    assert x == ("ผ่านชั้น 1 · มีสัญญาณแบบสวนตำรา", -1) and verdict("ก x", g[k], cr * se[k], .01, p[k])[0] == "ปิด" and verdict(n[k], -.1, .05, .2, .001)[0].startswith("ปิด") and verdict(n[k], -.1, .15, .2, .5)[0] == "ยังบอกไม่ได้"
    for i in (q, k):   # เดินครบทางถึงคำตัดสินของ goal_measure ทั้งช่อง ก และช่อง ค ฝั่งสวน
        f = os.path.join(tempfile.mkdtemp(), "o"); w, side, tr = layer2(*T, n, own(i), room, f, cr * se * S); assert w == n[i] and side == own(i)[i][1] and len(tr) > 100 and sum(r[3] + r[5] for r in tr) > 0 and all(u[1] <= v[0] for u, v in zip(tr, tr[1:])), "กำไรก่อนต้นทุนต้องบวก และไม้ไม่ซ้อนกัน"
        k = os.path.join(f, "pick.json"); w = json.load(open(k, encoding="utf-8")); assert (w["cell"], w["side"]) == (n[i], side) and w["cut"] > 0
        keep = np.random.default_rng(5).random(len(T[0])) < .7; u, *_ = thin(None, k, f + "t", (T[0][keep], T[1][:, keep])); assert .3 * len(tr) < len(u) <= 1.1 * len(tr) and thin(None, k, f + "s", T)[0] == tr, "แท่งเต็มต้องได้ไม้เดิม"
        json.dump(dict(w, code="x"), open(k, "w", encoding="utf-8"))
        try: thin(None, k, f + "x", T); raise AssertionError("code อื่นต้องหยุด")
        except SystemExit: pass
    n, D, N, S = cells(*T, flip=np.random.default_rng(3).integers(0, 2, 1100) * 2 - 1); p = judge(D, N, S, np.random.default_rng(7))[3]; print("โลกเดียวกันหลังสลับเครื่องหมาย p ต่ำสุด", round(p.min(), 3)); assert p.min() > ALPHA
    print("SELFTEST PASS")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); x = sys.argv[1:]
    if x == ["--selftest"]: selftest()
    elif (len(x), x[:1]) in ((2, ["blind"]), (3, ["test"])): run(*x)
    elif (len(x), x[:1]) == (4, ["thin"]): thin(*x[1:])
    else: raise SystemExit(__doc__)
