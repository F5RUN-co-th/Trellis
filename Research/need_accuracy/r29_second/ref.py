"""ref.py in <seed> <effect> <in.pkl> <ref.pkl>: ข้อมูลเข้าให้ผู้เขียนใหม่ และคำตอบของ run29 (เก็บคนละโฟลเดอร์)
ref.py cmp <ref.pkl> <out.pkl>: เทียบทุกไม้ ทุกบรรทัดของตาราง น้ำหนัก และระบบรวม"""
import os, pickle, sys, time
import numpy as np


def make(seed, effect, a, b):
    import run29 as U, sig_in1 as N, trades as T
    got = {}; real = T.Desk
    class Spy(real):
        def __init__(s, *x, **k): got["a"] = x; super().__init__(*x, **k)
    T.Desk = Spy; w = U.fake_world(seed, effect=effect, span=1500); T.Desk = real; z = time.time()
    names = set(sorted(N.NAMES)[11::60]); C = [c for c in U.cells(w, names=names) if c["kind"] != "tick"]; [c.update(id=k) for k, c in enumerate(C)]; f = U.Fill(w); B = {}                       # ช่อง tick ของแถว 285 ใช้ราคาวินาทีแรก ซึ่งโปรแกรมที่สองไม่มี และระบบรวมไม่ใช้
    count = {p: sum(1 + c.get("learn", False) for c in C if c["pool"] == p and not c.get("report")) + U.PRIOR[p] for p in "IO"}
    g = np.random.default_rng(77); S = (len(C), 2); rnd = np.where(g.random(S) < .3, g.exponential(.35, S), 0) * (np.arange(2) == g.integers(0, 2, (len(C), 1)))
    keep = [{k: (np.asarray(c[k]) if k in ("dec", "s", "out") else c.get(k)) for k in ("id", "row", "pool", "kind", "dec", "s", "out", "hold", "first", "learn", "report", "system")} for c in C]
    t, P, sp, hours = got["a"][:4]; pickle.dump(dict(t=np.asarray(t), P=np.asarray(P), sp=np.asarray(sp), hours=np.asarray(hours), news=w.news, C=keep, count=count, rnd=rnd), open(a, "wb")); print("ช่อง", len(C), count, flush=True)
    for c in C:
        A = f(c)[0]
        for v in (1, -1): row, i, g_, net, low, x, st = A[v]; k = U.single(*U.clockwork(w, c, row, i, x, st)[:2]); B[c["id"], v] = [np.asarray(y)[k] for y in (row, i, x, g_, net, low, st)]
    late = {}
    for d in (1, 2):
        for c in C:
            if c["pool"] == "I" and d == 2: continue
            A = f(c, True, d)[0]
            for v in (1, -1): row, i, g_, net, low, x, st = A[v]; k = U.single(*U.clockwork(w, c, row, i, x, st)[:2]); late[d, c["id"], v] = [np.asarray(y)[k] for y in (row, i, x, g_, net, low, st)]
    print("เข้าช้า", len(late), round(time.time() - z), flush=True)
    rows, G, M, H = U.table(w, C); W = U.weights(G, M, H, w.desk.days, C); print("ตาราง", len(rows), round(time.time() - z), flush=True); sw, ov = U.Swing(w), U.Overlap(w, C, f); out = {}
    for tag, m in (("จริง", W[2015][0]), ("สุ่ม", rnd)):
        for k in "AB": tr, _ = U.system(w, C, {2015: (m, W[2015][1])}, k, f, sw, ov); out[tag, k] = [y[:7] for y in tr]; print(tag, k, "ไม้", len(tr), round(time.time() - z), flush=True)
    pickle.dump(dict(trades=B, late=late, table=[{k: r[k] for k in ("id", "way", "name", "n", "days", "gross", "net", "low", "se", "sd", "crit", "lo39", "hi28", "report")} for r in rows], W=W[2015], system=out), open(b, "wb"))


def cmp(a, b):
    O, M = pickle.load(open(a, "rb")), pickle.load(open(b, "rb")); n = same = 0; bad = []; wrong = 0
    assert set(O["trades"]) == set(M["trades"]) and set(O["late"]) == set(M["late"]), "ช่องไม่ครบ"
    for k, v in [*O["trades"].items(), *O["late"].items()]:
        x = np.array(v, float).T; y = np.array((M["late"] if len(k) == 3 else M["trades"])[k], float).reshape(-1, 7); n += len(x); r = np.zeros(0, bool)
        if len(x) and len(y): p, i, j = np.intersect1d(x[:, 0], y[:, 0], return_indices=True); r = (np.abs(x[i] - y[j]) < 1e-6).all(1)
        same += int(r.sum())
        if len(x) and len(y) and not r.all(): q = np.flatnonzero(~r)[:3]; print("ไม้ต่าง", k, x[i[q]].tolist(), y[j[q]].tolist())
        if len(x) != len(y) or r.sum() != len(x): bad.append((k, len(x), len(y), int(r.sum())))
    print("ช่อง×ฝั่ง", len(O["trades"]), "เข้าช้า", len(O["late"])); print("ไม้", n, "ตรง", same, "ช่องที่ต่าง", len(bad), bad[:8]); D = {}
    for r in O["table"]:
        q = M["table"].get((r["id"], r["way"]))
        if q is None: D.setdefault("ไม่มีแถว", []).append((r["id"], r["way"])); continue
        for f in ("n", "days", "gross", "net", "low", "se", "sd", "crit", "lo39", "hi28"):
            u, v = float(r[f]), float(q[f])
            u, v = (np.nan if x == -np.inf else x for x in (u, v))                  # ไม่มีค่า = ไม่ผ่าน เหมือนกัน
            if not (np.isnan(u) and np.isnan(v) or u == v or abs(u - v) <= 1e-6 * max(1, abs(u))): D.setdefault(f, []).append((r["id"], r["way"], u, v))
    print("ตาราง", len(O["table"]), "แถว ต่าง", {k: (len(v), v[:3]) for k, v in D.items()})
    for j, z in enumerate(("กำไรคาด", "เวลาถือ")): far = float(np.abs(np.nan_to_num(O["W"][j]) - np.nan_to_num(M["W"][2015][j])).max()); wrong += not far <= 1e-6; print(z, "ต่างสุด", far)
    for k, x in O["system"].items():
        y = M["system"][k]; e = sum(np.allclose(np.array(p, float), np.array(q, float), atol=1e-6) for p, q in zip(x, y)); f = next(((p, q) for p, q in zip(x, y) if not np.allclose(np.array(p, float), np.array(q, float), atol=1e-6)), None); print("ระบบ", k, len(x), len(y), "ตรงตามลำดับ", e, "จุดแรกที่ต่าง", f); wrong += not len(x) == len(y) == e
    wrong += len(bad) + len(D); print("COMPARE", "SAME" if not wrong else f"DIFFERENT {wrong}"); sys.exit(bool(wrong))


if sys.argv[1] == "in": sys.path[:0] = [os.getcwd()]; make(int(sys.argv[2]), float(sys.argv[3]), *sys.argv[4:6])
else: cmp(*sys.argv[2:4])
