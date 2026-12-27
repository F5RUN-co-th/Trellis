#!/usr/bin/env python3
"""r12_open — เปิดผลใบของแผน r12 ครั้งเดียว · กติกาและการคำนวณอยู่ใน r12_cells.py ไฟล์นี้มีเฉพาะด่าน เข้าช้า 1 นาที การบันทึก ชั้น 2 และรายงาน
usage: r12_open.py --selftest | test <M1> <fx.npz> <โฟลเดอร์ผล> | layer2 <M1> <fx.npz> <โฟลเดอร์ผล>
test: ด่าน → อ่านข้อมูล → สร้างโฟลเดอร์ → พิมพ์หัว → คำนวณทิศ → layer1.npz → พิมพ์ชั้น 1 → ชั้น 2 · ล้มก่อนพิมพ์หัว = ยังไม่คำนวณทิศ
PARTS = แนวทางที่ผ่านด่านของแผน §4 · ตั้งก่อน FREEZE เท่านั้น"""
import contextlib, hashlib, io, json, os, shutil, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r12_cells as X, r11_cells as R
C, Q, DAY = X.C, X.Q, X.DAY
CARD, PARTS = os.path.join(Q.ROOT, "Plan", "TRELLIS-010_card_NM1_newmath.md"), "กขค"
core = X.code_sha


def code_sha(): return hashlib.sha256(core().encode() + open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")).hexdigest()


def start(name): return "2014-01-01" if name[0] == "ค" else "2013-01-01"                            # ปีแรกที่ช่องเทรดได้ ตรงกับจำนวนปีใน r12_cells.judge


def second(t, P, out):
    """ชั้น 2 ของ in2_combo · spread คูณอัตราตอนเข้าของช่องที่เลือก"""
    import in1_system as Y; L = np.load(os.path.join(out, "layer1.npz")); i = int(L["pick"]); old = Y.spread; n = str(L["names"][i]) if i >= 0 else ""; k = json.load(open(os.path.join(out, "wide.json"), encoding="utf-8"))[n] if n else 1.; s = start(n or "ก"); print(f"ช่องที่เลือก: {n or 'ไม่มี'} · spread ในชั้น 2 คูณ {k:.2f} · ชั้น 2 เริ่ม {s}")
    Y.spread = lambda *x: old(*x) * k
    try: C.layer2(t, P, out, s)
    finally: Y.spread = old


def extra(t, P, got):
    print("รายงานเพิ่มข้างล่างใช้ spread ปกติ ไม่คูณอัตราของช่อง เลขสุทธิจึงดีเกินจริงเมื่อ spread ตอนเข้ากว้าง · ไม่ใช้เลือกช่อง")
    for gap, part in ((1., "กข"), (2., "ค")):
        q = {n: x for n, x in got.items() if n[0] in part and len(x["g"])}
        if q: C.extra(t, P, q, gap)


def test(t, B, P, Ms, out):
    M = Ms[0]; log = []; got, ref = X.cells(Ms, PARTS, log=log); N, S, g, se, crit, p, need, V = X.judge(M, got, np.random.default_rng(X.SEED)); names = list(got); one = [R.late(t, P, x, 1) if len(x["g"]) else np.nan for x in got.values()]
    for i in range(len(names)):
        if V[i][0].startswith("ผ่าน") and not one[i] >= need[i]: V[i] = (f"ยังบอกไม่ได้ (เข้าช้า 1 นาที g {one[i]:+.3f} ต่ำกว่าเส้นรอด)", 1)
    W = {n: float(v) for n, v in R.wide(t, P[0] - B[0], {n: x for n, x in got.items() if len(x["g"])}).items()}; said = {n: X.more(x, ref[n]) for n, x in got.items()}; why = {n: {w: X.cause(M, x, w) for w in X.HOLDS} for n, x in got.items() if n[0] == "ค"}
    json.dump(W, open(os.path.join(out, "wide.json"), "w", encoding="utf-8"), ensure_ascii=False); json.dump(dict(more={n: [v[0], *map(float, v[1:])] for n, v in said.items()}, cause={n: {str(w): [v[0], *map(float, v[1:])] for w, v in q.items()} for n, q in why.items()}, formula=[[x[0], x[1], bool(x[2]), x[3]] for x in log]), open(os.path.join(out, "claim.json"), "w", encoding="utf-8"), ensure_ascii=False)
    C.store(os.path.join(out, "layer1.npz"), got, (names, g, se, crit, p, need, V, S)); print(f"ช่อง {len(names)} · ค่าวิกฤต {crit:.2f}")
    for i, n in enumerate(names): print(f"{n} · {N[i]} ไม้ · แกว่ง {S[i] * 1e4:.1f} bp · เส้นรอด {need[i]:.3f} · จับได้ {(crit + Q.Z80) * se[i]:.3f} · g {g[i]:+.3f} [{g[i] - crit * se[i]:+.3f}, {g[i] + crit * se[i]:+.3f}] p {p[i]:.4f} · เข้าช้า 1 นาที {one[i]:+.3f} · spread {W.get(n, np.nan):.2f} เท่า · มากกว่าเส้นเทียบ: {said[n][0]} ({said[n][1]:+.3f} ± {said[n][2]:.3f}) · {V[i][0]}" + "".join(f" · เหตุก้าว {w}: {v[0]} (ไม้สวน {v[3]:.0%})" for w, v in why.get(n, {}).items()), flush=True)
    for x in log: print(f"สูตรถือ {x[0]} ปี {x[1]}: {x[3]}")
    second(t, P, out); extra(t, P, got)


def main(a):
    if a[:1] not in (["test"], ["layer2"]) or len(a) != 4 or not os.path.exists(CARD): raise SystemExit(__doc__)
    C.CARD, C.code_sha = CARD, code_sha; mode, folder, fx, out = a; C.gate([mode, folder, out], open(CARD, encoding="utf-8").read()); t, B, P, Ms = X.load(folder, fx)
    if mode == "test": os.makedirs(out)
    print(f"[SIM-SEARCH 2012–2020] {mode} · แนวทาง {PARTS} · code {code_sha()}", flush=True)
    if mode == "test": return test(t, B, P, Ms, out)
    second(t, P, out); L = np.load(os.path.join(out, "layer1.npz")); extra(t, P, {str(n): {k: L[f"{i}_t_{k}"] for k in ("a", "z", "s", "g", "yr")} for i, n in enumerate(L["names"])})


def selftest():
    """ด่าน ลำดับ ชั้น 1 ชั้น 2 และรันต่อ บนราคาสุ่ม · ผลที่ฝังอยู่ในราคาจริงของนาทีเข้าและออก จึงผ่าน fills ของชั้น 2 ด้วย"""
    global CARD
    keep = CARD, X.load, X.POP, X.GEN, X.cells, C.CARD, C.code_sha; X.POP, X.GEN = 40, 4; rng = np.random.default_rng(21); Ms = X.world(rng, 900); t = Ms[0]["t"]; P = R.world(np.random.default_rng(21), 900)[1]; B = P - np.array([[.1]] * 4 + [[0]]); assert np.allclose(np.log(P[3]), Ms[0]["c"]); G, ref = X.cells(Ms, always=True); mode = {}

    def fake(Ms_, parts, log=None):                                                                    # ผลของช่อง ก ทางเดิน 60 ถือ 15 ถูกยกขึ้น เพื่อเดินทางที่ช่องผ่าน
        got = {n: dict(x) for n, x in G.items() if n[0] in parts}; x = got[HIT]; x["g"] = x["g"] + mode["k"] * np.sqrt((x["g"] ** 2).mean()); return got, {n: ref[n] for n in got}
    HIT = "ก ทางเดิน 60 ถือ 15"; X.cells = fake; X.load = lambda *q: (t, B, P, Ms); real = R.late

    def run(q):
        h = io.StringIO()
        with contextlib.redirect_stdout(h): main(q)
        return h.getvalue()
    with tempfile.TemporaryDirectory() as d:
        a, b, c, e = (os.path.join(d, x) for x in "abce"); CARD = os.path.join(d, "card.md"); txt = "**สถานะ:** FREEZE\n" + code_sha() + "".join(f"\n**โฟลเดอร์ผล:** `{x}`" for x in (a, b, c, e))
        for q, k in ((["test", "x", "y", a], None), (["test", "x", "y", a], txt.replace("FREEZE", "DRAFT")), (["test", "x", "y", a], txt.replace(code_sha(), core())), (["test", "x", "y", a + "2"], txt), (["layer2", "x", "y", a], txt), (["tset", "x", "y", a], txt), (["test", "x", a], txt)):
            if k: open(CARD, "w", encoding="utf-8").write(k)
            try: run(q)
            except SystemExit: assert not os.path.exists(a); continue
            raise AssertionError(q)

        def broken(*q): raise OSError("อ่านไม่ได้")
        X.load = broken
        try: run(["test", "x", "y", a]); raise AssertionError
        except OSError: assert not os.path.exists(a)                                                    # อ่านข้อมูลล้มต้องไม่ทิ้งโฟลเดอร์ จึงรันใหม่ได้
        X.load = lambda *q: (t, B, P, Ms); at = lambda n, o: next(q for q in o.splitlines() if q.startswith(n))
        mode["k"] = .8; R.late = lambda *q: .9; o = run(["test", "x", "y", a]); L = np.load(os.path.join(a, "layer1.npz")); i = int(L["pick"]); assert str(L["names"][i]) == HIT and str(L["code"]) == code_sha() and "ผ่านชั้น 1" in at(HIT, o) and "(1) อยู่รอด" in o and "ชั้น 2 เริ่ม 2013" in o and len(L["names"]) == 8, o[-3000:]
        assert o.index("[SIM-SEARCH") < o.index("ค่าวิกฤต") < o.index("ช่องที่เลือก"); os.makedirs(b); [shutil.copy(os.path.join(a, f), b) for f in ("layer1.npz", "wide.json")]; r = run(["layer2", "x", "y", b]); f = lambda x: open(os.path.join(x, "sys", "trades.csv")).read(); assert f(a) == f(b) and o.endswith(r[r.index("ช่องที่เลือก"):])
        R.late = real; o = run(["test", "x", "y", c]); L = np.load(os.path.join(c, "layer1.npz")); assert int(L["pick"]) == -1 and "เข้าช้า 1 นาที g" in str(L["verdict"][list(L["names"]).index(HIT)]) and "ไม่มีช่องผ่านชั้น 1" in o, o[-1500:]   # ผลที่ยกอยู่ในตัวเลขไม้ ไม่อยู่ในราคา เข้าช้าแล้วต้องหาย
        mode["k"] = -.8; R.late = lambda *q: .9; o = run(["test", "x", "y", e]); assert int(np.load(os.path.join(e, "layer1.npz"))["pick"]) == -1 and "ปิด" in at(HIT, o)   # ขาดทุนแรงต้องไม่ผ่านแม้ p ต่ำ
        for q in (a, c, e):
            try: run(["test", "x", "y", q])
            except SystemExit: continue
            raise AssertionError("เปิดผลซ้ำได้")
    assert start("ค สูตร ถือ 15") == "2014-01-01" and start("ข รวมตลาด ถือ 60") == "2013-01-01"; R.late = real; CARD, X.load, X.POP, X.GEN, X.cells, C.CARD, C.code_sha = keep; print("SELFTEST PASS", code_sha()); return 0


if __name__ == "__main__": sys.exit(selftest()) if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:])
