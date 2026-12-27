#!/usr/bin/env python3
"""r13_open — ใบ MA-1: เปิดผลครั้งเดียวของ 108 ช่อง = r11_cells 100 ช่อง (สภาพของการวิ่ง 96 + ต้นไม้ 4) และ r12_cells 8 ช่อง (ขึ้นต้น "วิธี") · นิยามช่องอยู่ในสองไฟล์นั้น ไฟล์นี้รวมช่อง ตัดสินด้วยค่าวิกฤตเดียว และบันทึก
usage: r13_open.py --selftest | blind <M1> <fx.npz> | fa <M1> <fx.npz> <จำนวนโลก> <seed> [all] | test <M1> <fx.npz> <โฟลเดอร์ผล> | layer2 <M1> <fx.npz> <โฟลเดอร์ผล>
test: ด่าน → อ่านข้อมูล → สร้างโฟลเดอร์ → พิมพ์หัว → คำนวณทิศ → layer1.npz → พิมพ์ชั้น 1 → ชั้น 2 · ล้มก่อนพิมพ์หัว = ยังไม่คำนวณทิศ
blind และ fa สุ่มเครื่องหมายผลทั้งวันพร้อมกันทุกตลาดก่อนเรียน จึงไม่เห็นทิศจริง · fa = ส่วน 100 ช่องของ r11 บนเครื่องหมายชุดเดียวกับ r12_cells.py fa ที่ seed เดียวกัน · all = ครบ 108 ช่อง"""
import contextlib, hashlib, io, itertools, json, os, shutil, sys, tempfile, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r12_cells as X, r11_cells as R
C, Q, DAY, TAG, SEED = X.C, X.Q, X.DAY, "วิธี ", 20261229
CARD = os.path.join(Q.ROOT, "Plan", "TRELLIS-010_card_MA1_math.md")


def code_sha(): return hashlib.sha256(X.code_sha().encode() + open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")).hexdigest()


rule = lambda n: n[0] == "ค"                                                                        # 96 ช่องกติกาของ r11 ดูทั้งสองฝั่ง ที่เหลือเรียนฝั่งมาแล้ว
gap = lambda n: R.BACK / 252 if rule(n) else 2. if "สูตร" in n else 1.                               # ปีแรกๆ ที่ช่องยังเทรดไม่ได้


def start(n, t): return str(np.datetime64(int(np.unique(t // DAY)[R.BACK]), "D")) if rule(n) else "2014-01-01" if "สูตร" in n else "2013-01-01"


def cells(t, P, Ms, flip=None, log=None, always=False):
    """→ {ช่อง: ไม้} ครบ 108 ช่อง, {ช่องของ r12: ไม้ของเส้นเทียบ} · flip = (เครื่องหมายต่อวันปฏิทิน, วันแรก)"""
    got = {}; R.cells(t, P, R.signals(t, P), flip=None if flip is None else flip[0][np.unique(t // DAY) - flip[1]], got=got); a, b = X.cells(Ms if flip is None else [X.flipped(m, *flip) for m in Ms], log=log, always=always)
    got |= {TAG + n: x for n, x in a.items()}; assert len(got) == 108, len(got); return got, {TAG + n: x for n, x in b.items()}


def judge(t, got, rng):
    """→ จำนวนไม้, ความแกว่ง, g, se, ค่าวิกฤตร่วม, p, เส้นรอด, คำตัดสิน · ช่องไม่มีไม้ตัดก่อนคิดค่าวิกฤต"""
    days = np.unique(t // DAY); names = list(got); m = len(names); N = np.array([len(x["g"]) for x in got.values()]); ok = N > 0; S = np.array([np.sqrt((x["g"] ** 2).mean()) if len(x["g"]) else np.nan for x in got.values()]); g, se, need = (np.full(m, np.nan) for _ in range(3)); p = np.ones(m)
    D = np.stack([np.bincount(np.searchsorted(days, x["a"] // DAY), x["g"], len(days)) for x, k in zip(got.values(), ok) if k], 1); g[ok], se[ok], crit, p[ok] = Q.judge(D, N[ok], S[ok], rng); need[ok] = C.live(N[ok], S[ok], (t[-1] - t[0]) / DAY / 365.25 - np.array([gap(n) for n in names])[ok])[0]
    return N, S, g, se, crit, p, need, [Q.verdict(n, g[i], crit * se[i], need[i], p[i]) if ok[i] else ("ยังบอกไม่ได้ (ไม่มีไม้)", 1) for i, n in enumerate(names)]


def result(V, mde, need):
    """ผลชั้น 1 ของใบ · ช่องที่จับผลขนาดเท่าเส้นไม่ได้ไม่ใช้ตัดสินว่าไม่ผ่าน แต่ถ้าผ่านก็นับ"""
    see = [bool(a <= b) for a, b in zip(mde, need)]
    if any(v.startswith("ผ่าน") for v in V): return "มีช่องผ่านชั้น 1 → ตัดสินที่ชั้น 2"
    return "ไม่ผ่าน (ปิดครบทุกช่องที่จับได้)" if any(see) and all(v.startswith("ปิด") for v, s in zip(V, see) if s) else "ยังบอกไม่ได้"


def second(t, P, out):
    """ชั้น 2 ของ in2_combo · spread คูณอัตราตอนเข้าของช่องที่เลือก"""
    import in1_system as Y; L = np.load(os.path.join(out, "layer1.npz")); i = int(L["pick"]); old = Y.spread; n = str(L["names"][i]) if i >= 0 else ""; k = json.load(open(os.path.join(out, "wide.json"), encoding="utf-8"))[n] if n else 1.; s = start(n, t) if n else "2013-01-01"; print(f"ช่องที่เลือก: {n or 'ไม่มี'} · spread ในชั้น 2 คูณ {k:.2f} · ชั้น 2 เริ่ม {s}")
    Y.spread = lambda *x: old(*x) * k
    try: C.layer2(t, P, out, s)
    finally: Y.spread = old


def extra(t, P, got):
    print("รายงานเพิ่มข้างล่างใช้ spread ปกติ ไม่คูณอัตราของช่อง เลขสุทธิจึงดีเกินจริงเมื่อ spread ตอนเข้ากว้าง · ไม่ใช้เลือกช่อง")
    for w in sorted({gap(n) for n in got}):
        q = {n: x for n, x in got.items() if gap(n) == w and len(x["g"])}
        if q: C.extra(t, P, q, w)


def test(t, B, P, Ms, out):
    log = []; got, ref = cells(t, P, Ms, log=log); names = list(got); N, S, g, se, crit, p, need, V = judge(t, got, np.random.default_rng(SEED)); said = R.claim(got); raw, mde = g.copy(), (crit + Q.Z80) * se; one = []
    for i, (n, x) in enumerate(got.items()):
        s = V[i][1]; x.update(sig=(*x["sig"][:2], x["sig"][2] * s, x["sig"][3]), s=x["s"] * s, g=x["g"] * s); g[i] *= s; one.append(R.late(t, P, x, 1) if N[i] else np.nan)
        if V[i][0].startswith("ผ่าน") and not one[i] >= need[i]: V[i] = (f"ยังบอกไม่ได้ (เข้าช้า 1 นาที g {one[i]:+.3f} ต่ำกว่าเส้นรอด)", s)
    W = {n: float(v) for n, v in R.wide(t, P[0] - B[0], {n: x for n, x in got.items() if len(x["g"])}).items()}; more = {n: X.more(got[n], y) for n, y in ref.items()}; why = {n: {w: X.cause(Ms[0], got[n], w) for w in X.HOLDS} for n in ref if "สูตร" in n}; gain = {n: more[n][0] == "รอด" and bool(X.found(p[names.index(n)], g[names.index(n)])) for n in ref}
    json.dump(W, open(os.path.join(out, "wide.json"), "w", encoding="utf-8"), ensure_ascii=False); f = lambda v: [v[0], *map(float, v[1:])]; json.dump(dict(tick=dict(answer=said[0], value=[[float(a), float(b)] for a, b in said[1]]), more={n: f(v) for n, v in more.items()}, gain=gain, cause={n: {str(w): f(v) for w, v in q.items()} for n, q in why.items()}, formula=[[x[0], x[1], bool(x[2]), x[3]] for x in log]), open(os.path.join(out, "claim.json"), "w", encoding="utf-8"), ensure_ascii=False)
    C.store(os.path.join(out, "layer1.npz"), got, (names, g, se, crit, p, need, V, S)); see = mde <= need; print(f"ช่อง {len(names)} · ค่าวิกฤต {crit:.2f} · จับได้ถึงเส้นรอด {see.sum()} ช่อง · ปิด {sum(v[0].startswith('ปิด') for v in V)} ช่อง · จับไม่ได้: {[n for n, k in zip(names, see) if not k]}\nผลชั้น 1 ของใบ: {result([v[0] for v in V], mde, need)}\nคำทำนาย tick: {said[0]} · " + " · ".join(f"{a:+.4f} ± {b:.4f}" for a, b in said[1]))
    for i in np.argsort(p, kind="stable"): n = names[i]; print(f"{n} · {N[i]} ไม้ · แกว่ง {S[i] * 1e4:.1f} bp · เส้นรอด {need[i]:.3f} · จับได้ {mde[i]:.3f} · g {raw[i]:+.3f} [{raw[i] - crit * se[i]:+.3f}, {raw[i] + crit * se[i]:+.3f}] p {p[i]:.4f} · เข้าช้า 1 นาที {one[i]:+.3f} · spread {W.get(n, np.nan):.2f} เท่า · {V[i][0]}", flush=True)
    for n, v in more.items(): print(f"เทียบเส้นเทียบ {n}: {v[0]} ({v[1]:+.3f} ± {v[2]:.3f}) · วิธีเพิ่มแรงได้จริง: {'ใช่' if gain[n] else 'ยังพูดไม่ได้'} (หนึ่งใน 8 ครั้งที่เทียบ)" + "".join(f" · เหตุก้าว {w}: {q[0]} (ไม้สวน {q[3]:.0%})" for w, q in why.get(n, {}).items()))
    for x in log: print(f"สูตรถือ {x[0]} ปี {x[1]}: {x[3]}")
    second(t, P, out); extra(t, P, got)


def blind(folder, fx):
    t, B, P, Ms = X.load(folder, fx); rng = np.random.default_rng(SEED); got, _ = cells(t, P, Ms, X.signs(Ms, rng), always=True); N, S, g, se, crit, p, need, V = judge(t, got, rng); mde = (crit + Q.Z80) * se; W = R.wide(t, P[0] - B[0], got); see = mde <= need
    print(f"[SIM-SEARCH 2012–2020] blind · code {code_sha()} · ช่อง {len(got)} · ค่าวิกฤตร่วม {crit:.2f} · จับได้ไม่เกินเส้นรอด {see.sum()} ช่อง · ส่วน r11 {see[:100].sum()}/100 · ส่วน r12 {see[100:].sum()}/8")
    for i, n in enumerate(got): print(f"{n} · {N[i]} ไม้ · แกว่ง {S[i] * 1e4:.1f} bp · เส้นรอด {need[i]:.3f} · จับได้ {mde[i]:.3f} · spread ตอนเข้า {W[n]:.2f} เท่า")


def fa(folder, fx, n, seed, whole=False):
    what = "ใบรวม 108 ช่อง" if whole else "ส่วน r11 100 ช่อง"; print(f"[SIM-SEARCH 2012–2020] fa {what} · code {code_sha()} · seed {seed}", flush=True); t, B, P, Ms = X.load(folder, fx); G = None if whole else R.signals(t, P); u = np.unique(t // DAY); hit = 0
    for k in range(n): t0 = time.time(); rng = np.random.default_rng([seed, k]); f, lo = X.signs(Ms, rng); got = cells(t, P, Ms, (f, lo))[0] if whole else {}; whole or R.cells(t, P, G, flip=f[u - lo], got=got); _, _, g, _, crit, p, _, _ = judge(t, got, rng); bad = [c for c, q, v in zip(got, p, g) if q <= .05 and (rule(c) or v > 0)]; hit += bool(bad); print(f"โลก {k}: ค่าวิกฤต {crit:.2f} · p ต่ำสุด {p.min():.4f} · {bad} · {time.time() - t0:.0f} วินาที", flush=True)
    print(f"สรุป สัญญาณปลอม{what} {hit}/{n}")


def main(a):
    if len(a) == 3 and a[0] == "blind": return blind(*a[1:])
    if a[:1] == ["fa"] and (len(a) == 5 or len(a) == 6 and a[5] == "all"): return fa(a[1], a[2], int(a[3]), int(a[4]), len(a) == 6)
    if a[:1] not in (["test"], ["layer2"]) or len(a) != 4 or not os.path.exists(CARD): raise SystemExit(__doc__)
    C.CARD, C.code_sha = CARD, code_sha; mode, folder, fx, out = a; C.gate([mode, folder, out], open(CARD, encoding="utf-8").read()); t, B, P, Ms = X.load(folder, fx)
    if mode == "test": os.makedirs(out)
    print(f"[SIM-SEARCH 2012–2020] {mode} · code {code_sha()}", flush=True)
    if mode == "test": return test(t, B, P, Ms, out)
    second(t, P, out); L = np.load(os.path.join(out, "layer1.npz")); extra(t, P, {str(n): {k: L[f"{i}_t_{k}"] for k in ("a", "z", "s", "g", "yr")} for i, n in enumerate(L["names"])})


def selftest():
    """การรวมช่องตรงกับสองไฟล์ต้นทาง · ผลของใบครบทุกกรณี · ด่าน ลำดับ ชั้น 1 ชั้น 2 และรันต่อ · blind และ fa ไม่พิมพ์ทิศ · บนราคาสุ่ม"""
    global CARD, cells
    keep = CARD, X.load, X.POP, X.GEN, cells, C.CARD, C.code_sha, R.late; X.POP, X.GEN = 40, 4; Ms = X.world(np.random.default_rng(21), 900); t = Ms[0]["t"]; P = R.world(np.random.default_rng(21), 900)[1]; B = P - np.array([[.1]] * 4 + [[0]]); assert np.allclose(np.log(P[3]), Ms[0]["c"]); data = t, B, P, Ms; X.load = lambda *q: data
    G, ref = cells(t, P, Ms, always=True); names = list(G); J = judge(t, G, np.random.default_rng(1)); own = {}; r11 = R.cells(t, P, R.signals(t, P), got=own); a = R.judge(t, *r11, np.random.default_rng(1)); b = X.judge(Ms[0], {n[len(TAG):]: G[n] for n in names[100:]}, np.random.default_rng(1))
    assert names[:100] == r11[0] and all(n.startswith(TAG) for n in names[100:]) and sum(map(rule, names)) == 96                                 # รวมแล้วเลขต่อช่องเท่าต้นทาง เปลี่ยนเฉพาะค่าวิกฤต
    assert np.allclose(J[2], np.r_[a[0], b[2]]) and np.allclose(J[3], np.r_[a[1], b[3]]) and np.allclose(J[6], np.r_[a[4], b[6]]) and J[4] >= max(a[2], b[4]) - 1e-6, (J[4], a[2], b[4]); print("ค่าวิกฤต ร่วม r11 r12:", *(round(float(x), 2) for x in (J[4], a[2], b[4])))
    f, lo = X.signs(Ms, np.random.default_rng(5)); H, _ = cells(t, P, Ms, (f, lo), always=True); raw = lambda x: P[0][np.searchsorted(t, x["z"])] / P[0][np.searchsorted(t, x["a"])] - 1; assert all(np.allclose(H[n]["g"], G[n]["g"] * f[G[n]["a"] // DAY - lo]) for n in names if rule(n)) and all(np.allclose(x["g"], x["s"] * raw(x) * f[x["a"] // DAY - lo]) for x in (H[n] for n in names[:100])) and all(np.allclose(x["g"], x["s"] * Ms[0]["r"][x["sig"][3]][x["row"]] * f[x["a"] // DAY - lo]) for x in (H[n] for n in names[100:]))   # ทั้งสองส่วนกลับเครื่องหมายด้วยวันเดียวกัน · ต้นไม้เรียนใหม่ จำนวนไม้จึงเปลี่ยน เทียบกับราคาตรง
    neg = {n: dict(x, g=-np.abs(x["g"])) for n, x in G.items()}; v = judge(t, neg, np.random.default_rng(1))[7]; assert all((q[1] == -1) == rule(n) and q[0].startswith("ผ่าน") == rule(n) for n, q in zip(names, v))   # ขาดทุนทุกไม้: ช่องกติกาสวนได้ ช่องที่เรียนฝั่งแล้วไม่ผ่าน
    none = dict(G); none[names[-1]] = {k: (q[:0] if isinstance(q, np.ndarray) else q) for k, q in G[names[-1]].items()}; v = judge(t, none, np.random.default_rng(1)); assert v[5][-1] == 1 and v[7][-1][0].startswith("ยังบอกไม่ได้") and np.isfinite(v[4])
    for q in itertools.product(("ผ่านชั้น 1 · มีสัญญาณ", "ปิด", "ปิด · มีสัญญาณ", "ยังบอกไม่ได้"), (.1, .3, np.nan), repeat=3):                       # ทุกกรณีของสามช่อง เส้นรอด 0.2
        w, m = q[::2], q[1::2]; o = result(w, m, [.2] * 3); eye = [x for x, k in zip(w, m) if k == .1]; assert o == ("มีช่องผ่านชั้น 1 → ตัดสินที่ชั้น 2" if "ผ่านชั้น 1 · มีสัญญาณ" in w else "ไม่ผ่าน (ปิดครบทุกช่องที่จับได้)" if eye and "ยังบอกไม่ได้" not in eye else "ยังบอกไม่ได้"), q
    mode = {}; NEW, OLD = TAG + "ก ทางเดิน 60 ถือ 15", R.PRED; real = cells

    def fake(*q, **k):                                                                                 # ยกผลของช่องเดียวขึ้นหรือลง เพื่อเดินทางที่ช่องผ่าน
        got = {n: dict(x) for n, x in G.items()}; x = got[mode["cell"]]; x["g"] = x["g"] + mode["k"] * np.sqrt((x["g"] ** 2).mean()); return got, {n: dict(x) for n, x in ref.items()}

    def run(q):
        h = io.StringIO()
        with contextlib.redirect_stdout(h): main(q)
        return h.getvalue()
    cells = fake; at = lambda n, o: next(q for q in o.splitlines() if q.startswith(n + " · ")); f = lambda x: open(os.path.join(x, "sys", "trades.csv")).read()
    with tempfile.TemporaryDirectory() as d:
        A = {x: os.path.join(d, x) for x in "abcefg"}; CARD = os.path.join(d, "card.md"); txt = "**สถานะ:** FREEZE\n" + code_sha() + "".join(f"\n**โฟลเดอร์ผล:** `{x}`" for x in A.values()); o1 = ["test", "x", "y", A["a"]]
        for q, k in ((o1, None), (o1, txt.replace("FREEZE", "DRAFT")), (o1, txt.replace(code_sha(), X.code_sha())), (o1[:3] + [A["a"] + "2"], txt), (["layer2"] + o1[1:], txt), (["tset"] + o1[1:], txt), (o1[:2] + o1[3:], txt)):
            if k: open(CARD, "w", encoding="utf-8").write(k)
            try: run(q)
            except SystemExit: assert not os.path.exists(A["a"]); continue
            raise AssertionError(q)

        def broken(*q): raise OSError("อ่านไม่ได้")
        X.load = broken
        try: run(o1); raise AssertionError
        except OSError: assert not os.path.exists(A["a"])                                              # อ่านข้อมูลล้มต้องไม่ทิ้งโฟลเดอร์ จึงรันใหม่ได้
        X.load = lambda *q: data; R.late = lambda *q: .9
        for x, y, cell, k, day in (("a", "b", NEW, .8, "2013-01-01"), ("c", "e", OLD, -.8, start(OLD, t))):   # ช่องเรียนฝั่งแล้วแรงบวก · ช่องกติกาแรงลบ = เทรดสวน
            mode.update(cell=cell, k=k); o = run(["test", "x", "y", A[x]]); L = np.load(os.path.join(A[x], "layer1.npz")); i = int(L["pick"]); j = names.index(cell); assert i == j and str(L["code"]) == code_sha() and len(L["names"]) == 108 and "ผ่านชั้น 1" in at(cell, o) and "→ ตัดสินที่ชั้น 2" in o and "(1) อยู่รอด" in o and f"ชั้น 2 เริ่ม {day}" in o and L["g"][i] > 0, o[-3000:]
            assert (L[f"{j}_t_s"] == np.sign(k) * G[cell]["s"]).all() and (L[f"{j}_side"] == np.sign(k) * G[cell]["sig"][2]).all() and o.index("[SIM-SEARCH") < o.index("ค่าวิกฤต") < o.index("ช่องที่เลือก"); os.makedirs(A[y]); [shutil.copy(os.path.join(A[x], z), A[y]) for z in ("layer1.npz", "wide.json")]; r = run(["layer2", "x", "y", A[y]]); assert f(A[x]) == f(A[y]) and o.endswith(r[r.index("ช่องที่เลือก"):])
        R.late = keep[7]; mode.update(cell=NEW, k=.8); o = run(["test", "x", "y", A["f"]]); L = np.load(os.path.join(A["f"], "layer1.npz")); assert int(L["pick"]) == -1 and "เข้าช้า 1 นาที g" in str(L["verdict"][names.index(NEW)]) and "ไม่มีช่องผ่านชั้น 1" in o, o[-1500:]   # ผลที่ยกอยู่ในตัวเลขไม้ ไม่อยู่ในราคา เข้าช้าแล้วต้องหาย
        R.late = lambda *q: .9; mode.update(k=-.8); o = run(["test", "x", "y", A["g"]]); assert int(np.load(os.path.join(A["g"], "layer1.npz"))["pick"]) == -1 and "ปิด" in at(NEW, o) and not json.load(open(os.path.join(A["g"], "claim.json"), encoding="utf-8"))["gain"][NEW]   # ขาดทุนแรงต้องไม่ผ่านแม้ p ต่ำ
        for q in "acfg":
            try: run(["test", "x", "y", A[q]])
            except SystemExit: continue
            raise AssertionError("เปิดผลซ้ำได้")
    cells, R.late = real, keep[7]; o = run(["blind", "x", "y"]); assert o.count("จับได้ ") == 108 and " g " not in o and " p " not in o, o[:500]; print(o.splitlines()[0]); o = run(["fa", "x", "y", "2", "1"]); assert o.count("p ต่ำสุด") == 2 and "สรุป สัญญาณปลอมส่วน r11" in o; print(o[-300:]); o = run(["fa", "x", "y", "1", "1", "all"]); assert o.count("p ต่ำสุด") == 1 and "สรุป สัญญาณปลอมใบรวม 108" in o; print(o[-200:])
    CARD, X.load, X.POP, X.GEN, cells, C.CARD, C.code_sha, R.late = keep; print("SELFTEST PASS", code_sha()); return 0


if __name__ == "__main__": sys.exit(selftest()) if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:])
