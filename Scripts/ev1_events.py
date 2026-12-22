#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ev1_events — card EV-1: รูปแบบเหตุการณ์ในราคา (เลขกลม · ทะลุหลอก · ลำดับเส้นทาง · DC · แท่งกระชาก · เวลาคงที่) ทายทิศได้ไหม (SEARCH 2012–2020 · sim)
สัญญาณรู้เมื่อแท่ง M1 ปิด · เข้าที่ open ของแท่งถัดไปด้วย spread ของ tick แรกในแท่งนั้น (ev1_ticks.py) · exit = กติกา trig_trade ถึงสิ้นวัน หรือปิดเมื่อครบ 2 ชม. · y = (long − short)/R
สถิติต่อช่อง = ผลรวมรายวันของ ทิศ × y · ตัดสินด้วย max |t| ของ 14 ช่อง · null = สลับเครื่องหมายทั้งวันทุกช่องพร้อมกัน (ของ DE-1)
usage: ev1_events.py --selftest | check <de1 npz…> | world <out.npz> <seed> <worlds> <ฉาก> | sum <npz…> | minutes <out.csv> | build <out.npz> <tick.csv> | power <npz> | test <npz>
power และ minutes ไม่พิมพ์ทิศหรือผลของช่อง · test ต้องมีบรรทัด EV1-FREEZE ใน card และยังไม่มีไฟล์ผล"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import de1_hourly_direction as D
import numpy as np
from discovery_probe import A_ARM, D_TRAIL, ATR_N
from brain_v1_run import PT, SLIP_IN, SLIP_STOP
from nl1_pairs import rest
CARD = "TRELLIS-010_card_EV1_events.md"; SEED = 20261225; HOLD = 120; T0, T1, TF = 360, 1260, 1080          # สัญญาณ 06:00–21:00 (ศุกร์ถึง 18:00)
KIND = ["A", "A5", "Bpd", "Bas", "D", "E", "C", "Gfix", "Gset"]                                              # A5 = ระดับหลอก (ลงท้าย 5$) รายงานอย่างเดียว
CELLS = [("A", "2ชม"), ("A", "วัน"), ("Bpd", "2ชม"), ("Bpd", "วัน"), ("Bas", "2ชม"), ("Bas", "วัน"), ("D", "2ชม"), ("D", "วัน"), ("E", "2ชม"), ("E", "วัน"), ("C", "วัน"), ("Gfix", "2ชม"), ("Gset", "2ชม"), ("F", "ราคา")]
MINE = 1000                                                                                                  # แท่งกระชาก: ใช้ 4 เท่า ถ้าเหตุการณ์ < MINE ใช้ 3 เท่า (ดูจำนวนเท่านั้น)


def ny(day):
    """นาทีของ server ที่ 00:00 New York (server = EET ตาม DST ยุโรป · New York ตาม DST สหรัฐ)"""
    d = np.datetime64(int(day), "D"); y = str(d)[:4]; sun = lambda s: np.datetime64(s, "D") + int((6 - (np.datetime64(s, "D").astype(int) + 3) % 7) % 7)     # อาทิตย์แรกตั้งแต่วันที่ s
    us = sun(y + "-03-08") <= d < sun(y + "-11-01"); eu = sun(y + "-03-25") <= d < sun(y + "-10-25"); return 60 * (7 + int(eu) - int(us))


def table(ctx):
    """ตารางรายวัน: R และ high/low วันก่อน นิยามเดียวกับ build_days · fin = แท่งปิดสิ้นวัน · late = วันจบก่อนเวลาปิด (fin = แท่งสุดท้าย ตรวจ stop ก่อนปิด)"""
    u, f = np.unique(ctx["day"], return_index=True); e = np.r_[f[1:], len(ctx["c"])]; H, L = np.maximum.reduceat(ctx["h"], f), np.minimum.reduceat(ctx["l"], f); out = []
    for j in range(ATR_N, len(u)):
        R = float(np.mean((H - L)[j - ATR_N:j])); hr = ctx["hour"][f[j]:e[j]]; dow = ctx["dow"][f[j]]; k = f[j] + np.flatnonzero((hr >= 1) & (hr < 22)); s = np.flatnonzero(hr >= (20 if dow == 5 else 23))
        if str(np.datetime64(int(u[j]), "D")) < "2012" or not R > 0 or len(k) < 30: continue
        out.append(dict(day=int(u[j]), dow=int(dow), R=R, a=int(k[0]), b=int(k[-1]) + 1, fin=int(f[j] + s[0]) if len(s) else int(e[j]) - 1, late=not len(s), pdh=float(H[j - 1]), pdl=float(L[j - 1])))
    return out


def dc_events(c, delta):
    """แท่งที่ยืนยัน DC (state machine ของ c9_dc_features.dc_state_at) → [(index, ทิศ)]"""
    mode, hi, lo, out = 0, c[0], c[0], []
    for i, x in enumerate(c):
        if mode >= 0: hi = max(hi, x)
        if mode <= 0: lo = min(lo, x)
        if mode <= 0 and x >= lo + delta: mode, hi = 1, x; out.append((i, 1))
        elif mode >= 0 and x <= hi - delta: mode, lo = -1, x; out.append((i, -1))
    return out


def crossings(c, off):
    """close ข้ามระดับ 10$ (เลื่อน off) ครั้งแรกของวันต่อระดับต่อทิศ → [(index, ทิศ)]"""
    f = np.floor((c - off) / 10 + 1e-9).astype(int); seen, out = set(), []
    for i in np.flatnonzero(np.diff(f)) + 1:
        d = 1 if f[i] > f[i - 1] else -1; k = (f[i] if d == 1 else f[i] + 1, d)
        if k not in seen: seen.add(k); out.append((int(i), d))
    return out


def sweep(H5, L5, C5, level, side, first):
    """ทะลุระดับครั้งแรกจากฝั่งใน (แท่ง M5 ที่ first เป็นต้นไป) แล้ว close กลับเข้าภายใน 3 แท่ง → แท่ง M5 ที่กลับเข้า หรือ None · side 1 = high"""
    v = (H5 if side == 1 else -L5) - side * level; w = side * (C5 - level); k = first + np.flatnonzero(v[first:] > 0)
    if not len(k) or (k[0] > 0 and w[k[0] - 1] > 0): return None
    r = np.flatnonzero(w[k[0]:k[0] + 3] < 0); return int(k[0] + r[0]) if len(r) else None


def at(tm, m):
    """แท่งสุดท้ายที่ปิดไม่เกินนาที m (เริ่มใน 5 นาทีก่อนหน้า) หรือ None"""
    i = int(np.searchsorted(tm, m)) - 1; return i if i >= 0 and tm[i] >= m - 5 else None


def events(ctx, tab):
    """→ เหตุการณ์ (ชนิด, แถววัน, แท่งสัญญาณ, ทิศ) · คะแนนดิบ C (วัน, 16, [ลำดับเส้นทาง, posrange, ret240]) และแท่ง · คะแนนดิบ G (วัน, 2) และแท่ง · F (วัน,)"""
    n = len(tab); ev, spike = [], {3: [], 4: []}; XC, QC = np.full((n, 16, 3), np.nan), np.full((n, 16), -1); XG, QG = np.full((n, 2), np.nan), np.full((n, 2), -1); F = np.full(n, np.nan); AS, AN = np.zeros((n, 24)), np.zeros((n, 24))
    for j, x in enumerate(tab):
        s = slice(x["a"], x["b"]); tm = ctx["tmin"][s] % 1440; h, l, c, sp = (ctx[k][s] for k in ("h", "l", "c", "sp")); mid = c + sp * PT / 2; add = lambda k, E: ev.extend((KIND.index(k), j, x["a"] + i, d) for i, d in E)
        add("A", crossings(c, 0)); add("A5", crossings(c, 5)); b = tm // 5; g = np.flatnonzero(np.r_[True, np.diff(b) > 0]); last = np.r_[g[1:], len(b)] - 1; H5, L5, C5 = np.maximum.reduceat(h, g), np.minimum.reduceat(l, g), c[last]; good = tm[last] % 5 == 4; am = tm < 480
        lev = [("Bpd", x["pdh"], 1, 0), ("Bpd", x["pdl"], -1, 0)]
        if am.any() and not am.all():
            ah, al = h[am].max(), l[am].min(); f8 = int((b[g] < 96).sum()); lev += [("Bas", ah, 1, f8), ("Bas", al, -1, f8)]; add("D", [q for q in dc_events(c.tolist(), .5 * (ah - al)) if tm[q[0]] >= 480] if ah > al else [])
        for k, L, side, f0 in lev:
            i = sweep(H5, L5, C5, L, side, f0)
            if i is not None and good[i]: add(k, [(int(last[i]), -side)])
        r = np.diff(C5); hr = tm[g[1:]] // 60; np.add.at(AS[j], hr, np.abs(r)); np.add.at(AN[j], hr, 1); w = slice(max(0, j - 20), j); m = AN[w].sum(0); base = np.where(m >= 120, AS[w].sum(0) / np.maximum(m, 1), np.inf)
        for K in spike:
            hot = (np.abs(r) >= K * base[hr]) & (r != 0) & good[1:]
            for q in np.unique(hr[hot]): i = np.flatnonzero(hot & (hr == q))[0]; spike[K].append((KIND.index("E"), j, x["a"] + int(last[i + 1]), int(np.sign(r[i]))))
        for i, hh in enumerate(range(6, 22)):
            q = D.slot_bar(tm, hh, 240)
            if q is None or (x["dow"] == 5 and hh > 18): continue
            u, v = h[:q + 1], l[:q + 1]; up, dn = u.max(), v.min(); XC[j, i] = (tm[u.argmax()] - tm[v.argmin()]) / (tm[q] - tm[0]), (c[q] - dn) / (up - dn) if up > dn else .5, (c[q] - c[q - 240]) / x["R"]; QC[j, i] = x["a"] + q
        z = ny(x["day"]); t = [at(tm, m) for m in (z + 500, z + 810, 120, 430)]
        if None not in t: F[j] = ((mid[t[1]] - mid[t[0]]) - (mid[t[3]] - mid[t[2]])) / x["R"]
        for i, m in enumerate((1020, z + 810)):                                 # London PM fix 15:00 = 17:00 server ทั้งปี (ยุโรปเปลี่ยนเวลาพร้อมกัน) · COMEX 13:30 New York
            q, p = at(tm, m), at(tm, m - 60)
            if q is not None and p is not None and not (x["dow"] == 5 and m > TF): XG[j, i] = (mid[q] - mid[p]) / x["R"]; QG[j, i] = x["a"] + q
    fri = np.array([x["dow"] == 5 for x in tab])
    def inside(e): e = np.array(e, int).reshape(-1, 4); t = ctx["tmin"][e[:, 2]] % 1440 + 1; return e[(t >= T0) & (t <= np.where(fri[e[:, 1]], TF, T1))]
    e4 = inside(spike[4]); K = 4 if len(e4) >= MINE else 3; return np.concatenate([inside(ev), e4 if K == 4 else inside(spike[3])]), (XC, QC), (XG, QG), F, K


def walk(ctx, s, fin, late, R, px=None, sp=None):
    """เข้าที่แท่ง s (px/sp = ราคา bid และ spread ตอนเข้า · ปกติ open ของแท่ง s) ทั้งสองฝั่ง · กติกา stop/trail/สิ้นวันของ trig_trade → กำไร (n, long/short) ถึงสิ้นวัน และเมื่อครบ HOLD นาที"""
    n = len(s); o, h, l, c, S, tm = (ctx[k] for k in ("o", "h", "l", "c", "sp", "tmin")); px = o[s] if px is None else px; sp = S[s] if sp is None else sp; d = np.tile([1., -1.], n); q = np.repeat(s, 2); fin, late, r = np.repeat(fin, 2), np.repeat(late, 2), np.repeat(R, 2); end = tm[q] + HOLD
    ent = np.where(d == 1, np.repeat(px + sp * PT, 2) + SLIP_IN, np.repeat(px, 2) - SLIP_IN); stop = ent - d * r; best = ent.copy(); day, two = np.full(2 * n, np.nan), np.full(2 * n, np.nan); on = np.arange(2 * n)
    def close(m, p, w):
        i = on[m]
        for v in w: v[i] = np.where(np.isnan(v[i]), (p[m] - ent[i]) * d[i], v[i])
        return ~m
    while len(on):
        Q = q[on]; e = d[on] == 1; cost = np.where(e, 0, S[Q] * PT); close(np.isnan(two[on]) & (tm[Q] >= end[on]), o[Q] + cost, (two,))
        k = close((Q >= fin[on]) & ~late[on], c[Q] + cost, (two, day)); on, Q, e, cost = on[k], Q[k], e[k], cost[k]
        k = close(np.where(e, l[Q] <= stop[on], h[Q] >= stop[on]), np.where(e, np.minimum(stop[on], o[Q]) - SLIP_STOP, np.maximum(stop[on], o[Q]) + SLIP_STOP) + cost, (two, day)); on, Q, cost = on[k], Q[k], cost[k]
        k = close(Q >= fin[on], c[Q] + cost, (two, day)); on, Q = on[k], Q[k]
        k = d[on]; best[on] = k * np.maximum(k * best[on], k * c[Q]); a = (best[on] - ent[on]) * k >= A_ARM * r[on]; stop[on] = np.where(a, k * np.maximum(k * stop[on], k * best[on] - D_TRAIL * r[on]), stop[on]); q[on] += 1
    return day.reshape(-1, 2), two.reshape(-1, 2)


def assemble(ctx, tab, tick=None):
    """→ แถวเหตุการณ์: ชนิด วัน แท่งสัญญาณ คะแนน (±1 หรือคะแนนต่อเนื่อง) กำไรสองฝั่งสองแบบ posrange ret60 · F รายวัน (คำนวณไม่ได้ = 0) · tick = {นาทีเข้า: spread ของ tick แรก} ใช้เฉพาะตอนเข้า (ไม่มี = ค่าเฉลี่ยของแท่ง) · ตอนออกใช้ค่าเฉลี่ยของแท่งเสมอ"""
    ev, (XC, QC), (XG, QG), F, K = events(ctx, tab); Z = D.trail(XC); C = rest(Z[..., :1], Z[..., 1:])[..., 0]; G = D.trail(XG[:, None])[:, 0]; rows = [ev[:, :3]]; w = [ev[:, 3].astype(float)]
    for k, W, Q in (("C", C, QC), ("Gfix", G[:, :1], QG[:, :1]), ("Gset", G[:, 1:], QG[:, 1:])): j, i = np.nonzero(W); rows.append(np.c_[np.full(len(j), KIND.index(k)), j, Q[j, i]]); w.append(W[j, i])
    E, w = np.concatenate(rows), np.concatenate(w); col = lambda k: np.array([x[k] for x in tab]); s = E[:, 2] + 1; ok = s < col("fin")[E[:, 1]]; ok[ok] &= ctx["tmin"][s[ok]] - ctx["tmin"][s[ok] - 1] <= 5; E, w, s = E[ok], w[ok], s[ok]; fin, late, R, a = (col(k)[E[:, 1]] for k in ("fin", "late", "R", "a"))
    sp = ctx["sp"][s] if tick is None else np.array([tick.get(t, v) for t, v in zip(ctx["tmin"][s].tolist(), ctx["sp"][s])], float); day, two = walk(ctx, s, fin, late, R, None, sp); c, q = ctx["c"], E[:, 2]; hi, lo = (np.array([g(v[i:k + 1]) for i, k in zip(a, q)]) for g, v in ((np.max, ctx["h"]), (np.min, ctx["l"]))); pos = np.where(hi > lo, (c[q] - lo) / np.maximum(hi - lo, 1e-9) - .5, 0.); r60 = (c[q] - c[np.maximum(q - 60, a)]) / R
    return dict(kind=E[:, 0], j=E[:, 1], q=q, w=w, R=R, day=day, two=two, pos=pos, r60=r60, F=np.where(np.isfinite(F), F, 0), K=K, date=col("day"), sp=sp, tmin=ctx["tmin"][s])


def tstats(A, cells=CELLS):
    """T (วัน, ช่อง) = Σ คะแนน × y · W = Σ|คะแนน| ต่อช่อง · sel = แถวของแต่ละช่อง"""
    n = len(A["date"]); T, W, sel = [], [], []
    for k, x in cells:
        if k == "F": T.append(A["F"]); W.append((A["F"] != 0).sum() * .5); sel.append(None); continue      # F = ผลต่างราคา ไม่ใช่สองฝั่ง จึงชดเชยการหารสองตอนรายงาน
        m = A["kind"] == KIND.index(k); P = A["two" if x == "2ชม" else "day"][m]; y = (P[:, 0] - P[:, 1]) / A["R"][m]; T.append(np.bincount(A["j"][m], A["w"][m] * y, n)); W.append(np.abs(A["w"][m]).sum()); sel.append(m)
    T = np.stack(T, 1); assert np.isfinite(T).all() and ((T ** 2).sum(0) > 0).all(), "มีช่องว่างหรือ nan"; return T, np.array(W, float), sel


def scene(g, kind, nd=2338):
    """ราคา M1 จากศูนย์ 9 ปีบนวันทำการจริง ไม่มีอะไรให้ทำนาย · flat = ผันผวนและ spread คงที่ · clust = ผันผวนเกาะกลุ่ม + ตามเวลา + drift 0.02 · jump = clust + กระชากและ spread ถ่างจน bid ตก (spread ในไฟล์ = ค่าเฉลี่ยทั้งนาที) · drift = clust ที่ drift 0.1 · drift เท่ากันทุกนาทีของวัน"""
    NB = 1380; d0 = int(np.datetime64("2012-01-02", "D").astype(int)); day = d0 + np.arange(nd) // 5 * 7 + np.arange(nd) % 5; z = np.zeros(nd); live = kind != "flat"
    for i in range(1, nd): z[i] = .95 * z[i - 1] + np.sqrt(1 - .95 ** 2) * g.normal()
    hr = np.arange(60, 1440) // 60; curve = np.where(hr < 8, .6, np.where(hr < 15, 1., np.where(hr < 20, 1.6, .6))) if live else np.ones(NB); curve = curve / np.sqrt((curve ** 2).mean()); sg = 12 * np.exp(.35 * z * live) / np.sqrt(NB * 4); mu = dict(flat=0, clust=.02, jump=.02, drift=.1)[kind]
    st = (g.normal(size=(nd, NB, 4)) * curve[None, :, None] + mu / np.sqrt(NB * 4)) * sg[:, None, None]; S = np.full((nd, NB, 4), 30.)
    if kind == "jump":
        i = np.repeat(np.arange(nd), g.poisson(1., nd)); m = g.integers(400, 1270, len(i)); st[i, m, 2] += g.normal(size=len(i)) * sg[i] * np.sqrt(NB * 4) * .35; S[i, m, 2:] = 230, 180; S[i, m + 1] = 130, 90, 60, 40
    keep = ~((np.arange(nd) % 5 == 4)[:, None] & (np.arange(NB) >= 1200)); st[~keep] = 0; p = 1300 + np.cumsum(st.ravel()).reshape(nd, NB, 4) - S * PT / 2; t = (day[:, None] * 1440 + np.arange(60, 1440))[keep]; f = lambda v: v[keep]
    return dict(o=f(p[..., 0]), h=f(p.max(2)), l=f(p.min(2)), c=f(p[..., 3]), sp=f(np.round(S.mean(2))), tmin=t, hour=(t // 60) % 24, day=t // 1440, dow=(t // 1440 + 4) % 7)


SCEN = dict(flat=300, clust=300, jump=300, drift=300)                          # ฉาก : จำนวนโลกขั้นต่ำ · drift ตัดสินเฉพาะ F


def world(path, seed, W, kind):
    p, t, hit, n = [], [], [], []
    for w in range(W):
        g = np.random.default_rng([seed, w]); ctx = scene(g, kind); A = assemble(ctx, table(ctx)); T, V, sel = tstats(A); M = D.null(T, g, 1000); u = D.tstat(T); p.append(D.pval(M, u)); t.append(u); n.append(V); mu = (np.quantile(M, .95) + D.Z80) * np.sqrt((T ** 2).sum(0)) / V; h = []
        for k, m in enumerate(sel): U = T.copy(); U[:, k] += mu[k] * ((A["F"] != 0) * .5 if m is None else np.bincount(A["j"][m], np.abs(A["w"][m]), len(T))); h.append(D.pval(D.null(U, g, 500), D.tstat(U))[k] <= .05)
        hit.append(h)
    np.savez(path, p=p, t=t, hit=hit, n=n, kind=kind, seed=seed, code=code()); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]; se = lambda q, n: np.sqrt(q * (1 - q) / n); bad = []
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[ev1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    for k, need in SCEN.items():
        Y = [z for z in Z if str(z["kind"]) == k]
        if sum(len(z["p"]) for z in Y) < need: bad.append(f"{k}: โลกไม่ถึง {need}"); continue
        p, t, h, n = (np.concatenate([z[c] for z in Y]) for c in ("p", "t", "hit", "n")); N = len(p); m, s = t.mean(0), t.std(0); fa = (p.min(1) <= .05).mean(); side = ((p <= .05) & (t > 0)).any(1).mean(), ((p <= .05) & (t < 0)).any(1).mean()
        print(f"{k} ({N} โลก): พบทั้งที่ไม่มีอะไร {fa:.3f} · ฝั่งบวก {side[0]:.3f} ฝั่งลบ {side[1]:.3f}"); print("   " + " · ".join(f"{a}/{x} t {q:+.2f} sd {r:.2f} สูตร {v:.2f} n {c:.0f}" for (a, x), q, r, v, c in zip(CELLS, m, s, h.mean(0), n.mean(0))))
        if k == "drift":
            f = (np.abs(t[:, -1]) > 1.96).mean(); print(f"   F เดี่ยว: |t| > 1.96 = {f:.3f} · t เฉลี่ย {m[-1]:+.3f} (se {s[-1] / np.sqrt(N):.3f})")
            if f > .05 + 2 * se(.05, N) or abs(m[-1]) > 3 * s[-1] / np.sqrt(N): bad.append("drift: F เอนเอียง")
            continue
        if fa > .05 + 2 * se(.05, N): bad.append(f"{k}: false alarm {fa:.3f}")
        w = [f"{a}/{x} {v:.2f}" for (a, x), v in zip(CELLS, h.mean(0)) if v < .8 - 3 * se(.8, N)]; bad += [f"{k}: สูตรขนาดที่จับได้ไม่ตรง {w}"] if w else []
    print("[ev1] " + ("PASS" if not bad else f"FAIL {bad}")); return 1 if bad else 0


def code(): return D.sha((D.code_sha() + "".join(D.sha(open(os.path.join(HERE, f), "rb").read().replace(b"\r\n", b"\n")) for f in ("ev1_events.py", "ev1_ticks.py", "nl1_pairs.py"))).encode())


def load(f):
    A = dict(np.load(f)); assert str(A["code"]) == code(), "npz สร้างจาก code อื่น"; y = np.array([str(np.datetime64(int(d), "D"))[:4] for d in A["date"]]).astype(int); assert y.min() >= 2012 and y.max() <= 2020, "นอก SEARCH"; return A, y


def freeze_line(f): return "EV1-FREEZE sha256 " + D.sha((code() + D.sha(open(f, "rb").read())).encode())


def check(files):
    """จุดเข้าเดิมของ DE-1 (close ของแท่งสัญญาณ) บนข้อมูลจริง: walk ต้องให้กำไรเท่า npz ของ DE-1 ทุกไม้ · ไม่พิมพ์ผลกำไร"""
    from brain_v1_run import load_ctx
    ctx = load_ctx(); X = D.load(files); by = {str(np.datetime64(x["day"], "D")): x for x in table(ctx)}; miss = [d for d in X["dts"] if d not in by]; a, i, k = [], [], []
    for j, d in enumerate(X["dts"]):
        if d not in by: continue
        x = by[d]; tm = ctx["tmin"][x["a"]:x["b"]] % 1440
        for s, h in enumerate(D.SLOTS):
            if np.isfinite(X["P"][j, s, 0]): a.append(x["a"] + D.slot_bar(tm, h, 30)); i.append((j, s)); k.append((x["fin"], x["late"], x["R"]))
    a, i, k = np.array(a), np.array(i), np.array(k, float); m = a < k[:, 0]; end = int((~m).sum()); a, i, k = a[m], i[m], k[m]; day, _t = walk(ctx, a + 1, k[:, 0].astype(int), k[:, 1] == 1, k[:, 2], ctx["c"][a], ctx["sp"][a]); off = np.abs(day - X["P"][i[:, 0], i[:, 1]]).max(1) > 1e-6; print(f"[check] {len(a)} เหตุการณ์ × 2 ฝั่ง · ไม่ตรง {int(off.sum())} · วันที่ขาด {len(miss)} · ไม่เทียบ {end} เหตุการณ์ที่สัญญาณคือแท่งสุดท้ายของวัน (EV-1 ไม่เข้าไม้แบบนี้)"); return 1 if off.any() or miss else 0


def minutes(out):
    """นาทีเข้าของทุกเหตุการณ์ พร้อม open และ spread เฉลี่ยของแท่ง (ไม่มีชนิด ทิศ หรือผล) → ev1_ticks.py อ่าน spread ของ tick แรก"""
    from brain_v1_run import load_ctx
    ctx = load_ctx(); A = assemble(ctx, table(ctx)); t, i = np.unique(A["tmin"], return_index=True); s = A["q"][i] + 1
    with open(out, "x", encoding="utf-8", newline="\n") as g: g.write("minute,open,spread\n" + "".join(f"{str(np.datetime64(int(a), 'm')).replace('T', ' ')},{o:.2f},{v:.0f}\n" for a, o, v in zip(t, ctx["o"][s], ctx["sp"][s])))
    print(f"{out}: {len(t)} นาที")


def build(path, tick):
    from brain_v1_run import load_ctx
    M = [r.split(",") for r in open(tick, encoding="utf-8").read().splitlines()[1:]]; T = {int(np.datetime64(r[0].replace(" ", "T"), "m").astype(int)): float(r[1]) for r in M}
    ctx = load_ctx(); A = assemble(ctx, table(ctx), T); miss = int(sum(t not in T for t in A["tmin"].tolist())); avg = ctx["sp"][A["q"] + 1]; np.savez(path, code=code(), avg=avg, tick=D.sha(open(tick, "rb").read().replace(b"\r\n", b"\n")), **A); print(f"{path}: วัน {len(A['date'])} · เหตุการณ์ {len(A['j'])} · แท่งกระชากใช้ {A['K']} เท่า · ไม่มี tick ใช้ค่าเฉลี่ยของแท่ง {miss}")


def power(f):
    """ขั้น 0 บนข้อมูลจริง: จำนวน ต้นทุน และขนาดที่จับได้ · ไม่มีเครื่องหมายหรือช่องที่เด่น"""
    A, y = load(f); T, W, S = tstats(A); c = np.quantile(D.null(T, np.random.default_rng(SEED)), .95); print(f"[SIM-SEARCH] วัน {len(T)} · เกณฑ์ max|t| {c:.2f} ({len(CELLS)} ช่อง) · แท่งกระชาก {A['K']} เท่า")
    for k, (a, x) in enumerate(CELLS):
        det = (c + D.Z80) * np.sqrt((T[:, k] ** 2).sum()) / W[k] / 2; m = S[k]
        if m is None: print(f"F: วัน {int((A['F'] != 0).sum())} · ผลต่างราคาที่จับได้ {det:.4f} R/วัน"); continue
        P = A["two" if x == "2ชม" else "day"][m] / A["R"][m][:, None]; s = np.sign(A["w"][m]); print(f"{a}/{x}: n {int(m.sum())} รายปี {np.bincount(y[A['j'][m]] - 2012, minlength=9).tolist()} · วันที่มี {len(np.unique(A['j'][m]))} · จับได้ {det:.4f} R/ไม้ก่อนต้นทุน · ต้นทุน (โยนเหรียญ) {-P.mean():.4f} R · spread ตอนเข้า tick แรก {A['sp'][m].mean():.1f} เฉลี่ยของแท่ง {A['avg'][m].mean():.1f} · ทิศตรงกับ posrange {np.mean(s == np.sign(A['pos'][m])):.2f} ret60 {np.mean(s == np.sign(A['r60'][m])):.2f}")
    I = [i for i, q in enumerate(CELLS) if q[1] == "วัน" or q[0] in ("Gfix", "Gset")]; r = np.abs(np.corrcoef(np.stack([np.bincount(A["j"][S[i]], A["w"][S[i]], len(T)) for i in I]))); print("ชนิดที่ทิศรวมรายวันซ้ำกัน (|corr| > 0.3): " + (" · ".join(f"{CELLS[I[i]][0]}–{CELLS[I[k]][0]} {r[i, k]:.2f}" for i in range(len(I)) for k in range(i) if r[i, k] > .3) or "ไม่มี")); print(freeze_line(f))


def partial(A, m, x):
    """t ของทิศเมื่อหัก posrange และ ret60 (ถดถอยพร้อมกัน · se จัดกลุ่มตามวัน)"""
    P = A["two" if x == "2ชม" else "day"][m]; y = (P[:, 0] - P[:, 1]) / A["R"][m]; X = np.c_[A["w"][m], A["pos"][m], A["r60"][m]]; I = np.linalg.inv(X.T @ X); b = I @ X.T @ y; e = (y - X @ b)[:, None] * X; G = np.stack([np.bincount(A["j"][m], e[:, i], len(A["date"])) for i in range(3)], 1); return b[0] / np.sqrt((I @ (G.T @ G) @ I)[0, 0])


def versus(A, x):
    """t ของผลต่างค่าเฉลี่ยต่อไม้ A − A5 (จัดกลุ่มตามวัน)"""
    T, W, S = tstats(A, [("A", x), ("A5", x)]); n = np.stack([np.bincount(A["j"][m], minlength=len(T)) for m in S], 1); e = (T - n * T.sum(0) / W) / W; return (T.sum(0) / W) @ [1, -1] / np.sqrt(((e @ [1, -1]) ** 2).sum())


def reading(A, t, p, S):
    """ป้ายและช่องที่ตรึงของช่องที่ผ่าน (กติกาใน card §3) → [(ช่อง, ทิศ, ป้าย, ตรึงไหม)]"""
    hit = [i for i in range(len(CELLS)) if p[i] <= .05]; out = []
    for i in hit:
        a, x = CELLS[i]; tag = []
        if S[i] is not None:
            r = partial(A, S[i], x)
            if abs(r) < 1.96 or r * t[i] < 0: tag.append(f"อาจเป็นตัวแปรเดิม (t หลังหัก {r:+.2f})")
        if a == "A":
            r = versus(A, x)
            if abs(r) < 1.96 or r * t[i] < 0: tag.append(f"แยกจากการข้ามระดับทั่วไปไม่ได้ (t ของ A − A5 {r:+.2f})")
        out.append((i, int(np.sign(t[i])), tag, i == min((k for k in hit if CELLS[k][0] == a), key=lambda k: (p[k], -abs(t[k])))))
    return out


def test(f):
    A, y = load(f); T, W, S = tstats(A); t = D.tstat(T); p = D.pval(D.null(T, np.random.default_rng(SEED), 200000), t); print(f"max|t| = {np.abs(t).max():.2f} · p = {p.min():.4f} · {'พบความสัมพันธ์' if p.min() <= .05 else 'ไม่พบ'} (family {len(CELLS)} ช่อง)")
    for i in np.argsort(-np.abs(t)): a, x = CELLS[i]; v = [T[y == q, i].sum() for q in range(2012, 2021)]; print(f"{a:5s} {x:4s} เฉลี่ย {T[:, i].sum() / W[i] / 2:+.4f} R ก่อนต้นทุน t {t[i]:+.2f} p_family {p[i]:.3f} · ปีที่เครื่องหมายตรง {sum(np.sign(q) == np.sign(t[i]) for q in v)}/9" + ("" if S[i] is None else f" · t หลังหัก posrange, ret60 {partial(A, S[i], x):+.2f}"))
    U, V, _s = tstats(A, [("A5", "2ชม"), ("A5", "วัน")]); print("ระดับหลอก 5$ (นอก family): " + " · ".join(f"{x} {U[:, i].sum() / V[i] / 2:+.4f} R t {D.tstat(U)[i]:+.2f}" for i, x in enumerate(("2ชม", "วัน"))) + " · t ของ A − A5 " + " ".join(f"{x} {versus(A, x):+.2f}" for x in ("2ชม", "วัน")))
    for i, d, tag, pin in reading(A, t, p, S): print(f"ผ่าน: {CELLS[i][0]}/{CELLS[i][1]} ทิศ {d:+d} · {' · '.join(tag) or 'ไม่มีป้าย'} · {'ตรึงสำหรับข้อมูลใหม่ (ด้านเดียว)' if pin else 'ไม่ตรึง (ชนิดเดียวกัน exit อื่น p ต่ำกว่า)'}")


def selftest():
    from opportunity_validation import build_days, trig_trade
    from c9_dc_features import dc_state_at
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    off = lambda s: ny(np.datetime64(s, "D").astype(int)); ok("New York 13:30 → server: ปกติ 20:30 · สัปดาห์ที่ DST ไม่ตรงกัน 19:30", [off(s) for s in ("2015-01-15", "2015-03-06", "2015-03-09", "2015-03-27", "2015-03-30", "2015-07-01", "2015-10-23", "2015-10-26", "2015-10-30", "2015-11-02")] == [420, 420, 360, 360, 420, 420, 420, 360, 360, 420])
    c = np.array([1299., 1300, 1299.9, 1301, 1311, 1309, 1289]); ok("เลขกลม: ครั้งแรกต่อระดับต่อทิศ · แตะพอดี = ข้ามขึ้น", crossings(c, 0) == [(1, 1), (2, -1), (4, 1), (5, -1), (6, -1)] and crossings(c, 5) == [(4, 1), (6, -1)])
    H, L, C = np.array([9., 11, 12, 12, 9]), np.zeros(5), np.array([8., 10.5, 11, 9, 8]); ok("ทะลุหลอก: กลับเข้าแท่งที่ 3 = นับ · แท่งที่ 4 = ไม่นับ · ทะลุจากนอก = ไม่นับ", sweep(H, L, C, 10, 1, 0) == 3 and sweep(H, L, np.array([8., 11, 11, 11, 9]), 10, 1, 0) is None and sweep(H, L, C, 10, 1, 2) is None and sweep(-L, -H, -C, -10, -1, 0) == 3)
    g = np.random.default_rng(4); c = np.cumsum(g.normal(size=900)); e = dc_events(c.tolist(), 4.); cut = [dc_state_at(c[:k], 4.) for k in (50, 300, 900)]; ok(f"DC ตรงกับ c9 ({len(e)} ครั้ง)", all((q[0], q[3]) == (([0] + [d for i, d in e if i < k])[-1], sum(i < k for i, d in e)) for q, k in zip(cut, (50, 300, 900))))
    x = D.toy_ctx(np.random.default_rng(5)); tab = table(x); B = build_days(x); ok("ตารางวันตรงกับ build_days", len(B) > 50 and [(str(np.datetime64(q["day"], "D")), round(q["R"], 9), q["pdh"], q["pdl"], q["a"], q["b"]) for q in tab] == [(q["dts"], round(q["R"], 9), q["pdh"], q["pdl"], q["gi"][0], q["gi"][-1] + 1) for q in B])
    def day_exit(ctx, tab, s, px, sp):
        """trig_trade + ปิดที่แท่งสุดท้าย ทีละไม้ เทียบ walk"""
        j = np.array([next(i for i, q in enumerate(tab) if q["a"] <= k < q["fin"] + 1) for k in s]); col = lambda k: np.array([q[k] for q in tab])[j]; day, _t = walk(ctx, s, col("fin"), col("late"), col("R"), px, sp); n = 0
        for i, k in enumerate(s):
            e = int(np.searchsorted(ctx["day"], ctx["day"][k], "right")); y = {a: v[k - 1:e].copy() for a, v in ctx.items()}; y["c"][0], y["sp"][0] = px[i], sp[i]; n += any(abs(D.close_out(y, trig_trade)(e - k + 1, 0, d, col("R")[i])[0] - day[i, z]) > 1e-9 for z, d in enumerate((1, -1)))
        return n
    late = next(q for q in tab if q["late"]); s = np.r_[[q["a"] + 100 for q in tab[:40]], late["a"] + np.arange(20, 180, 10)]; ok(f"exit สิ้นวันตรงกับ trig_trade บนราคาของ DE-1 รวมวันที่จบก่อนเวลา ({len(s)} ไม้ × 2)", day_exit(x, tab, s, x["o"][s], x["sp"][s]) == 0)
    ctx = scene(g, "jump", 160); tab = table(ctx); A = assemble(ctx, tab); T, W, S = tstats(A); i = g.choice(len(A["j"]), 1000); s = A["q"][i] + 1; ok("exit สิ้นวันตรงกับ trig_trade บนโลกที่ spread ถ่าง (1000 ไม้ × 2)", day_exit(ctx, tab, s, ctx["o"][s], ctx["sp"][s]) == 0)
    fin = np.array([q["fin"] for q in tab]); n = 0
    for i in g.choice(len(A["j"]), 800):
        s = int(A["q"][i]) + 1; f = int(fin[A["j"][i]]); k = s + int(np.searchsorted(ctx["tmin"][s:f + 1], ctx["tmin"][s] + HOLD)); y = {a: v[s - 1:f + 1].copy() for a, v in ctx.items()}; y["c"][0], y["sp"][0] = y["o"][1], y["sp"][1]; y["hour"][:] = 0; y["dow"][:] = 1; m = k - s + 1
        if k <= f: y["c"][m] = y["o"][m]; y["hour"][m] = 23
        else: y["hour"][-1] = 23
        n += any(abs(trig_trade(y, len(y["c"]), 0, d, A["R"][i]) - A["two"][i, z]) > 1e-9 for z, d in enumerate((1, -1)))
    ok("exit 2 ชม. ตรงกับ trig_trade ที่ตัดเวลา (800 ไม้ × 2)", n == 0); leak = []
    for cutj, m in ((70, 500), (90, 900), (120, 1100), (140, 1030)):
        cut = tab[cutj]["a"] + m; q = {k: v.copy() for k, v in ctx.items()}; z = g.normal(size=len(q["c"]) - cut - 1) * 3 + 20
        for k in "ohlc": q[k][cut + 1:] += z
        E, (XC, QC), (XG, QG), F, _k = events(ctx, tab); E2, (XC2, _q), (XG2, _r), F2, _k = events(q, table(q)); f = lambda e: sorted(map(tuple, e[e[:, 2] <= cut].tolist())); mc, mg = (QC >= 0) & (QC <= cut), (QG >= 0) & (QG <= cut); same = f(E) == f(E2) and np.array_equal(XC[mc][:, :2], XC2[mc][:, :2]) and np.array_equal(XG[mg], XG2[mg]) and np.array_equal(F[:cutj], F2[:cutj], equal_nan=True) and len(f(E)) < len(E)
        B = assemble(q, table(q)); u, v = A["q"] <= cut, B["q"] <= cut; f = lambda Y, h: sorted(zip(Y["kind"][h].tolist(), Y["q"][h].tolist(), Y["w"][h].tolist())); leak.append(bool(same and f(A, u) == f(B, v)))
    ok(f"เปลี่ยนราคาหลังแท่งสัญญาณ: เหตุการณ์ ทิศ และคะแนนไม่เปลี่ยน {leak}", all(leak)); k = CELLS.index(("E", "วัน")); m = S[k]; y = (A["day"][m, 0] - A["day"][m, 1]) / A["R"][m]; ok("ผลรวมรายวัน = Σ ทิศ × y", np.isclose(T[:, k].sum(), (A["w"][m] * y).sum()) and set(np.unique(A["w"][m])) <= {-1., 1.} and len(CELLS) == T.shape[1] == 14)
    s = A["q"] + 1; tick = {int(q): float(ctx["sp"][r]) + 40 for q, r in zip(A["tmin"], s)}; B = assemble(ctx, tab, tick); z = B["day"] - A["day"]; same = np.array_equal(assemble(ctx, tab, {})["day"], A["day"]); ok("spread จาก tick แรกใช้ตอนเข้าเท่านั้น: long แพงขึ้น 0.40 เมื่อไม่ชน stop · short ไม่เปลี่ยน · ไม่มี tick = ค่าเฉลี่ยของแท่ง", same and np.allclose(z[:, 1], 0) and np.isclose(np.median(z[:, 0]), -40 * PT) and np.array_equal(B["w"], A["w"]))
    P = np.ones(14); P[[0, 1, 6]] = .02, .01, .03; t = np.zeros(14); t[[0, 1, 6]] = 3., -3.2, 2.9; r = reading(A, t, P, S); ok("ตรึงหนึ่ง exit ต่อชนิดตาม p ต่ำสุด พร้อมทิศ", [(q[0], q[1], q[3]) for q in r] == [(0, 1, False), (1, -1, True), (6, 1, True)]); Y = dict(A); m = np.isin(A["kind"], [0, 1]); Y["day"] = A["day"].copy(); Y["day"][m, 0] += .5 * A["R"][m] * A["w"][m]; k1 = versus(Y, "วัน"); Y["day"][A["kind"] == 1, 0] -= .5 * A["R"][A["kind"] == 1] * A["w"][A["kind"] == 1]; ok("A − A5: ผลเท่ากันสองชนิดไม่เปลี่ยนผลต่าง · ผลเฉพาะ A ถูกเห็น", np.isclose(k1, versus(A, "วัน"), atol=.35) and versus(Y, "วัน") > k1 + 3)
    print("  จำนวนต่อชนิด (160 วัน): " + " ".join(f"{a}={int((A['kind'] == i).sum())}" for i, a in enumerate(KIND))); print(f"[ev1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "check" and f: return check(f)
    if m == "world" and len(f) == 4 and f[3] in SCEN: world(f[0], int(f[1]), int(f[2]), f[3]); return 0
    if m == "sum" and f: return total(f)
    if m == "build" and len(f) == 2: build(*f); return 0
    if m == "power" and len(f) == 1: power(f[0]); return 0
    if m == "minutes" and len(f) == 1: minutes(f[0]); return 0
    if m == "test" and len(f) == 1:
        if freeze_line(f[0]) not in open(os.path.join(HERE, "..", "Plan", CARD), encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด EV1-FREEZE ของ code + npz ชุดนี้ใน card"); return 2
        try: out = open(os.path.join(os.path.dirname(os.path.abspath(f[0])), "ev1_test_result.txt"), "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f[0])
        finally: sys.stdout = keep; out.close()
        print(open(out.name, encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
