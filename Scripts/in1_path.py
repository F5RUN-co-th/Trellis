#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""in1_path — ใบ IN-1 ส่วน ก และ ข: รูปของราคาที่ผ่านมาบอกทิศทองช่วงถัดไปถึงเส้นรอดไหม (XAUUSD M1 2012–2020 · sim)
ก = ทุกลำดับขึ้นลงของ k แท่งล่าสุด (k 1–6) · ข = ผลรวมเชิงเส้นของผลตอบแทน L แท่งล่าสุด (ridge) · เรียนจากปีอื่น วัดบนปีที่ไม่ได้ใช้เรียน
สัญญาณเมื่อแท่งปิด → เข้าราคาเปิดนาทีถัดไป → ออกเมื่อครบเวลา · ทีละไม้ต่อช่อง · เข้าและออกในวัน server เดียวกัน
usage: in1_path.py --selftest | blind <โฟลเดอร์ M1> | test <โฟลเดอร์ M1>
blind = สลับเครื่องหมายผลทั้งวันแบบสุ่มก่อนเรียน จึงเห็นแค่จำนวนไม้ ความแกว่ง เส้น และความไว · test ทำได้เมื่อใบขึ้น FREEZE และมี sha256 ของ code นี้"""
import contextlib, csv, hashlib, io, math, os, sys
for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[_k] = "1"
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
CARD = os.path.join(ROOT, "Plan", "TRELLIS-010_card_IN1_indicators.md")
TFS, HOLDS, KS, L, RIDGE = (5, 15, 60, 240), (60, 120, 300), range(1, 7), 64, 1.0   # ridge = 1 เท่าของขนาดเฉลี่ยของแนวทแยง
TOP, SLACK, B, SEED, ALPHA, Z80 = .10, 5, 2000, 20261226, .05, .841621              # 10% แรงสุดตามชุดเรียน · ราคาต้องมีภายใน 5 นาที


def load(folder):
    t, o, c = [], [], []
    for y in range(2012, 2021):
        n = 0; base = {}
        with open(os.path.join(folder, f"XAUUSD_M1_{y}.csv"), newline="") as h:
            for r in csv.reader(h, delimiter="\t"):
                if not r or not r[0][:4].isdigit(): continue
                assert r[0][:4] == str(y) and 900 < float(r[2]) < 2200, r
                if r[0] not in base: base[r[0]] = int(np.datetime64(r[0].replace(".", "-").replace("/", "-"), "D").astype(int)) * 1440
                t.append(base[r[0]] + int(r[1][:2]) * 60 + int(r[1][3:5])); o.append(float(r[2])); c.append(float(r[5])); n += 1
        assert n > 200000, (y, n)
    t, o, c = np.array(t), np.array(o), np.array(c); assert (np.diff(t) > 0).all(), "เวลาไม่เรียงหรือซ้ำ"; return t, o, c


def bars(t, o, c, m):
    """แท่ง m นาที → (นาทีที่แท่งปิด, open, close)"""
    b = t // m; f = np.flatnonzero(np.r_[True, b[1:] != b[:-1]]); e = np.r_[f[1:], len(t)] - 1; return (b[f] + 1) * m, o[f], c[e]


def fills(t, o, end, hold):
    """→ (นาทีเข้า, นาทีออก, ผลตอบแทน) · nan เมื่อไม่มีราคาใน SLACK นาที หรือข้ามวัน server"""
    i = np.searchsorted(t, end); ok = i < len(t); i = np.minimum(i, len(t) - 1); a = t[i]; ok &= a - end <= SLACK
    j = np.searchsorted(t, a + hold); ok &= j < len(t); j = np.minimum(j, len(t) - 1); z = t[j]; ok &= (z - a - hold <= SLACK) & (z // 1440 == a // 1440)
    return a, z, np.where(ok, o[j] / o[i] - 1, np.nan)


def take(a, z, want):
    """ทีละไม้: ข้ามสัญญาณที่มาก่อนไม้เดิมปิด"""
    out = np.zeros(len(a), bool); free = -1
    for k in np.flatnonzero(want):
        if a[k] >= free: out[k] = True; free = z[k]
    return out


def loyo(yr, fit):
    """เรียนจากปีอื่นแล้วให้คะแนนปีนั้น · fit(train) → (คะแนนทุกแถว, เส้น 10% แรงสุดจากชุดเรียน)"""
    s, h = np.zeros(len(yr)), np.zeros(len(yr))
    for y in np.unique(yr): q = yr == y; v, c = fit(~q); s[q] = v[q]; h[q] = c
    return s, h


def cells(t, o, c, flip=None):
    """→ ชื่อช่อง, (วัน × ช่อง) ผลรวมของทิศ × ผลตอบแทน, จำนวนไม้, ความแกว่ง · flip = เครื่องหมายต่อวันสำหรับแบบไม่เห็นทิศ"""
    days = np.unique(t // 1440); names, D, N, S = [], [], [], []
    for m in TFS:
        end, bo, bc = bars(t, o, c, m); up = (bc > bo).astype(int); lr = np.diff(np.log(bc), prepend=np.nan)
        lag = np.stack([np.roll(lr, k) for k in range(L)], 1); lag[:L] = np.nan; sd = np.sqrt((lag ** 2).mean(1)); X = lag / np.where(sd > 0, sd, np.nan)[:, None]
        for hold in HOLDS:
            a, z, r = fills(t, o, end, hold); di = np.searchsorted(days, a // 1440).clip(0, len(days) - 1); ok = np.isfinite(r) & np.isfinite(X).all(1)
            if flip is not None: r = r * flip[di]
            I = np.flatnonzero(ok); y = r[I]; yr = days[di[I]].astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970; w = y / np.sqrt((y ** 2).mean()); A, Z, dd = a[I], z[I], di[I]

            def add(name, s, h):
                for tag, want in (("ทุกครั้ง", s != 0), ("แรงสุด", (np.abs(s) >= h) & (s != 0))):
                    k = take(A, Z, want); v = np.sign(s[k]) * y[k]; names.append(f"{name} M{m} ถือ {hold} {tag}"); D.append(np.bincount(dd[k], v, len(days))); N.append(int(k.sum())); S.append(float(np.sqrt((y[k] ** 2).mean())) if k.any() else np.nan)
            for K in KS:
                p = sum(np.roll(up, q) << q for q in range(K))[I]

                def fit(tr, p=p, K=K):
                    n = np.bincount(p[tr], minlength=2 ** K); e = np.bincount(p[tr], w[tr], 2 ** K) / np.sqrt(np.maximum(n, 1)); q = np.argsort(-np.abs(e)); cum = np.cumsum(n[q]) / n.sum()
                    return e[p], np.abs(e[q[min(int((cum < TOP).sum()), len(q) - 1)]])
                add(f"ก k={K}", *loyo(yr, fit))
            G = X[I]; full = {u: (G[yr == u].T @ G[yr == u], G[yr == u].T @ w[yr == u]) for u in np.unique(yr)}

            def lin(tr):
                U = np.unique(yr[tr]); M = sum(full[u][0] for u in U); b = np.linalg.solve(M + RIDGE * np.trace(M) / L * np.eye(L), sum(full[u][1] for u in U)); v = G @ b
                return v, np.quantile(np.abs(v[tr]), 1 - TOP)
            add("ข เชิงเส้น", *loyo(yr, lin))
    return names, np.array(D).T, np.array(N), np.array(S)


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


def code_sha(): return hashlib.sha256(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")).hexdigest()


def run(mode, folder):
    if mode == "test":
        card = open(CARD, encoding="utf-8").read(); st = next(q for q in card.splitlines() if q.startswith("**สถานะ:**"))
        if not st.startswith("**สถานะ:** FREEZE") or code_sha() not in card: raise SystemExit("ยังไม่ FREEZE หรือ sha256 ของ code ไม่อยู่ในใบ · ไม่คำนวณทิศ")
    t, o, c = load(folder); rng = np.random.default_rng(SEED); nd = len(np.unique(t // 1440)); flip = rng.integers(0, 2, nd) * 2 - 1 if mode == "blind" else None
    names, D, N, S = cells(t, o, c, flip); g, se, crit, p = judge(D, N, S, rng); need = lines(N, S, (t[-1] - t[0]) / 1440 / 365.25)
    print(f"[SIM-SEARCH 2012–2020] {mode} · code {code_sha()} · วัน {nd} · ช่อง {len(names)} · ค่าวิกฤต {crit:.2f}")
    for i in (range(len(names)) if mode == "blind" else np.argsort(p)):
        a = f"{names[i]} · {N[i]} ไม้ · แกว่ง {S[i] * 1e4:.1f} bp · เส้น {need[i]:.3f} · จับได้ {(crit + Z80) * se[i]:.3f}"
        print(a if mode == "blind" else a + f" · g {g[i]:+.3f} [{g[i] - crit * se[i]:+.3f}, {g[i] + crit * se[i]:+.3f}] p {p[i]:.4f} · " + ("ผ่านชั้น 1" if p[i] <= ALPHA and g[i] >= need[i] else "ปิด" if g[i] + crit * se[i] < need[i] else "ยังบอกไม่ได้"))
    if mode == "blind": print("จับได้ไม่เกินเส้น", int(((crit + Z80) * se <= need).sum()), "จาก", len(names))


def world(rng, days=700, rev=0.):
    """ราคาสังเคราะห์ M1 วันละ 1,380 นาที · rev = แรงกลับทิศของชั่วโมงก่อนหน้า หน่วยความแกว่งต่อชั่วโมง"""
    t, r = [], []
    for d in range(days):
        x = rng.normal(0, 3e-4, 1380); t.append((15340 + d) * 1440 + 60 + np.arange(1380))
        if rev:
            for h in range(60, 1380, 60): x[h:h + 60] -= rev * np.sign(x[h - 60:h].sum()) * 3e-4 / math.sqrt(60)
        r.append(x)
    q = 1500 * np.exp(np.cumsum(np.concatenate(r))); return np.concatenate(t), np.r_[1500., q[:-1]], q


def selftest():
    t, o, c = world(np.random.default_rng(1), 60); end, bo, bc = bars(t, o, c, 60); a, z, r = fills(t, o, end, 60)
    k = 5; i = np.searchsorted(t, end[k]); assert t[i] == end[k] and abs(r[k] - (o[i + 60] / o[i] - 1)) < 1e-12 and bo[k] == o[i - 60] and bc[k] == c[i - 1]
    assert np.isnan(r[end % 1440 == 0]).all(), "เข้าหลังวันจบต้องข้าม"; assert take(np.array([0, 30, 60, 61]), np.array([60, 90, 120, 121]), np.ones(4, bool)).tolist() == [True, False, True, False]
    fa, W = 0, 20
    for w in range(W):
        n, D, N, S = cells(*world(np.random.default_rng(100 + w))); assert len(n) == len(TFS) * len(HOLDS) * (len(KS) + 1) * 2 == D.shape[1]; fa += judge(D, N, S, np.random.default_rng(w))[3].min() <= ALPHA
    print("โลกสุ่ม: พบผิด", fa, "จาก", W); assert fa <= 4
    T = world(np.random.default_rng(7), rev=.35); n, D, N, S = cells(*T); g, se, cr, p = judge(D, N, S, np.random.default_rng(7)); q = n.index("ก k=1 M60 ถือ 60 ทุกครั้ง")
    print(f"โลกมีการกลับทิศ: {n[q]} g {g[q]:.3f} p {p[q]:.4f} · ข เชิงเส้น M60 ถือ 60 g {g[n.index('ข เชิงเส้น M60 ถือ 60 ทุกครั้ง')]:.3f}"); assert p[q] <= ALPHA and g[q] > .2
    n, D, N, S = cells(*T, flip=np.random.default_rng(3).integers(0, 2, 700) * 2 - 1); p = judge(D, N, S, np.random.default_rng(7))[3]; print("โลกเดียวกันหลังสลับเครื่องหมาย p ต่ำสุด", round(p.min(), 3)); assert p.min() > ALPHA
    print("SELFTEST PASS")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); x = sys.argv[1:]
    if x == ["--selftest"]: selftest()
    elif len(x) == 2 and x[0] in ("blind", "test"): run(*x)
    else: raise SystemExit(__doc__)
