"""years.py make <seed> <effect> <days> <gaps 0|1> <last year> <in.pkl> <ref.pkl> | years.py cmp <ref.pkl> <out.pkl>   (แผน 8.20 ส่วน ช และ ซ · รันใน r29/)
ไม้ของ B, C, S จากโค้ดหลัก เดินต่อเนื่องตั้งแต่ปี 2015 ถึงปีสุดท้าย น้ำหนักเปลี่ยนทุกปี · น้ำหนักสุ่มคนละชุดต่อปี · gaps = ช่วงขาดแท่งและน้ำหนักคำสั่งรอแบบ world43.py
out.pkl = dict(W={ปี: (กำไรคาด, เวลาถือ)}, system={(ชุดน้ำหนัก, ระบบ, เข้าช้า): ไม้ (แท่งเข้า, แท่งออก, ทิศ, ก่อนต้นทุน, 0.39, 0.28, ช่องที่เปิด, stop ไกลสุด, ช่องทั้งหมด)})"""
import os, pickle, sys, time
import numpy as np
BOTH = ("จริง", "สุ่ม"); LEAST = 30


def make(seed, effect, days, gaps, last, a, b):
    import run29 as U, sig_bars, sig_in1 as N, trades as T
    if gaps:
        plain = sig_bars.fake
        def holes(*x, **k): t, P, V, X = plain(*x, **k); keep = t % 397 >= 9; return t[keep], P[:, keep], V[keep], X
        sig_bars.fake = holes
    got = {}; real = T.Desk
    class Spy(real):
        def __init__(s, *x, **k): got["a"] = x; super().__init__(*x, **k)
    T.Desk = Spy; w = U.fake_world(seed, effect=effect, span=days); T.Desk = real; z = time.time(); Y = list(range(2015, last + 1)); assert w.t[-1] >= U.year0(last + 1) - 3 * 1440 or last == 2015, "ข้อมูลไม่ครบปีสุดท้าย"
    names = set(sorted(N.NAMES)[11::60]); C = [c for c in U.cells(w, names=names) if c["kind"] != "tick"]; [c.update(id=k) for k, c in enumerate(C)]; f = U.Fill(w); S = (len(C), 2); rnd = {}
    for y in Y:
        g = np.random.default_rng(77 + y - 2015); rnd[y] = np.where(g.random(S) < .3, g.exponential(.35, S), 0) * (np.arange(2) == g.integers(0, 2, (len(C), 1)))
        if gaps: rnd[y][[i for i, c in enumerate(C) if c["kind"] == "limit"]] = 1.5
    count = {p: sum(1 + c.get("learn", False) for c in C if c["pool"] == p and not c.get("report")) + U.PRIOR[p] for p in "IO"}
    keep = [{k: (np.asarray(c[k]) if k in ("dec", "s", "out") else c.get(k)) for k in ("id", "row", "pool", "kind", "dec", "s", "out", "hold", "first", "learn", "report", "system")} for c in C]; t, P, sp, hours = got["a"][:4]
    pickle.dump(dict(t=np.asarray(t), P=np.asarray(P), sp=np.asarray(sp), hours=np.asarray(hours), news=w.news, C=keep, count=count, years=Y, rnd=rnd), open(a, "wb"))
    _, G, M, H = U.table(w, C); W = U.weights(G, M, H, w.desk.days, C, years=Y); print("ช่อง", len(C), "ปี", Y, round(time.time() - z), flush=True); sw, ov = U.Swing(w), U.Overlap(w, C, f); out = {}
    for tag in BOTH:
        m = W if tag == BOTH[0] else {y: (rnd[y], W[y][1]) for y in Y}
        for k, late in (("B", (0,)), ("C", (0,)), ("S", (0, 1, 2))):
            for d in late:
                log = []; tr, _ = U.system(w, C, m, k, f, sw, ov, d, log); far = [y[10] for y in tr]; ch = [list(x["ch"]) for x in log] if k == "S" else [[y[6]] for y in tr]; assert len(ch) == len(tr)
                out[tag, k, d] = [(*y[:7], r, c) for y, r, c in zip(tr, far, ch)]; print(tag, k, "ช้า", d, "ไม้", len(tr), "ต่อปี", per(out[tag, k, d], w.t, Y), "ถือข้ามปี", over(out[tag, k, d], w.t, Y), round(time.time() - z), flush=True)
    pickle.dump(dict(W={y: W[y] for y in Y}, system=out, t=w.t, years=Y), open(b, "wb"))


def year(t): return np.asarray(t).astype("M8[m]").astype("M8[Y]").astype(int) + 1970
def per(tr, t, Y): q = year(t[[y[0] for y in tr]]) if tr else np.zeros(0); return [int((q == y).sum()) for y in Y]
def over(tr, t, Y): return sum(int(year(t[y[0]]) != year(t[y[1]])) for y in tr)


def cmp(a, b):
    O, M = pickle.load(open(a, "rb")), pickle.load(open(b, "rb")); wrong, thin = 0, []
    assert set(O["system"]) == set(M["system"]) and set(O["W"]) == set(M["W"]), "ชุดไม่ครบ"
    for y in O["years"]:
        for j, name in enumerate(("กำไรคาด", "เวลาถือ")): far = float(np.abs(np.nan_to_num(O["W"][y][j]) - np.nan_to_num(M["W"][y][j])).max()); wrong += not far <= 1e-6; print(y, name, "ต่างสุด", far)
    for p, q in zip(O["years"], O["years"][1:]): far = float(np.abs(O["W"][p][0] - O["W"][q][0]).max()); print("น้ำหนัก", p, "กับ", q, "ต่างสุด", far); thin += [] if far > 1e-3 else [f"น้ำหนัก {p} {q} ไม่ต่างกัน"]
    for k, x in O["system"].items():
        y = M["system"][k]; same = [np.allclose(np.array(p[:8], float), np.array(q[:8], float), rtol=0, atol=1e-6) and list(map(int, p[8])) == list(map(int, q[8])) + ([int(q[9])] if len(q) > 9 and q[9] is not None else []) for p, q in zip(x, y)]; ok = len(x) == len(y) and all(same); wrong += not ok; n = per(x, O["t"], O["years"]); print(*k, "ไม้", len(x), len(y), "ตรงตามลำดับ", sum(same), "ต่อปี", n, "ตรงทั้งหมด" if ok else "ต่าง")
        thin += [f"{k} {v} ไม้ในปี {z}" for v, z in zip(n, O["years"]) if v < LEAST]; i = next((i for i, r in enumerate(same) if not r), None)
        if i is not None: print("   แรกที่ต่าง", i, x[i], y[i])
    print("ยังไม่ได้ตรวจ", thin); print("COMPARE", f"DIFFERENT {wrong}" if wrong else "SAME" if not thin else "SAME BUT THIN"); sys.exit(1 if wrong else 2 if thin else 0)


if sys.argv[1] == "make": sys.path[:0] = [os.getcwd()]; make(int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), *sys.argv[7:9])
else: cmp(*sys.argv[2:4])
