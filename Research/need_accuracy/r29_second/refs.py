"""refs.py make <seed> <effect> <refs.pkl>: ไม้ของระบบ S จากโค้ดหลัก บนโลกเดียวกับ ref.py (แผน r29_false_find_plan.md 8.18)
refs.py cmp <refs.pkl> <out.pkl ของ blind_s.py>: เทียบทุกไม้ ระยะ stop ไกลสุด และรายการช่อง · นับทางของกติกาแยกตามการเข้าช้า"""
import collections, os, pickle, sys, time
import numpy as np


def make(seed, effect, dst):
    import run29 as U, sig_in1 as N
    w = U.fake_world(seed, effect=effect, span=1500); z = time.time(); names = set(sorted(N.NAMES)[11::60]); C = [c for c in U.cells(w, names=names) if c["kind"] != "tick"]; [c.update(id=k) for k, c in enumerate(C)]; f = U.Fill(w)
    g = np.random.default_rng(77); S = (len(C), 2); rnd = np.where(g.random(S) < .3, g.exponential(.35, S), 0) * (np.arange(2) == g.integers(0, 2, (len(C), 1)))      # น้ำหนักสุ่มชุดเดียวกับ ref.py
    rows, G, M, H = U.table(w, C); W = U.weights(G, M, H, w.desk.days, C); sw, ov = U.Swing(w), U.Overlap(w, C, f); out, why = {}, {}
    for tag, m in (("จริง", W[2015][0]), ("สุ่ม", rnd)):
        off, _ = U.system(w, C, {2015: (m, W[2015][1])}, "S", f, sw, ov, moves=(False, False)); b, _ = U.system(w, C, {2015: (m, W[2015][1])}, "B", f, sw, ov); assert [y[:7] for y in off] == [y[:7] for y in b]
        for d in (0, 1, 2):
            log = []; tr, miss = U.system(w, C, {2015: (m, W[2015][1])}, "S", f, sw, ov, d, log); assert len(tr) == len(log)
            out[tag, "S", d] = [(*y[:7], y[10], list(k["ch"])) for y, k in zip(tr, log)]; n = collections.Counter(x[1] for k in log for x in k["moves"]); n.update(miss.values()); why[tag, d] = dict(n); print(tag, "ช้า", d, "ไม้", len(tr), dict(n), round(time.time() - z), flush=True)
    pickle.dump(dict(system=out, count=why), open(dst, "wb"))


def cmp(a, b):
    O, M = pickle.load(open(a, "rb")), pickle.load(open(b, "rb")); bad = 0
    for k, x in O["system"].items():
        y = M["system"][k]; num = [np.allclose(np.array(p[:7], float), np.array(q[:7], float), rtol=0, atol=1e-6) for p, q in zip(x, y)]; stop = [abs(p[7] - q[7]) <= 1e-6 or (np.isnan(p[7]) and np.isnan(q[7])) for p, q in zip(x, y)]
        ch = [list(map(int, p[8])) == [int(c) for c in (*q[8], *([q[9]] if len(q) > 9 and q[9] not in (None, []) and not isinstance(q[9], (list, tuple)) else (q[9] if len(q) > 9 and q[9] else [])))] for p, q in zip(x, y)]
        ok = len(x) == len(y) and all(num) and all(stop) and all(ch); bad += not ok; print(k, "ไม้", len(x), len(y), "ตรงตามลำดับ", sum(num), "stop", sum(stop), "ช่อง", sum(ch), "ตรงทั้งหมด" if ok else "ต่าง")
        for name, v in (("ไม้", num), ("stop", stop), ("ช่อง", ch)):
            i = next((i for i, r in enumerate(v) if not r), None)
            if i is not None: print("   แรกที่ต่าง", name, i, x[i], y[i])
    for k in O["count"]: print("โค้ดหลัก", k, O["count"][k]); print("แยก", k, M["count"].get(k))
    print("ชุดที่ต่าง", bad); sys.exit(bool(bad))


if sys.argv[1] == "make": sys.path[:0] = [os.getcwd()]; make(int(sys.argv[2]), float(sys.argv[3]), sys.argv[4])
else: cmp(*sys.argv[2:4])
