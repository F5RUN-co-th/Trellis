#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""re0010 — คำนวณซ้ำ CLAIM-0010 และ 0004b (discovery_probe) ด้วย code แยก · sim · SEARCH 2012–2020 (อ่าน M1 ปี 2011 เป็นประวัติ) · post-hoc
usage: re0010.py --selftest | run <repo> <โฟลเดอร์ M1> [old|new|both] [0010|0004b|all]
old = SHORT โดน stop เมื่อ bid high ≥ stop · ปิดที่ max(stop, open)+slip+spread | new = เมื่อ bid high + spread ≥ stop · ปิดที่ max(stop, open+spread)+slip
ไม่ import ไฟล์ใดของ repo · ที่ยังใช้ร่วม: ไฟล์ M1, h0_day_facts (วัน เวลา ทิศของไม้), lightgbm, และรหัสเลขสุ่มเดิมในส่วน "เมล็ดเดิม"
exit 0 = ตรงทุกค่า · 1 = มีค่าไม่ตรง · 2 = ใช้ผิดหรือข้อมูลนำเข้าผิด"""
import csv, os, sys, zlib
import numpy as np
IN, OUT, WAIT = .02, .03, 240
SEEDS = (20260708, 1, 2, 42, 123, 999, 99999, 20260709, 7); MINE = (31001, 31002, 31003, 31004, 31005, 31006, 31007, 31008, 31009); TEST = range(2015, 2021)
NAMES = ("tdir ret5 ret15 ret60 ret240 posrange dist_pdh dist_pdl vol30 slope60 trigpress ntrig30 clv clv5 upwick dnwick body tdir_x_ret15 pos_x_slope").split()
# ค่าที่พิมพ์ใน p2/0010one_*.out และ p2/0004b_*.out : (ค่า, ทศนิยม)
WANT = {
 ("0010", "old"): dict(n=(1486, 0), oos=(977, 0), embargo=(2, 0), sum_all=(531.1, 1), floor_sum=(-193.0, 1), floor=(-.198, 3), floor_R=(-33.5, 1), base_sum=(376.0, 1), base=(.385, 3), base_R=(48.9, 1), ceil_sum=(4868.3, 1), ceil=(4.983, 3), ceil_R=(810.3, 1), pred_sum=(210.5, 1), pred=(.215, 3), pred_R=(16.5, 1), bf=(.582, 3), bf_lo_min=(.133, 3), bf_lo_max=(.232, 3), lin_min=(-.390, 3), lin_max=(-.015, 3), lin_pos=(0, 0), gbm_min=(-.469, 3), gbm_max=(-.192, 3), gbm_pos=(0, 0), abst_min=(17, 0), abst_max=(66, 0)),
 ("0010", "new"): dict(n=(1486, 0), oos=(977, 0), embargo=(2, 0), sum_all=(475.7, 1), floor_sum=(-213.4, 1), floor=(-.218, 3), floor_R=(-35.1, 1), base_sum=(321.5, 1), base=(.329, 3), base_R=(41.5, 1), ceil_sum=(4747.9, 1), ceil=(4.860, 3), ceil_R=(790.0, 1), pred_sum=(311.5, 1), pred=(.319, 3), pred_R=(39.2, 1), bf=(.548, 3), bf_lo_min=(.109, 3), bf_lo_max=(.210, 3), lin_min=(-.353, 3), lin_max=(.042, 3), lin_pos=(0, 0), gbm_min=(-.424, 3), gbm_max=(-.121, 3), gbm_pos=(0, 0), abst_min=(17, 0), abst_max=(50, 0)),
 ("0004b", "old"): dict(days=(2317, 0), fired=(1738, 0), sum=(-1045.1, 1), mean=(-.601, 3), wr=(45.1, 1), miss_n=(544, 0), miss=(-2.884, 3), gate_n=(31, 0), gate_sum=(54.1, 1), gate=(1.745, 3), gate_wr=(54.8, 1), same_n=(15, 0), same=(17.982, 3), diff_n=(16, 0), diff=(-13.477, 3), y2012=(28.6, 1), y2013=(-76.9, 1), y2014=(-24.0, 1), y2015=(30.3, 1), y2016=(-51.3, 1), y2018=(36.8, 1), y2019=(39.2, 1), y2020=(71.5, 1)),
 ("0004b", "new"): dict(days=(2317, 0), fired=(1738, 0), sum=(-1041.4, 1), mean=(-.599, 3), wr=(45.1, 1), miss_n=(544, 0), miss=(-2.877, 3), gate_n=(31, 0), gate_sum=(46.9, 1), gate=(1.514, 3), gate_wr=(54.8, 1), same_n=(15, 0), same=(17.223, 3), diff_n=(16, 0), diff=(-13.213, 3), y2012=(28.6, 1), y2013=(-75.6, 1), y2014=(-22.5, 1), y2015=(18.2, 1), y2016=(-49.8, 1), y2018=(37.0, 1), y2019=(39.2, 1), y2020=(71.9, 1))}
SAME = lambda got, w: np.isfinite(got) and abs(got - w[0]) <= .5 * 10. ** -w[1] + 1e-6      # ปัดแล้วได้ค่าที่พิมพ์


# ---------- ข้อมูล ----------
def market(rows):
    """rows = (นาทีตั้งแต่ 1970, o, h, l, c, spread ดอลลาร์) เรียงเวลา → dict"""
    t = np.asarray(rows[0], np.int64); assert (np.diff(t) > 0).all(), "เวลาซ้ำหรือไม่เรียง"
    M = dict(zip("tohlcs", (t, *(np.asarray(x, float) for x in rows[1:])))); M["day"], M["hour"] = t // 1440, t // 60 % 24; M["shut"] = np.where((M["day"] + 4) % 7 == 5, 20, 23)      # 1970-01-01 = พฤหัส (4)
    M["days"], M["a"] = np.unique(M["day"], return_index=True); M["b"] = np.r_[M["a"][1:], len(t)]; M["H"], M["L"] = np.maximum.reduceat(M["h"], M["a"]), np.minimum.reduceat(M["l"], M["a"]); return M


def read_m1(folder):
    T, V, miss = [], [], 0
    for y in range(2011, 2021):
        t, v = [], []
        with open(os.path.join(folder, f"XAUUSD_M1_{y}.csv"), encoding="utf-8") as f:
            for q in f: p = q.split("\t"); assert p[0][:4] == str(y), f"ไฟล์ปี {y} มีแถวปีอื่น"; t.append(p[0].replace(".", "-") + "T" + p[1][:5]); miss += len(p) <= 8; v.append([float(x) for x in (*p[2:6], p[8] if len(p) > 8 else 36)])
        T.append(np.array(t, "M8[m]").astype(np.int64)); V.append(np.array(v))
    T, V = np.concatenate(T), np.concatenate(V); print(f"[M1] {len(T)} แท่ง {np.datetime64(int(T[0]), 'm')} ถึง {np.datetime64(int(T[-1]), 'm')} · ไม่มี spread {miss}"); return market((T, *V[:, :4].T, V[:, 4] * .01))


def read_facts(repo):
    with open(os.path.join(repo, "Research", "h0", "h0_day_facts_2012_2020.csv"), encoding="utf-8") as f: return [(r["date"], r["entry_time"], int(r["dir"]), float(r["pnl"]), float(r["R"])) for r in csv.DictReader(x for x in f if x[0] != "#") if r["traded"] == "1"]


# ---------- ทางออก (คำนวณทั้งช่วงพร้อมกัน ไม่เดินทีละแท่ง) ----------
def leave(M, k, end, d, e, stop, R, new, gap_trail, over, bug=""):
    """แท่งแรกหลัง k ที่ออก → (แท่ง, กำไร) · over: True = v4 (stop ก่อนสิ้นวัน ถือข้ามวันแล้วปิดแท่งแรกของวันใหม่) · False = 0004b (สิ้นวันก่อน stop ไม่ข้ามวัน) · bug = ข้อผิดที่ใส่เพื่อทดสอบ"""
    z = slice(k + 1, end); o, h, l, c, s = (M[x][z] for x in "ohlcs"); n = len(o)
    if not n: return -1, np.nan
    run = np.maximum.accumulate(np.r_[0., (c - e) * d]); far = run[1:] if bug == "trail เห็นแท่งปัจจุบัน" else run[:-1]; keep = (stop - e) * d; lv = np.where(far >= R, np.maximum(keep, far - gap_trail * R), keep); level = e + d * lv      # ระดับ stop ที่ใช้ในแท่งนั้น มาจาก close ก่อนหน้า
    ask = s if new and bug != "ตรวจ stop ด้วย bid" else 0 * s; hit = l <= level if d == 1 else h + ask >= level; shut = M["hour"][z] >= M["shut"][z]; fresh = M["day"][z] != M["day"][k]
    if over: hit = np.where(fresh, o <= level if d == 1 else o + ask >= level, hit); shut = shut & ~fresh
    first = lambda v: int(np.argmax(v)) if v.any() else n
    i, j, q = first(hit), first(shut), first(fresh); x = min(i, j, q)
    if x == n: return -1, np.nan
    stopped = i == x and (over if bug != "สลับลำดับ stop กับสิ้นวัน" else not over) or i == x and i < j
    if stopped:
        if d == 1: p = min(level[x], o[x]) - OUT
        else: p = (max(level[x], o[x] + s[x]) if new and bug != "เปิดข้าม stop ไม่บวก spread" else max(level[x], o[x])) + OUT + (s[x] if not new or bug == "หัก spread ซ้ำ" else 0)
    else: p = (o[x] if fresh[x] else c[x]) + (s[x] if d == -1 else 0)
    return k + 1 + x, (p - e) * d


def cost_in(M, k, d, price): return price + M["s"][k] + IN if d == 1 else price - IN


# ---------- 0010 ----------
def features(o, h, l, c, a, ph, pl, R, d, peek=0):
    """19 ตัวแปร ณ close ของแท่งตัดสินใจ a · peek ใช้ทดสอบเท่านั้น"""
    a = a + peek; C, H, L = c[:a + 1], h[:a + 1], l[:a + 1]; back = lambda n: (C[-1] - C[-1 - n]) / R; top, bot = H.max(), L.min(); pos = (C[-1] - bot) / (top - bot) if top > bot else .5; slope = (C[-1] - C[-61:].mean()) / R
    up = dn = 0
    for i in range(a - 30, a):                                                      # เหตุการณ์ = แท่งที่เพิ่งข้าม (แท่งก่อนยังไม่ข้าม)
        brk = lambda g, j: j >= 60 and (c[j] > h[j - 60:j].max() if g == 1 else c[j] < l[j - 60:j].min()); up += (brk(1, i) and not brk(1, i - 1)) or c[i] > ph >= c[i - 1]; dn += (brk(-1, i) and not brk(-1, i - 1)) or c[i] < pl <= c[i - 1]
    w = np.maximum(H[-6:] - L[-6:], 1e-9); v = (2 * C[-6:] - H[-6:] - L[-6:]) / w; O = o[a]
    return [d, back(5), back(15), back(60), back(240), pos, (C[-1] - ph) / R, (C[-1] - pl) / R, (H[-31:].max() - L[-31:].min()) / R, slope, up - dn, up + dn, v[-1], v.mean(), (H[-1] - max(O, C[-1])) / w[-1], (min(O, C[-1]) - L[-1]) / w[-1], abs(C[-1] - O) / w[-1], d * back(15), pos * slope]


def rows(M, facts, new, peek=0):
    """แถวละไม้: ปี ลำดับวัน ทิศ R ตัวแปร กำไร long/short จำนวนวันที่ถือ · สูตรเดิมต้องได้กำไรเท่า facts ทุกไม้"""
    out, total = [], 0.; at = {int(x): i for i, x in enumerate(M["t"])}
    for date, clock, d, pnl, Rf in facts:
        k = at[int(np.datetime64(f"{date}T{clock}", "m").astype(np.int64))]; j = int(np.searchsorted(M["days"], M["day"][k])); a, b = M["a"][j], M["b"][j]; g = a + np.flatnonzero((M["hour"][a:b] >= 1) & (M["hour"][a:b] < 8)); hi, lo = M["h"][g].max(), M["l"][g].min(); R = hi - lo; assert abs(R - Rf) < .006, f"{date}: R {R} ไม่เท่า facts {Rf}"
        e = cost_in(M, k, d, M["o"][k]); st = max(lo, e - R) if d == 1 else min(hi, e + R); end = M["a"][j + 1] + 1 if j + 1 < len(M["a"]) else b; q, was = leave(M, k, end, d, e, st, R, False, 1., True); assert abs(was - pnl) < 2e-3, f"{date}: สูตรเดิมได้ {was:.4f} facts {pnl}"
        if new: q, was = leave(M, k, end, d, e, st, R, True, 1., True)
        total += was; f = cost_in(M, k, -d, M["o"][k]); r2, opp = leave(M, k, end, -d, f, f + d * abs(e - st), R, new, 1., True); g = a + np.flatnonzero((M["hour"][a:b] >= 1) & (M["hour"][a:b] < 22)); w = np.flatnonzero(g == k)
        if not len(w) or w[0] - 1 < WAIT or not np.isfinite(opp): continue
        w = int(w[0]) - 1; X = [M[x][g].copy() for x in "ohlc"]; F = features(*X, w, M["H"][j - 1], M["L"][j - 1], R, d, peek)
        for x in X: x[w + 1:] = np.nan
        assert np.array_equal(F, features(*X, w, M["H"][j - 1], M["L"][j - 1], R, d, peek)), f"{date}: ตัวแปรใช้ข้อมูลหลังแท่งตัดสินใจ"
        out.append((int(date[:4]), j, d, R, *((was, opp) if d == 1 else (opp, was)), int(M["day"][q] - M["day"][k]), *F))
    A = np.array(out, float); assert len(np.unique(A[:, 1])) == len(A), "เกินหนึ่งไม้ต่อวัน"; return A, total


def stream(tag, root): return np.random.default_rng(np.random.SeedSequence([root, zlib.crc32(tag.encode()) & 0xffffffff]))
def mine(tag, root): return np.random.default_rng([root, *tag.encode()])


def gate(X, y, g, B=300):
    """เก็บตัวแปรที่ช่วง 95% ของ corr (สุ่มไม้คืน) ไม่คร่อม 0 · หนึ่งไม้ต่อวัน จึงเท่ากับสุ่มวัน"""
    n = len(y); keep = []
    for x in X.T:
        if x.std() < 1e-12: keep.append(False); continue
        i = g.integers(0, n, (B, n)); u, v = x[i], y[i]; u = u - u.mean(1, keepdims=True); v = v - v.mean(1, keepdims=True)
        with np.errstate(invalid="ignore", divide="ignore"): r = (u * v).sum(1) / np.sqrt((u * u).sum(1) * (v * v).sum(1))
        a, b = np.percentile(r, [2.5, 97.5]); keep.append(bool(a > 0 or b < 0))
    return np.array(keep)


def climb(X, y, steps=2000):
    """ไต่ค่าเฉลี่ยของกำไร R ที่น้ำหนัก p = 1/(1+e^-Xw) · ก้าว 0.5 · หด 0.002 · จำนวนก้าวเป็นส่วนหนึ่งของนิยาม"""
    w = np.zeros(X.shape[1]); Z = X.T * y / len(y)
    for _ in range(steps): q = 1 / (1 + np.exp(np.clip(X @ w, -30, 30))); w = w + .5 * (Z @ (q - q * q) - .002 * w)
    return w


def folds(A, cut=True):
    """cut=False = ลืมเว้นช่วงถือข้ามวัน (ใช้ทดสอบเท่านั้น)"""
    hold = A[:, 6].max() if cut else -1
    for y in TEST:
        te = A[:, 0] == y
        if te.sum() >= 50: tr = (A[:, 0] < y) & (A[:, 1] < A[te, 1].min() - hold)
        if te.sum() >= 50 and tr.sum() >= 300: yield y, tr, te


def linear(A, root, rnd, steps=2000):
    """→ ทิศของ OOS และธงงดทำนาย (งด = ใช้ทิศ v4)"""
    X, y = A[:, 7:], (A[:, 4] - A[:, 5]) / A[:, 3]; D, Q = [], []
    for yr, tr, te in folds(A):
        k = gate(X[tr], y[tr], rnd(f"gate_{yr}_False", root)); Q.append(np.full(te.sum(), not k.any()))
        if not k.any(): D.append(A[te, 2]); continue
        m, s = X[tr][:, k].mean(0), X[tr][:, k].std(0) + 1e-9; f = lambda z: np.c_[np.ones(z.sum()), (X[z][:, k] - m) / s]; D.append(np.where(f(te) @ climb(f(tr), y[tr], steps) >= 0, 1, -1))
    return np.concatenate(D), np.concatenate(Q)


def forest(A, root):
    from lightgbm import LGBMClassifier
    X, y = A[:, 7:], A[:, 4] / A[:, 3] - A[:, 5] / A[:, 3]; D = []
    for _yr, tr, te in folds(A): D.append(np.where(LGBMClassifier(max_depth=3, n_estimators=150, learning_rate=.05, min_child_samples=max(20, int(tr.sum()) // 20), colsample_bytree=.8, verbose=-1, random_state=root, n_jobs=1).fit(X[tr], (y[tr] >= 0).astype(int), sample_weight=np.abs(y[tr])).predict(X[te]) == 1, 1, -1))
    return np.concatenate(D)


def low(v, g, nb=400): return float(np.percentile(v[g.integers(0, len(v), (nb, len(v)))].mean(1), 2.5))


def study(A, roots, rnd, steps=2000, gbm=True):
    O = np.concatenate([np.flatnonzero(te) for _y, _t, te in folds(A)]); L, S, d, R = A[O, 4], A[O, 5], A[O, 2], A[O, 3]; pick = lambda z: np.where(z == 1, L, S); base, floor, top = pick(d), (L + S) / 2, np.maximum(L, S); o = dict(n=len(A), oos=len(O), embargo=A[:, 6].max(), sum_all=np.where(A[:, 2] == 1, A[:, 4], A[:, 5]).sum())
    T = {k: [] for k in ("bf", "lin", "lin_lo", "gbm", "gbm_lo", "abst")}
    for i, r in enumerate(roots):
        z, q = linear(A, r, rnd, steps); v = pick(z) - base; T["lin"].append(v.mean()); T["lin_lo"].append(low(v, rnd("mlift", r))); T["bf"].append(low(base - floor, rnd("mbf", r))); T["abst"].append(100 * q.mean())
        if gbm: v = pick(forest(A, r)) - base; T["gbm"].append(v.mean()); T["gbm_lo"].append(low(v, rnd("gbm", r)))
        if i == 0: first = pick(z)
    for k, v in (("floor", floor), ("base", base), ("ceil", top), ("pred", first)): o[k + "_sum"], o[k], o[k + "_R"] = v.sum(), v.mean(), (v / R).sum()
    o.update(bf=base.mean() - floor.mean(), bf_lo_min=min(T["bf"]), bf_lo_max=max(T["bf"]), abst_min=min(T["abst"]), abst_max=max(T["abst"]))
    for k in ("lin", "gbm") if gbm else ("lin",): o.update({k + "_min": min(T[k]), k + "_max": max(T[k]), k + "_pos": sum(x > 0 for x in T[k + "_lo"])})
    return o, T


# ---------- 0004b ----------
def probe(M, v4, new):
    o = {}; H, L = M["H"], M["L"]; W = []; days = 0
    for j in range(14, len(M["a"])):
        date = str(np.datetime64(int(M["days"][j]), "D")); R = (H[j - 14:j] - L[j - 14:j]).mean()
        if date < "2012" or not R > 0: continue
        days += 1; a, b = M["a"][j], M["b"][j]; g = a + np.flatnonzero((M["hour"][a:b] >= 1) & (M["hour"][a:b] < 22)); c = M["c"][g]; w = np.flatnonzero((c > H[j - 1]) | (c < L[j - 1]))
        if not len(w): continue
        k = int(g[w[0]]); d = 1 if M["c"][k] > H[j - 1] else -1; e = cost_in(M, k, d, M["c"][k]); _q, p = leave(M, k, b, d, e, e - d * R, R, new, .75, False)
        if not np.isfinite(p): continue
        h, l = M["h"][g], M["l"][g]; up, dn = ((h - np.minimum.accumulate(l)).max(), (np.maximum.accumulate(h) - l).max()) if len(g) >= 30 else (0, 0); W.append((int(date[:4]), p, date not in v4, max(up, dn) / R >= 2, d == (1 if up >= dn else -1)))
    W = np.array(W, float); p = W[:, 1]; miss = W[:, 2] == 1; z = miss & (W[:, 3] == 1); same = W[:, 4] == 1; o.update(days=days, fired=len(W), sum=p.sum(), mean=p.mean(), wr=100 * (p > 0).mean(), miss_n=miss.sum(), miss=p[miss].mean(), gate_n=z.sum(), gate_sum=p[z].sum(), gate=p[z].mean(), gate_wr=100 * (p[z] > 0).mean(), same_n=(z & same).sum(), same=p[z & same].mean(), diff_n=(z & ~same).sum(), diff=p[z & ~same].mean()); o.update({f"y{y}": p[z & (W[:, 0] == y)].sum() for y in range(2012, 2021)}); return o


def judge(name, got, want):
    bad = [k for k, w in want.items() if not SAME(float(got.get(k, np.nan)), w)]
    for k, w in want.items(): print(f"  {'ตรง   ' if k not in bad else 'ไม่ตรง'} {k:<10} ได้ {float(got.get(k, np.nan)):+.4f} · ผลเดิมพิมพ์ {w[0]:+.{w[1]}f}")
    extra = [k for k in got if k not in want and k != "y2017"]; print(f"[{name}] {'ตรงทุกค่า' if not bad else 'ไม่ตรง ' + ' '.join(bad)} · {len(want) - len(bad)}/{len(want)}" + (f" · นอกตาราง {extra}" if extra else "")); return len(bad)


def main(repo, folder, which="both", card="all"):
    M, F = read_m1(folder), read_facts(repo); v4 = {x[0] for x in F}; bad = 0; print(f"[facts] {len(F)} ไม้")
    for m in ("old", "new") if which == "both" else (which,):
        if card in ("0004b", "all"): print(f"\n== 0004b · {m}"); bad += judge("0004b " + m, probe(M, v4, m == "new"), WANT["0004b", m])
        if card in ("0010", "all"):
            A, total = rows(M, F, m == "new"); print(f"\n== 0010 · {m} · กำไรรวม v4 ทุกไม้ {total:+.1f} · ตัวแปรไม่เปลี่ยนเมื่อลบอนาคต {len(A)} จาก {len(A)} ไม้"); o, _ = study(A, SEEDS, stream); bad += judge(f"0010 {m} เมล็ดเดิม", o, WANT["0010", m])
            o, T = study(A, MINE, mine); print(f"[0010 {m} เมล็ดใหม่ 9 ชุด · ไม่ใช้ตัดสินว่าตรง] ขอบล่าง base−floor {o['bf_lo_min']:+.3f} ถึง {o['bf_lo_max']:+.3f} · เส้นตรง {o['lin_min']:+.3f} ถึง {o['lin_max']:+.3f} (บวก {sum(x > 0 for x in T['lin'])}/9 · ขอบล่างเกิน 0 {o['lin_pos']}/9) · GBM {o['gbm_min']:+.3f} ถึง {o['gbm_max']:+.3f} (บวก {sum(x > 0 for x in T['gbm'])}/9 · ขอบล่างเกิน 0 {o['gbm_pos']}/9)", flush=True)
    print(f"\n[re0010] {'ตรงทุกค่า' if not bad else f'ไม่ตรง {bad} ค่า'}"); return int(bad > 0)


# ---------- selftest ----------
def slow(M, k, end, d, e, stop, R, new, dist, over):
    """เดินทีละแท่งตามถ้อยคำของกติกา ใช้เป็นตัวเทียบ"""
    best = e
    for q in range(k + 1, end):
        o, h, l, c, s = (float(M[x][q]) for x in "ohlcs"); eod = M["hour"][q] >= M["shut"][q]; b = s if d == -1 else 0.
        if over and M["day"][q] != M["day"][k]:
            if d == 1: return q, (o - OUT if o <= stop else o) - e
            if new: return q, e - (o + s + OUT if o + s >= stop else o + s)
            return q, e - (o + OUT + s if o >= stop else o + s)
        if not over and eod: return q, (c + b - e) * d
        if d == 1 and l <= stop: return q, min(stop, o) - OUT - e
        if d == -1 and new and h + s >= stop: return q, e - (max(stop, o + s) + OUT)
        if d == -1 and not new and h >= stop: return q, e - (max(stop, o) + OUT + s)
        if eod: return q, (c + b - e) * d
        best = max(best, c) if d == 1 else min(best, c)
        if (best - e) * d >= R: t = best - d * dist * R; stop = max(stop, t) if d == 1 else min(stop, t)
    return -1, np.nan


def world(g, days, signal=0., spread=.4, burst=0.):
    """ราคาสังเคราะห์: 01:00–23:59 ทุก 3 นาที จันทร์–ศุกร์ · signal = drift หลัง 14:00 ตามผลตอบแทนช่วงเช้า · burst = ความผันผวนต่างกันรายวัน"""
    T, P = [], []; x = 1300.; d0 = int(np.datetime64("2011-12-01").astype(int))
    for d in range(d0, d0 + days):
        if (d + 4) % 7 in (0, 6): continue
        n = 460; st = g.normal(0, .35, (n, 4)); st[::97] *= 5; st *= np.exp(burst * g.normal()) if burst else 1; m = 260; st[m:] += signal * np.sign(st[:m].sum()) / 4; w = x + np.cumsum(st.ravel()).reshape(n, 4); o = np.r_[x, w[:-1, 3]] + g.normal(0, .1, n); T.append(d * 1440 + 60 + 3 * np.arange(n)); P.append(np.c_[o, np.maximum(o, w.max(1)), np.minimum(o, w.min(1)), w[:, 3], g.uniform(.5, 1.5, n) * spread]); x = w[-1, 3] + g.normal(0, 2)
    return market((np.concatenate(T), *np.concatenate(P).T))


def selftest():
    bad = []
    def ok(n, c): print("  OK " if c else "  BAD", n, flush=True); bad.extend([] if c else [n])
    def fails(f):
        try: f(); return False
        except AssertionError: return True
    g = np.random.default_rng(5); M = world(g, 60); N = len(M["t"]); eq = lambda a, b: a[0] == b[0] and np.isclose(a[1], b[1], atol=1e-9, equal_nan=True); C = []
    for _ in range(6000): over = bool(g.random() < .5); k = int(g.integers(0, N - 5)); j = int(np.searchsorted(M["days"], M["day"][k])); end = (M["a"][j + 1] + 1 if j + 1 < len(M["a"]) else N) if over else M["b"][j]; d = int(g.choice([1, -1])); e = cost_in(M, k, d, M["o"][k]); R = float(g.uniform(1, 15)); C.append((k, end, d, e, e - d * R * g.uniform(.4, 1), R, bool(g.random() < .5), 1. if over else .75, over))
    S = [slow(M, *c) for c in C]; ok(f"ทางออกแบบทั้งช่วงเท่าแบบทีละแท่ง 6,000 ไม้ (ไม่มีทางออก {sum(q < 0 for q, _ in S)} · ข้ามวัน {sum(c[8] and q >= 0 and M['day'][q] != M['day'][c[0]] for c, (q, _) in zip(C, S))})", all(eq(leave(M, *c), s) for c, s in zip(C, S)))
    for b in ("ตรวจ stop ด้วย bid", "หัก spread ซ้ำ", "เปิดข้าม stop ไม่บวก spread", "trail เห็นแท่งปัจจุบัน", "สลับลำดับ stop กับสิ้นวัน"): n = sum(not eq(leave(M, *c, b), s) for c, s in zip(C, S)); ok(f"ใส่ข้อผิด: {b} → จับได้ {n} ไม้", n > 0)
    m = lambda rows: market((np.arange(len(rows)) + 10 * 60 + 1440 * 15001, *np.array(rows, float).T)); z = m([(100, 100, 100, 100, .3), (100, 100.75, 100, 100, .3), (102, 102, 102, 102, .3)]); f = lambda new: leave(z, 0, 3, -1, 100., 101., 1., new, 1., True); ok("คำนวณมือ SHORT stop 101 spread 0.30: ask high 101.05 → แก้ = 101+0.03 (−1.03) · เดิมรอดแท่งแรกแล้วปิดที่ 102+0.03+0.30 (−2.33)", np.isclose(f(True)[1], -1.03) and np.isclose(f(False)[1], -2.33) and (f(True)[0], f(False)[0]) == (1, 2))
    a = np.random.default_rng(9); b = np.random.default_rng(9); u = np.arange(977) * 3; ok("เลขสุ่มแบบก้อนเดียวเท่า choice ทีละครั้ง", np.array_equal(np.stack([a.choice(u, 977, replace=True) for _ in range(50)]), u[b.integers(0, 977, (50, 977))]))
    X = g.normal(size=(400, 4)); X[:, 3] = 1; y = .4 * X[:, 0] + g.normal(size=400); ok("ด่านตัวแปร: เก็บตัวที่มีผล ตัดค่าคงที่", (lambda k: k[0] and not k[3])(gate(X, y, g))); w = climb(X[:, :3], y); h = lambda v: ((1 / (1 + np.exp(-X[:, :3] @ v))) * y).mean() - .001 * v @ v; ok("ตัวไต่ถึงจุดสูงสุดของเป้าหมาย", all(h(w) >= h(w + t * q) for t in (.05, -.05) for q in np.eye(3)))
    # ทั้งเส้น: สร้างไม้ปลอมแล้วคำนวณ facts ด้วยตัวเดินทีละแท่ง
    def trades(M):
        F = []
        for j in range(20, len(M["a"]) - 1):
            a = M["a"][j]; k = a + int(g.integers(250, 330)); q = a + np.flatnonzero(M["hour"][a:M["b"][j]] < 8); hi, lo = M["h"][q].max(), M["l"][q].min(); d = int(g.choice([1, -1])); e = cost_in(M, k, d, M["o"][k]); R = hi - lo; p = slow(M, k, M["a"][j + 1] + 1, d, e, max(lo, e - R) if d == 1 else min(hi, e + R), R, False, 1., True)[1]; t = str(np.datetime64(int(M["t"][k]), "m")); F.append((t[:10], t[11:], d, p, R))
        return F
    M = world(g, 2000, .12); F = trades(M); A, tot = rows(M, F, False); B, _ = rows(M, F, True); ok(f"แถวครบ {len(A)} จาก {len(F)} ไม้ · LONG เท่ากันทั้งสองสูตร · SHORT ต่าง {(np.abs(A[:, 5] - B[:, 5]) > 1e-9).sum()}", len(A) == len(F) and np.array_equal(A[:, 4], B[:, 4]) and (np.abs(A[:, 5] - B[:, 5]) > 1e-9).sum() > 50 and np.array_equal(A[:, 7:], B[:, 7:]))
    ok("ใส่ข้อผิด: ตัวแปรเห็นแท่งเข้า → หยุด", fails(lambda: rows(M, F[:3], False, peek=1))); G = list(F); G[5] = (*F[5][:3], F[5][3] + .01, F[5][4]); ok("ใส่ข้อผิด: กำไรใน facts ผิด 0.01 หนึ่งไม้ → หยุด", fails(lambda: rows(M, G, True)))
    s = study(A, SEEDS[:2], stream, 300, False)[0]; r = A.copy(); y = g.permutation(len(r)); r[:, 3:6] = r[y, 3:6]; n = study(r, SEEDS[:2], stream, 300, False)[0]; ok(f"ใส่สัญญาณ: เส้นตรงชนะทิศสุ่ม {s['lin_min']:+.2f} ขอบล่างเกิน 0 {s['lin_pos']}/2 · สลับผลแล้ว {n['lin_max']:+.2f}, {n['lin_pos']}/2", s["lin_pos"] == 2 and n["lin_pos"] == 0)
    def leak(cut): return sum(int((E[tr, 1] + E[tr, 6] >= E[te, 1].min()).sum()) for _y, tr, te in folds(E, cut))
    E = A.copy(); E[np.flatnonzero(np.diff(A[:, 0])), 6] = 3; ok(f"ไม้ฝึกปิดก่อนวันแรกของปีทดสอบทุกไม้ · ใส่ข้อผิดไม่เว้นช่วง → จับได้ {leak(False)} ไม้", leak(True) == 0 and leak(False) > 0)
    c = A[:, 0] >= 2016; Z = A.copy(); Z[c, 4], Z[c, 5] = A[c, 5] * 9, A[c, 4] * -9; f = lambda q: linear(q, 1, stream, 300)[0]; u, v = f(A), f(Z); i = int((A[:, 0] == 2015).sum()); ok("เปลี่ยนกำไรตั้งแต่ปี 2016 → ทิศที่ทำนายปี 2015 ไม่เปลี่ยน แต่ปีหลังเปลี่ยน", np.array_equal(u[:i], v[:i]) and not np.array_equal(u[i:], v[i:]))
    O = np.concatenate([np.flatnonzero(t) for _a, _b, t in folds(A)]); q = g.random((4000, len(O))) < .5; c = np.where(q, A[O, 4], A[O, 5]).mean(1); ok(f"floor = ค่าเฉลี่ยของการโยนเหรียญ {c.mean():+.3f} / {s['floor']:+.3f}", abs(c.mean() - s["floor"]) < 4 * c.std() / 4000 ** .5)
    M = world(g, 2000, 0., .4, .7); F = trades(M); p0, p1 = probe(M, {x[0] for x in F[::2]}, False), probe(M, {x[0] for x in F[::2]}, True); W = {k: (round(v, 3), 3) for k, v in p0.items()}; ok(f"0004b เดินครบ {p0['fired']}/{p0['days']} วัน · กลุ่มเล็ก {p0['gate_n']} ไม้ (ทิศตรง {p0['same_n']} ไม่ตรง {p0['diff_n']}) · สองสูตรต่างกัน", p0["fired"] == p1["fired"] > 200 and min(p0["same_n"], p0["diff_n"]) > 0 and p0["sum"] != p1["sum"])
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()): v = judge("x", p0, W), judge("x", p1, W), judge("x", {**p0, "gate": p0["gate"] + .0011}, W), judge("x", {k: v for k, v in p0.items() if k != "wr"}, W)
    ok("ตัวตัดสิน: เท่ากัน = 0 · ใช้สูตรผิด, คลาด 0.0011 หรือค่าหาย = ไม่ตรง", v[0] == 0 and v[1] > 0 and v[2] == 1 and v[3] == 1)
    ok("ตารางผลเดิมครบสองใบสองสูตร และชื่อค่าเท่าที่คำนวณ", {k for k in WANT["0010", "old"]} == set(WANT["0010", "new"]) and set(WANT["0004b", "old"]) == set(p0) - {"y2017"} and set(s) == {k for k in WANT["0010", "old"] if k[:3] != "gbm"})
    print("[re0010] selftest", "ALL PASS" if not bad else f"FAIL {bad}"); return int(bool(bad))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); v = sys.argv[1:]
    if v == ["--selftest"]: sys.exit(selftest())
    if not (3 <= len(v) <= 5 and v[0] == "run" and (len(v) < 4 or v[3] in ("old", "new", "both")) and (len(v) < 5 or v[4] in ("0010", "0004b", "all"))): print(__doc__); sys.exit(2)
    try: sys.exit(main(*v[1:]))
    except (AssertionError, OSError, KeyError, ValueError, ImportError) as x: print(f"[re0010] หยุด: ข้อมูลนำเข้าหรือเครื่องมือผิด ยังไม่มีผลตัดสิน · {type(x).__name__}: {x}"); sys.exit(2)
