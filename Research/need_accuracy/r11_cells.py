#!/usr/bin/env python3
"""r11_cells — แผน r11 ร่าง 6: ราคาวิ่งมาแล้วในสภาพหนึ่ง ผลหลังจากนั้นไปต่อหรือกลับ · กติกาตรง 96 ช่อง + ต้นไม้รวมทุกสภาพ 4 ช่อง
usage: r11_cells.py --selftest [base | world | tree | flow] | blind <M1> | test <M1> <โฟลเดอร์ผลใหม่> | layer2 <M1> <โฟลเดอร์ผลของ test>
test และ layer2 ต้องมีใบ Plan/TRELLIS-010_card_PM1_path.md ที่ขึ้น FREEZE มี sha256 ของ code และโฟลเดอร์ผล (ด่าน บันทึกชั้น 1 และชั้น 2 ใช้ของ in2_combo.py) · คำสั่งอื่นหยุด
ตัดสินใจทุก M15 ปิด · หน้าต่าง w = 15 60 240 แท่ง M1 ที่ปิดแล้วและครอบเวลาไม่เกิน 1.2w นาที · เกินนั้น = ข้อมูลไม่ต่อเนื่อง ไม่ตัดสินใจ
v = ความผันผวนต่อนาทีของ 1,440 แท่งก่อนหน้าต่าง · ระยะ = close ท้าย ÷ close ก่อนหน้าต่าง
สภาพ (ขนาด · ทิศ): A tick = log(tick ÷ ปกติของนาทีเดียวกัน) · ทิศของระยะ | B ผันผวน = log(ความผันผวนในหน้าต่าง ÷ v) · ทิศของระยะ | C เรียบ = |ระยะ| ÷ ผลรวม |ก้าว| · ทิศของระยะ
                 D ก้าวใหญ่ = ก้าวใหญ่สุด ÷ ผลรวม |ก้าว| · ทิศของก้าวนั้น | E ไส้ = |ไส้ล่าง − ไส้บน| ÷ (v√w) · ทิศบวกเมื่อไส้ล่างยาวกว่า
                 F ลำดับ = ระยะของหนึ่งในสามท้าย ÷ ผลรวม |ก้าว| นับตามทิศของระยะ (มาก = เร่งตอนท้าย · น้อย = ท้ายสวน) · ทิศของระยะ
A B C F นับเฉพาะเมื่อ |ระยะ| ÷ (v√w) เกินค่ากลางของ 60 วันก่อน (ต้องวิ่งมาแล้วจริง)
กลุ่ม: มาก 20% · มาก 2% · น้อย 20% (ไม่มีใน D E) เทียบ 60 วันก่อนหน้า ไม่รวมวันนี้ → 16 กลุ่ม × 3 หน้าต่าง × ถือ 15 และ 60 นาที = 96 ช่อง · ดูทั้งไปต่อ (g บวก) และกลับ (g ลบ)
ต้นไม้: ค่าจริงของทุกสภาพสามหน้าต่างพร้อมกัน (21 ตัว) หันตามทิศของระยะ 15 นาที จึงสมมาตรขึ้นลง · LightGBM ค่าเดียวกับ IN-2 เรียนปีก่อนหน้า · บังคับครบเฉพาะหน้าต่าง 15 นาที หน้าต่าง 60 และ 240 ที่ข้ามเวลาพักเป็นค่าว่าง (จึงบอกเวลาของวันทางอ้อม) · แรงสุด 5% และ 1% × ถือ 15 และ 60 = 4 ช่อง"""
import hashlib, json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Scripts"))
import in1_path as Q, in2_combo as C
CARD = os.path.join(Q.ROOT, "Plan", "TRELLIS-010_card_PM1_path.md"); SELF = os.path.abspath(__file__)
code_sha = lambda: hashlib.sha256(b"".join(open(f, "rb").read().replace(b"\r\n", b"\n") for f in [SELF] + [os.path.join(Q.HERE, x) for x in C.FILES])).hexdigest()
WS, HOLDS, DAY, BACK, SPAN, SEED = (15, 60, 240), (15, 60), 1440, 60, 1.2, 20261228
PRED, LOW = "ค A tick มาก 20% หน้าต่าง 15 ถือ 15", "ค A tick น้อย 20% หน้าต่าง 15 ถือ 15"          # คำทำนายที่ตรึง: PRED กลับ และกลับมากกว่า LOW


def usual(t, v, back=20, age=40):
    """tick ปกติ = ค่าเฉลี่ยของนาทีเดียวกัน back ครั้งก่อนหน้า ที่เก่าไม่เกิน age วัน"""
    o = np.full(len(t), np.nan); m = t % DAY; k = np.lexsort((t, m)); x, g, u = v[k], m[k], t[k]; s = np.cumsum(np.r_[0., x]); i = np.arange(len(x)); ok = i - back >= np.searchsorted(g, g); j = i[ok]; q = u[j] - u[j - back] <= age * DAY; j = j[q]
    o[k[j]] = (s[j] - s[j - back]) / back; return o


def states(t, P, dec, w, part=20000):
    """→ {ชื่อ: (ขนาด, ทิศ)}, |ระยะ|/(v√w), v · แถวที่ใช้ไม่ได้ = nan · คิดทีละก้อนเพื่อไม่กินหน่วยความจำ"""
    p = np.log(P[:4]); r = np.r_[0., np.diff(p[3])]; s2 = np.cumsum(np.r_[0., r * r]); u = usual(t, P[4]); k = np.searchsorted(t, dec) - 1; out = np.full((len(dec), 11), np.nan); a = k - w + 1
    ok = np.flatnonzero((a >= DAY + 1) & (dec - t[np.maximum(k, 0)] <= Q.SLACK) & (t[np.maximum(k, 0)] - t[np.maximum(a - 1, 0)] <= SPAN * w))
    for i in range(0, len(ok), part):
        q = ok[i:i + part]; J = a[q][:, None] + np.arange(w); R = r[J]; v = np.sqrt((s2[a[q]] - s2[a[q] - DAY]) / DAY); v = np.where(v > 0, v, np.nan); net = R.sum(1); tot = np.abs(R).sum(1); tot = np.where(tot > 0, tot, np.nan); b = R[np.arange(len(q)), np.abs(R).argmax(1)]
        U, T = u[J], P[4][J]; f = np.isfinite(U); tick = np.where(f.mean(1) >= .9, np.log((T * f).sum(1) / np.where(f, U, 0).sum(1).clip(1e-9)), np.nan)
        lo, hi, o, c = p[2][J].min(1), p[1][J].max(1), p[0][J[:, 0]], p[3][J[:, -1]]; wick = (np.minimum(o, c) - lo) - (hi - np.maximum(o, c)); rv = np.sqrt((R * R).mean(1))
        out[q] = np.stack([tick, np.log(np.where(rv > 0, rv, np.nan) / v), np.abs(net) / tot, np.abs(b) / tot, np.abs(wick) / (v * w ** .5), np.abs(net) / (v * w ** .5), np.sign(np.round(net, 12)), np.sign(b), np.sign(np.round(wick, 12)), np.sign(np.round(net, 12)) * R[:, -(w // 3):].sum(1) / tot, v], 1)
    return {n: (out[:, i], out[:, j]) for n, i, j in (("A tick", 0, 6), ("B ผันผวน", 1, 6), ("C เรียบ", 2, 6), ("D ก้าวใหญ่", 3, 7), ("E ไส้", 4, 8), ("F ลำดับ", 9, 6))}, out[:, 5], out[:, 10]


def edge(x, d, qs):
    """เส้นแบ่งของวันนั้นจากค่าใน BACK วันก่อนหน้า (ไม่รวมวันนี้) → (แถว × qs) · วันก่อนหน้าไม่ครบ BACK = nan"""
    o = np.full((len(x), len(qs)), np.nan); u, f = np.unique(d, return_index=True); f = np.r_[f, len(d)]
    for k in range(BACK, len(u)):
        h = x[f[k - BACK]:f[k]]; h = h[np.isfinite(h)]
        if len(h) >= 500: o[f[k]:f[k + 1]] = np.quantile(h, qs)
    return o


def signals(t, P):
    """→ นาทีตัดสินใจ, {ชื่อ: ทิศต่อแถว (0 = ไม่มีเหตุ)}, (ตัวแปรต้นไม้, ทิศ 15 นาที, v) · ไม่ขึ้นกับผลหลังเข้า"""
    dec = Q.bars(t, P, 15)[0]; d = (dec - 1) // DAY; out, X, way, vol = {}, [], None, None
    for w in WS:
        S, dist, v = states(t, P, dec, w); far = dist >= edge(dist, d, [.5])[:, 0]
        if way is None: way, vol = S["A tick"][1], v
        for n, (x, s) in S.items():
            X.append(x if n[0] in "ABCF" else x * s * way); x = np.where(far, x, np.nan) if n[0] in "ABCF" else x; lo, hi, top = edge(x, d, [.2, .8, .98]).T; s = np.nan_to_num(s)
            for g, m in (("มาก 20%", x >= hi), ("มาก 2%", x >= top), ("น้อย 20%", x <= lo)):
                if g[0] == "ม" or n[0] in "ABCF": out[f"ค {n} {g} หน้าต่าง {w}"] = np.where(m, s, 0)
        X.append(dist * S["A tick"][1] * way)
    return dec, out, (np.stack(X, 1).astype(np.float32), way, vol)


def cells(t, P, G, flip=None, plant=None, got=None, tree=True):
    """→ ชื่อช่อง, (วัน × ช่อง), จำนวนไม้, ความแกว่ง · flip = เครื่องหมายต่อวันของผลหลังเข้าเท่านั้น · plant = (ฝั่ง × น้ำหนักต่อแถวตัดสินใจ, g) · got เก็บ far = ระยะที่วิ่งมาใน 15 นาทีของแต่ละไม้ด้วย"""
    dec, sig, (X, way, vol) = G; days = np.unique(t // DAY); names, D, N, S = [], [], [], []; far = np.abs(X[:, 6]) * vol * 15 ** .5
    for hold in HOLDS:
        a, z, r = Q.fills(t, P[0], dec, hold); ok = np.isfinite(r); dd = np.searchsorted(days, a // DAY).clip(0, len(days) - 1); y = r if flip is None else r * flip[dd]; yr = days[dd].astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
        if plant: k = ok & (plant[0] != 0); y = y + plant[1] * plant[0] * np.sqrt((y[k] ** 2).mean())

        def one(m, s):
            want = ok & (s != 0); k = Q.take(a, z, want); assert (a[k] >= dec[k]).all() and (z[k] > a[k]).all(); g = s[k] * y[k]; names.append(m); D.append(np.bincount(dd[k], g, len(days))); N.append(int(k.sum())); S.append(float(np.sqrt((y[k] ** 2).mean())) if k.any() else np.nan)
            if got is not None: got[m] = dict(sig=(a[want], z[want], s[want].astype(int), hold), a=a[k], z=z[k], s=s[k], g=g, yr=yr[k], far=far[k])
        for n, s in sig.items(): one(f"{n} ถือ {hold}", s)
        if not tree: continue
        I = np.flatnonzero(ok & np.isfinite(X[:, :7]).all(1) & (way != 0) & (vol > 0)); x, e, q = X[I], dd[I], yr[I]; u = np.clip(y[I] * way[I] / (vol[I] * hold ** .5), -5, 5).astype(np.float32); W = {p: np.zeros(len(dec)) for p in C.TOPS}
        for Y in np.unique(q)[1:]:                                                                     # เรียนปีก่อนหน้าเท่านั้น แบบเดียวกับ in2_combo.cells
            first = e[q == Y][0]; te = np.flatnonzero((q == Y) | ((q < Y) & (e >= first - BACK))); v = C.tree(x, u, np.flatnonzero(q < Y), te)
            for p in C.TOPS: k = C.strong(v, e[te], first, p); W[p][I[te[k]]] = np.sign(v[k]) * way[I[te[k]]]
        for p in C.TOPS: one(f"ต้นไม้ ถือ {hold} แรงสุด {p:.0%}", W[p])
    return names, np.array(D).T, np.array(N), np.array(S)


def claim(got):
    """คำทำนาย: tick มากแล้วกลับ และกลับมากกว่า tick น้อย · หน่วย = ผลหลังเข้ารวม ÷ ระยะที่วิ่งมารวม (กลับกี่ส่วน) เทียบสองกลุ่มที่แกว่งไม่เท่ากันได้ · ขอบ 95% ทางเดียวแบบรายวัน"""
    lo = min(got[n]["a"].min() for n in (PRED, LOW)) // DAY; hi = max(got[n]["a"].max() for n in (PRED, LOW)) // DAY - lo + 1; R = []
    for n in (PRED, LOW): x = got[n]; y, f = (np.bincount(x["a"] // DAY - lo, x[k], hi) for k in ("g", "far")); r = y.sum() / f.sum(); R.append((r, (y - r * f) / f.sum()))
    (r1, e1), (r2, e2) = R; q = [(m, 1.645 * np.sqrt((e ** 2).sum())) for m, e in ((r1, e1), (r1 - r2, e1 - e2))]
    return ("รอด" if all(m + h < 0 for m, h in q) else "หักล้าง" if any(m - h > 0 for m, h in q) else "ยังบอกไม่ได้"), q


def judge(t, names, D, N, S, rng):
    assert (N > 0).all(), [n for n, k in zip(names, N) if k == 0]                                      # ช่องไม่มีไม้ทำให้ค่าวิกฤตเป็นค่าว่างและ p ผิดทุกช่อง
    g, se, crit, p = Q.judge(D, N, S, rng); yrs = (t[-1] - t[0]) / DAY / 365.25 - np.array([BACK / 252 if n[0] == "ค" else 1. for n in names]); need, year = C.live(N, S, yrs)
    return g, se, crit, p, need, year, [Q.verdict(*x) for x in zip(names, g, crit * se, need, p)]


def wide(t, half, got):
    """spread ตอนเข้าของแต่ละช่อง ÷ ค่าเฉลี่ยของปีและชั่วโมงเดียวกัน · ชั้น 2 คูณ spread ด้วยค่านี้ · ไม่ใช้ทิศ"""
    h = (t // DAY).astype("datetime64[D]").astype("datetime64[Y]").astype(int) * 24 + t // 60 % 24; h -= h.min(); m = np.bincount(h, half) / np.bincount(h).clip(1); r = half / m[h]; return {n: r[np.searchsorted(t, x["a"])].mean() for n, x in got.items()}


def blind(folder):
    t, B = Q.load(folder); P = C.mid(folder, t, B); G = signals(t, P); rng = np.random.default_rng(SEED); nd = len(np.unique(t // DAY)); got = {}; names, D, N, S = cells(t, P, G, flip=rng.integers(0, 2, nd) * 2 - 1, got=got); assert len(names) == 100 and (N > 0).all(), N
    g, se, crit, p, need, year, V = judge(t, names, D, N, S, rng); mde = (crit + Q.Z80) * se; W = wide(t, P[0] - B[0], got); claim(got); yrs = (t[-1] - t[0]) / DAY / 365.25; full = [C.need_n(S[i] * C.PRICE, N[i] / (yrs - (BACK / 252 if n[0] == "ค" else 1.)) * 5, C.COST * W[n]) for i, n in enumerate(names)]; print(f"[SIM-SEARCH 2012–2020] blind · วัน {nd} · ช่อง {len(names)} · ค่าวิกฤต {crit:.2f} · จับได้ไม่เกินเส้นรอด {(mde <= need).sum()} ช่อง")
    for i, n in enumerate(names): print(f"{n} · {N[i]} ไม้ ใน {len(np.unique(got[n]['a'] // DAY))} วัน · แกว่ง {S[i] * 1e4:.1f} bp · เส้นรอด {need[i]:.3f} เส้นกำไรต่อปี {year[i]:.3f} · จับได้ {mde[i]:.3f} · spread ตอนเข้า {W[n]:.2f} เท่าของปกติ เส้นรอดที่ต้นทุนนี้ {full[i]:.3f}")


def late(t, P, x, d):
    """g เมื่อเข้าช้า d นาที ออกเวลาเดิม"""
    u = np.minimum(np.searchsorted(t, x["a"] + d), len(t) - 1); return (x["s"] * (P[0][np.searchsorted(t, x["z"])] / P[0][u] - 1)).mean() / np.sqrt((x["g"] ** 2).mean())


def second(t, P, out):
    """ชั้น 2 ของ in2_combo โดยคูณ spread ด้วยอัตราตอนเข้าของช่องที่เลือก"""
    import in1_system as Y; L = np.load(os.path.join(out, "layer1.npz")); W = json.load(open(os.path.join(out, "wide.json"), encoding="utf-8")); old = Y.spread; k = W[str(L["names"][int(L["pick"])])] if int(L["pick"]) >= 0 else 1.
    start = str(np.datetime64(int(np.unique(t // DAY)[BACK]), "D")) if int(L["pick"]) >= 0 and str(L["names"][int(L["pick"])])[0] == "ค" else "2013-01-01"   # กติกาเทรดได้หลัง 60 วันแรก ต้นไม้หลังปีแรก ตรงกับ judge
    Y.spread = lambda *x: old(*x) * k; print(f"spread ในชั้น 2 คูณ {k:.2f} · ชั้น 2 เริ่ม {start}")
    try: C.layer2(t, P, out, start)
    finally: Y.spread = old


def extra(t, P, got):
    print("รายงานเพิ่มข้างล่างใช้ spread ปกติ ไม่คูณอัตรา spread ของช่อง เลขสุทธิและทุนของช่องที่ spread กว้างจึงดีเกินจริง · ชั้น 2 คูณให้แล้ว")
    for rule in (True, False): C.extra(t, P, {n: x for n, x in got.items() if (n[0] == "ค") == rule}, BACK / 252 if rule else 1.)


def test(t, B, P, out, plant=None):
    """ชั้น 1 → บันทึก → พิมพ์ → ชั้น 2 → รายงานเพิ่ม · ช่องกติกาที่ g ลบถูกกลับเป็นไม้สวนก่อนบันทึก · plant ใช้ใน selftest เท่านั้น"""
    G = signals(t, P); got = {}; names, D, N, S = cells(t, P, G, plant=plant, got=got); g, se, crit, p, need, year, V = judge(t, names, D, N, S, np.random.default_rng(SEED)); said = claim(got); W = wide(t, P[0] - B[0], got); raw = g.copy()
    for i, n in enumerate(names):
        x = got[n]; s = V[i][1]; x.update(sig=(*x["sig"][:2], x["sig"][2] * s, x["sig"][3]), s=x["s"] * s, g=x["g"] * s); g[i] *= s; l1 = late(t, P, x, 1)
        if V[i][0].startswith("ผ่าน") and not plant and l1 < need[i]: V[i] = (f"ยังบอกไม่ได้ (เข้าช้า 1 นาที g {l1:+.3f} ต่ำกว่าเส้นรอด)", s)
    json.dump(W, open(os.path.join(out, "wide.json"), "w", encoding="utf-8"), ensure_ascii=False); json.dump(dict(answer=said[0], value=[[float(m), float(h)] for m, h in said[1]]), open(os.path.join(out, "claim.json"), "w", encoding="utf-8"), ensure_ascii=False); C.store(os.path.join(out, "layer1.npz"), got, (names, g, se, crit, p, need, V, S)); print(f"ช่อง {len(names)} · ค่าวิกฤต {crit:.2f} · คำทำนาย tick: {said[0]} · " + " · ".join(f"{m:+.4f} ± {h:.4f}" for m, h in said[1]))
    for i in np.argsort(p): n = names[i]; print(f"{n} · {N[i]} ไม้ · แกว่ง {S[i] * 1e4:.1f} bp · เส้นรอด {need[i]:.3f} เส้นกำไรต่อปี {year[i]:.3f} · จับได้ {(crit + Q.Z80) * se[i]:.3f} · g {raw[i]:+.3f} [{raw[i] - crit * se[i]:+.3f}, {raw[i] + crit * se[i]:+.3f}] p {p[i]:.4f} · spread {W[n]:.2f} เท่า · {V[i][0]}", flush=True)
    second(t, P, out); extra(t, P, got)


def main(a):
    C.CARD, C.code_sha = CARD, code_sha                                                                # ด่านและตัวบันทึกของ in2_combo ใช้ใบและ sha ของงานนี้
    if len(a) == 2 and a[0] == "blind": return blind(a[1])
    if a[:1] not in (["test"], ["layer2"]) or len(a) != 3 or not os.path.exists(CARD): raise SystemExit(__doc__)
    C.gate(a, open(CARD, encoding="utf-8").read())
    if a[0] == "test": os.makedirs(a[2])
    t, B = Q.load(a[1]); P = C.mid(a[1], t, B); print(f"[SIM-SEARCH 2012–2020] {a[0]} · code {code_sha()}", flush=True)
    if a[0] == "test": return test(t, B, P, a[2])
    second(t, P, a[2]); L = np.load(os.path.join(a[2], "layer1.npz")); extra(t, P, {str(n): {k: L[f"{i}_t_{k}"] for k in ("a", "z", "s", "g", "yr")} for i, n in enumerate(L["names"])})


def world(rng, days=260):
    """ราคาสุ่มไม่มีทิศ: ผันผวนเกาะกลุ่ม หางหนา tick ตามความผันผวน · หยุดเสาร์อาทิตย์ · นาทีหาย 3% และหนึ่งช่วงหายสองชั่วโมงทุก 7 วัน"""
    m = np.arange(60, 1380); day = 15340 + np.arange(days) + 2 * (np.arange(days) // 5); t = (day[:, None] * DAY + m).ravel(); h = np.zeros(days)
    for d in range(1, days): h[d] = .9 * h[d - 1] + .2 * rng.standard_normal()
    s = 2.5e-4 * np.exp(np.repeat(h, len(m)) + .5 * np.sin(np.tile(m, days) / DAY * 2 * np.pi)); q = s[:, None] / 2 * rng.standard_t(4, (len(t), 4)) / 2 ** .5; path = np.cumsum(q.ravel()).reshape(len(t), 4); o = np.r_[0., path[:-1, 3]]; f = np.c_[o, path]
    P = np.vstack([np.round(1500 * np.exp(np.stack([o, f.max(1), f.min(1), path[:, 3]])), 2), rng.poisson(40 * s / 2.5e-4) + 1.]); i = np.arange(len(t)); keep = (rng.random(len(t)) > .03) & ~((i // len(m) % 7 == 3) & (i % len(m) > 600) & (i % len(m) < 720)); return t[keep], P[:, keep]


def direct(t, P, x, e, w):
    """คิดสภาพทุกตัวของเวลาตัดสินใจ e ทีละแถวจากนิยามที่หัวไฟล์ ไม่ใช้ code ส่วนอื่น → {ตัวอักษร: (ขนาด, ทิศ)}"""
    k = np.flatnonzero(t < e)[-w - 1:]; c = np.log(P[3][k]); r = np.diff(c); q = k[1:]; b = np.log(P[3][np.arange(k[0] - DAY, k[0] + 1)]); v = np.sqrt((np.diff(b) ** 2).mean()); net, tot = c[-1] - c[0], np.abs(r).sum(); s = np.sign(np.round(net, 12)); B = r[np.abs(r).argmax()]
    T = [(P[4][i], x[i]) for i in q if np.isfinite(x[i])]; o, z, hi, lo = np.log(P[0][q[0]]), c[-1], np.log(P[1][q].max()), np.log(P[2][q].min()); K = (min(o, z) - lo) - (hi - max(o, z))
    return dict(A=(np.log(sum(i for i, _ in T) / sum(j for _, j in T)) if T else np.nan, s), B=(np.log(np.sqrt((r ** 2).mean()) / v), s), C=(abs(net) / tot, s), D=(abs(B) / tot, np.sign(B)), E=(abs(K) / v / w ** .5, np.sign(np.round(K, 12))), F=(s * (c[-1] - c[-1 - w // 3]) / tot, s)), abs(net) / v / w ** .5


def base():
    rng = np.random.default_rng(7); t, P = world(rng); G = signals(t, P); dec, sig, (X, way, _) = G; assert len(sig) == 48 and X.shape[1] == 21; d = (dec - 1) // DAY; x = P[4]; u = usual(t, x)
    for i in rng.choice(np.flatnonzero(np.isfinite(u)), 100): j = np.flatnonzero(t[:i] % DAY == t[i] % DAY)[-20:]; assert t[i] - t[j[0]] <= 40 * DAY and np.isclose(u[i], x[j].mean())
    seen = set()
    for w in WS:
        S, dist, _ = states(t, P, dec, w); ok = np.flatnonzero(np.isfinite(dist)); assert len(ok) > 1000; far = dist >= [np.nanmedian(dist[(d < q) & (d >= np.unique(d)[max(0, np.searchsorted(np.unique(d), q) - BACK)])]) if np.searchsorted(np.unique(d), q) >= BACK else np.nan for q in d]
        for i in rng.choice(ok, 60):                                                                   # ค่าและทิศของทุกสภาพตรงกับคิดตรง หน้าต่างไม่ครอบช่วงที่หาย
            k = np.flatnonzero(t < dec[i])[-w - 1:]; assert t[k[-1]] - t[k[0]] <= SPAN * w; R, z = direct(t, P, u, dec[i], w); assert np.isclose(z, dist[i])
            for n, (v, s) in S.items(): assert np.isnan(v[i]) or (np.isclose(v[i], R[n[0]][0]) and s[i] == R[n[0]][1]), (n, w, v[i], s[i], R[n[0]])
        for n, (v, s) in S.items():                                                                    # กลุ่มมากและน้อยตรงกับคิดตรง: 60 วันก่อนหน้า ไม่รวมวันนี้
            v = np.where(far, v, np.nan) if n[0] in "ABCF" else v
            for q in rng.choice(np.unique(d)[BACK + 5:], 3):
                h = v[(d < q) & (d >= np.unique(d)[np.searchsorted(np.unique(d), q) - BACK])]; h = h[np.isfinite(h)]; m = d == q
                if len(h) < 500: continue
                for g, c in (("มาก 20%", v[m] >= np.quantile(h, .8)), ("มาก 2%", v[m] >= np.quantile(h, .98)), ("น้อย 20%", v[m] <= np.quantile(h, .2))):
                    if (y := f"ค {n} {g} หน้าต่าง {w}") in sig: assert (sig[y][m] == np.where(c, np.nan_to_num(s[m]), 0)).all(), y; seen.add(y)
    assert len(seen) == 48, set(sig) - seen
    big = P.copy(); big[:4] = 1500 ** 2 / P[[0, 2, 1, 3]]; H = signals(t, big); diff = max((sig[n] != -H[1][n]).mean() for n in sig); k = np.isfinite(X).all(1) & (way != 0); assert diff < .001 and np.allclose(X[k], H[2][0][k], atol=1e-4) and (way[k] == -H[2][1][k]).all(), diff   # กลับราคา: ทุกสัญญาณกลับฝั่ง ตัวแปรต้นไม้เท่าเดิม
    for q, h in ((150, 480), (190, 700), (230, 1000)):                                                 # ไม่ใช้อนาคต: ตัดกลางวันหลายจุด
        cut = np.searchsorted(t, np.unique(t // DAY)[q] * DAY + h); d2, s2, (x2, _, _) = signals(t[:cut], P[:, :cut]); m = np.flatnonzero(d2 <= t[cut - 1]); assert all((s2[n][m] == sig[n][m]).all() for n in sig) and np.allclose(x2[m], X[m], equal_nan=True), q
    flat = P.copy(); flat[:4, 60000:60400] = flat[3, 60000]; signals(t, flat)
    nd = len(np.unique(t // DAY)); a = cells(t, P, G, tree=False); b = cells(t, P, G, flip=-np.ones(nd), tree=False); assert np.allclose(a[1], -b[1]) and (a[2] == b[2]).all() and np.allclose(a[3], b[3])   # กลับเครื่องหมายเฉพาะผล
    hi, lo = sig[PRED[:-7]], sig[LOW[:-7]]; assert PRED[:-7] + " ถือ 15" == PRED
    far = np.nan_to_num(np.abs(X[:, 6]) * G[2][2]); far = far / far[(hi + lo) != 0].mean()              # กลับ "ส่วนเท่ากันของที่วิ่งมา" ทั้งสองกลุ่ม แม้กลุ่ม tick มากแกว่งกว่า
    for w, g, word in ((hi * far, .6, "หักล้าง"), (hi * far, -.6, "รอด"), ((hi + lo) * far, -.6, "ยังบอกไม่ได้")):
        got = {}; n, D, N, S = cells(t, P, G, plant=(w, g), got=got, tree=False); r = judge(t, n, D, N, S, np.random.default_rng(1)); i = n.index(PRED); c = claim(got); print("ฝัง", g, c); assert r[3][i] <= .05 and r[6][i][1] == np.sign(g) and c[0] == word, (r[0][i], r[6][i], c)
    got = {}; cells(t, P, G, got=got, tree=False); h = np.ones(len(t)); assert all(np.isclose(v, 1) for v in wide(t, h, got).values()); h[np.searchsorted(t, got[PRED]["a"])] = 3; assert wide(t, h, got)[PRED] > 2
    print("base PASS · ช่องกติกา", len(a[0]), "· ไม้ต่ำสุด", a[2].min())


def fresh():
    hit = live = 0
    for k in range(60):                                                                                # ราคาสุ่มใหม่ทุกโลก ไม่กลับเครื่องหมาย
        t, P = world(np.random.default_rng([9, k]), 160); got = {}; n, D, N, S = cells(t, P, signals(t, P), got=got, tree=False); q = N > 0; hit += (Q.judge(D[:, q], N[q], S[q], np.random.default_rng(k))[3] <= .05).any(); live += claim(got)[0] == "รอด"
    print("world: สัญญาณปลอม", hit, "จาก 60 · คำทำนายรอดทั้งที่ไม่มีผล", live); assert hit <= 8 and live <= 8


def trees():
    t, P = world(np.random.default_rng(3), 900); G = signals(t, P); X, way = G[2][0], G[2][1]; use = np.isfinite(X[:, :7]).all(1); hr = G[0] // 60 % 24; assert use[(hr >= 2) & (hr <= 4)].mean() > .5; both = np.where((X[:, 0] > np.nanquantile(X[:, 0], .6)) & (X[:, 4] < 0) & (way != 0), -way, 0); print("ฝังเฉพาะเมื่อสองสภาพเกิดพร้อมกัน", f"{(both != 0).mean():.1%} ของแถว")   # tick มากและไส้ต้านทิศวิ่ง → กลับ
    for g in (0, .2, .4):
        n, D, N, S = cells(t, P, G, plant=(both, g) if g else None); r = judge(t, n, D, N, S, np.random.default_rng(1)); i = [k for k, x in enumerate(n) if x[0] == "ต"]; j = [k for k, x in enumerate(n) if x[0] == "ค"]; print(f"ฝัง {g}: ต้นไม้ g " + " ".join(f"{r[0][k]:+.3f}(p {r[3][k]:.3f})" for k in i) + f" · กติกาเดี่ยวดีสุด |g| {np.abs(r[0][j]).max():.3f}")
        if g == .4: assert r[3][i].min() <= .05 and r[0][i].max() > .1
        if g == 0: assert r[3][i].min() > .01
    print("tree PASS")


def flow():
    """คำสั่ง test และ layer2 ตั้งแต่ด่านถึงรายงาน บนราคาสุ่ม"""
    global CARD
    import contextlib, io, shutil, tempfile
    t, P = world(np.random.default_rng(3), 700); G = signals(t, P); way = -G[1][PRED[:-7]]; keep = Q.load, C.mid, CARD, C.CARD, C.code_sha
    with tempfile.TemporaryDirectory() as d:
        a, b, c = (os.path.join(d, x) for x in "abc"); CARD = os.path.join(d, "card.md"); Q.load = lambda p: (t, P - np.array([[.1]] * 4 + [[0]])); C.mid = lambda p, t, B: P; txt = "**สถานะ:** FREEZE\n" + code_sha() + "".join(f"\n**โฟลเดอร์ผล:** `{x}`" for x in (a, b, c))
        for q, k in ((["test", "x", a], None), (["test", "x", a], txt.replace("FREEZE", "DRAFT")), (["test", "x", a], txt.replace(code_sha(), "")), (["test", "x", a + "2"], txt), (["layer2", "x", a], txt), (["tset", "x", a], txt), (["test", "x"], txt)):
            if k: open(CARD, "w", encoding="utf-8").write(k)
            try: main(q)
            except SystemExit: continue
            raise AssertionError(q)
        C.CARD, C.code_sha = CARD, code_sha; os.makedirs(a); h = io.StringIO()
        with contextlib.redirect_stdout(h): test(t, P - np.array([[.1]] * 4 + [[0]]), P, a, plant=(way, .8))
        o = h.getvalue(); L = np.load(os.path.join(a, "layer1.npz")); n = str(L["names"][int(L["pick"])]); i = int(L["pick"]); assert int(L["passed"]) > 0 and L["g"][i] > 0 and "spread ในชั้น 2 คูณ 1.00" in o and "(1) อยู่รอด" in o and o.count("รายปี g") == 100, o[-3000:]
        j = [str(x) for x in L["names"]].index(PRED); x = L[f"{j}_side"]; q = np.searchsorted(G[0], L[f"{j}_a"], "right") - 1; assert (x == -np.sign(G[1][PRED[:-7]][q])).all()   # ฝังให้กลับ → บันทึกเป็นไม้สวน
        assert "\n2012-" in open(os.path.join(a, "sys", "trades.csv")).read() and "ชั้น 2 เริ่ม 2012-03" in o, o[:400]   # ไม้ปีแรกของกติกาต้องถูกนับในชั้น 2
        os.makedirs(b); [shutil.copy(os.path.join(a, f), b) for f in ("layer1.npz", "wide.json")]
        with contextlib.redirect_stdout(io.StringIO()) as h: main(["layer2", "x", b])
        assert open(os.path.join(a, "sys", "trades.csv")).read() == open(os.path.join(b, "sys", "trades.csv")).read() and o.endswith(h.getvalue()[h.getvalue().index("ต้นทุนที่ใช้ตัดสิน"):])
        for q in (a, c):
            if q == c:                                                                              # ผลอยู่ในราคาของนาทีที่เข้านาทีเดียว: ช่องคำทำนายถึงเส้น แต่เข้าช้า 1 นาทีแล้วหาย จึงต้องไม่ผ่าน และชั้น 2 ต้องจบแบบไม่มีช่อง
                P2 = P.copy(); s = G[1][PRED[:-7]]; e, _, r = Q.fills(t, P[0], G[0], 15); k = np.isfinite(r) & (s != 0); P2[0][np.searchsorted(t, e[k])] *= 1 - .0015 * s[k]; C.mid = lambda p, t, B: P2; h = io.StringIO()
                with contextlib.redirect_stdout(h): main(["test", "x", c])
                o = h.getvalue(); L = np.load(os.path.join(c, "layer1.npz")); i = [str(x) for x in L["names"]].index(PRED); assert int(L["pick"]) == -1 and L["g"][i] > L["need"][i] and "เข้าช้า 1 นาที g" in str(L["verdict"][i]) and "ไม่มีช่องผ่านชั้น 1" in o and os.path.exists(os.path.join(c, "claim.json")), (str(L["verdict"][i]), o[-1500:])
                with contextlib.redirect_stdout(io.StringIO()) as h: main(["layer2", "x", c])
                assert o.endswith(h.getvalue()[h.getvalue().index("รายงานเพิ่มข้างล่าง"):])
            try: main(["test", "x", q])
            except SystemExit: continue
            raise AssertionError("เปิดผลซ้ำได้")
    Q.load, C.mid, CARD, C.CARD, C.code_sha = keep; print("flow PASS · ช่องที่เลือก", n)


if __name__ == "__main__":
    a = sys.argv[1:]; T = dict(base=base, world=fresh, tree=trees, flow=flow)
    if a[:1] == ["--selftest"] and len(a) <= 2 and set(a[1:]) <= set(T): [f() for n, f in T.items() if a[1:] in ([], [n])]; print("SELFTEST PASS", *(a[1:] or T))
    else: main(a)
