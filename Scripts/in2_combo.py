#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""in2_combo — ใบ IN-2: ผสมอินดิเคเตอร์ทุกตัวข้ามกรอบเวลากับสภาพตลาด บอกทิศทองถึงเส้นรอดไหม (XAUUSD M1 2012–2020 · sim)
ตัดสินใจทุกแท่ง M15 ปิด · ตัวแปร = สถานะและเหตุการณ์ของ in1_ind.py บน M5 M15 H1 H4 จากแท่งที่ปิดแล้ว + สภาพตลาด (ชั่วโมง ความผันผวน ADX)
แบบ: ต้นไม้ (LightGBM ค่าคงที่ชุดเดียว) และเส้นตรง (ridge) · เรียนจากปีก่อนหน้าเท่านั้น วัดปีถัดไป · ถือ 15 60 300 นาที · เข้าเฉพาะ 5% และ 1% ที่คะแนนแรงสุดเทียบ 60 วันก่อน = 12 ช่อง
usage: in2_combo.py --selftest | blind <M1> | fa <M1> <จำนวนโลก> <seed> | power <M1> <จำนวนโลก> <seed> <ขนาด> | test <M1> <โฟลเดอร์ผลใหม่> | layer2 <M1> <โฟลเดอร์ผลของ test>
คำสั่งอื่นหยุดทันที · layer2 = รันชั้น 2 ต่อจาก layer1.npz ที่ test บันทึกก่อนพิมพ์ผล ไม่เรียนใหม่ ช่องไม่เปลี่ยน ทำได้เมื่อยังไม่มีรายงานชั้น 2
blind fa power = สุ่มเครื่องหมายผลทั้งวันก่อนเรียน จึงไม่เห็นทิศจริง · power ฝังผลที่ขึ้นกับสภาพตลาดบนตัวแปรจริง · test ทำได้เมื่อใบขึ้น FREEZE และมี sha256 ของ code"""
import contextlib, csv, hashlib, io, json, os, shutil, subprocess, sys, tempfile, time
import in1_path as Q
import numpy as np
CARD = os.path.join(Q.ROOT, "Plan", "TRELLIS-010_card_IN2_combo.md"); FILES = ("in2_combo.py", "in1_path.py", "in1_ind.py", "in1_system.py")
HOLDS, TOPS, BACK, RIDGE, SEED = (15, 60, 300), (.05, .01), 60, .05, 20261227
LGB = dict(objective="regression", learning_rate=.03, num_leaves=15, min_data_in_leaf=1000, feature_fraction=.2, bagging_fraction=.5, bagging_freq=1, lambda_l2=10., max_bin=63, seed=1, deterministic=True, force_row_wise=True, num_threads=int(os.environ.get("IN2_THREADS", "1")), verbose=-1)
ROUNDS = 200
_d, _cwd = os.path.join(Q.ROOT, "Research", "need_accuracy"), os.getcwd(); sys.path.insert(0, _d); os.chdir(_d)   # สองไฟล์นี้พิมพ์ผลและอ่านไฟล์ในโฟลเดอร์ตัวเอง · โหลดครั้งเดียวตอนเปิด ทุกคำสั่งจึงใช้ได้เหมือนกัน
try:
    with contextlib.redirect_stdout(io.StringIO()):
        from paper_bcp import need_n
        from r7_lines import COST, PRICE, YEAR
finally: os.chdir(_cwd)
code_sha = lambda: hashlib.sha256(b"".join(open(os.path.join(Q.HERE, f), "rb").read().replace(b"\r\n", b"\n") for f in FILES)).hexdigest()


def mid(folder, t, P, years=range(2012, 2021)):
    """ราคา bid ในไฟล์ → ราคากลาง = bid + ครึ่ง spread ของนาทีนั้น (ช่อง 9 = spread เฉลี่ยของนาที หน่วย $0.01 · Gloo ticks_to_m1.py) · กัน spread ที่กว้างชั่วคราวปลอมเป็นการเคลื่อนของราคา"""
    h = []
    for y in years:
        with open(os.path.join(folder, f"XAUUSD_M1_{y}.csv"), newline="") as f: h += [float(r[8]) for r in csv.reader(f, delimiter="\t") if r and r[0][:4].isdigit()]
    h = np.array(h) * .005; assert len(h) == len(t) and (h >= 0).all() and (h > 0).mean() > .99, (len(h), len(t)); return np.vstack([P[:4] + h, P[4:]])


def live(N, S, years):
    """เส้นรอดอย่างเดียวของทุน $100 → (เส้นรอด, เส้นกำไรต่อปี) หน่วย g · แยกกันเพื่อไม่เรียกช่องที่รอดว่าปิดเพราะกำไรต่อปี"""
    s, n = S * PRICE, N / years; return np.array([need_n(a, b * 5, COST) for a, b in zip(s, n)]), YEAR / (n * s)


def rv(P, n):
    """ความผันผวนต่อนาทีของ n แท่ง M1 ล่าสุด ไม่รวมแถวนั้น"""
    r = np.r_[0., np.diff(np.log(P[3]))]; s = np.cumsum(np.r_[0., r * r]); i = np.arange(len(r)); v = np.full(len(r), np.nan); k = i > n; v[k] = np.sqrt((s[i[k]] - s[i[k] - n]) / n); return v


def feats(t, P):
    """→ นาทีตัดสินใจ, ตัวแปร (แถว × ตัว), ชื่อ, ความผันผวน 24 ชม. ณ เวลานั้น"""
    from in1_ind import signals, ta
    dec = Q.bars(t, P, 15)[0]; X, names = [], []
    for m in Q.TFS:
        end, o, h, l, c, v = Q.bars(t, P, m); i = np.searchsorted(end, dec, "right") - 1; ok = i >= 0; i = np.maximum(i, 0)
        for n, x in signals(o, h, l, c, v, end).items():
            if not n.endswith("พลิก"): X.append(np.where(ok, x[i], 0).astype(np.float32)); names.append(f"{n} M{m}")
        if m > 5: X.append(np.where(ok, np.nan_to_num(ta.ADX(h, l, c, 14))[i], 0).astype(np.float32)); names.append(f"ADX M{m}")
    k = np.minimum(np.searchsorted(t, dec), len(t) - 1); d = rv(P, 1440)[k]                           # แถวแรกที่เวลา ≥ dec ใช้เฉพาะแท่งก่อนหน้า
    for n, x in (("ชั่วโมง", dec // 60 % 24), ("ผันผวน 24ชม./20วัน", d / rv(P, 27600)[k]), ("ผันผวน 1ชม./24ชม.", rv(P, 60)[k] / d)): X.append(np.asarray(x, np.float32)); names.append(n)
    return dec, np.stack(X, 1), names, d


KEEP = {}                                                                                           # ใช้ใน fa และ power: ส่วนที่ไม่ขึ้นกับผล (การแบ่งช่วงตัวแปร และ AᵀA) คิดครั้งเดียวต่อเวลาถือและปี


def tree(X, y, tr, te, key=None):
    import lightgbm as lgb; d = KEEP.get(("t", key)) if key else None
    if d is None: d = lgb.Dataset(X[tr], y[tr], params=dict(max_bin=63, verbose=-1))
    else: d.set_label(y[tr])
    b = lgb.train(LGB, d, ROUNDS)
    if key: KEEP["t", key] = d
    return b.predict(X[te], num_threads=LGB["num_threads"])


def line(X, y, tr, te, key=None):
    m, s = X[tr].mean(0), X[tr].std(0) + 1e-6; A = (X[tr] - m) / s; M = KEEP.get(("l", key)) if key else None
    if M is None: M = (A.T @ A).astype(float)
    if key: KEEP["l", key] = M
    b = np.linalg.solve(M + RIDGE * len(A) * np.eye(len(M)), (A.T @ y[tr]).astype(float)); return ((X[te] - m) / s) @ b


def strong(s, d, first, top):
    """แถวที่ |คะแนน| ถึงระดับ top แรงสุดของ BACK วันก่อน · s เรียงตามวัน d · เริ่มนับที่วัน first"""
    w = np.zeros(len(s), bool); a = np.abs(s); u, f = np.unique(d, return_index=True); f = np.r_[f, len(d)]
    for k in range(len(u)):
        if u[k] >= first and k >= 20: i, j = f[max(0, k - BACK)], f[k]; w[f[k]:f[k + 1]] = a[f[k]:f[k + 1]] >= np.quantile(a[i:j], 1 - top)
    return w & (s != 0)


def cells(t, P, F, flip=None, plant=None, got=None, keep=False):
    """→ ชื่อช่อง, (วัน × ช่อง), จำนวนไม้, ความแกว่ง · plant = (ฝั่งต่อแถว, ขนาดเป็นเท่าของความแกว่ง) ฝังลงในผลที่สุ่มเครื่องหมายแล้ว"""
    dec, X, _, vol = F; days = np.unique(t // 1440); names, D, N, S = [], [], [], []
    for hold in HOLDS:
        a, z, r = Q.fills(t, P[0], dec, hold); u = vol * hold ** .5; I = np.flatnonzero(np.isfinite(r) & np.isfinite(X).all(1) & (u > 0)); A, Z, x, y, u = a[I], z[I], X[I], r[I], u[I]
        dd = np.searchsorted(days, A // 1440); yr = days[dd].astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
        if flip is not None: y = y * flip[dd]
        if plant is not None: y = y + plant[1] * u * plant[0][I]
        w = np.clip(y / u, -5, 5).astype(np.float32)
        for nm, fit in (("ต้นไม้", tree), ("เส้นตรง", line)):
            s = np.zeros(len(y)); W = {q: np.zeros(len(y), bool) for q in TOPS}
            for Y in np.unique(yr)[1:]:
                first = dd[yr == Y][0]; te = np.flatnonzero((yr == Y) | ((yr < Y) & (dd >= first - BACK))); v = fit(x, w, np.flatnonzero(yr < Y), te, (hold, int(Y)) if keep else None); q = yr[te] == Y; s[te[q]] = v[q]
                for p in TOPS: W[p][te] |= strong(v, dd[te], first, p)
            for p in TOPS:
                n = f"{nm} ถือ {hold} แรงสุด {p:.0%}"; k = Q.take(A, Z, W[p]); g = np.sign(s[k]) * y[k]
                if got is not None: got[n] = dict(sig=(A[W[p]], Z[W[p]], np.sign(s[W[p]]).astype(int), hold), a=A[k], z=Z[k], s=np.sign(s[k]), g=g, yr=yr[k])
                names.append(n); D.append(np.bincount(dd[k], g, len(days))); N.append(int(k.sum())); S.append(float(np.sqrt((y[k] ** 2).mean())) if k.any() else np.nan)
    return names, np.array(D).T, np.array(N), np.array(S)


def report(t, P, F, rng, show=True, save=None, **k):
    names, D, N, S = cells(t, P, F, **k); assert (N > 0).all(), N; g, se, crit, p = Q.judge(D, N, S, rng); yrs = (t[-1] - t[0]) / 1440 / 365.25 - 1; need, year = live(N, S, yrs); V = [Q.verdict(*x) for x in zip(names, g, crit * se, need, p)]
    if save: save((names, g, se, crit, p, need, V, S))                                                # บันทึกก่อนพิมพ์ ล้มหลังจากนี้ยังรันชั้น 2 ต่อได้
    for i, n in enumerate(names) if show else (): print(f"{n} · {N[i]} ไม้ · แกว่ง {S[i] * 1e4:.1f} bp · เส้นรอด {need[i]:.3f} เส้นกำไรต่อปี {year[i]:.3f} · จับได้ {(crit + Q.Z80) * se[i]:.3f}" + (f" · g {g[i]:+.3f} [{g[i] - crit * se[i]:+.3f}, {g[i] + crit * se[i]:+.3f}] p {p[i]:.4f} · รอด: {V[i][0]} · กำไรต่อปี: {'ถึง' if g[i] >= year[i] else 'ยังบอกไม่ได้' if g[i] + crit * se[i] >= year[i] else 'ไม่ถึง'}" if show == "ทิศ" else ""), flush=True)
    return names, g, se, crit, p, need, V, S


def planted(F):
    """ฝั่งที่ฝัง: ตาม SMA20 ของ H1 ใน 10% ที่ความผันผวน 1 ชม. สูงสุด · กลับฝั่งและเบาลง 9 เท่าในอีก 90% → ค่าเฉลี่ยของ SMA20 เดี่ยวหักล้างกันพอดี"""
    X, n = F[1], F[2]; b, v = (X[:, n.index(q)] for q in ("T01 SMA20 สถานะ M60", "ผันผวน 1ชม./24ชม.")); return np.where(v >= np.nanquantile(v, .9), b, -b / 9)


def extra(t, P, got, skip=1.):
    """รายงานอย่างเดียว ไม่ใช้เลือก: รายปี เข้าช้า 1 และ 2 นาที (ออกเวลาเดิม) ต้นทุนแยก และทุนที่โอกาสล้างใน 5 ปีไม่เกิน 2% ที่ค่ากลาง"""
    import math; from statistics import NormalDist; import in1_system as Y; cdf, sp, yrs = NormalDist().cdf, Y.spread(), (t[-1] - t[0]) / 1440 / 365.25 - skip                            # skip = ปีแรกที่ยังไม่เทรด
    ruin = lambda m, s, n, C: cdf((-C - m * n) / (s * n ** .5)) + math.exp(max(-700., -2 * C * m / s ** 2)) * cdf((-C + m * n) / (s * n ** .5))
    print(f"ต้นทุนที่ใช้ตัดสิน ${COST} ต่อไม้: ครึ่ง spread ตอนเข้าและครึ่งตอนออก · commission และ slippage ตอนเข้า = ไม่ได้ใส่ · slippage ตอนชน stop ใส่ในชั้น 2")
    for i, (n, x) in enumerate(got.items()):
        a, z, s, g, yr = (x[k] for k in ("a", "z", "s", "g", "yr")); sd = np.sqrt((g ** 2).mean()); o = P[0]; late = []
        for d in (1, 2): u = np.minimum(np.searchsorted(t, a + d), len(t) - 1); late.append((s * (o[np.searchsorted(t, z)] / o[u] - 1)).mean() / sd)
        m, v, per = g.mean() * PRICE - COST, sd * PRICE, len(g) / yrs; lo, hi = 0., 1e6
        for _ in range(60 if m > 0 else 0): c = (lo + hi) / 2; lo, hi = (c, hi) if ruin(m, v, 5 * per, c) > .02 else (lo, c)
        print(f"{n} · รายปี g " + " ".join(f"{y}:{g[yr == y].mean() / sd:+.3f}({(yr == y).sum()})" for y in np.unique(yr)) + f" · เข้าช้า 1 นาที g {late[0]:+.3f} 2 นาที {late[1]:+.3f} · spread ตามชั่วโมงที่เข้า ${sp[a // 60 % 24].mean():.2f} · สุทธิ ${m:.2f}/ไม้ ${m * per:.0f}/ปี · ทุนที่ค่ากลาง " + (f"${hi:.0f} · โอกาสล้างที่ $100 {ruin(m, v, 5 * per, 100):.0%}" if m > 0 else "ขาดทุนหลังต้นทุน เพิ่มทุนแค่ยืดเวลา"), flush=True)


def store(f, got, R):
    """ผลชั้น 1 และไม้ทุกช่อง → ไฟล์เดียว พร้อมช่องที่เลือกไปชั้น 2 (ห่างเหนือเส้นรอดที่ขอบล่างมากที่สุด · −1 = ไม่มีช่องผ่าน)"""
    names, g, se, crit, p, need, V, S = R; ok = np.array([v[0].startswith("ผ่าน") for v in V])
    i = int(np.argmax(np.where(ok, g - crit * se - need, -np.inf))) if ok.any() else -1; d = {f"{k}_{n}": v for k, x in enumerate(got.values()) for n, v in zip(("a", "z", "side"), x["sig"])}; d |= {f"{k}_t_{n}": x[n] for k, x in enumerate(got.values()) for n in ("a", "z", "s", "g", "yr")}; assert list(got) == list(names)
    with open(f, "xb") as h: np.savez(h, names=np.array(names), g=g, se=se, crit=crit, p=p, need=need, S=S, verdict=np.array([v[0] for v in V]), hold=np.array([x["sig"][3] for x in got.values()]), pick=i, passed=int(ok.sum()), cut=float((crit * se * S)[i]) * PRICE, code=code_sha(), **d)


def layer2(t, P, out, start="2013-01-01"):
    """ชั้น 2 จาก layer1.npz เท่านั้น · start = วันแรกที่ชั้น 1 ของช่องนั้นเทรดได้ · รอบที่ล้มเก็บไว้ รอบใหม่ใช้โฟลเดอร์ถัดไป"""
    import in1_system as Y; f = lambda *x: os.path.join(out, *x); L = np.load(f("layer1.npz")); i = int(L["pick"]); k = [n for n in ("sys", "sys_2", "sys_3") if os.path.exists(f(n))]
    if any(os.path.exists(f(n, "report.txt")) for n in k) or len(k) == 3: raise SystemExit("มีรายงานชั้น 2 แล้ว หรือรันครบสามรอบ")
    if i < 0: print("ชั้น 2: ไม่มีช่องผ่านชั้น 1"); return
    q = ("sys", "sys_2", "sys_3")[len(k)]; hold = int(L["hold"][i]); tr = Y.trades(t, P, L[f"{i}_a"], L[f"{i}_z"], L[f"{i}_side"], hold, Y.K, PRICE, Y.spread(), Y.slip()); op = Y.chances(t, P, tr, hold, int(np.datetime64(start, "D").astype(int)) * 1440); Y.write(f(q), tr, op)
    json.dump(dict(cell=str(L["names"][i]), cut=round(float(L["cut"]), 4), passed=int(L["passed"]), code1=str(L["code"]), code2=code_sha()), open(f(q, "pick.json"), "w", encoding="utf-8"), ensure_ascii=False); r = subprocess.run([sys.executable, "-B", os.path.join(Q.HERE, "goal_measure.py"), f(q, "trades.csv"), start, "2021-01-01", str(PRICE), f(q, "opps.csv")], capture_output=True, text=True, encoding="utf-8")
    open(f(q, "report.txt" if r.returncode == 0 else "error.txt"), "w", encoding="utf-8").write(r.stdout + r.stderr); print(L["names"][i], len(tr), "ไม้\n" + r.stdout + r.stderr); assert r.returncode == 0, "goal_measure หยุด"


NARG = dict(blind=2, fa=4, power=5, test=3, layer2=3)


def gate(a, card):
    """ด่านก่อนอ่านราคา · รับเฉพาะคำสั่งที่กำหนด · test และ layer2 ต้อง FREEZE มี sha256 ของ code ชั้น 1 และโฟลเดอร์ผลที่ตรึงไว้ในใบ"""
    if not a or NARG.get(a[0]) != len(a): raise SystemExit(__doc__)
    if a[0] not in ("test", "layer2"): return
    if a[0] == "test" and os.path.exists(a[2]): raise SystemExit("มีโฟลเดอร์ผลแล้ว ใบนี้เปิดผลได้ครั้งเดียว")
    if a[0] == "layer2" and not os.path.exists(os.path.join(a[2], "layer1.npz")): raise SystemExit("ไม่มีผลชั้น 1 ให้รันต่อ")
    st = next(q for q in card.splitlines() if q.startswith("**สถานะ:**")); sha = code_sha() if a[0] == "test" else str(np.load(os.path.join(a[2], "layer1.npz"))["code"])
    if not st.startswith("**สถานะ:** FREEZE") or sha not in card or f"**โฟลเดอร์ผล:** `{a[2]}`" not in card.splitlines(): raise SystemExit("ยังไม่ FREEZE หรือ sha256 ของ code หรือโฟลเดอร์ผลไม่ตรงกับใบ · ไม่คำนวณทิศ")


def main(a):
    gate(a, open(CARD, encoding="utf-8").read()); mode = a[0]
    if mode == "layer2":
        t, P = Q.load(a[1]); P = mid(a[1], t, P); layer2(t, P, a[2]); L = np.load(os.path.join(a[2], "layer1.npz"))
        return extra(t, P, {str(n): {k: L[f"{i}_t_{k}"] for k in ("a", "z", "s", "g", "yr")} for i, n in enumerate(L["names"])})
    if mode == "test": os.makedirs(a[2])                                                              # กันเปิดซ้ำ แม้ล้มกลางทาง
    t0 = time.time(); t, P = Q.load(a[1]); P = mid(a[1], t, P); F = feats(t, P); nd = len(np.unique(t // 1440)); print(f"[SIM-SEARCH 2012–2020] {mode} · code {code_sha()} · วัน {nd} · แถว {len(F[0])} · ตัวแปร {len(F[2])} · {time.time() - t0:.0f} วินาที", flush=True)
    if mode == "blind": rng = np.random.default_rng(SEED); report(t, P, F, rng, flip=rng.integers(0, 2, nd) * 2 - 1)
    elif mode in ("fa", "power"):
        plant = (planted(F), float(a[4])) if mode == "power" else None; hit = okay = 0
        for w in range(int(a[2])):
            rng = np.random.default_rng([int(a[3]), w]); names, g, se, crit, p, need, V, _ = report(t, P, F, rng, False, flip=rng.integers(0, 2, nd) * 2 - 1, plant=plant, keep=True); s = [bool(q <= Q.ALPHA and x > 0) for q, x in zip(p, g)]; hit += any(s); okay += any(v[0].startswith("ผ่าน") for v in V)
            print(f"โลก {w}: มีสัญญาณ {sum(s)} ผ่าน {sum(v[0].startswith('ผ่าน') for v in V)} · g " + " ".join(f"{x:+.3f}" for x in g) + f" · {time.time() - t0:.0f} วินาที", flush=True)
        print(f"รวม: มีสัญญาณ {hit} ผ่าน {okay} จาก {a[2]} โลก")
    elif mode == "test":
        got = {}; R = report(t, P, F, np.random.default_rng(SEED), "ทิศ", save=lambda R: store(os.path.join(a[2], "layer1.npz"), got, R), got=got)
        layer2(t, P, a[2]); extra(t, P, got)


def selftest():
    with tempfile.TemporaryDirectory() as d:                                                          # spread กว้างชั่วคราวทำให้ bid ตก แต่ราคากลางต้องนิ่ง
        open(os.path.join(d, "XAUUSD_M1_2012.csv"), "w").write("".join(f"2012.01.03\t01:0{i}:00\t{b}\t{b}\t{b}\t{b}\t9\t0\t{q}\n" for i, (b, q) in enumerate(((1599.8, 40), (1599., 200), (1599.8, 40)))))
        b = np.array([1599.8, 1599., 1599.8]); m = mid(d, np.arange(3), np.stack([b, b, b, b, b * 0 + 9]), [2012]); assert np.allclose(m[:4], 1600) and (m[4] == 9).all(), m
    N, S = np.array([1000, 20000]), np.array([.0011, .0011]); a, b = live(N, S, 8.); assert np.allclose(np.maximum(a, b), Q.lines(N, S, 8.))   # แยกสองเส้นแล้วค่าสูงสุดต้องเท่าเส้นเดิม
    rng = np.random.default_rng(5); t, P = Q.world(rng, 900); F = feats(t, P); dec, X, n, _ = F; assert len(set(n)) == len(n) and X.shape == (len(dec), len(n))
    for cut in (400000, 700001, 1000013):                                                             # ไม่ใช้อนาคต: ตัดท้ายแล้วแถวเดิมไม่เปลี่ยน
        G = feats(t[:cut], P[:, :cut]); k = G[0] <= t[cut - 1] + 1; q = k.sum() - 1; assert np.allclose(G[1][:q], X[:q], equal_nan=True, atol=1e-4), cut
    k = strong(np.r_[np.arange(1., 101), 200., 1.], np.r_[np.repeat(np.arange(25), 4), 25, 25], 25, .05); assert k.tolist() == [False] * 100 + [True, False]
    nd = len(np.unique(t // 1440)); f = rng.integers(0, 2, nd) * 2 - 1; r = report(t, P, F, rng, False, flip=f, plant=(planted(F), .5)); assert r[4].min() <= .05, r[4]   # ฝังผลใหญ่ต้องเห็น
    e = [report(t, P, F, np.random.default_rng(1), False, flip=q, keep=k)[1] for q, k in ((-f, True), (f, True), (f, False))]; KEEP.clear(); assert (e[1] == e[2]).all(), e   # ใช้ส่วนที่คิดไว้แล้วต้องได้ผลเดิมทุกหลัก
    b = report(t, P, F, np.random.default_rng(1), False, flip=f); c = report(t, P, F, np.random.default_rng(1), False, flip=-f); assert np.allclose(b[1], c[1], atol=.05), (b[1], c[1])   # กลับเครื่องหมายทุกวันแล้วกำไรต้องเท่าเดิม
    got = {}; R = report(t, P, F, np.random.default_rng(1), False, flip=f, plant=(planted(F), .5), got=got); extra(t, P, got); assert all(np.isclose(x["g"].mean() / np.sqrt((x["g"] ** 2).mean()), R[1][i]) for i, x in enumerate(got.values()))
    head = "**สถานะ:** FREEZE\n" + code_sha()                                                          # คำสั่งแปลก จำนวนค่าผิด ยังไม่ FREEZE หรือ sha ไม่ตรง ต้องหยุดก่อนอ่านราคา
    with tempfile.TemporaryDirectory() as d:
        new = os.path.join(d, "r"); fold = lambda x: f"\n**โฟลเดอร์ผล:** `{x}`"; ok = head + fold(new) + fold(d); bad = [(["test", "x", new + "2"], ok), (["test", "x", new], head), ([], ok), (["layer"], ok), (["Test", "x", new], ok), (["test", "x"], ok), (["blind", "x", "y"], ok), (["test", "x", d], ok), (["layer2", "x", new], ok), (["test", "x", new], ok.replace("FREEZE", "DRAFT")), (["test", "x", new], ok.replace(code_sha(), ""))]
        for q, k in bad:
            try: gate(q, k)
            except SystemExit: continue
            raise AssertionError(q)
        gate(["test", "x", new], ok); gate(["blind", "x"], ""); os.makedirs(new); W = list(R); W[6] = [("ผ่านชั้น 1", 1) if i == 2 else ("ปิด", 1) for i in range(len(R[0]))]; store(os.path.join(new, "layer1.npz"), got, W); gate(["layer2", "x", new], ok)
        layer2(t, P, new); f = lambda *x: os.path.join(new, *x); os.rename(f("sys", "report.txt"), f("sys", "error.txt")); layer2(t, P, new); assert open(f("sys", "trades.csv")).read() == open(f("sys_2", "trades.csv")).read() and json.load(open(f("sys_2", "pick.json"), encoding="utf-8"))["cell"] == R[0][2]   # ล้มแล้วรันต่อได้ไม้เดิมช่องเดิม
        try: layer2(t, P, new)
        except SystemExit: pass
        else: raise AssertionError("ชั้น 2 รันซ้ำได้ทั้งที่มีรายงาน")
        alone = os.path.join(d, "alone"); os.makedirs(alone); shutil.copy(f("layer1.npz"), alone); np.savez(os.path.join(d, "w.npz"), t=t, P=P); open(os.path.join(d, "card.md"), "w", encoding="utf-8").write(head + fold(alone))   # process ใหม่ผ่าน main(): ต้องได้ไม้เดิมและรายงานเพิ่มเดิมทุกตัวอักษร
        code = "import sys, os, numpy as np; d, new, here = sys.argv[1:]; sys.path.insert(0, here); import in2_combo as M; W = np.load(os.path.join(d, 'w.npz')); M.CARD = os.path.join(d, 'card.md'); M.Q.load = lambda p: (W['t'], W['P']); M.mid = lambda p, t, P: P; M.main(['layer2', 'x', new])"
        r = subprocess.run([sys.executable, "-B", "-X", "utf8", "-c", code, d, alone, Q.HERE], capture_output=True, text=True, encoding="utf-8"); assert r.returncode == 0, r.stderr; h = io.StringIO()
        with contextlib.redirect_stdout(h): extra(t, P, got)
        assert h.getvalue() and r.stdout.endswith(h.getvalue()) and open(os.path.join(alone, "sys", "trades.csv")).read() == open(f("sys", "trades.csv")).read(), r.stdout
    print("SELFTEST PASS", len(n), "ตัวแปร")


if __name__ == "__main__": selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:])
